# 用法：python -X utf8 -I doc/rhythm_check.py <草稿.md>        檢查草稿（跟 log 最後幾回合比）
#       python -X utf8 -I doc/rhythm_check.py --backtest 516 529   回測：把 log 裡每一回合當草稿，只跟它之前的回合比
# 2026/11/17 建（L478）：輪替／限量類規則以前只靠 delta 手填 `count:`，漏填就沒人提醒（#516–#528 路線連用 Anthony＋Daphne）。
# 這支直接從正文偵測，不靠手填。只提示，不擋；誤判就略過，但要在交稿的「已查」寫一句為什麼略過。
# 能抓的：陪同連用、琴房間隔、法文場數、〔同時・別處〕、不談兩人、熄燈收尾、梗（@梗 表＋重複短台詞）、「欸」、臉紅耳朵紅、爸講物理、選項問句、骨架（地點順序）。
# 抓不到的（靠判斷，見 00_rules〈最優先②-5〉）：互動模式不連用、他兩週主導一次、回扣量、漂亮的話、配角立體。
import datetime as dt
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gm  # noqa: E402

COMPANIONS = {
    'Anthony': r'Anthony', 'Daphne': r'Daphne|Greengrass', 'Tracey': r'Tracey|Davis',
    'Penelope': r'Penelope', 'Michael': r'Michael', 'Terry': r'Terry', 'Gemma': r'Gemma',
    'Hilliard': r'Hilliard', 'Percy': r'Percy', 'Stephen': r'Stephen',
}
ESCORT_PLACE = r'路線|天亮前|樓梯'           # 帶人的場景
PIANO_PLACE = r'琴房|練習室'
FRENCH = r"(?<![A-Za-z])(Je |Tu |Elle |Il |C'est|Non\.|Oui|Merci|Alors|Dommage|chérie|Bonjour|Bonne|Pourquoi|Qu'|Mais |Allez|Voilà|Tant pis|ma |mon |tes |les |des )"
LIGHTS_OUT = r'熄燈|燈熄|關燈|吹熄|床簾|被子|天花板|躺著|睡著|閉上眼睛|枕頭'
STOP_QUOTES = {'嗯。', '好。', '喔。', '……', '什麼？', '幹嘛？', '對。', '不要。', '沒有。', '我知道。', '好啦。', '好啊。', '欸。', '嗯？', '真的？', '……喔。', '……嗯。', '那個。', '不知道。', '沒事。', '謝謝。', '晚安。', '早。', '走了。', '走吧。', '是。', '不是。'}
PLACE_CAT = [('房間', r'那個房間|房間'), ('掃帚間', r'掃帚間'), ('琴房', PIANO_PLACE), ('路線', r'路線'),
             ('劍橋家', r'劍橋|Marlowe\s*家|家裡廚房|客廳|後院'), ('外公家', r'外公家|Macmillan'),
             ('倫敦家', r'倫敦家|de Valombre|倫敦大宅|倫敦分行'), ('巴黎', r'巴黎|訂製週|總行'),
             ('南法', r'南法|祖母家'), ('Greengrass家', r'Greengrass'), ('唱片行', r'Half Note|唱片行'),
             ('斜角巷', r'斜角巷|破釜|冰淇淋'), ('馬廄', r'馬廄'), ('活米村', r'活米村|三把掃帚|蜂蜜公爵'),
             ('月台火車', r'月台|火車|包廂|車站'),
             ('長桌', r'長桌|大廳'), ('交誼廳', r'交誼廳'), ('寢室', r'寢室'), ('圖書館', r'圖書館'),
             ('球場', r'球場|看台'), ('湖', r'湖'), ('廚房', r'廚房'), ('課', r'教室|課|溫室|天文塔'),
             ('走廊', r'走廊|樓梯|門口')]


