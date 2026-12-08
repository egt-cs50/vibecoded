"""Generates icon.icns (and icon_preview.png) for Debate Sorter.
Pure Pillow + numpy, so it runs on any OS:  python make_icon.py"""
import io, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

K = 2                      # supersampling factor
N = 1024 * K
s = lambda v: int(round(v * K))


def gradient(top, bottom, size=N):
    t = np.linspace(0, 1, size)[:, None, None]
    a, b = np.array(top, float), np.array(bottom, float)
    return np.broadcast_to(a + (b - a) * t, (size, size, 3)).astype(np.uint8)


def squircle_mask(inset=100, n=5.0):
    """Apple-style continuous-corner rounded square."""
    c, r = N / 2, (1024 - 2 * inset) / 2 * K
    th = np.linspace(0, 2 * np.pi, 2000)
    cs, sn = np.cos(th), np.sin(th)
    x = c + r * np.sign(cs) * np.abs(cs) ** (2 / n)
    y = c + r * np.sign(sn) * np.abs(sn) ** (2 / n)
    m = Image.new("L", (N, N), 0)
    ImageDraw.Draw(m).polygon(list(zip(x, y)), fill=255)
    return m


def build():
    mask = squircle_mask()

    # Background: deep indigo -> near-black navy, with a cool glow top-left
    bg = Image.fromarray(gradient((38, 58, 118), (8, 12, 28)), "RGB").convert("RGBA")
    yy, xx = np.mgrid[0:N, 0:N]
    glow = np.clip(1 - np.hypot(xx - N * 0.28, yy - N * 0.18) / (N * 0.75), 0, 1) ** 2
    g = Image.new("RGBA", (N, N), (88, 130, 255, 0))
    g.putalpha(Image.fromarray((glow * 120).astype(np.uint8), "L"))
    bg = Image.alpha_composite(bg, g)

    # Soft glass highlight over the upper half
    hl = np.clip(1 - yy / (N * 0.55), 0, 1) ** 1.5
    h = Image.new("RGBA", (N, N), (255, 255, 255, 0))
    h.putalpha(Image.fromarray((hl * 34).astype(np.uint8), "L"))
    bg = Image.alpha_composite(bg, h)

    body = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    body.paste(bg, mask=mask)

    # Scales of justice, drawn as a mask then filled with a gold gradient
    gm = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(gm)
    cx = 512
    d.rounded_rectangle([s(262), s(317), s(762), s(343)], s(13), fill=255)       # beam
    d.rounded_rectangle([s(497), s(318), s(527), s(772)], s(15), fill=255)       # post
    d.rounded_rectangle([s(352), s(758), s(672), s(794)], s(18), fill=255)       # base
    d.ellipse([s(cx - 36), s(330 - 36), s(cx + 36), s(330 + 36)], fill=255)      # pivot
    d.ellipse([s(cx - 24), s(246), s(cx + 24), s(294)], fill=255)                # finial
    d.rectangle([s(cx - 6), s(290), s(cx + 6), s(330)], fill=255)
    for pc in (282, 742):                                                         # two pans
        for dx in (-95, 95):
            d.line([s(pc), s(336), s(pc + dx), s(580)], fill=255, width=s(9))
        d.pieslice([s(pc - 95), s(580 - 70), s(pc + 95), s(580 + 70)], 0, 180, fill=255)
        d.ellipse([s(pc - 14), s(336 - 14), s(pc + 14), s(336 + 14)], fill=255)  # hooks
    gm = gm.filter(ImageFilter.GaussianBlur(0.6 * K))                            # soften edges

    gold = Image.fromarray(gradient((255, 236, 176), (214, 160, 62)), "RGB").convert("RGBA")

    shadow = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    shadow.putalpha(gm.filter(ImageFilter.GaussianBlur(14 * K)).point(lambda v: int(v * 0.55)))
    shadow = shadow.transform(shadow.size, Image.AFFINE, (1, 0, 0, 0, 1, -14 * K))
    body = Image.alpha_composite(body, shadow)
    glyph = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    glyph.paste(gold, mask=gm)
    body = Image.alpha_composite(body, glyph)

    # Hairline inner border for a polished edge
    border = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    ImageDraw.Draw(border).polygon(
        [p for p in _outline(mask)], outline=(255, 255, 255, 38), width=s(2))
    body = Image.alpha_composite(body, border)

    # Drop shadow beneath the whole icon
    sh = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    sh.putalpha(mask.filter(ImageFilter.GaussianBlur(22 * K)).point(lambda v: int(v * 0.45)))
    sh = sh.transform(sh.size, Image.AFFINE, (1, 0, 0, 0, 1, -16 * K))
    return Image.alpha_composite(sh, body).resize((1024, 1024), Image.LANCZOS)


def _outline(mask, n=5.0, inset=100):
    c, r = N / 2, (1024 - 2 * inset) / 2 * K
    th = np.linspace(0, 2 * np.pi, 2000)
    cs, sn = np.cos(th), np.sin(th)
    return list(zip(c + r * np.sign(cs) * np.abs(cs) ** (2 / n),
                    c + r * np.sign(sn) * np.abs(sn) ** (2 / n)))


def write_icns(img, path):
    # (type code, pixel size) for every size macOS expects, PNG-encoded
    chunks = [("icp4", 16), ("icp5", 32), ("ic11", 32), ("ic12", 64), ("ic07", 128),
              ("ic13", 256), ("ic08", 256), ("ic14", 512), ("ic09", 512), ("ic10", 1024)]
    cache, body = {}, b""
    for code, px in chunks:
        if px not in cache:
            buf = io.BytesIO()
            img.resize((px, px), Image.LANCZOS).save(buf, "PNG", optimize=True)
            cache[px] = buf.getvalue()
        body += code.encode() + struct.pack(">I", len(cache[px]) + 8) + cache[px]
    with open(path, "wb") as f:
        f.write(b"icns" + struct.pack(">I", len(body) + 8) + body)


if __name__ == "__main__":
    icon = build()
    icon.save("icon_preview.png")
    write_icns(icon, "icon.icns")
    print("wrote icon.icns and icon_preview.png")
