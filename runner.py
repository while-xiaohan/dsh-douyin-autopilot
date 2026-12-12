"""大肥鱼 · 常驻调度：打开就跑一轮，之后每 N 小时一轮；关掉再开，从零重新计时。

和旧做法（Windows 计划任务每 2 小时固定钟点触发）的区别：
  - 打开即跑：进程起来先跑一轮，不用等到偶数点；
  - 相对计时：跑完这一轮再数 2 小时，不锁死在 00:00 / 02:00；
  - 退出重开：进程结束=计时作废，下次打开重新跑一轮、重新数 2 小时。

用法：
  启动助手.vbs（无窗口拉起本进程）→ 管理台里看「后台调度」状态
  python runner.py --once --dry-run       # 只跑一轮验证，用后即退
  python runner.py --interval-min 30      # 临时改节奏
停止：管理台点「停止后台」，或直接结束这个进程（会留下 runner.stop 也不影响）
"""
from __future__ import annotations

import argparse
import ctypes
import datetime as dt
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = r"E:\Python\python.exe"
STATE_DIR = ROOT / "state"
LOG_DIR = ROOT / "logs"
RUNNER_STATE = STATE_DIR / "runner.json"
HEARTBEAT = STATE_DIR / "runner.heartbeat"
STOP_FLAG = STATE_DIR / "runner.stop"
RUNNER_LOCK = STATE_DIR / "runner.lock"
MAIN_LOCK = STATE_DIR / "run.lock"
CONFIG = ROOT / "config.json"
CREATE_NO_WINDOW = 0x08000000
STILL_ACTIVE = 259


# ---------- 小工具 ----------

def now() -> dt.datetime:
    return dt.datetime.now()


