"""Takvimdeki sıradaki videoyu Instagram Reels olarak paylaşır.

GitHub Actions günde 3 kez çalıştırır (12:00, 18:00, 21:00 TR). Her çalışmada bugünün
takviminden henüz paylaşılmamış İLK videoyu paylaşır ve takvime "paylasildi": true yazar.

Gerekli gizli değişkenler (GitHub > Settings > Secrets > Actions):
  IG_TOKEN  : Instagram API (Instagram Login) uzun ömürlü erişim anahtarı
Video o anda üretilir (tek_video.py), GitHub'da "videolar" sürümüne yüklenir ve Instagram
oradan çeker. GITHUB_TOKEN ve GITHUB_REPOSITORY Actions tarafından otomatik verilir.
"""
import datetime as dt, json, os, subprocess, sys, time, urllib.parse, urllib.request
from pathlib import Path

API = "https://graph.instagram.com/v21.0"
KIMLIK = "me"
IG_USER_ID = os.environ.get("IG_USER_ID") or "17841416898516422"  # boşsa eskisinema.arsivi
TOKEN = os.environ.get("IG_TOKEN", "")
TR = dt.timezone(dt.timedelta(hours=3))


def api_sec():
    """Token Instagram girişinden mi, Facebook (sistem kullanıcısı) girişinden mi? İkisini de dener."""
    global API, KIMLIK
    for taban, kimlik in (("https://graph.instagram.com/v21.0", "me"),
                          ("https://graph.facebook.com/v21.0", IG_USER_ID)):
        url = f"{taban}/{kimlik}?" + urllib.parse.urlencode({"fields": "id,username", "access_token": TOKEN})
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                bilgi = json.load(r)
            API, KIMLIK = taban, bilgi.get("id", kimlik)
            print(f"Instagram hesabı: {bilgi.get('username')} ({taban})", flush=True)
            return
        except urllib.error.HTTPError as e:
            try:
                hata = json.load(e).get("error", {})
                print(f"{taban}: {hata.get('code')}/{hata.get('error_subcode')} {hata.get('message')}", flush=True)
            except Exception:
                print(f"{taban}: HTTP {e.code}", flush=True)
            continue
    sys.exit("Token geçersiz: Instagram'a bağlanılamadı (IG_TOKEN'ı kontrol et).")


def istek(yol, veri=None, yontem="GET"):
    veri = dict(veri or {}, access_token=TOKEN)
    url = f"{API}/{yol}"
    if yontem == "GET":
        req = urllib.request.Request(url + "?" + urllib.parse.urlencode(veri))
    else:
        req = urllib.request.Request(url, data=urllib.parse.urlencode(veri).encode(), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Instagram hatası {e.code}: {e.read().decode()[:500]}")


def kap_dogrudan(dosya, veri):
    """Videoyu Instagram'a doğrudan (resumable) yükler; URL'den çekme sorunlarını aşar."""
    cevap = istek(f"{KIMLIK}/media", dict(veri, upload_type="resumable"), "POST")
    kap = cevap["id"]
    uri = cevap.get("uri") or f"https://rupload.facebook.com/ig-api-upload/v21.0/{kap}"
    icerik = Path(dosya).read_bytes()
    req = urllib.request.Request(uri, data=icerik, method="POST", headers={
        "Authorization": f"OAuth {TOKEN}", "offset": "0", "file_size": str(len(icerik))})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            print("Doğrudan yüklendi:", r.read().decode()[:200], flush=True)
    except urllib.error.HTTPError as e:
        sys.exit(f"Doğrudan yükleme hatası {e.code}: {e.read().decode()[:500]}")
    return kap


def paylas(video_url, aciklama, deneme=4, dosya=None):
    for n in range(1, deneme + 1):  # Instagram videoyu bazen çekemiyor (ör. 2207077); birkaç kez dene
        veri = {"media_type": "REELS", "caption": aciklama, "share_to_feed": "true"}
        kap = None
        if dosya and n % 2 == 0:  # önce URL'den, olmazsa doğrudan yükle
            try:
                kap = kap_dogrudan(dosya, veri)
            except SystemExit as e:
                print(f"Deneme {n}: {e}", flush=True)
        if kap is None:
            kap = istek(f"{KIMLIK}/media", dict(veri, video_url=video_url), "POST")["id"]
        for _ in range(60):  # Instagram videoyu işlerken bekle (en fazla ~10 dk)
            durum = istek(kap, {"fields": "status_code,status"})
            if durum.get("status_code") in ("FINISHED", "ERROR"):
                break
            time.sleep(10)
        if durum.get("status_code") == "FINISHED":
            return istek(f"{KIMLIK}/media_publish", {"creation_id": kap}, "POST")["id"]
        print(f"Deneme {n}: video işlenemedi: {durum}", flush=True)
        time.sleep(60)
    sys.exit("Video Instagram tarafından işlenemedi")


def hesaplari_listele():
    """Token'ın erişebildiği Instagram hesaplarını ve kimliklerini yazar (yeni hesap eklerken)."""
    def al(yol, **alan):
        url = f"https://graph.facebook.com/v21.0/{yol}?" + urllib.parse.urlencode(dict(alan, access_token=TOKEN))
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.load(r).get("data", [])
        except urllib.error.HTTPError as e:
            print(f"{yol} okunamadı: {e.code} {e.read().decode()[:200]}", flush=True)
        except Exception as e:
            print(f"{yol} okunamadı:", e, flush=True)
        return []
    for s in al("me/accounts", fields="name,instagram_business_account{id,username}"):
        ig = s.get("instagram_business_account") or {}
        print(f"Sayfa: {s.get('name')} -> Instagram: {ig.get('username')} kimlik={ig.get('id')}", flush=True)
    for b in al("me/businesses", fields="id,name"):
        for kenar in ("owned_instagram_accounts", "instagram_accounts"):
            for ig in al(f"{b['id']}/{kenar}", fields="id,username"):
                print(f"Portföy {b.get('name')} ({kenar}): {ig.get('username')} kimlik={ig.get('id')}", flush=True)


def hikaye_uret(dosya, yazi="YENİ PART PROFİLDE"):
    """Reels videosunun ilk 15 sn'si + bilgi bandı (hikâye için)."""
    from highlight import FONT
    hedef = dosya.with_name(dosya.stem + "_hikaye.mp4")
    vf = (f"drawtext=fontfile={FONT}:text='{yazi}':fontsize=70:fontcolor=white:box=1:"
          "boxcolor=red@0.85:boxborderw=24:x=(w-tw)/2:y=170")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(dosya), "-t", "15", "-vf", vf,
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-c:a", "aac", "-b:a", "128k",
                    "-movflags", "+faststart", str(hedef)], check=True)
    return hedef


