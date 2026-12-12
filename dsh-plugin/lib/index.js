// dsh-douyin-autopilot —— 把「大肥鱼抖音助手」挂进 DeepSeek Harness。
//
// 生命周期按你的要求来：
//   · DSH 开着（哪怕窗口关了、缩在托盘里）→ 服务跟着活，面板随时能开；
//   · DSH 整个退出 → 服务和后台调度一起结束，之后访问 8765 就是拒绝连接；
//   · 单纯打开 DSH 不自动跑一轮 —— 只有打开面板，页面里那个「5 秒后自动启动」才起后台调度；
//   · 服务中途意外退出（pythonw 崩了之类）→ 插件自动重拉（3/6/9/12/15 秒退避，最多重试 5 次），
//     另有 60 秒一次探活兜底复用来的外部服务。2026-12-09 补上：之前 keepAlive 配置没实现，
//     服务一挂面板就白到下次 DSH 重启为止。
//
// 所以这里用 spawn 起 webapp.py（挂在 DSH 进程树上，DSH 退出它就被带走），
// 并且默认不碰 runner：调度由面板那套 5 秒倒数来起。
// 想不依赖 DSH 单开：双击 dsh-plugin\启动（不依赖DSH）.cmd（走 大肥鱼管理台.vbs，那个进程不在 DSH 树里）。

