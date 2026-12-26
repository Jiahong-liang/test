# 用法：python -X utf8 -I doc/check_draft.py <草稿.md> [輸出檔]
# 2026/11/12 建：〈每回合〉第 4 步一次跑完（check_facts + tic_scan + 禁用詞 grep）。
# - 一律 UTF-8，避免 Windows cp950 主控台當掉重跑。
# - tic_scan 只掃「正文」：拿掉 ### 標題、〔時間地點〕行、▶ 行、待選區之後，免得日期、回合號、選項編號洗版。
# - 有給輸出檔就寫進檔案，主控台只印摘要；沒給就全部印出。
# - 2026/12/13（省 token）：有給輸出檔時，終端預設印「要處理清單」（quiet_actions）＋CHECK_END 碼，
#   不必再 Read 全文：拿掉標題行／▶待選與已查區的課表誤判、tic_scan 只留 直／招牌句／短句連發／日期以外的阿拉伯數字、
#   對白逐句自審（整場對白清單）只在全文。加 --full 回舊儀表板（要讀全文）。
import os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gm  # noqa: E402
BANNED = ['那個表情', '肩膀在抖', '嘴角', '門框', '一個人扛', '背挺得筆直', '漂亮話']
# L1125（玩家 2026/12/03）：「那就 X」冷面定案接話，只掃正文對白開頭；「那就好」「那就是」與問句不算
BANNED_DLG = r'「(?:……|…)?那(?:就|你就|妳就|你|妳)(?!好|是)[^」？?]{0,24}[。！]?」'
HINT = ['臉紅', '耳朵紅']  # 2026/11/15 玩家：偶爾可用（一陣子一次）；★L1412：私下每場最多一次、人前照停（04 @梗）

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

CN_WORDS = ['挺', '瞧', '咱們', '玩意兒', '撂', '蔫', '嘟囔', '巴巴地', '慢悠悠', '方才', '敢情',
            '滲人', '利索', '噌地', '嗤笑', '引見', '禮數周到', '疏淡', '醞釀', '促狹', '判若兩人',
            '沒有回頭', '簡直', '外頭', '裡頭', '這兒', '那兒', '待會兒', '勁兒', '胳膊', '老爺',
            '老夫人', '身子骨', '晦氣', '痛快', '倒還好', '倒是', '老糊塗', '哎呀', '麻袋',
            '苦巴巴', '硬朗', '嘮叨', '琢磨', '折騰', '摳門', '壓根', '估摸', '磨嘰', '消停', '得瑟',
            '夠嗆', '一五一十', '下午好', '早上好', '晚上好', '裡間', '丫頭', '咯噔', '上頭', '下頭',
            '吃過午飯', '光顧著', '扯著嗓門', '兄妹',
            # 玩家 2026/12/16：#761–#815 幾乎每回都有「張開嘴，又閉起來」＝tic，用動作或直接講出來代替
            '張開嘴', '把嘴巴閉起來',
            # L617：台灣日常口語補漏
            '早飯', '午飯', '晚飯', '行啊', '成吧', '沒準', '得了吧', '可不是嘛', '可不是嗎',
            '哪兒', '這會兒', '那會兒', '一會兒', '別介', '聽到了沒', '大叔',
            # L644/L645：#670 補漏——大陸貴族譯製腔／古裝老爺腔／書面大陸詞
            '賞臉', '請便', '失禮了', '失禮、', '多謝', '令嬡', '令尊', '省心', '說起來',
            '如今', '有魄力', '鬧停課', '爭得不可開交', '天花亂墜', '有沒有榮幸', '是我打擾了',
            '少說也有', '向來', '叨擾', '有勞', '告辭', '久違', '見笑', '約莫', '非說', '體統']

MODERN_SLANG = ['笑死', '傻眼', '超扯', '太扯', '超狂', '好扯', '破防', '躺平', '扯爆', '爽爆',
                '誇張死', '無言', '太神了', '超爽', '賊笑', '欠揍', '笑到飆淚', '笑到拍桌',
                '驚天動地', '氣急敗壞', '哭笑不得']


def option_spoiler_check(text):
    """L647：機械攔截待選區（▶待選～已查）洩露內部編號（C###/L###/種###/@模式）造成劇透。"""
    m = re.search(r"▶待選[^\n]*\n(.*?)(?=\n已查[：:]|\Z)", text, re.S)
    if not m:
        return []
    out = []
    for line in m.group(1).splitlines():
        s = line.strip()
        if not re.match(r"^\d+\.\s+", s):
            continue
        bad = re.findall(r"(?:\b[CL]\d{3,4}\b|種\d{3,4}|@模式)", s)
        if bad:
            out.append(f"[選項劇透] 待選選項洩露內部編號 {'/'.join(bad)}（L647：選項只寫當下可做行動，不劇透排程結果）… {s[:55]}")
    return out


def railroad_check(text, delta_text=None):
    """防「把該演的演完」機械提醒：①單回消化 ≥3 條 C 排程警示 ②待選選項過少或缺少自由行動警示。
    ★2026/12/07 Claude×agy：有 delta 就只數 done／beat（真的推主拍或收尾）；cal_note（背景一句、進度）不算，
    誠實寫 cal_note 不被當成趕劇情，才不會逼人把 C 編號藏起來。"""
    out = []
    m_chk = re.search(r"已查[：:](.*)$", text, re.S)
    if delta_text is not None:
        pushed = set()
        cur = None
        for line in delta_text.splitlines():
            mk = re.match(r"^([a-z_+-]+):\s*(.*)$", line)
            if mk:
                cur = mk.group(1)
                rest = mk.group(2)
            else:
                rest = line
            if cur == "done":
                pushed.update(re.findall(r"\b(C\d{3,4})\b", rest))
            elif cur == "beat":
                pushed.update(re.findall(r"^\s*-?\s*(C\d{3,4})\b", rest))
        if len(pushed) >= 3:
            out.append(f"[趕劇情/消清單] 本回 done／beat 推了 {len(pushed)} 條排程（{'、'.join(sorted(pushed))}）→ 預設每回最多推 1 條 C，確認是否為了趕表壓縮互動")
        m_chk = None
    if m_chk:
        done_c = set()
        for seg in re.split(r"[；｜。\n]", m_chk.group(1)):
            if re.search(r"收|演完|推進|完成|兌現|排程", seg):
                done_c.update(re.findall(r"\b(C\d{3,4})\b", seg))
        done_c = sorted(done_c)
        if len(done_c) >= 3:
            out.append(f"[趕劇情/消清單] 本回一次推進／收尾 {len(done_c)} 條排程（{'、'.join(done_c)}）→ 預設每回最多推 1 條 C，確認是否為了趕表壓縮互動")
    m_opt = re.search(r"▶待選[^\n]*\n(.*?)(?=\n已查[：:]|\Z)", text, re.S)
    if m_opt:
        opts = [l.strip() for l in m_opt.group(1).splitlines() if re.match(r"^\d+\.\s+", l.strip())]
        if opts and len(opts) < 3:
            out.append(f"[選項彈性] ▶待選只有 {len(opts)} 個選項（建議至少 3 個具實質分叉的行動＋自由行動）")
        if opts and not any(re.search(r"自由行動|自由|自訂|輸入", o) for o in opts) and "自由行動" not in m_opt.group(1):
            out.append("[選項彈性] ▶待選未附「自由行動」出口（確認是否刻意強制單線）")
    return out


def wildcard_audit_check(text, receipt=None):
    """L647：#679 起強制要求已查區附「變局：…」事後驗證，並跨檔比對 brief.py 寫出的當回檢定收據防謊報。"""
    m_hd = re.search(r"^### #(\d+)\b", text, re.M)
    if not m_hd:
        return []
    rnum = int(m_hd.group(1))
    if rnum < 679:
        return []
    m_chk = re.search(r"已查[：:](.*)$", text, re.S)
    chk_txt = m_chk.group(1) if m_chk else ""
    m_wc_line = re.search(r"變局[：:][^\n｜]*", chk_txt)  # ★2026/12/07 抽籤合併一行：切在｜，免得 Ida 出手的「冷卻中」被算進來
    out = []
    if not m_wc_line or not re.search(r"未觸發|冷卻中|已演|延續|W\d+", m_wc_line.group(0)):
        out.append(f"[變局紀錄] #{rnum} 已查區缺少「變局：未觸發／冷卻中／已演 W#」事後驗證行（L647）")
        wc_line = ""
    else:
        wc_line = m_wc_line.group(0)
    if receipt is None:
        for rcp in gm.roll_receipt_paths():
            if os.path.isfile(rcp):
                try:
                    receipt = open(rcp, encoding="utf-8").read().strip()
                    if receipt:
                        break
                except OSError:
                    receipt = ""
    if receipt:
        mr = re.search(r"target_round=(\d+)\|status=([A-Z0-9:]+)", receipt)
        if mr and int(mr.group(1)) == rnum and mr.group(2).startswith("TRIGGERED:"):
            wcode = mr.group(2).split(":", 1)[1]
            if (wcode not in wc_line) or re.search(r"未觸發|冷卻中", wc_line):
                out.append(f"[變局謊報抓包] brief.py 本回（#{rnum}）實際抽中 {wcode}，但草稿已查未交代已演 {wcode} 或誤寫未觸發！（L647）")
    return out


NEG_LINE = re.compile(
    r'(?:^|[。！？\n])[ 　]*((?:我們|他們|她們|兩個人|沒有人|沒人|誰|我|他|她|[A-Z][a-z]+)'
    r'(?:的(?:手|眼睛|頭|聲音|臉|肩膀|手指))?(?:也|都|還|又|再|就|卻|一直|只是)*'
    r'(?:沒有|沒|不)(?!過|錯|多久|關係|是|曉得|知道)[^，。！？「\n]{1,9}。)', re.M)


