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
semver = ver.get('version', '2.0.0')
android_ver_name = ver.get('androidVersionName', semver)
vcode = int(ver.get('versionCode', 20000))

# 1. Patch versionCode & versionName in build.gradle
gradle = ANDROID_APP / 'build.gradle'
if gradle.exists():
    txt = gradle.read_text(encoding='utf-8')
    txt = re.sub(r'versionCode\s+\d+', f'versionCode {vcode}', txt)
    txt = re.sub(r'versionName\s+"[^"]+"', f'versionName "{android_ver_name}"', txt)
    gradle.write_text(txt, encoding='utf-8')
    print(f'Patched Android build.gradle -> versionName={android_ver_name}, versionCode={vcode}')

# 1b. Lock landscape orientation & merge configChanges in AndroidManifest.xml
manifest = ANDROID_APP / 'src' / 'main' / 'AndroidManifest.xml'
if manifest.exists():
    mtxt = manifest.read_text(encoding='utf-8')

    def patch_activity_tag(match):
        tag = match.group(0)
        # Ensure android:screenOrientation="sensorLandscape"
        if 'android:screenOrientation=' in tag:
            tag = re.sub(
                r'android:screenOrientation="[^"]*"',
                'android:screenOrientation="sensorLandscape"',
                tag,
            )
        else:
            tag = tag.replace('<activity', '<activity\n            android:screenOrientation="sensorLandscape"', 1)

        # Merge android:configChanges with orientation|screenSize|keyboardHidden
        required_changes = ['orientation', 'screenSize', 'keyboardHidden']
        cc_m = re.search(r'android:configChanges="([^"]*)"', tag)
        if cc_m:
            existing = [x.strip() for x in cc_m.group(1).split('|') if x.strip()]
            for item in required_changes:
                if item not in existing:
                    existing.append(item)
            merged = '|'.join(existing)
            tag = tag[:cc_m.start(1)] + merged + tag[cc_m.end(1):]
        else:
            tag = tag.replace('<activity', '<activity\n            android:configChanges="orientation|screenSize|keyboardHidden"', 1)
        return tag

    new_mtxt, count = re.subn(r'<activity\b[^>]*>', patch_activity_tag, mtxt, count=1, flags=re.S)
    if count:
        manifest.write_text(new_mtxt, encoding='utf-8')
        print('Patched AndroidManifest.xml -> sensorLandscape + merged configChanges')
    else:
        print('WARNING: <activity> tag not found in AndroidManifest.xml')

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

# 3. Set dark background color matching icon corner pixel
corner_rgb = icon_src.getpixel((4, 4))[:3]
bg_hex = '#{:02X}{:02X}{:02X}'.format(*corner_rgb)
colors_xml = RES / 'values' / 'ic_launcher_background.xml'
if colors_xml.exists():
    colors_xml.write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<resources>\n'
        f'    <color name="ic_launcher_background">{bg_hex}</color>\n'
        '</resources>\n',
        encoding='utf-8',
    )
print(f'Patched Android icons & background ({bg_hex}) successfully!')