def read_json(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def pid_alive(pid: int) -> bool:
    """不碰 os.kill（Windows 上非 0 信号会真的杀进程），用 OpenProcess 查。"""
    if not pid:
        return False
    h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
    if not h:
        return False
    code = ctypes.c_ulong(0)
    ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
    ctypes.windll.kernel32.CloseHandle(h)
    return code.value == STILL_ACTIVE


def log(msg: str) -> None:
    line = f"[{now():%m-%d %H:%M:%S}] {msg}"
    try:
        print(line, flush=True)
    except Exception:
        pass
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        with open(LOG_DIR / f"runner-{dt.date.today().isoformat()}.log", "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def interval_minutes(cli_value: float) -> float:
    """节奏优先取 schedule.interval_hours，其次老的 comment.interval_hours，命令行给了就听命令行的。"""
    if cli_value and cli_value > 0:
        return float(cli_value)
    hours = None
    try:
        cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
        hours = float((cfg.get("schedule") or {}).get("interval_hours") or 0) or None
        if hours is None:
            hours = float((cfg.get("comment") or {}).get("interval_hours") or 0) or None
    except Exception:
        hours = None
    return max(1.0, (hours or 2.0) * 60)


def schedule_mode() -> str:
    try:
        return str((json.loads(CONFIG.read_text(encoding="utf-8")).get("schedule") or {}).get("mode") or "fixed_hours")
    except Exception:
        return "fixed_hours"


def main_lock_alive(max_age_min: int = 180) -> bool:
    """main.py 自己的单实例锁：手动跑/调度跑撞同一个 Chrome profile 会失败，这里让路。

    先看锁里的 pid 还活着没有：一轮要等发评间隔、还要补发复核，能跑半小时以上，
    只看时间会把正在跑的那一轮当死锁，接着又拉起一轮去抢 Chrome。
    """
    if not MAIN_LOCK.exists():
        return False
    pid, age = 0, 999
    try:
        info = json.loads(MAIN_LOCK.read_text(encoding="utf-8"))
        pid = int(info.get("pid") or 0)
        started = dt.datetime.fromisoformat(info["start"])
        age = (now() - started).total_seconds() / 60
    except Exception:
        pass
    if pid and pid_alive(pid) and age <= max_age_min:
        return True
    if age > max_age_min or pid:
        try:
            MAIN_LOCK.unlink()
        except Exception:
            pass
        return False
    return True


def wait_for_slot(timeout_min: float = 12) -> str:
    """等 main.py 的锁空出来再跑，别把正在跑的那一轮 Chrome 抢掉。

    返回 ok=轮到我们 | stop=收到停止信号 | busy=锁一直被占着（这一轮先跳过）
    """
    deadline = time.time() + timeout_min * 60
    while time.time() < deadline:
        if STOP_FLAG.exists():
            return "stop"
        if not main_lock_alive():
            return "ok"
        time.sleep(20)
    log("等锁超时，这一轮跳过（不改节奏，等下一轮再试）")
    return "busy"


# ---------- 心跳 ----------

def heartbeat_loop(stop_evt: threading.Event) -> None:
    while not stop_evt.wait(4):
        try:
            write_json(HEARTBEAT, {"pid": os.getpid(), "ts": now().isoformat(timespec="seconds")})
        except Exception:
            pass


# ---------- 跑一轮 ----------

def run_cycle(dry: bool, log_fh) -> int:
    args = [PY, "main.py"] + (["--dry-run"] if dry else [])
    log(f"拉起一轮（{'只挑不发' if dry else '真发'}）")
    proc = subprocess.Popen(args, cwd=str(ROOT), stdout=log_fh, stderr=subprocess.STDOUT,
                            creationflags=CREATE_NO_WINDOW)
    code = proc.wait()
    log(f"这一轮结束，退出码 {code}")
    return code


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="每一轮都只挑不发")
    ap.add_argument("--interval-min", type=float, default=0, help="覆盖节奏（分钟）")
    ap.add_argument("--once", action="store_true", help="只跑一轮就退出（自检用）")
    ap.add_argument("--force", action="store_true", help="忽略定时方式，强行按后台调度跑")
    ap.add_argument("--defer-until", default="", help="启动后先等到这个时间（ISO）再跑第一轮，用于重启时续上原来的节奏")
    a = ap.parse_args()

    if not a.force and schedule_mode() != "relative":
        log(f"当前定时方式是 {schedule_mode()}（计划任务），后台调度不启动")
        return 0

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    # 已有实例在跑就别起第二个（心跳 4 秒一跳，20 秒没跳算死的）
    hb = read_json(HEARTBEAT, {})
    other = int(hb.get("pid") or 0)
    if other and other != os.getpid() and pid_alive(other):
        try:
            age = (now() - dt.datetime.fromisoformat(str(hb.get("ts")))).total_seconds()
        except Exception:
            age = 999
        if age < 20:
            log(f"已有调度进程在跑（pid={other}），本进程退出")
            return 0

    if STOP_FLAG.exists():
        try:
            STOP_FLAG.unlink()
        except Exception:
            pass

    interval = interval_minutes(a.interval_min)
    started = now()
    try:
        defer_until = dt.datetime.fromisoformat(a.defer_until) if a.defer_until else None
    except ValueError:
        log(f"忽略无法解析的 --defer-until：{a.defer_until}")
        defer_until = None
    log(f"调度启动 pid={os.getpid()} 节奏=每 {interval:.0f} 分钟一轮" +
        (f"，先等到 {defer_until:%Y-%m-%d %H:%M:%S} 再跑第一轮" if defer_until else "，先跑一轮再说"))

    stop_evt = threading.Event()
    threading.Thread(target=heartbeat_loop, args=(stop_evt,), daemon=True).start()
    write_json(HEARTBEAT, {"pid": os.getpid(), "ts": started.isoformat(timespec="seconds")})
    write_json(RUNNER_LOCK, {"pid": os.getpid(), "start": started.isoformat(timespec="seconds")})

    cycles = 0
    write_json(RUNNER_STATE, {
        "pid": os.getpid(), "started_at": started.isoformat(timespec="seconds"),
        "interval_min": interval, "dry": bool(a.dry_run), "cycles": 0,
        "last_start": "", "last_end": "", "last_code": None,
        "next_at": defer_until.isoformat(timespec="seconds") if defer_until else "",
    })

    log_path = LOG_DIR / f"runner-{dt.date.today().isoformat()}.log"
    code = 0
    try:
        with open(log_path, "a", encoding="utf-8") as fh:
            if defer_until and now() < defer_until:
                log(f"续接原节奏，等到 {defer_until:%Y-%m-%d %H:%M:%S} 再跑")
                while now() < defer_until:
                    if STOP_FLAG.exists():
                        log("等待期间收到停止信号")
                        return 0
                    time.sleep(5)
            while True:
                if STOP_FLAG.exists():
                    log("收到停止信号，不再开新一轮")
                    break
                slot = wait_for_slot()
                if slot == "stop":
                    log("收到停止信号，不再开新一轮")
                    break
                if slot == "busy":
                    # 手动/别的一轮还在跑：只跳过这一次，别把整个后台调度退出
                    nxt = now() + dt.timedelta(minutes=5)
                    log(f"这一轮跳过，{nxt:%H:%M} 再试")
                    while now() < nxt:
                        if STOP_FLAG.exists():
                            break
                        time.sleep(5)
                    if STOP_FLAG.exists():
                        break
                    continue
                cycles += 1
                t0 = now().isoformat(timespec="seconds")
                write_json(RUNNER_STATE, {
                    "pid": os.getpid(), "started_at": started.isoformat(timespec="seconds"),
                    "interval_min": interval, "dry": bool(a.dry_run), "cycles": cycles - 1,
                    "last_start": t0, "last_end": "", "last_code": None, "next_at": "",
                })
                code = run_cycle(a.dry_run, fh)
                t1 = now()
                nxt = t1 + dt.timedelta(minutes=interval) if not a.once else None
                write_json(RUNNER_STATE, {
                    "pid": os.getpid(), "started_at": started.isoformat(timespec="seconds"),
                    "interval_min": interval, "dry": bool(a.dry_run), "cycles": cycles,
                    "last_start": t0, "last_end": t1.isoformat(timespec="seconds"),
                    "last_code": code,
                    "next_at": nxt.isoformat(timespec="seconds") if nxt else "",
                })
                if a.once:
                    log("--once：跑完这一轮就退出")
                    break
                log(f"下一轮 {nxt:%H:%M}（{interval:.0f} 分钟后）")
                while now() < nxt:
                    if STOP_FLAG.exists():
                        break
                    time.sleep(5)
    finally:
        stop_evt.set()
        for p in (HEARTBEAT, RUNNER_LOCK, STOP_FLAG):
            try:
                p.unlink()
            except Exception:
                pass
        # 退出就把"下一轮"清空：界面显示后台没开，重开时从零重新计时
        try:
            st = read_json(RUNNER_STATE, {})
            st.update({"next_at": "", "cycles": cycles})
            write_json(RUNNER_STATE, st)
        except Exception:
            pass
        log(f"调度退出（共跑 {cycles} 轮，最后退出码 {code}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
