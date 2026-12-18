# python pol.py out.jpg "prompt"   (Pollinations, ücretsiz: 45 sn'de 1 görsel)
import sys, time, urllib.request, urllib.parse, os
out, p = sys.argv[1], sys.argv[2]
en, boy = (sys.argv[3], sys.argv[4]) if len(sys.argv) > 4 else ("1024", "1024")
if os.path.exists(out) and os.path.getsize(out) > 5000: sys.exit()
u = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(p) + "?width=" + en + "&height=" + boy + "&nologo=true&seed=" + str(abs(hash(p)) % 99999)
for i in range(6):
    try:
        d = urllib.request.urlopen(u, timeout=150).read()
        if d[:2] == b'\xff\xd8' or d[:4] == b'\x89PNG': open(out, "wb").write(d); print("ok", out); sys.exit()
    except Exception as e: print("bekle", str(e)[:80])
    time.sleep(47)