def hikaye_paylas(video_url):
    kap = istek(f"{KIMLIK}/media", {"media_type": "STORIES", "video_url": video_url}, "POST")["id"]
    for _ in range(40):
        durum = istek(kap, {"fields": "status_code,status"})
        if durum.get("status_code") == "FINISHED":
            return istek(f"{KIMLIK}/media_publish", {"creation_id": kap}, "POST")["id"]
        if durum.get("status_code") == "ERROR":
            sys.exit(f"Hikâye işlenemedi: {durum}")
        time.sleep(10)
    sys.exit("Hikâye zamanında işlenmedi")


def yukle(dosya):
    """Videoyu GitHub'daki 'videolar' sürümüne yükler, herkese açık adresini döner."""
    repo = os.environ["GITHUB_REPOSITORY"]
    if subprocess.run(["gh", "release", "view", "videolar"], capture_output=True).returncode:
        subprocess.run(["gh", "release", "create", "videolar", "--title", "Videolar",
                        "--notes", "Paylaşım için otomatik yüklenen videolar"], check=True)
    subprocess.run(["gh", "release", "upload", "videolar", str(dosya), "--clobber"], check=True)
    return f"https://github.com/{repo}/releases/download/videolar/{urllib.parse.quote(dosya.name)}"


SAATLER = [int(x) for x in os.environ.get("SAATLER", "12,18,21").split(",")]  # TR saatiyle günün paylaşımları


def siradaki(takvim, simdi=None):
    """Şu an paylaşılması gereken video (yoksa None). Takvim bir KUYRUK gibi çalışır:
    kaçan paylaşım kaybolmaz, sıradaki ilk boş saatte çıkar. Günde en fazla len(SAATLER) paylaşım,
    iki paylaşım arası en az 40 dk (geciken çalışmalar art arda yığmasın)."""
    simdi = simdi or dt.datetime.now(TR)
    elle = os.environ.get("TARIH")
    bugun = elle or simdi.date().isoformat()
    if elle:
        bekleyen = [i for i, k in enumerate(takvim) if k["tarih"] == bugun and not k["paylasildi"]]
        return bekleyen[0] if bekleyen else None
    bekleyen = [i for i, k in enumerate(takvim) if not k["paylasildi"]]  # saf kuyruk: tarih sadece sıralama içindir
    if not bekleyen:
        return None
    sabah = simdi.replace(hour=6, minute=0, second=0, microsecond=0).isoformat(timespec="minutes")
    zamanlar = sorted(k.get("paylasim_zamani", "") for k in takvim if k["paylasildi"] and k.get("paylasim_zamani", "") >= sabah)
    if len(zamanlar) >= len(SAATLER) or simdi.hour < SAATLER[len(zamanlar)]:
        return None
    if zamanlar and simdi - dt.datetime.fromisoformat(zamanlar[-1]) < dt.timedelta(minutes=40):
        return None
    return bekleyen[0]


