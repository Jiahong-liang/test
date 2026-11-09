# 用法：python3 -I doc/tic_scan.py 草稿.md
# 掃計數、「直」、很X副詞、時長、招牌句；命中的逐條判斷（白名單見 00_rules 三之二）
import re, sys
text = open(sys.argv[1], encoding='utf-8').read()
pats = {
 '阿拉伯數字': r'\d+',
 '中文數字+量詞': r'[兩二三四五六七八九十幾百千半][個次下秒遍顆盒封段分張枝條天年回趟口步眼聲層樓杯隻句行本件位]',
 '第X': r'第[一二三四五六七八九十幾]',
 '一X次/一下/一眼(計量)': r'(一次|再一次|又一次|一下又一下|一下，又一下)',
 '直': r'直',
 '很X副詞': r'很(直|小|輕|慢|平|短|快|用力)',
 '時長': r'(秒鐘|分鐘|大概.{0,2}秒)',
 '招牌句(提示)': r'(不准|我跟你講|才不是|真的假的|沒有回頭|什麼都沒說)',
}
for name, p in pats.items():
    for m in re.finditer(p, text):
        s = max(0, m.start()-12); e = min(len(text), m.end()+12)
        print(f'[{name}] {m.group()} … {text[s:e].replace(chr(10)," ")}')
