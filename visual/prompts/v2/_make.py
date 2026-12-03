import re, pathlib
P=pathlib.Path(__file__).parent.parent
NEW_ID=("identical face shape and bone structure; the same long eyes with flat, level outer corners and very thin inner-fold eyelids, relaxed lids and long straight lashes angled slightly downward; "
 "the same deep-set eye area with a soft, cool shadow under the brow bone; the same dark grey-blue irises; the same straight black natural brows of medium thickness set fairly close to the eyes; "
 "the same high narrow nose with a high nasal root; the same small closed mouth with full lower lip; the same small oval face with a clean jaw tapering to a narrow, well-defined chin; the same very fair skin, jet-black hair.")
for k in 'A1 B1 B2 C4 D1 D2 D5'.split():
    a=(P/f'angles_{k}.txt').read_text()
    a=re.sub(r"identical face shape and bone structure, the same heavy, languid.*?jet-black hair\.",NEW_ID,a,flags=re.S)
    a=a.replace("The third image shows her from other angles","The third image shows her from other angles (front, three-quarter, profile, back)")
    a=re.sub(r"Exactly one tiny pale-brown mole[^\n]*?no other moles\.?( or freckles\.)?","No moles, freckles or dark spots on the face.",a)
    a=a.replace("bigger rounder eyes, double-eyelid crease,","bigger rounder eyes, a visible double-eyelid crease, curled lashes, sleepy eyes, thick block brows, a younger face,")
    assert 'heavy, languid' not in a and 'mole on' not in a, k
    (P/'v2'/f'angles_{k}.txt').write_text(a)
    p=(P/f'profile_{k}.txt').read_text()
    p=p.replace("the heavy-lidded eye","the relaxed eye with long downward lashes under a defined brow bone")
    p=p.replace("The second image is her master front photo, for identity.","The second image is her master front photo, for identity: the same deep-set eyes, lashes, brows, lips and skin.")
    p=p.replace("weak or receding chin,","weak or receding chin, protruding lips, curled lashes,")
    if 'moles' not in p: p=p.replace("makeup, text.","makeup, moles or dark spots on the face, text.")
    (P/'v2'/f'profile_{k}.txt').write_text(p)
print('ok')