def guard(text):
    """機械守門：星期、課表、暑假禁令、稱呼、中國用語。只提示，不擋。"""
    import datetime as dt
    here = os.path.dirname(os.path.abspath(__file__))
    out = []
    body = prose_only(text)
    cur_mode = gm.mode()

    def ctx(m, src):
        return src[max(0, m.start() - 14):min(len(src), m.end() + 14)].replace('\n', ' ')

    m = re.search(r'^### #(\d+) ｜ (\d{1,2})/(\d{1,2})（(.)）', text, re.M)
    day = None
    draft_is_summer = (cur_mode == '暑假') or (m is not None and int(m.group(2)) in (7, 8))
    if m:
        mo, da = int(m.group(2)), int(m.group(3))
        day = gm.near_date(mo, da)
        real = '一二三四五六日'[day.weekday()]
        if m.group(4) in '一二三四五六日' and m.group(4) != real:
            out.append(f'[星期] 標題 {mo}/{da} 寫（{m.group(4)}），實際是禮拜{real}')
        try:
            cal = open(os.path.join(here, '10_calendar.md'), encoding='utf-8').read()
            tt = dict(re.findall(r'^@課表 (.): (.*)$', cal, re.M))
            head_line = text.split('\n', 1)[0]
            # 跨日標題（如 9/2（四）晚間 → 9/3（五）上午）合併所有出現日期的課表，防誤報隔日課程
            days_in_head = [real]
            for hm in re.finditer(r'(\d{1,2})/(\d{1,2})（(.)）', head_line):
                hd_w = '一二三四五六日'[gm.near_date(int(hm.group(1)), int(hm.group(2))).weekday()]
                if hd_w not in days_in_head:
                    days_in_head.append(hd_w)
            combined_tt = '｜'.join(tt.get(w, '') for w in days_in_head)
            mine = tt.get(real, '').split('｜')[0]
            all_subjs = ['變形學', '魔法史', '符咒學', '藥草學', '天文學', '魔藥學', '黑魔法防禦術',
                         '奇獸飼育學', '算命學', '占卜學', '古代魔文', '麻瓜研究']
            for subj in ([] if (draft_is_summer or '暑假' in combined_tt) else all_subjs):
                if subj in body and subj not in combined_tt:
                    k = re.search(subj, body)
                    out.append(f'[課表] 禮拜{"／".join(days_in_head)}沒有{subj}（那天：{mine or "沒課"}）；只是提到就略過 … {ctx(k, body)}')
        except OSError:
            pass
    else:
        out.append('[標題] 第一行不是「### #N ｜ M/D（週）…」（存檔前要補）')
    scenes = gm.parse_scenes(text, '暑假' if draft_is_summer else cur_mode)
    if draft_is_summer:
        st_txt = gm.read('04_state.md')
        if '「情侶」那兩個字信裡不寫' in st_txt:
            for k in re.finditer(r'情侶', body):
                out.append(f'[暑假] #640 約好「情侶」二字信裡不寫、九月當面講（若只是 Ellery 內心想起可略） … {ctx(k, body)}')
        # 降噪：暑假 Eli 禁令僅限 1993 暑假（三年級九月後 Idalie 已可私下叫 Eli，L466；免誤報 1994+ 暑假）
        if day is None or day < dt.date(1993, 9, 1):
            for sc in scenes:
                if sc['is_ida']:
                    for k in re.finditer(r'「[^」]*(?<![A-Za-z])Eli(?![A-Za-z])[^」]*」', sc['body']):
                        out.append(f'[稱呼] 暑假 Idalie 段對話出現 Eli（Idalie 九月交往後才叫） … {ctx(k, sc["body"])[:60]}')
            for blk_m in re.finditer(r'(?:^>.*\n?)+', body, re.M):
                blk = blk_m.group(0)
                if re.search(r'(?:——\s*)?(?:I\.|Idalie|Ida)\s*$', blk.strip()) and re.search(r'(?<![A-Za-z])Eli(?![A-Za-z])', blk):
                    out.append(f'[稱呼] 暑假 Idalie 書信出現 Eli（Idalie 九月交往後才叫） … {blk.strip()[:60]}')
    narr = re.sub(r'「[^」]*」', '', body)
    for k in re.finditer(r'(?<![A-Za-z])Ida(?!lie)', narr):
        out.append(f'[稱呼] 旁白用了 Ida（旁白用「她」或 Idalie） … {ctx(k, narr)}')
    # 降噪：對白叫 Daphne 只在 Ellery POV 場景檢（Idalie／同時別處段裡 Ida、Tracey、家人本來就叫 Daphne）
    for sc in scenes:
        if sc['pov'] == 'Ellery':
            for k in re.finditer(r'「[^」]*(?<![A-Za-z])Daphne[^」]*」', sc['body']):
                out.append(f'[稱呼] Ellery 段對白叫 Daphne（Ellery 叫她 Greengrass；若是現場 Ida／Tracey 講的可略） … {ctx(k, sc["body"])[:60]}')
    # 2026/11/22 玩家（#628）：「pansy跟他們不同寢阿 為什麼都記不住」＝史院女生寢室 Idalie／Daphne／Tracey 一間，Pansy／Millicent 另一間（02 寢室配置）
    for k in re.finditer(r'Pansy|Millicent', body):
        w = body[max(0, k.start() - 40):min(len(body), k.end() + 40)]
        if re.search(r'床簾|床上|床邊|寢室裡|翻身|打呼|被子', w) and re.search(r'女生寢室|她們的寢室|三個人的寢室|Tracey|Daphne|Idalie', w):
            out.append(f'[寢室] Pansy、Millicent 不住 Idalie／Daphne／Tracey 那間（02 寢室配置）；是在講她們自己那間就略過 … {ctx(k, body)}')
    # 2026/11/26 玩家（L766）：〈Yesterday〉換〈Michelle〉暗號必實現（種856、C235）
    for k in re.finditer(r'Yesterday', body):
        out.append(f'[Yesterday] C235 起他唱給她聽（或任何人面前）第三句完一定換成〈Michelle〉；不准唱完整首給她聽、不准寫成他學不會（L766、種856） … {ctx(k, body)}')
    for w in CN_WORDS:
        for k in re.finditer(w, body):
            if w == '下頭' and k.start() > 0 and body[k.start() - 1] in ('一', '低'):
                continue  # 排除「點了一下頭／低下頭」
            out.append(f'[用語] {w} … {ctx(k, body)}')
    # 2026/12/18 玩家：代理行職員不叫「書記」（中國詞）→ 文書、老文書、職員；「書記官」是台灣職稱，放行
    for k in re.finditer(r'書記(?!官)', body):
        out.append(f'[用語] 書記（改「文書」「職員」；書記官可用） … {ctx(k, body)}')
    # 2026/12/25 玩家：「主詞沒有動詞的乾淨句太多…很像要留一個漂亮句」「越少越好，甚至一回合不要出現一次」
    for k in NEG_LINE.finditer(re.sub(r'「[^」]*」|『[^』]*』', lambda q: '「' * len(q[0]), body)):
        out.append(f'[漂亮句] 單獨一句「某人沒有做什麼」（改寫他在做的動作，或刪掉；只有全場最重的那一下可以留） … {k.group(1)}')
    # 2026/12/16 玩家：不喜歡「用」這個字（用手、用力、不用、用卡片…）→ 改說動作本身：伸手、拿、大力、不必、拿出來
    for k in re.finditer(r'用', body):
        out.append(f'[用語] 「用」（玩家不喜歡這個字；改寫動作本身：伸手摸、兩隻手捧、很大力、不必、拿出來） … {ctx(k, body)}')
    # 2026/12/26 玩家：「很直=>太常說了 老毛病」（坐得很直、站得很直、背挺得很直）
    for k in re.finditer(r'[坐站挺]得(?:很|筆)直|坐直了?身|背挺直', body):
        out.append(f'[老毛病] 坐得很直／站得很直（太常寫；改寫她手上在做的事，或刪掉） … {ctx(k, body)}')
    for k in re.finditer(r'(?<![走跑做寫看笑哭說講吃拿壓圈掛敲叫吹拉照烤緊慢快大小高遠近])得很(?![多快慢大高長好穩清楚用力重響尖緊開白暖亮香])', body):
        out.append(f'[用語] 得很（大陸口語「X得很」，台灣改「很X／非常X」） … {ctx(k, body)}')
    # ★2026/12/13（Claude×agy 共識：事實錯交給程式）①皇冠錢幣譯名 ②非級長寫成級長 ③照抄範文句型／近 5 回原句
    for k in re.finditer(r'銅納|銀西可|金加隆|銅幣納特|西克(?!斯)', body):
        out.append(f'[譯名] 「{k.group(0)}」（皇冠：納特 Knut／西可 Sickle／加隆 Galleon） … {ctx(k, body)}')
    for nm, al in _non_prefects():
        for k in re.finditer(r'(?:%s)[^。！？\n「」]{0,10}(?:級長|徽章)|(?:級長|徽章)[^。！？\n「」]{0,4}(?:%s)' % (al, al), body):
            if re.search(r'想當|要當|當上|申請|選上|候選', k.group(0)):
                continue
            out.append(f'[職位] {nm} 不是級長（02 名冊；級長只有 {"、".join(_prefects())}） … {ctx(k, body)}')
    # ★2026/12/14（Claude×agy 第四輪共識）真人感：高頻小動作、無阻力乾短接龍、旁白翻譯潛台詞
    _b = body.split('▶待選')[0]
    for w in ('看了一眼', '停了一下', '笑了一下', '看著我', '愣了一下', '點點頭', '沒說話'):
        c = _b.count(w)
        lim = max(5, len(_b) // 1000)
        if c > lim:
            out.append(f'[口頭禪] 「{w}」這回 {c} 次（>{lim}）→ 換成這場才有的具體動作，或乾脆不寫')
    paras = [x.strip() for x in _b.split('\n') if x.strip()]
    run = []
    for x in paras + ['']:
        m = re.fullmatch(r'「([^」]{1,6})」(?:[^「」]{0,6})', x)
        if m:
            run.append(x)
            continue
        if len(run) >= 4:
            out.append(f'[乾接龍] 連 {len(run)} 句短句一來一往：{"／".join(run[:4])} → 讓其中一個人不接、接錯、岔開，或補一句長的真心話')
        run = []
    _dl = re.findall(r'「([^」]*)」', _b)
    if len(_dl) >= 30:
        _sh = sum(1 for x in _dl if len(x) <= 6) / len(_dl)
        _lg = sum(1 for x in _dl if len(x) >= 15) / len(_dl)
        if _sh > 0.38 and _lg < 0.25:
            out.append(f'[短句偏多] 對白 {len(_dl)} 句：6 字以下 {_sh:.0%}、15 字以上只有 {_lg:.0%}（基準 #716：34%／26%）→ 挑幾處讓人把話講完整：帶理由、帶具體的事、講到一半繞回來')
    narr = re.sub(r'「[^」]*」', '', _b)
    # ★2026/12/14 玩家定減法：〔潛台詞〕〔原因不講〕拿掉（逼出每場沉默收尾，是悶的主因之一）
    for nm, why in _no_show():
        al = re.escape(nm.split()[0]) + '|' + re.escape(nm.split()[-1])
        for k in re.finditer(al, body):
            out.append(f'[出場] {nm}：名冊註明「{why}」（02_registry） … {ctx(k, body)}')
            break
    for frag, cid in _sched_quote_hits(body, _DRAFT_PATH[0]):
        out.append(f'[照抄排程] 「{frag}」是 {cid} 的示意句（排程引號只是方向，改成當下自己的講法）')
    for frag, src in _copy_hits(body):
        out.append(f'[查重] 「{frag}」跟{src}一樣（換成這場自己的動作與講法）')
    for k in re.finditer(r'得可[^。，、\n]{1,3}了|(?:^|[「，、])(?:諾|喏)[，,！]|眼底|慢條斯理|面不改色|大步流星|人聲鼎沸|興高采烈|極其|膝行|臉不紅氣不喘', body):
        out.append(f'[簡中網文腔] 「{k.group(0)}」（改乾淨台灣白話，去晉江／網文套語） … {ctx(k, body)}')
    for k in re.finditer(r'吃過(?:早餐|午餐|晚餐|早飯|午飯|晚飯|蛋糕|點心|東西|飯)', body):
        out.append(f'[用語] {k.group(0)}（台灣習慣講「吃完…」） … {ctx(k, body)}')
    for w in MODERN_SLANG:
        for k in re.finditer(w, body):
            out.append(f'[時代/隨便] {w}（L610/L617：禁現代網路詞與過油浮誇詞） … {ctx(k, body)}')
    for k in re.finditer(r'？！|！？', body):
        out.append(f'[標點/口氣] 避免「{k.group(0)}」連用（動畫字幕感，改用句長或停頓） … {ctx(k, body)}')
    for k in re.finditer(r'(?:兩|三|四|幾)個人(?:幾乎)?同時(?:抬頭|轉頭|看|停|站|開口)', body):
        out.append(f'[行為/同步] 避免多人舞台同步動作（{k.group(0)}），改拆寫各人反應 … {ctx(k, body)}')
    for k in re.finditer(r'「[^」]{14,}(?:的時候，)?可不可以[^」]{4,}」', body):
        out.append(f'[句型/翻譯腔] 過長完整請求句，改照台灣日常口語切短、先講事再問好不好 … {k.group(0)[:46]}')
    # L617：GM 自創動物不出貓、優先用狗（同行視窗內自動放行貓頭鷹、抱貓女巫與原作既有貓）
    for k in re.finditer(r'貓(?!頭鷹)', body):
        ls = body.rfind('\n', 0, k.start()) + 1
        le = body.find('\n', k.end())
        if le == -1:
            le = len(body)
        win = body[max(ls, k.start() - 28):min(le, k.end() + 28)]
        if re.search(r'抱貓女巫|Mrs\.?\s*Norris|Norris|Pudding|Crookshanks|歪腿|化獸師|麥教授', win):
            continue
        out.append(f'[動物偏好] 出現非原作貓（{ctx(k, body)}）→ L617：GM 自創動物不出貓、優先用狗（原作既有貓不動）')
    return gm.capped(out, 40)


def world_check(text):
    """L608/L619：出身與場域世界觀獨立守門（改吃 gm.parse_scenes，不丟 〔...〕 標頭、涵蓋暑假巫師宅與混場）。"""
    cur_mode = gm.mode()
    out = []

    def ctx(m, src):
        return src[max(0, m.start() - 14):min(len(src), m.end() + 14)].replace('\n', ' ')

    muggle_pat = r'電風扇|冷氣|檯燈|插座|電源開關|插頭|冰箱|微波爐|吹風機|洗衣機|航空信|電燈|郵差|郵筒|便利商店|超市|公車站|手機'
    magic_pat = r'揮(?:了)?魔杖|念(?:了)?咒|施(?:了)?咒|漂浮咒|飄起來|飛進櫥櫃|自己洗'

    for sc in gm.parse_scenes(text, cur_mode):
        sec = sc['body']
        if sc['domain'] in ('wizard', 'mixed'):
            tag = '（混場請確認所在半場）' if sc['domain'] == 'mixed' else ''
            for k in re.finditer(muggle_pat, sec):
                out.append(f'[世界觀] 巫師場景「{gm.clip(sc["place"], 22)}」出現麻瓜物件／設施「{k.group(0)}」{tag}（口頭提及／麻瓜出身自備／出門到麻瓜界才略過） … {ctx(k, sec)}')
        if sc['is_marlowe_home']:
            for k in re.finditer(magic_pat, sec):
                out.append(f'[世界觀/L605] 劍橋 Marlowe 家出現魔法動作「{k.group(0)}」（Cordelia 不喜歡在家用魔法；緊急防護／呼嚕網／Roz 房裡偷懶才略過） … {ctx(k, sec)}')
    return gm.capped(out, 20)


# L1118（2026/12/03）：書面腔／情緒標籤。#709–#710 的「眉頭微鎖、神色絲毫未變、語速偏快條理分明」舊守門全漏。
# ★不寫死：單一詞偶爾用沒關係，全篇累積達門檻才要處理；新抓到的套語只加進這張表（test_engine 15 用 #704/#706 正樣本防誤報）。
STIFF_PAT = (
    r'眉頭微鎖|絲毫|下意識|條理分明|一臉[^。，、\n「」]{1,5}|臉上(?:露出|滿是|多了|的鎮定)|嘴邊(?:扯|壓|掛)|'
    r'目光(?:移|掃|落|飄|不自覺)|(?:語氣|口氣|語調|語速|神色|神情)(?:平穩|誠懇|正經|放緩|偏快|如常|不變|冷淡|衝|又冷又穩|尖酸)|'
    r'看在眼裡|透著|不太友善|破天荒|心神不寧|一頭霧水|猛地'
)
STIFF_LIMIT = 3      # 全篇 ≥ 3 處才列為要處理（1–2 處只是提示）
LENGTH_FLOOR = 6000  # 正文字數低於這個數提示篇幅（L1118：精簡流程不准變短；重要日、短場可在「已查」寫理由略過）


def stiff_check(text):
    body = prose_only(text)
    ms = list(re.finditer(STIFF_PAT, body))
    out = []
    if ms:
        words = '、'.join(dict.fromkeys(m.group(0) for m in ms))
        tag = '[書面腔]' if len(ms) >= STIFF_LIMIT else '[書面腔〔提示〕]'
        out.append(f'{tag} {len(ms)} 處：{words}（改成人在做的動作或刪掉；門檻 {STIFF_LIMIT}，L1118）')
    chk = re.search(r'\n已查[：:](.*)$', text, re.S)
    if chk and '劇情：' not in chk.group(1):
        out.append('[劇情自審〔提示〕] 「已查」缺「劇情：合理…｜豐富…｜有趣…｜可讀…」一行（00_rules〈每回合〉2之二，L1118）')
    # ★L1412：篇幅提示改成場數（rhythm_check〔場數〕〔長場〕）
    return out


def oil_check(text):
    """L621：言情小說腔／古裝貴族腔獨立守門（與 guard／world_check 分離，互不截斷排擠）。"""
    body = prose_only(text)
    out = []

    def ctx(m, src):
        return src[max(0, m.start() - 12):min(len(src), m.end() + 12)].replace('\n', ' ')

    oil_pat = (
        r'眼眸|臉龐|冷峻|清冷|白皙的|修長[^。，\n]{0,4}影|儀態(?:端正|沉穩|優雅)|優雅地|從容地|沉穩地|'
        r'頷首|欠身|眉頭[^。，\n]{0,4}蹙|眉心[^。，\n]{0,4}(?:蹙|鎖)|神色沉靜|奇異的?溫度|孤獨感|'
        r'嚴絲合縫|一如既往|波瀾|端詳|撲面而來|亮澄澄|低沉平緩|微涼潮氣|垂墜俐落|氣質比|'
        r'家主與夫人|的氣度|這顏色襯妳|果然有魄力|照樣這麼講究|'
        r'(?:語氣|神色|神情)(?:冷硬|溫和|沒有起伏|帶著|柔和|窘迫|淡然|沉靜|不動|沒動)|'
        r'露出一種[^。，\n]{1,10}(?:神情|表情|笑容)|彷彿[^。，\n]{1,18}(?:毫無干係|沒察覺|沒聽見)|'
        r'交換了一個[^。，\n]{1,10}眼神|掩著嘴|輕笑兩聲|視線滑|滴水不漏|暖融融|薄而垂順|卸下架勢|清脆俐落'
    )
    for k in re.finditer(oil_pat, body):
        out.append(f'[油膩/言情貴族腔] 「{k.group(0)}」（L621/L645：改用 #408/#235 平實白描動作，去網文套語與情緒標籤） … {ctx(k, body)}')
    wardrobe = list(re.finditer(r'穿著[^。，\n]{1,14}(?:長袍|禮服|外衣|套裝|正裝)', body))
    if len(wardrobe) >= 4:
        out.append(f'[油膩/穿搭目錄] 本回出現 {len(wardrobe)} 次「穿著…」報幕，禁止每出場一人就報穿搭，只留 1–2 處有戲細節')
    dandan = list(re.finditer(r'淡淡', body))
    if len(dandan) >= 3:
        out.append(f'[油膩/副詞偷懶] 本回出現 {len(dandan)} 次「淡淡」，改寫具體動作或刪掉副詞')
    for k in re.finditer(r'「[^」]*(?<!蜂蜜)公爵(?!夫人)[^」]*」', body):
        if re.search(r'報紙|社交版|週刊|頭銜', k.group(0)):
            continue
        out.append(f'[油膩/言情貴族腔] 對白直呼「公爵」（1993 現代世家辦公／熟客改叫 de Valombre 先生或姓氏） … {k.group(0)[:46]}')
    # 2026/12/13（玩家校正：成語偶爾用沒關係、只攔單回堆太多油掉；重點攔陸劇／中國網文對話語構與油膩微表情）
    idiom_pat = (
        r'眉飛色舞|探頭探腦|砰砰作響|哈哈大笑|大吼大叫|大名鼎鼎|密密麻麻|性情溫和|不知不覺|一溜煙|'
        r'黑白分明|毫無遲疑|半點遲疑|清清楚楚|不大不小|煞有介事|咬牙切齒|怒不可遏|喜出望外|目瞪口呆|'
        r'面面相覷|啞口無言|若無其事|不動聲色|不疾不徐|侃侃而談|滔滔不絕|手忙腳亂|七手八腳|神采飛揚|'
        r'洋洋得意|興致勃勃|屏息凝神|一言不發|啼笑皆非|不約而同|肆無忌憚|冷嘲熱諷|陰陽怪氣|大驚小怪|'
        r'小題大做|不由自主|情不自禁|心照不宣|默契十足|不可開交'
    )
    idioms = list(re.finditer(idiom_pat, body))
    if len(idioms) >= 4:
        found = '、'.join(dict.fromkeys(m.group(0) for m in idioms))
        out.append(f'[油膩/成語過多] 本回累積 {len(idioms)} 處四字成語／套語：{found}（偶爾用可以，單回 ≥4 處會顯油，刪減幾處換白話動作）')
    tag_pat = (
        r'笑嘻嘻地|氣鼓鼓地|硬邦邦(?:地|補|說)|客氣問道|(?:冷冷|淡淡)(?:反問|問道|說道|回道)|'
        r'喉結動了|眼神(?:明顯)?沉了|鼻尖[^。，\n]{0,4}哼|嘴唇抿成一條線|一陣白一陣紅|眼睛亮了一下'
    )
    for k in re.finditer(tag_pat, body):
        out.append(f'[油膩/微表情與語氣標籤] 「{k.group(0)}」（直接寫「說／問」＋實拍動作，去網文特寫） … {ctx(k, body)}')
    cdrama_pat = (
        r'你(?:那麼|這麼)閒[，,、]?不如|開個玩笑而已(?:嘛)?|幹嘛這麼認真|教教我們|教一下嘛|'
        r'一個[^，。\n「」]{1,12}[，,、]加一個|你打算因為一個|這樣也好[，,、][^。\n「」]{1,6}。|別傻傻(?:站在|等|呆)'
    )
    for k in re.finditer(cdrama_pat, body):
        out.append(f'[陸劇/網文語構] 「{k.group(0)}」（換成台灣人平常會講的短碎口語，不套劇本句型） … {ctx(k, body)}')
    return gm.capped(out, 20)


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
    body = prose_only(text)
    paras = [p for p in re.split(r'\n\s*\n', body) if p.strip()]
    lines, rs = gm.rounds(pending=True)  # 2026/11/20：連 _pending 未存回合（n >= cur 下面會跳過）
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


# L617：人設×年紀×對象語氣守門——從對白歸屬自動檢查克制長輩／貴族／克制同輩是否誤用輕浮語氣詞或驚嘆號
TIER1_SPEAKERS = [
    '東雲真澄', '東雲夫人', '真澄', 'Aurélien', 'Cordelia', '媽', 'Edmund', 'Odile', 'Hollis', 'Garnier',
    'Snape', 'McGonagall', '麥教授', 'Flitwick', 'Lupin', 'Pince', 'Pomfrey', 'Hilliard', 'Percy',
    'Armand', 'Mirabel', 'Cassandra', 'Narcissa', 'Lucius', '鄧不利多',
]
TIER2_SPEAKERS = ['Daphne', 'Greengrass', 'Anthony', 'Terry', 'Millicent']
ALL_SPEAKERS = sorted(
    TIER1_SPEAKERS + TIER2_SPEAKERS + [
        'Idalie', 'Ida', 'Ellery', 'Tracey', 'Astoria', 'Roz', 'Julian', 'Hélène', 'Graham', 'Linda',
        'Sam', 'Solène', 'Michael', 'Harry', 'Ron', 'Hermione', 'Draco', 'Malfoy', 'Pansy', 'Parkinson',
        'Neville', 'Luna', 'Ernie', 'Justin', 'Hannah', 'Susan', 'Fred', 'George', 'Wood', 'Penelope',
        'Cedric', 'Eddie', 'Padma', 'Lisa', 'Mandy', 'Pemberton', '媽', '爸', '我',
        'Nora', 'Beatrice', 'Bea', 'Toby', 'Callum', 'Felix', 'Imogen', 'Honoria', 'Bryony', 'Glenys',
        'Hector', 'Roger', 'Katie', 'Stephen', 'Seamus', 'Dean', 'Lavender', 'Parvati', 'Lee', 'Angelina',
        'Agnes', 'Gemma', 'Farley', 'Cho', 'Marietta', 'Zacharias',
    ],
    key=len, reverse=True,
)
_SPK_PAT = re.compile('|'.join(re.escape(n) for n in ALL_SPEAKERS))
_OBJ_PAT = re.compile(
    r'(?:對|跟|向|朝|往|看著|看向|看了一眼|瞄了一眼|盯著|問|遞給|塞給|推給|交給|拿給|留給|寄給|寫給|給|'
    r'拉著|拍著|指著|落在|轉向|瞄向|抱住|替|幫|叫|喊|不等|等)'
    r'(?:了)?(?:一聲|一下|一眼)?\s*(?:' + '|'.join(re.escape(n) for n in ALL_SPEAKERS if n != '我') + r')(?:\s*(?:身上|那邊|臉上|這邊|手裡|身邊|旁邊|說|問))?'
)


def _find_speaker(seg, prefer_first=True):
    cleaned = _OBJ_PAT.sub(' ', seg)
    ms = list(_SPK_PAT.finditer(cleaned))
    if not ms:
        return None
    return ms[0].group(0) if prefer_first else ms[-1].group(0)


def register_check(text):
    """機械偵測長輩／名門／克制同輩的對白是否誤用過軟或輕浮語氣詞（L617）。只提示，逐條判斷。"""
    body = prose_only(text)
    out = []
    t1_set, t2_set = set(TIER1_SPEAKERS), set(TIER2_SPEAKERS)
    for line in body.split('\n'):
        if '「' not in line:
            continue
        spans = [(m.start(), m.end(), m.group(1)) for m in re.finditer(r'「([^」]+)」', line)]
        prev_e, last_spk = 0, None
        for idx, (s, e, q) in enumerate(spans):
            nxt_s = spans[idx + 1][0] if idx + 1 < len(spans) else len(line)
            before = line[prev_e:s]
            after = line[e:min(nxt_s, e + 24)]
            after_cut = re.split(r'[。！？]', after)[0]
            spk = None
            # 1) 前置冒號歸屬最明確（X說：「……」，不被後文「說完不等Y點頭」誤搶）
            if before.rstrip().endswith('：'):
                b_tail = before.split('。')[-1]
                spk = _find_speaker(b_tail, prefer_first=False)
            # 2) 後置動作歸屬：「……」Daphne 在旁邊說 / 「……，」真澄說，「……」
            if not spk and after_cut:
                spk = _find_speaker(after_cut, prefer_first=True)
            # 3) 無冒號的前置歸屬：真澄看了一眼，「……」
            if not spk and before.strip():
                b_tail = before.split('。')[-1]
                spk = _find_speaker(b_tail, prefer_first=False)
            # 4) 分段對白續句：「前半，」說話者說，「後半。」
            if not spk and prev_e > 0 and last_spk and re.match(r'^[^。！？]{0,20}[，：]\s*$', before):
                spk = last_spk
            prev_e = e
            if spk:
                last_spk = spk
            if not spk:
                continue
            if spk in t1_set:
                parts = re.findall(r'[啦喔耶欸齁咧嘛](?=[。！？…，、]|$)', q)
                if re.match(r'^欸[，、\s]', q):
                    parts.append('欸')
                if parts:
                    out.append(f'[語氣人設] {spk}（長輩／名門／師長）對白出現輕浮語氣詞「{"、".join(parts)}」…「{q[:32]}」')
                if '！' in q:
                    out.append(f'[語氣人設] {spk}（長輩／名門／師長）對白出現「！」請確認是否符合情境 …「{q[:32]}」')
            elif spk in t2_set:
                parts = re.findall(r'[喔啦耶欸齁咧](?=[。！？…，、]|$)', q)
                if re.match(r'^欸[，、\s]', q):
                    parts.append('欸')
                if parts:
                    out.append(f'[語氣人設] {spk}（克制同輩）對白出現「{"、".join(parts)}」請確認對象與場合（除極罕見刻意鬧人外不用）…「{q[:32]}」')
            elif spk in ('Idalie', 'Ida'):
                parts = re.findall(r'[喔啦耶欸齁咧](?=[。！？…，、]|$)', q)
                if parts:
                    out.append(f'[語氣人設] Idalie 對白出現「{"、".join(parts)}」：僅私下對 Ellery／Tracey 偶爾可用，人前與對長輩一律句號收 …「{q[:32]}」')
    # L623：同步掃描 > 書信區塊（依落款歸屬寄信者），防書信漏網
    blocks, cur = [], []
    for line in body.split('\n'):
        if line.lstrip().startswith('>'):
            cur.append(line.lstrip()[1:].strip())
        elif cur:
            blocks.append(cur); cur = []
    if cur:
        blocks.append(cur)
    for blk in blocks:
        nonempty = [x for x in blk if x]
        if not nonempty:
            continue
        sig = nonempty[-1]
        if re.match(r'^(——\s*)?(I\.|Idalie|Ida)$', sig):
            lspk = 'Idalie'
        elif any(k in sig for k in ('真澄', 'Aurélien', 'Odile', 'Hollis', '麥教授', 'Snape', 'Cordelia', '媽', '祖母')):
            lspk = next(k for k in ('真澄', 'Aurélien', 'Odile', 'Hollis', '麥教授', 'Snape', 'Cordelia', '媽', '祖母') if k in sig)
        elif re.match(r'^(——\s*)?(Daphne|D\.)$', sig):
            lspk = 'Daphne'
        else:
            continue
        lbody = ' '.join(nonempty[1:-1] if len(nonempty) > 2 else nonempty[:-1])
        if lspk in t1_set:
            parts = re.findall(r'[啦喔耶欸齁咧嘛](?=[。！？…，、]|$)', lbody)
            if parts:
                out.append(f'[語氣人設/書信] {lspk} 書信出現輕浮語氣詞「{"、".join(parts)}」… {lbody[:36]}')
            if '！' in lbody:
                out.append(f'[語氣人設/書信] {lspk} 書信出現「！」請確認是否符合口氣 … {lbody[:36]}')
        elif lspk in t2_set:
            parts = re.findall(r'[喔啦耶欸齁咧](?=[。！？…，、]|$)', lbody)
            if parts:
                out.append(f'[語氣人設/書信] {lspk} 書信出現「{"、".join(parts)}」… {lbody[:36]}')
        elif lspk == 'Idalie':
            parts = re.findall(r'[喔啦耶欸齁咧嘛](?=[。！？…，、]|$)', lbody)
            if parts:
                out.append(f'[語氣人設/書信] Idalie 書信出現「{"、".join(parts)}」（對齊 #404 乾冷平實句法）… {lbody[:36]}')
            if '！' in lbody:
                out.append(f'[語氣人設/書信] Idalie 書信出現「！」（寫給 Ellery 的信平常不用驚嘆號）… {lbody[:36]}')
    return gm.capped(out, 25)



# 2026/11/17 玩家：#536–#537 記性太好（一年級原話一字不差）、對白鸚鵡學舌、旁白「不是X，是Y」
# → check_check 抓不到判斷型的錯，補三個偵測器（style〈一〉8、〈三〉、〈四〉L444）。只提示，逐條判斷。
def _norm(q):
    q = re.sub(r'[……。，、？！?!～—\s「」『』]', '', q)
    return re.sub(r'[你妳我]', 'X', q)

MOTIVE_RE = re.compile(r'是因為|之所以|原因是|為的是|(?:她|他|Idalie)(?:知道|明白)(?:那)?是因為')

def judgment_check(text):
    out = []
    body = prose_only(text)
    narr = re.sub(r'「[^」]*」', '', body)
    for k in re.finditer(r'不是[^。！？\n]{1,25}[，。]\s*(?:是|而是)[^。」\n]{0,15}', narr):
        out.append(f'[不是X是Y] 旁白禁對比句（style〈一〉8）… {k.group(0)}')
    # L1001（玩家 2026/11/30 硬規則）：「看穿不講」限量＝同一週最多兩個人用、每處要寫拿什麼代替（00_rules 最優先② 7）
    import reaction_lint  # 詞表單一來源（L1027）
    kc = [k.group(0) for k in reaction_lint.KANCHUAN_RE.finditer(narr)]
    if kc:
        over = '（超量：同一回合已超過兩處）' if len(kc) > 2 else ''
        out.append(f'[看穿不講] {len(kc)} 處{over}：同一週最多兩個人用，每處要寫他拿什麼代替（一個動作或一句話）；跨回合對 brief 最近回合自己數（00_rules 最優先② 7、L1001）')
        for k in kc[:6]:
            out.append(f'   · {k}')
    # L1027（玩家 2026/11/30 硬規則）：反應從當下來、不套公式＝同一場同一人同一類反應標記 ≥2 → 列出（00_rules 最優先② 7；標記表在 reaction_lint.MARKERS）
    try:
        import reaction_lint
        out.extend(reaction_lint.draft_report(text))
    except Exception as e:  # 偵測器壞掉不擋稿，但要看得到
        out.append(f'[反應模式] 偵測器失敗：{e}')
    quotes = [m.group(1) for m in re.finditer(r'「([^」]+)」', body)]
    for a, b in zip(quotes, quotes[1:]):
        na, nb = _norm(a), _norm(b)
        if not na or not nb:
            continue
        hit = na == nb or (min(len(na), len(nb)) >= 3 and (na in nb or nb in na))
        if not hit:
            for n in range(5, min(len(na), len(nb)) + 1):
                if any(na[i:i + n] in nb for i in range(len(na) - n + 1)):
                    hit = True
                else:
                    break
        if hit:
            out.append(f'[回聲] 相鄰兩句對白重複對方的話（字幕病）…「{a}」「{b}」')
    # 整合 dialogue_lint：硬接（逐字反接）＋反駁套語＋過高單字回應警示（style 三）
    try:
        import dialogue_lint
        _re = dialogue_lint.reverse_echo(quotes)
        if len(_re) > 5:
            out.append(f"（[硬接] 另有 {len(_re) - 5} 處沒列，修完重跑會出現）")
        for a, b, g in _re[:5]:
            out.append(f'[硬接] 拿對方字眼「{g}」反過來否定（00_rules 四-3）…「{a[:24]}」→「{b[:24]}」')
        rejs = dialogue_lint.reject_phrases(body)
        if rejs:
            out.append(f'[反駁套語] 出現反駁套語（style 三）：{"、".join(rejs[:6])}')
        dl = dialogue_lint.lint(body)
        if dl and dl['對白數'] >= 15 and dl['單字回應%'] > 15.0:
            out.append(f'[字幕感] 單字回應比例 {dl["單字回應%"]}%（對白 {dl["對白數"]} 句，基準 ≤15%，style 三）')
    except Exception:
        pass
    mm = re.search(r'^### #(\d+)', text, re.M)
    cur_n = int(mm.group(1)) if mm else 10 ** 9
    logs_parts = []
    for name in gm.LOGS:
        if not gm.exists(name):
            continue
        ls_n, rs_n = gm.rounds(name)
        for rn, _, i, j in rs_n:
            if rn < cur_n:
                logs_parts.append('\n'.join(ls_n[i:j]))
    try:
        logs_parts.append(gm.pending_text(before=cur_n))
    except Exception:
        pass
    logs = '\n'.join(logs_parts)
    seen = set()
    for q in quotes:
        for i, core in enumerate([q] + re.split(r'[，。？！]', q)):
            core = re.sub(r'^[……\s]+|[……\s]+$', '', core)
            if len(re.findall(r'[\u4e00-\u9fff]', core)) >= (6 if i == 0 else 7) and core not in seen and core in logs:
                seen.add(core)
                out.append(f'[舊原話] log 裡出現過「{core}」（在「{q[:30]}」裡）：誰記得這句原話？憑什麼（L444：好不好記／隔多久／影響多大／細不細心）')
                break
    # 2026/11/17 玩家：人物不要死板 → 有開口的人列出來，「已查」每人寫〈今天〉手上在做什麼（style〈四〉立體三題）
    names = ['Tracey', 'Daphne', 'Greengrass', 'Astoria', 'Pansy', 'Parkinson', 'Millicent', 'Draco', 'Malfoy',
             'Blaise', 'Nott', 'Penelope', 'Percy', 'Roz', 'Fred', 'George', 'Lee', 'Angelina', 'Anthony', 'Michael',
             'Terry', 'Padma', 'Lisa', 'Mandy', 'Ernie', 'Hannah', 'Susan', 'Justin', 'Harry', 'Ron', 'Hermione',
             'Ginny', 'Neville', 'Luna', 'Hilliard', 'Eddie', 'Cedric', 'Warrington', 'Pucey', 'Snape', 'Flitwick',
             'McGonagall', '麥教授', 'Sprout', 'Binns', 'Lupin', 'Pince', 'Pomfrey', 'Hagrid', '海格', 'Filch',
             'Peeves', 'Megan', 'Julian', 'Cordelia', '真澄', 'Aurélien', 'Hélène', 'Edmund', 'Graham', 'Linda',
             'Sam', 'Solène', 'Pipeau', 'Odile', 'Garnier', 'Hollis', 'Wood', 'Cho', 'Agnes', 'Farley', 'Mirabel',
             'Narcissa', 'Lucius', 'Nora', 'Beatrice', 'Bea', 'Toby', 'Callum', 'Felix', 'Imogen', 'Honoria',
             'Bryony', 'Glenys', 'Hector', 'Zacharias', 'Roger', 'Katie', 'Stephen', 'Seamus', 'Dean', 'Lavender', 'Parvati',
             'Idalie', 'Ida', 'Tonks', 'Kingsley', 'Thibault', 'Yvonne', 'Nolwenn', 'Proudfoot', 'Teddy']
    cast = []
    for para in body.split('\n'):
        if '「' in para:
            for n in names:
                if n in para and n not in cast:
                    cast.append(n)
    if cast:
        out.append('[人物清單] 這回合有台詞段落提到的人：' + '、'.join(cast) +
                   '（「已查」反應：行照 00_rules 最優先② 7⑤，save.py 守門；配角另寫跟誰有關係／這次跟 Ellery 是哪一種。★他今天有沒有空、願不願意？是不是剛好在、剛好幫忙、剛好替他擋——最近幾回合也這樣就讓他撲空、拒絕、在忙自己的事（style〈四〉撲空、不太順）')
    mem = []
    for sent in re.split(r'(?<=[。？！」])', body):
        if re.search(r'記得|想起|記不得|那天|那時候|一年級|以前', sent) and len(mem) < 12:
            mem.append(sent.strip()[:70])
    if mem:
        out.append('[回想清單] 有回想／回扣的句子（「已查」要逐條寫：誰回想、記性強或弱、理由）：')
        out += ['   · ' + m for m in mem if m]
    # L612：事實斷言提取——抓容易順手編造的背景、年表、魔杖、人際熟識度與常識句
    facts, fseen = [], set()
    for sent in re.split(r'(?<=[。？！」])', body):
        s = sent.strip()
        if not s or len(s) < 6:
            continue
        if re.search(r'轉去|轉學|入學|布斯巴頓|魔杖|母語|法文課|英文課|幾歲|[十兩三四五六七八九]歲|那年|調音|琴弦|你朋友|同屆|同年級|畢業|物理', s):
            snip = s[:76]
            if snip not in fseen and len(facts) < 8:
                fseen.add(snip)
                facts.append(snip)
    if facts:
        out.append('[事實斷言] 涉及背景／年表／人際／常識的句子（交稿前逐句核對 02_registry 與物理常識，不順手編造）：')
        out += ['   · ' + f for f in facts]
    return out

# 2026/11/19 玩家：「為什麼 idalie 又都是用第三人稱她來稱呼了 一直有這個老毛病」（style〈〇之二〉L524）
# Ellery 段旁白的「她」＝Ida：往前找最近的女生名字（同一場、不含對白），不是 Idalie 就標出來。
# 〔同時・別處〕、Idalie 段、Daphne 段是第三人稱，不查；對白裡的「她」不查。
IDA_NAMES = ['Idalie', 'Ida', 'de Valombre']
GIRL_NAMES = ['Tracey', 'Davis', 'Daphne', 'Greengrass', 'Astoria', 'Pansy', 'Parkinson', 'Millicent', 'Bulstrode',
              'Penelope', 'Clearwater', 'Roz', 'Angelina', 'Alicia', 'Katie', 'Padma', 'Parvati', 'Lavender', 'Lisa',
              'Mandy', 'Hannah', 'Susan', 'Megan', 'Hermione', 'Granger', 'Ginny', 'Luna', 'Cho', 'Marietta', 'Agnes',
              'Fairweather', 'Gemma', 'Farley', 'Cassandra', 'Imogen', 'Honoria', 'Myrtle', 'McGonagall', '麥教授',
              'Sprout', 'Pomfrey', 'Pince', 'Hooch', 'Sinistra', 'Trelawney', 'Mrs. Norris', 'Cordelia', 'Celia',
              '真澄', '東雲夫人', 'Odile', 'Solène', 'Hélène', 'Linda', 'Narcissa', 'Molly', '祖母', 'Pemberton',
              'Blanche', 'Séverine', 'Mirabel', 'Bryony', 'Glenys', 'Morag', 'Sue', 'Su', 'Harriet', 'Nicola', 'Gwen',
              'Nora', 'Aldridge', 'Beatrice', 'Bea', 'Fawley',
              '媽', '奶奶', '外婆', '姊', '姐']

def pronoun_check(text):
    """Ellery 段旁白「她」＝Ida；Idalie 段僅檢同段同時出現 Idalie 與另一女角後的局部歧義「她」。"""
    out = []
    def _tok(n):
        return (r'(?<![A-Za-z])' + re.escape(n) + r'(?![A-Za-z])') if re.search(r'[A-Za-z]', n) else re.escape(n)
    pat = '|'.join(_tok(n) for n in sorted(IDA_NAMES + GIRL_NAMES, key=len, reverse=True))
    pat_re = re.compile(pat + '|她')

    for sc in gm.parse_scenes(text):
        # 略過 > 書信行，免誤判來信裡的「她」
        chunk = '\n'.join(l for l in sc['body'].split('\n') if not l.lstrip().startswith('>'))
        narr = re.sub(r'「[^」]*」', '', chunk)
        if sc['pov'] == 'Ellery':
            ida_pos, other, other_pos, flagged_other = None, None, -1, True
            for m in pat_re.finditer(narr):
                w, pos = m.group(0), m.start()
                snip = narr[max(0, pos - 18):min(len(narr), m.end() + 10)].replace('\n', ' ')
                if w in IDA_NAMES:
                    ida_pos = pos
                elif w != '她':
                    other, other_pos, flagged_other = w, pos, False
                elif ida_pos is None:
                    out.append(f'[她] 這一場還沒寫過 Idalie 就先用「她」（一場第一次出現寫名字，style〈五〉L524）… {snip}')
                    ida_pos = pos
                elif other_pos > ida_pos and pos - other_pos <= 150 and not flagged_other:
                    out.append(f'[她] 前面剛提到 {other}，這個「她」看起來像在講 {other}（Ellery 段旁白的「她」只能是 Ida；是 Ida 就寫 Idalie，是 {other} 就寫名字）… {snip}')
                    flagged_other = True
        elif sc['pov'] == 'Idalie':
            # 局部雙主詞歧義：同段在「她」之前同時出現過 Idalie 與別的女角（且別的女角在 40 字內），才易混淆指代
            for para in narr.split('\n'):
                ida_pos, other, other_pos, flagged = -1, None, -1, True
                for m in pat_re.finditer(para):
                    w, pos = m.group(0), m.start()
                    if w in IDA_NAMES:
                        ida_pos = pos
                    elif w != '她':
                        other, other_pos, flagged = w, pos, False
                    elif ida_pos >= 0 and other_pos > ida_pos and pos - other_pos <= 40 and not flagged:
                        snip = para[max(0, pos - 18):min(len(para), m.end() + 10)]
                        out.append(f'[她/Ida段歧義] 同段同時提到 Idalie 與 {other}，緊接用「她」易混淆指代（style 五）… {snip}')
                        flagged = True
    return out


_PROBE_TRIGGER = re.compile(
    r'第一次|沒見過|沒聽過|剛知道|不知道|去年|以前|那時候|二月|耶誕|誰買|誰送|買過|買譜|轉學|布斯巴頓|'
    r'同屆|同隊|幾年級|幾歲|隨身聽|卡帶|樂譜|小精靈|收銀機|唱片行|排行榜|麻瓜|你朋友|認識'
)
_PROBE_TOPICS = [
    '隨身聽', '卡帶', 'Take That', 'Celestina', '樂譜', '買譜', 'Op. 9', '鋼琴', '小精靈', '收銀機', '小本子',
    '布斯巴頓', '轉學', '法文', '手帕', '領帶', '太妃糖', '掃帚', '光輪', '書單', '同意書', '海報', '逃獄',
    '鳳凰會', '緘默人', 'Celia', 'Peter', 'Weasley', 'Percy', 'Fred', 'George', '魁地奇', '球隊', '排行榜',
    '二月', '耶誕', '巴黎', '南法', '里昂', '七境', '黑髮夾', '右手', '貓頭鷹', '住址', '地址',
]
_PROBE_CHARS = sorted(
    [n for n in ALL_SPEAKERS if len(n) >= 2 and n not in ('爸', '媽')] +
    ['Ellery', 'Idalie', 'Daphne', 'Tracey', 'Astoria', 'Roz', 'Sam', 'Graham', 'Linda', 'Hélène', 'Edmund',
     '真澄', 'Aurélien', 'Solène', 'Odile', 'Hollis', 'Garnier', 'Pipeau', 'Draco', 'Pansy', 'Millicent',
     'Harry', 'Ron', 'Hermione', 'Percy', 'Fred', 'George', 'Wood', 'Ernie', 'Lupin', 'Snape', '麥教授', 'Flitwick', '海格'],
    key=len, reverse=True,
)
_PROBE_CHARS = list(dict.fromkeys(_PROBE_CHARS))


def fact_probe(text):
    """自動歷史碰撞反查：抽草稿高風險斷言句，以雙詞共現掃 02_registry／11_now／各年級 08_recap，直接貼歷史原文對照。"""
    body = prose_only(text)
    ref_lines = []
    for fname in ['02_registry.md', '11_now.md'] + gm.RECAPS + ['cold/now_log.md']:  # ★L877：recap 從檔名推；2026/12/20 加 now_log（11_now 擠出／休眠的近況，本學年還沒有 recap）
        if not gm.exists(fname):
            continue
        for ln, line in enumerate(gm.read(fname).split('\n'), 1):
            st = line.strip()
            if len(st) >= 12 and not st.startswith('#'):
                ref_lines.append((fname, ln, st))

    out, seen_pairs = [], set()
    for para in body.split('\n'):
        p = para.strip()
        if not p or p.startswith(('──', '〔', '---')):
            continue
        p_chars = [c for c in _PROBE_CHARS if c in p][:4]
        for sent in re.split(r'(?<=[。？！」])', p):
            s = sent.strip()
            if len(s) < 6 or not _PROBE_TRIGGER.search(s):
                continue
            s_chars = [c for c in _PROBE_CHARS if c in s] or p_chars
            s_topics = [t for t in _PROBE_TOPICS if t in s]
            # 補「譜」縮寫對照（如「買譜」對應「譜」）
            if '譜' in s and '買譜' not in s_topics and '樂譜' not in s_topics:
                s_topics.append('譜')
            # 組合查詢組：(key1, key2)
            queries = []
            for c in s_chars[:2]:
                for t in s_topics[:2]:
                    if c != t:
                        queries.append((c, t))
            if len(s_chars) >= 2:
                queries.append((s_chars[0], s_chars[1]))
            if '買譜' in s_topics or ('譜' in s_topics and '買' in s):
                queries.insert(0, ('Op. 9', '買'))
            if not queries and len(s_topics) >= 2:
                queries.append((s_topics[0], s_topics[1]))
            for k1, k2 in queries:
                pair = tuple(sorted((k1, k2)))
                if pair in seen_pairs:
                    continue
                # 展開人名／主題別名提升召回（例：Roz→Rosalind、買譜→Op. 9/譜、Weasley→Percy/Fred/George）
                _EX = {'買譜': ['買譜', 'Op. 9', '買了譜', '譜'], '樂譜': ['樂譜', 'Op. 9', '譜'],
                       'Weasley': ['Weasley', 'Percy', 'Fred', 'George']}
                k1_al = list(dict.fromkeys([k1] + gm.REGISTRY_KEYS.get(gm.canon_name(k1), []) + _EX.get(k1, [])))
                k2_al = list(dict.fromkeys([k2] + gm.REGISTRY_KEYS.get(gm.canon_name(k2), []) + _EX.get(k2, [])))
                best, per_file = [], {}
                for fname, ln, rline in ref_lines:
                    if per_file.get(fname, 0) >= 3:
                        continue
                    if any(a in rline for a in k1_al) and any(b in rline for b in k2_al):
                        score = (3 if fname == '02_registry.md' else (2 if fname == '11_now.md' else 1))
                        best.append((score, fname, ln, rline))
                        per_file[fname] = per_file.get(fname, 0) + 1
                        if len(best) >= 9:
                            break
                if best:
                    best.sort(key=lambda x: -x[0])
                    seen_pairs.add(pair)
                    out.append(f'[歷史反查 {k1}×{k2}] 草稿：「{gm.clip(s, 52)}」')
                    for _, fn, ln, rl in best[:2]:
                        out.append(f'   ↳ {fn}:{ln}  {gm.clip(rl, 140)}')
                    if len(seen_pairs) >= 8:
                        return out
    return out

def prose_metrics(text):
    """L622：非窮舉結構指標檢查（對齊 #235/#395/#408 皇冠白話短句骨幹；乾淨稿輸出 0 行）。"""
    out = []
    body = prose_only(text)
    narr_paras, sents, letter_long = [], [], []
    for raw in body.split('\n'):
        st = raw.strip()
        if not st or st.startswith(('──', '〔', '---')):
            continue
        if st.startswith('>'):
            ltxt = st[1:].strip()
            for seg in re.split(r'[。！？]', ltxt):
                seg = seg.strip(' ，、；：—…（）')
                if len(seg) > 58:
                    letter_long.append(seg)
            continue
        if '「' not in st and '」' not in st:
            narr_paras.append(st)
            cleaned = st
        else:
            cleaned = re.sub(r'「[^」]*」', '', st).strip()
        for seg in re.split(r'[。！？]', cleaned):
            seg = seg.strip(' ，、；：—…（）')
            if len(seg) >= 4:
                sents.append(seg)
    if sents:
        avg_s = sum(len(s) for s in sents) / len(sents)
        if avg_s > 28.0:
            out.append(f'[文風結構] 旁白平均句長 {avg_s:.1f} 字（皇冠／#408 基準 ≤28 字），請把逗號修飾長句拆成 15–26 字單動作短句（L622）')
        long_s = sorted([s for s in sents if len(s) > 58], key=len, reverse=True)
        if len(long_s) > 6:
            out.append(f"（[文風結構/長句] 另有 {len(long_s) - 6} 句沒列，修完重跑會出現）")
        for s in long_s[:6]:
            out.append(f'[文風結構/長句] 旁白單句 {len(s)} 字（建議 ≤58 字拆短，L622）… {s[:36]}…')
    if len(letter_long) > 4:
        out.append(f"（[文風結構/書信長句] 另有 {len(letter_long) - 4} 句沒列，修完重跑會出現）")
    for s in sorted(letter_long, key=len, reverse=True)[:4]:
        out.append(f'[文風結構/書信長句] 書信單句 {len(s)} 字（建議 ≤58 字拆短，L623）… {s[:36]}…')
    long_p = sorted([p for p in narr_paras if len(p) > 120], key=len, reverse=True)
    if len(long_p) > 4:
        out.append(f"（[文風結構/長段] 另有 {len(long_p) - 4} 段沒列，修完重跑會出現）")
    for p in long_p[:4]:
        out.append(f'[文風結構/長段] 純旁白單段 {len(p)} 字（基準 ≤120 字，請拆分或改對白，L622）… {p[:36]}…')
    return out

def dialogue_audit(text):
    """L645：抽取全篇所有對白（不含旁白），供交稿前逐句朗讀檢查：像不像台灣人講話＋當下邏輯合不合理。"""
    body = prose_only(text)
    out = []
    idx = 0
    for line in body.split('\n'):
        qs = re.findall(r'「[^」]+」|〈[^〉]+〉', line)
        if not qs:
            continue
        idx += 1
        out.append(f'{idx:02d}. ' + ' ／ '.join(qs))
    return out


def quiet_actions(text, report_sections, tic):
    """終端要處理清單：只留真的要逐條判斷的列，已知誤判先濾掉。"""
    lines = text.split('\n')
    cut = next((i + 1 for i, l in enumerate(lines) if l.strip().startswith(('▶待選', '**▶待選', '待選（', '已查'))), len(lines) + 1)
    def keep_line_ref(l):
        m = re.search(r'第 (\d+) 行', l)
        return not (m and (int(m.group(1)) == 1 or int(m.group(1)) >= cut))
    out = []
    for title, body in report_sections:
        rows = [l for l in body.split('\n') if l.strip() and l.strip() not in ('無命中', '無 WARN', '對得上')
                and not l.startswith('==') and not l.strip().startswith(('WARN（逐一確認', '對得上'))]
        if title == 'check_facts':
            rows = [l for l in rows if 'WARN' in l and keep_line_ref(l)]
        # 同一標籤＋同一關鍵詞連發（例 [用語] 得很 ×13）收成一行
        seen, merged = {}, []
        for l in rows:
            m = re.match(r'\s*(\[[^\]]+\] \S+) …', l)
            k = m.group(1) if m else None
            if k and k in seen:
                seen[k][0] += 1
                continue
            item = [1, l]
            if k:
                seen[k] = item
            merged.append(item)
        rows = [l if c == 1 else '%s（同類共 %d 處，全文看）' % (l[:120], c) for c, l in merged]
        if rows:
            out.append('【%s】' % title)
            out.extend('  ' + l[:220] for l in rows)
    tk = []
    for l in tic.split('\n'):
        m = re.match(r'\[([^\]]+)\]', l)
        if not m:
            continue
        k = m.group(1)
        if k in ('直', '招牌句(提示)', '短句連發') or k.startswith('招牌'):
            tk.append(l[:160])
        elif k == '阿拉伯數字' and not re.search(r'\d+/\d+|#\d+|──', l):
            tk.append(l[:160])
    if tk:
        out.insert(0, '【tic_scan 精選（數量詞類只在全文）】')
        out[1:1] = ['  ' + l for l in tk]
    return out

def v2_check(draft, text):
    """引擎 2.0 四條硬紅線守門（只攔真錯、不干預創作）：
    1. 事實／日期／課表（check_facts，排除標題行與待選區誤判）
    2. 語感與去油（BANNED、正文「直」字、中國用語／網路俚語、言情油膩腔）
    3. 設定、世界觀與劇透（guard、world_check、option_spoiler_check）
    """
    body = prose_only(text)
    opt_ln = next((i + 1 for i, l in enumerate(text.splitlines()) if l.strip().startswith(('▶待選', '**▶待選', '待選（'))), 10**9)
    items = []
    cf = run('check_facts.py', draft)
    for l in cf.splitlines():
        s = l.strip()
        if not s or s.startswith(('===', '==', 'OK', '---', '無 WARN', '無命中')):
            continue
        mln = re.search(r'第\s*(\d+)\s*行', s)
        if mln and (int(mln.group(1)) == 1 or int(mln.group(1)) >= opt_ln):
            continue
        if any(k in s for k in ('WARN', 'ERROR', '錯誤', '不符', '吃書', '矛盾', '找不到')):
            items.append('[事實/課表] ' + s)
    for w in BANNED:
        for m in re.finditer(w, body):
            s = max(0, m.start() - 12); e = min(len(body), m.end() + 12)
            items.append(f'[禁用詞:{w}] … {body[s:e].replace(chr(10), " ")}')
    for m in re.finditer(r'直', body):
        s = max(0, m.start() - 10); e = min(len(body), m.end() + 10)
        items.append(f'[禁「直」字] … {body[s:e].replace(chr(10), " ")}')
    for m in re.finditer(BANNED_DLG, body):
        items.append(f'[那就X接話｜L1125] {m.group(0)}（換成直接接眼前話頭，不用冷面定案句型）')
    for line in guard(text) + world_check(text) + oil_check(text) + option_spoiler_check(text):
        items.append(line)
    items += lesson_repeat_check(draft)
    return items


def lesson_repeat_check(draft):
    """★2026/12/20 玩家「變形學怎麼都重複的課程」（#915 茶壺變烏龜＝9–10 月已上過；#903 Hinkypunk 第二次）：
    delta 的 lesson: 科目=內容，內容（括號前）切成 ≥4 字的片段，去本學年 log 找更早的回合；找到就報。"""
    dp = re.sub(r'\.md$', '.delta.md', draft)
    if not os.path.exists(dp):
        return []
    mnum = re.search(r'(\d+)\.md$', draft)
    cur = int(mnum.group(1)) if mnum else 10**9
    les = []
    on = False
    for l in open(dp, encoding='utf-8').read().splitlines():
        if re.match(r'\s*lesson\s*:', l):
            on = True; continue
        if on:
            m = re.match(r'\s*-\s*([^=]+)=(.+)', l)
            if m:
                les.append((m.group(1).strip(), m.group(2).strip()))
                continue
            if l.strip() and not l.startswith(' '):
                on = False
    if not les:
        return []
    base = os.path.dirname(os.path.dirname(os.path.abspath(dp)))
    lp = os.path.join(base, '05_log_y3.md')
    if not os.path.exists(lp):
        return []
    log = open(lp, encoding='utf-8').read()
    heads = [(int(m.group(1)), m.start()) for m in re.finditer(r'^### #(\d+)', log, re.M)]
    out = []
    for subj, what in les:
        if what in ('無', ''):
            continue
        core = re.split(r'[（(]', what)[0]
        for frag in re.split(r'[，、；：:。／/＝=\s]+', core):
            if len(frag) < 4:
                continue
            for m in re.finditer(re.escape(frag), log):
                rn = None
                for n, pos in heads:
                    if pos <= m.start():
                        rn = n
                    else:
                        break
                if rn is not None and rn < cur:
                    out.append(f'[課程重複] {subj}「{frag}」#{rn} 已經出現過（先查這科上到哪，換下一個單元；grep 最短的詞）')
                    break
            else:
                continue
            break
    return out


def main():
    if len(sys.argv) < 2:
        print(__doc__ or '用法：check_draft.py 草稿.md [輸出檔] [--v1|--full]'); sys.exit(2)
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    flags = set(a for a in sys.argv[1:] if a.startswith('--'))
    draft = args[0]
    out_file = args[1] if len(args) > 1 else None
    _DRAFT_PATH[0] = draft
    text = open(draft, encoding='utf-8').read()
    sys.stdout.reconfigure(encoding='utf-8')
    if '--v1' not in flags and '--full' not in flags:
        hits_v2 = v2_check(draft, text)
        print('=== check_draft 2.0 硬紅線守門（事實／台灣口語去油／世界觀／去劇透；加 --v1 看舊全檢）===')
        if hits_v2:
            for h in hits_v2:
                print('  ' + h)
            print(f'共 {len(hits_v2)} 條命中（真錯就改，誤判略過；不需寫官僚「已查」）')
        else:
            print('（全部通過，0 命中）')
        if out_file:
            open(out_file, 'w', encoding='utf-8').write('\n'.join(hits_v2) + '\n')
        return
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
    for m in re.finditer(BANNED_DLG, prose_only(text)):
        hits.append(f'[那就X接話｜L1125] {m.group(0)}（改成先對上眼前：問、反應、動手、開玩笑、講自己的感覺）')
    report.append('\n'.join(hits) if hits else '無命中')

    report.append('==== 提示（偶爾可用，一陣子一次）====')
    hh = []
    for w in HINT:
        for m in re.finditer(w, text):
            s = max(0, m.start() - 12); e = min(len(text), m.end() + 12)
            hh.append(f'[{w}] … {text[s:e].replace(chr(10), " ")}')
    report.append('\n'.join(hh) if hh else '無命中')

    # ==== 設定守門（2026/11/15 加｜機械能抓的吃書先抓掉，其餘靠 brief／q.py）====
    _dl = re.sub(r"\.md$", ".delta.md", draft) if draft.endswith(".md") else None
    _dtxt = open(_dl, encoding="utf-8").read() if _dl and os.path.exists(_dl) else ""
    if re.search(r"Idalie|Ida", text) and re.search(r"冷戰|吵架|吵起來|翻臉|大吵|吵了一架|鬧翻", prose_only(text)) and not re.search(r"^conflict:", _dtxt, re.M):
        print("[衝突紀錄] 正文有兩人吵架／冷戰的字眼：如果是 Ellery×Idalie 的衝突，delta 寫 conflict: 核心=A/B/C｜收場=…（13_facets〈衝突收場〉；不是就略過）")
    g_guard = guard(text) + option_spoiler_check(text) + wildcard_audit_check(text) + railroad_check(
        text, open(_dl, encoding="utf-8").read() if _dl and os.path.exists(_dl) else None)
    g_world = world_check(text)
    g_oil = oil_check(text) + stiff_check(text)
    g_prose = prose_metrics(text)
    g_label = label_check(text)
    g_reg = register_check(text)
    gg = g_guard + g_world + g_oil + g_prose + g_label + g_reg
    # 2026/11/17（L478）：輪替／限量規則從正文自動偵測（rhythm_check.py），不靠 delta 手填
    rhy_raw = run('rhythm_check.py', draft)
    rhy_lines = [l for l in rhy_raw.splitlines() if l.strip() and l.strip() != '無命中']
    report.append('==== 節奏與輪替（rhythm_check；〔提示〕以外的要處理，或在「已查」寫為什麼略過）====')
    report.append(rhy_raw or '無命中')
    report.append('==== 設定守門（要逐條判斷；誤判就略過）====')
    report.append('\n'.join(gg) if gg else '無命中')
    p_pron = pronoun_check(text)
    j_judg = judgment_check(text)
    jj = p_pron + j_judg
    report.append('==== 判斷型（記性、回聲、不是X是Y｜逐條判斷，「已查」要交代）====')
    report.append('\n'.join(jj) if jj else '無命中')
    import facets
    fc = facets.draft_hits(text)
    report.append('==== 面向輪替（13_facets｜招牌冷卻中卻出現、全場高頻詞；換面向或在 delta 寫「鍵!理由」）====')
    report.append('\n'.join(fc) if fc else '無命中')
    fp = fact_probe(text)
    report.append('==== 歷史反查（fact_probe｜自動比對 02／11／recap，防未知的未知吃書）====')
    report.append('\n'.join(fp) if fp else '無命中')
    da = dialogue_audit(text)
    report.append('==== 對白逐句口語自審（L645｜脫離旁白逐句檢查：像不像台灣人講話＋此人此時講這句合不合理）====')
    report.append('\n'.join(da) if da else '無對白')
    import secrets
    report.append(f'[CHECK_END: {secrets.token_hex(2).upper()}]（讀到這行才算整檔讀完；已查必抄此碼）')

    full = '\n'.join(report) + '\n'
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) > 2 and '--full' not in sys.argv:
        open(sys.argv[2], 'w', encoding='utf-8').write(full)
        secs = [('check_facts', report[1]), ('禁用詞', report[5]), ('提示', report[7]), ('節奏輪替', rhy_raw),
                ('設定守門', '\n'.join(gg)), ('判斷型', '\n'.join(x for x in jj if not x.startswith('[人物清單]'))),
                ('面向輪替', '\n'.join(fc)), ('歷史反查', '\n'.join(fp))]
        qa = quiet_actions(text, secs, tic)
        print('=== check_draft 要處理清單（已濾已知誤判；全文 %s，--full 看舊儀表板）===' % sys.argv[2])
        print('\n'.join(qa) if qa else '（全部無命中）')
        print(report[-1])
        return
    if len(sys.argv) > 2:
        open(sys.argv[2], 'w', encoding='utf-8').write(full)
        counts = {}
        for line in tic.split('\n'):
            m = re.match(r'\[([^\]]+)\]', line)
            if m: counts[m.group(1)] = counts.get(m.group(1), 0) + 1
        cf_warn = sum(1 for l in report[1].splitlines() if 'WARN' in l or 'INFO' in l or '逐一確認' in l)
        jn = sum(1 for x in jj if not x.startswith('   ·') and not x.startswith('[回想清單]'))
        fp_n = sum(1 for x in fp if x.startswith('[歷史反查'))
        print('=== check_draft 全模組儀表板（任何 >0 必讀全文逐條處理）===')
        print(f'check_facts：{cf_warn}｜tic_scan：' + ('、'.join(f'{k} {v}' for k, v in counts.items()) or '無'))
        print(f'禁用詞：{len(hits)}｜提示：{len(hh)}｜節奏輪替(rhythm)：{len(rhy_lines)}')
        print(f'設定守門：guard {len(g_guard)}｜world {len(g_world)}｜oil {len(g_oil)}｜prose {len(g_prose)}｜label {len(g_label)}｜register {len(g_reg)}')
        print(f'面向輪替：{len(fc)}')
        print(f'判斷型：{jn}（含 pronoun {len(p_pron)}）｜歷史反查(fact_probe)：{fp_n} 條｜對白自審：{len(da)} 行')
        print(f'全文：{sys.argv[2]}')
    else:
        print(full)

