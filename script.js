const yearEl = document.getElementById('year');
if (yearEl) yearEl.textContent = new Date().getFullYear();

// ---------- Сердечко пишется от руки ----------
(() => {
  const svg = document.getElementById('heart');
  if (!svg) return;
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return; // сразу показываем целиком

  const NS = 'http://www.w3.org/2000/svg';
  const paths = [...svg.querySelectorAll('mask path')];
  const fx = svg.querySelector('.heart__fx');
  const pen = document.createElementNS(NS, 'circle');
  pen.setAttribute('r', '1.15');
  pen.style.opacity = '0';
  fx.appendChild(pen);

  // три росчерка: диагональ → левая доля и правая кромка → правая доля с хвостиком
  // [длительность мс, пауза после, плавность]
  const easeIO = (t) => (t < .5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2);
  const easeOut = (t) => 1 - (1 - t) ** 2.2;
  const strokes = [
    { ms: 700,  gap: 170, ease: easeOut },
    { ms: 1650, gap: 140, ease: easeIO },
    { ms: 1600, gap: 0,   ease: easeIO },
  ];
  const lens = paths.map((p) => p.getTotalLength());
  const specks = [];
  let raf = 0, token = 0;

  const hide = () => paths.forEach((p, i) => {
    p.style.strokeDasharray = lens[i];
    p.style.strokeDashoffset = lens[i];
  });

  function speck(x, y, now) {
    const c = document.createElementNS(NS, 'circle');
    const a = Math.random() * 6.28, r = 0.6 + Math.random() * 1.8;
    const cx = x + Math.cos(a) * r, cy = y + Math.sin(a) * r;
    c.setAttribute('cx', cx); c.setAttribute('cy', cy);
    c.setAttribute('r', (0.18 + Math.random() * 0.45).toFixed(2));
    fx.appendChild(c);
    specks.push({ c, born: now, life: 700 + Math.random() * 700, vy: 0.004 + Math.random() * 0.01, cy });
  }

  function play() {
    cancelAnimationFrame(raf);
    const my = ++token;
    running = true;
    specks.splice(0).forEach((s) => s.c.remove());
    svg.classList.add('is-wet');
    hide();
    pen.style.opacity = '0';

    // расписание
    let t0 = 0;
    const plan = strokes.map((s, i) => { const o = { ...s, i, start: t0 }; t0 += s.ms + s.gap; return o; });
    const total = t0;
    const begin = performance.now();
    let lastSpeck = 0;

    function frame(now) {
      if (my !== token) return;
      const t = now - begin;
      let penOn = false;
      for (const s of plan) {
        const k = Math.min(Math.max((t - s.start) / s.ms, 0), 1);
        paths[s.i].style.strokeDashoffset = lens[s.i] * (1 - s.ease(k));
        if (k > 0 && k < 1) {
          penOn = true;
          const pt = paths[s.i].getPointAtLength(lens[s.i] * s.ease(k));
          const x = pt.x + (Math.random() - .5) * .35, y = pt.y + (Math.random() - .5) * .35; // дрожь руки
          pen.setAttribute('cx', x); pen.setAttribute('cy', y);
          if (now - lastSpeck > 55) { speck(pt.x, pt.y, now); lastSpeck = now; }
        }
      }
      pen.style.opacity = penOn ? '.9' : '0';
      for (let i = specks.length - 1; i >= 0; i--) {
        const s = specks[i], age = (now - s.born) / s.life;
        if (age >= 1) { s.c.remove(); specks.splice(i, 1); continue; }
        s.cy += s.vy * 16;
        s.c.setAttribute('cy', s.cy);
        s.c.style.opacity = ((1 - age) * .55).toFixed(2);
      }
      if (t < total + 100 || specks.length) raf = requestAnimationFrame(frame);
      if (t >= total) { svg.classList.remove('is-wet'); running = false; } // чернила высыхают
    }
    raf = requestAnimationFrame(frame);
  }

  hide();

  // Первый запуск — один раз, когда сердечко реально на экране (и поляроид уже появился).
  // Если пользователь успел прокрутить вниз — ждём, пока вернётся. Повторов при скролле нет.
  let started = false, running = false;
  const start = () => {
    if (started) return;
    started = true;
    setTimeout(() => play(), Math.max(0, 1300 - performance.now()));
  };
  new IntersectionObserver(([e], io) => {
    if (e.isIntersecting) { start(); io.disconnect(); }
  }, { threshold: 0.6 }).observe(svg);

  // Повтор — только по клику/тапу на поляроид, и не раньше чем закончится текущее рисование
  const polaroid = document.querySelector('.polaroid');
  if (polaroid) {
    polaroid.addEventListener('click', () => { if (started && !running) play(); });
  }
})();

