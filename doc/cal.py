# cal.py｜排程規劃工具（★2026/12/07，玩家「現在一直規劃劇情但都還沒開始推進，calendar 怎麼辦」）
# 排程分兩檔（gm.py〈排程〉）：10_calendar＝這學年＋45 天內；cold/calendar_future＝更遠的。
# 規劃（還沒演）時用這支改；演的時候照舊用 delta 的 cal:／move:／done:／drop:（save.py 兩檔都認）。
#
#   python3 -X utf8 -I doc/cal.py add "1995/9/1 | 硬 | 內容 | 出處"   新增（自動編號、照日期放對的檔）
#   python3 -X utf8 -I doc/cal.py move C123 "1995/10 中"               改期（跨範圍會自動換檔；寫「待定」＝放未來檔〈待定〉）
#   python3 -X utf8 -I doc/cal.py drop C123 "理由"                     不演（搬 cold/calendar_done，標規劃時拿掉）★演到一半的要 drop 先問玩家
#   python3 -X utf8 -I doc/cal.py promote                              未來檔裡進範圍的搬回活檔（存檔時也會自動做）
#   python3 -X utf8 -I doc/cal.py promote 1994-95                      開學前規劃：整個學年先搬回活檔
#   python3 -X utf8 -I doc/cal.py tidy                                 活檔裡超出範圍的搬去未來檔、兩檔重排
#   python3 -X utf8 -I doc/cal.py list [--future] [--all]              列出（預設活檔；每條一行＋還剩幾拍）
#   ★L1186 一條排程＝標題行＋子行（兩個空格開頭）：[b1] 還沒演的一拍｜[註 #N] 演中約定｜[守] 界線｜[參] 指向設計檔
#   python3 -X utf8 -I doc/cal.py show C123                            整塊印出＋calendar_done 裡已演的拍
#   python3 -X utf8 -I doc/cal.py add "日期 | 軟 | 標題一句 | 出處" --beat "第一拍" --beat "第二拍" --guard "界線" --ref "03 六-67"
#   python3 -X utf8 -I doc/cal.py beat-add C123 "新的一拍"               加一拍（自動編號，演完搬走的號不重用）
#   python3 -X utf8 -I doc/cal.py beat-drop C123 b2 "理由"               拿掉一拍（記進 done，★玩家定案過的拍子要先問玩家）
#   python3 -X utf8 -I doc/cal.py note C123 "內容"                       加一行 [註 規劃 日期]
#   演的時候：delta 寫 beat: C123 b1 | 摘要／cal_note: C123 | 內容（save.py）
# 改完記得 check_consistency、git add doc、記一列 09_ledger。
import argparse
import datetime as dt
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gm  # noqa: E402

CA, CF, CD = gm.CAL_ACTIVE, gm.CAL_FUTURE, gm.CAL_DONE


def _today():
    return gm.game_date() or max(gm.header_dates().values())


def _load():
    return {CA: gm.read(CA), CF: gm.read(CF) if gm.exists(CF) else ""}


def _save(t, done_add=None):
    gm.write(CA, gm.cal_layout(t[CA]))
    if t[CF].strip() or gm.exists(CF):
        gm.write(CF, gm.cal_layout(t[CF] if t[CF].strip() else gm.FUTURE_HEAD, by_year=True))
    if done_add:
        old = gm.read(CD) if gm.exists(CD) else "# calendar_done ｜ 演完或決定不演的排程（冷檔）\n\n"
        gm.write(CD, old.rstrip("\n") + "\n" + "\n".join(done_add) + "\n")


def _append(t, name, lines):
    base = t[name] if t[name].strip() else (gm.FUTURE_HEAD if name == CF else "")
    t[name] = base.rstrip("\n") + "\n" + "\n".join(lines) + "\n"


def _when_ok(w):
    """日期要看得懂；或寫「待定」（放未來檔〈待定〉）。不能有半形 |。"""
    return "|" not in w and (gm.parse_when(w) is not None or w.strip() == "待定")


def _remove(t, cid):
    """整塊拿出（含附註行）；回 (原本在哪檔, [行])。"""
    for name in (CA, CF):
        rest, blk = gm.cal_pop(t[name], cid)
        if blk:
            t[name] = rest
            return name, blk
    raise SystemExit("找不到 %s（10_calendar、cold/calendar_future 都沒有）" % cid)


