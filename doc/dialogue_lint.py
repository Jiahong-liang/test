# 用法：python3 -I doc/dialogue_lint.py doc/05_log_y3.md 652 653
# 只看「」內的對白，不判斷說話者。量：語氣詞比例、問句比例、單字回應、「有人」、
# 相鄰對白的接話準度（與前一句共用內容字的比例；太高＝逐字接，太像對答題）。
import re, sys

PARTICLES = set('啦喔欸耶哦啊嘛吧呀喔唷勒啦咧')
FILLER_ONE = re.compile(r'^(嗯|好|對|有|喔|痛|還可以|看到了|不用|才沒有)[。！？!?]?$')
STOP = set('的了是我你他她它們嗎呢吧啊喔欸耶啦嗎就都也還很不沒有這那在和跟個一')

def turns(text):
    parts = re.split(r'\n(?=### #\d+ ｜)', text)
    return {int(re.match(r'### #(\d+)', p).group(1)): p for p in parts if p.startswith('### #')}

def quotes(block):
    return re.findall(r'「([^」]+)」', block)

def content_chars(s):
    return {c for c in s if '一' <= c <= '鿿' and c not in STOP}

def echo_ratio(a, b):
    ca, cb = content_chars(a), content_chars(b)
    if not ca or not cb:
        return 0.0
    return len(ca & cb) / min(len(ca), len(cb))


# ★2026/11/6 玩家定：不硬接、不反駁。兩個偵測：
#  (1) 逐字反接：相鄰兩句，B 用到 A 的二字詞，且前面 6 字內有否定詞（沒有／不／才不／不是…）
#  (2) 反駁套語：「我又沒有說」「我沒有說」「我才不」「不是我說」等，整篇出現就列出
NEG = ('沒有', '沒', '不是', '不', '才不', '才沒', '又沒')
REJECT = re.compile(r'(我又沒有|我沒有說|我才不|我又不是|不是我說|我才沒有|我又沒說)')

def reverse_echo(qs):
    hits = []
    pairs = [(qs[i], qs[i + k]) for i in range(len(qs)) for k in (1, 2) if i + k < len(qs)]
    for a, b in pairs:
        if a.rstrip('。！？!?').endswith(('嗎', '呢', '？', '?')) or '是不是' in a:
            continue  # b 是在回答問題，不算硬接
        grams = {a[j:j + 2] for j in range(len(a) - 1)
                  if all('一' <= c <= '鿿' for c in a[j:j + 2])
                  and not all(c in STOP for c in a[j:j + 2])}
        for g in grams:
            for m in re.finditer(re.escape(g), b):
                before = b[max(0, m.start() - 6):m.start()]
                if any(n in before for n in NEG):
                    hits.append((a, b, g))
                    break
            else:
                continue
            break
    return hits

def reject_phrases(block):
    return REJECT.findall(block)

def lint(block):
    qs = quotes(block)
    n = len(qs)
    if n == 0:
        return None
    joined = ''.join(qs)
    part = sum(joined.count(p) for p in PARTICLES)
    qn = sum(1 for q in qs if q.endswith('？') or q.endswith('?'))
    one = sum(1 for q in qs if FILLER_ONE.match(q))
    youren = block.count('有人')
    echoes = [echo_ratio(qs[i], qs[i + 1]) for i in range(n - 1)]
    high = [i for i, e in enumerate(echoes) if e >= 0.5]
    return {
        '對白數': n,
        '語氣詞/百字': round(part / max(len(joined), 1) * 100, 1),
        '問句%': round(qn / n * 100, 1),
        '單字回應%': round(one / n * 100, 1),
        '「有人」': youren,
        '逐字接話(≥0.5)': f'{len(high)}/{max(n-1,1)}',
        '_high_pairs': [(qs[i], qs[i + 1]) for i in high[:5]],
        '硬接(逐字反接)': len(reverse_echo(qs)),
        '反駁套語': reject_phrases(block),
        '_reverse': reverse_echo(qs)[:5],
    }

if __name__ == '__main__':
    path = sys.argv[1]
    raw = open(path, encoding='utf-8').read()
    nums = [int(x) for x in sys.argv[2:]]
    if not nums:
        r = lint(raw.split('▶待選')[0])
        if r is None:
            print('沒有對白')
        else:
            pairs = r.pop('_high_pairs')
            rev = r.pop('_reverse')
            print(r)
            for a, b in pairs:
                print(f'    逐字接：「{a[:24]}」→「{b[:24]}」')
            for a, b, g in rev:
                print(f'    硬接（「{g}」被反過來）：「{a[:24]}」→「{b[:24]}」')
        sys.exit(0)
    ts = turns(raw)
    for k in nums:
        if k not in ts:
            print(f'#{k} 不存在'); continue
        r = lint(ts[k])
        if r is None:
            print(f'#{k} 沒有對白'); continue
        pairs = r.pop('_high_pairs')
        rev = r.pop('_reverse')
        print(f'#{k}', r)
        for a, b in pairs:
            print(f'    逐字接：「{a[:24]}」→「{b[:24]}」')
        for a, b, g in rev:
            print(f'    硬接（「{g}」被反過來）：「{a[:24]}」→「{b[:24]}」')
