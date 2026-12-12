"""抖音网页版自动化（patchright 反检测版）。

只有一条路径是稳的：视频详情页 + 右侧「推荐视频」列表。
搜索页会跳验证码，精选网格拿不到链接，都放弃。
"""
from __future__ import annotations

import base64
import json
import os
import random
import re
import subprocess
import time
from pathlib import Path

from patchright.sync_api import sync_playwright, TimeoutError as PWTimeout

COOKIE_NAMES = ("sessionid", "sessionid_ss", "sid_tt")

JS_CARDS = """() => {
  const map = new Map();
  for (const a of document.querySelectorAll('a[href*="/video/"]')) {
    const m = (a.getAttribute('href') || '').match(/video\\/(\\d+)/);
    if (!m) continue;
    const id = m[1];
    const rec = map.get(id) || {id, cover: '', title: '', likes: '', text: ''};
    const img = a.querySelector('img');
    if (img && !rec.cover) rec.cover = img.currentSrc || img.src || '';
    const txt = (a.innerText || '').trim();
    if (!img && txt && !rec.title) rec.title = txt;
    if (!rec.text) {
      let box = a;
      for (let i = 0; i < 3 && box.parentElement; i++) box = box.parentElement;
      rec.text = (box.innerText || '').slice(0, 260);
    }
    map.set(id, rec);
  }
  return Array.from(map.values());
}"""

JS_CAPTION = """() => {
  const sels = ['[data-e2e="video-desc"]', '[data-e2e="feed-video-desc"]',
                'div[data-e2e="detail-video-info"]', 'h1'];
  for (const s of sels) {
    const e = document.querySelector(s);
    if (e && e.innerText.trim()) return e.innerText.trim().slice(0, 200);
  }
  const meta = document.querySelector('meta[property="og:description"]');
  return meta ? (meta.getAttribute('content') || '').slice(0, 200) : '';
}"""


def _fmt_num(n: int) -> str:
    """9018049 -> 901.8万；6327043 -> 632.7万"""
    if n >= 100000000:
        return f"{n / 100000000:.1f}亿"
    if n >= 10000:
        return f"{n / 10000:.1f}万"
    return str(n)


