// i18n checks for the site: node --test site/*.test.mjs
// Key parity, empty values, keys used in the HTML and JS, visible text without a key and matching numbers in both languages.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const CONFIG = {
  // paths relative to this folder
  dictionaries: ['i18n/pt-BR.js', 'i18n/en.js'],
  pages: ['../index.html'],
  scripts: ['site.js'],
  dynamicKeys: [],
  // texts that are not translated: language names in the switch and the GR monogram (aria-hidden, the link has a translated label)
  allowed: ['PT-BR', 'EN', 'Português (Brasil)', 'English', 'G', 'R'],
  // keys where English writes times or dates differently (22h -> 10 p.m., 26/10/2026 -> October 26, 2026)
  differentNumbers: ['vendas.achado.5', 'satisfacao.achado.4', 'renda-variavel.achado.3'],
};

// ---- minimal HTML reader, no dependencies
// texts and the raw markup of each element (to compare with data-i18n-html).
const VOID = new Set(['area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr']);
const ENTITIES = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: '\u00a0', '#39': "'" };

const decode = (s) => s.replace(/&(#\d+|#x[0-9a-f]+|[a-z]+);/gi, (m, e) => {
  if (e[0] === '#') return String.fromCodePoint(e[1] === 'x' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10));
  return ENTITIES[e] ?? m;
});
const normalize = (s) => s.replace(/\s+/g, ' ').trim();

function readAttributes(source) {
  const attrs = {};
  for (const m of source.matchAll(/([^\s=\/>]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/g)) {
    attrs[m[1].toLowerCase()] = decode(m[2] ?? m[3] ?? m[4] ?? '');
  }
  return attrs;
}

function parse(html) {
  const root = { tag: '#root', attrs: {}, children: [], parent: null };
  const scripts = [];
  let current = root;
  const re = /<!--[\s\S]*?-->|<!DOCTYPE[^>]*>|<(script|style)\b([^>]*)>([\s\S]*?)<\/\1\s*>|<\/([a-zA-Z][a-zA-Z0-9-]*)\s*>|<([a-zA-Z][a-zA-Z0-9-]*)((?:\s+[^\s=>\/]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+))?)*)\s*(\/?)>|([^<]+)|(<)/gi;
  let m;
  while ((m = re.exec(html))) {
    if (m[1]) {
      const el = { tag: m[1].toLowerCase(), attrs: readAttributes(m[2]), children: [], parent: current, raw: m[3] };
      current.children.push(el);
      if (el.tag === 'script') scripts.push(el);
    } else if (m[4]) {
      const tag = m[4].toLowerCase();
      let n = current;
      while (n && n.tag !== tag) n = n.parent;
      if (n) { n.end = m.index; n.raw = html.slice(n.start, n.end); current = n.parent; }
    } else if (m[5]) {
      const el = { tag: m[5].toLowerCase(), attrs: readAttributes(m[6]), children: [], parent: current, start: re.lastIndex };
      current.children.push(el);
      if (!VOID.has(el.tag) && !m[7]) current = el;
    } else if (m[8] || m[9]) {
      current.children.push({ text: decode(m[8] || m[9]), parent: current });
    }
  }
  return { root, scripts };
}

function* walk(node) {
  for (const c of node.children || []) { yield c; if (c.children) yield* walk(c); }
}

const textOf = (el) => normalize([...walk(el)].filter((n) => 'text' in n).map((n) => n.text).join(''));

// "alt:key; aria-label:other" -> [["alt","key"], ["aria-label","other"]]
const attrPairs = (v) => v.split(';').map((p) => p.trim()).filter(Boolean).map((p) => p.split(':').map((x) => x.trim()));