# ---- ★2026/12/13 職位／查重 helper ----
_DOC = os.path.dirname(os.path.abspath(__file__))
_ROSTER = None


def _roster():
    global _ROSTER
    if _ROSTER is None:
        _ROSTER = []
        try:
            reg = open(os.path.join(_DOC, '02_registry.md'), encoding='utf-8').read()
        except OSError:
            reg = ''
        for line in reg.splitlines():
            if re.match(r'\s*- \*\*[葛雷赫史]\*\*：', line):
                for m in re.finditer(r'\**([A-Z][A-Za-z\.\-]+(?: [A-Z][A-Za-z\.\-]+)?)\**（([^）]*)）', line):
                    _ROSTER.append((m.group(1), '級長' in m.group(2) or '主席' in m.group(2)))
    return _ROSTER


def _prefects():
    return [n for n, p in _roster() if p]


ALIAS = {'Rosalind Marlowe': 'Roz|Rosalind'}


def _non_prefects():
    out = []
    for n, p in _roster():
        if p:
            continue
        al = ALIAS.get(n) or re.escape(n.split()[0])
        out.append((n, al))
    return out


def _shingles(t, n):
    t = re.sub(r'[\sA-Za-z0-9]', '', t)
    return {t[i:i + n] for i in range(len(t) - n + 1)}


