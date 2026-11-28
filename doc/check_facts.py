#!/usr/bin/env python3
"""check_facts.py：寫完草稿後的事實查核（只報告，不改任何檔案）。

用法：
    python3 -I doc/check_facts.py <草稿路徑> [--log doc/05_log_y2.md]

檢查四項：
    1. 人名：草稿裡的英文人名，在 02_registry／01_world 找不到 → 列出（可能是筆誤或新路人）
    2. 課程—老師：同一行出現課名又出現老師，老師對不上 01 八 的課表 → WARN
    3. 梗：草稿用到的梗關鍵字，若近 GAG_WINDOW 回合已出現，或上一回就出現 → WARN
    4. 回合號：草稿標題的 #N 與 log 最大回合 +1 對不上 → INFO（草稿可能還沒接上）

判定為提醒，不是違規；每一條要逐條判斷。
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gm  # noqa: E402
REG = os.path.join(HERE, '02_registry.md')
REG_Y1 = os.path.join(HERE, 'cold', '02_registry_y1.md')
WORLD = os.path.join(HERE, '01_world.md')
LOG = os.path.join(HERE, gm.CUR_LOG)  # 預設透過 gm.rounds 讀近期回合（含 y2＋y3＋_pending）

# 依 gm.CUR_YEAR 自動切換各年級教授（★去寫死：換年級不用改程式）
_DADA_BY_YEAR = {1: 'Quirrell', 2: 'Lockhart', 3: 'Lupin', 4: 'Moody', 5: 'Umbridge', 6: 'Snape', 7: 'Carrow'}


def subject_teacher(year=None):
    y = year or gm.CUR_YEAR
    return {
        '變形': 'McGonagall',
        '符咒': 'Flitwick',
        '魔藥': 'Slughorn' if y >= 6 else 'Snape',
        '藥草': 'Sprout',
        '天文': 'Sinistra',
        '魔法史': 'Binns',
        '防禦術': _DADA_BY_YEAR.get(y, 'Lupin'),
        '奇獸': 'Kettleburn' if y <= 2 else 'Hagrid',
        '占卜': 'Trelawney',
        '算命': 'Vector',
        '古代魔文': 'Babbling',
        '麻瓜研究': 'Burbage',
    }


SUBJECT_TEACHER = subject_teacher()
TEACHER_ZH = {'麥教授': 'McGonagall', '海格': 'Hagrid', '鄧不利多': 'Dumbledore'}
KNOWN_TEACHERS = set(SUBJECT_TEACHER.values()) | set(_DADA_BY_YEAR.values()) | {
    'Slughorn', 'Snape', 'Kettleburn', 'Hagrid', 'Hooch', 'Pomfrey', 'Pince', 'Filch', 'Dumbledore'
}

# 梗限量統一交由 rhythm_check.py 讀 04_state @梗（單一來源，不再雙頭維護）
GAG_WINDOW = 8

# 英文大寫開頭、但不是人名的常見字
NOT_NAMES = {'The', 'And', 'But', 'Not', 'Yes', 'What', 'That', 'This', 'When', 'Then',
             'You', 'She', 'His', 'Her', 'Ellery', 'Idalie', 'Daphne', 'Tracey',
             'Terry', 'Michael', 'Anthony', 'Stephen', 'Roz', 'Roger', 'Cassandra',
             'Idalie', 'Hogwarts', 'Mrs', 'Filch', 'Pomfrey', 'Flitwick', 'Snape',
             'McGonagall', 'Dumbledore', 'Sprout', 'Binns', 'Hooch', 'Sinistra',
             'Lockhart', 'Quirrell', 'Pince', 'Norris', 'Ravenclaw', 'Slytherin',
             'Gryffindor', 'Hufflepuff', 'OK', 'AM', 'PM'}


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def split_log(text):
    """回傳 {回合號: 全文}，依 '### #N' 標題切開。"""
    parts = re.split(r'(?m)^### #(\d+)', text)
    turns = {}
    for i in range(1, len(parts) - 1, 2):
        turns[int(parts[i])] = parts[i + 1]
    return turns


def check_names(draft, registry_text):
    tokens = set(re.findall(r"\b[A-Z][a-zA-Z'\-]{2,}\b", draft))
    unknown = []
    for t in sorted(tokens):
        if t in NOT_NAMES:
            continue
        if t not in registry_text:
            unknown.append(t)
    return unknown


def check_subjects(draft, year=None):
    st_map = subject_teacher(year)
    warns = []
    for lineno, line in enumerate(draft.splitlines(), 1):
        for subj, expected in st_map.items():
            if subj not in line:
                continue
            mentioned = [t for t in KNOWN_TEACHERS if re.search(r'\b' + t + r'\b', line)]
            for zh, en in TEACHER_ZH.items():
                if zh in line and en not in mentioned:
                    mentioned.append(en)
            wrong = [t for t in mentioned if t != expected and t in st_map.values()]
            if wrong:
                warns.append(f'第 {lineno} 行：「{subj}」應由 {expected} 教，這行出現 {", ".join(wrong)}')
    return warns


def check_gags(draft, turns):
    # 04_state @梗 統一由 rhythm_check.py 檢核（單一來源）；此處僅保留最小經典字面梗（不在 @梗 裡者）
    warns = []
    if not turns:
        return warns
    last_n = max(turns)
    recent = [n for n in turns if n > last_n - GAG_WINDOW]
    for kw in ('奶奶', '肉桂', '岩餅', '耳罩', '耳屎', '布丁', '薯條', '紅筆', '副歌'):
        if kw not in draft:
            continue
        hits = [n for n in sorted(recent) if kw in turns[n]]
        if hits:
            warns.append(f'梗「{kw}」近 {GAG_WINDOW} 回已出現在 #{", #".join(map(str, hits))}')
        if last_n in hits or (last_n - 1) in hits:
            warns.append(f'梗「{kw}」與上一回連續（不可連續兩回）')
    return warns


def check_turn_number(draft, turns):
    m = re.search(r'### #(\d+)', draft)
    if not m or not turns:
        return None
    n = int(m.group(1))
    expected = max(turns) + 1
    if n != expected:
        return f'草稿標題是 #{n}，log 最大回合是 #{max(turns)}，預期 #{expected}（草稿可能跳號或還沒接上）'
    return None


def main():
    ap = argparse.ArgumentParser(description='寫完草稿後的事實查核（只報告）')
    ap.add_argument('draft', help='草稿檔路徑')
    ap.add_argument('--log', default='', help='指定單一 log 檔（省略時自動用 gm.rounds 含 y2＋y3＋_pending）')
    args = ap.parse_args()

    draft = read(args.draft)
    registry_text = read(REG) + (read(REG_Y1) if os.path.exists(REG_Y1) else '') + read(WORLD)
    if args.log:
        turns = split_log(read(args.log))
    else:
        lines, rs = gm.rounds(pending=True)
        m = re.search(r'^### #(\d+)', draft, re.M)
        cur = int(m.group(1)) if m else 10 ** 9
        turns = {n: '\n'.join(lines[i:j]) for n, _, i, j in rs if n < cur}

    print('== 1. 人名（英文，名冊與課表找不到）==')
    unknown = check_names(draft, registry_text)
    print('  無' if not unknown else '  ' + '、'.join(unknown) + '（逐一確認是筆誤、暱稱，或新路人）')

    print('== 2. 課程—老師 ==')
    subj = check_subjects(draft)
    print('  無 WARN' if not subj else '\n'.join('  WARN ' + w for w in subj))

    print(f'== 3. 梗（近 {GAG_WINDOW} 回與連續）==')
    gags = check_gags(draft, turns)
    print('  無 WARN' if not gags else '\n'.join('  WARN ' + g for g in gags))

    print('== 4. 回合號 ==')
    tn = check_turn_number(draft, turns)
    print('  ' + (f'INFO {tn}' if tn else '對得上'))

    return 0


if __name__ == '__main__':
    sys.exit(main())
