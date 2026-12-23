# Videm Image Toolkit

A Manifest V3 extension for inspecting, resizing and compressing images locally in Chrome.

**[Install from Chrome Web Store](https://chromewebstore.google.com/detail/cglhnhcmcaedlkkfhfgciglphmjncndp)**

Open the toolbar popup, then choose, paste or drop an image. **Copy data** copies the source and export statistics. Download saves a new file; your original stays intact. PNG uses lossless encoding; JPEG uses a white background for transparent pixels. Animated inputs export as a single still frame. Already optimized files can grow when re-encoded.

Right-click a web image and choose **Videm Image Toolkit → Inspect & Compress Image Locally** for the tab-sized editor. This command requests the selected source image from its original URL without credentials. Sites can block direct access; in that case copy the image itself and paste it into the workbench, or drop a saved file. The optional Videm links open online tools without forwarding the image or its URL.

## Videm online tools

- [Videm homepage](https://videm.ai/?ref=chrome-ext)
- [Batch Image Compressor](https://videm.ai/compress-image?ref=chrome-ext)
- [AI Image Upscaler](https://videm.ai/image-upscaler?ref=chrome-ext)
- [Background Remover](https://videm.ai/remove-background?ref=chrome-ext)
- [Image to Video](https://videm.ai/image-to-video?ref=chrome-ext)

## Local development and release

1. At `chrome://extensions`, enable Developer mode and choose **Load unpacked**. Select this repository directory (or a directory containing the extracted release ZIP).
2. Build with `node scripts/package.mjs` (requires Node.js and the `zip` utility). The runtime has no third-party dependencies.
3. For the offline browser checks, install Python packages `Pillow` and `playwright`, then run `python3 -m playwright install chromium` and `python3 scripts/verify.py`. Run the build before verification.
4. The release is `dist/videm-image-toolkit-v1.0.0.zip`. Listing text and dashboard details are in [STORE_LISTING.md](STORE_LISTING.md); upload images are in `store-assets/`.
