// Page language: PT-BR by default, EN only when chosen explicitly (saved in localStorage "lang").
// The texts live in i18n/pt-BR.js and i18n/en.js, loaded before this file.
// In the HTML: data-i18n="key" (text), data-i18n-html="key" (with markup) and
// data-i18n-attr="alt:key; aria-label:other" (attributes).
// ?lang=en or ?lang=pt in the address wins over the saved choice and is saved (the inline script in the head does the
// same before the first paint). Charts in figures/ have an English copy in figures/en/ with the same name.
(function () {
  const DICTIONARIES = window.I18N || {};
  const DEFAULT = 'pt-BR';
  const LOCALES = { 'pt-BR': 'pt-BR', en: 'en-US' };
  const root = document.documentElement;
  const listeners = [];

  function fromAddress() {
    try {
      const q = (new URLSearchParams(location.search).get('lang') || '').toLowerCase();
      return q === 'en' ? 'en' : q === 'pt' || q === 'pt-br' ? 'pt-BR' : null;
    } catch (e) {
      return null;
    }
  }

  function readChoice() {
    const asked = fromAddress();
    if (asked) return asked;
    try {
      const v = localStorage.getItem('lang');
      return v in LOCALES ? v : DEFAULT;
    } catch (e) {
      return DEFAULT;
    }
  }

  // figures/x.png in Portuguese, figures/en/x.png in English
  function figurePath(src) {
    const name = src.replace(/^figures\/(en\/)?/, '');
    return lang === 'en' ? `figures/en/${name}` : `figures/${name}`;
  }

  let lang = readChoice();

  function t(key, vars) {
    const dict = DICTIONARIES[lang] || {};
    let text = key in dict ? dict[key] : (DICTIONARIES[DEFAULT] || {})[key];
    if (text === undefined) return key;
    if (vars) text = text.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? vars[k] : m));
    return text;
  }

  function apply(base) {
    const r = base || document;
    r.querySelectorAll('[data-i18n]').forEach((el) => { el.textContent = t(el.dataset.i18n); });
    r.querySelectorAll('[data-i18n-html]').forEach((el) => { el.innerHTML = t(el.dataset.i18nHtml); });
    r.querySelectorAll('[data-i18n-attr]').forEach((el) => {
      el.dataset.i18nAttr.split(';').forEach((pair) => {
        const [attr, key] = pair.split(':').map((s) => s.trim());
        if (attr && key) el.setAttribute(attr, t(key));
      });
    });
    r.querySelectorAll('img[src^="figures/"]').forEach((img) => {
      const src = figurePath(img.getAttribute('src'));
      if (src !== img.getAttribute('src')) img.setAttribute('src', src);
    });
    document.querySelectorAll('[data-lang]').forEach((b) => {
      b.setAttribute('aria-pressed', String(b.dataset.lang === lang));
    });
  }

  function setLang(next) {
    if (!(next in LOCALES) || next === lang) return;
    lang = next;
    try { localStorage.setItem('lang', next); } catch (e) { /* private mode: applies to this page only */ }
    root.lang = next;
    apply();
    listeners.forEach((fn) => fn(next));
  }

  const locale = () => LOCALES[lang];

  window.i18n = {
    t,
    apply,
    setLang,
    lang: () => lang,
    locale,
    onChange: (fn) => listeners.push(fn),
    number: (x, options) => new Intl.NumberFormat(locale(), options).format(x),
    date: (d, options) => new Intl.DateTimeFormat(locale(), options).format(d),
  };

  document.addEventListener('click', (e) => {
    const button = e.target.closest('[data-lang]');
    if (button) setLang(button.dataset.lang);
  });

  if (fromAddress()) {
    try { localStorage.setItem('lang', lang); } catch (e) { /* private mode */ }
  }
  root.lang = lang;
  apply();
  root.classList.remove('i18n-pending');
})();