class DouyinSession:
    def __init__(self, cfg: dict, headless: bool = False):
        self.cfg = cfg
        rt = cfg["runtime"]
        self.headless = bool(headless)
        self.profile_dir = (Path(__file__).resolve().parent.parent / rt["profile_dir"]).resolve()
        self.page_timeout = int(rt.get("page_timeout", 45000))
        self.slow = int(rt.get("slow_mo", 100))
        self._pw = self._ctx = None
        self.page = None
        self.last_mentions_ok = 0
        self.last_comment_cid = ""
        self.last_share_names: list[str] = []

    def _profile_chrome_alive(self, key: str) -> bool:
        cmd = (
            "$k=$env:DAFEIYU_PROFILE.ToLower(); "
            "(Get-CimInstance Win32_Process -Filter \"Name='chrome.exe'\" | "
            "Where-Object { $_.CommandLine -and $_.CommandLine.ToLower().Contains($k) }).Count"
        )
        try:
            r = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd],
                env={**os.environ, "DAFEIYU_PROFILE": key},
                capture_output=True, timeout=25, text=True,
            )
            return (r.stdout or "").strip() not in ("", "0")
        except Exception:
            return False

    def _kill_stale_chrome(self) -> None:
        """上一轮 Chrome 没退干净再开一个会抢同一 profile，报 Target page/context has been closed。
        所以每轮开始前把带本 profile 的 chrome 清掉，并等它真正释放锁。"""
        key = str(self.profile_dir).lower()
        cmd = (
            "$k=$env:DAFEIYU_PROFILE.ToLower(); "
            "Get-CimInstance Win32_Process -Filter \"Name='chrome.exe'\" | "
            "Where-Object { $_.CommandLine -and $_.CommandLine.ToLower().Contains($k) } | "
            "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
        )
        try:
            subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd],
                env={**os.environ, "DAFEIYU_PROFILE": key},
                capture_output=True, timeout=25,
            )
        except Exception:
            pass
        for _ in range(12):
            if not self._profile_chrome_alive(key):
                break
            time.sleep(0.5)
        time.sleep(0.6)

    def __enter__(self):
        self._kill_stale_chrome()
        self._pw = sync_playwright().start()
        sandbox = bool(self.cfg["runtime"].get("chromium_sandbox", True))
        for attempt in range(2):
            try:
                self._ctx = self._pw.chromium.launch_persistent_context(
                    user_data_dir=str(self.profile_dir),
                    headless=self.headless,
                    channel=self.cfg["runtime"].get("browser") or "chrome",
                    slow_mo=self.slow,
                    viewport={"width": 1280, "height": 900},
                    locale="zh-CN",
                    chromium_sandbox=sandbox,
                )
                break
            except Exception:
                if attempt == 1:
                    raise
                self._kill_stale_chrome()
                time.sleep(2)
        self._ctx.set_default_timeout(self.page_timeout)
        self.page = self._ctx.pages[0] if self._ctx.pages else self._ctx.new_page()
        return self

    def __exit__(self, *exc):
        try:
            if self._ctx:
                self._ctx.close()
        finally:
            if self._pw:
                self._pw.stop()

    # ---------- 基础 ----------
    def logged_in(self) -> bool:
        names = {c["name"] for c in self._ctx.cookies()}
        return any(n in names for n in COOKIE_NAMES)

    def wait_login(self, timeout: int = 600) -> bool:
        """扫码登录用：一直等你扫完（每 5 秒查一次 cookie），最多等 timeout 秒。"""
        if self.page and "douyin.com" not in (self.page.url or ""):
            try:
                self.page.goto("https://www.douyin.com/", wait_until="domcontentloaded",
                               timeout=self.page_timeout)
            except Exception:
                pass
        end = time.time() + max(30, int(timeout))
        while time.time() < end:
            try:
                if self.logged_in():
                    return True
            except Exception:
                pass
            time.sleep(5)
        return False

    def shot(self, name: str) -> str:
        p = Path(__file__).resolve().parent.parent / "logs" / f"{name}-{time.strftime('%Y%m%d-%H%M%S')}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.page.screenshot(path=str(p))
        except Exception:
            pass
        return str(p)

    def dismiss(self) -> None:
        for text in ("取消", "我知道了", "知道了", "稍后再说", "以后再说"):
            try:
                b = self.page.get_by_text(text, exact=True)
                if b.count():
                    b.first.click(timeout=2000)
                    time.sleep(random.uniform(0.8, 1.6))
            except Exception:
                continue

    def open_video(self, vid: str) -> None:
        self.page.goto(f"https://www.douyin.com/video/{vid}", wait_until="load", timeout=self.page_timeout)
        time.sleep(random.uniform(4, 6))
        self.dismiss()
        self.page.mouse.move(random.randint(300, 900), random.randint(200, 500))
        time.sleep(random.uniform(0.6, 1.2))

    JS_COMMENT_TEXT = """(need) => {
      const H=innerHeight, W=innerWidth;
      const q = (need||'').replace(/\\s+/g,'');
      if (!q) return false;
      for (const e of document.querySelectorAll('div,span,p')) {
        if (e.childElementCount) continue;
        const t=(e.innerText||'').replace(/\\s+/g,'');
        if (!t || t.indexOf(q) < 0) continue;
        const r=e.getBoundingClientRect();
        if (r.height < 8 || r.height > 160) continue;
        if (r.left < W * 0.52) continue;          // 只看右侧评论区列，视频标题/弹幕不算
        if (r.top < H * 0.06 || r.top > H * 0.99) continue;
        return true;
      }
      return false;
    }"""

    JS_COMMENT_ITEMS = """() => {
      const W=innerWidth;
      let n=0;
      for (const e of document.querySelectorAll(
          '[data-e2e="comment-item"], [class*="comment-item"], [class*="commentItem"]')) {
        const r=e.getBoundingClientRect();
        if (r.width > 0 && r.left > W * 0.52) n++;
      }
      return n;
    }"""

    def _comment_visible(self, need: str) -> bool:
        try:
            return bool(self.page.evaluate(self.JS_COMMENT_TEXT, need))
        except Exception:
            return False

    def _comment_items(self) -> int:
        """当前页评论区有没有渲染出来（0 表示评论区没加载，复核就无从谈起）。"""
        try:
            return int(self.page.evaluate(self.JS_COMMENT_ITEMS) or 0)
        except Exception:
            return 0

    def wait_comment_panel(self, timeout: float = 10.0) -> int:
        """等评论区渲染出来（刚打开视频那几秒经常还是空的）。"""
        end = time.time() + timeout
        n = 0
        while time.time() < end:
            n = self._comment_items()
            if n > 0:
                return n
            time.sleep(0.6)
        return n

    def _body_text(self) -> str:
        """整页可见文字（去空白），用来做发布复核。

        之前只在「右半屏 + 单行小元素」里找，抖音滚动后评论区会变成整页宽度／
        或只在页面底部懒加载，窄口径必然扑空，于是把发成功的评论误判成失败、
        进而重复补发。
        """
        try:
            return re.sub(r"\s+", "", self.page.evaluate("() => document.body.innerText"))
        except Exception:
            return ""

    def comments_contain(self, text: str, pages: int = 8) -> bool:
        """在当前视频页找这段评论是否真的出现了（滚页面把评论区拉出来）。

        比对时统一去掉空白；先用整句，短句不够独特时再用结尾 16 个字兜底
        （抖音可能把长评论折叠成「展开」，整句就匹配不上）。
        """
        page = self.page
        raw = re.sub(r"\s+", "", str(text or ""))
        if len(raw) < 6:
            return False
        needles = [raw]
        if len(raw) > 16:
            needles.append(raw[-16:])
        w, h = self._vh()

        def hit() -> bool:
            body = self._body_text()
            return any(n in body for n in needles)

        for _ in range(max(1, pages)):
            if hit():
                return True
            # 滚页面本身（评论区在视频下方，会懒加载）
            page.mouse.move(w * 0.5, h * 0.86)
            page.mouse.wheel(0, 700)
            time.sleep(random.uniform(0.9, 1.4))
        return hit()

    def scroll_sidebar(self, times: int = 3) -> None:
        """把右侧推荐栏往下滚，加载更多候选。"""
        w, h = self._vh()
        for _ in range(max(0, times)):
            self.page.mouse.move(w * 0.85, h * 0.75)
            self.page.mouse.wheel(0, 900)
            time.sleep(random.uniform(1.6, 2.4))

    # ---------- 采集 ----------
    def candidates(self) -> list[dict]:
        """右侧「推荐视频」列表：id、封面、点赞数、标题。
        卡片文本顺序是 时长 → 标题 → 点赞 → 作者，取最后一个「万/亿」值最稳（标题里的数字不会误伤）。
        """
        raw = self.page.evaluate(JS_CARDS)
        out = []
        for c in raw:
            title = (c.get("title") or "").strip()
            title = re.sub(r"^(\d{2}:)?\d{2}:\d{2}(播放中)?\s*", "", title)
            title = re.sub(r"^付费\s*", "", title)
            title = title.split("\n")[0].strip()

            text = re.sub(r"付费", "", c.get("text") or "")
            text = re.sub(r"\d{2}:\d{2}(播放中)?", " ", text)
            likes = ""
            wn = re.findall(r"(\d+(?:\.\d+)?万)", text)
            if wn:
                likes = wn[-1]
            else:
                plain = [x for x in re.findall(r"\b(\d{3,})\b", text)]
                if plain:
                    likes = plain[-1]
            out.append({"id": c["id"], "cover": c.get("cover") or "",
                        "likes": likes, "title": title[:70]})
        return out

    def harvest(self, seed: str, hops: int = 1, scroll: int = 2) -> list[dict]:
        """从 seed 视频页进推荐流，再点其中一条继续扩散，合并候选（去重）。"""
        seen: dict[str, dict] = {}

        def take():
            self.scroll_sidebar(scroll)
            for c in self.candidates():
                if c["id"] not in seen and c["title"]:
                    seen[c["id"]] = c

        self.open_video(seed)
        take()
        for _ in range(max(0, hops)):
            pool = [c for c in seen.values() if c["id"] != seed]
            if not pool:
                break
            nxt = random.choice(pool)["id"]
            self.open_video(nxt)
            take()
        return list(seen.values())

    # ---------- 首页/精选批量采集 ----------
    def collect_home_feed(self, scrolls: int = 8, wait: float = 2.5,
                          source: str = "home") -> list[dict]:
        """只做批量首页筛选：进推荐首页/精选页，滑几屏，读接口里的真实点赞数。

        不逐条点开视频；满 250 万赞的才进候选，最后由模型挑一条再打开。
        一次调用 = 一页；没有达标视频时由 main.py 重新调用（相当于刷新首页继续找）。
        """
        page = self.page
        got: list[dict] = []

        def on_resp(r):
            u = r.url
            if "feed" not in u and "related" not in u:
                return
            try:
                body = r.text()
            except Exception:
                return
            if '"aweme_list"' not in body:
                return
            try:
                data = json.loads(body)
            except Exception:
                return
            for it in data.get("aweme_list") or []:
                aid = str(it.get("aweme_id") or "")
                if not aid:
                    continue
                st = it.get("statistics") or {}
                cov = ((it.get("video") or {}).get("cover") or {}).get("url_list") or []
                desc = (it.get("desc") or "").replace("\n", " ").strip()
                au = it.get("author") or {}
                got.append({
                    "id": aid,
                    "title": desc[:70],
                    "digg": int(st.get("digg_count") or 0),
                    "likes": _fmt_num(int(st.get("digg_count") or 0)),
                    "cover": cov[0] if cov else "",
                    "author_id": str(au.get("unique_id") or au.get("short_id") or ""),
                    "author_name": str(au.get("nickname") or ""),
                })

        page.on("response", on_resp)
        try:
            url = "https://www.douyin.com/" if source == "home" else "https://www.douyin.com/jingxuan"
            try:
                current = page.url or ""
                if source == "home":
                    # 「推荐」页 reload 会被重定向回精选，所以每次都点左侧「推荐」重新拉一批
                    if "recommend=1" not in current:
                        page.goto(url, wait_until="domcontentloaded", timeout=self.page_timeout)
                        time.sleep(1.5)
                    page.get_by_text("推荐", exact=True).first.click(timeout=10000)
                    time.sleep(1.5)
                else:
                    same = "douyin.com/jingxuan" in current
                    if same:
                        page.reload(wait_until="domcontentloaded", timeout=self.page_timeout)
                    else:
                        page.goto(url, wait_until="domcontentloaded", timeout=self.page_timeout)
            except Exception as e:
                print(f"[feed] {source} 原地刷新/加载没等到 load（继续）: {e}", flush=True)
            deadline = time.time() + 45
            while time.time() < deadline and len(got) < 8:
                time.sleep(0.8)
            time.sleep(random.uniform(2.0, 3.5))
            self.dismiss()
            for _ in range(max(1, scrolls)):
                page.mouse.wheel(0, random.randint(700, 1000))
                time.sleep(wait + random.uniform(0.6, 1.5))
            # 滑到底后再等一小会儿，让最后一屏接口回来
            time.sleep(random.uniform(1.2, 2.0))
        finally:
            try:
                page.remove_listener("response", on_resp)
            except Exception:
                pass

        uniq: dict[str, dict] = {}
        for c in got:
            uniq.setdefault(c["id"], c)
        return list(uniq.values())

    # ---------- 推荐流（竖屏） ----------
    def collect_feed(self, scrolls: int = 3, wait: float = 2.5) -> list[dict]:
        """自己刷「推荐」竖屏流，从接口拿真实点赞数。
        接口：/aweme/v1/web/tab/feed/（或 module/feed），字段 statistics.digg_count。
        """
        page = self.page
        got: list[dict] = []

        def on_resp(r):
            u = r.url
            if "feed" not in u and "related" not in u:
                return
            try:
                body = r.text()
            except Exception:
                return
            if '"aweme_list"' not in body:
                return
            try:
                data = json.loads(body)
            except Exception:
                return
            for it in data.get("aweme_list") or []:
                aid = str(it.get("aweme_id") or "")
                if not aid:
                    continue
                st = it.get("statistics") or {}
                cov = ((it.get("video") or {}).get("cover") or {}).get("url_list") or []
                desc = (it.get("desc") or "").replace("\n", " ").strip()
                got.append({"id": aid, "title": desc[:70],
                            "digg": int(st.get("digg_count") or 0),
                            "likes": _fmt_num(int(st.get("digg_count") or 0)),
                            "cover": cov[0] if cov else ""})

        page.on("response", on_resp)

        def wait_loaded(min_cards: int = 1, timeout: float = 40.0) -> int:
            """抖音首屏现在要 20~30 秒才出内容，固定 sleep 会扑空（只剩精选页那十来张低赞卡片）。
            等到网格里出现 min_cards 张卡片、或推荐接口已经回来为止。"""
            t_end = time.time() + timeout
            n = 0
            while time.time() < t_end:
                try:
                    n = page.evaluate("document.querySelectorAll('a[href*=\"/video/\"]').length")
                except Exception:
                    n = 0
                if n >= min_cards or len(got) >= 8:
                    return n
                time.sleep(0.8)
            return n

        # 1) 精选网格页也吃一份（长视频热度普遍高）
        try:
            page.goto("https://www.douyin.com/jingxuan", wait_until="domcontentloaded", timeout=self.page_timeout)
        except Exception as e:
            print(f"[feed] 精选页 goto 没等到 load（继续作为内容已到）: {e}", flush=True)
        n_grid = wait_loaded(min_cards=6, timeout=45)
        print(f"[feed] 精选页卡片 {n_grid} 张 / 接口 {len(got)} 条", flush=True)
        time.sleep(random.uniform(2, 3))
        self.dismiss()
        for _ in range(2):
            page.mouse.wheel(0, random.randint(600, 900))
            time.sleep(random.uniform(1.5, 2.5))

        # 2) 竖屏推荐流，靠它"自己刷"
        try:
            page.goto("https://www.douyin.com/?recommend=1", wait_until="domcontentloaded", timeout=self.page_timeout)
        except Exception as e:
            print(f"[feed] 推荐页 goto 没等到 load（继续）: {e}", flush=True)
        n_feed = wait_loaded(min_cards=1, timeout=40)
        print(f"[feed] 推荐页卡片 {n_feed} 张 / 接口 {len(got)} 条", flush=True)
        time.sleep(random.uniform(2.5, 4))
        self.dismiss()
        if "/jingxuan" in page.url:
            try:
                page.locator('a:has-text("推荐")').first.click(timeout=8000)
                wait_loaded(min_cards=1, timeout=30)
                time.sleep(random.uniform(3, 4))
            except Exception:
                pass

        # 推荐接口一直没回来的话，重载一次再等（慢网/首屏白屏时靠它救回来）
        if len(got) < 6:
            print("[feed] 接口太少，重载再加等一轮", flush=True)
            try:
                page.reload(wait_until="domcontentloaded", timeout=self.page_timeout)
                wait_loaded(min_cards=1, timeout=40)
                self.dismiss()
            except Exception:
                pass

        for i in range(max(1, scrolls)):
            page.mouse.wheel(0, random.randint(700, 1000))
            time.sleep(wait + random.uniform(0.5, 1.5))

        uniq: dict[str, dict] = {}
        for c in got:
            uniq.setdefault(c["id"], c)
        return list(uniq.values())

    def caption(self) -> str:
        try:
            return self.page.evaluate(JS_CAPTION)
        except Exception:
            return ""

    def cover_data_url(self, url: str) -> str:
        """封面转 data URL：页面内 fetch 被 CORS 挡，改走 ctx.request（带 cookie + Referer）。
        下载后压到宽 220 / q65 —— 原图 330 宽一张约 1300 tokens，压完约 200-300。"""
        if not url:
            return ""
        try:
            r = self._ctx.request.get(url, headers={"Referer": "https://www.douyin.com/"})
            if not r.ok:
                return ""
            b = r.body()
            if len(b) < 1000:
                return ""
            try:
                from io import BytesIO

                from PIL import Image
                im = Image.open(BytesIO(b)).convert("RGB")
                w = 220
                if im.width > w:
                    im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
                buf = BytesIO()
                im.save(buf, "JPEG", quality=65, optimize=True)
                b = buf.getvalue()
            except Exception:
                pass
            return "data:image/jpeg;base64," + base64.b64encode(b).decode()
        except Exception:
            return ""

    # ---------- 发布 ----------
    def _vh(self):
        vp = self.page.viewport_size or {"width": 1280, "height": 900}
        return vp["width"], vp["height"]

    MENTION_CARDS_JS = """() => {
      const box = document.querySelector('.atBox-inner-container');
      if (!box) return [];
      return [...box.children].map(c => {
        const r = c.getBoundingClientRect();
        return {t: (c.innerText || '').trim().replace(/\\n/g, ' '),
                x: Math.round(r.left + r.width / 2),
                y: Math.round(r.top + r.height / 2),
                w: Math.round(r.width), h: Math.round(r.height)};
      }).filter(c => c.w > 60 && c.h > 30);
    }"""

    MENTION_SPANS_JS = """() => [...document.querySelectorAll('.douyin_mention_word')]
        .map(s => (s.innerText || '').trim())"""

    @staticmethod
    def _norm_name(s: str) -> str:
        return re.sub(r"[\s|@·•.\-]", "", str(s or "")).lower()

    def _mention_cards(self) -> list[dict]:
        try:
            return list(self.page.evaluate(self.MENTION_CARDS_JS) or [])
        except Exception:
            return []

    def _mention_box(self):
        try:
            return self.page.evaluate("""() => {
              const b = document.querySelector('.atBox-inner-container');
              if (!b) return null;
              const r = b.getBoundingClientRect();
              return {x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2)};
            }""")
        except Exception:
            return None

    def _mention_spans(self) -> list[str]:
        try:
            return list(self.page.evaluate(self.MENTION_SPANS_JS) or [])
        except Exception:
            return []

    def _pick_card(self, cards: list[dict], name: str):
        """只认昵称完全一致的那张卡：近似的人（江川川川川. 之类）宁可不点。"""
        target = self._norm_name(name)
        if not target:
            return None
        for c in cards:
            if self._norm_name(c.get("t")) == target:
                return c
        return None

    def _insert_mention(self, name: str) -> bool:
        """输入 @ + 昵称关键字，在弹层卡片里点「昵称完全一致」的那个人。

        弹层是横向卡片网格（.atBox-inner-container），相似昵称一大堆
        （江川川川川. / 江川川💤 / 钱江川川…），按相似度点必然点错人；
        现在只认完全一致的那张，找不到就跳过，绝不乱 @ 陌生人。
        """
        page = self.page
        before_spans = len(self._mention_spans())
        key = re.sub(r"[^\w\u4e00-\u9fff]", "", name)[:6] or name[:2]
        try:
            # 一次性把「@+关键字」打进去：分两次打时，第二个人常常出现
            # 弹层已经打开却不刷新过滤结果，最后只留下一串纯文本「@昵称」。
            page.keyboard.type("@" + key, delay=random.randint(80, 120))
            time.sleep(random.uniform(1.8, 2.4))

            pick = None
            for idx in range(10):
                cards = self._mention_cards()
                pick = self._pick_card(cards, name)
                if os.environ.get("DAFEIYU_MENTION_DEBUG"):
                    print(f"  [dbg] poll{idx} cards={len(cards)} head={[c['t'] for c in cards][:4]}", flush=True)
                if pick:
                    break
                time.sleep(0.7)
            if not pick:
                for _ in range(4):
                    box = self._mention_box()
                    if not box:
                        break
                    page.mouse.move(box["x"], box["y"])
                    page.mouse.wheel(0, 600)
                    time.sleep(random.uniform(0.8, 1.1))
                    pick = self._pick_card(self._mention_cards(), name)
                    if pick:
                        break

            if not pick:
                print(f"[mention] 弹层里没有昵称完全一致的「{name}」，这轮跳过", flush=True)
                return False

            page.mouse.click(pick["x"], pick["y"])
            time.sleep(random.uniform(1.0, 1.5))
            spans = self._mention_spans()
            if len(spans) > before_spans and any(name[:2] in s for s in spans):
                return True
            return False
        except Exception:
            return False

    def _editor_text(self) -> str:
        try:
            return self.page.evaluate(
                "() => { const e=document.querySelector('.public-DraftEditor-content');"
                " return e ? e.innerText : ''; }")
        except Exception:
            return ""

    def _clear_editor(self) -> None:
        """清空评论编辑器（连按两轮，Draft.js 有时第一轮清不干净）。"""
        page = self.page
        try:
            for _ in range(2):
                page.keyboard.press("Control+A")
                page.keyboard.press("Backspace")
                time.sleep(0.25)
        except Exception:
            pass

    def _insert_mentions(self, names: list[str]) -> int:
        """在一句评论里连续 @ 多个人。

        踩过的坑：第二个人弹层没出来时，退格会把第一个人已选中的 @ 一起删坏，
        变成普通文字「@昵称」（对方收不到提醒）。所以现在不原地打补丁，
        而是整段清空重来：最多重排 3 轮，全部选中才算成。
        """
        clean_names = [str(n or "").strip().lstrip("@").strip() for n in names]
        clean_names = [n for n in clean_names if n]
        if not clean_names:
            return 0

        for round_no in range(3):
            self._clear_editor()
            try:
                self.page.locator(".public-DraftEditor-content").first.click()
                self.page.keyboard.press("End")
                time.sleep(random.uniform(0.4, 0.7))
            except Exception:
                pass
            ok = True
            for name in clean_names:
                try:
                    self.page.locator(".public-DraftEditor-content").first.click()
                    self.page.keyboard.press("End")
                    time.sleep(random.uniform(0.3, 0.6))
                except Exception:
                    pass
                if not self._insert_mention(name):
                    print(f"[mention] @ 弹层没点中「{name}」（第 {round_no + 1} 轮重排）", flush=True)
                    ok = False
                    break
                self.page.keyboard.type(" ", delay=80)   # 选中后补空格，避免和下一个人粘连
                time.sleep(random.uniform(0.3, 0.6))
            if ok and len(self._mention_spans()) >= len(clean_names):
                break
            time.sleep(random.uniform(0.8, 1.2))

        # 以编辑器里真实存在的 mention chip 为准回算，不把纯文本当成功
        spans = self._mention_spans()
        done = sum(1 for n in clean_names if any(n[:2] in s for s in spans))
        if done < len(clean_names):
            print(f"[mention] 只选中 {done}/{len(clean_names)} 个（{spans}）", flush=True)
        return done

    SEND_JS = """() => {
      const ed = document.querySelector('.public-DraftEditor-content');
      if (!ed) return null;
      const r = ed.getBoundingClientRect();
      let best = null;
      for (const e of document.querySelectorAll('div,span,button,svg')) {
        const b = e.getBoundingClientRect();
        if (b.width === 0 || b.width > 60 || b.height > 60) continue;
        if (b.top < r.top - 14 || b.bottom > r.top + 44) continue;   // 只认评论输入条这一行
        if (b.left < r.right) continue;                              // 在输入框右边
        if (b.left > r.right + 200) continue;
        if (best === null || b.left > best.left) best = b;
      }
      if (!best) return null;
      return {x: best.left + best.width / 2, y: best.top + best.height / 2};
    }"""

    def _send_point(self):
        """发送箭头的位置：从 DOM 取（评论条最右边那个小图标）。

        之前兜底写死 (0.738W, 0.941H)，实际按钮在 0.848H，点下去落到评论列表里，
        所以每次都“点了没反应”。
        """
        try:
            p = self.page.evaluate(self.SEND_JS)
        except Exception:
            p = None
        if p:
            return float(p["x"]), float(p["y"])
        w, h = self._vh()
        return w * 0.734, h * 0.848

    def _editor_and_send_point(self):
        """返回评论编辑器 bbox，以及发送按钮的估算坐标。

        之前写死 (0.739W, 0.844H)，实测发送按钮在 (0.738W, 0.941H)，
        所以一直点在视频画面上、评论留在编辑器里。现在从编辑器 bbox 推。
        """
        page = self.page
        w, h = self._vh()
        box = page.locator(".public-DraftEditor-content").first.bounding_box()
        if not box:
            return None
        # 输入框容器的宽度比 Draft 文本区大（右边还有发送按钮），找最近的宽容器
        try:
            outer = page.evaluate("""() => {
              const e=document.querySelector('.public-DraftEditor-content');
              let p=e, best=null;
              for(let i=0;i<8 && p;i++,p=p.parentElement){
                const r=p.getBoundingClientRect();
                if(r.width>=innerWidth*0.62 && r.width<=innerWidth*0.95 && r.height>=36 && r.height<=90){
                  best={x:r.x,y:r.y,width:r.width,height:r.height};
                  break;   // 最近的宽容器就是评论输入条
                }
              }
              return best;
            }""")
        except Exception:
            outer = None
        if outer:
            sx = min(w - 14, outer["x"] + outer["width"] + 25)
            sy = outer["y"] + outer["height"] / 2
        else:
            sx = min(w - 14, box["x"] + box["width"] + 25)
            sy = box["y"] + min(16, box["height"] / 3)
        # 极端情况下位置异常时，用实测比例兜底
        if sx < w * 0.68 or sy < h * 0.80:
            sx, sy = w * 0.738, h * 0.941
        return box, (sx, sy)

    def post_comment(self, text: str, mention: str | list[str] = "",
                     verify_vid: str = "") -> tuple[bool, str]:
        """实测可用路径：先点底部评论区，挂载 Draft.js 编辑器，再按编辑器位置点发送。"""
        page = self.page
        w, h = self._vh()
        self.last_mentions_ok = 0
        self.last_comment_cid = ""
        try:
            if page.locator(".public-DraftEditor-content").count() == 0:
                # 评论区在页面最底部，之前 0.855H 点到了视频画面
                page.mouse.click(w * 0.46, h * 0.94)
                time.sleep(random.uniform(1.8, 2.8))
            if page.locator(".public-DraftEditor-content").count() == 0:
                # 再尝试点“留下你的精彩评论”提示文字
                try:
                    hint = page.get_by_text("留下你的精彩评论", exact=False)
                    if hint.count():
                        hint.first.click()
                        time.sleep(random.uniform(1.5, 2.2))
                except Exception:
                    pass
            if page.locator(".public-DraftEditor-content").count() == 0:
                return False, "评论框没挂载 " + self.shot("no-box")

            page.locator(".public-DraftEditor-content").first.click()
            time.sleep(random.uniform(0.5, 0.9))

            if isinstance(mention, (list, tuple)):
                mentions = [str(x or "").strip().lstrip("@").strip() for x in mention]
            else:
                mentions = [x.strip().lstrip("@").strip()
                            for x in re.split(r"[,，、;；\n]+", str(mention or ""))]
            mentions = [x for x in mentions if x and not x.isdigit()]
            if mentions:
                self.last_mentions_ok = self._insert_mentions(mentions)

            page.keyboard.type(text, delay=random.randint(60, 110))
            time.sleep(random.uniform(0.8, 1.4))

            def editor_left() -> str:
                try:
                    return page.evaluate(
                        "() => { const e=document.querySelector('.public-DraftEditor-content');"
                        " return e ? e.innerText.trim() : ''; }")
                except Exception:
                    return ""

            need = re.sub(r"\s+", "", text)[:12]   # 抖音会把连续空格压掉，比对时也去空格

            def visible_in_comments() -> bool:
                """点完发送后先粗看一眼：整页文字里有没有这段（正式的复核在后面重开视频做）。"""
                body = self._body_text()
                return bool(body) and (need in body)

            def sent() -> bool:
                # 编辑器被清空 = 发送动作确实触发了；评论到底有没有留下，靠后面重开视频复核。
                # 之前要求「清空 + 立刻在右半屏看到这行字」两个条件同时成立，评论区还没懒加载
                # 就判失败，于是同一句评论反复补发。
                return not editor_left()

            def toast_text() -> str:
                """抓一下页面中间那种一闪而过的提示（评论失败/操作频繁/内容违规）。"""
                try:
                    return page.evaluate(
                        "() => { const out=[];"
                        " for (const e of document.querySelectorAll('div,span')) {"
                        "   if (e.childElementCount) continue;"
                        "   const t=(e.innerText||'').trim(); if(!t || t.length>40) continue;"
                        "   if (!/频繁|失败|稍后|违规|不能|禁用|异常/.test(t)) continue;"
                        "   const r=e.getBoundingClientRect();"
                        "   if (r.width===0 || r.top<innerHeight*0.2 || r.top>innerHeight*0.85) continue;"
                        "   out.push(t); if (out.length>=2) break; } return out.join(' | '); }")
                except Exception:
                    return ""

            # 正文没进编辑器就别点发送了（之前 @ 弹层没关会把正文吞掉，发出一个空 @）
            typed = editor_left()
            if need not in typed:
                return False, f"正文没进编辑器（编辑器里是「{typed[:20]}」） " + self.shot("post-empty")

            # 发之前先把 @ 候选弹层关掉：弹层开着时 Enter 只是"选人"，不会提交评论。
            for attempt in range(3):
                try:
                    page.keyboard.press("Escape")
                    time.sleep(random.uniform(0.4, 0.8))
                except Exception:
                    pass
                pub = None
                try:
                    # 直接抓抖音自己的发布接口：返回 status_code=0 就是服务器真的收下了，
                    # 不用再翻评论区数滚屏（那套既慢又容易扑空）
                    with page.expect_response(lambda r: "comment/publish" in r.url,
                                              timeout=15000) as ri:
                        if attempt == 0 or attempt == 2:
                            # 优先点真实发送箭头（评论条最右边那个，DOM 实测 ~0.734W/0.848H）
                            px, py = self._send_point()
                            page.mouse.click(px + random.uniform(-2, 2), py + random.uniform(-2, 2))
                            how = "按钮" if attempt == 0 else "按钮·重试"
                        else:
                            try:
                                page.locator(".public-DraftEditor-content").first.click()
                                page.keyboard.press("End")
                                time.sleep(0.3)
                            except Exception:
                                pass
                            page.keyboard.press("Enter")
                            how = "Enter"
                    pub = ri.value.json()
                except PWTimeout:
                    pub = None
                except Exception:
                    pub = None

                if pub is not None:
                    try:
                        code = int(pub.get("status_code"))
                    except Exception:
                        code = None
                    msg = str(pub.get("status_msg") or "").strip()
                    if code == 0:
                        try:
                            c = pub.get("comment") or {}
                            self.last_comment_cid = str(c.get("cid") or "")
                        except Exception:
                            self.last_comment_cid = ""
                        time.sleep(random.uniform(2.0, 3.5))
                        cid_note = f" cid={self.last_comment_cid}" if self.last_comment_cid else ""
                        return True, (f"已发布({how}) 抖音接口确认成功{cid_note} ") + self.shot("posted")
                    # 接口明确拒绝（内容违规/评论太频繁等），这时候编辑器里通常还留着字
                    return False, (f"抖音拒绝了这条：{msg or '未知原因'}"
                                   f"（status_code={code}） ") + self.shot("post-rejected")

                time.sleep(random.uniform(4.0, 5.5))
                if sent():
                    # 没抓到接口但编辑器被清空：大概率已经发出去了，仅在本地留证，不再长时间翻评论
                    return True, f"已发出({how})，接口未抓到（按成功处理，不补发） " + self.shot("posted")
                note = toast_text()
                if note:
                    return False, f"没发出去（页面提示：{note}） " + self.shot("post-miss")
                if attempt < 2:
                    time.sleep(random.uniform(3.0, 5.0))

            return False, ("没发出去（编辑器里还留着字"
                           f"「{editor_left()[:16]}」） ") + self.shot("post-miss")
        except PWTimeout as e:
            return False, f"超时 {e} " + self.shot("post-timeout")
        except Exception as e:
            return False, f"{type(e).__name__}: {e} " + self.shot("post-err")

    # ---------- 转发模式：私信把视频分享给好友 ----------
    JS_VISIBLE_TEXT = """(need) => {
      const out = [];
      for (const e of document.querySelectorAll('div,span,a,button')) {
        if (e.childElementCount) continue;
        const t = (e.innerText || '').trim();
        if (t !== need) continue;
        const r = e.getBoundingClientRect();
        if (r.width < 8 || r.height < 8) continue;
        if (r.top < 0 || r.bottom > innerHeight) continue;
        out.push({x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2)});
      }
      return out;
    }"""

    def _text_points(self, need: str) -> list[dict]:
        """页面上可见的、文字完全等于 need 的元素坐标（只认当前视口内的）。"""
        try:
            return self.page.evaluate(self.JS_VISIBLE_TEXT, need) or []
        except Exception:
            return []

    def _video_share_point(self):
        """视频动作栏（点赞/评论/收藏/分享）第 4 个「分享」图标的坐标。

        「87.8万」这串数字只是计数，点它没用，图标在数字上方约 20px；
        评论区里那些「分享」是分享某条评论的，点错了对方收到的是评论不是视频。
        """
        try:
            pts = self.page.evaluate("""() => {
              const out = [];
              for (const e of document.querySelectorAll('div,span')) {
                if (e.childElementCount) continue;
                const t = (e.innerText || '').trim();
                if (!/^[\\d.]+(万|亿)?$/.test(t)) continue;
                const r = e.getBoundingClientRect();
                if (r.top < innerHeight * 0.5 || r.bottom > innerHeight * 0.95) continue;
                if (r.left < 80 || r.left > innerWidth * 0.75) continue;
                out.push({t, x: Math.round(r.x + r.width / 2),
                          y: Math.round(r.y + r.height / 2)});
              }
              return out;
            }""") or []
        except Exception:
            pts = []
        # 同一行（y 相差 3px 以内）至少 4 个计数，取第 4 个
        rows = {}
        for p in pts:
            rows.setdefault(round(p["y"] / 3), []).append(p)
        for _, grp in rows.items():
            if len(grp) >= 4:
                grp.sort(key=lambda p: p["x"])
                c = grp[3]
                return c["x"], c["y"] - 20
        return None

    def _video_sheet_open(self) -> bool:
        """视频的分享面板是屏幕中间那个宽面板（标题 x 偏右），评论的分享面板在左边。"""
        return any(p["x"] > 480 for p in self._text_points("分享给朋友"))

    def _open_video_share_sheet(self) -> bool:
        for _ in range(3):
            if self._video_sheet_open():
                return True
            pt = self._video_share_point()
            if not pt:
                break
            for dy_ in (0, -3, 3):
                try:
                    self.page.mouse.click(pt[0], pt[1] + dy_)
                except Exception:
                    continue
                time.sleep(random.uniform(1.6, 2.2))
                if self._video_sheet_open():
                    return True
        return self._video_sheet_open()

    def _find_friend_row(self, name: str):
        """在分享面板里找好友那一行（左边昵称，右边「分享」按钮）。

        列表几十个人，要边滚边找；昵称完全一致优先，再退一步认前几个字（emoji 常丢）。
        """
        def hit() -> dict | None:
            pts = [p for p in self._text_points(name) if p["x"] > 440]
            if pts:
                return pts[0]
            for need in (name[:6], name[:4], name[:3]):
                pts = [p for p in self._text_points(need) if p["x"] > 440]
                if pts:
                    return pts[0]
            return None

        for _ in range(16):
            row = hit()
            if row:
                return row
            try:
                self.page.mouse.move(640, 700)
                self.page.mouse.wheel(0, 400)
            except Exception:
                pass
            time.sleep(random.uniform(0.6, 0.9))
        return None

    def _click_friend_share(self, row: dict) -> bool:
        for word in ("分享", "捎句话"):
            cands = [q for q in self._text_points(word)
                     if q["x"] > row["x"] + 40 and abs(q["y"] - row["y"]) < 30]
            if cands:
                self.page.mouse.click(cands[0]["x"], cands[0]["y"])
                return True
        return False

    def _send_share_note(self, note: str) -> bool:
        """分享完点「捎句话」，把一句话补在私信里发出去。"""
        page = self.page
        tips = self._text_points("捎句话")
        if not tips:
            return False
        page.mouse.click(tips[0]["x"], tips[0]["y"])
        time.sleep(random.uniform(1.4, 2.0))
        try:
            ed = page.evaluate("""() => {
              const out = [];
              for (const e of document.querySelectorAll('.zone-container.editor-kit-container,[contenteditable=true]')) {
                const r = e.getBoundingClientRect();
                if (!r.width || r.height < 20) continue;
                if (r.left < innerWidth * 0.5) continue;
                out.push({x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2)});
              }
              return out; }""")
        except Exception:
            ed = []
        if not ed:
            return False
        page.mouse.click(ed[0]["x"], ed[0]["y"])
        time.sleep(random.uniform(0.5, 0.8))
        page.keyboard.type(note, delay=random.randint(70, 110))
        time.sleep(random.uniform(0.5, 0.9))
        # 输入框右边那颗「发送」图标（Enter 只是换行，发不出去）
        btn = None
        try:
            btn = page.evaluate("""() => {
              const act = document.querySelector('.messageMsgInputinputAction')
                        || document.querySelector('[class*="inputAction"]');
              if (!act) return null;
              const r = act.getBoundingClientRect();
              if (!r.width) return null;
              return {x: Math.round(r.right - 12), y: Math.round(r.y + r.height / 2)};
            }""")
        except Exception:
            btn = None
        if btn:
            page.mouse.click(btn["x"], btn["y"])
        else:
            page.keyboard.press("Enter")
        time.sleep(random.uniform(1.8, 2.6))
        try:
            left = page.evaluate("""() => {
              let t = '';
              for (const e of document.querySelectorAll('.zone-container.editor-kit-container')) t += (e.innerText || '');
              return t.replace(/\\u200b/g, '').trim(); }""")
        except Exception:
            left = ""
        if left and not btn:
            page.keyboard.press("Enter")
            time.sleep(random.uniform(1.2, 1.8))
            return True
        return not left

    def share_to_friends(self, names: list[str], note: str = "") -> tuple[int, str]:
        """把当前打开的视频私信转发给好友（不公开发评论，风控低很多）。

        走的是视频动作栏自己的「分享」→ 好友列表点「分享」→（可选）「捎句话」补一句描述。
        顶部会弹「分享成功」、按钮变成「捎句话」，两个都算成功。
        """
        page = self.page
        self.last_share_names = []
        done = 0
        for name in names:
            try:
                if not self._open_video_share_sheet():
                    print("[share] 视频分享面板没打开", flush=True)
                    break
                row = self._find_friend_row(name)
                if not row:
                    print(f"[share] 好友列表里没找到「{name}」，跳过", flush=True)
                    continue
                if not self._click_friend_share(row):
                    print(f"[share] 「{name}」那一行没找到分享按钮", flush=True)
                    continue
                time.sleep(random.uniform(1.8, 2.6))
                got = bool(self._text_points("分享成功")) or bool(self._text_points("捎句话"))
                if not got:
                    print(f"[share] 「{name}」点了但没看到成功提示", flush=True)
                    continue
                done += 1
                self.last_share_names.append(name)
                print(f"[share] 已转发视频给「{name}」", flush=True)
                if note:
                    if self._send_share_note(note):
                        print(f"[share] 附带的一句话已发给「{name}」", flush=True)
                    else:
                        print(f"[share] 「{name}」的视频转过去了，但附带那句话没发成功", flush=True)
                time.sleep(random.uniform(0.8, 1.4))
            except Exception as e:
                print(f"[share] {name} 出错：{type(e).__name__}: {e}", flush=True)
        try:
            page.keyboard.press("Escape")
            time.sleep(0.5)
        except Exception:
            pass
        msg = ("已转发 " + "、".join(self.last_share_names)) if done else "一个都没转出去"
        return done, msg + " " + self.shot("shared")
