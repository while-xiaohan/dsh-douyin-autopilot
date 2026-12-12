# 抖音自动巡航（大肥鱼刷抖音）

让「大肥鱼」（DeepSeek 拟人形象，蓝发小鲸鱼娘）自己刷抖音推荐首页：看到它真心觉得好看/有意思的、而且点赞够高的视频，就在评论区留一句话；@ 人不再是每条都带，默认 35% 概率。

- 模型：火山方舟 `doubao-seed-evolving`（`thinking: disabled` + 图片 `detail=low`，一轮约 **370～430 tokens**）
- 节奏：默认计划任务每 2 小时一轮（固定整点）；也可以在管理台把「定时方式」切成打开即跑 / 每天定点
- 素材来源：只刷「推荐」首页（或精选页兜底），直接读首页接口里的点赞数，一页批量筛出 ≥250 万赞的，不逐条点开视频
- 硬门槛：点赞 200 万以上（`feed.min_likes`）；按 `feed.source` 只刷抖音推荐或抖音精选，没到目标候选数就在当前来源继续刷新，每轮至少评一条（模型不选时取最高赞保底）
- 自己判断：模型按 `filter.text` 从候选里选一条；为了每轮不断更，强制模式不允许整轮跳过

## 快速开始

需要 Windows + Python 3.10 以上 + Chrome；想用 DSH 右侧栏面板的话再装 DeepSeek Harness。

```powershell
git clone https://gitlab.com/2301762741/dsh-douyin-autopilot.git
cd dsh-douyin-autopilot
pip install -r requirements.txt
copy config.example.json config.json     # 再改里面的 key_file / persona / mention
python login.py                          # 扫码登录抖音，登录态存在 profile/（不进仓库）
```

挂进 DSH（可选，装上后面板出现在右侧栏）：

```powershell
dsh --profile desktop plugin add "<你 clone 的目录>\dsh-plugin"
```

插件默认拿「自己所在应用的上一级目录」当工作目录，所以 clone 到哪个盘都能跑；应用和插件分开放时，把 `dsh-plugin/cordis.patch.yml` 的 `appDir` 写成绝对路径，或设环境变量 `DAFEIYU_APP_DIR`。

不想开 DSH 也能跑：双击 `dsh-plugin\启动（不依赖DSH）.cmd`。

## 作为 DSH 插件市场索引（官方「发现」页）

仓库根目录的 `index.json` 是 DSH 插件市场索引（format 1），可以直接当索引源用：

在 DSH 里打开 **插件 → 发现 → 索引源**，粘贴下面这一行并保存，市场里就会出现「大肥鱼抖音助手」，点安装即可（装的是 `dsh-plugin/` 子目录里的包，固定到具体提交）：

```
git+https://gitlab.com/2301762741/dsh-douyin-autopilot.git
```

## 仓库与 DSH 插件

本仓库是「大肥鱼抖音助手」的完整工程，同时对外提供一个 DSH 插件包：

- 插件包目录：`dsh-plugin/`（npm 包名 `dsh-douyin-autopilot`，入口 `lib/index.js`，通过 `cordis.patch.yml` 把管理台服务挂进 DSH 右侧栏）
- 安装到 DSH：`dsh --profile desktop plugin add <本目录>/dist/dsh-douyin-autopilot-0.1.0.tgz`；开发时也可以直接把 `dsh-plugin` 以 `link:` 方式挂进 profile
- 插件只负责拉起 `127.0.0.1:8765` 的管理台服务；真正的采集、筛选、评论流程仍在本目录的 Python 工程（`main.py` / `runner.py` / `webapp.py`）
- 不依赖 DSH 单独跑：双击 `dsh-plugin/启动（不依赖DSH）.cmd`
- 登录态、运行日志与会话状态分别在 `profile/`、`.webapp-profile/`、`logs/`、`state/`，已在 `.gitignore` 中排除，仓库里不含 Cookie

## 目录

```
config.json          可调参数
main.py              主流程：首页批量筛 250 万赞 → 刷新继续找 → 模型选一条 → 写评论 → 发布
runner.py            常驻调度：启动即跑一轮，之后每 2 小时一轮（重开重新计时）
login.py             扫码登录（登录态存 profile/）
dafeiyu/llm.py       豆包调用（挑+写一次完成；强制模式必须选一条）
dafeiyu/douyin.py    patchright 驱动 Chrome：首页接口采集、取封面、插 @、发评论
dafeiyu/budget.py    日 token 预算
state/state.json     评过/看过哪些视频，避免重复
state/people.json    管理员添加的人员名单：抖音号或昵称都可以（优先/只看名单）
logs/                运行日志、发布截图、失败截图
```

## 常用操作

- **管理台（应用窗口）**：双击文件夹里的 `大肥鱼管理台.lnk`（或 `管理台.bat`）
  它会自己确认后台服务在跑，然后开一个**没有地址栏的独立窗口**（Chrome --app 模式），标题「大肥鱼 · 抖音助手管理台」；图标是蓝底「肥」字
  看今日 token、评论记录、运行日志、发布截图；能改参数、能手动跑（真发/只挑不发）、能启动/停止后台调度
  打开面板 **3 秒后会弹确认框**：3 秒内点「取消」就不跑；不点就自动启动后台（先真跑一轮，之后每 N 小时）
