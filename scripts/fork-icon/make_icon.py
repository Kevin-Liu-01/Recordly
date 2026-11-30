"""Recolor Recordly's blue icon to crimson, add gold sparkles and an optional avatar badge.

Usage: python3 make_icon.py <blue-1024.png> <out.png> <mac|rounded|flat> [avatar.png]
       python3 make_icon.py all <upstream-ref> [avatar.png]

`all` rewrites every icon in icons/ and public/app-icons/ from the blue masters at
<upstream-ref>: public/app-icons/recordlymac-512.png (mac) and
icons/icons/png/1024x1024.png (rounded). Run it from the repository root. Commit
icons made without the avatar; the badge is for a local build. Needs Pillow and NumPy.
"""
import io
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter


def rgb_to_hsv(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    maxc = rgb.max(-1)
    minc = rgb.min(-1)
    delta = maxc - minc
    v = maxc
    s = np.where(maxc > 1e-6, delta / np.maximum(maxc, 1e-6), 0.0)
    safe = np.maximum(delta, 1e-6)
    rc, gc, bc = (maxc - r) / safe, (maxc - g) / safe, (maxc - b) / safe
    h = np.where(r == maxc, bc - gc, np.where(g == maxc, 2.0 + rc - bc, 4.0 + gc - rc))
    h = np.where(delta > 1e-6, (h / 6.0) % 1.0, 0.0)
    return h, s, v


def hsv_to_rgb(h, s, v):
    i = np.floor(h * 6.0).astype(int) % 6
    f = h * 6.0 - np.floor(h * 6.0)
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    choices = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)]
    out = np.zeros(h.shape + (3,), dtype=np.float32)
    for index, (rr, gg, bb) in enumerate(choices):
        mask = i == index
        out[..., 0] = np.where(mask, rr, out[..., 0])
        out[..., 1] = np.where(mask, gg, out[..., 1])
        out[..., 2] = np.where(mask, bb, out[..., 2])
    return out


def recolor(image):
    """Blue -> crimson at the top, warming to red-orange at the bottom."""
    data = np.asarray(image.convert("RGBA")).astype(np.float32) / 255.0
    rgb, alpha = data[..., :3], data[..., 3]
    h, s, v = rgb_to_hsv(rgb)
    height = rgb.shape[0]
    y = np.linspace(0.0, 1.0, height)[:, None] * np.ones((1, rgb.shape[1]))

    saturated = s > 0.25
    source_hue = float(np.median(h[saturated & (alpha > 0.9)]))
    target = (0.968 + 0.05 * y) % 1.0  # 348 deg at the top to 6 deg at the bottom
    new_h = (target + (h - source_hue)) % 1.0

    # Deepen the bright top so it reads crimson rather than neon, and keep the
    # pale bottom red instead of salmon. Pale glass highlights barely change.
    weight = np.clip((s - 0.18) / 0.25, 0.0, 1.0)
    new_v = v * (1.0 - weight * (0.16 - 0.08 * y))
    new_s = np.clip(s + weight * (1.0 - s) * (0.28 * y), 0.0, 1.0)
    out = hsv_to_rgb(new_h, new_s, new_v)
    result = np.dstack([out, alpha])
    return Image.fromarray((np.clip(result, 0, 1) * 255).astype(np.uint8), "RGBA")


def sparkle_mask(size, cx, cy, radius, scale=4, power=2.6):
    """Four-point star with concave sides, supersampled for smooth edges."""
    big = Image.new("L", (size * scale, size * scale), 0)
    t = np.linspace(0, 2 * np.pi, 720, endpoint=False)
    cos, sin = np.cos(t), np.sin(t)
    xs = cx + radius * np.sign(cos) * np.abs(cos) ** power
    ys = cy + radius * np.sign(sin) * np.abs(sin) ** power
    ImageDraw.Draw(big).polygon(
        [(x * scale, y * scale) for x, y in zip(xs, ys)], fill=255
    )
    return big.resize((size, size), Image.LANCZOS)


