import json
import os
import time
from datetime import datetime
import requests

OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
    "https://z.overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]

HEADERS = {
    "User-Agent": "MenuRadariMVP/1.0 (https://github.com/Tigrisus/menu-radari-mvp)"
}

QUERY = """
[out:json][timeout:25];
area["name"="Diyarbakır"]["admin_level"="4"]->.searchArea;
(
  node["amenity"~"restaurant|cafe|fast_food"](area.searchArea);
  way["amenity"~"restaurant|cafe|fast_food"](area.searchArea);
);
out center tags 200;
"""

def restoranlari_getir():
    data = None

    for url in OVERPASS_URLS:
        try:
            response = requests.post(
                url,
                data={"data": QUERY},
                headers=HEADERS,
                timeout=30,
            )
            response.raise_for_status()
            if response.text.strip().startswith("{"):
                data = response.json()
                print(f"Veri başarıyla alındı: {url}")
                break
            else:
                print(f"{url} JSON yerine geçersiz yanıt döndürdü, sıradaki deneniyor...")
        except Exception as e:
            print(f"{url} başarısız oldu, sıradaki deneniyor: {e}")
        time.sleep(2)

    os.makedirs("data", exist_ok=True)
    dosya_yolu = "data/restoranlar.json"

    if data is None:
        print("Tüm Overpass sunucuları şu an meşgul; mevcut veri korunuyor.")
        if not os.path.exists(dosya_yolu) or os.path.getsize(dosya_yolu) < 5:
            ornek = [
                {
                    "id": 1,
                    "ad": "Örnek Kebap & Pide Salonu",
                    "tur": "restaurant",
                    "mutfak": "turkish",
                    "web_sitesi": "",
                    "telefon": "",
                    "konum": {"lat": 37.9144, "lon": 40.2306},
                    "guncelleme": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "menu": [
                        {"urun": "Adana Kebap", "fiyat": 420},
                        {"urun": "Lahmacun", "fiyat": 130},
                        {"urun": "Mercimek Çorbası", "fiyat": 90}
                    ]
                }
            ]
            with open(dosya_yolu, "w", encoding="utf-8") as f:
                json.dump(ornek, f, ensure_ascii=False, indent=2)
        return

    restoranlar = []
    for el in data.get("elements", []):
        tags = el.get("tags", {})
        isim = tags.get("name")
        if not isim:
            continue

        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")

        restoranlar.append({
            "id": el["id"],
            "ad": isim,
            "tur": tags.get("amenity", "restaurant"),
            "mutfak": tags.get("cuisine", "Belirtilmedi"),
            "web_sitesi": tags.get("website", ""),
            "telefon": tags.get("phone", ""),
            "konum": {"lat": lat, "lon": lon},
            "guncelleme": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "menu": []
        })

    with open(dosya_yolu, "w", encoding="utf-8") as f:
        json.dump(restoranlar, f, ensure_ascii=False, indent=2)

    print(f"Toplam {len(restoranlar)} mekan kaydedildi.")

if __name__ == "__main__":
    restoranlari_getir()
