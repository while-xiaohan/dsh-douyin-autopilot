"""实测转发模式：分享视频 + 附一句描述（会真的发私信，用于验收）。"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dafeiyu.settings import load_config
from dafeiyu.douyin import DouyinSession

VID = sys.argv[1] if len(sys.argv) > 1 else "7694768667078167817"
NAMES = sys.argv[2].split(",") if len(sys.argv) > 2 else ["不乐乐"]
NOTE = sys.argv[3] if len(sys.argv) > 3 else ""

with DouyinSession(load_config()) as dy:
    dy.open_video(VID)
    time.sleep(4)
    done, note = dy.share_to_friends(NAMES, note=NOTE)
    print(f"done={done}/{len(NAMES)}", note)
