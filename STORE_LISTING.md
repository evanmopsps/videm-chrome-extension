# Chrome Web Store dashboard · v1.0.0

**Name:** Videm Image Toolkit: Local Compress & Inspect

**Short description:** Inspect dimensions, resize images and export WebP, JPEG or PNG locally in Chrome. No uploads or account required.

**Category:** Tools (Productivity)

**Language:** English

## Full description

Check the dimensions and file size of an image, resize it, and save a lighter copy without leaving Chrome. Choose a file, drop it into the toolbar popup, or paste an image from the clipboard. Image processing runs on your device and works offline.

- Inspect PNG, JPEG, WebP, GIF and AVIF files. See the file name, pixel dimensions, aspect ratio and original size.
- Export WebP, JPEG or PNG. Keep the original width or limit it to 1920, 1280 or 800 pixels.
- Adjust JPEG or WebP quality between 40% and 95%. Compare the output size and exact byte difference before downloading.
- Download a new file or copy its statistics. Animated images export as a still frame.
- Right-click a web image to open a larger workbench. If the site restricts direct access, paste the image or drop a local copy instead.

Optional shortcuts open Videm’s online background remover, image upscaler, batch compressor and image-to-video tools in a separate tab. The extension never sends your selected image to these services.

## Privacy practices

**Single purpose:** Inspect and optimize individual images locally in Chrome, including resizing, conversion and compression.

| Permission | Justification |
| --- | --- |
| `contextMenus` | Add image-only right-click commands to open the local workbench or an explicitly chosen online tool. |
| `storage` | Remember only the numeric quality setting in local extension storage. |

**Remote code:** No. All scripts are included in the extension package.

**Data usage:** No personal data collected, sold or transferred to the developer. No accounts, analytics, tracking or image uploads. Image bytes and inspection results are processed in memory. When the user selects a web image for inspection, the workbench may fetch that image from its existing address without credentials or a referrer. Optional online links open a fixed destination with `ref=chrome-ext`; no image or source URL is attached. Those websites operate under their own privacy policy.

**Homepage:** https://videm.ai/?ref=chrome-ext

**Privacy policy:** https://videm.ai/privacy-policy

**Support:** https://videm.ai/contact

## Owner upload checklist

Confirm your developer account, publisher details and contact email. In the Developer Dashboard create a new item and upload `dist/videm-image-toolkit-v1.0.0.zip`. Paste the listing fields, add the 128px icon from `icons/` and both screenshots and small promotional tile from `store-assets/`. Complete privacy certifications and distribution settings; confirm the published privacy policy covers these extension practices. Review the preview before submitting for review.
