#!/usr/bin/env python3
"""
Build cohesive Manga Editorial Artbook (Anime Girl Black Art / Sumi-e Noir)
dual-theme SVG system for https://github.com/ruyan-lyu.

Matches GitHub's native canvas (#0d1117 dark / #ffffff light) with unified
monochrome ink surfaces, angled halftone screentone, multi-panel eye inset,
clickable project cards, 3-column artbook dossier, and vermilion hanko seal.

Usage:
  python3 scripts/build_svgs.py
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
        "canvas": "#0d1117",
        "surface": "#0a0c10",
        "surface_alt": "#0e1117",
        "ink": "#F0EEE8",
        "sub": "#9E9DA6",
        "muted": "#7E7E88",
        "hairline": "rgba(240,238,232,0.16)",
        "hairline_strong": "rgba(240,238,232,0.34)",
        "halftone": "#F0EEE8",
        "halftone_op": "0.065",
        "mist": "#F0EEE8",
        "accent": "#B8292F",
        "seal_text": "#F6F4EF",
        "grain_op": "0.038",
        "gutter": "#0a0c10",
        "tag_bg": "rgba(240,238,232,0.06)",
    },
    "light": {
        "canvas": "#ffffff",
        "surface": "#F6F4EF",
        "surface_alt": "#EFECE5",
        "ink": "#0C0C0F",
        "sub": "#4A4A52",
        "muted": "#666670",
        "hairline": "rgba(12,12,15,0.16)",
        "hairline_strong": "rgba(12,12,15,0.34)",
        "halftone": "#0C0C0F",
        "halftone_op": "0.065",
        "mist": "#0C0C0F",
        "accent": "#B8292F",
        "seal_text": "#F6F4EF",
        "grain_op": "0.030",
        "gutter": "#F6F4EF",
        "tag_bg": "rgba(12,12,15,0.055)",
    },
}

SERIF = "'Noto Serif CJK SC', 'Noto Serif JP', 'Iowan Old Style', 'Georgia', serif"
MONO = "'JetBrains Mono', ui-monospace, 'SFMono-Regular', monospace"


def find_artwork() -> Path | None:
    for name in ("art.png", "art.webp", "art.jpg", "art.jpeg", "banner.jpg"):
        p = ASSETS / name
        if p.exists():
            return p
    return None


def encode_monochrome_crop(
    src: Path,
    mode: str,
    crop_box_norm: tuple[float, float, float, float],
    out_w: int,
    out_h: int,
    quality: int = 85,
) -> str:
    """Crop normalized (x0, y0, x1, y1), apply sumi-e monochrome ink curve, return base64 JPEG URI."""
    im = Image.open(src).convert("RGB")
    w, h = im.size
    x0 = int(w * crop_box_norm[0])
    y0 = int(h * crop_box_norm[1])
    x1 = int(w * crop_box_norm[2])
    y1 = int(h * crop_box_norm[3])
    cropped = im.crop((x0, y0, x1, y1))

    # Center-fill to target aspect ratio without distortion
    cw, ch = cropped.size
    target_ratio = out_w / out_h
    cur_ratio = cw / ch
    if cur_ratio > target_ratio:
        nw = int(ch * target_ratio)
        left = (cw - nw) // 2
        cropped = cropped.crop((left, 0, left + nw, ch))
    else:
        nh = int(cw / target_ratio)
        top = (ch - nh) // 2
        cropped = cropped.crop((0, top, cw, top + nh))

    cropped = cropped.resize((out_w, out_h), Image.Resampling.LANCZOS)
    gray = ImageOps.grayscale(cropped)
    gray = ImageOps.autocontrast(gray, cutoff=1)
    gray = ImageEnhance.Contrast(gray).enhance(1.24 if mode == "dark" else 1.28)
    gray = ImageEnhance.Brightness(gray).enhance(0.96 if mode == "dark" else 1.02)
    gray = ImageEnhance.Sharpness(gray).enhance(1.18)

    if mode == "dark":
        tinted = ImageOps.colorize(gray, black="#08090C", white="#ECEAE4")
    else:
        tinted = ImageOps.colorize(gray, black="#0C0C0F", white="#F6F4EF")

    buf = io.BytesIO()
    tinted.save(buf, format="JPEG", quality=quality, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def crop_marks(x: int, y: int, w: int, h: int, color: str, arm: int = 7) -> str:
    x2, y2 = x + w, y + h
    return (
        f'<g stroke="{color}" stroke-width="1">'
        f'<line x1="{x - arm}" y1="{y}" x2="{x + arm}" y2="{y}" />'
        f'<line x1="{x}" y1="{y - arm}" x2="{x}" y2="{y + arm}" />'
        f'<line x1="{x2 - arm}" y1="{y}" x2="{x2 + arm}" y2="{y}" />'
        f'<line x1="{x2}" y1="{y - arm}" x2="{x2}" y2="{y + arm}" />'
        f'<line x1="{x - arm}" y1="{y2}" x2="{x + arm}" y2="{y2}" />'
        f'<line x1="{x}" y1="{y2 - arm}" x2="{x}" y2="{y2 + arm}" />'
        f'<line x1="{x2 - arm}" y1="{y2}" x2="{x2 + arm}" y2="{y2}" />'
        f'<line x1="{x2}" y1="{y2 - arm}" x2="{x2}" y2="{y2 + arm}" />'
        f"</g>"
    )


def render_hero(mode: str, art_path: Path | None) -> str:
    t = THEMES[mode]

    # Main portrait panel (right) + close-up eye inset panel (vertical manga panel)
    main_uri = encode_monochrome_crop(art_path, mode, (0.04, 0.0, 0.98, 1.0), 516, 376) if art_path else None
    inset_uri = encode_monochrome_crop(art_path, mode, (0.43, 0.42, 0.66, 0.69), 140, 260) if art_path else None

    if main_uri and inset_uri:
        panels_svg = f"""
  <!-- Main Manga Panel (Right) -->
  <g>
    <rect x="650" y="34" width="516" height="376" fill="{t['surface_alt']}" />
    <image x="650" y="34" width="516" height="376" preserveAspectRatio="xMidYMid slice" href="{main_uri}" opacity="0.96" />
    <rect x="650" y="34" width="516" height="376" fill="none" stroke="{t['hairline_strong']}" stroke-width="1.2" class="panel-draw" />
    <!-- Manga speed-lines / brush accents top-right -->
    <g stroke="{t['ink']}" stroke-width="0.7" opacity="0.22">
      <line x1="1102" y1="34" x2="1166" y2="86" />
      <line x1="1118" y1="34" x2="1166" y2="72" />
      <line x1="1136" y1="34" x2="1166" y2="58" />
    </g>
    <text x="650" y="428" class="mono-xs" fill="{t['sub']}">FIG. 01  —  SUMI-E PLATE</text>
    <text x="1166" y="428" text-anchor="end" class="mono-xs" fill="{t['sub']}">NO. 01 / MONOCHROME</text>
  </g>

  <!-- Inset Vertical Eye-Zoom Panel (Manga Gutter Overlap) -->
  <g>
    <!-- Clean gutter cutout -->
    <rect x="526" y="84" width="138" height="274" fill="{t['gutter']}" />
    <image x="532" y="90" width="126" height="262" preserveAspectRatio="xMidYMid slice" href="{inset_uri}" opacity="0.98" />
    <rect x="532" y="90" width="126" height="262" fill="none" stroke="{t['hairline_strong']}" stroke-width="1.2" class="inset-draw" />
    <text x="532" y="372" class="mono-xs" fill="{t['sub']}">DETAIL  ·  GAZE</text>
  </g>"""
    else:
        panels_svg = f"""
  <g>
    <rect x="650" y="34" width="516" height="392" fill="{t['surface_alt']}" stroke="{t['hairline_strong']}" stroke-width="1.2" />
    <circle cx="908" cy="230" r="120" fill="none" stroke="{t['ink']}" stroke-width="8" stroke-dasharray="680 110" opacity="0.18" />
    <text x="908" y="235" text-anchor="middle" class="mono-xs" fill="{t['sub']}">PLATE RESERVED  ·  ASSETS/ART.JPG</text>
  </g>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="460" viewBox="0 0 1200 460" role="img" aria-label="ruyan-lyu — Ruyan · 柳如烟">
  <defs>
    <!-- Angled Manga Halftone Screentone -->
    <pattern id="halftone" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(28)">
      <circle cx="2" cy="2" r="0.95" fill="{t['halftone']}" opacity="{t['halftone_op']}" />
    </pattern>

    <linearGradient id="mist-ribbon" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['mist']}" stop-opacity="0" />
      <stop offset="50%" stop-color="{t['mist']}" stop-opacity="0.09" />
      <stop offset="100%" stop-color="{t['mist']}" stop-opacity="0" />
    </linearGradient>

    <linearGradient id="paper-sheen" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['ink']}" stop-opacity="0" />
      <stop offset="50%" stop-color="{t['ink']}" stop-opacity="0.14" />
      <stop offset="100%" stop-color="{t['ink']}" stop-opacity="0" />
    </linearGradient>

    <clipPath id="card-clip">
      <rect x="14" y="14" width="1172" height="432" />
    </clipPath>
  </defs>

  <style>
    .serif-title {{
      font-family: {SERIF};
      font-size: 56px;
      font-weight: 500;
      letter-spacing: 0.055em;
      fill: {t['ink']};
    }}
    .serif-hanzi {{
      font-family: {SERIF};
      font-size: 27px;
      font-weight: 400;
      fill: {t['ink']};
    }}
    .serif-bio {{
      font-family: {SERIF};
      font-size: 15.5px;
      letter-spacing: 0.22em;
      fill: {t['sub']};
    }}
    .mono-label {{
      font-family: {MONO};
      font-size: 11px;
      letter-spacing: 0.22em;
      fill: {t['sub']};
    }}
    .mono-xs {{
      font-family: {MONO};
      font-size: 9.5px;
      letter-spacing: 0.16em;
    }}
    .seal-char {{
      font-family: {SERIF};
      font-size: 15px;
      font-weight: 600;
      fill: {t['seal_text']};
    }}

    .frame-draw {{
      stroke-dasharray: 3250;
      stroke-dashoffset: 3250;
      animation: drawLine 1.8s cubic-bezier(0.22, 1, 0.36, 1) forwards;
    }}
    .panel-draw {{
      stroke-dasharray: 1850;
      stroke-dashoffset: 1850;
      animation: drawLine 1.6s cubic-bezier(0.22, 1, 0.36, 1) 0.2s forwards;
    }}
    .inset-draw {{
      stroke-dasharray: 820;
      stroke-dashoffset: 820;
      animation: drawLine 1.4s cubic-bezier(0.22, 1, 0.36, 1) 0.4s forwards;
    }}
    .mist-drift {{
      animation: mistMove 15s ease-in-out infinite alternate;
    }}
    .rain-far {{
      animation: inkRainFar 9s linear infinite;
    }}
    .rain-near {{
      animation: inkRainNear 6.5s linear infinite;
    }}
    .sheen-glide {{
      animation: sheenSweep 10s ease-in-out infinite;
    }}
    .seal-breath {{
      animation: breath 5.5s ease-in-out infinite;
    }}

    @keyframes drawLine {{
      to {{ stroke-dashoffset: 0; }}
    }}
    @keyframes mistMove {{
      0% {{ transform: translateX(-28px); opacity: 0.35; }}
      100% {{ transform: translateX(34px); opacity: 0.65; }}
    }}
    @keyframes inkRainFar {{
      0% {{ transform: translate(0px, -40px); opacity: 0; }}
      15% {{ opacity: 0.25; }}
      85% {{ opacity: 0.25; }}
      100% {{ transform: translate(-24px, 420px); opacity: 0; }}
    }}
    @keyframes inkRainNear {{
      0% {{ transform: translate(0px, -30px); opacity: 0; }}
      15% {{ opacity: 0.42; }}
      85% {{ opacity: 0.42; }}
      100% {{ transform: translate(-36px, 430px); opacity: 0; }}
    }}
    @keyframes sheenSweep {{
      0% {{ transform: translateX(-220px); opacity: 0; }}
      20% {{ opacity: 0.7; }}
      80% {{ opacity: 0.7; }}
      100% {{ transform: translateX(1320px); opacity: 0; }}
    }}
    @keyframes breath {{
      0%, 100% {{ opacity: 0.86; }}
      50% {{ opacity: 1; }}
    }}

    @media (prefers-reduced-motion: reduce) {{
      .frame-draw, .panel-draw, .inset-draw, .mist-drift,
      .rain-far, .rain-near, .sheen-glide, .seal-breath {{
        animation: none !important;
        stroke-dashoffset: 0 !important;
      }}
    }}
  </style>

  <!-- Native GitHub Canvas Background -->
  <rect width="1200" height="460" fill="{t['canvas']}" />

  <!-- Unified Editorial Artbook Surface -->
  <rect x="14" y="14" width="1172" height="432" fill="{t['surface']}" />
  <rect x="14" y="14" width="1172" height="432" fill="url(#halftone)" />

  <!-- Left Subtle Vertical Margin Hairline -->
  <line x1="48" y1="14" x2="48" y2="446" stroke="{t['hairline']}" stroke-width="0.8" />

  <!-- Multi-Panel Manga Artwork (Right) -->
  {panels_svg}

  <!-- Animated Ink Mist Ribbon & Diagonal Ink Rain / Ash (Clipped Inside Frame) -->
  <g clip-path="url(#card-clip)">
    <g class="mist-drift">
      <path d="M 320 384 Q 540 350 760 382 T 1180 364 L 1180 422 Q 780 438 540 408 T 320 426 Z"
            fill="url(#mist-ribbon)" />
    </g>

    <!-- Diagonal Ink Rain Layer (Far) -->
    <g stroke="{t['ink']}" stroke-width="0.6" class="rain-far">
      <line x1="468" y1="0" x2="462" y2="28" />
      <line x1="504" y1="60" x2="498" y2="84" />
      <line x1="690" y1="20" x2="684" y2="46" />
      <line x1="1120" y1="40" x2="1114" y2="66" />
    </g>
    <!-- Diagonal Ink Rain Layer (Near) -->
    <g stroke="{t['ink']}" stroke-width="0.9" class="rain-near">
      <line x1="486" y1="12" x2="478" y2="42" />
      <line x1="628" y1="50" x2="620" y2="76" />
      <line x1="1080" y1="0" x2="1072" y2="30" />
    </g>

    <!-- Soft Paper Light Sheen Sweeping Across Top Edge -->
    <rect x="0" y="14" width="160" height="2" fill="url(#paper-sheen)" class="sheen-glide" />
  </g>

  <!-- Outer Editorial Frame + 4-Corner Crop Marks -->
  <rect x="14" y="14" width="1172" height="432" fill="none" stroke="{t['hairline_strong']}" stroke-width="1" class="frame-draw" />
  {crop_marks(14, 14, 1172, 432, t['hairline_strong'], 7)}

  <!-- Left Column: Manga Title Page Typography -->
  <g>
    <!-- Top Issue Bar -->
    <text x="68" y="60" class="mono-label">ARCHIVE  ·  NO.01</text>
    <text x="488" y="60" text-anchor="end" class="mono-label">VOL.01 / 2026</text>
    <line x1="68" y1="74" x2="488" y2="74" stroke="{t['hairline']}" stroke-width="1" />

    <!-- Vertical Hanzi Column: 柳如烟 + Distressed Vermilion Hanko Seal -->
    <g transform="translate(68, 134)">
      <text x="0" y="0" class="serif-hanzi">柳</text>
      <text x="0" y="38" class="serif-hanzi">如</text>
      <text x="0" y="76" class="serif-hanzi">烟</text>
      <!-- Single Vermilion Accent: Hanko Seal (烟) with organic print distress -->
      <g transform="translate(1, 96)" class="seal-breath">
        <rect x="0" y="0" width="25" height="25" rx="1.5" fill="{t['accent']}" />
        <rect x="2.2" y="2.2" width="20.6" height="20.6" rx="0.8" fill="none" stroke="{t['seal_text']}" stroke-width="0.65" opacity="0.72" />
        <text x="12.5" y="17.8" text-anchor="middle" class="seal-char">烟</text>
        <!-- Tiny organic stamp-ink texture scratches -->
        <line x1="3" y1="5" x2="6" y2="4.2" stroke="{t['surface']}" stroke-width="0.55" opacity="0.45" />
        <line x1="19" y1="21" x2="22" y2="20" stroke="{t['surface']}" stroke-width="0.55" opacity="0.45" />
      </g>
    </g>

    <!-- Dashed Vertical Editorial Rule -->
    <line x1="118" y1="106" x2="118" y2="306" stroke="{t['hairline']}" stroke-width="1" stroke-dasharray="2 4" />

    <!-- Main Title & Bio -->
    <g transform="translate(146, 0)">
      <text x="0" y="186" class="serif-title">ruyan-lyu</text>
      <text x="2" y="226" class="serif-bio">我本如烟，何必留痕。</text>
      <line x1="2" y1="252" x2="342" y2="252" stroke="{t['hairline']}" stroke-width="1" />
      <text x="2" y="282" class="mono-label">LINUX  ·  RUST  ·  WAYLAND  ·  QML</text>
    </g>

    <!-- Bottom Studio Colophon Line -->
    <g transform="translate(68, 412)">
      <circle cx="4" cy="-3.5" r="2.4" fill="{t['accent']}" class="seal-breath" />
      <text x="16" y="0" class="mono-xs" fill="{t['sub']}">SMOKE &amp; SILK STUDIO  ⁄  MONOCHROME EDITION</text>
    </g>
  </g>
