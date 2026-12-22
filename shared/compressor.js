export const formats = ['image/png', 'image/jpeg', 'image/webp', 'image/gif', 'image/avif'];

export async function decode(file) {
  if (!formats.includes(file.type)) throw new Error('Choose a PNG, JPEG, WebP, GIF or AVIF image.');
  const bitmap = await createImageBitmap(file).catch(() => { throw new Error('Chrome could not decode this image. Try another file.'); });
  return bitmap;
}

export async function encode(bitmap, type, quality, maxWidth) {
  const canvas = document.createElement('canvas');
  canvas.width = Math.min(maxWidth || bitmap.width, bitmap.width);
  canvas.height = Math.max(1, Math.round(bitmap.height * canvas.width / bitmap.width));
  try {
    const context = canvas.getContext('2d');
    context.imageSmoothingQuality = 'high';
    if (type === 'image/jpeg') {
      context.fillStyle = 'white';
      context.fillRect(0, 0, canvas.width, canvas.height);
    }
    context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise(resolve => canvas.toBlob(resolve, type, quality / 100));
    if (!blob || blob.type !== type) throw new Error('Chrome could not export this format. Try a smaller width.');
    return { blob, width: canvas.width, height: canvas.height };
  } finally {
    canvas.width = canvas.height = 0;
  }
}

export function size(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 ** 2) return `${(bytes / 1024).toFixed(1)} KiB`;
  return `${(bytes / 1024 ** 2).toFixed(2)} MiB`;
}

export function ratio(w, h) {
  let a = w, b = h;
  while (b) [a, b] = [b, a % b];
  return `${w / a}:${h / a}`;
}
