# 人物面向池與結構輪替（★玩家 2026/12/02 定｜資料在 13_facets.md｜規則 00_rules〈最優先②〉9）
#
#   python -X utf8 -I doc/facets.py --cast Michael,Ron [--n 698]   印在場的人的面向狀態（brief.py --cast 會自動呼叫）
#   python -X utf8 -I doc/facets.py --draft 草稿.md                 check_draft 用：招牌冷卻中卻出現在正文
#
# save.py 用 save_gate(groups, fs, msgs)：檢查 delta 的 facet:／facet+:／shape:，通過就改 13_facets（上次、近況、退休、搬冷檔）。
# 守門細節（原 00_rules〈最優先②〉9④，2026/12/07 搬來）：缺 facet、用冷卻中的（冷卻回數見 13_facets 檔頭 @冷卻）、收尾連兩回同一種、
#   同類意外連用同一種寫法、@規則 組（例 Roz 連三次沒用 Eddie 組）、出場 ≥3 次（近 20 回）還沒建池 → 不准存；
#   「至 C…／日期」過了自動退休；常駐 40 回沒出場自動搬 cold/13_facets_cold.md、再出場自動搬回；
#   GROWTH_REQUIRED 的人（Idalie）[變] 全退休 → 下次存檔要寫下一格；conflict: 兩人衝突收場守門（L1194）。
# check_draft〈面向輪替〉抓冷卻中的招牌出現在正文、全場高頻詞（袖、看了一眼、頭髮）。
import datetime as dt
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gm  # noqa: E402

FILE = "13_facets.md"
COLD = "cold/13_facets_cold.md"
CLASSES = ("招", "自", "關", "暗", "私")  # 私＝只對 Ellery（偶爾摯友）的私下可愛面（L 見 13_facets 檔頭）
GROWTH_REQUIRED = ("Idalie",)  # ★L1194：這些人一定要有一格有效的 [變]
SKIP_NAMES = {"Ellery", "Idalie"}
SHAPE_FROM = 697  # 這回合起 delta 一定要寫 shape:
HEAD_RE = re.compile(r"^### (.+?)\s*｜\s*(.+)$")
FACET_RE = re.compile(r"^- \[([^\]]+)\] ([^｜]+?)\s*(?:｜(.*))?$")


def _num(s, default):
    try:
        return int(s)
    except (TypeError, ValueError):
        return default


class Facet:
    def __init__(self, idx, cls, key, rest):
        self.idx, self.cls, self.key = idx, cls, key.strip()
        parts = [p.strip() for p in (rest or "").split("｜")]
        self.desc = parts[0] if parts else ""
        self.fields = parts[1:] if len(parts) > 1 else []
        f = " ".join(parts)
        m = re.search(r"上次 #(\d+)", f)
        self.last = int(m.group(1)) if m else None
        m = re.search(r"(?:^|｜|\s)re: ([^｜]+)", "｜" + "｜".join(parts))
        self.re = m.group(1).strip() if m else None
        m = re.search(r"停到 (C\d+|\d{4}/\d{1,2}/\d{1,2})", f)
        self.until = m.group(1) if m else None
        m = re.search(r"(?:^|｜)至 (C\d+|\d{4}/\d{1,2}/\d{1,2})", "｜" + "｜".join(parts))
        self.expire = m.group(1) if m else None
        m = re.search(r"(?:^|｜)組 ([^｜\s]+)", "｜" + "｜".join(parts))
        self.group = m.group(1) if m else None
        self.retired = False


class Person:
    def __init__(self, name, raw, tags, start):
        self.name, self.raw, self.tags, self.start = name, raw, tags, start
        self.end = start
        self.facets, self.retire_idx, self.recent_idx = [], None, None
        self.contra, self.bans, self.rules = None, [], []
        self.recent = []  # [(n, [鍵…])]

    @property
    def deep(self):
        return "深" in self.tags

    @property
    def fixed(self):
        return "固定" in self.tags


