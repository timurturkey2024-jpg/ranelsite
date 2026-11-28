// Лёгкий параллакс мелких «мелковых» чёрточек при движении мыши
(() => {
  const hero = document.getElementById('top');
  const bits = hero.querySelectorAll('.chalk');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!reduce && matchMedia('(hover: hover)').matches) {
    hero.addEventListener('mousemove', (e) => {
      const r = hero.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width - 0.5;
      const y = (e.clientY - r.top) / r.height - 0.5;
      bits.forEach((el) => {
        const d = +el.dataset.depth || 10;
        el.style.transform = `translate(${x * d}px, ${y * d}px)`;
      });
    });
  }
  const y = document.getElementById('year');
  if (y) y.textContent = new Date().getFullYear();
})();
