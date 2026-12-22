import { mount } from './shared/editor.js';

const editor = mount();
const src = new URL(location.href).searchParams.get('src');
if (src) {
  history.replaceState(null, '', location.pathname);
  editor.openSource(src);
}