def _copy_hits(body):
    hits = []
    narr_d = re.sub(r'[\s]', '', body)
    try:
        st = open(os.path.join(_DOC, 'style.md'), encoding='utf-8').read()
        st = st[st.index('## 三、黃金範文'):st.index('## 四、')]
    except (OSError, ValueError):
        st = ''
    for sent in re.split(r'[。！？\n]', st):
        sent = re.sub(r'[「」\s]', '', sent)
        if len(sent) >= 7 and sent[:12] in narr_d and len(sent[:12]) >= 7:
            hits.append((sent[:12], 'style 範文'))
    try:
        import glob
        logs = sorted(glob.glob(os.path.join(_DOC, '05_log_y*.md')))
        lg = open(logs[-1], encoding='utf-8').read()
        heads = [m.start() for m in re.finditer(r'^### #\d+', lg, re.M)]
        recent = lg[heads[-5]:] if len(heads) >= 5 else lg
    except (OSError, IndexError):
        recent = ''
    if recent:
        rs = _shingles(re.sub(r'「[^」]*」', '', recent), 14)
        nb = re.sub(r'[\sA-Za-z0-9]', '', re.sub(r'「[^」]*」', '', body))
        spans, cur = [], None
        for i in range(len(nb) - 13):
            if nb[i:i + 14] in rs:
                cur = [cur[0], i + 14] if cur and i <= cur[1] else [i, i + 14]
                if spans and spans[-1][0] == cur[0]:
                    spans[-1] = cur
                else:
                    spans.append(cur)
        hits += [(nb[a:b][:30], '近 5 回 log 旁白') for a, b in spans[:4]]
    return hits[:8]


