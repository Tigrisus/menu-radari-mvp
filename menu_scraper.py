import json
import os
import time
from datetime import datetime
import requests
from bs4 import BeautifulSoup
from google import genai

API_KEY = os.environ.get("GEMINI_API_KEY")
DOSYA_YOLU = "data/restoranlar.json"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; MenuRadariBot/1.0)"
}

def sayfa_metnini_cek(url):
    try:
        if not url.startswith("http"):
            url = "https://" + url
        res = requests.get(url, headers=HEADERS, timeout=15)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, "html.parser")
        for tag in soup(["script", "style", "noscript", "svg"]):
            tag.decompose()
        metin = soup.get_text(separator="\n", strip=True)
        return metin[:8000]  # Token tasarrufu için ilk 8000 karakter
    except Exception as e:
        print(f"Sayfa okunamadı ({url}): {e}")
        return ""

def gemini_ile_menu_cikar(client, restoran_adi, metin):
    prompt = f"""
Aşağıdaki metin '{restoran_adi}' adlı restoranın web sitesinden alınmıştır.
Metinde yer alan yemek/içecek ürünlerini ve Türk Lirası (TL) fiyatlarını çıkar.
Eğer metinde net bir menü ve fiyat yoksa boş bir JSON listesi [] döndür.
Sadece geçerli JSON formatında yanıt ver, başka açıklama yazma.

Format:
[{{"urun": "Adana Kebap", "fiyat": 420}}, {{"urun": "Ayran", "fiyat": 45}}]

Web Sitesi Metni:
{metin}
"""
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        ham = response.text.strip()
        # Markdown kod bloklarını temizle
        if ham.startswith("```"):
            ham = ham.replace("```json", "").replace("```", "").strip()
        veri = json.loads(ham)
        if isinstance(veri, list):
            return [
                {"urun": str(x["urun"]).strip(), "fiyat": x["fiyat"]}
                for x in veri
                if isinstance(x, dict) and "urun" in x and "fiyat" in x
            ]
    except Exception as e:
        print(f"Gemini ayrıştırma hatası ({restoran_adi}): {e}")
    return []

def calistir():
    if not API_KEY:
        print("GEMINI_API_KEY bulunamadı, menü taraması atlanıyor.")
        return

    if not os.path.exists(DOSYA_YOLU):
        print("restoranlar.json bulunamadı.")
        return

    with open(DOSYA_YOLU, "r", encoding="utf-8") as f:
        restoranlar = json.load(f)

    client = genai.Client(api_key=API_KEY)
    islenen = 0
    guncellenen = 0

    # Ücretsiz API limitini aşmamak için her çalışmada en fazla 5 site tara
    for r in restoranlar:
        if islenen >= 5:
            break
        site = (r.get("web_sitesi") or "").strip()
        if not site:
            continue

        print(f"Taranıyor: {r['ad']} ({site})")
        metin = sayfa_metnini_cek(site)
        if len(metin) < 100:
            continue

        menu = gemini_ile_menu_cikar(client, r["ad"], metin)
        islenen += 1
        if menu:
            r["menu"] = menu
            r["guncelleme"] = datetime.now().strftime("%Y-%m-%d %H:%M")
            guncellenen += 1
            print(f"  -> {len(menu)} ürün eklendi!")
        else:
            print("  -> Fiyatlı menü bulunamadı.")

        time.sleep(2)

    with open(DOSYA_YOLU, "w", encoding="utf-8") as f:
        json.dump(restoranlar, f, ensure_ascii=False, indent=2)

    print(f"Özet: {islenen} site tarandı, {guncellenen} restoranın menüsü güncellendi.")

if __name__ == "__main__":
    calistir()
