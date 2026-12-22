"""Verify the packaged extension in an isolated Chromium profile."""
import argparse
import base64
import json
import math
import os
import random
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image, ImageDraw
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'store-assets'
SCREENS = ['screenshot-1-popup.png', 'screenshot-2-workbench.png']


def sample(path):
    # Deterministic local test PNG (1440x960, 3:2) with rich gradients and detail for offline tests.
    width, height = 1440, 960
    image = Image.new('RGB', (width, height), '#0c1328')
    draw = ImageDraw.Draw(image)
    for y in range(height):
        t = y / height
        r = int(12 + 34 * (1 - t) + 18 * math.sin(t * math.pi))
        g = int(20 + 54 * (1 - t) + 22 * math.sin(t * math.pi))
        b = int(46 + 115 * (1 - t) + 38 * math.sin(t * math.pi))
        draw.line([(0, y), (width, y)], fill=(r, g, b))
    for i in range(42):
        cx = int(160 + i * 32)
        cy = int(280 + 180 * math.sin(i * 0.25))
        rad = 60 + (i % 5) * 28
        col = (95 + (i * 3) % 90, 120 + (i * 5) % 85, 225 + (i * 2) % 30)
        draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=col, width=2)
    grain = Image.frombytes('L', image.size, random.Random(32).randbytes(width * height))
    Image.blend(image, grain.convert('RGB'), 0.06).save(path)


def aspect_ratio(w, h):
    g = math.gcd(w, h)
    return f'{w // g}:{h // g}'