_DRAFT_PATH = ['']


def _no_show():
    out = []
    try:
        reg = open(os.path.join(_DOC, '02_registry.md'), encoding='utf-8').read()
    except OSError:
        return out
    for line in reg.splitlines():
        if '不出場' in line:
            m = re.search(r'\*\*([A-Z][A-Za-z\.\- ]+)\*\*', line)
            w = re.search(r'[^｜：]*不出場[^｜]*', line)
            if m and w:
                out.append((m.group(1).strip(), w.group(0).strip()))
    return out


def _sched_quote_hits(body, draft_path):
    """本回 delta 推進的 C 條目（beat/done/cal_note），把排程裡的「示意句」跟草稿比，重疊 ≥6 字就報。"""
    hits = []
    if not draft_path:
        return hits
    dp = re.sub(r'\.md$', '.delta.md', draft_path)
    try:
        delta = open(dp, encoding='utf-8').read()
        cal = open(os.path.join(_DOC, '10_calendar.md'), encoding='utf-8').read()
    except OSError:
        return hits
    ids = set(re.findall(r'C\d{3,4}', ' '.join(l for l in delta.splitlines() if re.match(r'\s*(beat|done|cal_note)\s*:', l))))
    flat = re.sub(r'\s', '', body)
    for cid in sorted(ids):
        m = re.search(r'^- \[%s\].*?(?=^- \[C|\Z)' % cid, cal, re.M | re.S)
        if not m:
            continue
        for q in re.findall(r'「([^」]{6,})」', m.group(0)):
            q = re.sub(r'\s', '', q)
            for i in range(len(q) - 5):
                g = q[i:i + 6]
                if len(re.findall(r'[\u4e00-\u9fff]', g)) >= 4 and g in flat:
                    hits.append((q[:20], cid))
                    break
    return hits[:6]

if __name__ == '__main__':
    main()