class Pool:
    def __init__(self, text, cold_text=""):
        self.lines = text.split("\n")
        self.cold_lines = cold_text.split("\n") if cold_text else []
        self.cfg = {}
        for l in self.lines:
            m = re.match(r"^@(冷卻 [^\s:：]+|搬冷|建池|久沒用|深檢|暗提醒)\s*[：:]?\s*(.+)$", l)
            if m:
                self.cfg[m.group(1).replace("冷卻 ", "冷卻:")] = m.group(2).strip()
        self.struct = []
        self.persons = self._parse(self.lines)
        self.cold = self._parse(self.cold_lines) if self.cold_lines else {}
        self.struct = [f for f in self._facets_in(self.lines, 0, self._struct_end()) if not f.cls.startswith("_")]

    def _struct_end(self):
        return next((i for i, l in enumerate(self.lines) if l.startswith("## 人物")), len(self.lines))

    @staticmethod
    def _facets_in(lines, a, b):
        out = []
        for i in range(a, b):
            m = FACET_RE.match(lines[i])
            if m:
                out.append(Facet(i, m.group(1), m.group(2), m.group(3)))
        return out

    @staticmethod
    def _parse(lines):
        persons, cur = {}, None
        for i, l in enumerate(lines):
            m = HEAD_RE.match(l)
            if m:
                raw = m.group(1).strip()
                name = gm.canon_name(re.sub(r"（.*?）", "", raw).strip())
                cur = Person(name, raw, m.group(2).split(), i)
                persons[name] = cur
                continue
            if cur is None:
                continue
            if l.startswith("## ") or (l.startswith("### ") and not HEAD_RE.match(l)):
                cur = None
                continue
            if l.strip():
                cur.end = i
            if l.startswith("#### 已退休"):
                cur.retire_idx = i
                continue
            if l.startswith("@矛盾 "):
                cur.contra = l[4:].strip()
            elif l.startswith("@禁 "):
                cur.bans.append(l[3:].strip())
            elif l.startswith("@規則 "):
                m2 = re.match(r"^@規則 組 (\S+) 每 (\d+)", l)
                if m2:
                    cur.rules.append((m2.group(1), int(m2.group(2))))
            elif l.startswith("@近況 "):
                cur.recent_idx = i
                for seg in l[4:].split("｜"):
                    m2 = re.match(r"^\s*#(\d+)\s+(.*)$", seg)
                    if m2:
                        cur.recent.append((int(m2.group(1)), [x.strip() for x in m2.group(2).split(",") if x.strip()]))
            else:
                m2 = FACET_RE.match(l)
                if m2:
                    f = Facet(i, m2.group(1), m2.group(2), m2.group(3))
                    f.retired = cur.retire_idx is not None
                    cur.facets.append(f)
        return persons

    def cd(self, cls):
        return _num(self.cfg.get("冷卻:%s" % cls), 3)

    def get(self, name):
        n = gm.canon_name(name)
        return self.persons.get(n) or self.cold.get(n)

    def text(self):
        return "\n".join(self.lines)


def find(person, key):
    """鍵完全相同 → 那條；不然鍵或描述含這個字、而且只有一條 → 那條。"""
    key = key.strip()
    act = [f for f in person.facets]
    hit = [f for f in act if f.key == key]
    if len(hit) == 1:
        return hit[0], None
    hit = [f for f in act if key in f.key] or [f for f in act if key in f.desc]
    if len(hit) == 1:
        return hit[0], None
    if not hit:
        return None, "%s 沒有面向「%s」（新的用 facet+:）" % (person.name, key)
    return None, "%s 的「%s」對到 %d 條（%s）→ 寫完整的鍵" % (person.name, key, len(hit), "、".join(f.key for f in hit))


def _cal_active(cid):
    return any(c["id"] == cid for c in gm.calendar(include_future=True))


def _date(s):
    m = re.match(r"^(\d{4})/(\d{1,2})/(\d{1,2})$", s)
    return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def blocked(pool, f, n, day, cal_active=_cal_active):
    """這條面向在第 n 回合（遊戲日 day）能不能用；不能用回傳理由。"""
    if f.retired:
        return "已退休"
    if f.until:
        if f.until.startswith("C"):
            if cal_active(f.until):
                return "停到 %s 演完" % f.until
        elif day and _date(f.until) and day < _date(f.until):
            return "停到 %s" % f.until
    if f.last is not None and f.cls in CLASSES + ("收尾",) and n - f.last < pool.cd(f.cls):
        return "冷卻到 #%d（上次 #%d）" % (f.last + pool.cd(f.cls), f.last)
    return None


