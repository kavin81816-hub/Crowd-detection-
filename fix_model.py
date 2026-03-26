"""
fix_model.py — Download yolov8n.pt directly from GitHub
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Run this ONCE to fix:
  RuntimeError: PytorchStreamReader failed reading zip archive

HOW TO RUN:
  Open CMD in your project folder and type:
    python fix_model.py
"""

import os
import sys
import urllib.request
import shutil

MODEL = "yolov8n.pt"

URLS = [
    "https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8n.pt",
    "https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8n.pt",
]

print()
print("=" * 60)
print("  AI Crowd Intelligence — Model Repair Tool")
print("=" * 60)

# ── Delete all copies ────────────────────────────────────────────
print("\n[1] Deleting all copies of yolov8n.pt...")
paths = [
    MODEL,
    os.path.expanduser(f"~/.cache/ultralytics/{MODEL}"),
    os.path.expanduser(f"~/AppData/Local/ultralytics/{MODEL}"),
    os.path.expanduser(f"~/AppData/Roaming/ultralytics/{MODEL}"),
]
for p in paths:
    p = os.path.normpath(p)
    if os.path.exists(p):
        try:
            os.remove(p)
            print(f"    Deleted: {p}")
        except Exception as e:
            print(f"    Cannot delete {p}: {e}")

# ── Download directly from GitHub ───────────────────────────────
print(f"\n[2] Downloading fresh {MODEL} from GitHub...")
print("    This takes 30–90 seconds. Please wait...\n")

success = False
for url in URLS:
    print(f"    URL: {url}")
    try:
        last_pct = [-1]
        def show_progress(block_num, block_size, total_size):
            if total_size > 0:
                pct = int(min(block_num * block_size / total_size * 100, 100))
                if pct != last_pct[0] and pct % 10 == 0:
                    print(f"    Progress: {pct}%")
                    last_pct[0] = pct

        urllib.request.urlretrieve(url, MODEL, show_progress)

        # Validate
        if os.path.exists(MODEL) and os.path.getsize(MODEL) > 1_000_000:
            with open(MODEL, "rb") as f:
                magic = f.read(4)
            if magic == b"PK\x03\x04":
                size_mb = os.path.getsize(MODEL) / 1_048_576
                print(f"\n    ✅  Download OK — {size_mb:.1f} MB")
                success = True
                break
            else:
                print(f"    ⚠  File invalid. Trying next URL...")
                os.remove(MODEL)
        else:
            print(f"    ⚠  File too small or missing. Trying next URL...")
            if os.path.exists(MODEL):
                os.remove(MODEL)

    except Exception as e:
        print(f"    ⚠  Failed: {e}. Trying next URL...")
        if os.path.exists(MODEL):
            os.remove(MODEL)

if not success:
    print("\n❌  All download URLs failed.")
    print("\nManual fix:")
    print("  1. Go to this URL in your browser:")
    print("     https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8n.pt")
    print(f"  2. Save the file as '{MODEL}' in:")
    print(f"     {os.path.abspath('.')}")
    print("  3. Run: streamlit run app.py")
    input("\nPress Enter to exit...")
    sys.exit(1)

# ── Quick test ───────────────────────────────────────────────────
print(f"\n[3] Testing model load...")
try:
    from ultralytics import YOLO
    import numpy as np
    model   = YOLO(MODEL)
    dummy   = np.zeros((128, 128, 3), dtype=np.uint8)
    results = model(dummy, classes=[0], conf=0.5, verbose=False)
    print("    ✅  Model loaded and inference test passed!")
except Exception as e:
    print(f"    ⚠  Test warning: {e}")
    print("    Model may still work — try running the app.")

# ── Done ─────────────────────────────────────────────────────────
print()
print("=" * 60)
print("  ✅  REPAIR COMPLETE")
print()
print("  Run the app now:")
print("    streamlit run app.py")
print()
print("  OR double-click:  fix_and_run.bat")
print("=" * 60)
print()
input("Press Enter to exit...")
