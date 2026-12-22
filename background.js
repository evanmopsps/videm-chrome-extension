import { tools, toolUrl } from './shared/tools.js';

chrome.runtime.onInstalled.addListener(async () => {
  await chrome.contextMenus.removeAll();
  chrome.contextMenus.create({ id: 'videm', title: 'Videm Image Toolkit', contexts: ['image'] });
  const child = (id, title) => chrome.contextMenus.create({ id, title, parentId: 'videm', contexts: ['image'] });
  child('inspect', 'Inspect & Compress Image Locally');
  for (const [slug, , title] of tools) if (title) child(slug, title);
});

chrome.contextMenus.onClicked.addListener(({ menuItemId, srcUrl }) => {
  if (menuItemId === 'inspect') {
    const url = new URL(chrome.runtime.getURL('workbench.html'));
    if (srcUrl) url.searchParams.set('src', srcUrl);
    chrome.tabs.create({ url: url.href });
  } else if (tools.some(([slug, , title]) => title && slug === menuItemId)) {
    chrome.tabs.create({ url: toolUrl(menuItemId) });
  }
});