def scenes(text):
    """[(地點, 是否Idalie段, 是否同時別處, 內文)]；待選之後不算。"""
    text = text.split('▶待選')[0]
    out, cur, buf = [], None, []
    for line in text.split('\n'):
        s = line.strip()
        m1 = re.match(r'^〔([^〕]+)〕(.{0,40})$', s)
        m2 = re.match(r'^── *Idalie｜(.+?) ──$', s)
        if m1 or m2:
            if cur is not None:
                out.append(cur + ('\n'.join(buf),))
            place = (m1.group(1) + m1.group(2)) if m1 else m2.group(1)
            cur = (place, bool(m2), '同時' in place)
            buf = []
        elif cur is not None and not s.startswith('### #') and not s.startswith('▶玩家選'):
            buf.append(line)
    if cur is not None:
        out.append(cur + ('\n'.join(buf),))
    return out


def quotes(text):
    return re.findall(r'「([^「」]{2,14})」', text)


def options_of(text):
    k = text.find('▶待選')
    if k < 0:
        return []
    return [l.strip() for l in text[k:].split('\n') if re.match(r'^\s*\d\.', l)]


def date_of(head):
    m = re.search(r'｜ (\d{1,2})/(\d{1,2})', head)
    if not m:
        return None
    mo, da = int(m.group(1)), int(m.group(2))
    return gm.near_date(mo, da)


def escort_set(sc):
    place, ida, _, body = sc
    if ida or not re.search(ESCORT_PLACE, place):
        return None
    head = body[:900]
    who = sorted(k for k, r in COMPANIONS.items() if re.search(r, head))
    if re.search(PIANO_PLACE, place) or ('天亮前' in place and 'Penelope' in head):
        who = sorted(set(who) | {'Penelope'}) if 'Penelope' in head else who
    return tuple(who) if who else None


def features(n, head, text):
    sc = scenes(text)
    prose = '\n'.join(s[3] for s in sc)
    f = {'n': n, 'head': head, 'date': date_of(head), 'scenes': sc}
    f['escorts'] = [e for e in (escort_set(s) for s in sc) if e]
    f['piano'] = any(re.search(PIANO_PLACE, s[0]) and len(s[3]) > 600 for s in sc)
    f['french'] = sum(1 for s in sc if len(re.findall(FRENCH, s[3])) >= 2 or re.search(r'(用|講|說|寫|念|回)(了)?法文|法文(說|講|寫|的短箋|回)|(是|用)法文|^法文。$', s[3], re.M))
    last_q = quotes(prose)[-1:] if quotes(prose) else []
    f['french_last'] = bool(last_q and re.search(FRENCH, last_q[0] + ' '))
    f['jesais'] = len(re.findall(r'Je sais', prose))
    f['elsewhere'] = any(s[2] for s in sc)
    f['no_couple'] = bool(re.search(r'配角整場|不談兩人', head)) or any(
        len(s[3]) >= 350 and not re.search(r'Idalie|Ida|de Valombre|Marlowe|Ellery|那個房間', s[3])
        if s[2] else (len(s[3]) >= 500 and not re.search(r'Idalie|Ida|de Valombre|那個房間', s[3]) and not s[1])
        for s in sc
    )
    f['in_france'] = any(re.search(r'巴黎|南法|祖母家|訂製週', s[0]) for s in sc)
    paras = [p for p in re.split(r'\n\s*\n', prose) if p.strip() and p.strip() != '---']
    f['lights'] = bool(paras and re.search(LIGHTS_OUT, '\n'.join(paras[-2:])))
    f['quotes'] = set(q for q in quotes(prose) if q not in STOP_QUOTES and len(re.sub(r'[。，？！…、—\s]', '', q)) >= 5 and not re.fullmatch(r'[A-Za-z .,!?。！？…\'-]+', q))
    f['eh'] = max([len(re.findall(r'欸', s[3])) for s in sc] or [0])
    f['blush'] = len(re.findall(r'臉紅|耳朵紅', prose))
    f['physics'] = any(re.search(r'爸|Julian', s[3]) and re.search(r'物理|定律|公式|力學|重力|光速|量子', s[3]) for s in sc)
    f['qopts'] = sum(1 for o in options_of(text) if '？' in o)
    cats = []
    for s in sc:
        c = next((name for name, r in PLACE_CAT if re.search(r, s[0])), '其他')
        c = ('I:' + c) if s[1] else ('同時' if s[2] else c)
        if not cats or cats[-1] != c:
            cats.append(c)
    f['skeleton'] = tuple(cats)
    f['prose'] = prose
    return f


