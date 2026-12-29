#!/usr/bin/env python3
"""《油漆未乾》約等於哪位作家、哪部作品的水準：12 級表＋互相辯駁。

用法：python3 -X utf8 分級.py 輸出夾（四輪連著跑，已交卷的不重跑）。評審呼叫照 油漆未乾.py。
"""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
WHO = {'甲': 'gemini-4-neon-high', '乙': 'claude-opus-5-6', '丙': 'gemini-helium-high', '丁': 'claude-sonnet-5-6'}
SERIES = open(os.path.join(H, '..', '油漆未乾.md'), encoding='utf8').read()
LV = [('文學史頂峰', ['《紅樓夢》', '《燈塔行》']), ('大師最好的作品', ['張愛玲〈金鎖記〉', '《包法利夫人》', '《寵兒》']),
      ('大師的代表作', ['張愛玲〈傾城之戀〉', '品特《背叛》', '夏目漱石《心》']), ('大師的好作品', ['張愛玲〈留情〉', '白先勇〈一把青〉', '孟若〈亞孟森〉']),
      ('名家的代表作', ['王禎和〈嫁粧一牛車〉', '厄普戴克〈分居〉']), ('名家的好作品', ['蕭紅〈小城三月〉', '拉希莉〈停電時分〉']),
      ('名家的平常作', ['陳映真〈將軍族〉', '契弗〈巨型收音機〉']), ('當代好作家的代表作', ['黃麗群〈海邊的房間〉', '班宇〈逍遙遊〉', '川上弘美《老師的提包》']),
      ('文學獎首獎、年度小說選的水準', ['近年的文學獎首獎短篇', '雜誌年度選裡的新人']), ('寫得好的暢銷小說', ['《千江有水千江月》', '岩井俊二《情書》', '《博士熱愛的算式》']),
      ('寫得好的類型小說', ['《步步驚心》', '《飢餓遊戲》']), ('一般通俗言情', ['瓊瑤《煙雨濛濛》', '《暮光之城》'])]
def table(lv): return '【分級表】1 最高、12 最低。看的是寫法，不看名氣、銷量、時代意義。\n' + '\n'.join('%d 級｜%s｜%s' % (i + 1, a, '、'.join(b)) for i, (a, b) in enumerate(lv)) + '\n'
BG = '''《油漆未乾》：一部很長的連載小說裡抽出來的十章，約兩萬字。作者不具名，你也不用猜。
【先知道】這是長篇連載的節錄稿。第 1 章（1998/5）到第 2 章（1999/12）隔一年七個月；第 5 章（1999/12/13）到第 6 章（2000/6/17）隔六個月，中間還有六十幾場沒有放進來。
【前情】Ellery（Eli）和 Idalie（Ida）是巫師，學生時代就在一起。1998 年五月打仗那晚，他媽媽被抓走當人質，他要去換人。有一道界線她走不出去，他走得出去。之後他重傷、失去記憶，在法國一個港口過了一年；大家以為他死了。1999 年六月她在巴黎找到他，秋天他慢慢想起來，只有打仗那晚永遠想不起來。十一月底他求婚，十二月租了一間一房一廳的小套房。兩人之間有一種感應：她很痛的時候，他胸口會悶。第 1、2、4、5 章是她的第三人稱，其他是他的「我」。

【中立】不偏經典，也不偏這篇。名篇你多半只記得最好的幾段，這篇一個字都攤在眼前，比之前先想清楚兩邊是不是同一種看法。「風格像」不等於「水準一樣」：你要講的是水準。沒讀過就說沒讀過，不准編情節、編引文。露骨不加不扣，格局大小、有沒有死人不算。
分隔用全形「｜」，一行一筆，不用表格、不用粗體。繁體中文，台灣口語，說實話，不客套。
'''
SIZE = '【比的東西要一樣長】單章比人家的一場戲；第 3＋4 章（約九千字）比一篇完整的短篇；十章（約兩萬字）比中篇或連作小說，例如《生活是頌歌》（Olive Kitteridge）、《老師的提包》、《正常人》整部。\n【級】可以寫一級，也可以寫範圍（例如 5–6），最多跨兩級。\n'
Q0 = '''【題目：檢查分級表】哪一部放錯級？只看寫法。最多搬三部，沒有就寫沒有。不要因為名氣搬。
搬｜作品（照表上的名字）｜到第幾級（只寫數字）｜讀過原文或只記得大概｜理由，40 字內
'''
Q1 = SIZE + '''【題目：定級】十章全部看完再寫。
一、單章（第 1、3、4、5、6、8、9、10 章，八行）
章｜編號｜級｜差不多的一場戲（作家、作品、哪一場）｜比它高一點的一場｜比它低一點的一場｜跟高的差在哪、贏低的哪裡，各引這篇一句，80 字內
二、第 2、7 章太短不定級：小｜編號｜在系列裡有沒有用，為什麼
三、篇｜第 3＋4 章當一篇短篇｜級｜差不多的完整短篇兩篇｜高一點的一篇｜低一點的一篇｜差在哪，120 字內
四、部｜十章當一部｜級｜差不多的中篇或連作兩部｜高一點的一部｜低一點的一部｜差在哪，120 字內
五、家｜第 3＋4 章｜水準約等於哪位作家的「最好／平常／早期」作品（三個字選一個，外國一位、華文一位）｜為什麼是水準、不是風格
　　家｜十章｜同上
六、卡｜第 3＋4 章｜為什麼上不了再高一級，引原句｜為什麼不會掉到再低一級，引原句
　　卡｜十章｜同上
七、讀｜上面提到的作品，哪些你真的讀過原文，哪些只記得大概
'''
def rd(r, k):
    f = os.path.join(OUT, '%s_%s.txt' % (r, k)); return open(f, encoding='utf8').read() if os.path.exists(f) else '（沒有交卷）'
