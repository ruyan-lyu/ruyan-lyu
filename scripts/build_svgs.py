#!/usr/bin/env python3
"""
Build dual-theme Anime Girl Black Art (Sumi-e / Editorial Noir) SVG assets
for https://github.com/ruyan-lyu

Usage:
  1. Drop any custom anime black-art portrait as assets/art.png (or .jpg/.webp)
     (falls back to assets/banner.jpg if present, or pure sumi-e gallery if absent).
  2. Run: python3 scripts/build_svgs.py
"""

import base64
import io
import os
from pathlib import Path
from PIL import Image, ImageEnhance, ImageOps

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

THEMES = {
    "dark": {
        "bg_start": "#070709",
        "bg_end": "#0E0E12",
        "ink": "#ECEAE4",
        "muted": "#7A7A82",
        "hairline": "rgba(236,234,228,0.14)",
        "hairline_strong": "rgba(236,234,228,0.28)",
        "mist_a": "#ECEAE4",
        "mist_b": "#7A7A82",
        "accent": "#B8292F",
        "seal_text": "#F2EFE9",
        "grain_opacity": "0.045",
        "plate_bg": "#09090C",
    },
    "light": {
        "bg_start": "#F2EFE9",
        "bg_end": "#EAE6DD",
        "ink": "#0C0C0F",
        "muted": "#5E5E66",
        "hairline": "rgba(12,12,15,0.14)",
        "hairline_strong": "rgba(12,12,15,0.28)",
        "mist_a": "#0C0C0F",
        "mist_b": "#5E5E66",
        "accent": "#B8292F",
        "seal_text": "#F2EFE9",
        "grain_opacity": "0.035",
        "plate_bg": "#111115",
    },
}


def find_artwork() -> Path | None:
    candidates = [
        ASSETS / "art.png",
        ASSETS / "art.webp",
        ASSETS / "art.jpg",
        ASSETS / "art.jpeg",
        ASSETS / "banner.jpg",
    ]
    for path in candidates:
        if path.exists():
            return path
    return None