def parse_facet_items(items, where):
    """facet: 的內容 → [(名字, [(鍵, 放行理由或 None)])]。"""
    out = []
    for raw in items:
        for it in re.split(r"[｜;；]", raw):
            it = it.strip()
            if not it:
                continue
            m = re.match(r"^(.+?)\s*[=＝]\s*(.+)$", it)
            if not m:
                raise SystemExit("%s facet: 格式錯（名字=鍵, 鍵）：%s" % (where, it))
            keys = []
            for k in re.split(r"[,，、]", m.group(2)):
                k = k.strip()
                if not k:
                    continue
                kk, _, why = k.partition("!")
                keys.append((kk.strip(), why.strip() or None))
            out.append((m.group(1).strip(), keys))
    return out


def parse_shape(items):
    d = {}
    for raw in items:
        for it in re.split(r"[,，｜]", raw):
            m = re.match(r"^\s*(收尾|出場|意外)\s*[=＝]\s*(.+?)\s*$", it)
            if m:
                d.setdefault(m.group(1), []).append(m.group(2))
    return d


def _set_last(line, n):
    if re.search(r"上次 (#\d+|—)", line):
        return re.sub(r"上次 (#\d+|—)", "上次 #%d" % n, line, count=1)
    return line + "｜上次 #%d" % n


def _round_titles(last_k, extra=()):
    """最近 last_k 回合的標題（log ＋ 這次要存的）。"""
    _, rs = gm.rounds()
    heads = [(n, h) for n, h, _, _ in rs[-last_k:]] + list(extra)
    return heads[-last_k:]


def _mentions(name, titles):
    alias = [k for k, v in gm.PERSON_ALIAS.items() if v == name] + [name]
    return [n for n, h in titles if any(a and a in h for a in alias)]


