import sys, time, json
sys.path.insert(0, r"E:\AI\dafeiyu-douyin")
from dafeiyu.douyin import DouyinSession
from dafeiyu.settings import ensure_dirs, load_config
ensure_dirs(); cfg = load_config()
VID = "7690184659716353914"
with DouyinSession(cfg, headless=False) as dy:
    dy.open_video(VID)
    time.sleep(2)
    page = dy.page
    for _ in range(8):
        n = page.evaluate("() => document.querySelectorAll('[data-e2e=\"comment-item\"]').length")
        print("comment-item 数量:", n)
        if n: break
        time.sleep(1.0)
    info = page.evaluate("""() => {
      const list = document.querySelector('[data-e2e="comment-list"]');
      const items = [...document.querySelectorAll('[data-e2e="comment-item"]')].slice(0,12);
      const head = list ? (list.parentElement ? (list.parentElement.innerText||'').split('\\n').slice(0,3) : '') : '';
      return {count: items.length, head: head,
        items: items.map(e => (e.innerText||'').replace(/\\n+/g,' | ').slice(0,160))};
    }""")
    print(json.dumps(info, ensure_ascii=False, indent=1)[:2600])
