#!/usr/bin/env python3
"""2.0 極簡 delta 骨架：程式先填機械欄位，只留 10 類核心鍵，不再產生官僚「已查」與冷卻打卡。

用法：python3 -X utf8 -I doc/delta_stub.py N
  讀 _pending/N.md、04_state、11_now → 寫 _pending/N.delta.md（已存在則寫 N.delta.stub.md）。
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gm  # noqa: E402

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
    body, _, _ = draft.partition("▶待選")
    title = draft.split("\n", 1)[0]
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
           "- 手上的事：TODO（結尾手上的事，一兩句）",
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
        out.append("- %s：%s %s TODO（一句）" % (nm, md, q))
    if "Idalie" in body:
        out.append("- Idalie：%s TODO（一句）" % md)
    out += ["rel: %s" % (rel.group(1) if rel else "TODO"),
            "know: TODO（Ellery 新知道／不知道；沒有寫 無）"]
    les = [s for s, kw in SUBJECTS.items() if re.search(kw, title)]
    if les:
        out += ["lesson:"] + ["- %s=TODO（沒上課寫：無）" % s for s in les]
    # 排程提醒註解（演到再填 done / beat / cal_note / seeds / close）
    used = set()
    for f in glob.glob(os.path.join(gm.DOC, gm.PENDING, "*.delta.md")):
        if os.path.basename(f).split(".")[0] == str(n):
            continue
        for mb in re.finditer(r"^(?:beat:\s*)?-?\s*(C\d+)[\s.]+(b\d+)\s*\|", open(f, encoding="utf-8").read(), re.M):
            used.add((mb.group(1), mb.group(2)))
    out.append("# 選填（有演才填）：done: C###｜beat: - C### b1 | 摘要｜cal_note: - C### | 進度｜seeds: - 內容〔期限：…〕｜close: 種###｜mail+: / mail-:")
    dest = gm.PENDING + "/%d.delta.md" % n
    if gm.exists(dest):
        dest = gm.PENDING + "/%d.delta.stub.md" % n
    gm.write(dest, "\n".join(out) + "\n")
    print("2.0 極簡 delta 骨架 → %s" % dest)


if __name__ == "__main__":
    main()