def save_gate(groups, fs, msgs, core_of, now_names_of, round_day):
    """groups：[(tag, n, text, delta)]。錯誤 → SystemExit；通過 → 改 fs 裡的 13_facets（與冷檔）。
    core_of(text) → 核心的人；now_names_of(delta) → now: 裡的名字；round_day(n) → 遊戲日。"""
    if not gm.exists(FILE):
        return
    pool = Pool(fs.get(FILE), fs.get(COLD) if gm.exists(COLD) else "")
    errs, warns = [], []
    extra_titles = [(n, text.split("\n", 1)[0]) for _, n, text, _ in groups]
    titles20 = _round_titles(20, extra_titles)
    moved_back = set()
    # ★L1194（玩家 2026/12/07「這學年怎麼變什麼時候會自動更新」）：[變] 綁「至 C…／日期」，演完自動退休；
    # 退休後下一次存檔就要寫下一格，不然擋（GROWTH_REQUIRED 的人）。
    for who in GROWTH_REQUIRED:
        p = pool.get(who)
        if p and any(f.cls == "變" for f in p.facets) and not any(f.cls == "變" and not f.retired for f in p.facets):
            if not any((lambda mm: mm and gm.canon_name(mm.group(1).strip()) == who)(re.match(r"^(.+?)\s*[=＝]\s*變\s*｜", raw))
                       for _, _, _, d in groups for raw in d.get("facet+", [])):
                errs.append("%s 的「這學年怎麼變」上一格演完退休了 → 這回 delta 寫下一格："
                            "facet+: %s=變｜階段名｜已算／還不算／煞車點｜至 C…或日期（照 03 六-33 雙軌階梯）" % (who, who))
    for tag, n, text, d in groups:
        day = round_day(n)
        used = parse_facet_items(d.get("facet", []), "#%d" % n)
        # ---- facet+：新面向（當場加、當場算用過）
        for raw in d.get("facet+", []):
            m = re.match(r"^(.+?)\s*[=＝]\s*(招|自|關|暗|私|變)\s*｜\s*([^｜]+?)\s*｜\s*(.+)$", raw)
            if not m:
                errs.append("#%d facet+ 格式錯（名字=類｜鍵｜描述｜依據#N）：%s" % (n, raw))
                continue
            p = pool.get(m.group(1))
            if not p:
                errs.append("#%d facet+：%s 還沒有面向池 → 先在 13_facets 建池（### 名字 ｜常駐）" % (n, m.group(1)))
                continue
            for ban in p.bans:
                if re.search(ban, m.group(4)) or re.search(ban, m.group(3)):
                    errs.append("#%d facet+：%s 的新面向「%s」碰到禁區「%s」（跟 Ida 撞型或已被玩家否決）" % (n, p.name, m.group(3), ban))
            if any(f.key == m.group(3).strip() for f in p.facets):
                errs.append("#%d facet+：%s 已經有「%s」" % (n, p.name, m.group(3)))
                continue
            if m.group(2) == "變" and p.name in GROWTH_REQUIRED:
                ex = re.search(r"至 (C\d+|\d{4}/\d{1,2}/\d{1,2})", m.group(4))
                if not ex:
                    errs.append("#%d facet+：%s 的 [變] 要寫「｜至 C…」或「｜至 日期」（下一個節點；演完自動退休換格）" % (n, p.name))
                    continue
                if ex.group(1).startswith("C") and not _cal_active(ex.group(1)):
                    errs.append("#%d facet+：%s 的 [變]「至 %s」已經演完或不存在 → 綁下一個還沒演的節點" % (n, p.name, ex.group(1)))
                    continue
                if not ex.group(1).startswith("C") and day and _date(ex.group(1)) and _date(ex.group(1)) < day:
                    errs.append("#%d facet+：%s 的 [變]「至 %s」已經過了" % (n, p.name, ex.group(1)))
                    continue
            line = "- [%s] %s｜%s%s" % (m.group(2), m.group(3).strip(), m.group(4).strip(), "" if m.group(2) == "變" else "｜上次 —")
            lines = pool.lines if p.name in pool.persons else pool.cold_lines
            at = p.retire_idx if p.retire_idx is not None else p.end + 1
            lines.insert(at, line)
            pool = Pool("\n".join(pool.lines), "\n".join(pool.cold_lines))
            if m.group(2) != "變":  # [變] 是階段，不算這回用過
                used.append((p.name, [(m.group(3).strip(), None)]))
            msgs.append("13_facets：%s 新面向 [%s] %s（%s）" % (p.name, m.group(2), m.group(3).strip(), tag))
        # ---- 核心的人要寫 facet
        core = [c for c in core_of(text) if c not in SKIP_NAMES]
        named = {gm.canon_name(nm) for nm, _ in used}
        for c in core:
            if pool.get(c) and gm.canon_name(c) not in named:
                errs.append("#%d %s 是核心的人（講兩句以上）→ delta 要寫 facet: %s=這回用了哪條面向（13_facets）" % (n, c, c))
            elif not pool.get(c):
                warns.append("#%d %s 講了兩句以上、還沒有面向池（出場多了會被擋，先想他自己在忙什麼）" % (n, c))
        # ---- 用過的面向：存在、沒冷卻、沒停用
        recent_add = {}
        for nm, keys in used:
            p = pool.get(nm)
            if not p:
                errs.append("#%d facet: %s 沒有面向池" % (n, nm))
                continue
            if p.name in pool.cold:
                moved_back.add(p.name)
            for k, why in keys:
                f, e = find(p, k)
                if e:
                    errs.append("#%d " % n + e)
                    continue
                b = blocked(pool, f, n, day)
                if b and not why:
                    errs.append("#%d %s「%s」%s → 換一條，或真的需要就寫 %s=%s!理由" % (n, p.name, f.key, b, p.name, f.key))
                recent_add.setdefault(p.name, []).append(f)
        # ---- @規則：組 X 每 N 次出場至少一次
        for pname, fl in recent_add.items():
            p = pool.get(pname)
            for grp, every in p.rules:
                hist = [ks for _, ks in p.recent[-(every - 1):]] if every > 1 else []
                if len(hist) == every - 1 and not any(f.group == grp for f in fl):
                    gkeys = {f.key for f in p.facets if f.group == grp}
                    if not any(set(ks) & gkeys for ks in hist):
                        errs.append("#%d %s 連 %d 次出場沒用「%s」組（13_facets @規則）→ 這次要輪到一條：%s" % (
                            n, pname, every, grp, "、".join(sorted(gkeys))))
        # ---- 深刻畫：每 @深檢 回至少用一次暗或關
        win = _num(pool.cfg.get("深檢"), 10)
        for pname, fl in recent_add.items():
            p = pool.get(pname)
            if not p.deep:
                continue
            kinds = {f.cls for f in fl}
            for rn, ks in p.recent:
                if n - rn < win:
                    kinds |= {f.cls for f in p.facets if f.key in ks}
            apps = 1 + sum(1 for rn, _ in p.recent if n - rn < win)
            if apps >= 3 and not kinds & {"暗", "關"}:
                warns.append("#%d %s 近 %d 回出場 %d 次都沒用到暗面或關係（深刻畫的人別只剩一層）" % (n, pname, win, apps))
        # ---- 建池：now: 裡沒池子的人，近 20 回出場 ≥ 門檻 → 擋
        lim = _num((pool.cfg.get("建池") or "3/20").split("/")[0], 3)
        for nm in now_names_of(d):
            if nm in SKIP_NAMES or pool.get(nm) or re.search(r"[、／/]", nm):
                continue
            k = len(set(_mentions(nm, titles20)) | {n})
            if k >= lim:
                errs.append("#%d %s 近 20 回出場 %d 次、還沒有面向池 → 在 13_facets 建池（### %s ｜常駐，至少 2 條「自」）" % (n, nm, k, nm))
            elif k == lim - 1:
                warns.append("#%d %s 近 20 回出場 %d 次，再出場一次就要建池" % (n, nm, k))
        # ---- shape：收尾、出場理由、意外寫法
        sh = parse_shape(d.get("shape", []))
        if n >= SHAPE_FROM and not d.get("shape"):
            errs.append("#%d delta 要寫 shape: 收尾=…, 出場=…, 意外=…（無意外就不寫意外；13_facets〈結構〉）" % n)
        for kind, vals in sh.items():
            for v in vals:
                cand = [f for f in pool.struct if (f.cls == "收尾" and kind == "收尾") or (f.cls == "出場" and kind == "出場")
                        or (f.cls.startswith("意外") and kind == "意外")]
                f = next((x for x in cand if x.key == v), None) or (lambda h: h[0] if len(h) == 1 else None)(
                    [x for x in cand if v in x.key])
                if not f:
                    errs.append("#%d shape %s=%s：13_facets〈結構〉沒有這種（可用：%s）" % (n, kind, v, "、".join(x.key for x in cand)[:300]))
                    continue
                if kind == "收尾":
                    b = blocked(pool, f, n, day)
                    if b:
                        errs.append("#%d 收尾「%s」%s → 換一種收尾" % (n, f.key, b))
                if kind == "意外":
                    acc = " ".join(d.get("accident", []))
                    m = re.match(r"^\s*(\d)", acc)
                    if m and f.cls != "意外" + m.group(1):
                        errs.append("#%d shape 意外=%s 是 %s，可是 accident 抽到 %s 類" % (n, f.key, f.cls, m.group(1)))
                    same = [x for x in pool.struct if x.cls == f.cls and x.last is not None]
                    if same and max(same, key=lambda x: x.last) is f:
                        errs.append("#%d 意外「%s」上次 %s 類就是這種寫法（#%d）→ 換一種：%s" % (
                            n, f.key, f.cls, f.last, "、".join(x.key for x in pool.struct if x.cls == f.cls and x is not f)))
                pool.lines[f.idx] = _set_last(pool.lines[f.idx], n)
        # ---- ★L1194 衝突收場（03 六-33 規矩①②）：conflict: 核心=A｜收場=…
        for raw in d.get("conflict", []):
            mc = re.match(r"^\s*核心\s*=\s*([ABC])(!\S*)?\s*[｜|,，]\s*收場\s*=\s*(.+?)\s*$", raw)
            if not mc:
                errs.append("#%d conflict: 格式＝核心=A／B／C｜收場=（13_facets〈衝突收場〉其中一種）：%s" % (n, raw))
                continue
            core, bang, end = mc.group(1), mc.group(2), mc.group(3)
            ends = [f for f in pool.struct if f.cls == "收場"]
            f = next((x for x in ends if x.key == end), None)
            if not f:
                errs.append("#%d conflict 收場「%s」不在〈衝突收場〉（可用：%s）" % (n, end, "、".join(x.key for x in ends)))
                continue
            hist = conflict_history(pool)
            if hist and hist[0][2] == end:
                errs.append("#%d 兩人衝突收場「%s」跟上一次（#%d）一樣 → 換一種（03 六-33 規矩①）" % (n, end, hist[0][0]))
            if core == "A" and not bang and len(hist) >= 2 and hist[0][1] == "A" and hist[1][1] == "A":
                errs.append("#%d 兩人衝突核心連三次都是 A（她替他決定／瞞）→ 換題（錢、家族立場、家人、志向）；排程本來就是這題寫 核心=A!C234（03 六-33 規矩②）" % n)
            pool.lines[f.idx] = _set_last(pool.lines[f.idx], n)
            seg = "#%d %s %s" % (n, core, end)
            ri = next((i for i, l in enumerate(pool.lines) if l.startswith("@最近衝突 ")), None)
            old = [s for s in (pool.lines[ri][6:].split("｜") if ri is not None else []) if s.strip()]
            new = "@最近衝突 " + "｜".join([seg] + old[:2])
            if ri is not None:
                pool.lines[ri] = new
            pool = Pool("\n".join(pool.lines), "\n".join(pool.cold_lines))
        if sh:  # ★agy r2：批次存多回，下一回要看得到這回寫回的收尾／意外
            pool = Pool("\n".join(pool.lines), "\n".join(pool.cold_lines))
        if d.get("shape") and "出場" in sh and not any(re.search(r"路過|背景", v) for v in sh["出場"]):
            warns.append("#%d 出場理由沒有「路過」或「背景」：這回每個配角都是衝著 Ellery 來的？" % n)
        acc = " ".join(d.get("accident", []))
        if n >= SHAPE_FROM and re.match(r"^\s*\d", acc) and "意外" not in sh:
            errs.append("#%d 有抽到意外 → shape 要寫 意外=哪一種寫法（13_facets〈結構〉意外寫法）" % n)
        # ---- 寫回：上次、近況
        # ★2026/12/07 agy 審出：前一人插入 @近況 會讓後面行號 +1，舊 f.idx 會寫到上一行（標題、@禁、空行）。
        # 每個人都從「目前的 pool」按鍵名重新找行，不用舊物件的 idx；同一回同一條只記一次。
        for pname, fl in recent_add.items():
            p = pool.get(pname)
            lines = pool.lines if pname in pool.persons else pool.cold_lines
            keys = list(dict.fromkeys(f.key for f in fl))
            fl = [next(x for x in p.facets if x.key == k) for k in keys if any(x.key == k for x in p.facets)]
            for f in fl:
                lines[f.idx] = _set_last(lines[f.idx], n)
            seg = "#%d %s" % (n, ", ".join(f.key for f in fl))
            old = [("#%d %s" % (rn, ", ".join(ks))) for rn, ks in p.recent][-5:]
            new_line = "@近況 " + "｜".join(old + [seg])
            if p.recent_idx is not None:
                lines[p.recent_idx] = new_line
            else:
                lines.insert(p.start + 1, new_line)
            pool = Pool("\n".join(pool.lines), "\n".join(pool.cold_lines))
    if errs:
        raise SystemExit("面向輪替守門不過（13_facets｜00_rules 最優先② 9）：\n  " + "\n  ".join(errs))
    for w in warns:
        print("WARN " + w)
    last_n, last_day = groups[-1][1], round_day(groups[-1][1])
    pool = retire_expired(pool, last_day, msgs)
    pool = move_cold(pool, moved_back, last_n, _round_titles(_num(pool.cfg.get("搬冷"), 40), extra_titles), msgs)
    fs.put(FILE, pool.text())
    if pool.cold_lines:
        fs.put(COLD, "\n".join(pool.cold_lines))