- **定时方式**（管理台「参数」里的 `schedule.mode`，保存即重建计划任务，三种只能留一种）
  - `fixed_hours`（原样）：Windows 计划任务 `DaFeiYu-Douyin`，每 `schedule.interval_hours` 小时固定整点跑（00:00/02:00/04:00…）
  - `fixed_times`：计划任务每天几个点跑，时间写 `schedule.times`（如 `09:30,21:00`，会建成 `DaFeiYu-Douyin-0930` 这样的任务）
  - `relative`：改用后台调度 `runner.py`——启动后台就跑一轮，跑完隔 N 小时再来一轮；停了重开重新计时
  - `/api/config` 保存时**只写配置、不跑**：只有「定时方式」变了（固定模式下间隔/定点时间变了）才重建计划任务；切到 `relative` 也不会自己起后台，点「启动后台」才会跑
- 手动跑一轮：双击 `跑一轮.bat`
- 只挑不发：`跑一轮.bat --dry-run`，结果写进 `草稿.json`
- 重新扫码：双击 `扫码登录.bat`
- 后台调度（`runner.py`，只在 `relative` 模式下生效）
  - 自检：`python runner.py --once --dry-run --force`
  - 状态：`state/runner.json`（轮次、上次起止、下一轮），心跳 `state/runner.heartbeat`
  - 登录自启的 `大肥鱼后台调度.lnk` 已停用（改成 `.lnk.disabled`），现在开机不再偷偷跑；要恢复就把文件名改回去
  - 需要常驻又不想每次开面板：改回自启，或手动 `pythonw runner.py`

## 怎么调（改 config.json，下一轮生效）

| 想改什么 | 改哪里 |
| --- | --- |
| 每天最多评几条 | `comment.daily_limit`（默认 8） |
| 每天最多烧多少 token | `budget.daily_token_limit`（默认 300000） |
| @ 谁 / 带 @ 的概率 | `comment.mention` 支持多个昵称或抖音号（换行/逗号分隔）；抖音号可写 `123456=昵称`，或先在人员名单里配好昵称；`comment.mention_chance` 默认 0.35，填 1 就是每条都 @ |
| 两次评论最短间隔 | `comment.min_gap_minutes`（默认 25 分钟；管理台“手动一轮（真发）”会自动加 `--force` 忽略它，后台定时仍遵守） |
| 刷哪个来源 | `feed.source`：`home`=抖音推荐（默认），`jingxuan`=抖音精选；两个来源分开跑，不互相兜底 |
| 点赞门槛 | `feed.min_likes`（默认 2000000；管理台按“万”填，200=200万赞） |
| 每页滑几屏 | `feed.scroll_per_refresh`（默认 8） |
| 最多刷新当前来源几次 | `feed.max_refresh`（默认 12；没到目标候选数就继续刷新） |
| 一轮最多看几张封面 | `feed.max_candidates`（默认 6） |
| 至少攒几个候选再让 AI 选 | `feed.min_candidates`（默认 2；只拿到 1 条时 AI 没得比，会继续多刷一页） |
| 人员名单 | 管理台「管理员 · 人员名单」支持昵称、抖音号或主页链接添加；昵称按抖音显示名匹配（忽略空格/符号）；`feed.only_people` 控制只看名单 |
| 说话风格 | `comment.persona` |

## 原理与限制

- 点赞数取自抖音首页接口 `aweme/v1/web/tab/feed/` 的 `statistics.digg_count`，不是从页面文字里猜的；首页卡片列表自带点赞，先批量筛再点开
- 抖音搜索页会跳滑块验证码，所以不走搜索；推荐首页 + 视频详情页是通的
- 评论区是 Draft.js 懒加载：先点底部评论区，再按编辑器 bbox 算发送按钮位置（不再用写死的 0.844H 坐标）
- 跑的时候会弹 Chrome 窗口，别关它；登录态过期会报"没有登录态"，扫码即可。`runtime.chromium_sandbox=true` 会去掉 Chrome 顶部“不受支持的 --no-sandbox”警告（改成 false 才会重新出现）
- 没有达标视频时用同一个标签页 `reload()` 原地刷新首页，不重开浏览器；一页滑 `feed.scroll_per_refresh` 屏，最多刷 `feed.max_refresh` 页
- **防刷评**：固定 @ 改成 35% 概率；两次评论最短间隔 25 分钟（手动真发可用 `--force` 跳过）；失败只试两次、不连续猛点；发布前跟最近 8 条评论查重
- **AI 选片**：先至少攒 `feed.min_candidates` 条候选（默认 2 条，最多 `feed.max_candidates` 条）再交给模型，避免只拿 1 条硬选；每个候选标题后面紧跟自己的封面；按“方向匹配 / 画面细节 / 标题党广告”逐条打分，禁止按列表顺序或点赞高低选；评论必须落到具体画面
- **单实例锁**：同一时刻只跑一轮（`state/run.lock`），避免后台调度和手动跑抢同一个 Chrome 配置目录而崩掉
- 省 token 的四个开关都在代码里，别随手改回去：`llm.thinking` 必须是 `false`（改 true 会多烧 400+ 思考 tokens）、prompt 保持精简（写长会触发思考）、输出不要加"为什么"这类字段、图片 220 宽 + `detail=low`
- `seen` 记录只保留 2 天，否则高门槛下候选池会被自己耗干
- `tools/` 是当初摸路用的调试脚本，留着能复现问题，正常跑不用管

## 关窗口 = 退出（v2）

- 后台在跑的时候叉掉窗口，Chrome 会先弹一句确认（浏览器只给通用文案，改不了字）：确定离开 → 6 秒后停后台调度、关掉管理台服务；点取消 → 什么都不动。
- 刷新（F5 / Ctrl+R）不算退出：页面重新加载会把挂起的退出撤销。
- 后台没在跑时叉窗口不弹确认，6 秒后只把管理台服务关掉。
- 想彻底确认后台是否已停：看 `state\runner.json` 的 `alive`，或 `schtasks /query`、任务管理器里还有没有 `pythonw.exe runner.py`。