def allr(k, r): return '\n\n'.join('＝＝評審%s%s＝＝\n%s' % (o, '（你自己）' if o == k else '', rd(r, o)) for o in WHO)
Q2 = SIZE + '''【題目：互相辯駁】下面是四位的定級。不要因為人數少就改，也不要為了表示有在辯而改。
一、高｜評審誰｜哪一項｜他放太高，因為（要拿這篇的原句，跟他舉的那部作品的具體一段比）　至少三條，其中一條可以是你自己
二、低｜評審誰｜哪一項｜他放太低，因為（同上）　至少三條
三、錯｜評審誰｜他拿來比的作品，情節記錯、長度不對等、或只是風格像不是水準像｜正確的是什麼（沒有就寫沒有）
四、濾｜評審誰｜哪裡看得出他是被名氣嚇到，或者相反，是被攤在眼前的稿子感動過頭｜證據
五、問｜評審誰｜最難回答的一題，抓他講過的話（另外三位各一題）
六、改｜看完別人的，你自己哪一項要改級、改成幾級、為什麼（沒有就寫沒有）
'''
Q3 = SIZE + '''【題目：最後定案】
一、答｜評審誰｜你的回答｜認錯或不認（點名你的每一題都答）
%s
二、章｜編號｜最後的級｜約等於（一位作家的哪部作品、哪一場）｜跟第一次有沒有變、為什麼　（第 1、3、4、5、6、8、9、10 章）
三、篇｜第 3＋4 章｜最後的級｜約等於（外國一篇、華文一篇）｜高一級的是哪篇、差在哪一件事｜低一級的是哪篇、贏在哪一件事
四、部｜十章｜最後的級｜約等於（外國一部、華文一部）｜高一級的是哪部、差在哪一件事｜低一級的是哪部、贏在哪一件事
五、家｜第 3＋4 章｜約等於哪位作家的最好／平常／早期　　家｜十章｜同上
六、升｜第 3＋4 章要再升一級，只能做一件事，是什麼　　升｜十章要再升一級，只能做一件事，是什麼
七、信｜你對這個定級有幾成把握｜最沒把握的是哪一項、為什麼
'''
def ask(q, k, p):
    f = os.path.join(OUT, '%s_%s.txt' % (q, k))
    if os.path.exists(f): return '已有'
    m = WHO[k]; env = {x: y for x, y in os.environ.items() if not x.startswith('CLAUDE')}; d = tempfile.mkdtemp(); p += '\n你是評審%s。' % k
    if m.startswith('gemini'):
        cmd = ['agy', '-p', '', '--input-format', 'stream-json', '--output-format', 'stream-json', '--model', m, '--disable-slash-commands', '--print-timeout', '420s']
        inp = json.dumps({'event': 'user', 'message': {'content': p + '\n\n只用文字回答，不要用任何工具、不要讀檔、不要寫檔。'}}, ensure_ascii=False) + '\n'
    else:
        cmd = ['claude', '-p', '--model', m, '--system-prompt', '你是嚴格、誠實、中立的小說評審，用繁體中文回答。', '--tools', '', '--strict-mcp-config', '--disable-slash-commands', '--setting-sources', 'project', '--no-session-persistence']; inp = p
    o = ''
    for _ in range(2):
        try: r = subprocess.run(cmd, input=inp, capture_output=True, text=True, encoding='utf8', cwd=d, env=env, timeout=440)
        except subprocess.TimeoutExpired: continue
        o = r.stdout
        if m.startswith('gemini'): o = next((json.loads(l)['result'].get('response', '') for l in reversed(o.split('\n')) if '"event":"result"' in l), '')
        if len(o) >= (20 if q == 't0' else 400): open(f, 'w', encoding='utf8').write(o); return '好 %d' % len(o)
    return '沒交卷 ' + o[-200:]
