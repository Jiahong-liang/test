# SessionStart / PreInvocation hook（Claude Code: .claude/settings.json｜Antigravity: .agents/hooks.json）
# 2026/11/17 玩家：前情摘要後沒重讀 00_rules、style → 記性、回聲、不是X是Y 全失靈。
# 2026/11/24（L616）：補 --agy 模式支援 Antigravity 原生 PreInvocation hook，玩家說「繼續之前進度」即自動注入。
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MARK = re.compile(r'doc/brief\.py|Idalie|霍格華茲|de Valombre|Ellery')
AGY_TRIGGER = re.compile(r'繼續之前進度|繼續進度|從上次繼續|霍格華茲|Idalie|Ellery|de Valombre|跑戲|開局|劇情|存檔|#[0-9]{3}')
AGY_RESUME = re.compile(r'繼續之前進度|繼續進度|從上次繼續|重新開局')


def is_pure_game_repo():
    """以遊戲檔結構辨識（有 doc/00_rules.md 與 doc/04_state.md，且無無關程式專案特徵），不因根目錄放了匯出 .txt 就誤判。"""
    if not (os.path.isfile(os.path.join(HERE, '00_rules.md')) and os.path.isfile(os.path.join(HERE, '04_state.md'))):
        return False
    other_project = {'package.json', 'pyproject.toml', 'Cargo.toml', 'go.mod', 'pom.xml', 'src'}
    names = set(os.listdir(ROOT))
    return not (names & other_project)


def is_game(data, agy_mode=False):
    if agy_mode:
        # Antigravity PreInvocation：invocationNum 是「本回合第幾次呼叫模型」，initialNumSteps 才是整個 session 累積步數
        if data.get('invocationNum', 1) != 1:
            return False
        user_txt = data.get('lastUserInput') or ''
        # 情況 A：玩家明確喊重開／接續口令（新 session 或壓縮後都有效）
        if AGY_RESUME.search(user_txt):
            return True
        # 情況 B：全新 session 首輪（initialNumSteps <= 5）且為純遊戲 repo 或帶遊戲字眼；對話中段講「存檔／Idalie」不重複洗版
        if data.get('initialNumSteps', 0) <= 5:
            return is_pure_game_repo() or bool(AGY_TRIGGER.search(user_txt))
        return False
    if is_pure_game_repo():
        return True
    tp = data.get('transcript_path') or data.get('transcriptPath') or ''
    try:
        with open(tp, 'rb') as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - 4_000_000))
            return bool(MARK.search(f.read().decode('utf-8', 'ignore')))
    except OSError:
        return False


def build_message(src):
    sys.path.insert(0, HERE)
    try:
        import brief
        core = brief.core_rules_text()
    except Exception as e:  # 規則摘錄拿不到也要把指示送出去
        core = f'（摘錄失敗：{e}）'
    try:
        import gm
        last = gm.last_saved()
        cur_mode = gm.mode()
        n_mail = len(gm.in_transit_mail())
        pend = [n for n, _, _ in gm.pending_rounds() if n > last]
    except Exception:
        last, cur_mode, n_mail, pend = 0, '學期', 0, []
    ptxt = f'\n★目前狀態：@模式 {cur_mode}｜最後存檔 #{last}｜在途信 {n_mail} 封（寫 Idalie 側簡報請加 --pov Idalie；寄／收信用 delta 的 mail+／mail-）。\n'
    if pend:
        ptxt += (f'★未存回合：#{pend[0]}' + (f'–#{pend[-1]}' if len(pend) > 1 else '') +
                 f'（doc/_pending，04 還停在 #{last}）。劇情、種子、知情以 _pending 的全文和 delta 為準，不以前情摘要為準；'
                 + ('已累積 4 回合以上：玩家說「繼續」或選選項 → 先存檔（00_rules〈存檔程序〉）。' if len(pend) >= 4 else '') + '\n')
    return f'''【霍格華茲 GM｜引擎 2.0 規則注入（Hook: {src}）】
這是 hook 自動注入的，不是玩家訊息。對話剛{'被壓縮' if src == 'compact' else '開始或接續'}，前情摘要不是規則。
寫下一回合之前，先照 00_rules〈重開程序〉：
1. 整檔讀 doc/00_rules.md 與 doc/style.md（合計 ~11KB）。
2. 跑 brief.py --last 與 check_consistency.py；動筆前跑 brief.py --cast 核心 [--side 路過] [--pov Idalie]（預設 2.0 精簡模式直接輸出）。
3. 草稿寫 doc/_pending/N.md＋極簡 N.delta.md（不寫官僚已查），跑 post.py N 過四條硬紅線守門＋試存。
4. 對話交稿只貼路徑＋待選＋【近期看點（無劇透）】；把算力放在戲劇張力、對白火花與真實情緒。
{ptxt}
核心紅線：
{core}'''


def main():
    agy_mode = '--agy' in sys.argv
    # ★2026/12/13：新對話／compact 時清掉 brief 的「本對話已印過人物卡」紀錄，讓下一次 brief 整份重印
    if not agy_mode:
        try:
            os.remove(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_pending', 'brief_seen.txt'))
        except OSError:
            pass
    try:
        data = json.load(sys.stdin)
    except Exception:
        data = {}
    sys.stdout.reconfigure(encoding='utf-8')
    if not is_game(data, agy_mode=agy_mode):
        if agy_mode:
            print(json.dumps({'injectSteps': []}))
        return
    src = data.get('source') or data.get('hookEventName') or ('PreInvocation' if agy_mode else 'startup')
    msg = build_message(src)
    if agy_mode:
        print(json.dumps({'injectSteps': [{'systemMessage': {'systemMessage': msg}}]}, ensure_ascii=False))
    else:
        print(msg)


if __name__ == '__main__':
    main()
