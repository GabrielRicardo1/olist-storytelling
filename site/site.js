// ampliar gráficos ao clicar
const ampliada = document.querySelector('.ampliada');
const imgAmpliada = ampliada.querySelector('img');

document.querySelectorAll('figure img').forEach(img => {
  img.addEventListener('click', () => {
    imgAmpliada.src = img.src;
    imgAmpliada.alt = img.alt;
    ampliada.classList.toggle('escura', !!img.closest('.mercado'));
    ampliada.classList.add('aberta');
  });
});
ampliada.addEventListener('click', () => ampliada.classList.remove('aberta'));

// apresentação: setas, botões e miniaturas
const TOTAL = 24;
let atual = 1;
const slide = document.getElementById('slide');
const contador = document.getElementById('contador');
const miniaturas = document.getElementById('miniaturas');

const t = window.i18n.t;
const caminho = n => `apresentacao/slides/slide-${String(n).padStart(2, '0')}.png`;

for (let n = 1; n <= TOTAL; n++) {
  const m = document.createElement('img');
  m.src = caminho(n);
  m.alt = t('slides.miniatura', { n });
  m.loading = 'lazy';
  m.addEventListener('click', () => mostrar(n));
  miniaturas.appendChild(m);
}

function mostrar(n) {
  atual = Math.min(Math.max(n, 1), TOTAL);
  slide.src = caminho(atual);
  slide.alt = t('slides.atual', { n: atual, total: TOTAL });
  contador.textContent = `${atual} / ${TOTAL}`;
  miniaturas.querySelectorAll('img').forEach((m, i) => m.classList.toggle('ativa', i + 1 === atual));
}

document.getElementById('anterior').addEventListener('click', () => mostrar(atual - 1));
document.getElementById('proximo').addEventListener('click', () => mostrar(atual + 1));
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') ampliada.classList.remove('aberta');
  const noSlide = document.getElementById('apresentacao').getBoundingClientRect();
  if (noSlide.top > window.innerHeight || noSlide.bottom < 0) return;
  if (e.key === 'ArrowRight') mostrar(atual + 1);
  if (e.key === 'ArrowLeft') mostrar(atual - 1);
});
mostrar(1);
window.i18n.aoMudar(() => {
  miniaturas.querySelectorAll('img').forEach((m, i) => { m.alt = t('slides.miniatura', { n: i + 1 }); });
  mostrar(atual);
});

// destaca no menu a seção visível
const itens = [...document.querySelectorAll('.menu a.item')];
const secoes = itens.map(a => document.querySelector(a.getAttribute('href')));
const observador = new IntersectionObserver(entradas => {
  entradas.forEach(e => {
    if (e.isIntersecting) {
      itens.forEach(a => a.classList.toggle('ativo', a.getAttribute('href') === `#${e.target.id}`));
    }
  });
}, { rootMargin: '-40% 0px -55% 0px' });
secoes.forEach(s => s && observador.observe(s));