</svg>
"""


def render_nav_pill(mode: str, idx: str, label: str) -> str:
    t = THEMES[mode]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="184" height="34" viewBox="0 0 184 34" role="img" aria-label="{label}">
  <style>
    .nav-idx {{ font-family: {MONO}; font-size: 9.5px; letter-spacing: 0.14em; fill: {t['muted']}; }}
    .nav-txt {{ font-family: {MONO}; font-size: 10.5px; letter-spacing: 0.22em; fill: {t['ink']}; }}
  </style>
  <rect width="184" height="34" fill="{t['canvas']}" />
  <rect x="1" y="1" width="182" height="32" fill="{t['surface']}" stroke="{t['hairline']}" stroke-width="1" />
  <line x1="1" y1="7" x2="1" y2="1" stroke="{t['hairline_strong']}" stroke-width="1.2" />
  <line x1="1" y1="1" x2="7" y2="1" stroke="{t['hairline_strong']}" stroke-width="1.2" />
  <line x1="183" y1="27" x2="183" y2="33" stroke="{t['hairline_strong']}" stroke-width="1.2" />
  <line x1="177" y1="33" x2="183" y2="33" stroke="{t['hairline_strong']}" stroke-width="1.2" />
  <text x="16" y="20.5" class="nav-idx">{idx}</text>
  <text x="46" y="20.5" class="nav-txt">{label}</text>
  <text x="168" y="20.5" text-anchor="end" class="nav-idx">↗</text>
</svg>
"""


