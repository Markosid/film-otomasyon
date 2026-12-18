import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from bilmeceler import BILMECELER as B
no, tema = int(sys.argv[1]), sys.argv[2]; d = f'IS{no}'; os.makedirs(d, exist_ok=True)
b = B[no - 1]
KANCA = ["Bunu bilen çok az!", "Dikkat, bu soruda bir tuzak var.", "Bunu ilk seferde bilen dahidir."]
sat = [["kanca", KANCA[no % 3]]] + [[f"s{i+1}", s[0]] for i, s in enumerate(b["s"])] + \
      [["soru", b["soru"][0] + " Beş saniyen var. Cevabını yoruma yaz."], ["cevap", b["cevap"][0]], ["son", b["son"][0]]]
MUZ = {"boya": {"bpm": 108, "gam": [72, 74, 76, 79, 81], "gam2": [72, 76, 79, 84, 88], "dec": 5, "ses": .04},
       "tebesir": {"bpm": 96, "gam": [69, 72, 74, 76, 79], "gam2": [69, 72, 76, 81, 84], "dec": 3.5, "ses": .04},
       "neon": {"bpm": 120, "gam": [69, 71, 72, 76, 79], "gam2": [69, 72, 76, 81, 84], "dec": 6, "ses": .045, "oktav": 0}}[tema]
json.dump({"hiz": "+8%", "muzik": dict(MUZ, tohum=no), "satirlar": sat}, open(f"{d}/metin.json", "w"), ensure_ascii=False)
open(f"{d}/veri.js", "w").write("window.V=" + json.dumps(dict(tema=tema, no=no + 3, img=[f"img/{no}_{i}.jpg" for i in range(len(b["s"]))] + [f"img/{no}_c.jpg"] if os.path.exists(f"img/{no}_c.jpg") else None, baslik=b["baslik"], s=b["s"], soru=b["soru"], cevap=b["cevap"], son=b["son"]), ensure_ascii=False) + ";")
print(d)
