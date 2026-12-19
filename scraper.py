import json
import os
from datetime import datetime
import requests

OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]

HEADERS = {
    "User-Agent": "MenuRadariMVP/1.0 (https://github.com/Tigrisus/menu-radari-mvp)"
}

# Diyarbakır için örnek sorgu (dilediğin şehri yazabilirsin)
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
    son_hata = None

    for url in OVERPASS_URLS:
        try:
            response = requests.post(
                url,
                data={"data": QUERY},
                headers=HEADERS,
                timeout=45,
            )
            response.raise_for_status()
            data = response.json()
            print(f"Veri başarıyla alındı: {url}")
            break
        except Exception as e:
            son_hata = e
            print(f"{url} başarısız oldu, sıradaki deneniyor: {e}")

    if data is None:
        raise RuntimeError(f"Hiçbir Overpass sunucusundan yanıt alınamadı: {son_hata}")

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

    os.makedirs("data", exist_ok=True)
    with open("data/restoranlar.json", "w", encoding="utf-8") as f:
        json.dump(restoranlar, f, ensure_ascii=False, indent=2)

    print(f"Toplam {len(restoranlar)} mekan kaydedildi.")

if __name__ == "__main__":
    restoranlari_getir()
