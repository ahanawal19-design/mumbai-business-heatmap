"""
Step 2: Turn data/mumbai_businesses.csv into an interactive heatmap + hotspot table.

Outputs:
    docs/index.html          -> interactive map (publish via GitHub Pages)
    data/hotspots.csv        -> top grid cells by business count
"""
import folium
import numpy as np
import pandas as pd
from folium.plugins import HeatMap

CELL_DEG = 0.005   # ~550 m grid cells for hotspot ranking
TOP_N = 20         # number of hotspot cells to mark

CATEGORY_STYLE = {
    "Pharmacy":       {"color": "#d62728", "gradient": {0.3: "#fcbba1", 0.6: "#fb6a4a", 1.0: "#a50f15"}},
    "Grocery store":  {"color": "#2ca02c", "gradient": {0.3: "#c7e9c0", 0.6: "#74c476", 1.0: "#00441b"}},
    "Mall / complex": {"color": "#1f77b4", "gradient": {0.3: "#c6dbef", 0.6: "#6baed6", 1.0: "#08306b"}},
}


def compute_hotspots(df):
    df = df.copy()
    df["gy"] = np.floor(df["lat"] / CELL_DEG).astype(int)
    df["gx"] = np.floor(df["lon"] / CELL_DEG).astype(int)

    counts = (df.groupby(["gy", "gx", "category"]).size()
                .unstack("category", fill_value=0))
    counts["total"] = counts.sum(axis=1)
    centroids = df.groupby(["gy", "gx"])[["lat", "lon"]].mean()
    out = counts.join(centroids).sort_values("total", ascending=False)
    return out.reset_index(drop=True)


def build_map(df, hotspots):
    m = folium.Map(location=[19.076, 72.8777], zoom_start=11,
                   tiles="OpenStreetMap", control_scale=True)

    # Combined heatmap (all categories)
    combined = folium.FeatureGroup(name="All businesses", show=True)
    HeatMap(df[["lat", "lon"]].values.tolist(),
            radius=10, blur=14, min_opacity=0.25).add_to(combined)
    combined.add_to(m)

    # One heatmap layer per category (toggle in the layer control)
    for cat, style in CATEGORY_STYLE.items():
        sub = df[df["category"] == cat]
        if sub.empty:
            continue
        layer = folium.FeatureGroup(name=f"{cat} ({len(sub)})", show=False)
        HeatMap(sub[["lat", "lon"]].values.tolist(), radius=11, blur=15,
                min_opacity=0.3, gradient=style["gradient"]).add_to(layer)
        layer.add_to(m)

    # Individual points (off by default, useful when zoomed in)
    points = folium.FeatureGroup(name="Individual locations", show=False)
    for _, r in df.iterrows():
        folium.CircleMarker(
            [r["lat"], r["lon"]], radius=3, weight=0, fill=True, fill_opacity=0.8,
            color=CATEGORY_STYLE[r["category"]]["color"],
            fill_color=CATEGORY_STYLE[r["category"]]["color"],
            tooltip=f"{r['name'] or 'Unnamed'} ({r['category']})",
        ).add_to(points)
    points.add_to(m)

    # Top hotspot cells
    spots = folium.FeatureGroup(name=f"Top {TOP_N} hotspots", show=True)
    for rank, r in hotspots.head(TOP_N).iterrows():
        breakdown = "<br>".join(f"{c}: {int(r.get(c, 0))}" for c in CATEGORY_STYLE)
        folium.CircleMarker(
            [r["lat"], r["lon"]], radius=6, color="black", weight=1.5,
            fill=True, fill_color="#ffd700", fill_opacity=0.9,
            popup=folium.Popup(f"<b>Hotspot #{rank + 1}</b><br>Total: {int(r['total'])}<br>{breakdown}",
                               max_width=220),
        ).add_to(spots)
    spots.add_to(m)

    folium.LayerControl(collapsed=False).add_to(m)
    return m


if __name__ == "__main__":
    df = pd.read_csv("data/mumbai_businesses.csv")
    df = df.dropna(subset=["lat", "lon"])
    df["name"] = df["name"].fillna("")
    if df.empty:
        raise SystemExit("data/mumbai_businesses.csv has no rows - rerun the fetch step first.")
    hotspots = compute_hotspots(df)
    hotspots.to_csv("data/hotspots.csv", index=False)
    build_map(df, hotspots).save("docs/index.html")
    print(f"Map saved to docs/index.html ({len(df)} places)")
    print("\nTop 10 hotspot cells:")
    print(hotspots.head(10).round(4).to_string())