def add_sparkles(image, stars):
    size = image.size[0]
    base = image.copy()
    # Everything added stays inside the icon's own shape.
    shape = image.getchannel("A")

    star_alpha = Image.new("L", (size, size), 0)
    for cx, cy, radius in stars:
        star_alpha = ImageChops.lighter(
            star_alpha, sparkle_mask(size, cx * size, cy * size, radius * size)
        )

    # Warm glow behind the stars.
    glow = star_alpha.filter(ImageFilter.GaussianBlur(size * 0.016))
    glow = ImageChops.multiply(glow.point(lambda value: int(value * 0.6)), shape)
    glow_layer = Image.new("RGBA", (size, size), (255, 214, 120, 0))
    glow_layer.putalpha(glow)
    base = Image.alpha_composite(base, glow_layer)

    # Gold body: pale champagne at the top to deep gold at the bottom.
    gradient = np.zeros((size, size, 4), dtype=np.uint8)
    top = np.array([255, 246, 214], dtype=np.float32)
    bottom = np.array([246, 184, 58], dtype=np.float32)
    mix = np.linspace(0, 1, size)[:, None, None]
    gradient[..., :3] = (top * (1 - mix) + bottom * mix).astype(np.uint8)
    gradient[..., 3] = np.asarray(ImageChops.multiply(star_alpha, shape))
    base = Image.alpha_composite(base, Image.fromarray(gradient, "RGBA"))

    # White glint in each star's center.
    glint = Image.new("L", (size, size), 0)
    for cx, cy, radius in stars:
        glint = ImageChops.lighter(
            glint,
            sparkle_mask(size, cx * size, cy * size, radius * size * 0.42, power=3.2),
        )
    glint_layer = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    glint_layer.putalpha(glint.point(lambda value: int(value * 0.9)))
    return Image.alpha_composite(base, glint_layer)


def rounded_mask(size, box, radius, scale=4):
    big = Image.new("L", (size * scale, size * scale), 0)
    ImageDraw.Draw(big).rounded_rectangle(
        [coordinate * scale for coordinate in box], radius=radius * scale, fill=255
    )
    return big.resize((size, size), Image.LANCZOS)


def badge_center_inside(shape, outer, margin):
    """The point nearest the bottom-right corner, on the diagonal, where a badge of
    width `outer` plus `margin` stays inside the icon's opaque shape. macOS 26 puts an
    icon whose outline is not a plain rounded square on a gray plate, so the badge
    must not change the outline."""
    size = shape.size[0]
    solid = np.asarray(shape) > 250
    reach = outer / 2 + margin
    for center in np.arange(size - reach, size / 2, -2.0):
        box = (center - reach, center - reach, center + reach, center + reach)
        badge = np.asarray(rounded_mask(size, box, reach * 0.6)) > 8
        if not (badge & ~solid).any():
            return center
    return size / 2


