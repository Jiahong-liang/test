#!/usr/bin/env python3
"""經典場閱讀版：從正式檔抓定稿全文，排成好讀的 doc/_discuss/經典場閱讀版.md。

用法：python3 -X utf8 -I doc/classics.py
正式全文只在 SCENES 寫的檔案裡；閱讀版只給玩家看，不要直接改（重跑會蓋掉）。新定稿一場就在 SCENES 加一行。
"""
import os
import re

DOC = os.path.dirname(os.path.abspath(__file__))
# (標題, 檔案, 全文開頭, 全文結尾)
SCENES = [
    ("戰前吵架｜1998/5/1 深夜，訣別前一場（L1767）", "cold/03_y6_postwar.md", "十點多，口袋裡的加隆燙了起來。", "我把門關上，關得很輕。"),
    ("堤道口訣別｜1998/5/2，Idalie（L1767）", "cold/03_y6_postwar.md", "門關上以後，隔壁的華爾滋只剩下拍子。", "「Eli，」她說，「我走出來了。」"),
    ("石屋｜1998/5/2，接堤道口（L1767）", "cold/03_y6_postwar.md", "她把門鎖上。從門口到桌邊", "她握住那把舊鑰匙，轉了一圈。"),
    ("禁林之夜｜1998/5/2 黎明前，接石屋（L1767）", "cold/03_y6_postwar.md", "── Ellery／海的聲音斷了。", "然後她又抬起頭，去看 Hagrid 後面。"),
    # 天亮的空地、密室不放：玩家說玩到才看（L1767）
    ("重逢｜1999/6/25（L1736）", "cold/03_y6_postwar.md", "六點過後，辦公室的燈關了一半。", "她補的那一撇還很清楚。／Idalie Aliénor de"),
    ("燒信｜1999/12/6，大坦承前一晚（L1741）", "cold/ida_postwar_year_samples.md", "他說禮拜二要裝書架", "第六本書還放在地毯上。"),
    ("大坦承｜1999/12/7（L1773）", "cold/ida_postwar_year_samples.md", "我要先講書架，因為我刷了三個小時", "她就這樣走下去了。"),
    ("大坦承隔天｜1999/12/8，Idalie（L1761）", "cold/ida_postwar_year_samples.md", "他唸得很小聲，她要看他的嘴巴", "後來他翻過來，兩隻腳貼到她小腿上。"),
    ("剪頭髮｜1999/12/13，Idalie（L1774）", "cold/ida_postwar_year_samples.md", "禮拜天下午他從劍橋回來，大衣還沒脫就說", "在後面補上「頭髮」，寫得很大。"),
    ("那天晚上以後｜2000/1/25（L1238、C1247）", "cold/adult_intimacy_samples.md", "我到的時候，外面的雨已經變成冰冷的細雨", "她心跳得很快。\n\n慢慢地，慢下來了。"),
    ("念信那晚｜2000/6/17（L1756）", "cold/ida_postwar_year_samples.md", "考完第二天，我正式搬進 Ida 那間套房", "她那天晚上沒有提，到現在也沒有。"),
    ("襪子｜2000/6/18（L2122）", "cold/ida_postwar_year_samples.md", "吃完飯，我在拆最後一箱", "我看過，右邊是空的。"),
    ("拉開書架｜2000/6/19（L1762）", "cold/ida_postwar_year_samples.md", "Ida 三點多回來的時候，門是開著的", "「還沒有。」她說。\n\n「喔。」我說。"),
    ("有。｜2000/6/22（L1868）", "cold/ida_postwar_year_samples.md", "昨天是音樂節，樓下有人打鼓", "我昨天寫了五張，琴蓋上是四張。"),
    ("我討厭你問。｜2000/6/25（L2119、L2122）", "cold/ida_postwar_year_samples.md", "很熱，窗戶開著。燈關了一陣子", "後來喇叭都停了，我們還沒有停。"),
    ("二比一｜2000/6/26（L2122）", "cold/ida_postwar_year_samples.md", "我下去買麵包，樓下的老先生", "「……恭喜。」我說。"),
]


def scene(path, head, tail):
    with open(os.path.join(DOC, path), encoding="utf8") as f:
        text = f.read()
    if text.count(head) != 1:
        raise SystemExit(f"{path}：開頭「{head}」找到 {text.count(head)} 次，要剛好 1 次")
    i = text.index(head)
    body = text[i:text.index(tail, i) + len(tail)]
    body = body.replace("\n｜（全文續）", "／").replace("〔第二回〕", "（大空白）")
    if "／" in body:
        body = "\n\n".join(p.strip() for p in body.split("／"))
    body = re.sub(r"（空一[大小]段[^）]*）|（[大小]空白）", "　", body)
    return re.sub(r"\n{3,}", "\n\n", body)


out = ["# 經典場閱讀版", ""]
for title, *src in SCENES:
    name = re.split(r"，|（L", title)[0]  # 閱讀版只留場名和日期，說明和 L 號留在 SCENES
    out += ["## " + name, "", scene(*src), "", "---", ""]
with open(os.path.join(DOC, "_discuss", "經典場閱讀版.md"), "w", encoding="utf8") as f:
    f.write("\n".join(out))
print("寫好", len(SCENES), "場")
