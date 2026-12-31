"""Regression checks for the high-definition rotating MusicDock brand icon."""
from __future__ import annotations

import base64
import json
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_b64(relative: str) -> bytes:
    return base64.b64decode((ROOT / relative).read_text(encoding="ascii").strip())


def _png_size(data: bytes) -> tuple[int, int]:
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    return struct.unpack(">II", data[16:24])


def _jpeg_size(data: bytes) -> tuple[int, int]:
    assert data.startswith(b"\xff\xd8")
    offset = 2
    while offset < len(data):
        if data[offset] != 0xFF:
            offset += 1
            continue
        marker = data[offset + 1]
        offset += 2
        if marker in (0xD8, 0xD9):
            continue
        length = struct.unpack(">H", data[offset : offset + 2])[0]
        if marker in (0xC0, 0xC1, 0xC2, 0xC3):
            height, width = struct.unpack(">HH", data[offset + 3 : offset + 7])
            return width, height
        offset += length
    raise AssertionError("JPEG SOF marker not found")


def test_web_brand_uses_hd_image_and_spins_while_playing():
    css = (ROOT / "web/glass.css").read_text(encoding="utf-8")
    assert "data:image/webp;base64," in css
    assert "animation: brand-spin 9s linear infinite !important;" in css
    assert "animation-play-state: paused !important;" in css
    assert ".is-playing .brand-mark { animation-play-state: running !important; }" in css
    assert "@keyframes brand-spin { to { transform: rotate(360deg); } }" in css
    assert "@media (prefers-reduced-motion: reduce)" not in css

    html = (ROOT / "web/index.html").read_text(encoding="utf-8")
    assert 'href="static/favicon.svg?v=2.1.7"' in html

    svg = (ROOT / "web/favicon.svg").read_text(encoding="utf-8")
    encoded = svg.split('href="data:image/png;base64,', 1)[1].split('"', 1)[0]
    assert _png_size(base64.b64decode(encoded)) == (128, 128)


def test_desktop_and_mobile_icon_assets_are_hd():
    assert _png_size(_load_b64("packaging/musicdock.png.b64")) == (512, 512)
    ico = _load_b64("packaging/musicdock.ico.b64")
    assert ico[:4] == b"\x00\x00\x01\x00"
    count = struct.unpack("<H", ico[4:6])[0]
    sizes = set()
    for index in range(count):
        entry = 6 + 16 * index
        width = ico[entry] or 256
        height = ico[entry + 1] or 256
        sizes.add((width, height))
    assert {(16, 16), (32, 32), (48, 48), (128, 128), (256, 256)} <= sizes

    assert _png_size(_load_b64("mobile/android/icon/ic_launcher.png.b64")) == (512, 512)
    assert _png_size(_load_b64("mobile/android/icon/ic_brand.png.b64")) == (512, 512)
    assert _png_size(_load_b64("mobile/ios/brand/Brand.png.b64")) == (512, 512)
    assert _jpeg_size(_load_b64("mobile/ios/brand/AppIcon.jpg.b64")) == (1024, 1024)

    imageset = json.loads(
        (ROOT / "mobile/ios/Assets.xcassets/Brand.imageset/Contents.json").read_text(encoding="utf-8")
    )
    assert imageset["images"][0]["filename"] == "Brand.png"

