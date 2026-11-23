# SessionStart hook（.claude/settings.json，compact／resume／startup 都會跑）
# 2026/11/17 玩家：前情摘要後沒重讀 00_rules、style → 記性、回聲、不是X是Y 全失靈。
# 這支把「重開程序」和判斷型規則直接塞進對話，不靠 GM 自己記得去讀。
# - 只用標準函式庫；跟著 doc/ 進 git，換電腦 clone 下來就有。
# - 不是霍格華茲的對話就安靜（data-analyze 也拿來做別的分析）：
#   repo 根目錄只有 doc/ ＝純遊戲 clone → 一律注入；否則看對話紀錄有沒有遊戲的字。
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MARK = re.compile(r'doc/brief\.py|Idalie|霍格華茲|de Valombre')


def is_game(data):
    names = {n for n in os.listdir(ROOT) if not n.startswith('.')}
    if names <= {'doc', 'AGENTS.md', 'CLAUDE.md', 'GEMINI.md'}:
        return True
    tp = data.get('transcript_path') or ''
    try:
        with open(tp, 'rb') as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - 4_000_000))
            return bool(MARK.search(f.read().decode('utf-8', 'ignore')))
    except OSError:
        return False


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        data = {}
    if not is_game(data):
        return
    sys.path.insert(0, HERE)
    try:
        import brief
        core = brief.core_rules_text()
    except Exception as e:  # 規則摘錄拿不到也要把指示送出去
        core = f'（摘錄失敗：{e}）'
    src = data.get('source', '')
    # 2026/11/20：未存回合在 doc/_pending（摘要會掉細節，以檔案為準）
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
                 + ('已累積 2 回合以上：玩家說「繼續」或選選項 → 先存檔（00_rules〈存檔〉）。' if len(pend) >= 2 else '') + '\n')
    sys.stdout.reconfigure(encoding='utf-8')
    print(f'''【霍格華茲 GM｜規則注入（SessionStart: {src}）】
這是 hook 自動注入的，不是玩家訊息。對話剛{'被壓縮' if src == 'compact' else '開始或接續'}，前情摘要不是規則。
寫下一回合之前，先照 00_rules〈重開程序〉：
1. 用 Read 整檔讀 doc/00_rules.md、doc/style.md（兩檔都要讀完，不能只讀摘錄）。
2. 跑 brief.py（每回合也會印下面這段摘錄）。
3. 交稿的「已查」第一行寫：規則已注入（hook）＋已整檔讀 00_rules、style。
4. check_draft〈判斷型〉每條都要在「已查」交代（回想清單逐條寫：誰回想、記性強或弱、理由）。
{ptxt}
以下是 style.md 判斷型規則摘錄：

{core}''')


if __name__ == '__main__':
    main()
