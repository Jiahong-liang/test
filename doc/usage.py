#!/usr/bin/env python3
"""每回合實際用量（L1118，2026/12/03）：讀 Claude Code 對話紀錄，列每個玩家訊息的輸出 token、快取讀取、分鐘數。

用法：python3 -X utf8 -I doc/usage.py [--last N] [--all-sessions]
  預設看最新一個 session 的最後 8 則玩家訊息；標 ★ 的是那一則寫了 _pending/N.md（＝跑了一回合）。
基準（2026/12/03 量，舊流程、同 session 9 回）：輸出 33k–49k｜快取讀 3.5M–6M｜5–15 分。
目標：品質不降下，輸出與時間約減半；不達標照實報，不硬湊。
其他環境（agy 等）沒有這份紀錄就印「找不到」，不影響遊戲。
時機（原 00_rules〈每回合〉8，L1213 搬來）：`python3 -X utf8 -I doc/usage.py` 列每回合實際輸出 token、快取讀取、分鐘數。機制改動後連跑幾回量一次、每 10 回 save.py 自動跑 `health.py`（紅燈進紅線卡）時一起量；不達標照實報，品質優先於省量，品質掉了就退回舊做法。
"""
import json
import os
import re
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.expanduser('~/.claude/projects/' + re.sub(r'[^A-Za-z0-9]', '-', ROOT))


def turns(path):
    out, cur, seen = [], None, set()
    for line in open(path, encoding='utf-8'):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        m = d.get('message') or {}
        if d.get('type') == 'user' and isinstance(m.get('content'), str) and not m['content'].startswith('<'):
            cur = {'q': m['content'][:24].replace('\n', ' '), 'out': 0, 'cr': 0, 'calls': 0,
                   'round': '', 't0': d.get('timestamp'), 't1': d.get('timestamp')}
            out.append(cur)
            continue
        if cur is None or d.get('type') != 'assistant':
            continue
        cur['t1'] = d.get('timestamp') or cur['t1']
        u, mid = m.get('usage'), m.get('id')
        if u and mid not in seen:
            seen.add(mid)
            cur['calls'] += 1
            cur['out'] += u.get('output_tokens', 0)
            cur['cr'] += u.get('cache_read_input_tokens', 0)
        for c in m.get('content') or []:
            if isinstance(c, dict) and c.get('type') == 'tool_use':
                k = re.search(r'_pending/(\d+)\.md', json.dumps(c.get('input', {}), ensure_ascii=False))
                if k:
                    cur['round'] = '#' + k.group(1)
    return out


def minutes(t):
    try:
        a = datetime.fromisoformat(t['t0'].replace('Z', '+00:00'))
        b = datetime.fromisoformat(t['t1'].replace('Z', '+00:00'))
        return round((b - a).total_seconds() / 60, 1)
    except (TypeError, ValueError, AttributeError):
        return -1


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    n = int(sys.argv[sys.argv.index('--last') + 1]) if '--last' in sys.argv else 8
    if not os.path.isdir(PROJ):
        print('找不到 Claude Code 對話紀錄（非 Claude Code 環境）'); return
    files = sorted((os.path.join(PROJ, f) for f in os.listdir(PROJ) if f.endswith('.jsonl')),
                   key=os.path.getmtime, reverse=True)
    if not files:
        print('找不到對話紀錄'); return
    rows = []
    if '--all-sessions' in sys.argv:
        for f in reversed(files):
            rows += turns(f)
    else:
        # 同時開著畫圖等別的 session 時，最新檔不一定是遊戲：取最新一個「有寫過 _pending 回合」的 session
        for f in files:
            rows = turns(f)
            if any(t['round'] for t in rows):
                break
        else:
            rows = turns(files[0])
    for t in rows[-n:]:
        star = '★' + t['round'] if t['round'] else '  '
        print(f"{star:7} 輸出 {t['out']:>7,}｜快取讀 {t['cr'] / 1e6:5.2f}M｜呼叫 {t['calls']:>3}｜{minutes(t):>5} 分｜{t['q']}")


if __name__ == '__main__':
    main()