def verify(capture, sample_path=None):
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        tmp = Path(tmp)
        ext = tmp / 'runtime'
        with ZipFile(ROOT / 'dist/videm-image-toolkit-v1.0.0.zip') as archive:
            manifest = json.loads(archive.read('manifest.json'))
            assert manifest['manifest_version'] == 3
            assert sorted(manifest['permissions']) == ['contextMenus', 'storage']
            assert not any(k in manifest for k in ['host_permissions', 'optional_permissions', 'optional_host_permissions', 'content_scripts'])
            assert '<all_urls>' not in str(manifest)
            expected = {
                'manifest.json', 'popup.html', 'popup.js', 'background.js',
                'workbench.html', 'workbench.js', 'shared/styles.css',
                'shared/editor.js', 'shared/tools.js', 'shared/compressor.js',
                'icons/videm-logo.png', *manifest['icons'].values(),
            }
            assert sorted(archive.namelist()) == sorted(expected), (sorted(archive.namelist()), sorted(expected))
            archive.extractall(ext)
        assert (ext / manifest['action']['default_popup']).is_file()
        assert (ext / manifest['background']['service_worker']).is_file()
        for pixels, filename in manifest['icons'].items():
            with Image.open(ext / filename) as im:
                assert im.format == 'PNG' and im.size == (int(pixels),) * 2
                im.verify()
        with Image.open(ext / 'icons/videm-logo.png') as im:
            assert im.format == 'PNG' and im.size[0] >= 48 and im.size[1] >= 48
            im.verify()

        if sample_path:
            image = Path(sample_path)
        else:
            image = tmp / 'sample-photo.png'
            sample(image)
        with Image.open(image) as sim:
            src_w, src_h = sim.size
            src_mime = Image.MIME[sim.format]
        expected_meta = f'{src_w} × {src_h} · {aspect_ratio(src_w, src_h)}'
        expected_resized_h = max(1, round(src_h * 800 / src_w))

        ctx = pw.chromium.launch_persistent_context(
            str(tmp / 'profile'), channel='chromium',
            executable_path=os.getenv('CHROMIUM_EXECUTABLE'), headless=True,
            viewport={'width': 1280, 'height': 800},
            args=[f'--disable-extensions-except={ext}', f'--load-extension={ext}'],
        )
        worker = (ctx.service_workers or [ctx.wait_for_event('serviceworker')])[0]
        origin = worker.url.rsplit('/', 1)[0]
        errors, external = [], []
        ctx.on('request', lambda req: external.append(req.url) if req.url.startswith(('http:', 'https:')) else None)
        ctx.set_offline(True)
        for view in ['popup', 'workbench']:
            page = ctx.new_page()
            page.on('console', lambda msg: errors.append(msg.text) if msg.type == 'error' else None)
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.add_init_script('window.violations=[]; document.addEventListener("securitypolicyviolation", e=>violations.push(e.violatedDirective))')
            page.goto(f'{origin}/{view}.html')
            if capture:
                # Ensure crisp default 80% quality for both UI captures
                page.evaluate('chrome.storage.local.set({ quality: 80 })')
                page.reload()
            page.locator('#file').set_input_files(image)
            expect(page.locator('#download')).to_be_enabled()
            assert expected_meta in page.locator('#meta').inner_text()
            if capture:
                if view == 'popup':
                    page.locator('main').screenshot(path=capture / 'popup.png')
                else:
                    page.screenshot(path=capture / SCREENS[1])
            for fmt, codec in [('webp', 'WEBP'), ('jpeg', 'JPEG'), ('png', 'PNG')]:
                page.select_option('#format', 'image/' + fmt)
                page.select_option('#width', '800')
                expect(page.locator('#download')).to_be_enabled()
                with page.expect_download() as event:
                    page.click('#download')
                result = Path(event.value.path())
                with Image.open(result) as im:
                    assert im.format == codec and im.size == (800, expected_resized_h)
                    im.load()
                if fmt != 'png':
                    assert result.stat().st_size < image.stat().st_size
                    assert 'saved' in page.inner_text('#savings')
            page.select_option('#format', 'image/webp')
            page.locator('#quality').focus()
            page.keyboard.press('End')
            expect(page.locator('#level')).to_have_text('95%')
            assert page.evaluate('violations') == []
            page.reload()
            expect(page.locator('#quality')).to_have_value('95')
            for event_type in ['paste', 'drop']:
                page.evaluate('''([kind,base64,mime,fname])=>{
                    const bytes=Uint8Array.from(atob(base64),c=>c.charCodeAt(0));
                    const data=new DataTransfer(); data.items.add(new File([bytes],fname,{type:mime}));
                    document.body.dispatchEvent(kind==='paste'?new ClipboardEvent(kind,{clipboardData:data,bubbles:true,cancelable:true}):new DragEvent(kind,{dataTransfer:data,bubbles:true,cancelable:true}));
                }''', [event_type, base64.b64encode(image.read_bytes()).decode(), src_mime, image.name])
                try:
                    expect(page.locator('#download')).to_be_enabled()
                except AssertionError:
                    print(view, event_type, page.inner_text('#status'), errors)
                    raise
                page.click('#reset')
                assert page.is_disabled('#download') and page.locator('#empty').is_visible()
            assert page.evaluate('violations') == []
            page.close()
        assert not external and not errors, (external, errors)
        page = ctx.new_page()
        page.goto(f'{origin}/workbench.html?src=https%3A%2F%2Fexample.invalid%2Fblocked.png')
        page.get_by_text('Copy the image and press', exact=False).wait_for()
        assert '?' not in page.url
        ctx.close()
    print('PASS: manifest, ZIP allowlist, icons, both offline editors, source metadata, WebP/JPEG/PNG downloads, quality storage, paste/drop/reset, blocked-source recovery; no errors/CSP violations or external requests during local processing.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--capture', type=Path, help='Save raw UI captures to an existing directory')
    parser.add_argument('--sample', type=Path, help='Optional local image file for test/capture')
    args = parser.parse_args()
    verify(args.capture, args.sample)
    if not args.capture:
        for filename, dimensions in [(s, (1280, 800)) for s in SCREENS] + [('promo-small-440x280.png', (440, 280))]:
            with Image.open(ASSETS / filename) as im:
                assert im.format == 'PNG' and im.size == dimensions
                im.verify()
        print('PASS: both screenshots and promotional tile.')
