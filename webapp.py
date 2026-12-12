"""大肥鱼抖音助手 · 本地管理台（只用标准库，不额外装依赖）。

启动：双击 管理台.bat，或 E:\\Python\\python.exe webapp.py
地址：http://127.0.0.1:8765
"""
from __future__ import annotations

import hashlib
import ctypes
import json
import os
import re
import subprocess
import threading
import time
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
PY = r"E:\Python\python.exe"
PYW = r"E:\Python\pythonw.exe"
TASK = "DaFeiYu-Douyin"
NO_WINDOW = 0x08000000          # CREATE_NO_WINDOW，避免子进程弹黑窗
_TASK_CACHE = {"data": None, "ts": 0.0}

CONFIG = ROOT / "config.json"
STATE = ROOT / "state" / "state.json"
PEOPLE = ROOT / "state" / "people.json"
BUDGET_DIR = ROOT / "state"
LOG_DIR = ROOT / "logs"
WEB = ROOT / "web"

# 允许从页面改的配置项（白名单，避免误改乱结构）
EDITABLE = {
    ("feed", "source"): str,
    ("feed", "min_likes"): int,
    ("feed", "max_minutes"): float,
    ("feed", "scroll_per_refresh"): int,
    ("feed", "max_candidates"): int,
    ("feed", "only_people"): bool,
    ("feed", "last_resort_top"): bool,
    ("comment", "mention"): str,
    ("comment", "mention_chance"): float,
    ("comment", "daily_limit"): int,
    ("comment", "min_gap_minutes"): int,
    ("comment", "gap_wait_max_minutes"): int,
    ("comment", "post_retries"): int,
    ("comment", "require_one"): bool,
    ("comment", "min_chars"): int,
    ("comment", "max_chars"): int,
    ("comment", "persona"): str,
    ("share", "mode"): str,
    ("risk", "dwell_min"): int,
    ("risk", "dwell_max"): int,
    ("schedule", "mode"): str,
    ("schedule", "interval_hours"): int,
    ("schedule", "times"): str,
    ("llm", "model"): str,
    ("llm", "max_tokens"): int,
    ("llm", "temperature"): float,
    ("budget", "daily_token_limit"): int,
    ("filter", "text"): str,
    ("filter", "include_keywords"): str,
    ("filter", "exclude_keywords"): str,
}

RUN = {"proc": None, "mode": "", "started": "", "returncode": None}

MAIN_LOCK = ROOT / "state" / "run.lock"
MANUAL_FLOOR_MIN = 3      # 和 main.py 保持一致：手动真发 3 分钟硬底线


def last_comment_at() -> datetime | None:
    st = read_json(STATE, {})
    raw = st.get("last_comment_ts")
    if raw:
        try:
            return datetime.fromisoformat(str(raw))
        except Exception:
            pass
    times = []
    for v in (st.get("commented") or {}).values():
        try:
            times.append(datetime.fromisoformat(str(v.get("ts"))))
        except Exception:
            pass
    return max(times) if times else None


def pid_alive(pid: int) -> bool:
    if not pid:
        return False
    try:
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))
        if not h:
            return False
        code = ctypes.c_ulong(0)
        ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
        ctypes.windll.kernel32.CloseHandle(h)
        return code.value == 259
    except Exception:
        return False


def main_run_alive() -> bool:
    """有没有一轮 main.py 正在跑（调度起的、手动起的都算）。"""
    info = read_json(MAIN_LOCK, {})
    pid = int(info.get("pid") or 0)
    if pid:
        return pid_alive(pid)
    try:
        started = datetime.fromisoformat(str(info.get("start")))
        return (datetime.now() - started).total_seconds() < 60 * 180
    except Exception:
        return False


def coerce_value(typ, v):
    """配置值来自 JSON 请求体：bool 千万别用 bool("false")（那是 True）。"""
    if typ is bool:
        if isinstance(v, bool):
            return v
        s = str(v).strip().lower()
        if s in ("1", "true", "yes", "on", "是", "开"):
            return True
        if s in ("0", "false", "no", "off", "否", "关", ""):
            return False
        return bool(v)
    if typ is int:
        return int(float(v))
    if typ is float:
        return float(v)
    return typ(v)

