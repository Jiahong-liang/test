# 用法：python -X utf8 -I doc/check_draft.py <草稿.md> [輸出檔]
# 2026/11/12 建：〈每回合〉第 4 步一次跑完（check_facts + tic_scan + 禁用詞 grep）。
# - 一律 UTF-8，避免 Windows cp950 主控台當掉重跑。
# - tic_scan 只掃「正文」：拿掉 ### 標題、〔時間地點〕行、▶ 行、待選區之後，免得日期、回合號、選項編號洗版。
# - 有給輸出檔就寫進檔案，主控台只印摘要；沒給就全部印出。
import os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BANNED = ['那個表情', '肩膀在抖', '嘴角', '門框']
HINT = ['臉紅', '耳朵紅']  # 2026/11/15 玩家：偶爾可用（一陣子一次）

def run(script, path):
    r = subprocess.run([sys.executable, '-X', 'utf8', '-I', os.path.join(HERE, script), path],
                       capture_output=True, encoding='utf-8', errors='replace')
    return (r.stdout + r.stderr).strip()

def prose_only(text):
    out = []
    for line in text.split('\n'):
        s = line.strip()
        if s.startswith('▶待選') or s.startswith('**▶待選') or s.startswith('待選（'):
            break
        if s.startswith('#') or s.startswith('▶') or (s.startswith('〔') and s.endswith('〕')):
            continue
        out.append(line)
    return '\n'.join(out)

CN_WORDS = ['挺', '瞧', '咱們', '玩意兒', '嘟囔', '慢悠悠', '方才', '敢情', '利索', '嗤笑', '沒有回頭', '簡直']


def guard(text):
    """機械守門：星期、課表、石頭手、稱呼、中國用語。只提示，不擋。"""
    import datetime as dt
    here = os.path.dirname(os.path.abspath(__file__))
    out = []
    body = prose_only(text)

    def ctx(m, src):
        return src[max(0, m.start() - 14):min(len(src), m.end() + 14)].replace('\n', ' ')

    m = re.search(r'^### #(\d+) ｜ (\d{1,2})/(\d{1,2})（(.)）', text, re.M)
    day = None
    if m:
        mo, da = int(m.group(2)), int(m.group(3))
        day = dt.date(1992 if mo >= 9 else 1993, mo, da)
        real = '一二三四五六日'[day.weekday()]
        if m.group(4) in '一二三四五六日' and m.group(4) != real:
            out.append(f'[星期] 標題 {mo}/{da} 寫（{m.group(4)}），實際是禮拜{real}')
        try:
            cal = open(os.path.join(here, '10_calendar.md'), encoding='utf-8').read()
            tt = dict(re.findall(r'^@課表 (.): (.*)$', cal, re.M))
            mine = tt.get(real, '').split('｜')[0]
            for subj in ['變形學', '魔法史', '符咒學', '藥草學', '天文學', '魔藥學', '黑魔法防禦術']:
                if subj in body and subj not in tt.get(real, ''):
                    k = re.search(subj, body)
                    out.append(f'[課表] 禮拜{real}沒有{subj}（那天：{mine or "沒課"}）；只是提到就略過 … {ctx(k, body)}')
        except OSError:
            pass
    else:
        out.append('[標題] 第一行不是「### #N ｜ M/D（週）…」（存檔前要補）')
    if day and day < dt.date(1993, 5, 29):
        for k in re.finditer(r'兩隻手|雙手|右手', body):
            out.append(f'[石頭手] 5/29 前她的右手是石頭、吊著（L357）；是別人的手就略過 … {ctx(k, body)}')
    narr = re.sub(r'「[^」]*」', '', body)
    for k in re.finditer(r'(?<![A-Za-z])Ida(?!lie)', narr):
        out.append(f'[稱呼] 旁白用了 Ida（旁白用「她」或 Idalie） … {ctx(k, narr)}')
    for k in re.finditer(r'「[^」]*(?<![A-Za-z])Daphne[^」]*」', body):
        out.append(f'[稱呼] 對白裡叫 Daphne：Ellery 叫她 Greengrass；是 Ida／Tracey 講的就略過 … {ctx(k, body)[:60]}')
    for w in CN_WORDS:
        for k in re.finditer(w, body):
            out.append(f'[用語] {w} … {ctx(k, body)}')
    return out[:40]


