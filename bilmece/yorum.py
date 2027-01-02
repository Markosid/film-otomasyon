"""Bilmece yorum botu: küfürlü yorumu gizler, cevap tahminlerine cevap yazar.
Durum dosyası yok: daha önce cevapladığımız yorumu, altındaki kendi cevabımızdan anlar.
python3 bilmece/yorum.py   (IG_TOKEN, IG_USER_ID ortamdan; DENEME=1 ise sadece yazdırır)"""
import json, os, random, re, sys, urllib.parse, urllib.request, urllib.error, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bilmeceler import BILMECELER as B
API, TOKEN, IG, DENEME = "https://graph.facebook.com/v21.0", os.environ["IG_TOKEN"], os.environ["IG_USER_ID"], os.environ.get("DENEME")
BEN = "bilmece.sokagi"

def norm(s):
    s = s.replace("I", "ı").replace("İ", "i").lower()
    return s.translate(str.maketrans("ıışğüöçâîû", "iisguocaiu"))

# Her bilmece (sıra no, 1'den) için kabul edilen cevap parçaları (sadeleştirilmiş yazım)
KABUL = {1: ["benim ad", "senin ad", "kendi ad", "sofor ben", "ben"], 2: ["kel", "sac yok", "sacsiz"], 3: ["ikinci", "2."], 4: ["horoz yumurtlamaz", "horoz"],
 5: ["60", "altmis", "1 saat", "bir saat"], 6: ["kisa", "boyu yetm", "ulasam", "yetisem"], 7: ["12", "on iki", "hepsi", "her ay"], 8: ["kibrit"], 9: ["anne"],
 10: ["9", "dokuz"], 11: ["6", "alti"], 12: ["ac", "kapat"], 13: ["uyuyor musun"], 14: ["4", "dort"], 15: ["fil"], 16: ["zemin", "giris kat", "1. kat"],
 17: ["esit", "ayni", "ikisi de 1", "1 kilo"], 18: ["zurafa"], 19: ["duman yok", "elektrikli", "dumani yok"], 20: ["sepet"], 21: ["toplanti"], 22: ["hava"],
 23: ["nehir", "irmak"], 24: ["3", "uc"], 25: ["gomulmez", "sag", "yasayan"], 26: ["yanlis"], 27: ["sol el"], 28: ["ucuz"], 29: ["tarak"], 30: ["2", "iki"],
 31: ["havlu"], 32: ["yumurta"], 33: ["n harf", "n"], 34: ["cukur"], 35: ["durmus saat", "bozuk saat"], 36: ["insan"], 37: ["karanlik"], 38: ["dis taraf", "disi"],
 39: ["igne"], 40: ["adin", "isim"], 41: ["masa"], 42: ["subat"], 43: ["adim"], 44: ["soz"], 45: ["sessizlik", "sessiz"], 46: ["yildiz"], 47: ["sen", "ben", "kendim"],
 48: ["6", "alti"], 49: ["alt basamak", "ilk basamak", "en alt", "birinci basamak"], 50: ["patates"], 51: ["gomlek", "tisort", "kazak", "ceket", "elbise"],
 52: ["sise"], 53: ["ayakkabi"], 54: ["yas"], 55: ["at", "pazartesi"], 56: ["47", "kirk yedi"], 57: ["gece"], 58: ["2", "iki"], 59: ["4", "dort"], 60: ["37", "otuz yedi"],
 61: ["bank"], 62: ["bulut"], 63: ["yol"], 64: ["ruzgar"], 65: ["golge"], 66: ["3", "uc"], 67: ["gelecek", "yarin"], 68: ["0", "sifir", "3", "uc"],
 69: ["beyaz", "kutup ayisi"], 70: ["guney", "penguen kuzeyde"], 71: ["harita"], 72: ['sünger', 'sunger'], 73: ['mum'], 74: ['saat'], 75: ['yanki', 'eko'], 76: ['anahtar'], 77: ['kitap'], 78: ['buz'], 79: ['pul'], 80: ['ates', 'alev'], 81: ['sir'], 82: ['abla', 'kadin', 'kiz', 'kizkardes', 'bayan'], 83: ['elif'], 84: ['gozluk'], 85: ['semsiye'], 86: ['ayna'], 87: ['yastik'], 88: ['corap'], 89: ['fircasi', 'firca', 'dis fir'], 90: ['balon'], 91: ['telefon', 'cep tel', 'tel'], 92: ['kar'], 93: ['kopru'], 94: ['gokkusagi', 'gok kusagi', 'alkim', 'ebemkusagi'], 95: ['merdiven'], 96: ['kalem'], 97: ['nefes', 'hava', 'soluk'], 98: ['zaman', 'vakit'], 99: ['kalp', 'yurek'], 100: ['dalga'], 101: ['zar'], 102: ['ay', 'dolunay', 'hilal'], 103: ['kapi'], 104: ['makas'], 105: ['ari'], 106: ['agac'], 107: ['tuz'], 108: ['simsek', 'yildirim'], 109: ['hali', 'kilim'], 110: ['sabun'], 111: ['lamba', 'ampul', 'abajur'], 112: ['pusula'], 113: ['6', 'alti'], 114: ['kabuk', 'deniz kabugu', 'istiridye', 'midye'], 115: ['kardan adam', 'kardanadam'], 116: ['kirpi'], 117: ['can', 'zil'], 118: ['yildiz'], 119: ['nehir', 'irmak', 'dere', 'cay'], 120: ['tarak'], 121: ['cukur', 'delik'], 122: ['isim', 'ad', 'adin', 'ismin'], 123: ['yumurta'], 124: ['musluk', 'cesme'], 125: ['masa', 'sandalye'], 126: ['igne'], 127: ['agac', 'orman', 'yaprak'], 128: ['bulut'], 129: ['mum']}
