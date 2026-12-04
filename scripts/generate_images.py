#!/usr/bin/env python3
"""Generate missing illustrations with gflow-cli (nano2, 16:9), retrying each failure once."""
import glob, json, os, subprocess, sys, time


def normalize(target):
    """gflow may save as .jpg/.webp even when asked for .png; convert to the expected .png."""
    if os.path.exists(target) and os.path.getsize(target) > 10000:
        return True
    stem = os.path.splitext(target)[0]
    for alt in glob.glob(stem + ".*"):
        if alt == target or os.path.getsize(alt) < 10000:
            continue
        try:
            from PIL import Image
            Image.open(alt).convert("RGB").save(target, "PNG")
            os.remove(alt)
        except Exception as e:  # keep the alt file if conversion fails
            print("  convert failed:", e, flush=True)
            return True
        return True
    return False

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
cfg = json.load(open("prompts/gflow_image_prompts.json", encoding="utf-8"))
style = cfg["styleGuide"]
os.environ["GFLOW_CLI_UPDATE_CHECK"] = "0"


def gen(item):
    out = item["filename"]
    prompt = f"{item['prompt']} {style} Absolutely no text, no letters, no numbers, no captions anywhere in the image."
    cmd = ["gflow-cli", "image", "t2i", prompt, "--model", cfg.get("model", "nano2"),
           "--aspect", cfg.get("aspect", "16:9"), "--out-file", out]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    ok = normalize(out)
    if not ok:
        print(f"  stderr tail: {(r.stderr or r.stdout)[-600:]}", flush=True)
    return ok


failed = []
for item in cfg["images"]:
    f = item["filename"]
    if normalize(f):
        print(f"SKIP {f} (exists)", flush=True)
        continue
    for attempt in (1, 2):
        print(f"GEN  {f} attempt {attempt}", flush=True)
        try:
            if gen(item):
                print(f"OK   {f}", flush=True)
                break
        except subprocess.TimeoutExpired:
            print("  timeout", flush=True)
        time.sleep(3)
    else:
        failed.append(f)
        print(f"FAIL {f}", flush=True)

print("DONE. failed:", failed, flush=True)
sys.exit(1 if failed else 0)
