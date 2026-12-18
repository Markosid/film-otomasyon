"""python ses.py <klasor>  -> klasor/zaman.js + klasor/mix.wav  (satirlar: klasor/metin.json)"""
import asyncio, json, os, ssl, subprocess, sys, wave
import numpy as np, edge_tts, edge_tts.communicate as c
_ca = os.path.expanduser("~/.ccr/ca-bundle.crt")
if os.path.exists(_ca): c._SSL_CTX = c.SSL_CTX = ssl.create_default_context(cafile=_ca)
d = sys.argv[1]; M = json.load(open(f"{d}/metin.json")); SR = 44100
async def tts(t, o): await edge_tts.Communicate(t, "tr-TR-AhmetNeural", rate=M.get("hiz", "+6%"), pitch="-6Hz").save(o)
def oku(i, t):
    mp3 = f"{d}/s{i}.mp3"
    if not os.path.exists(mp3): asyncio.run(tts(t, mp3))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mp3, "-af",
        "silenceremove=start_periods=1:start_threshold=-45dB:stop_periods=-1:stop_duration=0.28:stop_threshold=-45dB",
        "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float64) / 32768
t = 0.5; lines = []; parts = []; say = None
for i, (k, txt) in enumerate(M["satirlar"]):
    a = oku(i, txt); L = len(a) / SR
    lines.append(dict(k=k, a=round(t, 3), b=round(t + L, 3), txt=txt)); parts.append((t, a)); t += L + 0.3
    if k == "soru": say = round(t, 3); t += 5.0
DUR = round(t + 0.9, 2); n = int(DUR * SR); out = np.zeros(n)
def koy(t0, x, g=1.0):
    i = int(t0 * SR); x = x[:max(0, n - i)]; out[i:i + len(x)] += g * x
def nota(f, t0, L, amp, dec=3.0, harm=(1, .35, .12)):
    tt = np.arange(int(L * SR)) / SR; env = np.minimum(1, tt / .008) * np.exp(-tt * dec)
    koy(t0, amp * env * sum(h * np.sin(2 * np.pi * f * (j + 1) * tt) for j, h in enumerate(harm)))
mid = lambda m: 440 * 2 ** ((m - 69) / 12)
mz = M["muzik"]; beat = 60 / mz["bpm"]; r = np.random.RandomState(mz.get("tohum", 1)); k = 0; tb = 0.0
cev = next(l["a"] for l in lines if l["k"] == "cevap")
while tb < DUR - 1:
    sus = say <= tb < cev                     # geri sayimda muzik susar
    if not sus:
        gam = mz["gam2"] if tb >= cev else mz["gam"]
        if k % mz.get("bas_her", 4) == 0: nota(mid(gam[0] - 12), tb, 2.2, .05, 1.6, (1, .2))
        if r.rand() < mz.get("yogun", .8): nota(mid(gam[r.randint(len(gam))] + mz.get("oktav", 12)), tb, 1.6, mz.get("ses", .045), mz.get("dec", 3.0))
    tb += beat * (1 if k % 2 == 0 else mz.get("salin", 1)); k += 1
for j in range(5):                              # tik tak
    tt = np.arange(int(.06 * SR)) / SR
    koy(say + j, .22 * np.exp(-tt * 70) * np.sin(2 * np.pi * (1200 if j % 2 == 0 else 900) * tt))
for j, m in enumerate((72, 76, 79, 84)): nota(mid(m), cev - .12 + j * .07, 1.4, .09, 2.5)   # cevap zili
for t0, a in parts: koy(t0, a, 1.0)
out = np.clip(out, -1, 1)
w = wave.open(f"{d}/mix.wav", "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes()); w.close()
open(f"{d}/zaman.js", "w").write("window.Z=" + json.dumps(dict(dur=DUR, say=say, lines=lines), ensure_ascii=False) + ";")
print(d, DUR, say, [(l["k"], l["a"], l["b"]) for l in lines])
