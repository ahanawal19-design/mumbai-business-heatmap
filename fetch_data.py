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
]

GROCERY_SHOP_TAGS = {
    "supermarket", "convenience", "grocery", "greengrocer", "general",
    "department_store", "variety_store", "butcher", "bakery", "dairy",
}

RETAIL_NAME_REGEX = "Mall|Complex|Plaza|Arcade|Market|Galleria"


def build_query(bbox):
    s, w, n, e = bbox
    b = f"({s},{w},{n},{e})"
    return f"""
    [out:json][timeout:240];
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


def fetch(bbox=BBOX):
    query = build_query(bbox)
    last_err = None
    for url in ENDPOINTS:
        try:
            print(f"Querying {url} ...")
            r = requests.post(url, data={"data": query}, timeout=300)
            r.raise_for_status()
            return r.json()["elements"]
        except Exception as err:  # try the next mirror
            last_err = err
            print(f"  failed: {err}")
            time.sleep(3)
    raise RuntimeError(f"All Overpass endpoints failed: {last_err}")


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
