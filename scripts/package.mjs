import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, renameSync, rmdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

process.chdir(fileURLToPath(new URL('../', import.meta.url)));
const manifest = JSON.parse(readFileSync('manifest.json', 'utf8'));
const files = [
  'manifest.json',
  'background.js',
  'popup.html',
  'popup.js',
  'workbench.html',
  'workbench.js',
  'shared/styles.css',
  'shared/compressor.js',
  'shared/editor.js',
  'shared/tools.js',
  'icons/videm-logo.png',
  ...Object.values(manifest.icons),
];
mkdirSync('dist', { recursive: true });
const stage = mkdtempSync('dist/.package-');
const target = `dist/videm-image-toolkit-v${manifest.version}.zip`;
execFileSync('zip', ['-Xq', `${stage}/runtime.zip`, ...files]);
renameSync(`${stage}/runtime.zip`, target);
rmdirSync(stage);
console.log(target);