# 2026/11/16 玩家：「Lisa 不要只會畫圖」→ 招牌動作檢查。
# 同一段裡「人名＋招牌動作」同時出現，又在那個人最近三次出場用過 → 提示換一種。
# 名單是機械用的，不是規則；人物多了自己加。
LABELS = {
    'Lisa': r'畫|素描|綠墨水|筆記本',
    'Daphne|Greengrass': r'畫冊|炭筆|翻(了)?一頁|沒有抬頭|頭沒抬',
    'Anthony': r'下兩邊',
    'Terry': r'紅筆|衛星|星圖',
    'Michael': r'掃帚|騎枕頭',
    'Ernie': r'數|表格|念(信|公告)',
    'Tracey': r'尖叫|走音|唱',
    'Penelope': r'頭沒抬|闔書',
    'Hilliard': r'長長的|臉很長',
    'Luna': r'倒著看|謬論家',
    'Padma': r'社交版',
}


def label_check(text):
    sys.path.insert(0, HERE)
    import gm
    body = prose_only(text)
    paras = [p for p in re.split(r'\n\s*\n', body) if p.strip()]
    lines, rs = gm.rounds()
    m = re.search(r'^### #(\d+)', text, re.M)
    cur = int(m.group(1)) if m else 10 ** 9
    out = []
    for names, lab in LABELS.items():
        used = set()
        for p in paras:
            if re.search(names, p):
                used.update(k.group(0) for k in re.finditer(lab, p))
        if not used:
            continue
        seen = []
        for n, head, i, j in reversed(rs):
            if n >= cur:
                continue
            seg = '\n'.join(lines[i + 1:j]).split('▶待選')[0]
            ps = [p for p in re.split(r'\n\s*\n', seg) if re.search(names, p)]
            if not ps:
                continue
            hit = sorted({k.group(0) for p in ps for k in re.finditer(lab, p)} & used)
            seen.append((n, hit))
            if len(seen) >= 3:
                break
        rep = [f'#{n}「{"、".join(h)}」' for n, h in seen if h]
        if rep:
            who = names.split('|')[0]
            out.append(f'[招牌動作] {who}：這回合用了「{"、".join(sorted(used))}」，最近三次出場也用過 → {"；".join(rep)}（換一種他今天會做的事）')
    return out


def main():
    if len(sys.argv) < 2:
        print(__doc__ or '用法：check_draft.py 草稿.md [輸出檔]'); sys.exit(2)
    draft = sys.argv[1]
    text = open(draft, encoding='utf-8').read()
    report = []

    report.append('==== check_facts ====')
    report.append(run('check_facts.py', draft))

    fd, tmp = tempfile.mkstemp(suffix='.md'); os.close(fd)
    try:
        open(tmp, 'w', encoding='utf-8').write(prose_only(text))
        tic = run('tic_scan.py', tmp)
    finally:
        os.remove(tmp)
    report.append('==== tic_scan（只掃正文）====')
    report.append(tic or '無命中')

    report.append('==== 禁用詞 ====')
    hits = []
    for w in BANNED:
        for m in re.finditer(w, text):
            s = max(0, m.start() - 12); e = min(len(text), m.end() + 12)
            hits.append(f'[{w}] … {text[s:e].replace(chr(10), " ")}')
    report.append('\n'.join(hits) if hits else '無命中')

    report.append('==== 提示（偶爾可用，一陣子一次）====')
    hh = []
    for w in HINT:
        for m in re.finditer(w, text):
            s = max(0, m.start() - 12); e = min(len(text), m.end() + 12)
            hh.append(f'[{w}] … {text[s:e].replace(chr(10), " ")}')
    report.append('\n'.join(hh) if hh else '無命中')

    # ==== 設定守門（2026/11/15 加｜機械能抓的吃書先抓掉，其餘靠 brief／q.py）====
    gg = guard(text) + label_check(text)
    # 2026/11/17（L478）：輪替／限量規則從正文自動偵測（rhythm_check.py），不靠 delta 手填
    report.append('==== 節奏與輪替（rhythm_check；〔提示〕以外的要處理，或在「已查」寫為什麼略過）====')
    report.append(run('rhythm_check.py', draft) or '無命中')
    report.append('==== 設定守門（要逐條判斷；誤判就略過）====')
    report.append('\n'.join(gg) if gg else '無命中')

    full = '\n'.join(report) + '\n'
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) > 2:
        open(sys.argv[2], 'w', encoding='utf-8').write(full)
        counts = {}
        for line in tic.split('\n'):
            m = re.match(r'\[([^\]]+)\]', line)
            if m: counts[m.group(1)] = counts.get(m.group(1), 0) + 1
        print('tic_scan：' + ('、'.join(f'{k} {v}' for k, v in counts.items()) or '無'))
        print(f'禁用詞：{len(hits)}')
        print(f'全文：{sys.argv[2]}')
    else:
        print(full)

if __name__ == '__main__':
    main()