KUFUR = ["amk", "aq", "mk", "oç", "piç", "sik", "göt", "mal", "ibne", "yarak", "kahpe", "gavat", "pezevenk", "orospu", "orosbu", "yarrak", "amcık", "amına", "amina",
 "sikey", "sikim", "sikik", "sikiy", "siktir", "sikiş", "sikerim", "anan", "ananı", "şerefsiz", "salak", "aptal", "gerizekalı", "dalyarak", "yavşak", "götveren"]  # Türkçe harfle, katlamadan bakılır
DOGRU = ["Tebrikler @{u}, doğru cevap! 🎉", "Bravo @{u}! Bildin 🧠✨", "Helal olsun @{u}, tam isabet! 🎯", "Süpersin @{u}, cevap doğru! 👏", "@{u} dahi misin? Doğru! 🏆"]
YANLIS = ["Güzel tahmin @{u} ama değil 😄 Cevap videonun sonunda!", "Yaklaştın mı acaba @{u}? 🤔 Videonun sonuna bak!", "Olmadı @{u} 😅 Bir daha düşün, cevap videonun sonunda!"]

def kelime_var(metin, k):
    k = norm(k)
    if len(k) <= 3 or k.isdigit():  # kısa/sayı: tam kelime olsun ("at", "6")
        return re.search(r"(?<![a-z0-9])" + re.escape(k) + r"(?![0-9])", metin) is not None
    return k in metin

def kufur_mu(t):
    m = " " + re.sub(r"[^\w]+", " ", t.replace("I", "ı").replace("İ", "i").lower()) + " "
    return any((" " + k + " " in m) if len(k) <= 4 else k in m for k in KUFUR)

def api(yol, veri=None, post=False):
    url = f"{API}/{yol}"
    veri = dict(veri or {}, access_token=TOKEN)
    req = urllib.request.Request(url, data=urllib.parse.urlencode(veri).encode(), method="POST") if post else urllib.request.Request(url + "?" + urllib.parse.urlencode(veri))
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        print("API hatası", yol.split("/")[-1], e.code, e.read().decode()[:300]); return None

def cevap_no(medya, takvim):
    for k in takvim:
        if k.get("medya_id") == medya["id"] and k.get("bilmece"): return k["bilmece"]
    m = re.search(r"Bilmece #(\d+)", medya.get("caption") or "")
    return int(m.group(1)) - 3 if m else None  # açıklamadaki numara = sıra + 3

def main():
    takvim = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "takvim.json")))
    medyalar = (api(f"{IG}/media", {"fields": "id,caption,timestamp", "limit": 25}) or {}).get("data", [])
    sinir = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=10)
    n = 0
    for md in medyalar:
        if dt.datetime.strptime(md["timestamp"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc) < sinir: continue
        no = cevap_no(md, takvim)
        yorumlar = (api(f"{md['id']}/comments", {"fields": "id,text,username,hidden,replies{username}", "limit": 100}) or {}).get("data", [])
        for y in yorumlar:
            u, t = y.get("username", ""), y.get("text", "")
            if u == BEN: continue
            if any(r.get("username") == BEN for r in (y.get("replies") or {}).get("data", [])): continue
            if kufur_mu(t):
                print("gizle:", u); n += 1
                if not DENEME: api(y["id"], {"hide": "true"}, post=True)
                continue
            if y.get("hidden"):  # Instagram'ın kendi filtresi gizlemiş ama küfür yok: görünür yap
                print("gizlilikten çıkar:", u, repr(t[:40]))
                if not DENEME: api(y["id"], {"hide": "false"}, post=True)
            m = norm(t)
            if not no or no not in KABUL or len(m) > 120: continue
            if any(kelime_var(m, k) for k in KABUL[no]): msj = random.choice(DOGRU)
            elif re.search(r"[a-z0-9]", m) and len(m.split()) <= 6: msj = random.choice(YANLIS)  # kısa yorum = tahmin
            else: continue
            msj = msj.format(u=u); print(f"#{no + 3} {u}: {t[:40]!r} -> {msj}"); n += 1
            if not DENEME: api(f"{y['id']}/replies", {"message": msj}, post=True)
    print("işlem:", n)

if __name__ == "__main__": main()
