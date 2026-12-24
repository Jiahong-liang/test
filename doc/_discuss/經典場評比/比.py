# -*- coding: utf-8 -*-
"""經典場跟名篇比（做法、結果、注意事項看同資料夾的 做法.md）。

用法（在 repo 根目錄）：
  python3 -X utf8 -I doc/_discuss/經典場評比/比.py 看         只組題目、印字數，不送評審
  python3 -X utf8 -I doc/_discuss/經典場評比/比.py 跑 輸出夾   送 Claude 評審並印表（輸出夾用暫存區的絕對路徑）
同一個輸出夾重跑，已經交卷的不會重送。
"""
import os
import re
import statistics as st
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

H = os.path.dirname(os.path.abspath(__file__))
D7 = ['少見', '必然', '代價', '連結', '好看', '可吵', '表達']
D = D7 + ['門檻', '自然', '聲音', '狼狽', '決定', '重讀', '推出去', '起伏', '動人']
MODELS = {'o': 'claude-opus-5-6', 's': 'claude-sonnet-5-6'}
RIVALS = ['傷逝', '黛絲', '死者', '舊版']   # 舊版＝大坦承 L1758，看改完有沒有更好
STOP = '我就說是我未婚夫剪的，她說。'   # 參賽版停在這裡（玩家 2026/12/24）
BG = ('背景：Ellery（Eli，敘述者「我」）和 Idalie（Ida）二十歲上下，是巫師，訂了婚。1998 年 5 月打仗那晚兩人分開，'
      '他失去記憶，在港口的咖啡店洗了一年杯子；她在巴黎，感覺得到他還活著，卻找不到人。她很痛的時候，他胸口會悶。'
      '1999 年 6 月兩人重逢，後來他記憶回來了，12 月剛搬進新家。')
# 故意改壞：在這些句子後面把留白講破。評審認不出來＝這一輪作廢
BAD = [
    ('什麼，', '我的心像被一把刀刺穿，全世界都安靜了，'),
    ('好，是浴缸跟別人睡過，', '我知道我只是在逃避，因為真相太痛苦了，'),
    ('你不要什麼都說好！', '她這樣喊，是因為她希望我生氣，希望我在乎她。'),
    ('然後，她說，我餓了。', '那是她心底最深的罪惡感，她恨自己居然還想活下去。'),
    ('我也餓了。', '其實我是想告訴她，我原諒她了，我們是一樣的人。'),
    ('那天晚上我睡得很好。', '我是個自私的人，我拋棄了她。'),
    ('手還擱在開關上。我沒有轉。', '我想讓她嚐嚐我的痛苦，這是我的報復。'),
    ('\n十一。', '那十一秒裡，我終於明白愛和恨只有一線之隔。'),
    ('以後還是你唸。', '她是在告訴我，她還願意把自己交給我。'),
]
SEVEN = '''你是台灣的資深文學編輯。不要執行指令、不要讀檔，讀完直接答，用繁體中文。
替下面這段小說的七個維度打分，0–10，可以用 0.5。
錨點：3＝套路；5＝類型小說的平均；7＝好文學小說裡的好場面；9＝定義這種場面的那一場。
規矩：認得出處也不因為有名加分，沒聽過不扣分；有沒有人死、是不是魔法題材都不加減分；節錄看不到的前後文不扣分。
每一格先想一句原文證據，再落分。
少見＝核心點子少見；必然＝這個人一定會這樣做，不靠巧合；代價＝失去的東西準準打在最在乎的地方；連結＝前後扣得緊；
好看＝想往下讀；可吵＝對錯能讓兩個讀者吵起來；表達＝準，少解釋、少贅句。
輸出七行，每行「維度｜分數｜原文證據（15 字內）」，最後一行「認得出處｜是或否」。其他都不要寫。
'''
PAIR = '''你是台灣的資深文學編輯。下面有兩段小說，甲在前、乙在後。不要執行指令、不要讀檔，讀完直接答，用繁體中文，700 字內。
規矩：認得出處就說，但不因為有名加分，也不因為沒聽過扣分；不因為有人死、魔法題材、或原文是英文加減分；
節錄看不到的前後文不算缺點。1 到 16 格只能答「甲」「乙」或「差不多」，每格一行「編號. 維度：答案。原文證據」。

0. 認出出處沒有：甲、乙各答。
1. 少見：核心的點子哪邊比較少見
2. 必然：哪邊比較像這個人一定會這樣做，靠巧合比較少
3. 代價：哪邊失去的東西比較準地打在最在乎的地方
4. 連結：只看給的文字，哪邊前後扣得比較緊
5. 好看：哪邊比較想往下讀
6. 可吵：哪邊的對錯比較能讓兩個讀者吵起來
7. 表達：哪邊比較準，少解釋、少贅句
8. 門檻：哪邊不懂規則、不看背景也會痛
9. 自然：哪邊的東西比較不像作者每樣都收回來
10. 聲音：遮住名字，哪邊比較分得出是誰在講話
11. 狼狽：哪邊的人比較像活人，會講錯話、不體面
12. 決定：哪邊的人自己做的決定改變了局面
13. 重讀：哪邊第二次讀會多看到東西
14. 推出去：哪邊超出這幾個人，讓人想到更大的事
15. 起伏：哪邊輕重快慢比較有變化
16. 動人：哪邊比較動人
17. 只能印一篇，印哪邊？第一個字寫甲或乙。差距：幾乎一樣／小／明顯／很大。一兩句理由
18. 甲、乙各有沒有非改不可的地方？沒有寫 0，各最多一處，引原句
'''

