from pathlib import Path

p = Path(r'E:\AI\大肥鱼api.txt')
lines = [l.strip() for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]

doubao = None
ark = None
for l in lines:
    if l.startswith('豆包api'):
        doubao = l.split('：', 1)[1]
    elif l.startswith('ark-'):
        ark = l

for name, val in (('豆包api', doubao), ('ark行', ark)):
    if not val:
        print(name, '缺失')
        continue
    parts = val.split('.')
    print('%s: 段数=%d 段长度=%s' % (name, len(parts), [len(x) for x in parts]))
    print('   首段前4=%s  第二段前4=%s' % (parts[0][:4], parts[1][:4] if len(parts) > 1 else '-'))
    print('   含空格=%s 含换行=%s' % (' ' in val, '\n' in val))
