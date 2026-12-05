#!/usr/bin/env python3
"""Build dist/if-no-jesus-game.html: one fully offline file with data + WebP images inlined as Base64."""
import base64, hashlib, io, json, os, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
NAMES = ["cover"] + [f"v{v}_r{r}" for v in (1, 2) for r in range(1, 8)]
PROLOGUE_NAMES = ["prologue_room", "prologue_santa", "prologue_drop"]
NOTE_NAMES = ["note_v1_r1", "note_v1_r3", "note_v1_r4", "note_v1_r7", "note_v2_r1", "note_v2_r3", "note_v2_r5", "note_v2_r7"]
CROSS_STORY_NAMES = ["cross_story_prison", "cross_story_miracle"]
TESTIMONY_NAMES = ["billy_1", "billy_2", "thomas_1", "thomas_01", "thomas_02", "thomas_3", "thomas_4_blurred"]
TARGET = 82 * 1024          # per-scene ceiling (bytes)
PROLOGUE_TARGET = 70 * 1024 # per-prologue backdrop ceiling (bytes)
NOTE_TARGET = 24 * 1024     # per-note thumbnail ceiling (bytes)
CROSS_STORY_TARGET = 65 * 1024 # per-story backdrop ceiling (bytes)
TESTIMONY_TARGET = 58 * 1024
CACHE_DIR = ".cache/webp"


def find(stem):
    for folder in ("assets/images", "assets/testimony"):
        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            p = f"{folder}/{stem}{ext}"
            if os.path.exists(p):
                return p
    return None


def compress(path, widths=(1600, 1440, 1280, 1152, 1024, 960), target=TARGET, min_q=42):
    st = os.stat(path)
    key = hashlib.sha1(f"{path}:{st.st_mtime_ns}:{st.st_size}:{widths}:{target}:{min_q}".encode()).hexdigest()[:16]
    cpath = os.path.join(CACHE_DIR, f"{key}.json")
    if os.path.exists(cpath):
        meta = json.load(open(cpath, encoding="utf-8"))
        bpath = os.path.join(CACHE_DIR, f"{key}.webp")
        if os.path.exists(bpath):
            return open(bpath, "rb").read(), meta["w"], meta["q"]

    src = Image.open(path).convert("RGB")
    best = None
    for width in widths:
        img = src.resize((width, round(width * src.height / src.width)), Image.LANCZOS)
        for q in range(82, min_q - 1, -4):
            buf = io.BytesIO()
            img.save(buf, "WEBP", quality=q, method=6)
            data = buf.getvalue()
            best = (data, width, q)
            if len(data) <= target:
                if q >= 50 or width == widths[-1]:
                    os.makedirs(CACHE_DIR, exist_ok=True)
                    open(os.path.join(CACHE_DIR, f"{key}.webp"), "wb").write(data)
                    json.dump({"w": width, "q": q}, open(cpath, "w", encoding="utf-8"))
                    return best
                break  # quality too low at this width -> try smaller width
    os.makedirs(CACHE_DIR, exist_ok=True)
    open(os.path.join(CACHE_DIR, f"{key}.webp"), "wb").write(best[0])
    json.dump({"w": best[1], "q": best[2]}, open(cpath, "w", encoding="utf-8"))
    return best


def main():
    images, total, missing = {}, 0, []
    all_specs = (
        [(n, (1600, 1440, 1280, 1152, 1024, 960), TARGET) for n in NAMES]
        + [(n, (1440, 1280, 1152, 1024, 960), PROLOGUE_TARGET) for n in PROLOGUE_NAMES]
        + [(n, (480, 420), NOTE_TARGET) for n in NOTE_NAMES]
        + [(n, (1440, 1280, 1152, 1024, 960), CROSS_STORY_TARGET) for n in CROSS_STORY_NAMES]
        + [(n, (1280, 1024, 900, 760), TESTIMONY_TARGET) for n in TESTIMONY_NAMES]
    )
    for n, widths, target in all_specs:
        p = find(n)
        if not p:
            missing.append(n)
            continue
        data, w, q = compress(p, widths=widths, target=target)
        images[n] = "data:image/webp;base64," + base64.b64encode(data).decode()
        total += len(data)
        print(f"  {n:17s} {w}px q{q:<3d} {len(data)/1024:6.1f} KB")
    print(f"images: {len(images)}/{len(all_specs)}, raw {total/1024:.0f} KB")
    if missing:
        print("WARNING missing images:", missing)

    data = json.load(open("data/game_data.json", encoding="utf-8"))
    tpl = open("src/game.html", encoding="utf-8").read()
    safe = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    out = tpl.replace("/*__GAME_DATA__*/null", safe(data)).replace("/*__IMAGES__*/{}", safe(images))
    assert "__GAME_DATA__" not in out and "__IMAGES__" not in out
    os.makedirs("dist", exist_ok=True)
    dst = "dist/if-no-jesus-game.html"
    open(dst, "w", encoding="utf-8").write(out)
    size = os.path.getsize(dst)
    print(f"wrote {dst}: {size/1024/1024:.2f} MB")
    if size > 3.5 * 1024 * 1024:
        print("WARNING: exceeds 3.5 MB budget")
        sys.exit(2)


if __name__ == "__main__":
    main()
