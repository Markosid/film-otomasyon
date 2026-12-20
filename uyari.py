"""Sorun olursa GitHub'da 'issue' açar (hesap sahibine e-posta + GitHub uygulamasında bildirim gider).
python3 uyari.py bilmece/takvim.json "Bilmece" 11,14,17,20,22   (GH_TOKEN, GITHUB_REPOSITORY ortamdan)"""
import datetime as dt, json, os, subprocess, sys
TR = dt.timezone(dt.timedelta(hours=3))
yol, ad, saatler = sys.argv[1], sys.argv[2], [int(s) for s in sys.argv[3].split(",")]
t = json.load(open(yol)); simdi = dt.datetime.now(TR); bugun = simdi.date().isoformat()
sabah = simdi.replace(hour=6, minute=0).isoformat(timespec="minutes")
yapilan = sum(1 for k in t if k.get("paylasildi") and k.get("paylasim_zamani", "") >= sabah)
kalan = [k for k in t if not k.get("paylasildi")]
gun = len({k["tarih"] for k in kalan if k["tarih"] > bugun})
sorunlar = []
gecik = [s for s in saatler[yapilan:] if simdi.hour >= s + 2]
if kalan and gecik:
    sorunlar.append((f"⚠️ {ad}: paylaşım gecikti", f"Bugün {yapilan} paylaşım yapıldı, {gecik[0]}:00 paylaşımı 2 saattir bekliyor. GitHub zamanlayıcısı çalışmamış olabilir; Claude'a haber ver."))
if len(kalan) < 3 * len(saatler):
    sorunlar.append((f"📦 {ad}: stok azaldı", f"Sadece {len(kalan)} paylaşımlık video kaldı (yaklaşık {gun} gün). Claude'dan yenilerini iste."))
repo = os.environ["GITHUB_REPOSITORY"]
acik = json.loads(subprocess.run(["gh", "api", f"repos/{repo}/issues?state=open&per_page=50"], capture_output=True, text=True).stdout or "[]")
for baslik, metin in sorunlar:
    print(baslik)
    if any(i["title"] == baslik for i in acik): continue
    subprocess.run(["gh", "api", "-X", "POST", f"repos/{repo}/issues", "-f", f"title={baslik}", "-f", f"body={metin}\n\n(Otomatik uyarı, {simdi:%d.%m %H:%M}. Sorun çözülünce bu kaydı kapatabilirsin.)"])
