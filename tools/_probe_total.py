import sys, time, json
sys.path.insert(0, r"E:\AI\dafeiyu-douyin")
from dafeiyu.douyin import DouyinSession
from dafeiyu.settings import ensure_dirs, load_config
ensure_dirs(); cfg = load_config()
VID = "7690184659716353914"
with DouyinSession(cfg, headless=False) as dy:
    dy.open_video(VID); time.sleep(2)
    page = dy.page
    info = page.evaluate("""() => {
      const out = {};
      const icon = document.querySelector('[data-e2e="feed-comment-icon"]');
      if (icon) {
        const p = icon.closest('div');
        out.icon_parent_text = (p ? p.innerText : '').replace(/\\n/g,' | ');
        out.icon_html = icon.outerHTML.slice(0,120);
        const pp = p ? p.parentElement : null;
        out.pp_text = pp ? (pp.innerText||'').replace(/\\n/g,' | ').slice(0,100) : '';
      }
      return out;
    }""")
    print(json.dumps(info, ensure_ascii=False, indent=1))
