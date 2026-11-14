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