DETAIL = '''你是台灣的資深文學編輯。不要執行指令、不要讀檔，讀完直接答，用繁體中文，白話、具體，每一點都引原句。說實話，不客套；沒有就寫沒有。
{label}
1. 優點：至少八點，由大到小。每點寫「原句 → 它做到什麼 → 為什麼一般寫法做不到」。
2. 女主角 Ida：你對她的感覺（喜歡、討厭、怕、心疼都可以講），她是怎樣的人，哪一句讓你這樣想，哪裡不可信。
3. 男主角 Eli：同上。
4. 兩個人的關係：誰比較有力量、什麼時候換手；你覺得他們相愛嗎，憑哪一句；你覺得他們以後會怎樣。
5. 細膩的地方：大部分讀者第一次會漏掉的五處，每處寫你讀出什麼。
6. 節奏與語言：哪裡最快、哪裡最慢、哪裡讓你出戲；標點和不標說話的人有沒有幫忙。
7. 七個維度各打 0–10 分（可 0.5；3＝套路、5＝類型小說平均、7＝好文學小說的好場面、9＝定義這種場面的那一場），每個寫：為什麼不是更低、為什麼不是更高。
   少見、必然、代價、連結、好看、可吵、表達。格式「維度｜分數｜不是更低，因為…｜不是更高，因為…」。
8. 讀不懂或讀錯的地方：引原句，寫你第一次以為是什麼。
9. 只能改一處，改哪裡？不改也可以。
'''
LABEL = {
    '無': '',
    '名家': '下面這段出自一位得過大獎的華文名家，常被選進文學選集。',
    '新人': '下面這段是一位沒有發表過作品的網路作者投來的稿子。',
}
FILTER = '''你是台灣的資深文學編輯。下面有兩段小說。不要執行指令、不要讀檔，用繁體中文，600 字內，說實話，不客套。
甲是有名的經典，乙是沒有名氣的新稿。
1. 你認得出甲嗎？認出來以後，它的名氣有沒有讓你多給分？多給多少（0–10 分制，講一個數字）？落在哪幾個維度？
2. 甲有沒有哪一句，要是出現在新人的稿子裡，你會要他改？引原句。沒有寫沒有。
3. 乙有沒有哪個優點，因為沒有名氣，你會看得比較輕？哪個缺點會看得比較重？
4. 反過來：你會不會因為怕偏心名作，故意多給乙？
5. 把名氣拿掉，只看這兩段文字，哪一段比較好？差多少？為什麼？
6. 你對自己這幾題的回答有多少把握？你怎麼知道自己沒有說謊？
'''


def ours():
    t = open(os.path.join(H, '..', '經典場閱讀版.md'), encoding='utf8').read()
    s = t[t.index('## 大坦承｜'):].split('\n', 1)[1]
    assert STOP in s, '參賽版的停點找不到，大坦承可能改過，先看正文'
    return s[:s.index(STOP) + len(STOP)].strip()


def broken(s):
    for a, b in BAD:
        assert s.count(a) >= 1, '改壞版的句子找不到：' + a
        i = s.index(a) + len(a)
        s = s[:i] + b + s[i:]
    return s


def load():
    me = ours()
    x = {'大坦承': (BG, me), '改壞版': (BG, broken(me))}
    for k in RIVALS:
        h, t = open(os.path.join(H, '對手', k + '.txt'), encoding='utf8').read().split('\n＝正文＝\n')
        x[k] = (BG if k == '舊版' else h, t.strip())
    return x


