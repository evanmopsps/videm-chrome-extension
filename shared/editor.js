import { decode, encode, formats, ratio, size } from './compressor.js';
import { tools, toolUrl } from './tools.js';

export function mount() {
  const spacious = document.body.classList.contains('workbench');
  document.querySelector('main').innerHTML = `
    <header><div class="brand"><img src="icons/icon32.png" alt="" width="24" height="24">Videm</div><span class="local">On-device</span></header>
    <h1>${spacious ? 'Image workbench' : 'Image toolkit'}</h1>
    <div class="layout"><section aria-label="Source image">
      <input type="file" id="file" hidden accept="${formats.join(',')}">
      <button id="drop" title="Choose or replace image">
        <span id="empty"><svg width="40" height="40" viewBox="0 0 40 40" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="4" y="6" width="32" height="28" rx="2"/><circle cx="14" cy="15" r="3"/><path d="m5 28 8-7 6 5 7-9 9 10"/></svg><strong>Choose an image</strong><small>or drop a file here · ⌘ / Ctrl + V to paste</small></span>
        <img hidden id="preview" alt="Source image preview">
      </button>
      <div id="source" hidden><strong id="name"></strong><small id="meta"></small></div>
    </section><section class="settings" aria-label="Export settings">
      <div class="fields"><label>Format<select id="format"><option value="image/webp">WebP</option><option value="image/jpeg">JPEG</option><option value="image/png">PNG</option></select></label>
      <label>Max width<select id="width"><option value="0">Original</option><option value="1920">1920px</option><option value="1280">1280px</option><option value="800">800px</option></select></label></div>
      <label class="quality">Quality <output id="level" for="quality">80%</output><input type="range" id="quality" min="40" max="95" value="80"></label>
      <div id="result" hidden><small>Export size</small><strong id="bytes"></strong><span id="savings"></span></div>
      <div class="actions"><button id="download" disabled>Download</button><button id="copy" title="Copy image and export statistics" disabled>Copy data</button><button id="reset" disabled>Reset</button></div>
      <p id="status" role="status" aria-live="polite"></p>
    </section></div>
    <footer><h2>Free tools on Videm <span>Online ↗</span></h2><nav aria-label="Videm online tools"></nav></footer>`;
  const $ = id => document.getElementById(id);
  for (const [slug, title] of tools) {
    const link = document.createElement('a');
    Object.assign(link, { href: toolUrl(slug), target: '_blank', rel: 'noopener noreferrer', textContent: title });
    document.querySelector('nav').append(link);
  }

  let source, bitmap, previewUrl, result, exportUrl, revision = 0, renderId = 0, qualityEdited = false;
  const status = text => { $('status').textContent = text; };
  const qualityLabel = () => { $('level').value = $('quality').disabled ? 'Lossless' : `${$('quality').value}%`; };
  chrome.storage.local.get('quality').then(({ quality }) => {
    if (!qualityEdited && Number.isInteger(quality) && quality >= 40 && quality <= 95) {
      $('quality').value = quality;
      qualityLabel();
      if (bitmap) render();
    }
  });

  function clearExport() {
    renderId++;
    result = null;
    URL.revokeObjectURL(exportUrl);
    $('result').hidden = true;
    $('download').disabled = $('copy').disabled = true;
  }
  function reset() {
    revision++;
    clearExport();
    bitmap?.close();
    bitmap = source = null;
    $('preview').removeAttribute('src');
    URL.revokeObjectURL(previewUrl);
    $('preview').hidden = $('source').hidden = $('reset').disabled = true;
    $('empty').hidden = false;
    $('file').value = '';
    status('');
  }
  async function render() {
    clearExport();
    $('quality').disabled = $('format').value === 'image/png';
    qualityLabel();
    if (!bitmap) return;
    const id = renderId;
    status('Preparing export…');
    try {
      const next = await encode(bitmap, $('format').value, +$('quality').value, +$('width').value);
      if (id !== renderId) return;
      result = next;
      exportUrl = URL.createObjectURL(next.blob);
      const diff = source.size - next.blob.size;
      const percent = Math.abs(diff / source.size * 100).toFixed(1);
      $('bytes').textContent = size(next.blob.size);
      $('savings').textContent = `${Math.abs(diff).toLocaleString()} bytes ${diff >= 0 ? 'saved' : 'added'} · ${percent}% ${diff >= 0 ? 'smaller' : 'larger'}`;
      $('download').disabled = $('copy').disabled = $('result').hidden = false;
      status('');
    } catch (e) { if (id === renderId) status(e.message); }
  }
  async function load(file, id) {
    try {
      const image = await decode(file);
      if (id !== revision) { image.close(); return; }
      bitmap = image;
      source = file;
      previewUrl = URL.createObjectURL(file);
      $('preview').src = previewUrl;
      $('preview').hidden = $('source').hidden = false;
      $('empty').hidden = true;
      $('name').textContent = file.name;
      $('meta').textContent = `${image.width} × ${image.height} · ${ratio(image.width, image.height)} · ${size(file.size)}`;
      await render();
    } catch (e) { if (id === revision) status(e.message); }
  }
  function choose(file) {
    if (!file) return;
    reset();
    $('reset').disabled = false;
    status('Reading image…');
    load(file, revision);
  }
  $('drop').onclick = () => $('file').click();
  $('file').onchange = () => choose($('file').files[0]);
  window.ondragover = event => { event.preventDefault(); $('drop').classList.add('over'); };
  window.ondragleave = event => { if (!event.relatedTarget) $('drop').classList.remove('over'); };
  window.ondrop = event => { event.preventDefault(); $('drop').classList.remove('over'); choose(event.dataTransfer.files[0]); };
  document.addEventListener('paste', event => {
    const file = [...event.clipboardData.files].find(f => formats.includes(f.type));
    if (file) { event.preventDefault(); choose(file); }
  });
  $('quality').oninput = () => { qualityEdited = true; render(); };
  $('quality').onchange = () => chrome.storage.local.set({ quality: +$('quality').value });
  $('format').onchange = $('width').onchange = render;
  $('reset').onclick = reset;
  $('download').onclick = () => {
    if (!result) return;
    const link = document.createElement('a');
    link.href = exportUrl;
    link.download = `${source.name.replace(/\.[^.]+$/, '')}-videm.${result.blob.type.split('/')[1].replace('jpeg', 'jpg')}`;
    link.click();
  };
  $('copy').onclick = async () => {
    const id = renderId;
    try {
      await navigator.clipboard.writeText(`${source.name}\n${$('meta').textContent}\n${result.blob.type} · ${result.width} × ${result.height} · ${result.blob.size} bytes\n${$('savings').textContent}`);
      if (id === renderId) status('Image details copied.');
    } catch { if (id === renderId) status('Clipboard unavailable. Select and copy the details instead.'); }
  };
  return { async openSource(value) {
    const id = revision;
    status('Reading selected image…');
    try {
      const url = new URL(value);
      if (!['https:', 'http:', 'data:'].includes(url.protocol)) throw new Error();
      if (url.protocol === 'data:' && !formats.some(type => value.startsWith(`data:${type};`))) throw new Error();
      const response = await fetch(url, { mode: 'cors', credentials: 'omit', referrerPolicy: 'no-referrer', signal: AbortSignal.timeout(12000) });
      if (!response.ok) throw new Error();
      const blob = await response.blob();
      if (!formats.includes(blob.type)) throw new Error();
      let name = 'Selected image';
      if (url.protocol !== 'data:') name = decodeURIComponent(url.pathname.split('/').pop()) || name;
      if (id === revision) choose(new File([blob], name, { type: blob.type }));
    } catch { if (id === revision) status('This image could not be opened directly. Copy the image and press Cmd/Ctrl+V, or drop a file here.'); }
  } };
}
