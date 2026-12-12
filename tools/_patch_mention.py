"""把 _insert_mention 换成「按弹层卡片精确匹配昵称」的版本。"""
from pathlib import Path

P = Path(r"E:\AI\dafeiyu-douyin\dafeiyu\douyin.py")
src = P.read_text(encoding="utf-8")

start_marker = "    def _insert_mention(self, name: str) -> bool:"
end_marker = "    def _editor_text(self) -> str:"
s = src.index(start_marker)
e = src.index(end_marker)

new = '''    def _insert_mention(self, name: str) -> bool:
        """输入 @ + 昵称关键字，在弹层卡片里点「昵称完全一致」的那个人。

        弹层是横向卡片网格（.atBox-inner-container），相似昵称一大堆
        （江川川川川. / 江川川💤 / 钱江川川…），按相似度点必然点错人；
        现在只认完全一致的那张，找不到就跳过，绝不乱 @ 陌生人。
        """
        page = self.page
        before_spans = len(self._mention_spans())
        key = re.sub(r"[^\\w\\u4e00-\\u9fff]", "", name)[:6] or name[:2]
        try:
            page.keyboard.type("@", delay=150)
            time.sleep(random.uniform(1.4, 2.0))
            page.keyboard.type(key, delay=random.randint(90, 130))
            time.sleep(random.uniform(2.0, 2.6))

            pick = None
            for _ in range(6):
                pick = self._pick_card(self._mention_cards(), name)
                if pick:
                    break
                box = self._mention_box()
                if not box:
                    break
                page.mouse.move(box["x"], box["y"])
                page.mouse.wheel(0, 600)
                time.sleep(random.uniform(0.9, 1.2))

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

'''

P.write_text(src[:s] + new + src[e:], encoding="utf-8")
print("patched, new length", len(src[:s] + new + src[e:]))
