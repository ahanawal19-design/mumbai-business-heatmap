name: Build Mumbai heatmap

on:
  workflow_dispatch:        # lets you run it with a button on GitHub

permissions:
  contents: write           # lets the workflow save results back to the repo

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5

      - uses: actions/setup-python@v6
        with:
          python-version: "3.11"

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Make output folders
        run: mkdir -p data docs

      - name: Fetch data from OpenStreetMap
        run: python fetch_data.py

      - name: Build the map
        run: python build_map.py

      - name: Commit results
        run: |
          git config user.name "github-actions"
          git config user.email "github-actions@users.noreply.github.com"
          git add data docs
          git commit -m "Update map and data" || echo "No changes"
          git push