// ---------- Мобильное меню ----------
(() => {
  const btn = document.getElementById('menuBtn'), menu = document.getElementById('menu');
  if (!btn || !menu) return;
  const label = btn.querySelector('.menu-btn__label');
  const set = (open) => {
    document.documentElement.classList.toggle('menu-open', open);
    btn.setAttribute('aria-expanded', open);
    menu.setAttribute('aria-hidden', !open);
    menu.inert = !open;
    label.textContent = open ? label.dataset.close : label.dataset.open;
  };
  btn.addEventListener('click', () => set(!document.documentElement.classList.contains('menu-open')));
  menu.addEventListener('click', (e) => { if (e.target.closest('a')) set(false); });
  addEventListener('keydown', (e) => { if (e.key === 'Escape') set(false); });
  // повернули телефон / расширили окно — закрываем
  matchMedia('(max-aspect-ratio: 1/1)').addEventListener('change', () => set(false));
})();

// ---------- Кадры на бечёвке: один ряд, листается; нить провисает между кадрами ----------
(() => {
  const hang = document.getElementById('hang');
  if (!hang) return;
  const sc = hang.querySelector('.hang__scroller'), track = hang.querySelector('.hang__track');
  const svg = hang.querySelector('.hang__string');
  const items = [...hang.querySelectorAll('.hang__item')];
  const prev = hang.querySelector('.hang__nav--prev'), next = hang.querySelector('.hang__nav--next');

  function layout() {
    const W = track.scrollWidth, H = track.offsetHeight;
    const y0 = 30 + 4;                          // линия крепления (верх кадров)
    const s = Math.max(16, Math.min(30, items[0].offsetWidth * 0.14));  // провис между кадрами
    const pts = items.map((it) => it.offsetLeft + it.offsetWidth / 2);
    let d = `M0 ${y0 - 10} Q ${pts[0] / 2} ${y0 + s * .6} ${pts[0]} ${y0}`;
    for (let k = 1; k < pts.length; k++) d += ` Q ${(pts[k - 1] + pts[k]) / 2} ${y0 + 2 * s} ${pts[k]} ${y0}`;
    d += ` Q ${(pts[pts.length - 1] + W) / 2} ${y0 + s * .6} ${W} ${y0 - 10}`;
    svg.setAttribute('width', W); svg.setAttribute('height', H);
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
    svg.innerHTML = ['rope-shadow', 'rope', 'rope-twist', 'rope-hi'].map((c) => `<path class="${c}" d="${d}"/>`).join('');
    nav();
  }
  function nav() {
    if (!prev) return;
    prev.disabled = sc.scrollLeft < 8;
    next.disabled = sc.scrollLeft > sc.scrollWidth - sc.clientWidth - 8;
  }
  const step = () => Math.max(items[0].offsetWidth * 1.5, sc.clientWidth * 0.6);
  prev?.addEventListener('click', () => sc.scrollBy({ left: -step(), behavior: 'smooth' }));
  next?.addEventListener('click', () => sc.scrollBy({ left: step(), behavior: 'smooth' }));
  sc.addEventListener('scroll', nav, { passive: true });

  // перетаскивание мышью (на тач-экранах работает обычный свайп)
  let down = false, x0 = 0, s0 = 0;
  sc.addEventListener('pointerdown', (e) => {
    if (e.pointerType !== 'mouse') return;
    down = true; x0 = e.clientX; s0 = sc.scrollLeft; sc.setPointerCapture(e.pointerId);
  });
  sc.addEventListener('pointermove', (e) => {
    if (!down) return;
    if (Math.abs(e.clientX - x0) > 3) sc.classList.add('drag');
    sc.scrollLeft = s0 - (e.clientX - x0);
  });
  const up = () => { down = false; sc.classList.remove('drag'); };
  sc.addEventListener('pointerup', up); sc.addEventListener('pointercancel', up);

  // старт с середины ленты: по центру экрана — средний кадр, по бокам выглядывают соседние
  let centered = false;
  function centerMiddle() {
    if (centered || !sc.clientWidth) return;
    const mid = items[Math.floor((items.length - 1) / 2)];
    const r = mid.getBoundingClientRect(), s = sc.getBoundingClientRect();
    const prevSnap = sc.style.scrollSnapType; sc.style.scrollSnapType = 'none';
    sc.scrollLeft += (r.left + r.width / 2) - (s.left + s.width / 2);
    sc.style.scrollSnapType = prevSnap;
    if (sc.scrollLeft > 0) centered = true;
    nav();
  }
  layout(); centerMiddle();
  addEventListener('load', () => { layout(); centerMiddle(); });
  new ResizeObserver(() => { layout(); centerMiddle(); }).observe(sc);
  new IntersectionObserver(([e], io) => {
    if (e.isIntersecting) { hang.classList.add('in'); io.disconnect(); }
  }, { threshold: 0.25 }).observe(hang);
})();

