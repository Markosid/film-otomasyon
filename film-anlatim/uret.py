# python3 uret.py <film>  -> filmler/<film>/img (eksik görselleri üretir), ses, video: ../cikti/<film>.mp4
import json, os, shutil, subprocess, sys, time
f = sys.argv[1]; d = f"filmler/{f}"; M = json.load(open(f"{d}/metin.json")); os.makedirs(f"{d}/img", exist_ok=True)
S = "Epic cinematic film still, dramatic lighting, rich color grading, highly detailed digital painting, vertical 9:16 composition, no text, no letters, no watermark. "
istem = [p for l in M["satirlar"] for p in l["img"]]
for k, p in enumerate(istem):
    o = f"{d}/img/{k}.jpg"
    if os.path.exists(o): continue
    subprocess.run(["python3", "-u", "pol.py", o, S + p, "1080", "1920"], timeout=400); time.sleep(46)
for k in range(len(istem)):  # üretilemeyen görsel yerine bir öncekini kullan
    o = f"{d}/img/{k}.jpg"
    if not os.path.exists(o):
        yedek = next((f"{d}/img/{j}.jpg" for j in list(range(k - 1, -1, -1)) + list(range(k + 1, len(istem))) if os.path.exists(f"{d}/img/{j}.jpg")), None)
        if yedek: shutil.copy(yedek, o)
subprocess.run(["python3", "ses.py", d], check=True)
os.makedirs("../cikti", exist_ok=True)
subprocess.run(["node", "render.mjs", d, f"../cikti/{f}.mp4"], check=True)
