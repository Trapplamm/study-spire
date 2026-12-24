#!/usr/bin/env python3
"""
CI helper: patches freshly generated Capacitor Android project with:
  - Study Spire launcher icons (mipmap-mdpi .. mipmap-xxxhdpi)
  - Version name & versionCode from web/version.json
  - Dark obsidian window background (zero white splash flash)
"""
import json
import re
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ANDROID_APP = ROOT / 'android' / 'app'
RES = ANDROID_APP / 'src' / 'main' / 'res'

ver = json.loads((ROOT / 'web' / 'version.json').read_text(encoding='utf-8'))
semver = ver.get('version', '1.1.5')
vcode = int(ver.get('versionCode', 115))

# 1. Patch versionCode & versionName in build.gradle
gradle = ANDROID_APP / 'build.gradle'
if gradle.exists():
    txt = gradle.read_text(encoding='utf-8')
    txt = re.sub(r'versionCode\s+\d+', f'versionCode {vcode}', txt)
    txt = re.sub(r'versionName\s+"[^"]+"', f'versionName "{semver}"', txt)
    gradle.write_text(txt, encoding='utf-8')
    print(f'Patched Android build.gradle -> versionName={semver}, versionCode={vcode}')

# 2. Replace launcher icons cleanly across all mipmap densities
icon_src = Image.open(ROOT / 'web' / 'icons' / 'icon-512.png').convert('RGBA')
mask_src = Image.open(ROOT / 'web' / 'icons' / 'icon-maskable-512.png').convert('RGBA')
sizes = {
    'mipmap-mdpi': 48,
    'mipmap-hdpi': 72,
    'mipmap-xhdpi': 96,
    'mipmap-xxhdpi': 144,
    'mipmap-xxxhdpi': 192,
}
for folder, px in sizes.items():
    d = RES / folder
    if d.exists():
        icon_src.resize((px, px), Image.Resampling.LANCZOS).save(d / 'ic_launcher.png')
        icon_src.resize((px, px), Image.Resampling.LANCZOS).save(d / 'ic_launcher_round.png')
        fg_px = int(round(px * 2.25))
        mask_src.resize((fg_px, fg_px), Image.Resampling.LANCZOS).save(d / 'ic_launcher_foreground.png')

# 3. Remove adaptive icon XML background clash or set dark background color
colors_xml = RES / 'values' / 'ic_launcher_background.xml'
if colors_xml.exists():
    colors_xml.write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<resources>\n'
        '    <color name="ic_launcher_background">#070A12</color>\n'
        '</resources>\n',
        encoding='utf-8',
    )
print('Patched Android icons & dark background successfully!')
