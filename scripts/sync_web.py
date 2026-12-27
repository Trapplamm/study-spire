#!/usr/bin/env python3
"""
Study Spire 一键版本同步脚本
用法:
  python scripts/sync_web.py study_spire_v116.html
  (不传参数时自动寻找项目根目录下编号最新的 study_spire_v*.html)

功能:
  1. 自动将新版单文件 HTML 注入 PWA 清单、苹果/安卓图标、app-shell.js（防重复注入）并输出到 web/index.html
  2. 自动提取版本号（如 V116 -> 1.1.6），同步更新:
     - web/version.json
     - web/sw.js (刷新离线缓存版本，手机/电脑秒弹出更新提示，存档 100% 保留)
     - package.json
     - src-tauri/tauri.conf.json & src-tauri/Cargo.toml
"""
import re
import sys
import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / 'web'

SHELL_HEAD_START = '<!-- STUDY-SPIRE-APP-HEAD-START -->'
SHELL_HEAD_END = '<!-- STUDY-SPIRE-APP-HEAD-END -->'
SHELL_HEAD_SNIPPET = f"""{SHELL_HEAD_START}
<meta name="theme-color" content="#0b101c">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="学习尖塔">
<link rel="manifest" href="./manifest.webmanifest">
<link rel="icon" type="image/png" sizes="192x192" href="./icons/icon-192.png">
<link rel="apple-touch-icon" href="./icons/apple-touch-icon.png">
{SHELL_HEAD_END}"""

SHELL_SCRIPT_TAG = '<script src="./app-shell.js" defer></script>'


def parse_semver(html_text: str, filename: str):
    # Gather candidate sources: filename, <title> anywhere in HTML, and .v95-ver badge
    sources = [filename]
    m_title = re.search(r'<title[^>]*>(.*?)</title>', html_text, re.S | re.I)
    if m_title:
        sources.append(m_title.group(1))
    m_badge = re.search(r'class="v95-ver">([^<]+)<', html_text)
    if m_badge:
        sources.append(m_badge.group(1))
    sources.append(html_text[:600])

    # Try 3-part dotted semver first (e.g. V1.8.22 / v1.4.0)
    for src in sources:
        m = re.search(r'[vV](\d+)\.(\d+)\.(\d+)', src)
        if m:
            major, minor, patch = int(m.group(1)), int(m.group(2)), int(m.group(3))
            code = major * 10000 + minor * 100 + patch
            return f'{major}.{minor}.{patch}', f'V{major}.{minor}.{patch}', code

    # Try 2-part dotted version (e.g. V2.0 -> semver 2.0.0, tag V2.0)
    for src in sources:
        m = re.search(r'[vV](\d+)\.(\d+)(?!\.\d)', src)
        if m:
            major, minor = int(m.group(1)), int(m.group(2))
            code = major * 10000 + minor * 100
            return f'{major}.{minor}.0', f'V{major}.{minor}', code

    # Fallback: legacy V115 / v116 format
    num = None
    for src in sources:
        m = re.search(r'[vV](\d{2,4})', src)
        if m:
            num = int(m.group(1))
            break
    if num is None:
        return '1.0.0', 'V100', 100
    major = num // 100
    minor = (num // 10) % 10
    patch = num % 10
    return f'{major}.{minor}.{patch}', f'V{num}', num


def find_latest_html():
    candidates = []
    for p in ROOT.glob('study_spire*.html'):
        m = re.search(r'[vV](\d+)', p.name)
        score = int(m.group(1)) if m else 0
        candidates.append((score, p.stat().st_mtime, p))
    if not candidates:
        return None
    candidates.sort(reverse=True)
    return candidates[0][2]


def inject_shell(html: str) -> str:
    # Remove any previous injected block cleanly
    html = re.sub(
        re.escape(SHELL_HEAD_START) + r'.*?' + re.escape(SHELL_HEAD_END) + r'\n?',
        '',
        html,
        flags=re.S,
    )
    html = html.replace(SHELL_SCRIPT_TAG + '\n', '').replace(SHELL_SCRIPT_TAG, '')

    # Inject PWA head tags right after <meta name="viewport"...> or before </head>
    vp_m = re.search(r'<meta\s+name="viewport"[^>]*>', html, re.I)
    if vp_m:
        pos = vp_m.end()
        html = html[:pos] + '\n' + SHELL_HEAD_SNIPPET + html[pos:]
    else:
        html = html.replace('</head>', SHELL_HEAD_SNIPPET + '\n</head>', 1)

    # Inject app-shell.js right before </body>
    body_end = html.rfind('</body>')
    if body_end != -1:
        html = html[:body_end] + '\n' + SHELL_SCRIPT_TAG + '\n' + html[body_end:]
    else:
        html += '\n' + SHELL_SCRIPT_TAG + '\n'
    return html


def update_json_version(path: Path, semver: str):
    if not path.exists():
        return
    data = json.loads(path.read_text(encoding='utf-8'))
    data['version'] = semver
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    if len(sys.argv) >= 2:
        src_path = Path(sys.argv[1]).resolve()
    else:
        src_path = find_latest_html()
        if src_path is None:
            print('❌ 未找到 study_spire*.html，请把新版 HTML 放到项目根目录，或执行：')
            print('   python scripts/sync_web.py 你的文件.html')
            sys.exit(1)

    if not src_path.exists():
        print(f'❌ 文件不存在: {src_path}')
        sys.exit(1)

    raw_html = src_path.read_text(encoding='utf-8')
    semver, tag, code = parse_semver(raw_html, src_path.name)
    out_html = inject_shell(raw_html)

    WEB_DIR.mkdir(parents=True, exist_ok=True)
    (WEB_DIR / 'index.html').write_text(out_html, encoding='utf-8')

    # Update version.json
    ver_obj = {
        'version': semver,
        'androidVersionName': tag.lstrip('vV'),
        'tag': tag,
        'versionCode': code,
        'builtAt': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
    }
    (WEB_DIR / 'version.json').write_text(json.dumps(ver_obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    # Bump Service Worker cache version so PWA clients auto-detect update immediately
    sw_path = WEB_DIR / 'sw.js'
    if sw_path.exists():
        sw_txt = sw_path.read_text(encoding='utf-8')
        sw_txt = re.sub(
            r"const CACHE_NAME = 'study-spire-[^']+';",
            f"const CACHE_NAME = 'study-spire-v{semver}-{code}';",
            sw_txt,
            count=1,
        )
        sw_path.write_text(sw_txt, encoding='utf-8')

    # Sync package.json, tauri.conf.json, Cargo.toml
    update_json_version(ROOT / 'package.json', semver)
    update_json_version(ROOT / 'src-tauri' / 'tauri.conf.json', semver)

    cargo_path = ROOT / 'src-tauri' / 'Cargo.toml'
    if cargo_path.exists():
        ctxt = cargo_path.read_text(encoding='utf-8')
        ctxt = re.sub(r'^version = "[^"]+"', f'version = "{semver}"', ctxt, count=1, flags=re.M)
        cargo_path.write_text(ctxt, encoding='utf-8')

    print(f'✅ 同步完成！来源: {src_path.name}')
    print(f'   版本号: {tag} (semver {semver}, versionCode {code})')
    print(f'   输出: web/index.html ({len(out_html)/1024/1024:.2f} MB)')
    print('   接下来执行 git push 即可自动更新 PWA；推标签 v' + semver + ' 即可云端生成新版 APK + EXE！')


if __name__ == '__main__':
    main()