def conflict_history(pool):
    """@最近衝突 → [(回合, 核心, 收場)]，新的在前。"""
    for l in pool.lines:
        if l.startswith("@最近衝突 "):
            out = []
            for s in l[6:].split("｜"):
                m = re.match(r"^\s*#(\d+)\s+([ABC])\S*\s+(.+?)\s*$", s)
                if m:
                    out.append((int(m.group(1)), m.group(2), m.group(3)))
            return out
    return []


def lint_text(text):
    """★2026/12/07（agy 審出靜默寫壞）13_facets 結構健檢：標題／@禁／@矛盾／空行被接上「上次」、@近況同一回重複。"""
    out = []
    for i, l in enumerate(text.split("\n"), 1):
        if re.match(r"^(#{2,4} |@禁|@矛盾|@規則|@近況|- \[變\])", l) and re.search(r"｜\s*上次 (#\d+|—)\s*$", l):
            out.append("13_facets:%d 這行不該有「上次」（寫回錯位）：%s" % (i, l[:60]))
        elif re.fullmatch(r"\s*｜\s*上次 #\d+\s*", l):
            out.append("13_facets:%d 孤立的「｜上次」（寫回錯位）" % i)
        if l.startswith("@近況 "):
            rns = []
            for seg in l[4:].split("｜"):
                m = re.match(r"^\s*#(\d+)\s+(.*)$", seg)
                if not m:
                    continue
                rns.append(m.group(1))
                ks = [k.strip() for k in m.group(2).split(",") if k.strip()]
                if len(ks) != len(set(ks)):
                    out.append("13_facets:%d @近況同一回重複：%s" % (i, seg[:50]))
            if len(rns) != len(set(rns)):
                out.append("13_facets:%d @近況同一個回合出現兩次" % i)
    return out