def add_avatar_badge(image, avatar_path, badge_size, border, margin):
    """A rounded tag with the owner's avatar in the icon's bottom-right corner,
    kept inside the icon's shape."""
    size = image.size[0]
    outer = badge_size * size
    cx = cy = badge_center_inside(image.getchannel("A"), outer, margin * size)
    ring = border * size
    radius = outer * 0.3
    box = (cx - outer / 2, cy - outer / 2, cx + outer / 2, cy + outer / 2)
    inner_box = (box[0] + ring, box[1] + ring, box[2] - ring, box[3] - ring)
    base = image.copy()

    # Soft shadow under the tag.
    shadow_box = (box[0], box[1] + outer * 0.02, box[2], box[3] + outer * 0.02)
    shadow = rounded_mask(size, shadow_box, radius).filter(ImageFilter.GaussianBlur(outer * 0.03))
    shadow_layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    shadow_layer.putalpha(shadow.point(lambda value: int(value * 0.28)))
    base = Image.alpha_composite(base, shadow_layer)

    # White rim.
    rim = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    rim.putalpha(rounded_mask(size, box, radius))
    base = Image.alpha_composite(base, rim)

    # Avatar, cropped in on the face.
    avatar = Image.open(avatar_path).convert("RGB")
    width, height = avatar.size
    crop = min(width, height) * 0.74
    left, top = (width - crop) / 2, (height - crop) / 2 - crop * 0.03
    avatar = avatar.crop((left, top, left + crop, top + crop))
    inner = int(round(inner_box[2] - inner_box[0]))
    avatar = avatar.resize((inner, inner), Image.LANCZOS)
    photo = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    photo.paste(avatar, (int(round(inner_box[0])), int(round(inner_box[1]))))
    photo.putalpha(rounded_mask(size, inner_box, radius - ring))
    return Image.alpha_composite(base, photo)


# Star centers and radii as fractions of the icon size.
STARS = {
    # macOS squircle with transparent margin.
    "mac": [(0.785, 0.222, 0.07), (0.848, 0.318, 0.024), (0.712, 0.148, 0.014)],
    # Rounded square with transparent corners.
    "rounded": [(0.80, 0.20, 0.078), (0.875, 0.30, 0.027), (0.71, 0.12, 0.016)],
    # Full-bleed square.
    "flat": [(0.835, 0.165, 0.085), (0.915, 0.275, 0.030), (0.735, 0.085, 0.018)],
}
# Badge width, rim and the clearance it keeps from the icon's edge.
BADGES = {
    "mac": (0.24, 0.015, 0.03),
    "rounded": (0.26, 0.015, 0.03),
    "flat": (0.27, 0.015, 0.03),
}


def make(image, layout, avatar_path=None):
    image = image.convert("RGBA")
    if image.size[0] != 1024:
        image = image.resize((1024, 1024), Image.LANCZOS)
    icon = add_sparkles(recolor(image), STARS[layout])
    if avatar_path:
        icon = add_avatar_badge(icon, avatar_path, *BADGES[layout])
    return icon


def make_all(ref, avatar_path=None):
    def git(*args):
        return subprocess.run(["git", *args], check=True, capture_output=True).stdout

    def master(path):
        return Image.open(io.BytesIO(git("show", f"{ref}:{path}")))

    rounded = make(master("icons/icons/png/1024x1024.png"), "rounded", avatar_path)
    mac = make(master("public/app-icons/recordlymac-512.png"), "mac", avatar_path)
    for path in git("ls-tree", "--name-only", ref, "icons/icons/png/", "public/app-icons/").decode().split():
        match = re.fullmatch(r"(?:(\d+)x\1|recordly-(\d+)|recordlymac-(\d+))\.png", os.path.basename(path))
        if match:
            size = int(next(group for group in match.groups() if group))
            source = mac if match.group(3) else rounded
            source.resize((size, size), Image.LANCZOS).save(path)
    with tempfile.TemporaryDirectory() as directory:
        iconset = os.path.join(directory, "icon.iconset")
        os.mkdir(iconset)
        for size in (16, 32, 128, 256, 512):
            rounded.resize((size, size), Image.LANCZOS).save(f"{iconset}/icon_{size}x{size}.png")
            rounded.resize((size * 2, size * 2), Image.LANCZOS).save(f"{iconset}/icon_{size}x{size}@2x.png")
        subprocess.run(["iconutil", "-c", "icns", iconset, "-o", "icons/icons/mac/icon.icns"], check=True)


if __name__ == "__main__":
    if sys.argv[1] == "all":
        make_all(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    else:
        source, destination, layout = sys.argv[1], sys.argv[2], sys.argv[3]
        make(Image.open(source), layout, sys.argv[4] if len(sys.argv) > 4 else None).save(destination)
