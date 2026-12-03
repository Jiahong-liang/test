# 2026/12/02 3/4 單獨產：參考＝turnaround_v3 的 3/4（threeq_ref_v3.jpg）＋master_v2＋髮型單張
import re
from pathlib import Path
for k in ["A1", "B1", "B2", "C4", "D1", "D2", "D5"]:
    hs = re.search(r"Hairstyle: (.*?) seen from the side\.", Path(f"profile_{k}.txt").read_text(), re.S).group(1)
    if k == "A1": hs = "a short chin-length French bob ending at the jawline, soft and slightly messy, with soft wispy see-through bangs resting at the brow line, exactly as in the third image,"
    Path(f"threeq_{k}.txt").write_text(f"""The first image is a three-quarter view of this woman: copy her face exactly as it looks from that angle — the deep-set eyes with relaxed lids and long downward lashes, the brows set close to the eyes, the high nasal root and straight nose, the lips, the clean jaw tapering to a narrow, well-defined chin. The second image is her master front photo, for identity: the same face, dark grey-blue eyes, brows, nose, lips and skin. The third image shows the hairstyle to use.

A single photo: three-quarter view, head turned about 45 degrees so her face points toward the right side of the image, eyes looking toward the camera, head and shoulders, same seamless pale-grey studio backdrop, cool soft light, plain black crew-neck top, the same calm, cool, quietly languid expression with relaxed brows, mouth closed. Hairstyle: {hs} seen from this angle. She is an adult woman of about twenty.

Photorealistic editorial photography, 85mm, real skin texture. Square 1:1. No text.

Avoid: a different person, half-closed or sleepy eyes, a more mature or bonier face, a narrower or longer face, a longer or pointier chin, frowning or knitted brows, squinting, a younger face, bigger rounder eyes, a visible double-eyelid crease, curled lashes, AI-looking face, plastic skin, makeup, moles or dark spots on the face, text.
""")
print("ok")