def retire_expired(pool, last_day, msgs, cal_active=None):
    """「至 C…／至 日期」過了 → 搬到該人的〈已退休〉。人從後往前處理，行號不亂。"""
    cal_active = cal_active or _cal_active
    for p in sorted(pool.persons.values(), key=lambda x: -x.start):
        gone = []
        for f in p.facets:
            if f.retired or not f.expire:
                continue
            if f.expire.startswith("C"):
                done = not cal_active(f.expire)
            else:
                done = bool(last_day and _date(f.expire) and last_day > _date(f.expire))
            if done:
                gone.append(f)
        if not gone:
            continue
        blk = pool.lines[p.start:p.end + 1]
        moved = [pool.lines[f.idx] for f in gone]
        blk = [l for l in blk if l not in moved]
        if not any(l.startswith("#### 已退休") for l in blk):
            blk.append("#### 已退休")
        blk += moved
        pool.lines[p.start:p.end + 1] = blk
        for f in gone:
            msgs.append("13_facets：%s「%s」到期退休（%s）" % (p.name, f.key, f.expire))
    return Pool("\n".join(pool.lines), "\n".join(pool.cold_lines))


def move_cold(pool, moved_back, last_n, titles, msgs):
    """常駐的人 @搬冷 回沒出場 → 搬冷檔；冷檔的人這次又用到 → 搬回。"""
    lim = _num(pool.cfg.get("搬冷"), 40)
    back = []
    for name in sorted(moved_back, key=lambda x: -pool.cold[x].start):
        p = pool.cold[name]
        back = pool.cold_lines[p.start:p.end + 1] + [""] + back
        del pool.cold_lines[p.start:p.end + 1]
        msgs.append("13_facets：%s 又出場，面向池從冷檔搬回" % name)
    out = []
    for p in sorted(pool.persons.values(), key=lambda x: -x.start):
        if p.fixed or "常駐" not in p.tags:
            continue
        if _mentions(p.name, titles) or any(rn > last_n - lim for rn, _ in p.recent):
            continue
        out = pool.lines[p.start:p.end + 1] + [""] + out
        del pool.lines[p.start:p.end + 1]
        msgs.append("13_facets：%s %d 回沒出場 → 面向池搬到 %s" % (p.name, lim, COLD))
    if back:
        pool.lines = pool.lines + [""] + back
    if out:
        pool.cold_lines = (pool.cold_lines or ["# 13_facets_cold ｜ 久沒出場的人的面向池（出場時 save.py 自動搬回；格式同 13_facets）", ""]) + out
    return Pool("\n".join(pool.lines), "\n".join(pool.cold_lines))


