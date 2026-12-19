import json
import os
from datetime import datetime
import requests

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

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
    response = requests.get(OVERPASS_URL, params={"data": QUERY}, timeout=30)
    response.raise_for_status()
    data = response.json()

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
            "menu": []  # Bir sonraki adımda AI ajanı buraya fiyatları dolduracak
        })

    os.makedirs("data", exist_ok=True)
    with open("data/restoranlar.json", "w", encoding="utf-8") as f:
        json.dump(restoranlar, f, ensure_ascii=False, indent=2)

    print(f"Toplam {len(restoranlar)} mekan kaydedildi.")

if __name__ == "__main__":
    restoranlari_getir()
