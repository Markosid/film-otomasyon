# python gorseller.py NO TEMA  -> img/NO_0.jpg (s1), NO_1.jpg (s2), NO_c.jpg (cevap)
import sys, os, subprocess, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from bilmeceler import BILMECELER as B
from istem import I
STIL = {"boya": "cute children's crayon drawing on cream paper, wax crayon texture, simple colorful shapes, hand-drawn, ",
        "tebesir": "colorful chalk drawing on a dark green school chalkboard, dusty chalk strokes, hand-drawn, ",
        "neon": "glowing neon line art on a dark night background, vibrant pink cyan yellow neon tubes, synthwave, "}
SON = " Square composition, centered subject, no text, no letters, no words."
no, tema = int(sys.argv[1]), sys.argv[2]; b = B[no - 1]; d = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(d, "img"), exist_ok=True)
if no in I: isler = [(f"img/{no}_{i}.jpg", t) for i, t in enumerate(I[no][:-1])] + [(f"img/{no}_c.jpg", I[no][-1])]
else: isler = [(f"img/{no}_{i}.jpg", "illustrating this Turkish riddle scene (translate meaning): " + s[0]) for i, s in enumerate(b["s"])] + [(f"img/{no}_c.jpg", "The answer is: " + b["cevap"][1] + ". " + b["cevap"][0])]
for out, txt in isler:
    if os.path.exists(os.path.join(d, out)): continue
    subprocess.run(["python3", "-u", os.path.join(d, "pol.py"), os.path.join(d, out), STIL[tema] + txt + SON])
    time.sleep(46)