# ---------- brief ----------
def brief_lines(cast, n, day=None, cal_active=_cal_active, text=None):
    if text is None and not gm.exists(FILE):
        return ["（沒有 13_facets.md）"]
    pool = Pool(text if text is not None else gm.read(FILE), gm.read(COLD) if gm.exists(COLD) else "")
    out = []
    lim_old = _num(pool.cfg.get("久沒用"), 15)
    for raw in cast:
        p = pool.get(raw)
        if not p:
            if gm.canon_name(raw) not in SKIP_NAMES:
                out.append("%s：沒有面向池（講兩句以上就先想他今天自己在忙什麼；常出場會被 save.py 要求建池）" % raw)
            continue
        out.append("■ %s%s" % (p.name, "（深）" if p.deep else ""))
        if p.contra:
            out.append("  矛盾：%s" % p.contra)
        ok, no = [], []
        for f in p.facets:
            if f.retired:
                continue
            if f.cls == "變":
                out.append("  這學年：%s" % (f.key + ("｜" + f.desc if f.desc else "")))
                continue
            b = blocked(pool, f, n, day, cal_active)
            tag = "%s·%s" % (f.cls, f.key)
            if b:
                no.append("%s（%s）" % (tag, b))
            else:
                age = "沒用過" if f.last is None else "%d 回前" % (n - f.last)
                ok.append((f.last if f.last is not None else -1, "%s［%s］" % (tag, age), f))
        ok.sort(key=lambda x: x[0])
        out.append("  可用：" + ("、".join(s for _, s, _ in ok) or "（全部冷卻中！換人或用 facet+ 加新面向）"))
        if no:
            out.append("  冷卻／停用：" + "、".join(no))
        sug = [f for _, _, f in ok if f.cls in ("自", "關")][:2]
        if sug:
            out.append("  建議優先：" + "、".join("%s·%s" % (f.cls, f.key) for f in sug))
        act = [f for f in p.facets if not f.retired and f.cls not in ("變", "私")]
        only_dark = bool(act) and all(f.cls == "暗" for f in act)
        if only_dark:  # ★L1147 純暗池（Idalie 日常小缺點）：看整池多久沒用，不看單條
            last_any = max((f.last for f in act if f.last is not None), default=None)
            lim_d = _num(pool.cfg.get("暗提醒"), 10)
            tail = "（目標約 8–10 回一次；氣氛合就從當下自然帶一條，不合不硬塞）"
            if last_any is None:
                out.append("  ★日常缺點還沒輪過" + tail)
            elif n - last_any >= lim_d:
                out.append("  ★日常缺點距上次已 %d 回%s" % (n - last_any, tail))
        old = [] if only_dark else [f.key for _, _, f in ok if f.last is not None and n - f.last >= lim_old]
        if old:
            out.append("  久沒用（≥%d 回）：%s" % (lim_old, "、".join(old)))
        for grp, every in p.rules:
            gkeys = {f.key for f in p.facets if f.group == grp}
            hist = [ks for _, ks in p.recent[-(every - 1):]]
            if len(hist) == every - 1 and not any(set(ks) & gkeys for ks in hist):
                out.append("  ★這次一定要用「%s」組（連 %d 次沒用）：%s" % (grp, every - 1, "、".join(sorted(gkeys))))
        if p.bans:
            out.append("  禁區（跟 Ida 撞型或玩家否決）：%s" % "、".join(p.bans))
        if p.recent:
            out.append("  近況：" + "｜".join("#%d %s" % (rn, ",".join(ks)) for rn, ks in p.recent[-3:]))
    # 結構
    ends = [f for f in pool.struct if f.cls == "收尾"]
    banned = [f.key for f in ends if blocked(pool, f, n, day, cal_active)]
    out.append("■ 結構：收尾不能用 → %s｜出場理由至少一個「路過」或「背景」" % ("、".join(banned) or "無"))
    return out


