"""Verify the packaged extension in an isolated Chromium profile."""
import argparse
import base64
import io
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
    # Original line drawing of a folded torus, used for both real exports and screenshots.
    image = Image.new('RGB', (1440, 960), '#e2e6ce')
    draw = ImageDraw.Draw(image)
    for i in range(260):
        t = math.tau * i / 260
        points = []
        for j in range(121):
            a = math.tau * j / 120
            radius = 246 + 112 * math.cos(a)
            x = radius * math.cos(t)
            y = radius * math.sin(t)
            z = 104 * math.sin(a) + 154 * math.cos(2*t+.3)
            points.append((720 + 1.6*x-.4*y, 480+.44*x+.93*y-.84*z))
        draw.line(points, fill='#355344', width=2)
    grain = Image.frombytes('L', image.size, random.Random(32).randbytes(image.width * image.height))
    Image.blend(image, grain.convert('RGB'), 0.045).save(path)


def verify(capture):
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        tmp = Path(tmp)
        ext = tmp / 'runtime'
        with ZipFile(ROOT / 'dist/videm-image-toolkit-v1.0.0.zip') as archive:
            manifest = json.loads(archive.read('manifest.json'))
            assert manifest['manifest_version'] == 3
            assert sorted(manifest['permissions']) == ['contextMenus', 'storage']
            assert not any(k in manifest for k in ['host_permissions', 'optional_permissions', 'optional_host_permissions', 'content_scripts'])
            assert '<all_urls>' not in str(manifest)
            expected = {'manifest.json', 'popup.html', 'popup.css', 'popup.js', 'background.js', 'workbench.html', 'workbench.js', 'shared/editor.js', 'shared/tools.js', 'shared/compressor.js', *manifest['icons'].values()}
            assert sorted(archive.namelist()) == sorted(expected)
            archive.extractall(ext)
        assert (ext / manifest['action']['default_popup']).is_file()
        assert (ext / manifest['background']['service_worker']).is_file()
        for pixels, filename in manifest['icons'].items():
            with Image.open(ext / filename) as im:
                assert im.format == 'PNG' and im.size == (int(pixels),) * 2
                im.verify()
        image = tmp / 'fold-study.png'
        sample(image)
        ctx = pw.chromium.launch_persistent_context(str(tmp / 'profile'), channel='chromium',
            executable_path=os.getenv('CHROMIUM_EXECUTABLE'), headless=True, viewport={'width':1280, 'height':800},
            args=[f'--disable-extensions-except={ext}', f'--load-extension={ext}'])
        worker = (ctx.service_workers or [ctx.wait_for_event('serviceworker')])[0]
        origin = worker.url.rsplit('/', 1)[0]
        errors, external = [], []
        ctx.on('request', lambda req: external.append(req.url) if req.url.startswith(('http:', 'https:')) else None)
        ctx.set_offline(True)
        for index, view in enumerate(['popup', 'workbench']):
            page = ctx.new_page()
            page.on('console', lambda msg: errors.append(msg.text) if msg.type == 'error' else None)
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.add_init_script('window.violations=[]; document.addEventListener("securitypolicyviolation", e=>violations.push(e.violatedDirective))')
            page.goto(f'{origin}/{view}.html')
            page.locator('#file').set_input_files(image)
            expect(page.locator('#download')).to_be_enabled()
            assert '1440 × 960 · 3:2' in page.locator('#meta').inner_text()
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
                    assert im.format == codec and im.size == (800, 533)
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
                page.evaluate('''([kind,base64])=>{
                    const bytes=Uint8Array.from(atob(base64),c=>c.charCodeAt(0));
                    const data=new DataTransfer(); data.items.add(new File([bytes],'sample.png',{type:'image/png'}));
                    document.body.dispatchEvent(kind==='paste'?new ClipboardEvent(kind,{clipboardData:data,bubbles:true,cancelable:true}):new DragEvent(kind,{dataTransfer:data,bubbles:true,cancelable:true}));
                }''', [event_type, base64.b64encode(image.read_bytes()).decode()])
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
    args = parser.parse_args()
    verify(args.capture)
    if not args.capture:
        for filename, dimensions in [(s, (1280,800)) for s in SCREENS] + [('promo-small-440x280.png', (440,280))]:
            with Image.open(ASSETS / filename) as im:
                assert im.format == 'PNG' and im.size == dimensions
                im.verify()
        print('PASS: both screenshots and promotional tile.')