def bekleme(takvim):
    """Bugünkü sıradaki paylaşıma kaç saniye var? Bugün başka paylaşım yoksa -1."""
    simdi = dt.datetime.now(TR)
    for dk in range(0, 24 * 60, 5):
        t = simdi + dt.timedelta(minutes=dk)
        if t.date() != simdi.date():
            break
        if siradaki(takvim, t) is not None:
            return dk * 60
    return -1


def main():
    takvim_yolu = Path(sys.argv[1] if len(sys.argv) > 1 else "takvim.json")
    takvim = json.loads(takvim_yolu.read_text(encoding="utf-8"))
    i = siradaki(takvim)
    if "--bekle" in sys.argv:
        print(bekleme(takvim)); return
    if "--kontrol" in sys.argv:  # Actions: paylaşım zamanı geldi mi?
        if i is None and not os.environ.get("TARIH") and bekleme(takvim) >= 0:
            i = -1  # bugün daha paylaşım var: çalışma açık kalıp saatini bekler
        print("Paylaşım zamanı:", "evet" if i is not None else "hayır")
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write(f"var={'1' if i is not None else ''}\n")
        return
    if i is None:
        print("Şu an paylaşılacak video yok."); return
    k = takvim[i]
    if k.get("bilmece"):  # bilmece sayfası: videoyu kalıptan o anda üret
        if k.get("tema"):  # temalı çizim (boya / tebesir / neon): bilmece/tema/
            tema = takvim_yolu.parent / "tema"; no = str(k["bilmece"])
            try: subprocess.run(["python3", "-u", "gorseller.py", no, k["tema"]], cwd=tema, timeout=600)
            except subprocess.TimeoutExpired: print("görsel zaman aşımı, eksikler emojiyle")  # olmazsa emojiyle devam
            subprocess.run(["python3", "hazirla.py", no, k["tema"]], cwd=tema, check=True)
            subprocess.run(["python3", "ses.py", "IS" + no], cwd=tema, check=True)
            (takvim_yolu.parent / "stok").mkdir(exist_ok=True)
            subprocess.run(["node", "render.mjs", "IS" + no, str((takvim_yolu.parent / "stok" / f"bilmece{k['bilmece']:02d}.mp4").resolve())], cwd=tema, check=True)
        else:
            subprocess.run(["python3", "kalip.py", str(k["bilmece"])], cwd=takvim_yolu.parent, check=True)
        Path("cikti").mkdir(exist_ok=True)
        dosya = Path("cikti") / f"bilmece{k['bilmece']:02d}.mp4"
        dosya.write_bytes((takvim_yolu.parent / "stok" / dosya.name).read_bytes())
    elif k.get("anlatim"):  # ünlü film anlatımı: yapay zekâ çizimleri + kendi anlatımımız (film-anlatim/)
        subprocess.run(["python3", "uret.py", k["anlatim"]], cwd="film-anlatim", check=True)
        dosya = Path("cikti") / f"{k['anlatim']}.mp4"
    elif k.get("hazir"):  # önceden hazırlanmış video
        Path("cikti").mkdir(exist_ok=True)
        dosya = Path("cikti") / Path(k["hazir"]).name
        dosya.write_bytes((takvim_yolu.parent / k["hazir"]).read_bytes())
    else:
        from tek_video import uret
        dosya = uret(takvim, i, "cikti")
    print("Üretildi:", dosya, flush=True)
    hikaye = hikaye_uret(dosya, k.get("hikaye_yazi", "YENİ PART PROFİLDE"))
    print("Hikâye üretildi:", hikaye, flush=True)
    if os.environ.get("DENEME"):
        if TOKEN:
            hesaplari_listele()
            api_sec()  # token çalışıyor mu kontrol et
        print("DENEME modu: yüklenmedi ve paylaşılmadı."); return
    api_sec()
    url = yukle(dosya)
    medya = paylas(url, k["aciklama"], dosya=dosya)
    k["paylasildi"] = True
    k["medya_id"] = medya
    k["paylasim_zamani"] = dt.datetime.now(TR).isoformat(timespec="minutes")
    takvim_yolu.write_text(json.dumps(takvim, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Paylaşıldı: {k.get('film') or k.get('hazir') or 'bilmece ' + str(k.get('bilmece'))} -> {medya}", flush=True)
    try:  # hikâye başarısız olsa da Reels paylaşımı geçerli kalır
        k["hikaye_id"] = hikaye_paylas(yukle(hikaye))
        takvim_yolu.write_text(json.dumps(takvim, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Hikâye paylaşıldı:", k["hikaye_id"])
    except (SystemExit, Exception) as e:
        print("Hikâye paylaşılamadı:", e)


if __name__ == "__main__":
    main()