# ---------- check_draft ----------
def draft_hits(text, pool_text=None, cal_active=_cal_active):
    """招牌冷卻中（或停用中）卻在正文出現 → 提示。正文＝「▶待選」之前、去掉標題。"""
    if pool_text is None:
        if not gm.exists(FILE):
            return []
        pool_text = gm.read(FILE)
    pool = Pool(pool_text)
    m = re.search(r"^### #(\d+) ｜ (\d{1,2})/(\d{1,2})", text, re.M)
    if not m:
        return []
    n = int(m.group(1))
    day = gm.near_date(int(m.group(2)), int(m.group(3)))
    body = text.split("\n", 1)[1] if "\n" in text else ""
    body = body.split("▶待選")[0].split("\n已查")[0]
    out = []
    for p in pool.persons.values():
        alias = [k for k, v in gm.PERSON_ALIAS.items() if v == p.name] + [p.name, re.sub(r"（.*?）", "", p.raw)]
        if not any(a and a in body for a in alias):
            continue
        for f in p.facets:
            if not f.re or f.retired:
                continue
            b = blocked(pool, f, n, day, cal_active)
            if not b:
                continue
            for mm in re.finditer(f.re, body):
                s = max(0, mm.start() - 14)
                out.append("[面向冷卻] %s「%s」%s：…%s…（換別的面向；真的要用就 facet: %s=%s!理由）" % (
                    p.name, f.key, b, body[s:mm.end() + 14].replace("\n", " "), p.name, f.key))
                break
    for w, k in (("袖", 2), ("看了一眼", 2), ("頭髮", 3)):
        c = body.count(w)
        if c > k:
            out.append("[全場高頻詞] 「%s」×%d（上限 %d）：換具體動作（13_facets 全場老毛病）" % (w, c, k))
    return out


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--cast", default="")
    ap.add_argument("--n", type=int, default=0)
    ap.add_argument("--draft", default="")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if a.draft:
        hits = draft_hits(open(a.draft, encoding="utf-8").read())
        print("\n".join(hits) if hits else "無命中")
        return
    n = a.n or gm.last_saved() + 1 + len(gm.pending_rounds())
    print("\n".join(brief_lines([x for x in a.cast.split(",") if x.strip()], n, gm.game_date())))


if __name__ == "__main__":
    main()
