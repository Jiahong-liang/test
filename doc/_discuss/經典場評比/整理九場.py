#!/usr/bin/env python3
"""把九場評比的輸出夾整理成一份 markdown。用法：python -X utf8 整理九場.py 輸出夾 開頭文字檔 目的檔"""
import sys, os, re
OUT, HEAD, DST = sys.argv[1:4]; sys.argv = ['九場.py', OUT, 'r6']; H = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(H, '九場.py'), encoding='utf8').read().split("if __name__ == '__main__'")[0]
exec(src.replace('os.path.abspath(__file__)', repr(os.path.join(H, '九場.py'))))
LAB = {'甲': 'agy1', '乙': 'Opus', '丙': 'agy2', '丁': 'Sonnet'}
avg = lambda v: sum(x for x in v if x is not None) / max(1, len([x for x in v if x is not None]))
f1 = lambda x: '?' if x is None else '%.1f' % x
D1 = {k: parse(k, 'r1') for k in WHO}; D6 = {}
def last(k):
    """第六輪有交就用第六輪；沒交就用第五輪自己扣完濾鏡的分數。"""
    if os.path.exists(os.path.join(OUT, 'r6_%s.txt' % k)): return parse(k, 'r6')
    d = {'場': {}, '作': {}, '兩場': None, '連戲': None}; num = lambda x: float(x) if re.fullmatch(r'\d+(\.\d+)?', x) else None
    for l in rd('r5', k).split('\n'):
        c = [x.strip() for x in l.strip().strip('-* ').split('｜')]
        if c[0] == '扣' and len(c) >= 5 and c[1].isdigit(): d['作'][int(c[1])] = (num(c[4]), [])
        elif c[0] == '扣我們' and len(c) >= 5:
            if c[1].isdigit(): d['場'][int(c[1])] = (num(c[4]), [])
            elif c[1] in ('兩場', '連戲'): d[c[1]] = num(c[4])
    return d
D6 = {k: last(k) for k in WHO}
def table():
    o = ['| 場 | ' + ' | '.join(LAB.values()) + ' | 第一次平均 | **最後平均** |', '|---|---|---|---|---|---|---|']
    rows = [(NAMES[i - 1].replace('｜', ' '), lambda D, i=i: D['場'].get(i, (None,))[0]) for i in range(1, 10)] + [('**兩場當一篇**', lambda D: D['兩場']), ('**九場當一部連戲**', lambda D: D['連戲'])]
    for n, g in rows:
        a, b = [g(D1[k]) for k in WHO], [g(D6[k]) for k in WHO]
        o.append('| %s | %s | %.2f | **%.2f** |' % (n, ' | '.join('%s→%s' % (f1(x), f1(y)) for x, y in zip(a, b)), avg(a), avg(b)))
    return '\n'.join(o)
def works():
    r = []
    two, ser = avg([D6[k]['兩場'] for k in WHO]), avg([D6[k]['連戲'] for k in WHO])
    lv = lambda d: '高很多' if d >= .8 else '高一些' if d > .25 else '差不多' if d >= -.25 else '低一些' if d > -.8 else '低很多'
    for i in range(1, 51):
        a = [D1[k]['作'].get(i, (None,))[0] for k in WHO]; b = [D6[k]['作'].get(i, (None,))[0] for k in WHO]
        if any(x is not None for x in b): r.append((avg(b), avg(a), W[i - 1], b, lv(avg(b) - two), lv(avg(b) - ser)))
    r.sort(key=lambda x: -x[0])
    return two, ser, r
if __name__ == '__main__':
    two, ser, r = works()
    o = [open(HEAD, encoding='utf8').read().strip(), '\n## 九場的分數（第一次→扣掉濾鏡以後）\n', table(), '\n## 五十部（扣掉濾鏡以後，照分數排）\n', '「跟兩場比」「跟連戲比」照最後平均算：差 0.25 以內＝差不多，0.8 以上＝很多。高低講的是那部作品。\n', '| 作品 | 第一次 | 最後 | 四位最後 | 跟兩場比（%.2f） | 跟連戲比（%.2f） |' % (two, ser), '|---|---|---|---|---|---|']
    o += ['| %s | %.2f | **%.2f** | %s | %s | %s |' % (w, a, b, '、'.join(map(f1, v)), l1, l2) for b, a, w, v, l1, l2 in r]
    o += ['\n## 實測原文\n', '```', open(os.path.join(OUT, 'measure.txt'), encoding='utf8').read(), '```', '\n## 二十六題題目\n', QA, '\n# 原文（甲＝agy Gemini neon、乙＝Opus、丙＝agy Gemini carbon、丁＝Sonnet）\n']
    for rr, t in (('r1', '第一輪：打分'), ('test', '實測：看原文打分'), ('r2', '第二輪：反駁＋點名質問'), ('r3', '第三輪：回答＋二十六題'), ('r4', '第四輪：再反駁、抓誰在閃、追問雙重標準'), ('r5', '第五輪：濾鏡'), ('r6', '第六輪：最後分數')):
        o.append('\n## %s\n' % t)
        for k in [x for x in WHO if os.path.exists(os.path.join(OUT, '%s_%s.txt' % (rr, x)))]: o.append('### 評審%s（%s）\n\n%s\n' % (k, LAB[k], '\n'.join('- ' + l if l.strip() else '' for l in rd(rr, k).strip().split('\n'))))
    open(DST, 'w', encoding='utf8', newline='\n').write('\n'.join(o) + '\n'); print(table()); print('兩場 %.2f 連戲 %.2f' % (two, ser))
    for x in r: print('%.2f (%.2f) %s｜%s｜%s' % (x[0], x[1], x[2], x[4], x[5]))