def render_section_header(mode: str, num: str, title: str, page: str) -> str:
    t = THEMES[mode]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="44" viewBox="0 0 1200 44" role="img" aria-label="{num} {title}">
  <style>
    .sec-num {{ font-family: {MONO}; font-size: 11px; letter-spacing: 0.18em; fill: {t['accent']}; font-weight: 600; }}
    .sec-title {{ font-family: {SERIF}; font-size: 16px; letter-spacing: 0.22em; fill: {t['ink']}; font-weight: 500; }}
    .sec-page {{ font-family: {MONO}; font-size: 10.5px; letter-spacing: 0.2em; fill: {t['sub']}; }}
    .pulse-dot {{ animation: slideDot 12s ease-in-out infinite alternate; }}
    @keyframes slideDot {{
      0% {{ transform: translateX(0px); opacity: 0.35; }}
      50% {{ opacity: 0.9; }}
      100% {{ transform: translateX(520px); opacity: 0.35; }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .pulse-dot {{ animation: none !important; transform: translateX(260px); }}
    }}
  </style>
  <rect width="1200" height="44" fill="{t['canvas']}" />
  <text x="14" y="27" class="sec-num">{num}</text>
  <text x="52" y="27" class="sec-title">{title}</text>
  <line x1="320" y1="22" x2="1120" y2="22" stroke="{t['hairline']}" stroke-width="1" />
  <g transform="translate(340, 22)" class="pulse-dot">
    <polygon points="0,-3.2 3.2,0 0,3.2 -3.2,0" fill="{t['ink']}" />
  </g>
  <text x="1186" y="27" text-anchor="end" class="sec-page">{page}</text>
</svg>
"""


def render_full_card(
    mode: str,
    idx: str,
    meta: str,
    title: str,
    desc: str,
    spec_line1: str,
    spec_line2: str,
    accent_dot: bool = False,
) -> str:
    t = THEMES[mode]
    dot_fill = t["accent"] if accent_dot else t["ink"]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="156" viewBox="0 0 1200 156" role="img" aria-label="{title} — {desc}">
  <defs>
    <pattern id="ht-full-{idx}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(28)">
      <circle cx="1.8" cy="1.8" r="0.85" fill="{t['halftone']}" opacity="{t['halftone_op']}" />
    </pattern>
  </defs>
  <style>
    .meta {{ font-family: {MONO}; font-size: 10px; letter-spacing: 0.2em; fill: {t['sub']}; }}
    .title {{ font-family: {SERIF}; font-size: 30px; font-weight: 500; letter-spacing: 0.04em; fill: {t['ink']}; }}
    .desc {{ font-family: {MONO}; font-size: 12px; letter-spacing: 0.03em; fill: {t['sub']}; }}
    .tag {{ font-family: {MONO}; font-size: 9.5px; letter-spacing: 0.16em; fill: {t['ink']}; }}
    .arrow {{ font-family: {MONO}; font-size: 18px; fill: {t['ink']}; }}
    .sig-1 {{ animation: sigPulse 2.4s ease-in-out infinite; }}
    .sig-2 {{ animation: sigPulse 2.4s ease-in-out 0.35s infinite; }}
    .sig-3 {{ animation: sigPulse 2.4s ease-in-out 0.7s infinite; }}
    @keyframes sigPulse {{
      0%, 100% {{ opacity: 0.25; }}
      50% {{ opacity: 0.9; }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .sig-1, .sig-2, .sig-3 {{ animation: none !important; opacity: 0.65; }}
    }}
  </style>
  <rect width="1200" height="156" fill="{t['canvas']}" />
  <rect x="14" y="6" width="1172" height="144" fill="{t['surface']}" stroke="{t['hairline']}" stroke-width="1" />
  <!-- Right Halftone Editorial Spine -->
  <rect x="960" y="6" width="226" height="144" fill="url(#ht-full-{idx})" />
  <line x1="960" y1="6" x2="960" y2="150" stroke="{t['hairline']}" stroke-width="1" stroke-dasharray="2 4" />
  {crop_marks(14, 6, 1172, 144, t['hairline_strong'], 6)}

  <!-- Top Row -->
  <circle cx="42" cy="34" r="2.6" fill="{dot_fill}" />
  <text x="54" y="37.5" class="meta">{idx}  ·  {meta}</text>

  <!-- Animated Minimal Signal Bars (Top Right) -->
  <g transform="translate(1118, 26)" fill="{t['ink']}">
    <rect x="0" y="6" width="3" height="8" class="sig-1" />
    <rect x="6" y="3" width="3" height="11" class="sig-2" />
    <rect x="12" y="0" width="3" height="14" class="sig-3" />
  </g>
  <text x="1158" y="39" text-anchor="end" class="arrow">↗</text>

  <!-- Title & Description -->
  <text x="40" y="84" class="title">{title}</text>
  <text x="40" y="110" class="desc">{desc}</text>

  <!-- Monochrome Spec Tags -->
  <g transform="translate(984, 60)">
    <text x="0" y="0" class="meta">SPEC / STACK</text>
    <line x1="0" y1="10" x2="174" y2="10" stroke="{t['hairline']}" stroke-width="1" />
    <text x="0" y="32" class="tag">{spec_line1}</text>
    <text x="0" y="52" class="tag">{spec_line2}</text>
    <text x="0" y="74" class="meta">OPEN REPOSITORY ↗</text>
  </g>
</svg>
"""


def render_half_card(mode: str, idx: str, header: str, title: str, desc: str, tags: str) -> str:
    t = THEMES[mode]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="584" height="172" viewBox="0 0 584 172" role="img" aria-label="{title}">
  <defs>
    <pattern id="ht-{idx}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(28)">
      <circle cx="1.8" cy="1.8" r="0.85" fill="{t['halftone']}" opacity="{t['halftone_op']}" />
    </pattern>
  </defs>
  <style>
    .meta {{ font-family: {MONO}; font-size: 9.8px; letter-spacing: 0.18em; fill: {t['sub']}; }}
    .title {{ font-family: {SERIF}; font-size: 25px; font-weight: 500; letter-spacing: 0.03em; fill: {t['ink']}; }}
    .desc {{ font-family: {MONO}; font-size: 11px; letter-spacing: 0.02em; fill: {t['sub']}; }}
    .tag {{ font-family: {MONO}; font-size: 9.5px; letter-spacing: 0.15em; fill: {t['ink']}; }}
    .arrow {{ font-family: {MONO}; font-size: 16px; fill: {t['ink']}; }}
    .dot-blink {{ animation: dotBeat 4.5s ease-in-out infinite; }}
    @keyframes dotBeat {{
      0%, 100% {{ opacity: 0.35; }}
      50% {{ opacity: 1; }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .dot-blink {{ animation: none !important; opacity: 0.8; }}
    }}
  </style>
  <rect width="584" height="172" fill="{t['canvas']}" />
  <rect x="6" y="6" width="572" height="160" fill="{t['surface']}" stroke="{t['hairline']}" stroke-width="1" />
  <rect x="498" y="6" width="80" height="160" fill="url(#ht-{idx})" />
  {crop_marks(6, 6, 572, 160, t['hairline_strong'], 5)}

  <!-- Top Cassette Label -->
  <circle cx="30" cy="34" r="2.2" fill="{t['ink']}" class="dot-blink" />
  <text x="42" y="37.5" class="meta">{idx}  ·  {header}</text>
  <text x="554" y="38" text-anchor="end" class="arrow">↗</text>
  <line x1="28" y1="50" x2="554" y2="50" stroke="{t['hairline']}" stroke-width="1" />

  <!-- Title & Description -->
  <text x="28" y="88" class="title">{title}</text>
  <text x="28" y="114" class="desc">{desc}</text>

  <!-- Bottom Monochrome Tag Line -->
  <line x1="28" y1="134" x2="554" y2="134" stroke="{t['hairline']}" stroke-width="0.8" stroke-dasharray="2 4" />
  <text x="28" y="152" class="tag">{tags}</text>
</svg>
"""


def render_dossier(mode: str, contribs_1y: int = 45) -> str:
    t = THEMES[mode]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="214" viewBox="0 0 1200 214" role="img" aria-label="ruyan-lyu artbook dossier and stack specification">
  <defs>
    <pattern id="ht-dos" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(28)">
      <circle cx="2" cy="2" r="0.85" fill="{t['halftone']}" opacity="{t['halftone_op']}" />
    </pattern>
  </defs>
  <style>
    .col-hdr {{ font-family: {MONO}; font-size: 10px; letter-spacing: 0.2em; fill: {t['sub']}; }}
    .serif-val {{ font-family: {SERIF}; font-size: 18px; font-weight: 500; letter-spacing: 0.05em; fill: {t['ink']}; }}
    .serif-quote {{ font-family: {SERIF}; font-size: 13.5px; letter-spacing: 0.18em; fill: {t['sub']}; }}
    .mono-val {{ font-family: {MONO}; font-size: 11.5px; letter-spacing: 0.06em; fill: {t['ink']}; }}
    .mono-sub {{ font-family: {MONO}; font-size: 10px; letter-spacing: 0.14em; fill: {t['sub']}; }}
    .wave-flow {{
      stroke-dasharray: 280;
      stroke-dashoffset: 280;
      animation: waveRun 5.5s linear infinite;
    }}
    @keyframes waveRun {{
      0% {{ stroke-dashoffset: 280; }}
      100% {{ stroke-dashoffset: -280; }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .wave-flow {{ animation: none !important; stroke-dashoffset: 0 !important; }}
    }}
  </style>

  <rect width="1200" height="214" fill="{t['canvas']}" />
  <rect x="14" y="6" width="1172" height="202" fill="{t['surface']}" stroke="{t['hairline']}" stroke-width="1" />
  <rect x="14" y="6" width="1172" height="202" fill="url(#ht-dos)" opacity="0.7" />
  {crop_marks(14, 6, 1172, 202, t['hairline_strong'], 6)}

  <!-- Column Dividers -->
  <line x1="406" y1="24" x2="406" y2="190" stroke="{t['hairline']}" stroke-width="1" stroke-dasharray="2 4" />
  <line x1="794" y1="24" x2="794" y2="190" stroke="{t['hairline']}" stroke-width="1" stroke-dasharray="2 4" />

  <!-- COL 01 / IDENTITY -->
  <g transform="translate(42, 36)">
    <text x="0" y="0" class="col-hdr">01 / IDENTITY</text>
    <line x1="0" y1="12" x2="336" y2="12" stroke="{t['hairline']}" stroke-width="1" />
    <text x="0" y="44" class="serif-val">ruyan-lyu  ·  柳如烟</text>
    <text x="0" y="72" class="mono-sub">SMOKE &amp; SILK STUDIO</text>
    <text x="0" y="94" class="mono-sub">JIANGNAN  ⁄  WAYLAND</text>
    <line x1="0" y1="114" x2="180" y2="114" stroke="{t['hairline']}" stroke-width="0.8" />
    <text x="0" y="142" class="serif-quote">我本如烟，何必留痕。</text>
  </g>

  <!-- COL 02 / STACK -->
  <g transform="translate(434, 36)">
    <text x="0" y="0" class="col-hdr">02 / STACK</text>
    <line x1="0" y1="12" x2="332" y2="12" stroke="{t['hairline']}" stroke-width="1" />

    <g transform="translate(0, 44)">
      <circle cx="4" cy="-4" r="2.4" fill="{t['ink']}" />
      <text x="16" y="0" class="mono-val">Rust</text>
      <text x="332" y="0" text-anchor="end" class="mono-sub">SYSTEMS</text>
    </g>
    <g transform="translate(0, 76)">
      <circle cx="4" cy="-4" r="2.4" fill="{t['ink']}" />
      <text x="16" y="0" class="mono-val">GTK4 · Libadwaita</text>
      <text x="332" y="0" text-anchor="end" class="mono-sub">NATIVE UI</text>
    </g>
    <g transform="translate(0, 108)">
      <circle cx="4" cy="-4" r="2.4" fill="{t['ink']}" />
      <text x="16" y="0" class="mono-val">Wayland · Hyprland</text>
      <text x="332" y="0" text-anchor="end" class="mono-sub">COMPOSITOR</text>
    </g>
    <g transform="translate(0, 140)">
      <circle cx="4" cy="-4" r="2.4" fill="{t['ink']}" />
      <text x="16" y="0" class="mono-val">QML · Quickshell</text>
      <text x="332" y="0" text-anchor="end" class="mono-sub">SHELL</text>
    </g>
  </g>

  <!-- COL 03 / TELEMETRY -->
  <g transform="translate(822, 36)">
    <text x="0" y="0" class="col-hdr">03 / TELEMETRY</text>
    <circle cx="330" cy="-3.5" r="2.4" fill="{t['accent']}" />
    <line x1="0" y1="12" x2="334" y2="12" stroke="{t['hairline']}" stroke-width="1" />

    <text x="0" y="42" class="mono-sub">FEATURED PUBLIC</text>
    <text x="334" y="42" text-anchor="end" class="mono-val">02</text>

    <text x="0" y="68" class="mono-sub">CONTRIBUTIONS (1Y)</text>
    <text x="334" y="68" text-anchor="end" class="mono-val">{contribs_1y}</text>

    <text x="0" y="94" class="mono-sub">PRIMARY LANGUAGES</text>
    <text x="334" y="94" text-anchor="end" class="mono-val">RUST / QML</text>

    <!-- Live Ink Oscilloscope Waveform -->
    <g transform="translate(0, 134)">
      <line x1="0" y1="0" x2="334" y2="0" stroke="{t['hairline']}" stroke-width="0.8" />
      <path d="M 0 0 L 42 0 L 54 -14 L 66 12 L 78 -6 L 92 0 L 148 0 L 160 -18 L 172 15 L 184 -8 L 198 0 L 254 0 L 266 -12 L 278 10 L 290 -4 L 304 0 L 334 0"
            fill="none" stroke="{t['hairline_strong']}" stroke-width="1.1" />
      <path d="M 0 0 L 42 0 L 54 -14 L 66 12 L 78 -6 L 92 0 L 148 0 L 160 -18 L 172 15 L 184 -8 L 198 0 L 254 0 L 266 -12 L 278 10 L 290 -4 L 304 0 L 334 0"
            fill="none" stroke="{t['ink']}" stroke-width="1.5" class="wave-flow" />
    </g>
  </g>
</svg>
"""


def render_footer(mode: str) -> str:
    t = THEMES[mode]
    # Minimalist archival barcode bars
    bars_left = "".join(
        f'<rect x="{40 + i * 5}" y="52" width="{w}" height="18" fill="{t["muted"]}" opacity="0.5" />'
        for i, w in enumerate([1.2, 2.4, 1.0, 1.8, 3.0, 1.0, 2.0, 1.2, 2.6, 1.0, 1.5, 2.2])
    )
    bars_right = "".join(
        f'<rect x="{1100 + i * 5}" y="52" width="{w}" height="18" fill="{t["muted"]}" opacity="0.5" />'
        for i, w in enumerate([2.2, 1.0, 2.6, 1.2, 1.8, 1.0, 3.0, 1.2, 2.0, 1.0, 2.4, 1.2])
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="120" viewBox="0 0 1200 120" role="img" aria-label="ruyan-lyu · ink &amp; silica · 2026">
  <style>
    .colophon {{
      font-family: {MONO};
      font-size: 11px;
      letter-spacing: 0.24em;
      fill: {t['sub']};
    }}
    .ripple-1 {{
      transform-origin: 600px 44px;
      animation: rippleOut 6.5s ease-out infinite;
    }}
    .ripple-2 {{
      transform-origin: 600px 44px;
      animation: rippleOut 6.5s ease-out 3.25s infinite;
    }}
    @keyframes rippleOut {{
      0% {{ transform: scale(0.35); opacity: 0.55; }}
      100% {{ transform: scale(2.5); opacity: 0; }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .ripple-1, .ripple-2 {{ animation: none !important; opacity: 0.28; }}
    }}
  </style>

  <rect width="1200" height="120" fill="{t['canvas']}" />
  <rect x="14" y="14" width="1172" height="92" fill="{t['surface']}" stroke="{t['hairline']}" stroke-width="1" />
  {crop_marks(14, 14, 1172, 92, t['hairline_strong'], 6)}

  <!-- Archival Minimal Barcodes -->
  <g>{bars_left}</g>
  <g>{bars_right}</g>

  <!-- Concentric Ink Ripples around Vermilion Seal Dot -->
  <circle cx="600" cy="44" r="10" fill="none" stroke="{t['hairline_strong']}" stroke-width="1" class="ripple-1" />
  <circle cx="600" cy="44" r="10" fill="none" stroke="{t['hairline_strong']}" stroke-width="1" class="ripple-2" />
  <circle cx="600" cy="44" r="2.8" fill="{t['accent']}" />

  <!-- Crisp Colophon (exact hyphenated ruyan-lyu) -->
  <text x="600" y="84" text-anchor="middle" class="colophon">ruyan-lyu  ·  ink &amp; silica  ·  2026</text>
</svg>
"""


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    art_path = find_artwork()
    print(f"Artwork source: {art_path if art_path else 'none (fallback)'}")

    for mode in ("dark", "light"):
        (ASSETS / f"hero-{mode}.svg").write_text(render_hero(mode, art_path), encoding="utf-8")
        (ASSETS / f"nav-works-{mode}.svg").write_text(render_nav_pill(mode, "01", "WORKS"), encoding="utf-8")
        (ASSETS / f"nav-stars-{mode}.svg").write_text(render_nav_pill(mode, "02", "STARS"), encoding="utf-8")
        (ASSETS / f"nav-github-{mode}.svg").write_text(render_nav_pill(mode, "03", "GITHUB"), encoding="utf-8")
        (ASSETS / f"sec-works-{mode}.svg").write_text(
            render_section_header(mode, "01 /", "SELECTED WORKS", "P.01"), encoding="utf-8"
        )
        (ASSETS / f"sec-spec-{mode}.svg").write_text(
            render_section_header(mode, "02 /", "DOSSIER &amp; SPEC", "P.02"), encoding="utf-8"
        )
        (ASSETS / f"card-oplus-ultra-{mode}.svg").write_text(
            render_full_card(
                mode,
                "01",
                "RUST  ·  WAYLAND  ·  FLAGSHIP",
                "oplus-ultra",
                "Native Linux Wayland integration for OPPO / OnePlus ColorOS devices",
                "RUST  ·  GTK4",
                "LIBADWAITA  ·  WAYLAND",
                accent_dot=True,
            ),
            encoding="utf-8",
        )
        (ASSETS / f"card-caelestia-{mode}.svg").write_text(
            render_full_card(
                mode,
                "02",
                "QML  ·  QUICKSHELL  ·  SHELL",
                "caelestia-ultra",
                "Custom fork of caelestia-shell with Ocean sound theme &amp; layout",
                "QML  ·  QUICKSHELL",
                "WAYLAND  ·  HYPRLAND",
                accent_dot=False,
            ),
            encoding="utf-8",
        )
        (ASSETS / f"dossier-{mode}.svg").write_text(render_dossier(mode, contribs_1y=45), encoding="utf-8")
        (ASSETS / f"footer-{mode}.svg").write_text(render_footer(mode), encoding="utf-8")

    for name in sorted(os.listdir(ASSETS)):
        if name.endswith(".svg"):
            size_kb = (ASSETS / name).stat().st_size / 1024
            print(f"  wrote assets/{name} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
