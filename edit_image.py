#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Use Doubao Seedream to edit an image - clean up the ground."""

import requests
import base64
import json
import sys
from datetime import datetime
from PIL import Image
import io

API_KEY = "YOUR_DOUBAO_API_KEY_HERE"
MODEL = "ep-20260621113354-8w2qq"
BASE_URL = "https://ark.cn-beijing.volces.com/api/v3"

INPUT_PATH = r"c:\Users\Administrator\Desktop\图片1.png"
OUTPUT_PATH = r"D:\轮滑\landscape_cleaned.png"

# Read and encode the image
print(f"Reading: {INPUT_PATH}")
img = Image.open(INPUT_PATH)
print(f"Original size: {img.size}")

# Resize to meet API requirements (min 3686400 pixels, max dimension reasonable)
w, h = img.size
min_pixels = 3686400
current_pixels = w * h
# Target: fit within reasonable size but above minimum
max_dim = max(w, h)
if current_pixels > 5000000 or max_dim > 2500:
    # Scale to have max dim of 2304 (gives ~4MP for most aspect ratios)
    target_max = 2304
    scale = target_max / max_dim
    new_size = (int(w * scale), int(h * scale))
    # Ensure above minimum
    if new_size[0] * new_size[1] < min_pixels:
        scale = (min_pixels / current_pixels) ** 0.5
        new_size = (max(1, int(w * scale)), max(1, int(h * scale)))
    img = img.resize(new_size, Image.LANCZOS)
    print(f"Resized to: {img.size}, pixels: {img.size[0] * img.size[1]}")

# Save to bytes and encode
buf = io.BytesIO()
img.save(buf, format="PNG")
img_bytes = buf.getvalue()
img_b64 = base64.b64encode(img_bytes).decode("ascii")
print(f"Encoded size: {len(img_b64)} chars")

PROMPT = (
    "Edit this image: Remove all unwanted objects, debris, clutter, trash, and items "
    "from the ground and floor area. Make the ground clean, natural, and tidy. "
    "Keep everything else exactly the same - the same scene, same people (if any), "
    "same buildings, same sky, same lighting, same colors, same composition. "
    "Only clean up and remove things from the ground surface. "
    "If there are items on the ground, replace them with the natural ground texture."
)

payload = {
    "model": MODEL,
    "prompt": PROMPT,
    "image": f"data:image/png;base64,{img_b64}",
    "size": f"{img.size[0]}x{img.size[1]}",
    "n": 1,
    "watermark": False,
}

headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {API_KEY}",
}

print(f"Prompt: {PROMPT[:120]}...")
print("Calling API for image editing...")

try:
    resp = requests.post(
        f"{BASE_URL}/images/generations",
        headers=headers,
        json=payload,
        timeout=300
    )

    print(f"Status: {resp.status_code}")

    if resp.status_code == 200:
        data = resp.json()
        print(f"Model: {data.get('model')}")
        print(f"Usage: {json.dumps(data.get('usage', {}), ensure_ascii=False)}")

        if "data" in data and len(data["data"]) > 0:
            item = data["data"][0]
            img_url = item.get("url", "")
            img_b64_out = item.get("b64_json", "")

            if img_b64_out:
                print("Got base64 image, decoding...")
                with open(OUTPUT_PATH, "wb") as f:
                    f.write(base64.b64decode(img_b64_out))
                print(f"Saved to: {OUTPUT_PATH}")
            elif img_url:
                print(f"Downloading from URL...")
                img_resp = requests.get(img_url, timeout=120)
                if img_resp.status_code == 200:
                    with open(OUTPUT_PATH, "wb") as f:
                        f.write(img_resp.content)
                    print(f"Saved to: {OUTPUT_PATH}")
                    print(f"Size: {len(img_resp.content)} bytes")
                else:
                    print(f"Download failed: {img_resp.status_code}")
            else:
                print(f"Data keys: {list(item.keys())}")
                print(f"Data: {json.dumps(item, ensure_ascii=False)[:400]}")
        else:
            print(f"No data. Keys: {list(data.keys())}")
    else:
        print(f"Error: {resp.text[:500]}")

except Exception as e:
    print(f"Exception: {e}")
    import traceback
    traceback.print_exc()
