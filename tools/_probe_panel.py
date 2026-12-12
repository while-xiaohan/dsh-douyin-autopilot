import sys, time, json
sys.path.insert(0, r"E:\AI\dafeiyu-douyin")
from dafeiyu.douyin import DouyinSession
from dafeiyu.settings import ensure_dirs, load_config
ensure_dirs(); cfg = load_config()
VID = "7690184659716353914"
with DouyinSession(cfg, headless=False) as dy:
    dy.open_video(VID)
    time.sleep(3)
    page = dy.page
    info = page.evaluate("""() => {
      const out = {headers: [], e2e: [], sortish: []};
      for (const e of document.querySelectorAll('div,span')) {
        const t=(e.innerText||'').trim();
        const r=e.getBoundingClientRect();
        if (!t || t.length>18 || e.childElementCount>2) continue;
        if (/全部评论|评论$|最新|最热|热度|按时间|1\.6万|万$/.test(t) && r.width>0 && r.left>innerWidth*0.5) {
          out.headers.push({t: t, cls:(e.className||'').toString().slice(0,60), x:Math.round(r.left), y:Math.round(r.top)});
        }
      }
      for (const e of document.querySelectorAll('[data-e2e]')) {
        out.e2e.push(e.getAttribute('data-e2e'));
      }
      out.e2e = [...new Set(out.e2e)].slice(0,40);
      return out;
    }""")
    print(json.dumps(info, ensure_ascii=False, indent=1)[:2500])
