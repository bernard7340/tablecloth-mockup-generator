"""
Tablecloth Mockup Generator
============================
Batch-converts fabric swatch images into lifestyle tablecloth mockups
using the Mockey.ai API (or falls back to a local overlay compositor).

Usage:
    python main.py --input fabrics/ --output mockups/ --api-key YOUR_MOCKEY_KEY

If no API key is provided, runs in LOCAL mode using a bundled template
and Pillow to composite the fabric onto a table photo.

Requirements: see requirements.txt
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

# ── optional imports resolved at runtime ──────────────────────────────────────
try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# ── constants ─────────────────────────────────────────────────────────────────
MOCKEY_UPLOAD_URL  = "https://mockey.ai/api/v1/upload"
MOCKEY_RENDER_URL  = "https://mockey.ai/api/v1/mockup/render"
MOCKEY_STATUS_URL  = "https://mockey.ai/api/v1/mockup/status/{job_id}"

SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}

RESULTS_FILE = "results.json"


# ── helpers ───────────────────────────────────────────────────────────────────

def find_fabric_images(input_dir: Path) -> list[Path]:
    images = [
        p for p in input_dir.rglob("*")
        if p.suffix.lower() in SUPPORTED_EXTS and p.is_file()
    ]
    return sorted(images)


def local_composite(fabric_path: Path, output_path: Path, template_path: Path | None) -> bool:
    """
    Simple local fallback: paste the fabric swatch onto a white rectangle
    representing a table-top view. Replace template_path with your own
    table scene PNG for better results.
    """
    if not HAS_PIL:
        print("  [WARN] Pillow not installed — skipping local composite.")
        return False

    if template_path and template_path.exists():
        base = Image.open(template_path).convert("RGBA")
    else:
        # Create a basic ivory table surface if no template provided
        base = Image.new("RGBA", (1200, 800), (245, 240, 230, 255))

    fabric = Image.open(fabric_path).convert("RGBA")

    # Scale fabric to fill a centered rectangle (80 % of base width, 60 % height)
    target_w = int(base.width * 0.80)
    target_h = int(base.height * 0.60)
    fabric = fabric.resize((target_w, target_h), Image.LANCZOS)

    x = (base.width  - target_w) // 2
    y = (base.height - target_h) // 2
    base.paste(fabric, (x, y), fabric)

    base.convert("RGB").save(output_path, quality=95)
    return True


def mockey_render(fabric_path: Path, api_key: str) -> str | None:
    """
    Upload the fabric swatch to Mockey.ai and request a tablecloth render.
    Returns the URL of the finished mockup, or None on failure.
    """
    if not HAS_REQUESTS:
        print("  [ERROR] 'requests' package missing. Run: pip install requests")
        return None

    headers = {"Authorization": f"Bearer {api_key}"}

    # 1. Upload the fabric image
    with open(fabric_path, "rb") as fh:
        r = requests.post(
            MOCKEY_UPLOAD_URL,
            headers=headers,
            files={"file": (fabric_path.name, fh, "image/png")},
            timeout=30,
        )
    if not r.ok:
        print(f"  [ERROR] Upload failed: {r.status_code} {r.text[:200]}")
        return None

    asset_id = r.json().get("assetId") or r.json().get("id")
    if not asset_id:
        print(f"  [ERROR] No assetId in upload response: {r.text[:200]}")
        return None

    # 2. Request the mockup render (tablecloth template)
    payload = {
        "assetId": asset_id,
        "templateCategory": "tablecloth",   # adjust if Mockey changes slug
        "format": "jpg",
        "quality": 95,
    }
    r = requests.post(MOCKEY_RENDER_URL, headers=headers, json=payload, timeout=30)
    if not r.ok:
        print(f"  [ERROR] Render request failed: {r.status_code} {r.text[:200]}")
        return None

    job_id = r.json().get("jobId") or r.json().get("id")
    if not job_id:
        # Some API versions return the URL directly
        url = r.json().get("url") or r.json().get("imageUrl")
        return url

    # 3. Poll until done (up to 60 s)
    for _ in range(20):
        time.sleep(3)
        sr = requests.get(
            MOCKEY_STATUS_URL.format(job_id=job_id),
            headers=headers,
            timeout=15,
        )
        if sr.ok:
            data = sr.json()
            if data.get("status") == "done":
                return data.get("url") or data.get("imageUrl")
            if data.get("status") == "error":
                print(f"  [ERROR] Mockey render error: {data}")
                return None

    print("  [WARN] Mockey render timed out after 60 s.")
    return None


def download_image(url: str, dest: Path) -> bool:
    if not HAS_REQUESTS:
        return False
    r = requests.get(url, timeout=30)
    if r.ok:
        dest.write_bytes(r.content)
        return True
    print(f"  [ERROR] Download failed: {r.status_code}")
    return False


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Batch fabric → tablecloth mockup generator"
    )
    parser.add_argument("--input",   "-i", required=True,  help="Folder of fabric swatch images")
    parser.add_argument("--output",  "-o", required=True,  help="Folder to save finished mockups")
    parser.add_argument("--api-key", "-k", default="",     help="Mockey.ai API key (optional; uses local mode if omitted)")
    parser.add_argument("--template",      default="",     help="Path to a custom table scene PNG for local mode")
    args = parser.parse_args()

    input_dir   = Path(args.input).expanduser()
    output_dir  = Path(args.output).expanduser()
    api_key     = args.api_key or os.getenv("MOCKEY_API_KEY", "")
    template    = Path(args.template) if args.template else None

    if not input_dir.exists():
        sys.exit(f"[ERROR] Input directory not found: {input_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)

    fabrics = find_fabric_images(input_dir)
    if not fabrics:
        sys.exit(f"[ERROR] No images found in {input_dir}")

    mode = "MOCKEY API" if api_key else "LOCAL COMPOSITE"
    print(f"\n Tablecloth Mockup Generator")
    print(f" Mode      : {mode}")
    print(f" Input     : {input_dir}  ({len(fabrics)} images)")
    print(f" Output    : {output_dir}")
    print()

    results = []

    for idx, fabric_path in enumerate(fabrics, 1):
        out_name   = fabric_path.stem + "_mockup.jpg"
        out_path   = output_dir / out_name
        print(f"[{idx:>3}/{len(fabrics)}] {fabric_path.name} → {out_name}")

        success = False

        if api_key:
            url = mockey_render(fabric_path, api_key)
            if url:
                success = download_image(url, out_path)
                if success:
                    print(f"        ✓ saved via Mockey API")
            if not success:
                print(f"        ↳ API failed — falling back to local composite")
                success = local_composite(fabric_path, out_path, template)
        else:
            success = local_composite(fabric_path, out_path, template)
            if success:
                print(f"        ✓ saved via local composite")

        results.append({
            "fabric":  str(fabric_path),
            "mockup":  str(out_path) if success else None,
            "success": success,
        })

    # Write summary
    summary_path = output_dir / RESULTS_FILE
    summary_path.write_text(json.dumps(results, indent=2))

    total   = len(results)
    ok      = sum(1 for r in results if r["success"])
    failed  = total - ok
    print(f"\n Done — {ok}/{total} mockups generated.")
    if failed:
        print(f"  {failed} failed — check output above for details.")
    print(f"  Summary saved to: {summary_path}")


if __name__ == "__main__":
    main()
