"""Profile pictures for MRU Student Now.

Uploaded photos are passed in as bytes. Everyone else gets a stable
initials avatar so listings, messages, and bookings still show a face.
"""

import base64
import hashlib
import html

_PALETTE = (
    "#1B4F72",
    "#0E6655",
    "#6C3483",
    "#922B21",
    "#1A5276",
    "#9A6B12",
    "#1B3152",
    "#7D3C98",
)


def initials(name):
    parts = [part for part in str(name or "").replace("@", " ").split() if part]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def color_for(name):
    digest = hashlib.md5(str(name or "").strip().lower().encode()).hexdigest()
    return _PALETTE[int(digest[:2], 16) % len(_PALETTE)]


def svg_data_uri(name):
    letters = html.escape(initials(name))
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">'
        f'<rect width="128" height="128" rx="64" fill="{color_for(name)}"/>'
        '<text x="64" y="64" dy="0.35em" text-anchor="middle" fill="#F0F4FF" '
        'font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="52" font-weight="700">'
        f"{letters}</text></svg>"
    )
    encoded = base64.b64encode(svg.encode()).decode()
    return f"data:image/svg+xml;base64,{encoded}"


def img_html(name, image_bytes=None, mime="image/jpeg", size=40):
    """Round <img> tag. Uses the uploaded photo when image_bytes is set."""
    if image_bytes:
        encoded = base64.b64encode(image_bytes).decode()
        src = f"data:{mime};base64,{encoded}"
    else:
        src = svg_data_uri(name)
    px = int(size)
    return (
        f'<img src="{src}" alt="" width="{px}" height="{px}" '
        f'style="width:{px}px;height:{px}px;border-radius:50%;object-fit:cover;'
        'border:2px solid rgba(142,186,255,0.85);flex:0 0 auto;background:#142849;" />'
    )