LEAVE = {"at": 0.0}
LEAVE_GRACE = 6.0          # 关窗口后等 6 秒；这 6 秒内页面重新加载（刷新/重开）就撤销


def maybe_cancel_leave() -> bool:
    """页面重新加载时撤销挂起的退出（刷新不该把后台杀掉）。"""
    if LEAVE["at"] and (time.time() - LEAVE["at"]) < LEAVE_GRACE:
        LEAVE["at"] = 0.0
        return True
    return False


def leave_worker(at: float) -> None:
    """确认退出后：先停后台调度（让它把手头这一轮收尾），再关掉管理台服务。"""
    time.sleep(LEAVE_GRACE + 0.2)
    if abs(LEAVE["at"] - at) > 0.01:          # 期间页面又加载了，撤销
        return
    (BUDGET_DIR / "runner.stop").write_text("stop", encoding="utf-8")
    for _ in range(20):
        if not runner_info().get("alive"):
            break
        time.sleep(2)
    pid = runner_info().get("pid")
    if pid and runner_info().get("alive"):
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True,
                       creationflags=NO_WINDOW)
    os._exit(0)


def read_json(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json(p: Path, obj) -> None:
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def person_key(x: dict) -> str:
    """给每条名单一个稳定的 key，昵称-only 的记录也能编辑/删除。"""
    if x.get("key"):
        return str(x["key"])
    seed = str(x.get("douyin_id") or x.get("name") or "")
    return "p_" + hashlib.sha1(seed.encode("utf-8")).hexdigest()[:10]


def normalize_name(s: str) -> str:
    """昵称匹配忽略空格、@、标点和 emoji，避免“昵称后面带个小图标”就对不上。"""
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", str(s or "").casefold())


def load_people() -> list[dict]:
    data = read_json(PEOPLE, {"items": []})
    items = []
    for x in (data.get("items") or []):
        if not (x.get("douyin_id") or x.get("name")):
            continue
        x = dict(x)
        x["key"] = person_key(x)
        items.append(x)
    return items


def find_person(items: list[dict], selector: str) -> dict | None:
    sel = str(selector or "").strip()
    if not sel:
        return None
    for x in items:
        if str(x.get("key") or "") == sel:
            return x
    for x in items:
        if str(x.get("douyin_id") or "").lower() == sel.lower():
            return x
    norm = normalize_name(sel)
    for x in items:
        if norm and normalize_name(x.get("name") or "") == norm:
            return x
    return None


def parse_person_input(raw: str, display_name: str = "") -> tuple[str, str]:
    """输入可以是抖音号、主页链接，也可以是昵称；返回 (douyin_id, 展示名)。"""
    raw = str(raw or "").strip()
    display_name = str(display_name or "").strip()[:40]
    if "douyin.com/user/" in raw:
        did = clean_douyin_id(raw)
        return did, (display_name or did)
    s = raw.lstrip("@").strip()
    if re.fullmatch(r"[A-Za-z0-9_.-]{2,64}", s):
        return s, (display_name or s)
    return "", (display_name or s[:40])


def save_people(items: list[dict]) -> None:
    PEOPLE.parent.mkdir(parents=True, exist_ok=True)
    write_json(PEOPLE, {"items": items})


def clean_douyin_id(raw: str) -> str:
    """支持直接填抖音号，也支持粘贴主页链接；去掉 @ 和空白。"""
    s = str(raw or "").strip().lstrip("@")
    if "douyin.com/user/" in s:
        s = s.split("douyin.com/user/", 1)[1].split("?", 1)[0].strip("/")
    return s.strip()[:64]


def schedule_cfg() -> dict:
    """定时方式：fixed_hours（原样，计划任务每 N 小时整点）/ fixed_times（每天几个点）/ relative（后台调度，打开即跑）。"""
    s = read_json(CONFIG, {}).get("schedule") or {}
    mode = str(s.get("mode") or "fixed_hours")
    if mode not in ("fixed_hours", "fixed_times", "relative"):
        mode = "fixed_hours"
    try:
        hours = max(1, int(s.get("interval_hours") or 2))
    except Exception:
        hours = 2
    times = [t.strip() for t in str(s.get("times") or "").replace("，", ",").split(",") if t.strip()]
    return {"mode": mode, "interval_hours": hours, "times": times}


def _schtasks(args: list[str], timeout: int = 30):
    r = subprocess.run(["schtasks"] + args, capture_output=True, text=True,
                       encoding="utf-8", errors="ignore", timeout=timeout,
                       creationflags=NO_WINDOW)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def douyin_task_names() -> list[str]:
    """列出所有属于这个助手的计划任务（含 fixed_times 的 DaFeiYu-Douyin-0930 这种）。"""
    try:
        r = subprocess.run(["schtasks", "/query", "/fo", "CSV", "/nh"], capture_output=True,
                           text=True, encoding="utf-8", errors="ignore", timeout=40,
                           creationflags=NO_WINDOW)
        names = []
        for line in (r.stdout or "").splitlines():
            parts = [p.strip().strip('"') for p in line.split(",")]
            if parts and parts[0].lstrip("\\").startswith("DaFeiYu-Douyin"):
                names.append(parts[0].lstrip("\\"))
        return sorted(set(names))
    except Exception:
        return []


def apply_schedule() -> dict:
    """按 config 的 schedule 重建计划任务 / 切换模式。只改"怎么跑"，不主动跑，也不主动起后台。"""
    s = schedule_cfg()
    mode = s["mode"]
    removed = douyin_task_names()
    for n in removed:
        _schtasks(["/delete", "/tn", n, "/f"])

    if mode == "relative":
        # 切到后台调度：先把计划任务清掉、后台停掉；什么时候跑由用户点「启动后台」决定
        (BUDGET_DIR / "runner.stop").write_text("stop", encoding="utf-8")
        pid = runner_info().get("pid")
        if pid and runner_info().get("alive"):
            subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True,
                           creationflags=NO_WINDOW)
        _TASK_CACHE.update({"data": None, "ts": 0.0})
        return {"mode": mode, "task_removed": removed,
                "note": "已切到后台调度，没有自动启动；点「启动后台」才会先跑一轮"}

    # 计划任务模式：把后台调度停掉，免得两边一起跑
    (BUDGET_DIR / "runner.stop").write_text("stop", encoding="utf-8")
    pid = runner_info().get("pid")
    if pid and runner_info().get("alive"):
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True,
                       creationflags=NO_WINDOW)

    action = r'cmd /c E:\AI\dafeiyu-douyin\silent_run.bat'
    created = []
    if mode == "fixed_hours":
        ok, msg = _schtasks(["/create", "/tn", TASK, "/tr", action,
                             "/sc", "hourly", "/mo", str(s["interval_hours"]),
                             "/st", "00:00", "/f"])
        if ok:
            created.append(TASK)
        else:
            return {"mode": mode, "error": msg}
    else:  # fixed_times
        for t in s["times"]:
            name = f"{TASK}-{t.replace(':', '')}"
            ok, msg = _schtasks(["/create", "/tn", name, "/tr", action,
                                 "/sc", "daily", "/st", t, "/f"])
            if ok:
                created.append(name)
            else:
                return {"mode": mode, "error": msg, "created": created}
    _TASK_CACHE.update({"data": None, "ts": 0.0})
    return {"mode": mode, "task_removed": removed, "created": created}


