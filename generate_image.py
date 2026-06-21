#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Call Doubao Seedream-4.5 API to generate a landscape image."""

import requests
import base64
import json
import sys
from datetime import datetime

API_KEY = "YOUR_DOUBAO_API_KEY_HERE"
MODEL = "ep-20260621113354-8w2qq"  # Use endpoint ID
BASE_URL = "https://ark.cn-beijing.volces.com/api/v3"

PROMPT = (
    "Realistic photography style, epic wide-angle landscape: "
    "Majestic snow-capped mountains towering in the distance with pristine white peaks "
    "under a brilliant blue sky with soft white clouds. A crystal-clear winding river "
    "flowing through a lush green valley in the foreground, reflecting the mountains "
    "and sky on its surface. Several small birds flying low over the river. "
    "A silver passenger airplane high in the sky leaving a long white contrail trail. "
    "Warm golden sunlight illuminating the entire scene, highly detailed, "
    "8K resolution, vibrant colors, breathtaking natural scenery, "
    "professional nature photography, National Geographic style."
)

payload = {
    "model": MODEL,
    "prompt": PROMPT,
    "size": "2304x1728",  # 4:3 landscape aspect ratio
    "n": 1,
    "watermark": False,
}

headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {API_KEY}",
}

print(f"Calling endpoint: {MODEL}")
print(f"Prompt length: {len(PROMPT)} chars")

try:
    resp = requests.post(
        f"{BASE_URL}/images/generations",
        headers=headers,
        json=payload,
        timeout=180
    )

    print(f"Status: {resp.status_code}")

    if resp.status_code == 200:
        data = resp.json()
        print(f"Model: {data.get('model')}")
        print(f"Usage: {json.dumps(data.get('usage', {}), ensure_ascii=False)}")

        if "data" in data and len(data["data"]) > 0:
            item = data["data"][0]
            img_url = item.get("url", "")
            img_b64 = item.get("b64_json", "")

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = f"D:/轮滑/landscape_{timestamp}.png"

            if img_b64:
                print("Got base64 image data, decoding...")
                with open(filepath, "wb") as f:
                    f.write(base64.b64decode(img_b64))
                print(f"Image saved to: {filepath}")
                sys.exit(0)
            elif img_url:
                print(f"Got URL: {img_url[:80]}...")
                print("Downloading image from URL...")
                img_resp = requests.get(img_url, timeout=120)
                if img_resp.status_code == 200:
                    with open(filepath, "wb") as f:
                        f.write(img_resp.content)
                    print(f"Image saved to: {filepath}")
                    print(f"File size: {len(img_resp.content)} bytes")
                    sys.exit(0)
                else:
                    print(f"Download failed: {img_resp.status_code}")
            else:
                print(f"Data item keys: {list(item.keys())}")
                print(f"Data item: {json.dumps(item, ensure_ascii=False)[:500]}")
        else:
            print(f"No data array in response. Keys: {list(data.keys())}")
            print(f"Raw: {resp.text[:300]}")
    else:
        print(f"Error response: {resp.text[:500]}")

except Exception as e:
    print(f"Exception: {e}")
    import traceback
    traceback.print_exc()
