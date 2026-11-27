#!/usr/bin/env python3
"""長條目格式自動修（★L877）。只插換行／拿掉分段前的空行，一個字都不改。

    python3 -X utf8 -I doc/fmt_docs.py            只檢查：列出會修哪些檔、幾處（不寫檔）
    python3 -X utf8 -I doc/fmt_docs.py --write    照上面修好寫回（保留每個檔原本的換行 CRLF／LF）
    python3 -X utf8 -I doc/fmt_docs.py --write 03_design.md   只修指定的檔

規則（唯一一份在 gm.split_long_lines）：非表格、不在 ``` 區塊裡、超過 gm.LONG_LINE 字的行，在每個｜前面換行；
以｜開頭的分段前面是空行就把空行拿掉，讓它接回上一段。CRLF／LF 混用的檔統一成多數那種（L878）。
沒有｜可拆的超長行、超長的表格列不動（要人判斷怎麼搬），check_consistency 會繼續提醒。
預設處理 gm.HOT（還在改的檔）。save.py 存檔時也會對改到的熱檔自動跑同一個函式。
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gm  # noqa: E402


def main(argv):
    write = "--write" in argv
    names = [a for a in argv if not a.startswith("--")] or [n for n in gm.HOT if gm.exists(n)]
    total = 0
    for name in names:
        if name in gm.LOGS:
            print("跳過 %s：log 只能由存檔接上去" % name)
            continue
        if not gm.exists(name):
            print("找不到 %s" % name)
            return 2
        old = gm.read(name)
        new, n = gm.split_long_lines(old)
        mixed = gm.newline_mixed(name)  # ★L878：CRLF／LF 混用 → 寫回時統一成多數那種
        if not n and not mixed:
            continue
        assert re.sub(r"\s", "", new) == re.sub(r"\s", "", old), name  # 只動換行／空白行，字一個都沒變
        n += mixed
        total += n
        print("%s：%d 處%s%s" % (name, n, "（含換行混用→統一）" if mixed else "", "（已寫回）" if write else ""))
        if write:
            gm.write(name, new)
    print("共 %d 處%s" % (total, "" if write or not total else "；加 --write 寫回"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
