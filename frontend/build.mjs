import { readFileSync, writeFileSync } from 'node:fs';
import { build } from 'esbuild';
import postcss from 'postcss';

const target = new URL('../src/gradio_ashlar/_mina/', import.meta.url);
const source = readFileSync(new URL(import.meta.resolve('@eacsu/mina-ui/styles.css')), 'utf8');
const upstream = postcss.parse(source);
const scope = '.gradio-container';
const darkScope = '.dark .gradio-container, .gradio-container.dark';
const aliases = {
  '.mi-button': 'button:is(.primary, .secondary)',
  '.mi-primary': 'button.primary',
  '.mi-button:hover:enabled': 'button:is(.primary, .secondary):hover:enabled',
  '.mi-primary:hover:enabled': 'button.primary:hover:enabled',
  '.mi-input': ":is(.show_textbox_border .input-container > textarea[data-testid='textbox'], label > input[type='number'], .show_textbox_border .input-container > input:is([type='text'], [type='password'], [type='email']))",
  '.mi-checkbox': ":is(input[type='checkbox'], .checkbox-label input[type='checkbox'])",
  '.mi-slider': "input[type='range'][data-testid='range-input']",
  '.mi-tab-list button': '[role=tablist] button[role=tab]',
  ".mi-tab-list button[data-state='active']": '[role=tablist] button[aria-selected=true]',
  '.mina-ui :where(:focus-visible)': ':is(button, a, input, textarea, select, [tabindex]):focus-visible',
  '.mina-ui ::selection': '::selection',
};

function selectorAlias(selector) {
  for (const [from, to] of Object.entries(aliases).sort(([a], [b]) => b.length - a.length)) {
    if (selector === from || (selector.startsWith(from + ':') && !selector.replace(/\([^()]*\)/g, '').includes(' '))) {
      return scope + ' ' + to + selector.slice(from.length);
    }
  }
}

const native = upstream.clone();
native.walkRules(rule => {
  const theme = {
    '.mina-ui': scope,
    ".mina-ui[data-theme='vallum']": scope,
    ".mina-ui[data-theme='abyssus']": darkScope,
  }[rule.selector];
  if (theme) {
    rule.selector = theme;
    rule.nodes.filter(node => node.type !== 'decl' || !node.prop.startsWith('--mi-'))
      .forEach(node => node.remove());
  } else {
    rule.selectors = rule.selectors.map(selectorAlias).filter(Boolean);
  }
  if (!rule.selector || !rule.nodes.length) rule.remove();
});
// Gradio also sets the mark color on the checkbox pseudo-element.
const checkboxMark = selectorAlias('.mi-checkbox:checked::before');
native.walkRules(rule => {
  if (rule.selector === checkboxMark) {
    rule.append({ prop: 'border-color', value: 'var(--mi-bg-primary)', important: true });
  }
});
native.walkDecls('--mi-slider-progress', decl => { decl.value = 'var(--range_progress, 0%)'; });
native.walkAtRules(rule => { if (!rule.nodes?.length) rule.remove(); });
writeFileSync(new URL('native.css', target), native.toString());

function tokens(theme) {
  const values = {};
  for (const selector of ['.mina-ui', ".mina-ui[data-theme='" + theme + "']"]) {
    upstream.walkRules(rule => {
      if (rule.selector !== selector) return;
      rule.walkDecls(/^--mi-/, decl => { values[decl.prop] = decl.value; });
    });
  }
  function resolve(name) {
    if (!(name in values)) throw new Error('Missing Mina token ' + name);
    return values[name].replace(/var\((--[\w-]+)\)/g, (_, reference) => resolve(reference));
  }
  const light = theme === 'vallum';
  const roles = {
    bg: 'bg-primary', surface: 'surface', subtle: 'surface-subtle', selected: 'selected',
    hover: 'hover', line: 'border', strong: 'border-strong', ink: 'text-primary',
    muted: 'text-secondary', accent: light ? 'accent-strong' : 'accent', focus: 'focus',
    action: 'primary-fill', on_action: 'primary-ink', signal: light ? 'av-rampart-shade' : 'accent',
    ok: 'av-success', warn: 'av-warning', error: 'av-danger',
  };
  return Object.fromEntries(Object.entries(roles).map(([role, token]) => [
    role, resolve('--mi-' + token).toUpperCase(),
  ]));
}
writeFileSync(new URL('tokens.json', target), JSON.stringify({
  vallum: tokens('vallum'), abyssus: tokens('abyssus'),
}, null, 2) + '\n');

upstream.walkRules(rule => {
  rule.selectors = rule.selectors.map(selector => 'ashlar-mina-header ' + selector);
});
writeFileSync(new URL('gallery.css', target), upstream.toString());

const bundle = await build({
  entryPoints: [new URL('gallery.jsx', import.meta.url).pathname],
  outfile: new URL('gallery.js', target).pathname,
  bundle: true,
  write: false,
  format: 'iife',
  minify: true,
  legalComments: 'inline',
});
writeFileSync(new URL('gallery.js', target), bundle.outputFiles[0].text.replace(/[ \t]+$/gm, ''));