// Numbers in a text, with each language's thousands and decimal separators and "mil"/"milhões" multiplied out.
function numbers(text, lang) {
  const scale = { mil: 1e3, thousand: 1e3, 'milhão': 1e6, 'milhões': 1e6, million: 1e6, 'bilhão': 1e9, 'bilhões': 1e9, billion: 1e9 };
  const re = lang === 'en'
    ? /(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(?:\s+(thousand|million|billion)\b)?/g
    : /(\d{1,3}(?:\.\d{3})+(?!\d)|\d+)([,.]\d+)?(?:\s+(mil|milhão|milhões|bilhão|bilhões)(?![a-zà-ú]))?/gi;
  const out = [];
  // without tags (links with numbers in the URL), and with a version like "4.0" read as a decimal in both languages
  for (const m of text.replace(/<[^>]+>/g, ' ').matchAll(re)) {
    const integer = m[1].replace(lang === 'en' ? /,/g : /\./g, '');
    const dec = m[2] ? '.' + m[2].slice(1) : '';
    let v = parseFloat(integer + dec);
    if (m[3]) v *= scale[m[3].toLowerCase()];
    out.push(Math.round(v * 1e6) / 1e6);
  }
  return out.sort((a, b) => a - b);
}

// ---- tests
const here = path.dirname(fileURLToPath(import.meta.url));
const read = (rel) => fs.readFileSync(path.join(here, rel), 'utf8');

function loadDictionaries() {
  const win = {};
  for (const rel of CONFIG.dictionaries) vm.runInNewContext(read(rel), { window: win }, { filename: rel });
  return win.I18N;
}

const DICT = loadDictionaries();
const PT = DICT['pt-BR'];
const EN = DICT.en;
const pages = CONFIG.pages.map((rel) => ({ rel, ...parse(read(rel)) }));

function htmlKeys() {
  const uses = [];
  for (const { rel, root: r } of pages) {
    for (const el of walk(r)) {
      if (!el.attrs) continue;
      if (el.attrs['data-i18n']) uses.push({ rel, key: el.attrs['data-i18n'], value: textOf(el) });
      if (el.attrs['data-i18n-html']) uses.push({ rel, key: el.attrs['data-i18n-html'], value: normalize(el.raw) });
      if (el.attrs['data-i18n-attr']) {
        for (const [a, key] of attrPairs(el.attrs['data-i18n-attr'])) uses.push({ rel, key, value: el.attrs[a] ?? '' });
      }
    }
  }
  return uses;
}

function jsKeys() {
  const sources = [...CONFIG.scripts.map(read), ...pages.flatMap((p) => p.scripts.map((s) => s.raw))];
  const keys = new Set();
  for (const f of sources) for (const m of f.matchAll(/\bt\(\s*(['"`])([^'"`$]+)\1/g)) keys.add(m[2]);
  return keys;
}

test('both dictionaries have the same keys', () => {
  const pt = Object.keys(PT), en = Object.keys(EN);
  assert.deepEqual(pt.filter((k) => !(k in EN)), [], 'missing in en');
  assert.deepEqual(en.filter((k) => !(k in PT)), [], 'missing in pt-BR');
});

test('no empty values', () => {
  for (const [name, d] of Object.entries(DICT)) {
    for (const [k, v] of Object.entries(d)) assert.ok(typeof v === 'string' && v.trim(), `${name}: ${k} is empty`);
  }
});

test('{x} variables match in both languages', () => {
  const vars = (s) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort().join(',');
  for (const k of Object.keys(PT)) assert.equal(vars(EN[k] ?? ''), vars(PT[k]), k);
});

test('every key used in the HTML exists in both dictionaries and the HTML matches pt-BR', () => {
  for (const { rel, key, value } of htmlKeys()) {
    assert.ok(key in PT, `${rel}: ${key} is not in pt-BR`);
    assert.ok(key in EN, `${rel}: ${key} is not in en`);
    assert.equal(normalize(value), PT[key], `${rel}: HTML text differs from pt-BR in ${key}`);
  }
});

test('every key used in the JS exists in both dictionaries', () => {
  for (const key of jsKeys()) {
    assert.ok(key in PT && key in EN, `${key} is used in the JS and missing from a dictionary`);
  }
});

test('no unused keys in the dictionaries', () => {
  const used = new Set([...htmlKeys().map((u) => u.key), ...jsKeys()]);
  const unused = Object.keys(PT).filter((k) => !used.has(k) && !CONFIG.dynamicKeys.some((p) => k.startsWith(p)));
  assert.deepEqual(unused, []);
});

test('no visible HTML text outside the dictionaries', () => {
  const loose = [];
  const ignored = (s) => CONFIG.allowed.includes(s) || /^[\d\s.,:;%/×x+\-–()|]*$/.test(s);
  for (const { rel, root: r } of pages) {
    for (const node of walk(r)) {
      if ('text' in node) {
        const s = normalize(node.text);
        if (!s || ignored(s)) continue;
        let p = node.parent, covered = false;
        while (p) {
          if (['script', 'style'].includes(p.tag)) { covered = true; break; }
          if (p.attrs && (p.attrs['data-i18n'] || p.attrs['data-i18n-html'] || 'data-i18n-js' in p.attrs)) { covered = true; break; }
          p = p.parent;
        }
        if (!covered) loose.push(`${rel}: "${s}"`);
      } else if (node.attrs) {
        const translated = new Set(node.attrs['data-i18n-attr'] ? attrPairs(node.attrs['data-i18n-attr']).map(([a]) => a) : []);
        for (const a of ['alt', 'title', 'aria-label', 'placeholder']) {
          const v = node.attrs[a];
          if (v && !translated.has(a) && !('data-i18n-js' in node.attrs) && !ignored(v) && !CONFIG.allowed.includes(v)) loose.push(`${rel}: ${a}="${v}"`);
        }
        if (node.tag === 'meta' && node.attrs.name === 'description' && !translated.has('content')) loose.push(`${rel}: meta description`);
      }
    }
  }
  assert.deepEqual(loose, []);
});

test('numbers in the pt-BR text appear unchanged in en', () => {
  for (const k of Object.keys(PT)) {
    if (CONFIG.differentNumbers.includes(k)) continue;
    assert.deepEqual(numbers(EN[k] ?? '', 'en'), numbers(PT[k], 'pt-BR'), `different numbers in ${k}`);
  }
});

test('English texts without dashes or emoji', () => {
  for (const [k, v] of Object.entries(EN)) {
    assert.ok(!/[\u2013\u2014]/.test(v), `dash in ${k}`);
    assert.ok(!/\p{Extended_Pictographic}/u.test(v), `emoji in ${k}`);
  }
});

test('every chart in the page has an English copy in figures/en/', () => {
  const lacking = [];
  for (const { rel, root: r } of pages) {
    for (const el of walk(r)) {
      const src = el.attrs && el.tag === 'img' ? el.attrs.src : '';
      if (src && src.startsWith('figures/') && !fs.existsSync(path.join(here, '..', 'figures', 'en', src.slice(8)))) {
        lacking.push(`${rel}: ${src}`);
      }
    }
  }
  assert.deepEqual(lacking, []);
});