def _child_ok(txt):
    if not txt.strip() or "\n" in txt:
        raise SystemExit("子行內容不能空白或換行：" + repr(txt))
    return txt.strip()


def cmd_add(spec, beats=(), guards=(), refs=()):
    parts = [p.strip() for p in spec.split("|")]
    if len(parts) != 4 or not _when_ok(parts[0]) or parts[1] not in ("硬", "軟") or not parts[2]:
        raise SystemExit("格式：\"日期 | 硬／軟 | 內容 | 出處\"（剛好四欄，內容裡分段用全形｜；日期要看得懂：1995/9/1、1995/10 中、1996/8–9、1995/6 期末，或寫「待定」）")
    t = _load()
    done_t = gm.read(CD) if gm.exists(CD) else ""
    cid = gm.next_cal_id(t[CA], t[CF], done_t)
    line = "- [%s] %s | %s | %s | %s" % (cid, parts[0], parts[1], parts[2], parts[3])
    blk = [line] + ["  [b%d] %s" % (k, _child_ok(b)) for k, b in enumerate(beats, 1)]
    blk += ["  [守] %s" % _child_ok(g) for g in guards] + ["  [參] %s" % _child_ok(r) for r in refs]
    to = gm.cal_route(line, _today())
    _append(t, to, blk)
    _save(t)
    print("新增 %s → %s%s" % (cid, to, "（%d 拍）" % len(beats) if beats else ""))
    import reaction_lint
    for _, frag in reaction_lint.ellery_preset("\n".join(blk)):
        print("★[玩家主權] 好像替 Ellery 寫死了反應：「%s」→ 改成「他怎麼做＝玩家演時選」＋2–3 個建議（L1194）" % frag)
    if len(parts[2]) > (150 if beats else 300):
        print("提醒：標題 %d 字。分得出拍子就用 --beat 拆；更長的細節放設計檔、用 --ref 指過去（00_rules）" % len(parts[2]))


def cmd_move(cid, when):
    if not _when_ok(when):
        raise SystemExit("日期看不懂（或寫「待定」；不能有半形 |）：" + when)
    t = _load()
    name, blk = _remove(t, cid)
    blk[0] = re.sub(r"^(- \[C\d+\]) [^|]+\|", lambda x: "%s %s |" % (x.group(1), when.strip()), blk[0])
    to = gm.cal_route(blk[0], _today())
    _append(t, to, blk)
    _save(t)
    print("%s 改到 %s%s" % (cid, when, "（%s → %s）" % (name, to) if to != name else ""))


def cmd_drop(cid, why):
    t = _load()
    name, blk = _remove(t, cid)
    stamp = dt.date.today().strftime("%Y/%m/%d")
    _save(t, ["%s ｜ 不演（規劃時拿掉 %s：%s）" % (blk[0], stamp, why or "沒寫理由")] + blk[1:])
    print("%s 從 %s 拿掉、記進 %s" % (cid, name, CD))


def cmd_show(cid):
    t = _load()
    for name in (CA, CF):
        _, blk = gm.cal_pop(t[name], cid)
        if blk:
            print("%s\n%s" % (name, "\n".join(blk)))
            break
    else:
        print("活檔、未來檔都沒有 %s" % cid)
    done = gm.cal_beats_done(cid)
    _, whole = gm.cal_pop(gm.read(CD) if gm.exists(CD) else "", cid)  # ★agy L1186 審：整塊印（子行跟著）
    if done or whole:
        print("── %s ──" % CD)
        for l in whole + [x for _, _, x in done]:
            print(l)


def cmd_beat_add(cid, txt):
    t = _load()
    done_t = gm.read(CD) if gm.exists(CD) else ""
    bid = gm.cal_next_bid(cid, t[CA], t[CF], done_t)
    for name in (CA, CF):
        r = gm.cal_add_child(t[name], cid, "[%s] %s" % (bid, _child_ok(txt)))
        if r is not None:
            t[name] = r
            _save(t)
            print("%s 加一拍 [%s]（%s）" % (cid, bid, name))
            return
    raise SystemExit("找不到 %s" % cid)