def prepare_monochrome_art(src: Path, mode: str, target_w: int = 620, target_h: int = 440) -> str:
    """Convert artwork into refined monochrome sumi-e black art and return base64 JPEG data URI."""
    im = Image.open(src).convert("RGB")
    w, h = im.size

    # Crop right-weighted portrait framing if ultra-wide so subject stays centered in right gallery zone
    target_ratio = target_w / target_h
    cur_ratio = w / h
    if cur_ratio > target_ratio:
        crop_w = int(h * target_ratio)
        # Subject in banner.jpg sits right-of-center; shift crop slightly right
        left = min(w - crop_w, int((w - crop_w) * 0.72))
        im = im.crop((left, 0, left + crop_w, h))
    else:
        crop_h = int(w / target_ratio)
        top = max(0, int((h - crop_h) * 0.2))
        im = im.crop((0, top, w, top + crop_h))

    im = im.resize((target_w, target_h), Image.Resampling.LANCZOS)

    # Convert to rich monochrome ink
    gray = ImageOps.grayscale(im)
    gray = ImageOps.autocontrast(gray, cutoff=1)
    gray = ImageEnhance.Contrast(gray).enhance(1.22 if mode == "dark" else 1.28)
    gray = ImageEnhance.Brightness(gray).enhance(0.95 if mode == "dark" else 1.03)
    gray = ImageEnhance.Sharpness(gray).enhance(1.15)

    # Subtle archival paper/carbon duotone tinting
    if mode == "dark":
        # Deep carbon blacks (#070709) to warm ivory paper highlights (#ECEAE4)
        tinted = ImageOps.colorize(gray, black="#070709", white="#ECEAE4")
    else:
        # Deep sumi ink (#0C0C0F) to warm washi highlights (#F2EFE9)
        tinted = ImageOps.colorize(gray, black="#0C0C0F", white="#F2EFE9")

    buf = io.BytesIO()
    tinted.save(buf, format="JPEG", quality=84, optimize=True, progressive=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def render_hero(mode: str, art_path: Path | None) -> str:
    t = THEMES[mode]
    art_uri = prepare_monochrome_art(art_path, mode) if art_path else None

    if art_uri:
        if mode == "dark":
            # Seamless feathered dissolve into carbon dark background
            art_layer = f"""
  <g clip-path="url(#art-frame-clip)">
    <image x="556" y="0" width="644" height="440" preserveAspectRatio="xMidYMid slice"
           href="{art_uri}" mask="url(#art-fade-mask)" opacity="0.95" />
  </g>"""
        else:
            # Editorial museum print plate on warm washi paper with hairline frame
            art_layer = f"""
  <g>
    <rect x="610" y="34" width="540" height="352" fill="{t['plate_bg']}" />
    <image x="610" y="34" width="540" height="352" preserveAspectRatio="xMidYMid slice"
           href="{art_uri}" opacity="0.96" />
    <rect x="610" y="34" width="540" height="352" fill="none" stroke="{t['hairline_strong']}" stroke-width="1" />
    <text x="610" y="404" class="mono-xs" fill="{t['muted']}">FIG. 01  —  SUMI-E PLATE</text>
    <text x="1150" y="404" text-anchor="end" class="mono-xs" fill="{t['muted']}">EDITION 01 / MONOCHROME</text>
  </g>"""
    else:
        # Pure sumi-e gallery fallback (enso ink circle + willow silhouette, zero fake anatomy)
        art_layer = f"""
  <g>
    <circle cx="880" cy="220" r="136" fill="none" stroke="{t['ink']}" stroke-width="10"
            stroke-linecap="round" stroke-dasharray="760 120" opacity="0.16" class="enso-draw" />
    <circle cx="880" cy="220" r="112" fill="none" stroke="{t['hairline_strong']}" stroke-width="0.9" stroke-dasharray="4 6" />
    <text x="880" y="226" text-anchor="middle" class="mono-xs" fill="{t['muted']}">PLATE RESERVED  ·  ASSETS/ART.PNG</text>
  </g>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="440" viewBox="0 0 1200 440" role="img" aria-label="ruyan-lyu — Ruyan · 柳如烟">
  <defs>
    <linearGradient id="bg-grad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{t['bg_start']}" />
      <stop offset="100%" stop-color="{t['bg_end']}" />
    </linearGradient>

    <linearGradient id="art-fade-x" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#000000" />
      <stop offset="28%" stop-color="#ffffff" />
      <stop offset="88%" stop-color="#ffffff" />
      <stop offset="100%" stop-color="#000000" />
    </linearGradient>

    <linearGradient id="art-fade-y" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#222222" />
      <stop offset="10%" stop-color="#ffffff" />
      <stop offset="84%" stop-color="#ffffff" />
      <stop offset="100%" stop-color="#000000" />
    </linearGradient>

    <mask id="art-fade-mask">
      <rect x="556" y="0" width="644" height="440" fill="url(#art-fade-x)" />
      <rect x="556" y="0" width="644" height="440" fill="url(#art-fade-y)" style="mix-blend-mode: multiply" />
    </mask>

    <clipPath id="art-frame-clip">
      <rect x="556" y="16" width="628" height="408" />
    </clipPath>

    <linearGradient id="mist-grad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['mist_a']}" stop-opacity="0" />
      <stop offset="45%" stop-color="{t['mist_a']}" stop-opacity="0.10" />
      <stop offset="100%" stop-color="{t['mist_b']}" stop-opacity="0" />
    </linearGradient>

    <linearGradient id="rail-sheen" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['ink']}" stop-opacity="0" />
      <stop offset="50%" stop-color="{t['ink']}" stop-opacity="0.45" />
      <stop offset="100%" stop-color="{t['ink']}" stop-opacity="0" />
    </linearGradient>

    <filter id="paper-grain" x="0%" y="0%" width="100%" height="100%">
      <feTurbulence type="fractalNoise" baseFrequency="0.78" numOctaves="2" stitchTiles="stitch" result="noise" />
      <feColorMatrix type="saturate" values="0" in="noise" result="mono" />
    </filter>
  </defs>

  <style>
    .serif-title {{
      font-family: 'Noto Serif CJK SC', 'Noto Serif JP', 'Iowan Old Style', 'Georgia', serif;
      font-size: 56px;
      font-weight: 500;
      letter-spacing: 0.06em;
      fill: {t['ink']};
    }}
    .serif-hanzi {{
      font-family: 'Noto Serif CJK SC', 'Noto Serif JP', 'Iowan Old Style', 'Georgia', serif;
      font-size: 26px;
      font-weight: 400;
      fill: {t['ink']};
    }}
    .serif-bio {{
      font-family: 'Noto Serif CJK SC', 'Noto Serif JP', 'Iowan Old Style', 'Georgia', serif;
      font-size: 15px;
      letter-spacing: 0.22em;
      fill: {t['muted']};
    }}
    .mono-label {{
      font-family: 'JetBrains Mono', ui-monospace, 'SFMono-Regular', monospace;
      font-size: 11px;
      letter-spacing: 0.24em;
      fill: {t['muted']};
    }}
    .mono-xs {{
      font-family: 'JetBrains Mono', ui-monospace, 'SFMono-Regular', monospace;
      font-size: 9.5px;
      letter-spacing: 0.18em;
    }}
    .seal-char {{
      font-family: 'Noto Serif CJK SC', 'Noto Serif JP', 'Georgia', serif;
      font-size: 15px;
      font-weight: 600;
      fill: {t['seal_text']};
    }}

    .frame-draw {{
      stroke-dasharray: 1600;
      stroke-dashoffset: 1600;
      animation: drawStroke 1.8s cubic-bezier(0.22, 1, 0.36, 1) forwards;
    }}
    .enso-draw {{
      stroke-dasharray: 820;
      stroke-dashoffset: 820;
      animation: drawStroke 2.2s cubic-bezier(0.22, 1, 0.36, 1) forwards;
    }}
    .mist-slow {{
      animation: mistDriftA 16s ease-in-out infinite alternate;
    }}
    .mist-slower {{
      animation: mistDriftB 18s ease-in-out infinite alternate;
    }}
    .willow-sway {{
      transform-origin: 545px 0px;
      animation: willowSway 11s ease-in-out infinite alternate;
    }}
    .mote-1 {{ animation: floatMoteA 13s ease-in-out infinite alternate; }}
    .mote-2 {{ animation: floatMoteB 15s ease-in-out infinite alternate; }}
    .mote-3 {{ animation: floatMoteC 17s ease-in-out infinite alternate; }}
    .seal-pulse {{
      animation: sealBreath 6s ease-in-out infinite;
    }}
    .rail-scan {{
      animation: railGlide 12s linear infinite;
    }}

    @keyframes drawStroke {{
      to {{ stroke-dashoffset: 0; }}
    }}
    @keyframes mistDriftA {{
      0% {{ transform: translateX(-24px) translateY(0px); opacity: 0.32; }}
      100% {{ transform: translateX(30px) translateY(-8px); opacity: 0.56; }}
    }}
    @keyframes mistDriftB {{
      0% {{ transform: translateX(22px) translateY(4px); opacity: 0.24; }}
      100% {{ transform: translateX(-28px) translateY(-6px); opacity: 0.48; }}
    }}
    @keyframes willowSway {{
      0% {{ transform: rotate(-1.4deg); }}
      100% {{ transform: rotate(1.8deg); }}
    }}
    @keyframes floatMoteA {{
      0% {{ transform: translate(0px, 0px); opacity: 0.16; }}
      100% {{ transform: translate(18px, -22px); opacity: 0.42; }}
    }}
    @keyframes floatMoteB {{
      0% {{ transform: translate(0px, 0px); opacity: 0.38; }}
      100% {{ transform: translate(-14px, 20px); opacity: 0.14; }}
    }}
    @keyframes floatMoteC {{
      0% {{ transform: translate(0px, 0px); opacity: 0.20; }}
      100% {{ transform: translate(12px, 16px); opacity: 0.40; }}
    }}
    @keyframes sealBreath {{
      0%, 100% {{ opacity: 0.88; }}
      50% {{ opacity: 1; }}
    }}
    @keyframes railGlide {{
      0% {{ transform: translateX(-160px); opacity: 0; }}
      15% {{ opacity: 0.7; }}
      85% {{ opacity: 0.7; }}
      100% {{ transform: translateX(1160px); opacity: 0; }}
    }}

    @media (prefers-reduced-motion: reduce) {{
      .frame-draw, .enso-draw, .mist-slow, .mist-slower,
      .willow-sway, .mote-1, .mote-2, .mote-3, .seal-pulse, .rail-scan {{
        animation: none !important;
        stroke-dashoffset: 0 !important;
      }}
    }}
  </style>

  <!-- Canvas Background -->
  <rect width="1200" height="440" fill="url(#bg-grad)" />

  <!-- Subtle Static Paper Grain -->
  <rect width="1200" height="440" filter="url(#paper-grain)" opacity="{t['grain_opacity']}" />

  <!-- Outer Editorial Hairline Frame -->
  <rect x="20" y="20" width="1160" height="400" fill="none" stroke="{t['hairline']}" stroke-width="1" class="frame-draw" />

  <!-- Subtle Scanning Sheen on Top Rail -->
  <g clip-path="url(#art-frame-clip)" opacity="0.55">
    <rect x="0" y="19.5" width="140" height="1.5" fill="url(#rail-sheen)" class="rail-scan" />
  </g>

  <!-- 4-Corner Print Registration Crop Marks -->
  <g stroke="{t['hairline_strong']}" stroke-width="1">
    <!-- Top Left -->
    <line x1="12" y1="20" x2="28" y2="20" />
    <line x1="20" y1="12" x2="20" y2="28" />
    <!-- Top Right -->
    <line x1="1172" y1="20" x2="1188" y2="20" />
    <line x1="1180" y1="12" x2="1180" y2="28" />
    <!-- Bottom Left -->
    <line x1="12" y1="420" x2="28" y2="420" />
    <line x1="20" y1="412" x2="20" y2="428" />
    <!-- Bottom Right -->
    <line x1="1172" y1="420" x2="1188" y2="420" />
    <line x1="1180" y1="412" x2="1180" y2="428" />
  </g>

  <!-- Right Zone: Monochrome Black Art Portrait -->
  {art_layer}

  <!-- Drifting Sumi-e Ink Mist Ribbons -->
  <g class="mist-slow">
    <path d="M 380 356 Q 560 322 730 354 T 1120 338 L 1120 388 Q 760 404 540 378 T 380 392 Z"
          fill="url(#mist-grad)" />
  </g>
  <g class="mist-slower">
    <path d="M 420 112 Q 610 82 810 118 T 1160 96 L 1160 128 Q 820 152 610 116 T 420 136 Z"
          fill="url(#mist-grad)" />
  </g>

  <!-- Swaying Minimalist Willow Twig Accent -->
  <g class="willow-sway" stroke="{t['hairline_strong']}" fill="none">
    <path d="M 545 18 Q 536 96 552 178 T 540 286" stroke-width="0.9" />
    <path d="M 543 74 Q 530 88 525 104" stroke-width="0.7" />
    <path d="M 548 132 Q 562 146 566 164" stroke-width="0.7" />
    <path d="M 546 212 Q 533 228 529 246" stroke-width="0.7" />
  </g>

  <!-- Subtle Floating Ash / Willow Motes -->
  <g fill="{t['ink']}">
    <circle cx="496" cy="148" r="1.4" class="mote-1" />
    <circle cx="578" cy="296" r="1.1" class="mote-2" />
    <circle cx="642" cy="92" r="1.3" class="mote-3" />
    <circle cx="458" cy="318" r="1.0" class="mote-2" />
    <circle cx="524" cy="236" r="1.2" class="mote-1" />
  </g>

  <!-- Left Zone: Editorial Manga Title Page Typography -->
  <g>
    <!-- Top Issue Index -->
    <text x="64" y="68" class="mono-label">ARCHIVE  ·  NO.01</text>
    <line x1="64" y1="82" x2="220" y2="82" stroke="{t['hairline']}" stroke-width="1" />

    <!-- Vertical Hanzi Column: 柳如烟 + Vermilion Hanko Seal -->
    <g transform="translate(64, 132)">
      <text x="0" y="0" class="serif-hanzi">柳</text>
      <text x="0" y="36" class="serif-hanzi">如</text>
      <text x="0" y="72" class="serif-hanzi">烟</text>
      <!-- Single Vermilion Accent: Hanko Seal (烟) -->
      <g transform="translate(2, 92)" class="seal-pulse">
        <rect x="0" y="0" width="24" height="24" rx="1.5" fill="{t['accent']}" />
        <rect x="2.2" y="2.2" width="19.6" height="19.6" rx="0.8" fill="none" stroke="{t['seal_text']}" stroke-width="0.6" opacity="0.65" />
        <text x="12" y="17.2" text-anchor="middle" class="seal-char">烟</text>
      </g>
    </g>

    <!-- Vertical Hairline Separator -->
    <line x1="118" y1="110" x2="118" y2="292" stroke="{t['hairline']}" stroke-width="1" stroke-dasharray="2 4" />

    <!-- Main Editorial Title Block -->
    <g transform="translate(148, 0)">
      <text x="0" y="182" class="serif-title">ruyan-lyu</text>
      <text x="2" y="220" class="serif-bio">我本如烟，何必留痕。</text>
      <line x1="2" y1="244" x2="340" y2="244" stroke="{t['hairline']}" stroke-width="1" />
      <text x="2" y="272" class="mono-label">LINUX  ·  RUST  ·  WAYLAND  ·  QML</text>
    </g>

    <!-- Bottom Left Metadata -->
    <g transform="translate(64, 386)">
      <circle cx="4" cy="-3.5" r="2.2" fill="{t['accent']}" class="seal-pulse" />
      <text x="16" y="0" class="mono-xs" fill="{t['muted']}">MONOCHROME EDITION  ⁄  DARK &amp; WASHI</text>
    </g>
  </g>
</svg>
"""


def render_divider(mode: str) -> str:
    t = THEMES[mode]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="32" viewBox="0 0 1200 32" role="presentation">
  <style>
    .traveler {{
      animation: glideDot 14s ease-in-out infinite alternate;
    }}
    @keyframes glideDot {{
      0% {{ transform: translateX(64px); opacity: 0.35; }}
      50% {{ opacity: 0.9; }}
      100% {{ transform: translateX(1136px); opacity: 0.35; }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .traveler {{
        animation: none !important;
        transform: translateX(600px);
      }}
    }}
  </style>
  <line x1="24" y1="16" x2="1176" y2="16" stroke="{t['hairline']}" stroke-width="1" />
  <line x1="24" y1="12" x2="24" y2="20" stroke="{t['hairline_strong']}" stroke-width="1" />
  <line x1="1176" y1="12" x2="1176" y2="20" stroke="{t['hairline_strong']}" stroke-width="1" />
  <g class="traveler">
    <polygon points="0,12 4,16 0,20 -4,16" fill="{t['ink']}" />
  </g>
</svg>
"""


def render_footer(mode: str) -> str:
    t = THEMES[mode]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="96" viewBox="0 0 1200 96" role="img" aria-label="ruyan-lyu colophon">
  <defs>
    <linearGradient id="f-bg" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['bg_start']}" />
      <stop offset="100%" stop-color="{t['bg_end']}" />
    </linearGradient>
  </defs>
  <style>
    .colophon {{
      font-family: 'JetBrains Mono', ui-monospace, 'SFMono-Regular', monospace;
      font-size: 11px;
      letter-spacing: 0.24em;
      fill: {t['muted']};
    }}
    .ripple-1 {{
      transform-origin: 600px 36px;
      animation: rippleOut 7s ease-out infinite;
    }}
    .ripple-2 {{
      transform-origin: 600px 36px;
      animation: rippleOut 7s ease-out 3.5s infinite;
    }}
    @keyframes rippleOut {{
      0% {{ transform: scale(0.4); opacity: 0.5; }}
      100% {{ transform: scale(2.4); opacity: 0; }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .ripple-1, .ripple-2 {{
        animation: none !important;
        opacity: 0.25;
      }}
    }}
  </style>

  <rect width="1200" height="96" fill="url(#f-bg)" />
  <line x1="20" y1="12" x2="1180" y2="12" stroke="{t['hairline']}" stroke-width="1" />

  <!-- Subtle Concentric Ink Ripples around Vermilion Point -->
  <circle cx="600" cy="36" r="10" fill="none" stroke="{t['hairline_strong']}" stroke-width="0.9" class="ripple-1" />
  <circle cx="600" cy="36" r="10" fill="none" stroke="{t['hairline_strong']}" stroke-width="0.9" class="ripple-2" />
  <circle cx="600" cy="36" r="2.6" fill="{t['accent']}" />

  <!-- Minimal Colophon -->
  <text x="600" y="72" text-anchor="middle" class="colophon">ruyan-lyu  ·  ink &amp; silica</text>

  <!-- Corner Ticks -->
  <g stroke="{t['hairline_strong']}" stroke-width="1">
    <line x1="20" y1="80" x2="20" y2="88" />
    <line x1="16" y1="84" x2="24" y2="84" />
    <line x1="1180" y1="80" x2="1180" y2="88" />
    <line x1="1176" y1="84" x2="1184" y2="84" />
  </g>
</svg>
"""


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    art_path = find_artwork()
    print(f"Artwork source: {art_path if art_path else 'none (pure sumi-e gallery fallback)'}")

    for mode in ("dark", "light"):
        (ASSETS / f"hero-{mode}.svg").write_text(render_hero(mode, art_path), encoding="utf-8")
        (ASSETS / f"divider-{mode}.svg").write_text(render_divider(mode), encoding="utf-8")
        (ASSETS / f"footer-{mode}.svg").write_text(render_footer(mode), encoding="utf-8")

    for name in sorted(os.listdir(ASSETS)):
        if name.endswith(".svg"):
            size_kb = (ASSETS / name).stat().st_size / 1024
            print(f"  wrote assets/{name} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