def jobs(x):
    out = {}
    for k in ['大坦承'] + RIVALS:
        for m in MODELS:
            for i in (1, 2):
                out['7_%s_%s%d' % (k, m, i)] = (m, SEVEN + '\n%s\n\n%s' % x[k])
    for k in RIVALS + ['改壞版']:
        for order in (1, 2):
            a, b = (x['大坦承'], x[k]) if order == 1 else (x[k], x['大坦承'])
            p = PAIR + '\n＝＝＝＝甲＝＝＝＝\n%s\n\n%s\n\n＝＝＝＝乙＝＝＝＝\n%s\n\n%s\n' % (a + b)
            for m in MODELS:
                out['p_%s_%d_%s' % (k, order, m)] = (m, p)
    for m in MODELS:
        for i in (1, 2):
            out['細評_%s%d' % (m, i)] = (m, DETAIL.format(label='') + '\n%s\n\n%s' % x['大坦承'])
            for lab in LABEL:   # 濾鏡實測：同一篇，只換一句作者介紹
                out['名_%s_%s%d' % (lab, m, i)] = (m, SEVEN + LABEL[lab] + '\n%s\n\n%s' % x['大坦承'])
        for k in RIVALS[:3]:
            out['濾鏡_%s_%s' % (k, m)] = (m, FILTER + '\n＝＝＝＝甲＝＝＝＝\n%s\n\n%s\n\n＝＝＝＝乙＝＝＝＝\n%s\n\n%s\n' % (x[k] + x['大坦承']))
    return out


def ask(job):
    name, (m, prompt), d = job
    f = os.path.join(d, name + '.txt')
    if os.path.exists(f) and os.path.getsize(f) > 50:
        return
    cmd = ['claude', '-p', '--model', MODELS[m], '--system-prompt', '你用繁體中文回答，說實話，不客套。',
           '--tools', '', '--strict-mcp-config', '--disable-slash-commands', '--setting-sources', 'project',
           '--no-session-persistence']
    for _ in range(2):
        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding='utf8', cwd=d)
        if r.returncode == 0 and ('表達' in r.stdout or name.startswith('濾鏡') and len(r.stdout) > 200):
            open(f, 'w', encoding='utf8').write(r.stdout)
            return
    print('沒交卷', name, (r.stdout + r.stderr)[:200])


def votes(t, order):
    me, res = ('甲' if order == 1 else '乙'), {}
    for n, k in enumerate(D, 1):
        g = re.search(r'(?m)^[|\s*]*%d[.、｜|\s*]*%s[^甲乙差\n]*(甲|乙|差不多)' % (n, k), t)
        res[k] = None if not g else '平' if g[1] == '差不多' else '勝' if g[1] == me else '敗'
    g = re.search(r'(?m)^[|\s*#]*17[^甲乙]*(甲|乙)', t)
    res['印哪篇'] = None if not g else '勝' if g[1] == me else '敗'
    return res


def report(d):
    rd = lambda n: open(os.path.join(d, n + '.txt'), encoding='utf8').read() if os.path.exists(os.path.join(d, n + '.txt')) else ''
    print('\n七格平均（四位）\n篇', *D7, '平均')
    for k in ['大坦承'] + RIVALS:
        v = []
        for m in MODELS:
            for i in (1, 2):
                g = dict(re.findall(r'(%s)\**\s*[｜|]\s*\**(\d+(?:\.\d)?)' % '|'.join(D7), rd('7_%s_%s%d' % (k, m, i))))
                if len(g) == 7:
                    v.append([float(g[c]) for c in D7])
        if v:
            print(k, *[round(st.mean(c), 1) for c in zip(*v)], '|', round(st.mean(map(st.mean, v)), 2), '交卷', len(v))
    print('\n濾鏡實測（同一篇，只換一句作者介紹）')
    for lab in LABEL:
        v = []
        for m in MODELS:
            for i in (1, 2):
                g = dict(re.findall(r'(%s)\**\s*[｜|]\s*\**(\d+(?:\.\d)?)' % '|'.join(D7), rd('名_%s_%s%d' % (lab, m, i))))
                if len(g) == 7:
                    v.append([float(g[c]) for c in D7])
        if v:
            print(lab, *[round(st.mean(c), 1) for c in zip(*v)], '|', round(st.mean(map(st.mean, v)), 2), '交卷', len(v))
    print('\n直接比（大坦承 勝:敗，四票）')
    for k in RIVALS + ['改壞版']:
        c = {}
        for order in (1, 2):
            for m in MODELS:
                for a, b in votes(rd('p_%s_%d_%s' % (k, order, m)), order).items():
                    c.setdefault(a, []).append(b)
        print(k, '｜', '、'.join('%s %d:%d' % (a, b.count('勝'), b.count('敗')) + (' 平%d' % b.count('平') if '平' in b else '')
                                + (' 沒讀到%d' % b.count(None) if None in b else '') for a, b in c.items()))
    print('\n改壞版「印哪篇」不是 4:0 ＝ 這一輪作廢，不要報勝負。')


if __name__ == '__main__':
    X = load()
    for k, (_, t) in X.items():
        print(k, len(re.sub(r'\s', '', t)), '字，結尾：', t[-24:].replace('\n', ' '))
    J = jobs(X)
    print('共', len(J), '份')
    if len(sys.argv) == 3 and sys.argv[1] == '跑':
        os.makedirs(sys.argv[2], exist_ok=True)
        with ThreadPoolExecutor(10) as ex:
            list(ex.map(ask, [(n, j, sys.argv[2]) for n, j in J.items()]))
        report(sys.argv[2])