def _png_first_pixel_alpha(data: bytes) -> int:
    """Alpha of pixel (0, 0) for an 8-bit RGBA PNG; the first pixel is filter-independent."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    offset = 8
    idat = bytearray()
    while offset < len(data):
        length = struct.unpack(">I", data[offset : offset + 4])[0]
        kind = data[offset + 4 : offset + 8]
        chunk = data[offset + 8 : offset + 8 + length]
        offset += 12 + length
        if kind == b"IHDR":
            _w, _h, depth, color = struct.unpack(">IIBB", chunk[:10])
            assert depth == 8 and color == 6
        elif kind == b"IDAT":
            idat += chunk
        elif kind == b"IEND":
            break
    raw = zlib.decompress(bytes(idat))
    return raw[4]


def test_brand_icons_are_transparent_cutouts_without_dark_disc():
    for relative in (
        "packaging/musicdock.png.b64",
        "mobile/android/icon/ic_launcher.png.b64",
        "mobile/android/icon/ic_brand.png.b64",
        "mobile/ios/brand/Brand.png.b64",
    ):
        data = _load_b64(relative)
        assert _png_size(data) == (512, 512), relative
        assert _png_first_pixel_alpha(data) == 0, relative

    ico = _load_b64("packaging/musicdock.ico.b64")
    start = ico.index(b"\x89PNG\r\n\x1a\n")
    end = ico.index(b"IEND", start) + 8
    assert _png_first_pixel_alpha(ico[start:end]) == 0

    css = (ROOT / "web/glass.css").read_text(encoding="utf-8")
    assert ") center / contain no-repeat;" in css
    assert "#12161e" not in css
    assert "border: 1px solid #eaf3ff40" not in css
    assert "border: 0;" in css

    java = (ROOT / "mobile/android/src/com/ruic/musicdock/Main.java").read_text(encoding="utf-8")
    assert "logo.setBackground(null);" in java
    assert "0xff10141d" not in java

    swift = (ROOT / "mobile/ios/MusicDock.swift").read_text(encoding="utf-8")
    assert "stroke(LinearGradient(colors:[.white,.gold]" not in swift



def test_native_headers_render_and_rotate_the_brand_image():
    java = (ROOT / "mobile/android/src/com/ruic/musicdock/Main.java").read_text(encoding="utf-8")
    assert "import android.animation.*;" in java
    assert "logo.setImageResource(R.drawable.ic_brand);" in java
    assert "ObjectAnimator.ofFloat(logo,View.ROTATION,0f,360f)" in java
    assert "spinLogo(playing&&visible);" in java
    assert "onPause(){visible=false;spinLogo(false);" in java

    swift = (ROOT / "mobile/ios/MusicDock.swift").read_text(encoding="utf-8")
    assert 'Image("Brand")' in swift
    assert ".rotationEffect(.degrees(spinning ? 360 : 0))" in swift
    assert ".repeatForever(autoreverses:false)" in swift
    assert "private var spinning: Bool { p.playing && phase == .active }" in swift

    ps = (ROOT / "mobile/android/build.ps1").read_text(encoding="utf-8")
    assert "@('ic_launcher','ic_brand')" in ps
    sh = (ROOT / "mobile/ios/build.sh").read_text(encoding="utf-8")
    assert "brand/Brand.png.b64" in sh and "Assets.xcassets/Brand.imageset/Brand.png" in sh


def test_renamed_brand_is_applied_across_clients():
    html = (ROOT / "web/index.html").read_text(encoding="utf-8")
    assert "<title>小雅音乐坞 MusicDock · 音乐播放器</title>" in html
    assert "<strong>小雅音乐坞</strong>" in html

    manifest = (ROOT / "mobile/android/AndroidManifest.xml").read_text(encoding="utf-8")
    assert 'android:label="小雅音乐坞"' in manifest
    java = (ROOT / "mobile/android/src/com/ruic/musicdock/Main.java").read_text(encoding="utf-8")
    assert 'text("小雅音乐坞",17' in java

    plist = (ROOT / "mobile/ios/Info.plist").read_text(encoding="utf-8")
    assert "<key>CFBundleDisplayName</key><string>小雅音乐坞</string>" in plist
    swift = (ROOT / "mobile/ios/MusicDock.swift").read_text(encoding="utf-8")
    assert 'Text("小雅音乐坞").font(.headline)' in swift

    config = (ROOT / "musicdock/config.py").read_text(encoding="utf-8")
    assert 'APP_CN = "小雅音乐坞"' in config
    assert 'payload["app_cn"] == "小雅音乐坞"' in (ROOT / "tests/test_api.py").read_text(encoding="utf-8")
    assert 'AppNameCn "小雅音乐坞"' in (ROOT / "packaging/MusicDock-Native.iss").read_text(encoding="utf-8")