def rnd(q, fn):
    with ThreadPoolExecutor(4) as e:
        for k, r in zip(WHO, e.map(lambda k: ask(q, k, fn(k)), WHO)): print(q, k, r, flush=True)
def settle():
    mv = {}
    for k in WHO:
        for l in rd('t0', k).split('\n'):
            p = [x.strip(' -*') for x in l.split('｜')]
            if len(p) > 3 and p[0] == '搬' and re.search(r'\d+', p[2]):
                c = [w for _, ws in LV for w in ws if re.search('[〈《].*', w) and re.search('[〈《].*', w)[0] in p[1]]
                if c: mv.setdefault(c[0], {})[k] = int(re.search(r'\d+', p[2])[0])
    lv = [(a, list(b)) for a, b in LV]
    for w, d in mv.items():
        now = next(i for i, (_, b) in enumerate(lv) if w in b) + 1; up = [x for x in d.values() if x < now]; dn = [x for x in d.values() if x > now]; s = max(up, dn, key=len)
        ok = len(s) >= 3; to = sorted(s)[len(s) // 2]; print('搬' if ok else '不搬', w, now, d, flush=True)
        if ok: lv[now - 1][1].remove(w); lv[to - 1][1].append(w)
    return lv
if __name__ == '__main__':
    rnd('t0', lambda k: Q0 + table(LV)); T = table(settle()); open(os.path.join(OUT, '表.txt'), 'w', encoding='utf8').write(T); FULL = '\n【全文】\n' + SERIES
    rnd('t1', lambda k: BG + T + Q1 + FULL)
    rnd('t2', lambda k: BG + T + Q2 + allr(k, 't1') + FULL)
    def q3(k):
        qs = '\n'.join('評審%s問：%s' % (o, l.split('｜', 2)[2]) for o in WHO if o != k for l in [m.strip(' -*') for m in rd('t2', o).split('\n')] if l.startswith('問｜') and l.count('｜') > 1 and k in l.split('｜')[1])
        return BG + T + Q3 % qs + '\n【你第一次的定級】\n' + rd('t1', k) + '\n\n【四位的辯駁】\n' + allr(k, 't2') + FULL
    rnd('t3', q3)
