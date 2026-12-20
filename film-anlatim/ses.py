# python ses3.py FT3 -> s*.mp3 + kelime zamanları, sinematik müzik + efektler -> mix.wav, zaman.js
import asyncio, json, os, ssl, subprocess, sys, wave
import numpy as np, edge_tts, edge_tts.communicate as c
_ca = os.path.expanduser("~/.ccr/ca-bundle.crt")
if os.path.exists(_ca): c._SSL_CTX = c.SSL_CTX = ssl.create_default_context(cafile=_ca)
d = sys.argv[1]; M = json.load(open(f"{d}/metin.json")); SR = 44100; rng = np.random.default_rng(7)
async def tts(t, o):
    cm = edge_tts.Communicate(t, M.get("ses", "tr-TR-AhmetNeural"), rate=M.get("hiz", "+0%"), pitch="-10Hz", boundary="WordBoundary"); ws = []; au = b""
    async for ch in cm.stream():
        if ch["type"] == "audio": au += ch["data"]
        elif ch["type"] == "WordBoundary": ws.append([ch["text"], ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7])
    open(o, "wb").write(au); json.dump(ws, open(o + ".json", "w"), ensure_ascii=False)
def oku(i, t):
    mp3 = f"{d}/s{i}.mp3"
    if not os.path.exists(mp3 + ".json") or os.path.getsize(mp3) == 0: asyncio.run(tts(t, mp3))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mp3, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float64) / 32768; ws = json.load(open(mp3 + ".json"))
    bas = max(0, ws[0][1] - .05); son = ws[-1][2] + .15  # baş/son sessizliği kes
    return a[int(bas * SR):int(son * SR)], [[w, a0 - bas, b0 - bas] for w, a0, b0 in ws]
t = 0.5; lines = []; parts = []
for i, l in enumerate(M["satirlar"]):
    a, ws = oku(i, l["txt"]); L = len(a) / SR
    lines.append(dict(a=round(t, 3), b=round(t + L, 3), txt=l["txt"], w=[[w, round(t + x, 3), round(t + y, 3)] for w, x, y in ws], bas=l["bas"], fx=l.get("fx"), sars=l.get("sars", 0), hook=l.get("hook", 0), cta=l.get("cta", 0), n=len(l["img"])))
    parts.append((t, a)); t += L + (0.9 if l.get("sars") or l.get("hook") else 0.55)
DUR = round(t + 1.5, 2); n = int(DUR * SR); tt = np.arange(n) / SR; mus = np.zeros(n); sfx = np.zeros(n); voc = np.zeros(n)
for t0, a in parts: i = int(t0 * SR); voc[i:i + len(a)] += a[:n - i]
mid = lambda m: 440 * 2 ** ((m - 69) / 12)
def ton(f, x, h=(1, .5, .25)): return sum(g * np.sin(2 * np.pi * f * (k + 1) * x) for k, g in enumerate(h))
# 1) derin drone (D) + yavaş nefes alan tını
mus += .05 * np.sin(2 * np.pi * mid(38) * tt) * (0.7 + .3 * np.sin(2 * np.pi * .07 * tt)) + .03 * np.sin(2 * np.pi * mid(45) * tt)
# 2) yaylı akorları: satırın duygusuna göre (romantik majör, felaket minör)
ROM = [(62, 66, 69), (59, 62, 66), (55, 59, 62), (57, 61, 64)]; KAR = [(62, 65, 69), (58, 62, 65), (60, 64, 67), (57, 61, 64)]
for li, l in enumerate(lines):
    t0 = l["a"] - .3; t1 = lines[li + 1]["a"] - .3 if li + 1 < len(lines) else DUR; ak = (KAR if li >= 6 and li <= 10 else ROM)[li % 4]
    s0, s1 = int(t0 * SR), min(n, int((t1 + .8) * SR)); x = np.arange(s1 - s0) / SR; L = len(x) / SR
    env = np.minimum(1, x / .8) * np.minimum(1, (L - x) / .8) * (1 + .15 * np.sin(2 * np.pi * 5 * x))  # vibrato benzeri
    for m in ak: mus[s0:s1] += .022 * env * ton(mid(m), x, (1, .35, .2, .1))
    # 3) kalp atışı gerilim bölümünde
    if 6 <= li <= 9:
        for k in np.arange(t0, t1, .85):
            for dd in (0, .22):
                s = int((k + dd) * SR); x2 = np.arange(int(.25 * SR)) / SR
                if s + len(x2) < n: mus[s:s + len(x2)] += .25 * np.sin(2 * np.pi * 55 * x2) * np.exp(-x2 * 18)
    # 4) çarpma / batış: büyük vuruş + gürültü patlaması
    if l["sars"] or l["hook"]:
        s = int((l["a"] - .05) * SR); x2 = np.arange(int(2.5 * SR)) / SR; L2 = min(len(x2), n - s)
        boom = (.6 * np.sin(2 * np.pi * (45 * np.exp(-x2 * 1.5)) * x2) + .25 * rng.standard_normal(len(x2)) * np.exp(-x2 * 6)) * np.exp(-x2 * 1.6)
        sfx[s:s + L2] += boom[:L2]
    # 5) her görsel geçişinde "whoosh"
    for j in range(l["n"]):
        tc = l["a"] + (l["b"] - l["a"]) * j / l["n"] - .25; s = int(tc * SR); x2 = np.arange(int(.6 * SR)) / SR
        if 0 <= s and s + len(x2) < n:
            no = rng.standard_normal(len(x2)); no = np.convolve(no, np.ones(30) / 30, "same"); sfx[s:s + len(x2)] += .35 * no * np.sin(np.pi * x2 / .6) ** 2
# 6) okyanus sesi (dalga gibi kabaran filtreli gürültü)
oc = np.convolve(rng.standard_normal(n), np.ones(200) / 200, "same"); mus += .5 * oc * (.5 + .5 * np.sin(2 * np.pi * .12 * tt)) ** 2
# ses varken müziği kıs (ducking)
env = np.convolve(np.abs(voc), np.ones(4410) / 4410, "same"); duck = 1 - .45 * np.clip(env * 25, 0, 1)
out = voc * 1.0 + mus * duck * 1.3 + sfx * .8; out = out / max(1, np.abs(out).max() / .95)
w = wave.open(f"{d}/mix.wav", "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes()); w.close()
V = dict(M["V"]); V["img"] = [f"{d}/img/{k}.jpg" for k in range(sum(l["n"] for l in lines))]
open(f"{d}/zaman.js", "w").write("window.Z=" + json.dumps(dict(dur=DUR, lines=lines), ensure_ascii=False) + ";window.V=" + json.dumps(V, ensure_ascii=False) + ";")
print(d, DUR)