def gags():
    st = gm.read('04_state.md')
    return dict(re.findall(r'^@梗 (.+?): (.*)$', st, re.M))


def paused():
    # 04〈梗暫停〉裡 @暫停 跟 @梗 同名的＝暫停中，出現就提醒（不看 8 回合）
    st = gm.read('04_state.md')
    return set(re.findall(r'^@暫停 (.+?): ', st, re.M))


def check(cur, hist):
    """cur＝這回合的 features；hist＝之前的回合 features（舊到新）。回傳警告列表。"""
    w = []
    cur_mode = gm.mode()
    # 1 陪同連用（00_rules 九-5、L477；暑假不在校內不檢）
    if cur_mode != '暑假':
        people = sorted({p for e in cur['escorts'] for p in e})
        recent = [h for h in hist if h['escorts']][-3:]
        for p in people:
            same = [h['n'] for h in recent if any(p in e for e in h['escorts'])]
            if same:
                w.append('[陪同] %s 這回合又在帶人／陪路，最近帶人的回合 #%s 也是他（九-5：帶人的人不是工具人；輪替、順路、一句帶過或撲空）'
                         % (p, '、#'.join(map(str, same))))
    # 2 琴房兩週（style 三、L355／L476；只在學期校內琴房檢）
    if cur_mode != '暑假' and cur['piano'] and cur['date']:
        last = next((h for h in reversed(hist) if h['piano'] and h['date']), None)
        if last and (cur['date'] - last['date']).days < 14:
            w.append('[琴房] 上次琴房整場 #%d（%s），隔 %d 天 < 14（原則可破例，要有理由並記 ledger）'
                     % (last['n'], last['date'], (cur['date'] - last['date']).days))
    # 3 法文（九-5：每 3 回合最多一場、不當最後一句、不重複 Je sais；暑假法國場放寬成提示）
    if cur['french']:
        fr_tag = '〔提示〕[法文]' if (cur_mode == '暑假' and cur.get('in_france')) else '[法文]'
        if cur['french'] > 1:
            w.append('%s 這回合有 %d 場法文（每 3 回合最多一場%s）' % (fr_tag, cur['french'], '；法國場可放寬' if fr_tag.startswith('〔') else ''))
        near = [h['n'] for h in hist[-2:] if h['french']]
        if near:
            w.append('%s #%s 已經有法文（每 3 回合最多一場%s）' % (fr_tag, '、#'.join(map(str, near)), '；法國場可放寬' if fr_tag.startswith('〔') else ''))
        if cur['french_last']:
            w.append('[法文] 最後一句台詞是法文（不當最後一句）')
    if cur['jesais'] and any(h['jesais'] for h in hist[-8:]):
        w.append('[法文] 「Je sais」最近 8 回合用過')
    # 4 同時別處（原作同步：最晚每 2–3 回一次）
    if not cur['elsewhere'] and not any(h['elsewhere'] for h in hist[-2:]):
        w.append('[同時別處] 連續 3 回合沒有〔同時・別處〕')
    # 5 不談兩人（L475）
    if not cur['no_couple'] and not any(h['no_couple'] for h in hist[-2:]):
        w.append('[不談兩人] 連續 3 回合沒有一場完全不談 Ellery×Ida 的戲（偵測：沒提 Idalie／房間、夠長的一場）')
    # 6 熄燈收尾（五回合內不重複）
    if cur['lights']:
        near = [h['n'] for h in hist[-4:] if h['lights']]
        if near:
            w.append('[收尾] 熄燈／睡著收尾，#%s 也是（五回合內不重複）' % '、#'.join(map(str, near)))
    # 7 梗（00_rules 最優先②-7：每 8 回合最多一次、不連續兩回合）
    stop = paused()
    for name, rx in gags().items():
        if re.search(rx, cur['prose']):
            if name in stop:
                w.append('[梗] 「%s」暫停中（04〈梗暫停〉），這回合又用了' % name)
                continue
            used = [h['n'] for h in hist[-7:] if re.search(rx, h['prose'])]
            if used:
                w.append('[梗] 「%s」最近 8 回合用過：#%s' % (name, '、#'.join(map(str, used))))
    for q in sorted(cur['quotes']):
        used = [h['n'] for h in hist[-7:] if q in h['quotes']]
        if len(used) >= 1:
            w.append('〔提示〕[重複台詞] 「%s」最近 8 回合出現過：#%s（自然重複就略過；是回扣的話，回扣一回合最多一兩處）' % (q, '、#'.join(map(str, used))))
    # 8 欸、臉紅、物理、選項
    if cur['eh'] > 2:
        w.append('[欸] 同一場用了 %d 次「欸」（每場最多一兩次）' % cur['eh'])
    if cur['blush'] and '臉紅耳朵紅' not in stop and any(h['blush'] for h in hist[-3:]):
        w.append('[臉紅] 臉紅／耳朵紅最近 3 回合用過（一陣子一次）')
    if cur['physics']:
        last = next((h for h in reversed(hist) if re.search(r'爸|Julian', h['prose'])), None)
        if last and last['physics']:
            w.append('[爸] 爸又講物理，上次出場 #%d 也講（連續就是標籤）' % last['n'])
    if cur['qopts'] > 1:
        w.append('[選項] 問句型選項 %d 個（最多一個）' % cur['qopts'])
    # 9 骨架：地點順序（不算長桌、其他）跟前兩回合的共同子序列 ≥3 → 套版
    def core(t):
        return [x for x in t if x not in ('長桌', '其他')]
    def lcs(a, b):
        d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
        for i in range(len(a)):
            for j in range(len(b)):
                d[i + 1][j + 1] = d[i][j] + 1 if a[i] == b[j] else max(d[i][j + 1], d[i + 1][j])
        return d[-1][-1]
    for h in hist[-2:]:
        if lcs(core(cur['skeleton']), core(h['skeleton'])) >= 3:
            w.append('[骨架] 地點順序跟 #%d 太像：%s ／ %s（開場、視角、收尾、地點至少兩項不同）'
                     % (h['n'], '→'.join(cur['skeleton']), '→'.join(h['skeleton'])))
    return w