import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { appendFile, mkdir } from 'node:fs/promises'
import { homedir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

export const name = 'dsh-douyin-autopilot'

// 插件位于 <应用根>/dsh-plugin/lib/index.js —— 默认就用这个「应用根」，
// 这样仓库 clone 到任何盘符、任何目录都能直接跑，不再依赖写死的绝对路径。
const HERE = dirname(fileURLToPath(import.meta.url))
const PLUGIN_ROOT = dirname(HERE)
const APP_ROOT = dirname(PLUGIN_ROOT)

const DEFAULTS = {
  appDir: process.env.DAFEIYU_APP_DIR || APP_ROOT,
  host: '127.0.0.1',
  port: 8765,
  python: '',
  autoStart: true,
  // 不在 DSH 启动时起后台调度：打开面板后才由页面的 5 秒倒数启动
  autoRunner: false,
  keepAlive: true,
}

/** 配置里写的 appDir 里没有 webapp.py 时，退回插件所在的应用根。 */
function resolveAppDir(configured) {
  for (const candidate of [configured, APP_ROOT]) {
    if (candidate && existsSync(join(candidate, 'webapp.py'))) return candidate
  }
  return configured || APP_ROOT
}


function stateDir() {
  const home = process.env.DSH_HOME || join(homedir(), '.dsh')
  return join(home, 'dafeiyu-douyin')
}

async function log(line) {
  try {
    await mkdir(stateDir(), { recursive: true })
    await appendFile(join(stateDir(), 'plugin.log'), `[${new Date().toISOString()}] ${line}\n`)
  } catch {
    /* 日志失败不影响主流程 */
  }
}

function resolvePython(configured) {
  if (configured && existsSync(configured)) return configured
  const candidates = [
    join(APP_ROOT, '.venv', 'Scripts', 'pythonw.exe'),
    join(APP_ROOT, '.venv', 'Scripts', 'python.exe'),
    join(APP_ROOT, '.venv', 'bin', 'python3'),
    'E:\\Python\\pythonw.exe',
    'E:\\Python\\python.exe',
    'E:\\AI\\DeepSeek\\.venv\\Scripts\\pythonw.exe',
    'E:\\AI\\DeepSeek\\.venv\\Scripts\\python.exe',
    join(homedir(), 'AppData', 'Local', 'Programs', 'Python', 'Python313', 'pythonw.exe'),
  ]
  for (const candidate of candidates) {
    if (existsSync(candidate)) return candidate
  }
  return 'python'
}

export function apply(ctx, config = {}) {
  const cfg = { ...DEFAULTS, ...config }
  const base = `http://${cfg.host}:${cfg.port}`
  const appDir = resolveAppDir(cfg.appDir)
  const state = { child: null, ready: false, shuttingDown: false }
  let restartAttempts = 0

  async function isHealthy() {
    try {
      const res = await fetch(`${base}/api/hello`, { signal: AbortSignal.timeout(2000) })
      return res.ok
    } catch {
      return false
    }
  }

  async function waitHealthy(timeoutMs = 20000) {
    const deadline = Date.now() + timeoutMs
    while (Date.now() < deadline) {
      if (await isHealthy()) return true
      await new Promise((r) => setTimeout(r, 600))
    }
    return false
  }

  function restart() {
    if (state.shuttingDown) return
    state.child = null
    state.ready = false
    if (restartAttempts >= 5) {
      log('多次拉起失败，放弃本次重试，等下次 DSH 启动再试')
      return
    }
    restartAttempts += 1
    const delay = 3000 * restartAttempts
    log(`服务意外退出，${Math.round(delay / 1000)} 秒后自动重拉（第 ${restartAttempts} 次）`)
    setTimeout(() => {
      if (!state.shuttingDown) launch()
    }, delay)
  }

  function launch() {
    if (state.child) return
    if (!existsSync(join(appDir, 'webapp.py'))) {
      log(`找不到 ${appDir}\\webapp.py，插件不启动`)
      return
    }
    const python = resolvePython(cfg.python)
    log(`启动服务：${python} webapp.py（cwd=${appDir}）`)
    const child = spawn(python, ['webapp.py'], {
      cwd: appDir,
      windowsHide: true,
      detached: true,
      stdio: 'ignore',
      env: {
        ...process.env,
        PYTHONIOENCODING: 'utf-8',
        PYTHONUTF8: '1',
        DAFEIYU_WEB_PORT: String(cfg.port),
        // 让服务盯着 DSH 这个进程：DSH 真退出了，它就自己收摊（见 webapp.py 的 watch_parent）
        DAFEIYU_PARENT_PID: String(process.pid),
      },
    })
    child.unref()
    state.child = child
    child.on('exit', (code) => {
      log(`服务退出：code=${code}`)
      state.child = null
      state.ready = false
      // DSH 退出时 webapp 由 watch_parent 自己干净退出（此时已置 shuttingDown），不重拉
      if (cfg.keepAlive && !state.shuttingDown) restart()
    })
  }

  async function ensureReady() {
    for (let i = 0; i < 3; i += 1) {
      if (await isHealthy()) {
        state.ready = true
        restartAttempts = 0
        log('服务已经在跑，直接复用')
        return true
      }
      await new Promise((r) => setTimeout(r, 400))
    }
    launch()
    state.ready = await waitHealthy()
    log(state.ready ? '服务已就绪' : '服务启动失败，看 dafeiyu-douyin\\logs')
    return state.ready
  }

  if (cfg.autoStart) {
    ensureReady().catch((err) => log(`启动异常：${err?.message || err}`))
  }

  // 复用了外部服务（state.child 为空）时它中途死了，进程退出事件监不到 —— 定期探活兜底
  const healthTimer = setInterval(() => {
    if (state.shuttingDown) return
    isHealthy()
      .then((ok) => {
        if (ok) {
          state.ready = true
          return
        }
        if (!state.child) {
          log('探活失败，服务不在，尝试拉起')
          restart()
        }
      })
      .catch(() => {})
  }, 60000)
  healthTimer.unref?.()

  // DSH 退出时把这个服务一起带走：不额外做保活，正常关窗口（缩托盘）不影响进程树。
  // 卸载时先置 shuttingDown：webapp 由 watch_parent 干净退出，退出事件不再触发重拉。
  ctx.effect(() => {
    state.shuttingDown = true
    clearInterval(healthTimer)
    log('DSH 侧插件卸载')
    return Promise.resolve()
  })
}

export default { name, apply }