// ---------- Ленты (треки, концерты): стрелки и перетаскивание мышью ----------
document.querySelectorAll('.rail').forEach((rail) => {
  const tr = rail.querySelector('.rail__track');
  const prev = rail.querySelector('.rail__nav--prev'), next = rail.querySelector('.rail__nav--next');
  const upd = () => {
    if (!prev) return;
    const max = tr.scrollWidth - tr.clientWidth;
    prev.disabled = tr.scrollLeft < 8; next.disabled = tr.scrollLeft > max - 8;
  };
  const step = () => (tr.firstElementChild?.offsetWidth || 260) + 20;
  prev?.addEventListener('click', () => tr.scrollBy({ left: -step(), behavior: 'smooth' }));
  next?.addEventListener('click', () => tr.scrollBy({ left: step(), behavior: 'smooth' }));
  tr.addEventListener('scroll', upd, { passive: true });
  new ResizeObserver(upd).observe(tr);
  let down = false, moved = false, x0 = 0, s0 = 0;
  tr.addEventListener('pointerdown', (e) => {
    if (e.pointerType !== 'mouse' || e.target.closest('a,button')) return;
    down = true; moved = false; x0 = e.clientX; s0 = tr.scrollLeft;
  });
  addEventListener('pointermove', (e) => {
    if (!down) return;
    if (Math.abs(e.clientX - x0) > 4) { moved = true; tr.classList.add('drag'); }
    if (moved) tr.scrollLeft = s0 - (e.clientX - x0);
  });
  addEventListener('pointerup', () => { if (down) { down = false; tr.classList.remove('drag'); } });
  tr.querySelectorAll('img').forEach((i) => i.setAttribute('draggable', 'false'));
  upd();
});

// ПК: если карточек больше 3 — показываем первый ряд и кнопку «Показать все»
document.querySelectorAll('.rail').forEach((rail) => {
  const n = rail.querySelectorAll('.rail__track > li').length, btn = rail.querySelector('.rail__more');
  if (!btn || n <= 3) return;
  rail.classList.add('many'); btn.hidden = false;
  btn.textContent = `Показать все · ${n}`;
  btn.addEventListener('click', () => {
    const open = rail.classList.toggle('open');
    btn.textContent = open ? 'Свернуть' : `Показать все · ${n}`;
    if (!open) rail.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  });
});