def log_features(upto=None):
    lines, rs = gm.rounds(pending=True)  # 2026/11/20：連 _pending 未存回合
    out = []
    for n, head, i, j in rs:
        if upto is not None and n >= upto:
            break
        out.append(features(n, head, '\n'.join(lines[i:j])))
    return out


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) >= 2 and sys.argv[1] == '--backtest':
        a, b = int(sys.argv[2]), int(sys.argv[3])
        allf = log_features()
        idx = {f['n']: k for k, f in enumerate(allf)}
        total = 0
        for n in range(a, b + 1):
            if n not in idx:
                continue
            k = idx[n]
            ws = check(allf[k], allf[max(0, k - 12):k])
            total += len(ws)
            print('#%d %s｜骨架 %s｜陪同 %s' % (n, allf[k]['date'], '→'.join(allf[k]['skeleton']),
                                          '；'.join('＋'.join(e) for e in allf[k]['escorts']) or '—'))
            for x in ws:
                print('   ' + x)
        print('合計 %d 則' % total)
        return
    if len(sys.argv) < 2:
        print('用法：rhythm_check.py 草稿.md ／ --backtest 起 迄'); sys.exit(2)
    text = open(sys.argv[1], encoding='utf-8').read()
    m = re.search(r'^### #(\d+)(.*)$', text, re.M)
    n = int(m.group(1)) if m else 10 ** 9
    cur = features(n, m.group(0) if m else '', text)
    hist = log_features(upto=n)[-12:]
    ws = check(cur, hist)
    print('\n'.join(ws) if ws else '無命中')


if __name__ == '__main__':
    main()
