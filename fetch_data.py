"""
Step 1: Download business locations for Mumbai from OpenStreetMap (Overpass API)
and classify them into three categories:
    - Pharmacy
    - Grocery store
    - Mall / complex

Output: data/mumbai_businesses.csv
"""
import time
import pandas as pd
import requests

# (south, west, north, east) - covers Mumbai City + Mumbai Suburban districts.
# Edges may include slivers of Thane / Navi Mumbai; tighten if needed.
BBOX = (18.87, 72.76, 19.30, 73.00)

ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]

# Overpass servers can reject requests without a proper User-Agent
HEADERS = {"User-Agent": "mumbai-business-heatmap/1.0 (github.com research project)"}

TILES = 3  # split the bounding box into TILES x TILES smaller queries

GROCERY_SHOP_TAGS = {
    "supermarket", "convenience", "grocery", "greengrocer", "general",
    "department_store", "variety_store", "butcher", "bakery", "dairy",
}

RETAIL_NAME_REGEX = "Mall|Complex|Plaza|Arcade|Market|Galleria"


def build_query(bbox):
    s, w, n, e = bbox
    b = f"({s},{w},{n},{e})"
    return f"""
    [out:json][timeout:120];
    (
      nwr["amenity"="pharmacy"]{b};
      nwr["healthcare"="pharmacy"]{b};
      nwr["shop"~"^(supermarket|convenience|grocery|greengrocer|general|department_store|variety_store|butcher|bakery|dairy)$"]{b};
      nwr["shop"="mall"]{b};
      nwr["building"="retail"]["name"~"{RETAIL_NAME_REGEX}",i]{b};
    );
    out center tags;
    """


def classify(tags):
    """Return one category label for an OSM element, or None to skip it."""
    if tags.get("amenity") == "pharmacy" or tags.get("healthcare") == "pharmacy":
        return "Pharmacy"
    if tags.get("shop") == "mall" or tags.get("building") == "retail":
        return "Mall / complex"
    if tags.get("shop") in GROCERY_SHOP_TAGS:
        return "Grocery store"
    return None


def split_bbox(bbox, n):
    s, w, nn, e = bbox
    dlat, dlon = (nn - s) / n, (e - w) / n
    for i in range(n):
        for j in range(n):
            yield (s + i * dlat, w + j * dlon, s + (i + 1) * dlat, w + (j + 1) * dlon)


def fetch_tile(bbox, retries=4):
    query = build_query(bbox)
    last_err = None
    for attempt in range(retries):
        for url in ENDPOINTS:
            try:
                r = requests.post(url, data={"data": query}, headers=HEADERS, timeout=180)
                r.raise_for_status()
                return r.json()["elements"]
            except Exception as err:
                last_err = err
                print(f"    {url} failed: {err}")
        wait = 15 * (attempt + 1)
        print(f"    retrying in {wait}s ...")
        time.sleep(wait)
    raise RuntimeError(f"Tile failed after {retries} attempts: {last_err}")


def fetch(bbox=BBOX):
    elements = []
    tiles = list(split_bbox(bbox, TILES))
    for k, tile in enumerate(tiles, 1):
        print(f"Tile {k}/{len(tiles)} ...")
        elements.extend(fetch_tile(tile))
        time.sleep(5)  # be polite to the free server
    return elements


def to_dataframe(elements):
    rows = []
    for el in elements:
        tags = el.get("tags", {})
        category = classify(tags)
        if category is None:
            continue
        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")
        if lat is None or lon is None:
            continue
        rows.append({
            "osm_id": f"{el['type']}/{el['id']}",
            "name": tags.get("name", ""),
            "category": category,
            "osm_tag": tags.get("shop") or tags.get("amenity") or tags.get("building"),
            "lat": lat,
            "lon": lon,
        })
    df = pd.DataFrame(rows).drop_duplicates(subset="osm_id")
    return df


if __name__ == "__main__":
    df = to_dataframe(fetch())
    df.to_csv("data/mumbai_businesses.csv", index=False)
    print(f"\nSaved {len(df)} places to data/mumbai_businesses.csv")
    print(df["category"].value_counts().to_string())