def budget_today() -> dict:
    return read_json(BUDGET_DIR / f"budget-{date.today().isoformat()}.json",
                     {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "calls": 0})


def _pid_alive(pid) -> bool:
    """按 PID 直接问系统：这个进程还在不在（心跳文件可能过时）。"""
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(0x1000, False, int(pid))
        if not handle:
            return False
        code = ctypes.c_ulong()
        ok = kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
        kernel32.CloseHandle(handle)
        return bool(ok) and code.value == 259  # STILL_ACTIVE
    except Exception:
        return False


def runner_info() -> dict:
    """后台调度（runner.py）活着没有：看心跳，4 秒一跳、20 秒没跳算停机；再按 PID 复核一次。"""
    st = read_json(BUDGET_DIR / "runner.json", {})
    hb = read_json(BUDGET_DIR / "runner.heartbeat", {})
    alive = False
    pid = hb.get("pid") or st.get("pid")
    try:
        age = (datetime.now() - datetime.fromisoformat(str(hb.get("ts")))).total_seconds()
        alive = bool(pid) and age < 20 and _pid_alive(pid)
    except Exception:
        alive = False
    keys = ("started_at", "last_start", "last_end", "last_code", "next_at",
            "interval_min", "cycles", "dry")
    out = {"alive": alive, "pid": pid}
    for k in keys:
        out[k] = st.get(k)
    return out


