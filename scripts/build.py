#!/usr/bin/env python3
"""Build dist/if-no-jesus-game.html: one fully offline file with data + WebP images inlined as Base64."""
import base64, io, json, os, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
NAMES = ["cover"] + [f"v{v}_r{r}" for v in (1, 2) for r in range(1, 8)]
TARGET = 82 * 1024          # per-image ceiling (bytes)


def find(stem):
    for ext in (".png", ".jpg", ".jpeg", ".webp"):
        p = f"assets/images/{stem}{ext}"
        if os.path.exists(p):
            return p
    return None


def compress(path):
    src = Image.open(path).convert("RGB")
    best = None
    widths = (1600, 1440, 1280, 1152, 1024, 960)
    for width in widths:
        img = src.resize((width, round(width * src.height / src.width)), Image.LANCZOS)
        for q in range(82, 39, -4):
            buf = io.BytesIO()
            img.save(buf, "WEBP", quality=q, method=6)
            data = buf.getvalue()
            best = (data, width, q)
            if len(data) <= TARGET:
                if q >= 50 or width == widths[-1]:
                    return best
                break  # quality too low at this width -> try smaller width
    return best


def main():
    images, total, missing = {}, 0, []
    for n in NAMES:
        p = find(n)
        if not p:
            missing.append(n)
            continue
        data, w, q = compress(p)
        images[n] = "data:image/webp;base64," + base64.b64encode(data).decode()
        total += len(data)
        print(f"  {n:7s} {w}px q{q:<3d} {len(data)/1024:6.1f} KB")
    print(f"images: {len(images)}/15, raw {total/1024:.0f} KB")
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
    if size > 2 * 1024 * 1024:
        print("WARNING: exceeds 2 MB budget")
        sys.exit(2)


if __name__ == "__main__":
    main()
