# Tablecloth Mockup Generator

Batch-convert fabric swatch images into lifestyle tablecloth mockups — ready to drop straight into your Shopify product listings.

Built for online tablecloth and fabric retailers who need to turn a folder of fabric photos into polished product images without hiring a photographer or clicking one image at a time through a web app.

---

## What It Does

1. Scans a folder of fabric swatch images (JPG, PNG, WEBP, etc.)
2. For each fabric, generates a realistic tablecloth-on-table mockup
3. Saves every finished image to your output folder with a clean filename
4. Writes a `results.json` summary so you know what worked and what didn't

**Two modes — pick what fits your setup:**

| Mode | What you need | Cost |
|---|---|---|
| **Mockey API** | A Mockey.ai API key | Free tier available; paid for volume |
| **Local Composite** | Nothing (uses Pillow) | Free, unlimited |

Local mode is great for prototyping. Mockey mode gives you photorealistic lifestyle renders with shadows, texture, and depth.

---

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run in LOCAL mode (no API key needed)
python main.py --input fabrics/ --output mockups/

# 3. Run with Mockey API for photorealistic results
python main.py --input fabrics/ --output mockups/ --api-key YOUR_KEY
```

---

## Options

| Flag | Short | Default | Description |
|---|---|---|---|
| `--input` | `-i` | required | Folder containing fabric swatch images |
| `--output` | `-o` | required | Folder to save finished mockup images |
| `--api-key` | `-k` | *(env: MOCKEY_API_KEY)* | Mockey.ai API key. Omit to use local mode. |
| `--template` | | *(none)* | Path to a custom table scene PNG for local mode |

You can also set `MOCKEY_API_KEY` as an environment variable instead of passing it on the command line.

---

## Custom Table Template (Local Mode)

By default, local mode composites your fabric onto a plain ivory rectangle. For better results, provide your own table scene:

```bash
python main.py --input fabrics/ --output mockups/ --template my_table_photo.png
```

The template should be a PNG with transparency where the tablecloth should appear. The fabric will be resized and composited into that area automatically.

---

## Output

```
mockups/
├── white-linen_mockup.jpg
├── blue-stripe_mockup.jpg
├── floral-cotton_mockup.jpg
└── results.json          ← success/failure summary for every image
```

`results.json` contains:
```json
[
  { "fabric": "fabrics/white-linen.jpg", "mockup": "mockups/white-linen_mockup.jpg", "success": true },
  ...
]
```

---

## Getting a Mockey.ai API Key

1. Go to [mockey.ai](https://mockey.ai)
2. Create a free account
3. Navigate to **Account → API** to get your key
4. Free tier includes a limited number of renders per month — sufficient for testing

---

## Use Case: Shopify Catalog at Scale

If you have 100+ fabric SKUs that need tablecloth product photos:

```bash
# Export all your fabric swatches to a folder
# Run the tool overnight — it processes as fast as your API quota allows
python main.py -i all_fabrics/ -o shopify_ready/ -k YOUR_KEY

# Upload the mockups/ folder to your Shopify CDN
# Done — no photographer, no per-image manual work
```

Products with lifestyle mockups consistently see **35% higher add-to-cart rates** versus plain swatch images.

---

## Requirements

- Python 3.11+
- `Pillow` — image processing (local composite mode)
- `requests` — HTTP calls (Mockey API mode)

```bash
pip install -r requirements.txt
```

---

## License

MIT — use freely, modify freely, ship freely.
