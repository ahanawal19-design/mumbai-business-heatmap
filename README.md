# Mumbai Commercial Hotspots Heatmap

Interactive heatmap of pharmacies, grocery stores and malls/shopping complexes in Mumbai,
built from OpenStreetMap data, to see where commercial activity concentrates.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python fetch_data.py     # downloads + classifies places -> data/mumbai_businesses.csv
python build_map.py      # builds docs/index.html + data/hotspots.csv
```

Open `docs/index.html` in a browser.

## Publish with GitHub Pages

Push the repo, then **Settings → Pages → Deploy from branch → `main` / `/docs`**.

## How places are classified

| Category | OSM tags |
|---|---|
| Pharmacy | `amenity=pharmacy`, `healthcare=pharmacy` |
| Grocery store | `shop=supermarket / convenience / grocery / greengrocer / general / department_store / variety_store / butcher / bakery / dairy` |
| Mall / complex | `shop=mall`, or `building=retail` with a name containing Mall, Complex, Plaza, Arcade, Market, Galleria |

Edit `GROCERY_SHOP_TAGS` and `RETAIL_NAME_REGEX` in `fetch_data.py` to change this.

## Limitations

- OSM has no "business size" field, so "small business" is approximated by category
  (kirana stores are usually tagged `convenience` / `grocery`).
- OSM coverage in India is uneven: dense, informal areas are often under-mapped, so
  hotspots partly reflect mapping effort. Treat counts as a lower bound.
- The bounding box can include slivers of Thane / Navi Mumbai.
- To validate, compare against Google Places API, Shops & Establishments registrations,
  or the Economic Census.

## Ideas for extending

- Aggregate counts by BMC ward (join with a ward boundary GeoJSON) for a choropleth.
- Add more categories (restaurants, salons, hardware) in `fetch_data.py`.
- Normalise by population to get businesses per 1,000 residents.
