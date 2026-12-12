from pathlib import Path

p = Path(r'E:\AI\大肥鱼api.txt')
t = p.read_text(encoding='utf-8')
for i, line in enumerate(t.splitlines(), 1):
    s = line.strip()
    if not s:
        continue
    if '：' in s:
        head, val = s.split('：', 1)
    else:
        head, val = s[:6], s
    print('%d. %s | len=%d | 前6=%s | 后4=%s | 含点=%s' % (i, head, len(val), val[:6], val[-4:], '.' in val))