def task_info() -> dict:
    """走 PowerShell 拿计划任务状态（无窗口调用 + 缓存，避免页面刷新时反复弹窗）。"""
    global _TASK_CACHE
    now = time.time()
    if _TASK_CACHE["data"] and now - _TASK_CACHE["ts"] < 30:
        return _TASK_CACHE["data"]
    ps = ("$t=Get-ScheduledTask -TaskName '%s' -ErrorAction SilentlyContinue; "
          "if(-not $t){'MISSING'; exit}; $i=Get-ScheduledTaskInfo -TaskName '%s'; "
          "'{0}|{1}|{2}|{3}|{4}' -f $t.State, $i.NextRunTime, $i.LastRunTime, $i.LastTaskResult, "
          "($t.Triggers[0].Repetition.Interval)") % (TASK, TASK)
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                           capture_output=True, text=True, timeout=25,
                           encoding="utf-8", errors="ignore",
                           creationflags=NO_WINDOW)
        out = (r.stdout or "").strip()
    except Exception as e:
        return {"exists": False, "error": str(e)}
    if not out or out.startswith("MISSING"):
        data = {"exists": False}
    else:
        parts = out.split("|")
        while len(parts) < 5:
            parts.append("")
        data = {"exists": True, "enabled": parts[0], "next": parts[1][:19],
                "last": parts[2][:19], "result": parts[3], "interval": parts[4]}
    _TASK_CACHE.update({"data": data, "ts": now})
    return data


def log_tail(name: str = "", lines: int = 200) -> str:
    if name:
        p = LOG_DIR / Path(name).name
    else:
        p = LOG_DIR / "manual-last.out"
        if not p.exists():
            today = LOG_DIR / f"run-{date.today().isoformat()}.log"
            p = today if today.exists() else (LOG_DIR / "cron.out")
    if not p.exists():
        return ""
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""
    return "\n".join(text.splitlines()[-lines:])


