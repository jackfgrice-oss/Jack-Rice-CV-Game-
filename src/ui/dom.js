// Tiny DOM helper. Text always goes in via textContent, never innerHTML.

export function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k === 'class') node.className = v;
    else if (k === 'text') node.textContent = v;
    else if (k.startsWith('on') && typeof v === 'function') node.addEventListener(k.slice(2).toLowerCase(), v);
    else node.setAttribute(k, v === true ? '' : String(v));
  }
  for (const child of children.flat(Infinity)) {
    if (child === undefined || child === null || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}

export const uiRoot = () => document.getElementById('ui');

let counter = 0;
export const uid = (prefix = 'id') => `${prefix}-${++counter}`;

// Removes a node when its Phaser scene shuts down (scene change, Skip to CV).
export function mountForScene(scene, node) {
  uiRoot().append(node);
  scene.events.once('shutdown', () => node.remove());
  return node;
}
