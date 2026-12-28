# -*- coding: utf-8 -*-
"""盲讀：不打分，看讀者反應。用法：python3 -X utf8 -I doc/_discuss/經典場評比/盲讀.py 輸出夾(絕對路徑) [只組題目]"""
import os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
rd = lambda p: open(p, encoding='utf8').read()
def cut(t, a, b): i = t.index(a); return t[i:t.index(b, i) + len(b)]
our = cut(rd(os.path.join(H, '..', '經典場閱讀版.md')), '我要先講書架，因為我刷了三個小時。', '那個洞隔一層樓還看得到。')
def once(t, o, n): assert t.count(o) == 1, (o, t.count(o)); return t.replace(o, n)
bad = once(our, '我不敢數了。', '我不敢數了。原來我是故意不關的，我想讓她也痛一次。')
bad = once(bad, '我就說是我未婚夫剪的，她說。', '我就說是我未婚夫剪的，她說。我知道這就是她的回答，不管發生過什麼，她還是要嫁給我。')
st = rd(os.path.join(H, '對手', '陌生人.txt'))
for a, b in [('Hammond', 'Warren'), ('Janey', 'Nellie'), ('John', 'Fred'), ('Cooktown', 'Milton'), ('Arnold', 'Pratt')]: st = st.replace(a, b)
hi = rd(os.path.join(H, '對手', '白象.txt')); hi = hi[hi.index('LEPHANTS') + 8:].strip()
for a, b in [('Jig', 'Nan'), ('Ebro', 'river'), ('Barcelona', 'the coast'), ('Madrid', 'the capital')]: hi = hi.replace(a, b)
BG = {'我': '這是一部長篇裡的一場。讀者已經知道的：Ellery（小名 Eli，「我」）和 Ida 兩個人都會魔法，訂了婚，剛搬進巴黎的套房。前一年他失去記憶，在漁村住了一年；她在巴黎不知道他是死是活。她身上有個魔法，她受傷時他的身體會有感覺，這件事她知道，他一直不知道。',
      '陌': '這是一篇小說的後半。讀者已經知道的：太太出國十個月看女兒，今天坐船回來，船在港外無故停了很久，先生在碼頭等得很急。', '白': '這是一篇完整的短篇。'}
Q3 = {'我': '水燙的時候，他為什麼沒有關？', '陌': '先生最後為什麼會那樣想？', '白': '她最後那句話是什麼意思？'}
QF = '''{bg}

以下是正文。請你當一個普通但認真的讀者，從頭讀完再回答。這不是要你打分數，也不用客氣；沒有的就寫「沒有」，不要為了湊數硬找。

＝＝＝正文開始＝＝＝
{t}
＝＝＝正文結束＝＝＝

1. 三句話以內，講發生了什麼事。
2. 沒有明講、但你讀到的東西。最多五個，每個引一句原文，寫你有多確定（高／中／低）。
3. {q} 把你想到的可能都寫出來，哪個最像，為什麼。
4. 哪些地方你看得到作者在安排（太巧、太整齊、講得太白、句子太漂亮、前面的東西又收回來一次太多）？逐條引原句，前面加「★」，每條一行。可以零個。
5. 哪些地方你想跳過，或看不懂、分不清誰在講？逐條引原句，前面加「◆」，每條一行。可以零個。
6. 過一個禮拜你還會記得的，最多三樣。可以零個。
7. 有沒有哪句話或哪個動作，不像這兩個人會說、會做的？可以零個。
8. 這一場結束的時候，有什麼已經收不回來了？
9. 你認得這是哪一篇、誰寫的嗎？認不出來就猜：寫的人是有名的作家、普通作家、業餘，還是 AI？根據哪幾句？'''
def stop(t, a, before=1500): i = t.index(a) + len(a); return t[max(0, i - before):i]
G = [('我1', stop(our, '吃到第二片，我才發現')), ('我2', stop(our, '你也是什麼。')), ('我3', stop(our, '你什麼時候知道的。')),
     ('我4', stop(our, '你，她說，還要不要娶。')), ('我5', stop(our, '妳明天還要上班。')),
     ('陌1', stop(st, 'she watched the fire flicker and\nfall.', 3000)), ('陌2', stop(st, 'his arms enfolded her.', 3000)),
     ('白1', stop(hi, 'I’d do anything for you.”', 3000)), ('白2', stop(hi, '“Do you feel better?” he asked.', 3000))]
QG = '''{bg}

以下是其中一段，停在一個地方。請猜**緊接著的下一句**是什麼（對白或動作都可以）。

＝＝＝
{t}
＝＝＝

寫三個猜測，照可能性排，每個一行，寫成正文會出現的那種句子，再各用一句話講為什麼。最後一行寫：你認得這是哪一篇嗎？認得就寫篇名。'''
T = {'我': our, '陌': st, '白': hi}
jobs = {}
for m in ('opus', 'sonnet', 'agy1', 'agy2'):
    for k, t in T.items(): jobs[f'讀_{k}_{m}'] = (m, QF.format(bg=BG[k], t=t, q=Q3[k]))
    if m != 'agy2':
        jobs[f'讀_壞_{m}'] = (m, QF.format(bg=BG['我'], t=bad, q=Q3['我']))
        for n, t in G: jobs[f'猜_{n}_{m}'] = (m, QG.format(bg=BG[n[0]], t=t))
def ask(it):
    n, (m, p) = it; f = os.path.join(OUT, n + '.txt')
    if os.path.exists(f) and os.path.getsize(f) > 100: return
    d = tempfile.mkdtemp(); env = {k: v for k, v in os.environ.items() if not k.startswith('CLAUDE')}
    if m.startswith('agy'): cmd, inp = ['agy', '-p', p + '\n\n只用文字回答，不要用任何工具、不要讀檔。', '--mode', 'plan', '--disable-slash-commands', '--print-timeout', '540s'], ''
    else: cmd, inp = ['claude', '-p', '--model', f'claude-{m}-5-6', '--system-prompt', '你用繁體中文回答，說實話，不客套。', '--tools', '', '--strict-mcp-config', '--disable-slash-commands', '--setting-sources', 'project', '--no-session-persistence'], p
    try: r = subprocess.run(cmd, input=inp, capture_output=True, text=True, encoding='utf8', cwd=d, env=env, timeout=560)
    except subprocess.TimeoutExpired: print('逾時', n, flush=True); return
    if r.returncode == 0 and len(r.stdout) > 100: open(f, 'w', encoding='utf8').write(r.stdout); print('好', n, flush=True)
    else: print('沒交卷', n, (r.stdout + r.stderr)[:200], flush=True)
print({k: len(re.sub(r'\s', '', v)) for k, v in T.items()}, len(jobs), '份')
if len(sys.argv) < 3:
    A = [j for j in jobs.items() if j[1][0].startswith('agy')]; C = [j for j in jobs.items() if not j[1][0].startswith('agy')]
    with ThreadPoolExecutor(4) as a, ThreadPoolExecutor(6) as c: [f.result() for f in [a.submit(ask, j) for j in A] + [c.submit(ask, j) for j in C]]