def list_logs() -> list[dict]:
    out = []
    if (LOG_DIR / "manual-last.out").exists():
        p = LOG_DIR / "manual-last.out"
        out.append({"name": p.name, "size": p.stat().st_size,
                    "mtime": datetime.fromtimestamp(p.stat().st_mtime).strftime("%m-%d %H:%M")})
    for p in sorted(LOG_DIR.glob("run-*.log"), key=lambda x: x.stat().st_mtime, reverse=True)[:20]:
        out.append({"name": p.name, "size": p.stat().st_size,
                    "mtime": datetime.fromtimestamp(p.stat().st_mtime).strftime("%m-%d %H:%M")})
    for p in sorted(LOG_DIR.glob("posted-*.png"), key=lambda x: x.stat().st_mtime, reverse=True)[:12]:
        out.append({"name": p.name, "size": p.stat().st_size,
                    "mtime": datetime.fromtimestamp(p.stat().st_mtime).strftime("%m-%d %H:%M"),
                    "shot": True})
    return out


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code: int = 200):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path == "/":
            return self._send(200, (WEB / "index.html").read_bytes(), "text/html; charset=utf-8")
        if u.path in ("/logo.png", "/logo.ico", "/logo-app.ico"):
            p = WEB / u.path.lstrip("/")
            if p.exists():
                ctype = "image/png" if p.suffix == ".png" else "image/x-icon"
                return self._send(200, p.read_bytes(), ctype)
            return self._json({"error": "no file"}, 404)
        if u.path == "/api/hello":
            return self._json({"ok": True, "cancelled": maybe_cancel_leave()})
        if u.path == "/api/overview":
            st = read_json(STATE, {"commented": {}, "seen": {}, "last_run": ""})
            b = budget_today()
            cm = st.get("commented") or {}
            today = date.today().isoformat()
            return self._json({
                "now": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "budget": b,
                "limit": (read_json(CONFIG, {}).get("budget") or {}).get("daily_token_limit", 0),
                "comments_total": len(cm),
                "comments_today": sum(1 for v in cm.values() if str(v.get("ts", "")).startswith(today)),
                "last_run": st.get("last_run", ""),
                "task": task_info(),
                "runner": runner_info(),
                "schedule": schedule_cfg(),
                "filter": {"last": st.get("last_filter") or {}},
                "run": {k: (v if k != "proc" else bool(v and v.poll() is None)) for k, v in RUN.items()},
            })
        if u.path == "/api/comments":
            st = read_json(STATE, {"commented": {}})
            items = [{"id": k, **v} for k, v in (st.get("commented") or {}).items()]
            items.sort(key=lambda x: str(x.get("ts", "")), reverse=True)
            return self._json({"items": items})
        if u.path == "/api/config":
            cfg = read_json(CONFIG, {})
            view = {}
            for (sec, key), typ in EDITABLE.items():
                view[f"{sec}.{key}"] = (cfg.get(sec) or {}).get(key)
            return self._json({"config": view})
        if u.path == "/api/people":
            return self._json({"items": load_people()})
        if u.path == "/api/logs":
            return self._json({"logs": list_logs()})
        if u.path == "/api/log":
            return self._json({"text": log_tail(q.get("name", [""])[0], int(q.get("lines", ["300"])[0]))})
        if u.path == "/api/shot":
            p = LOG_DIR / Path(q.get("name", [""])[0]).name
            if not p.exists():
                return self._json({"error": "no file"}, 404)
            return self._send(200, p.read_bytes(), "image/png")
        return self._json({"error": "not found"}, 404)

    def do_POST(self):
        u = urlparse(self.path)
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n) or b"{}") if n else {}

        if u.path == "/api/run":
            if RUN["proc"] and RUN["proc"].poll() is None:
                return self._json({"error": "上一轮还在跑"}, 409)
            if main_run_alive():
                return self._json({"error": "后台调度/上一轮还在跑，等它跑完再点（同时开两个 Chrome 会互相抢）"}, 409)
            if not body.get("dry"):
                last = last_comment_at()
                if last:
                    elapsed = (datetime.now() - last).total_seconds() / 60
                    if elapsed < MANUAL_FLOOR_MIN:
                        allow_at = (last + timedelta(minutes=MANUAL_FLOOR_MIN))
                        return self._json({
                            "error": (f"手动真发有 {MANUAL_FLOOR_MIN} 分钟硬底线：上一条 {elapsed:.1f} 分钟前刚发"
                                      f"（{last:%H:%M}），还要等 {MANUAL_FLOOR_MIN - elapsed:.1f} 分钟，"
                                      f"{allow_at:%H:%M} 之后才能发"),
                            "remain_min": round(MANUAL_FLOOR_MIN - elapsed, 1),
                            "allow_at": allow_at.strftime("%H:%M"),
                        }, 409)
            args = [PY, "main.py"]
            if body.get("dry"):
                args.append("--dry-run")
            else:
                # 手动「真发」允许忽略最短发评间隔；后台定时仍然走间隔，避免连发
                args.append("--force")
            # 输出直接写日志文件：以前用 PIPE + communicate(timeout=1800)，
            # 一轮等间隔超过 30 分钟时读线程超时退出，管道写满会把子进程卡住
            LOG_DIR.mkdir(parents=True, exist_ok=True)
            out_path = LOG_DIR / "manual-last.out"
            out_fh = open(out_path, "w", encoding="utf-8", buffering=1)
            RUN.update({"proc": subprocess.Popen(args, cwd=str(ROOT),
                                                 stdout=out_fh, stderr=subprocess.STDOUT,
                                                 creationflags=NO_WINDOW),
                        "mode": "只挑不发" if body.get("dry") else "真发（忽略间隔）",
                        "started": datetime.now().strftime("%H:%M:%S"), "returncode": None})

            def wait():
                try:
                    RUN["proc"].wait()
                    RUN["returncode"] = RUN["proc"].returncode
                except Exception:
                    pass
                finally:
                    try:
                        out_fh.close()
                    except Exception:
                        pass

            threading.Thread(target=wait, daemon=True).start()
            return self._json({"ok": True})

        if u.path == "/api/leave":
            # 关窗口：先挂起，给 6 秒机会（刷新页面会把它撤掉），到点真停
            LEAVE["at"] = time.time()
            threading.Thread(target=leave_worker, args=(LEAVE["at"],), daemon=True).start()
            return self._json({"ok": True, "grace": LEAVE_GRACE})

        if u.path == "/api/runner":
            act = body.get("action")
            if act == "start":
                if schedule_cfg()["mode"] != "relative":
                    return self._json({"ok": False,
                                       "note": "现在是计划任务模式，后台调度不起作用；要改用「打开就跑」，把参数里的定时方式切成 relative"})
                info = runner_info()
                if info.get("alive"):
                    return self._json({"ok": True, "note": "已经在跑"})
                # 刚点过启动、进程还没写出心跳的这几十秒：拒绝第二次，避免 5 秒倒数又补跑一轮
                starting = BUDGET_DIR / "runner.starting"
                try:
                    if starting.exists() and (time.time() - starting.stat().st_mtime) < 30:
                        return self._json({"ok": True, "note": "刚启动过，这一轮已经排上了，别重复点"})
                except Exception:
                    pass
                try:
                    starting.write_text(str(int(time.time())), encoding="utf-8")
                except Exception:
                    pass
                stop_flag = BUDGET_DIR / "runner.stop"
                try:
                    stop_flag.unlink()
                except Exception:
                    pass
                args = [PYW, "runner.py"]
                if body.get("dry"):
                    args.append("--dry-run")
                defer = str(body.get("deferUntil") or "").strip()
                if defer:
                    # 让后台调度接着原来的节奏走，别因为重启 DSH 就多跑一轮
                    args += ["--defer-until", defer]
                subprocess.Popen(args, cwd=str(ROOT),
                                 creationflags=NO_WINDOW | 0x00000008,
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, close_fds=True)
                return self._json({"ok": True,
                                   "note": (f"已启动，先等到 {defer} 再跑" if defer else "已启动，先跑一轮")})
            if act == "stop":
                (BUDGET_DIR / "runner.stop").write_text("stop", encoding="utf-8")
                # 先让它把手头这一轮跑完（最多等 20 秒），还不退再强杀
                pid = runner_info().get("pid")
                for _ in range(10):
                    if not runner_info().get("alive"):
                        break
                    time.sleep(2)
                if runner_info().get("alive") and pid:
                    subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True,
                                   creationflags=NO_WINDOW)
                return self._json({"ok": True, "note": "已停止"})
            return self._json({"error": "action 不合法"}, 400)

        if u.path == "/api/task":
            act = body.get("action")
            cmd = {"stop": ["/Change", "/TN", TASK, "/DISABLE"],
                   "start": ["/Change", "/TN", TASK, "/ENABLE"],
                   "run": ["/Run", "/TN", TASK],
                   "delete": ["/Delete", "/TN", TASK, "/F"]}.get(act)
            if not cmd:
                return self._json({"error": "action 不合法"}, 400)
            r = subprocess.run(["schtasks"] + cmd, capture_output=True, text=True,
                               encoding="utf-8", errors="ignore", timeout=30,
                               creationflags=NO_WINDOW)
            return self._json({"ok": r.returncode == 0, "out": (r.stdout + r.stderr).strip()})

        if u.path == "/api/people":
            act = str(body.get("action") or "add")
            items = load_people()
            if act == "add":
                raw = str(body.get("input") or body.get("douyin_id") or "")
                supplied_name = str(body.get("nickname") or body.get("name") or "").strip()[:40]
                did, name = parse_person_input(raw, supplied_name)
                if not did and not name:
                    return self._json({"error": "请填昵称、抖音号或主页链接"}, 400)
                if did and any(str(x.get("douyin_id") or "").lower() == did.lower() for x in items):
                    return self._json({"error": "这个抖音号已经在名单里了"}, 409)
                if not did and any(normalize_name(x.get("name") or "") == normalize_name(name)
                                   for x in items):
                    return self._json({"error": "这个昵称已经在名单里了"}, 409)
                person = {
                    "douyin_id": did,
                    "name": name,
                    "enabled": True,
                    "added_at": datetime.now().isoformat(timespec="seconds"),
                }
                person["key"] = person_key(person)
                items.append(person)
                save_people(items)
                return self._json({"ok": True, "items": items})
            selector = str(body.get("key") or body.get("douyin_id") or "")
            person = find_person(items, selector)
            if act == "delete":
                if person:
                    items = [x for x in items if x is not person]
                    save_people(items)
                return self._json({"ok": True, "items": items})
            if act == "toggle":
                if person:
                    person["enabled"] = not bool(person.get("enabled", True))
                    save_people(items)
                return self._json({"ok": True, "items": items})
            if act == "update":
                if not person:
                    return self._json({"error": "这个人不在名单里"}, 404)
                raw = str(body.get("input") or body.get("douyin_id") or "")
                new_name = str(body.get("nickname") or body.get("name") or "").strip()[:40]
                did, name = parse_person_input(raw, new_name)
                if not did and not name:
                    return self._json({"error": "昵称和抖音号不能同时为空"}, 400)
                if did and any(str(x.get("douyin_id") or "").lower() == did.lower() and x is not person
                               for x in items):
                    return self._json({"error": "这个抖音号已经被另一个人占用了"}, 409)
                person["douyin_id"] = did
                person["name"] = name
                person["updated_at"] = datetime.now().isoformat(timespec="seconds")
                save_people(items)
                return self._json({"ok": True, "items": items})
            return self._json({"error": "action 不合法"}, 400)

        if u.path == "/api/config":
            before = schedule_cfg()
            cfg = read_json(CONFIG, None)
            if not isinstance(cfg, dict) or not cfg:
                # 读失败时若照常写回，会把整份配置覆盖成"只剩这次改的几项"
                return self._json({"error": "config.json 读不出来（可能被写坏了），为防覆盖已拒绝保存"}, 500)
            changed = {}
            for k, v in (body.get("values") or {}).items():
                sec, _, key = k.partition(".")
                typ = EDITABLE.get((sec, key))
                if typ is None:
                    continue
                try:
                    val = coerce_value(typ, v)
                except Exception:
                    continue
                cfg.setdefault(sec, {})[key] = val
                changed[k] = val
            write_json(CONFIG, cfg)
            after = schedule_cfg()
            # 只有"怎么跑"真的变了才重排；纯改参数（人设/门槛/token）不碰调度、更不会跑一轮
            need_apply = before["mode"] != after["mode"] or (
                after["mode"] != "relative"
                and (before["interval_hours"] != after["interval_hours"] or before["times"] != after["times"])
            )
            result = apply_schedule() if need_apply else None
            return self._json({"ok": True, "changed": changed, "schedule": result})

        return self._json({"error": "not found"}, 404)


