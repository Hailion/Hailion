# Rebuilding the profile art

Copy, tiers and projects live in the CONTENT block at the top of `build_editorial.py`.

```bash
pip install fonttools pillow rembg onnxruntime        # local build only
python scripts/prep_photo.py photo.png source-prepped.png   # cutout + portrait crop (set PORTRAIT_CROP="l,t,r,b" to reframe)
python scripts/build_editorial.py                      # builds every SVG
```

The daily GitHub Action only runs `build_editorial.py activity` (stdlib only), which re-wraps
`contrib-heatmap.svg` into `activity.svg`. It keeps the last good data if scraping fails.
