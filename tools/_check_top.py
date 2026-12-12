import sys, time, json
sys.path.insert(0, r"E:\AI\dafeiyu-douyin")
from dafeiyu.douyin import DouyinSession
from dafeiyu.settings import ensure_dirs, load_config
ensure_dirs(); cfg = load_config()
VID = "7709696871241812900"
with DouyinSession(cfg, headless=False) as dy:
    dy.open_video(VID)
    time.sleep(6)
    page = dy.page
    me = page.evaluate("""() => {
      const out=[];
      for (const e of document.querySelectorAll('header img, header a, [class*="avatar"] img')) {
        out.push({tag:e.tagName, alt:e.getAttribute('alt')||'', title:e.title||'', src:(e.getAttribute('src')||'').slice(0,40)});
      }
      return out.slice(0,5);
    }""")
    print("头像/账号线索:", json.dumps(me, ensure_ascii=False)[:600])
    for i in range(3):
        page.mouse.move(640, 500); page.mouse.wheel(0, 600); time.sleep(1.5)
    tops = page.evaluate("""() => {
      const W=innerWidth;
      const out=[];
      for (const e of document.querySelectorAll('div,span')) {
        if (e.childElementCount) continue;
        const t=(e.innerText||'').trim();
        if (!t || t.length>60) continue;
        const r=e.getBoundingClientRect();
        if (r.top<60 || r.top>innerHeight) continue;
        out.push({y:Math.round(r.top), x:Math.round(r.left), t:t});
      }
      out.sort((a,b)=>a.y-b.y);
      return out.slice(0, 25);
    }""")
    print("顶部文本:")
    for x in tops: print("  ", x["y"], x["x"], x["t"][:48])
    dy.shot("top-comments")
