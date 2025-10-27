#!/usr/bin/env python3
import argparse, asyncio, csv, hashlib, json, os, re, time, io
from datetime import datetime, timezone
from urllib.parse import urlparse
from playwright.async_api import async_playwright
from PIL import Image

DEFAULT_VIEWPORTS = [375, 768, 1280]
SLUG_SAFE = re.compile(r"[^a-zA-Z0-9]+")

def slugify(url: str) -> str:
    u = urlparse(url)
    host = u.netloc.replace(":", "-")
    path = u.path.strip("/") or "root"
    base = f"{host}-{path}".lower()
    return SLUG_SAFE.sub("-", base).strip("-")[:120]

async def snap_url(p, url: str, out_root: str, viewports, hints, write_webp: bool):
    browser = await p.chromium.launch()
    context = await browser.new_context()
    page = await context.new_page()
    ts = int(time.time())
    meta_entries = []
    try:
        await page.goto(url, wait_until="networkidle", timeout=60000)
        title = await page.title()
        out_dir = os.path.join(out_root, slugify(url))
        os.makedirs(out_dir, exist_ok=True)
        for w in viewports:
            await page.set_viewport_size({"width": w, "height": 900})
            png_path = os.path.join(out_dir, f"{ts}_{w}.png")
            png_bytes = await page.screenshot(path=png_path, full_page=True, type="png")
            sha256 = hashlib.sha256(png_bytes).hexdigest()

            webp_path = None
            if write_webp:
                webp_path = os.path.join(out_dir, f"{ts}_{w}.webp")
                try:
                    with Image.open(io.BytesIO(png_bytes)) as im:
                        im = im.convert("RGB")  # ensure a sane mode
                        im.save(webp_path, format="WEBP", quality=85, method=6)
                except Exception as e:
                    print(f" ! webp encode failed for {png_path}: {e}")
                    webp_path = None  # fall back to PNG only

            meta_entries.append({
                "url": url,
                "title": title,
                "width": w,
                "height": "full_page",
                "image_path_png": os.path.relpath(png_path, start=out_root),
                "image_path_webp": os.path.relpath(webp_path, start=out_root) if webp_path else None,
                "checksum_png": sha256,
                "captured_at": datetime.now(timezone.utc).isoformat(),
                "source": "S1-docs",
                "label_hints": hints,
            })
    finally:
        await context.close()
        await browser.close()
    return meta_entries

async def main_async(args):
    viewports = args.viewports or DEFAULT_VIEWPORTS
    os.makedirs(args.out, exist_ok=True)
    manifest_path = os.path.join(args.out, "manifest.jsonl")
    weak_path = os.path.join(args.out, "weak_labels.jsonl")

    # read CSV
    rows = []
    with open(args.input, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            url = (row.get("url") or "").strip()
            if not url:
                continue
            hints = [h.strip() for h in (row.get("label_hints") or "")
                     .replace(";", ",").split(",") if h.strip()]
            rows.append((url, hints))
    if args.limit:
        rows = rows[: args.limit]

    async with async_playwright() as p:
        all_meta = []
        for idx, (url, hints) in enumerate(rows, start=1):
            print(f"[{idx}/{len(rows)}] {url}")
            try:
                entries = await snap_url(p, url, args.out, viewports, hints, args.webp)
                all_meta.extend(entries)
            except Exception as e:
                print(f" ! error: {url}: {e}")
            if args.delay_ms:
                await asyncio.sleep(args.delay_ms / 1000)

    with open(manifest_path, "a", encoding="utf-8") as mf:
        for m in all_meta:
            mf.write(json.dumps(m) + "")

    with open(weak_path, "a", encoding="utf-8") as wf:
        for m in all_meta:
            if m["label_hints"]:
                wf.write(json.dumps({
                    "image_path": m.get("image_path_webp") or m["image_path_png"],
                    "labels": m["label_hints"],
                    "source": "weak"
                }) + "")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Capture screenshots from seed URLs")
    parser.add_argument("--input", default="tools/seed_urls.csv", help="CSV with url,label_hints")
    parser.add_argument("--out", default="data/raw", help="Output root directory")
    parser.add_argument("--viewports", nargs="*", type=int, help="Viewport widths, e.g. 375 768 1280")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of URLs")
    parser.add_argument("--delay-ms", type=int, default=500, help="Delay between URLs")
    parser.add_argument("--webp", action="store_true", help="Also write .webp (smaller, good for LFS)")
    args = parser.parse_args()
    asyncio.run(main_async(args))