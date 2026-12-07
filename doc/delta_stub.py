#!/usr/bin/env python3
"""delta／已查骨架（2026/12/03 玩家同意：省量不降品質）：程式先填機械欄位，GM 只補判斷。

用法：python3 -X utf8 -I doc/delta_stub.py N
  讀 _pending/N.md（草稿）、_pending/brief.md（本回簡報）、_pending/.last_roll、04_state、11_now、check.out（可選）
  → 寫 _pending/N.delta.md（已存在就不覆蓋，改寫 N.delta.stub.md）＋在終端印「已查」骨架（貼到草稿最後）。
骨架裡要人判斷的地方都標 TODO；save.py 看到 TODO 不准存。
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gm  # noqa: E402
import reaction_lint  # noqa: E402

SUBJECTS = {"魔法史": r"魔法史", "變形學": r"變形學", "符咒學": r"符咒學", "藥草學": r"藥草學|溫室",
            "魔藥學": r"魔藥學", "天文學": r"天文學|天文塔", "黑魔法防禦術": r"黑魔法防禦術",
            "奇獸飼育學": r"奇獸飼育學|奇獸課", "算命學": r"算命學", "占卜學": r"占卜學",
            "古代魔文": r"古代魔文", "麻瓜研究": r"麻瓜研究"}
NAMES = ['Tracey', 'Daphne', 'Astoria', 'Pansy', 'Millicent', 'Draco', 'Blaise', 'Nott', 'Penelope', 'Percy', 'Roz',
         'Fred', 'George', 'Lee', 'Angelina', 'Anthony', 'Michael', 'Terry', 'Padma', 'Lisa', 'Mandy', 'Ernie',
         'Hannah', 'Susan', 'Justin', 'Harry', 'Ron', 'Hermione', 'Ginny', 'Neville', 'Luna', 'Hilliard', 'Eddie',
         'Cedric', 'Warrington', 'Snape', 'Flitwick', '麥教授', 'Sprout', 'Binns', 'Lupin', 'Pince', 'Pomfrey', '海格',
         'Filch', 'Peeves', 'Megan', 'Marietta', 'Julian', 'Cordelia', '真澄', 'Aurélien', 'Hélène', 'Edmund',
         'Graham', 'Linda', 'Sam', 'Solène', 'Pipeau', 'Wood', 'Cho', 'Agnes', 'Gemma', 'Nora', 'Bea', 'Toby',
         'Callum', 'Felix', 'Honoria', 'Bryony', 'Hector', 'Katie', 'Stephen', 'Lavender', 'Parvati', 'Babbling',
         'Vector', 'Sinistra', 'Trelawney']


def section(text, head, stop=r"\n## "):
    m = re.search(re.escape(head) + r"\n(.*?)(?=" + stop + r"|\Z)", text, re.S)
    return m.group(1).strip() if m else ""


def main():
    n = int(sys.argv[1])
    draft = gm.read(gm.PENDING + "/%d.md" % n)
    body, _, rest = draft.partition("▶待選")
    title = draft.split("\n", 1)[0]
    brief = gm.read(gm.PENDING + "/brief.md") if gm.exists(gm.PENDING + "/brief.md") else ""
    st = gm.read("04_state.md")
    now = gm.read("11_now.md")
    m = gm.HEAD_RE.match(title)
    mo, da = int(m.group(2)), int(m.group(3))
    d = gm.mkdate(mo, da)
    last_seg = re.split(r"→", title.split("（", 1)[0] if "（GM" not in title else title.split("（GM", 1)[0])[-1].strip()
    last_seg = re.sub(r"^.*?）", "", last_seg).strip() if last_seg.startswith("#") else last_seg
    tm = re.match(r"(?:Idalie 段・)?([^・]+)・(.+)", last_seg)
    when, place = (tm.group(1), tm.group(2)) if tm else ("TODO 時段", last_seg)
    cur = section(st, "## 現在")
    keep = {k: re.search(r"- %s：(.*)" % k, cur) for k in ("口袋", "他不知道")}

    # 說話的人（有對白的段落裡出現的名字）
    speakers, quotes = [], {}
    for para in body.split("\n")[1:]:
        qs = re.findall(r"「([^」]{2,})」", para)
        if not qs:
            continue
        narr = re.sub(r"「[^」]*」", "", para)
        for nm in NAMES:
            if nm in narr and nm not in speakers:
                speakers.append(nm)
            if nm in narr:
                quotes.setdefault(nm, [])
                for q in qs:
                    if len(quotes[nm]) < 2 and q not in quotes[nm]:
                        quotes[nm].append(q[:28])
    want = re.search(r"- \*\*Ellery｜想做的\*\*：(.*)", now)
    rel = re.search(r"^- ★\*\*現在（#\d+ 後）\*\*：(.*)$", now, re.M)
    md = "%d/%d" % (mo, da)

    out = ["state:",
           "- 遊戲時間：%d/%d/%d（%s）%s" % (d.year, mo, da, gm.wd(d), when),
           "- 地點：%s" % place,
           "- 手上的事：TODO（只寫結尾時手上的事，一兩句）",
           "- 明天：TODO",
           "- 口袋：%s" % (keep["口袋"].group(1) if keep["口袋"] else "TODO"),
           "- 他不知道：%s" % (keep["他不知道"].group(1) if keep["他不知道"] else "TODO"),
           "now:",
           "- Ellery：%s TODO（一句：做了什麼、知道了什麼）" % md,
           "- Ellery｜想做的：%s" % (want.group(1) if want else "TODO")]
    for nm in speakers:
        if nm in ("Idalie", "Ida"):
            continue
        q = "／".join("「%s」" % x for x in quotes.get(nm, []))
        out.append("- %s：%s %s TODO（一句：手上在做什麼＋會被回扣的事）" % (nm, md, q))
    if "Idalie" in body:
        out.append("- Idalie：%s TODO（一句）" % md)
    out += ["rel: %s" % (rel.group(1) if rel else "TODO"), "know: TODO（Ellery 新知道／不知道；只寫會影響之後的）"]
    les = [s for s, kw in SUBJECTS.items() if re.search(kw, title)]
    if les:
        out += ["lesson:"] + ["- %s=TODO（沒上課寫：無）" % s for s in les]
    cnt = []
    if "〔同時・別處〕" in body:
        cnt.append("同時別處")
    if re.search(r"^── Idalie｜", body, re.M):
        cnt.append("Idalie段")
    if cnt:
        out.append("count: " + ", ".join(cnt) + "（配角整場=… 有就補）")
    acc = re.search(r"== 意外（07 八）==.*?抽到：([^\n]+)", brief, re.S)
    ida = re.search(r"== Ida 暗中出手（07 九）==.*?抽到：([^\n]+).*?結果[^：]*：([^\n]+)", brief, re.S)
    if acc and "無意外" not in acc.group(1):
        out.append("accident: %s（TODO 怎麼演；籽）" % acc.group(1).strip())
    out.append("ida: %s" % ("%s〔%s〕（TODO 怎麼用，沒出手就寫 無）" % (ida.group(1).strip(), ida.group(2).split("—")[0].strip()) if ida else "無"))
    sug = re.findall(r"^■ (\S+).*?\n(?:.*\n)*?  建議優先：([^\n]+)", brief, re.M)
    if sug:
        out += ["facet:", "- " + "｜".join("%s=%s" % (who, s.split("、")[0].split("·")[-1]) for who, s in sug if who in speakers)
                + "  TODO（照實際用的改）"]
    # ★L1186：這回 brief 列到的排程還剩哪幾拍 → 註解提示（# 開頭 save.py 不讀）；演到就寫 beat:／cal_note:／done:
    shown = set(re.findall(r"^- \[(C\d+)\]", brief, re.M))
    # ★agy L1186 審：前面還沒存的回合已經 beat: 掉的拍子不再列（照填會「出現兩次」）；未來檔〔待搬回〕的也算
    used = set()
    for f in glob.glob(os.path.join(gm.DOC, gm.PENDING, "*.delta.md")):
        if os.path.basename(f).split(".")[0] == str(n):
            continue
        for mb in re.finditer(r"^(?:beat:\s*)?-?\s*(C\d+)[\s.]+(b\d+)\s*\|", open(f, encoding="utf-8").read(), re.M):
            used.add((mb.group(1), mb.group(2)))
    for c in gm.calendar(include_future=True):
        left = [b for b, _ in c["beats"] if (c["id"], b) not in used]
        if c["id"] in shown and left:
            out.append("# 排程 %s 還剩：%s → 演完一拍 beat: - %s %s | 摘要；演一半 cal_note: - %s | 進度"
                       % (c["id"], "、".join(left), c["id"], left[0], c["id"]))
    out += ["shape: 收尾=TODO, 出場=TODO" + (", 意外=TODO" if acc and "無意外" not in acc.group(1) else ""),
            "audit:", "- 種子：TODO（新承諾／人情／謠言／換手物件；沒有寫「不記，因為…」）", "- 手改：無"]
    dest = gm.PENDING + "/%d.delta.md" % n
    if gm.exists(dest):
        dest = gm.PENDING + "/%d.delta.stub.md" % n
    gm.write(dest, "\n".join(out) + "\n")

    roll = ""
    for p in gm.roll_receipt_paths():
        if os.path.exists(p):
            roll = open(p, encoding="utf-8").read()
            break
    wc = "冷卻中" if "COOLDOWN" in roll else ("已演 " + re.search(r"W\d", roll).group(0) if re.search(r"W\d", roll) else "未觸發")
    bcode = re.search(r"\[BRIEF_END: (\w+)\]", brief)
    core = reaction_lint.core_cast(draft)
    # ★2026/12/07 玩家「已查我都沒在看」→ 只留程式要讀的（規則碼、變局、排程、反應：）＋GM 自檢；約 6–8 行
    chk = ["已查：",
           "- 規則：brief `[BRIEF_END: %s]`｜check `[CHECK_END: TODO]`" % (bcode.group(1) if bcode else "TODO"),
           "- 抽：變局：%s｜意外：%s｜Ida 出手：%s" % (wc, acc.group(1).strip() + " TODO 怎麼演" if acc else "無意外",
                                               ida.group(1).strip() + " TODO" if ida else "無"),
           "- 排程：TODO（推了哪一條 C；沒推寫 0）",
           "- 劇情：合理TODO｜豐富TODO｜有趣TODO｜可讀TODO"]
    chk += ["- 反應：%s｜TODO 剛遇到／手上／想要｜TODO→TODO" % w for w in core]
    chk += ["- 例外：TODO（check_draft 判斷型／回想／節奏沒改的才寫，一條一句；全處理寫「無」）"]
    print("delta 骨架 → %s" % dest)
    print("\n".join(chk))


if __name__ == "__main__":
    main()