def cmd_beat_drop(cid, bid, why):
    if not why.strip():
        raise SystemExit("beat-drop 要寫理由（玩家定案過的拍子要先問玩家）")
    if not re.fullmatch(r"b\d+", bid):  # ★agy L1186 審
        raise SystemExit("beat-drop 只拿拍子（b1、b2…）；[守]／[參]／[註] 要改請直接編輯檔案")
    t = _load()
    for name in (CA, CF):
        r = gm.cal_pop_beat(t[name], cid, bid)
        if r:
            t[name], body, left = r
            stamp = dt.date.today().strftime("%Y/%m/%d")
            _save(t, ["- [%s.%s] 不演（規劃時拿掉 %s：%s） | 原：%s" % (cid, bid, stamp, why.strip(), body)])
            print("%s [%s] 拿掉、記進 %s；還剩 %d 拍" % (cid, bid, CD, left))
            return
    raise SystemExit("找不到 %s 底下的 [%s]" % (cid, bid))


def cmd_note(cid, txt):
    t = _load()
    stamp = dt.date.today().strftime("%Y/%m/%d")
    for name in (CA, CF):
        r = gm.cal_add_child(t[name], cid, "[註 規劃 %s] %s" % (stamp, _child_ok(txt)))
        if r is not None:
            t[name] = r
            _save(t)
            print("%s 加註（%s）" % (cid, name))
            return
    raise SystemExit("找不到 %s" % cid)


def cmd_promote(year=None):
    t = _load()
    until = None
    if year:
        m = re.match(r"^(\d{4})(?:[-–/](\d{2,4}))?$", year)
        if not m:
            raise SystemExit("學年寫 1994-95 或 1994（9 月那年）")
        until = dt.date(int(m.group(1)) + 1, 8, 31)
    a, f, moved = gm.cal_promote(t[CA], t[CF], _today(), until=until)
    if not moved:
        print("沒有要搬回的")
        return
    t[CA], t[CF] = a, f
    _save(t)
    print("搬回 10_calendar：%s" % "、".join(moved))


def cmd_tidy():
    t = _load()
    a, f, moved = gm.cal_demote(t[CA], t[CF], _today())
    t[CA], t[CF] = a, f
    _save(t)
    print("搬去未來檔：%s" % ("、".join(moved) if moved else "無") + "｜兩檔已重排")


def cmd_list(future, both):
    items = gm.calendar(include_future=future or both)
    if future and not both:
        items = [c for c in items if c["source"] == "future"]
    print("範圍：到 %s（今天 %s）" % (gm.active_horizon(_today()), _today()))
    for c in items:
        print("%s %s [%s] %s | %s%s" % ("未" if c["source"] == "future" else "活", c["id"], c["kind"], c["when"],
                                      gm.clip(c["text"], 60), "｜還剩 %d 拍" % len(c["beats"]) if c["beats"] else ""))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="排程規劃工具（10_calendar ＋ cold/calendar_future）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add")
    p.add_argument("spec")
    p.add_argument("--beat", action="append", default=[])
    p.add_argument("--guard", action="append", default=[])
    p.add_argument("--ref", action="append", default=[])
    p = sub.add_parser("show")
    p.add_argument("cid")
    p = sub.add_parser("beat-add")
    p.add_argument("cid")
    p.add_argument("text")
    p = sub.add_parser("beat-drop")
    p.add_argument("cid")
    p.add_argument("bid")
    p.add_argument("why")
    p = sub.add_parser("note")
    p.add_argument("cid")
    p.add_argument("text")
    p = sub.add_parser("move")
    p.add_argument("cid")
    p.add_argument("when")
    p = sub.add_parser("drop")
    p.add_argument("cid")
    p.add_argument("why", nargs="?", default="")
    p = sub.add_parser("promote")
    p.add_argument("year", nargs="?")
    sub.add_parser("tidy")
    p = sub.add_parser("list")
    p.add_argument("--future", action="store_true")
    p.add_argument("--all", action="store_true")
    a = ap.parse_args()
    if a.cmd == "add":
        cmd_add(a.spec, a.beat, a.guard, a.ref)
    elif a.cmd == "show":
        cmd_show(a.cid)
    elif a.cmd == "beat-add":
        cmd_beat_add(a.cid, a.text)
    elif a.cmd == "beat-drop":
        cmd_beat_drop(a.cid, a.bid, a.why)
    elif a.cmd == "note":
        cmd_note(a.cid, a.text)
    elif a.cmd == "move":
        cmd_move(a.cid, a.when)
    elif a.cmd == "drop":
        cmd_drop(a.cid, a.why)
    elif a.cmd == "promote":
        cmd_promote(a.year)
    elif a.cmd == "tidy":
        cmd_tidy()
    else:
        cmd_list(a.future, a.all)


if __name__ == "__main__":
    main()