def parent_pid() -> int:
    try:
        return int(os.environ.get("DAFEIYU_PARENT_PID") or 0)
    except Exception:
        return 0


def watch_parent() -> None:
    """只在「被 DSH 插件拉起来」时启用（插件会设 DAFEIYU_PARENT_PID）。

    拉起它的 DSH 一整个退出，就把后台调度收掉、自己也退出：
    这样「页面关了但 DSH 还在」照常跑，「DSH 退干净」就彻底停。
    用 大肥鱼管理台.vbs 单独启动的没有这个环境变量，不受影响。
    """
    pp = parent_pid()
    if pp <= 0:
        return

    def loop():
        while True:
            time.sleep(2)
            if _pid_alive(pp):
                continue
            try:
                (BUDGET_DIR / "runner.stop").write_text("stop", encoding="utf-8")
            except Exception:
                pass
            try:
                info = runner_info()
                pid = info.get("pid")
                if info.get("alive") and pid:
                    subprocess.run(["taskkill", "/PID", str(pid), "/F"],
                                   capture_output=True, creationflags=NO_WINDOW)
            except Exception:
                pass
            os._exit(0)

    threading.Thread(target=loop, daemon=True).start()


def main():
    port = 8765
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    print(f"管理台已启动：http://127.0.0.1:{port}")
    watch_parent()
    srv.serve_forever()


if __name__ == "__main__":
    main()
