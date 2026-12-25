// zoom charts on click
const zoomed = document.querySelector('.ampliada');
const zoomedImg = zoomed.querySelector('img');

document.querySelectorAll('figure img').forEach(img => {
  img.addEventListener('click', () => {
    zoomedImg.src = img.src;
    zoomedImg.alt = img.alt;
    zoomed.classList.toggle('escura', !!img.closest('.mercado'));
    zoomed.classList.add('aberta');
  });
});
zoomed.addEventListener('click', () => zoomed.classList.remove('aberta'));

// deck: arrow keys, buttons and thumbnails
const TOTAL = 24;
let current = 1;
const slide = document.getElementById('slide');
const counter = document.getElementById('contador');
const thumbnails = document.getElementById('miniaturas');

const t = window.i18n.t;
const slidePath = n => `presentation/slides/slide-${String(n).padStart(2, '0')}.png`;

for (let n = 1; n <= TOTAL; n++) {
  const m = document.createElement('img');
  m.src = slidePath(n);
  m.alt = t('slides.miniatura', { n });
  m.loading = 'lazy';
  m.addEventListener('click', () => show(n));
  thumbnails.appendChild(m);
}

function show(n) {
  current = Math.min(Math.max(n, 1), TOTAL);
  slide.src = slidePath(current);
  slide.alt = t('slides.atual', { n: current, total: TOTAL });
  counter.textContent = `${current} / ${TOTAL}`;
  thumbnails.querySelectorAll('img').forEach((m, i) => m.classList.toggle('ativa', i + 1 === current));
}

document.getElementById('anterior').addEventListener('click', () => show(current - 1));
document.getElementById('proximo').addEventListener('click', () => show(current + 1));
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') zoomed.classList.remove('aberta');
  const deck = document.getElementById('apresentacao').getBoundingClientRect();
  if (deck.top > window.innerHeight || deck.bottom < 0) return;
  if (e.key === 'ArrowRight') show(current + 1);
  if (e.key === 'ArrowLeft') show(current - 1);
});
show(1);
window.i18n.onChange(() => {
  thumbnails.querySelectorAll('img').forEach((m, i) => { m.alt = t('slides.miniatura', { n: i + 1 }); });
  show(current);
});

// highlight the visible section in the menu
const items = [...document.querySelectorAll('.menu a.item')];
const sections = items.map(a => document.querySelector(a.getAttribute('href')));
const observer = new IntersectionObserver(entries => {
  entries.forEach(e => {
    if (e.isIntersecting) {
      items.forEach(a => a.classList.toggle('ativo', a.getAttribute('href') === `#${e.target.id}`));
    }
  });
}, { rootMargin: '-40% 0px -55% 0px' });
sections.forEach(s => s && observer.observe(s));

// menu on small screens: fade the right edge while there are more items to scroll to
const bar = document.querySelector('.menu .conteudo');
const updateHint = () => bar.classList.toggle('mais', bar.scrollLeft + bar.clientWidth < bar.scrollWidth - 4);
bar.addEventListener('scroll', updateHint, { passive: true });
window.addEventListener('resize', updateHint);
window.i18n.onChange(updateHint);
updateHint();
