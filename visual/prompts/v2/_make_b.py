# 2026/12/02 v3b：瀏海取「現在」與「原設定」中間（少一點、透一點額頭、停在眉毛）＋眉毛別壓低皺起＋臉別變窄
import re
from pathlib import Path
OLD = ["light wispy see-through bangs that just touch the brows", "wispy see-through bangs that just graze the brows"]
NEW = "soft wispy see-through bangs, a little lighter than a full fringe so some forehead shows through, the ends resting at the brow line"
KEEP = ("eyes, relaxed lids", "eyes, the same calm relaxed brows at the same height (not lowered or knitted), relaxed lids")
AV = ("Avoid: ", "Avoid: frowning or knitted brows, dense heavy bangs, bangs falling into the eyes, a narrower or longer face or chin, ")
for f in ["hair_test_bob", "hair_longwispy", "hair_bunwispy", "hair_frenchbunwispy", "hair_claw"]:
    t = Path(f"{f}_edit.txt").read_text()
    for o in OLD: t = t.replace(o, NEW)
    assert NEW in t, f
    t = t.replace(*KEEP, 1).replace(*AV, 1)
    if f == "hair_test_bob": t = t.replace("a jaw-length French bob", "a jaw-length French bob ending right at the jawline (not longer)")
    if f == "hair_longwispy": t = t.replace(NEW, NEW + " (not parted, not curtain bangs)")
    Path(f"{f}_v3b.txt").write_text(t)
d = Path("hair_bunwispy_v3b.txt").read_text().replace(
    "gather it into an elegant low bun at the nape",
    "gather it into a soft, slightly messy bun high at the crown, sitting a little toward the back of the head, effortless and undone, with a few flyaways on top and a few fine loose strands in front of the ears")
Path("hair_highbunwispy_v3b.txt").write_text(d)
print("ok")
