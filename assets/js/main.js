// Portfolio — progressive enhancement only.
// The page is complete without JavaScript; this adds the theme switch, mobile menu,
// project filters, a search menu (Ctrl/⌘+K or "/"), scroll reveals and copy-email.

const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
const prefersDark = window.matchMedia('(prefers-color-scheme: dark)');
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
const root = document.documentElement;

/* ---------------------------------------------------------------------------
   Light / dark theme. With nothing saved, follow the system setting.
--------------------------------------------------------------------------- */
function initTheme() {
  const btn = $('[data-theme-toggle]');
  if (!btn) return;
  const isDark = () => (root.dataset.theme ? root.dataset.theme === 'dark' : prefersDark.matches);
  const sync = () => {
    const dark = isDark();
    btn.setAttribute('aria-pressed', String(dark));
    btn.title = dark ? 'Switch to light theme' : 'Switch to dark theme';
    $$('meta[name="theme-color"]').forEach((m) => { m.content = dark ? '#15130f' : '#f4efe4'; });
  };
  btn.addEventListener('click', () => {
    const next = isDark() ? 'light' : 'dark';
    root.dataset.theme = next;
    try { localStorage.setItem('theme', next); } catch { /* private mode: choice lasts for this page only */ }
    sync();
  });
  prefersDark.addEventListener('change', sync);
  sync();
}

/* ---------------------------------------------------------------------------
   Header: mobile menu, scrolled state, current section
--------------------------------------------------------------------------- */
function initHeader() {
  const header = $('[data-header]');
  const toggle = $('[data-menu-toggle]');
  const nav = $('#site-nav');

  const setMenu = (open) => {
    toggle.setAttribute('aria-expanded', String(open));
    nav.classList.toggle('is-open', open);
  };
  toggle.addEventListener('click', () => setMenu(toggle.getAttribute('aria-expanded') !== 'true'));
  nav.addEventListener('click', (e) => { if (e.target.closest('a')) setMenu(false); });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') { setMenu(false); toggle.focus(); }
  });
  window.matchMedia('(min-width: 60.01em)').addEventListener('change', () => setMenu(false));

  const onScroll = () => header.classList.toggle('is-scrolled', window.scrollY > 8);
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });

  // Mark the section in view. Cleared when no nav section is in view (e.g. the hero).
  const links = $$('a[href^="#"]', nav);
  const sections = links.map((a) => $(a.getAttribute('href'))).filter(Boolean);
  if (!('IntersectionObserver' in window)) return;
  const visible = new Set();
  const update = () => {
    const current = sections.find((s) => visible.has(s));
    links.forEach((a) => {
      if (current && a.getAttribute('href') === `#${current.id}`) a.setAttribute('aria-current', 'true');
      else a.removeAttribute('aria-current');
    });
  };
  const io = new IntersectionObserver((entries) => {
    entries.forEach((entry) => (entry.isIntersecting ? visible.add(entry.target) : visible.delete(entry.target)));
    update();
  }, { rootMargin: '-45% 0px -50% 0px' });
  sections.forEach((s) => io.observe(s));
}

/* ---------------------------------------------------------------------------
   Project filters
--------------------------------------------------------------------------- */
function initFilters() {
  const buttons = $$('[data-filter]');
  if (!buttons.length) return;
  const cases = $$('.case[data-tags]');
  const ossRows = $$('.oss__item[data-tags]');
  const status = $('[data-filter-status]');
  const empty = $('[data-filter-empty]');
  const matches = (el, f) => f === 'all' || el.dataset.tags.split(' ').includes(f);

  buttons.forEach((btn) => btn.addEventListener('click', () => {
    const f = btn.dataset.filter;
    buttons.forEach((b) => b.setAttribute('aria-pressed', String(b === btn)));
    let shown = 0;
    cases.forEach((el) => {
      const ok = matches(el, f);
      el.hidden = !ok;
      if (ok) { shown += 1; el.classList.add('is-in'); }
    });
    let oss = 0;
    ossRows.forEach((el) => { el.hidden = !matches(el, f); if (!el.hidden) oss += 1; });
    empty.hidden = oss > 0;
    const label = btn.textContent.trim();
    status.textContent = `${shown} project${shown === 1 ? '' : 's'} and ${oss} contribution${oss === 1 ? '' : 's'} shown${f === 'all' ? '' : ` for ${label}`}.`;
  }));
}

/* ---------------------------------------------------------------------------
   Search menu (Ctrl/⌘+K or "/")
--------------------------------------------------------------------------- */
const COMMANDS = [
  ['Sections', 'Selected projects', '#work'],
  ['Sections', 'Open source', '#oss'],
  ['Sections', 'How I work', '#about'],
  ['Sections', 'Skills', '#stack'],
  ['Sections', 'Experience & leadership', '#path'],
  ['Sections', 'Writing', '#writing'],
  ['Sections', 'Contact', '#contact'],
  ['Projects', 'How far is help? (reach-map)', '#project-reachmap'],
  ['Projects', 'Tripwire', '#project-tripwire'],
  ['Projects', 'Stereo road anomaly detection', '#project-stereo'],
  ['Projects', 'Kisan Mitra', '#project-kisan'],
  ['Projects', 'CryptoPulse', '#project-cryptopulse'],
  ['Elsewhere', 'GitHub', 'https://github.com/MdIbuA'],
  ['Elsewhere', 'LinkedIn', 'https://www.linkedin.com/in/mohamedibrahimbinabdullah'],
  ['Elsewhere', 'AWS Builder Center', 'https://builder.aws.com/community/@abufawaz'],
  ['Elsewhere', 'YouTube channel', 'https://www.youtube.com/@MohamedIbrahimAbdullahIn'],
  ['Elsewhere', 'X', 'https://x.com/Ibu_dev'],
  ['Elsewhere', 'LeetCode', 'https://leetcode.com/u/Ibrahimalmuntasir'],
  ['Elsewhere', 'HackerRank', 'https://www.hackerrank.com/profile/ibrahimdev'],
  ['Elsewhere', 'Blog', 'https://ibrahimabdullah-dev.blogspot.com/'],
  ['Actions', 'Open resume (PDF)', 'assets/Mohamed-Ibrahim-Abdullah-Resume.pdf'],
  ['Actions', 'Email Ibu', 'mailto:ibrahimabdullah.dev@gmail.com'],
  ['Actions', 'Toggle light / dark theme', 'theme:toggle'],
];

function initCommandMenu() {
  const dialog = $('[data-cmd]');
  if (!dialog || typeof dialog.showModal !== 'function') {
    $$('[data-cmd-open]').forEach((b) => { b.hidden = true; });
    return;
  }
  const input = $('#cmd-input', dialog);
  const list = $('#cmd-list', dialog);
  let results = [];
  let active = 0;
  let opener = null;

  const isMac = /Mac|iPhone|iPad/.test(navigator.userAgentData?.platform || navigator.platform || navigator.userAgent);
  $$('[data-cmd-kbd]').forEach((k) => { k.textContent = isMac ? '⌘K' : 'Ctrl K'; });

  const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
  const render = () => {
    const q = input.value.trim().toLowerCase();
    results = COMMANDS.filter(([g, label]) => !q || `${g} ${label}`.toLowerCase().includes(q));
    active = Math.min(active, Math.max(results.length - 1, 0));
    if (!results.length) {
      list.innerHTML = '<li class="cmd__none" role="presentation">No matches. Try “projects” or “contact”.</li>';
      input.removeAttribute('aria-activedescendant');
      return;
    }
    let html = '';
    let group = '';
    results.forEach(([g, label, href], i) => {
      if (g !== group) {
        group = g;
        html += `<li class="cmd__group" role="presentation">${esc(g)}</li>`;
      }
      const hint = href.startsWith('http') || href.endsWith('.pdf') ? 'opens new tab' : href.startsWith('mailto') ? 'email' : '';
      html += `<li class="cmd__item" role="option" id="cmd-opt-${i}" data-i="${i}" aria-selected="${i === active}"><span>${esc(label)}</span><small>${hint}</small></li>`;
    });
    list.innerHTML = html;
    input.setAttribute('aria-activedescendant', `cmd-opt-${active}`);
    $(`#cmd-opt-${active}`, list)?.scrollIntoView({ block: 'nearest' });
  };

  const open = () => {
    opener = document.activeElement;
    input.value = '';
    active = 0;
    render();
    dialog.showModal();
    input.focus();
  };
  const close = () => dialog.close();

  const run = (i) => {
    const item = results[i];
    if (!item) return;
    const [, , href] = item;
    close();
    if (href === 'theme:toggle') {
      $('[data-theme-toggle]')?.click();
    } else if (href.startsWith('#')) {
      const target = $(href);
      history.pushState(null, '', href);
      target?.classList.add('is-in');
      target?.scrollIntoView({ behavior: reduceMotion.matches ? 'auto' : 'smooth' });
      target?.setAttribute('tabindex', '-1');
      target?.focus({ preventScroll: true });
    } else if (href.startsWith('mailto')) {
      window.location.href = href;
    } else if (href.endsWith('.pdf')) {
      window.open(href, '_blank', 'noopener');
    } else {
      window.open(href, '_blank', 'noopener');
    }
  };

  dialog.addEventListener('close', () => {
    if (opener && document.contains(opener) && document.activeElement === document.body) opener.focus();
  });
  dialog.addEventListener('click', (e) => { if (e.target === dialog) close(); });
  input.addEventListener('input', () => { active = 0; render(); });
  input.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      if (!results.length) return;
      active = (active + (e.key === 'ArrowDown' ? 1 : -1) + results.length) % results.length;
      render();
    } else if (e.key === 'Enter') {
      e.preventDefault();
      run(active);
    }
  });
  list.addEventListener('click', (e) => {
    const li = e.target.closest('[data-i]');
    if (li) run(Number(li.dataset.i));
  });

  $$('[data-cmd-open]').forEach((b) => b.addEventListener('click', open));
  document.addEventListener('keydown', (e) => {
    const el = document.activeElement;
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(el?.tagName) || el?.isContentEditable;
    if ((e.key === 'k' || e.key === 'K') && (e.metaKey || e.ctrlKey)) {
      e.preventDefault();
      dialog.open ? close() : open();
    } else if (e.key === '/' && !typing && !dialog.open && !e.metaKey && !e.ctrlKey && !e.altKey) {
      e.preventDefault();
      open();
    }
  });
}

/* ---------------------------------------------------------------------------
   Reveal on scroll. Content is only hidden once we know we can reveal it.
--------------------------------------------------------------------------- */
function initReveal() {
  if (!('IntersectionObserver' in window) || reduceMotion.matches) return;
  const els = $$('.case, .oss__item, .about__grid, .principles li, .skill-card, .timeline li, .post');
  const io = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add('is-in');
        io.unobserve(entry.target);
      }
    });
  }, { rootMargin: '0px 0px -6% 0px', threshold: 0.04 });
  els.forEach((el) => {
    el.classList.add('reveal');
    // Anything already on screen, or targeted by a deep link, shows at once.
    const r = el.getBoundingClientRect();
    if (r.top < window.innerHeight) el.classList.add('is-in');
    io.observe(el);
  });
  if (location.hash) {
    try { $(location.hash)?.closest('.reveal, .section')?.querySelectorAll('.reveal').forEach((el) => el.classList.add('is-in')); } catch { /* bad selector */ }
  }
  root.classList.add('anim');
}

function initCopy() {
  const status = $('[data-copy-status]');
  $$('[data-copy]').forEach((btn) => btn.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(btn.dataset.copy);
      status.textContent = 'Copied to clipboard';
    } catch {
      status.textContent = 'Copy failed — select the address instead';
    }
    window.setTimeout(() => { status.textContent = ''; }, 3000);
  }));
}

/* ---------------------------------------------------------------------------
   Hero portrait: shown as an ASCII drawing; click (or Enter/Space) flips to the photo and back.
   With motion allowed, the drawing is redrawn on a canvas whose characters assemble on load,
   scatter away from the pointer and spring home. The CSS mask stays as the static fallback.
--------------------------------------------------------------------------- */
function initPortrait() {
  const portrait = $('[data-portrait]');
  const btn = $('[data-portrait-flip]');
  const chip = $('[data-portrait-chip]');
  if (!portrait || !btn || !chip) return;
  let ascii = null;
  btn.addEventListener('click', () => {
    const photo = portrait.classList.toggle('is-photo');
    btn.setAttribute('aria-pressed', String(photo));
    chip.textContent = photo ? 'See ASCII' : 'See photo';
    if (!photo) ascii?.wake(true);
  });
  if (reduceMotion.matches || !('ResizeObserver' in window)) return;
  fetch(new URL('../img/ibu-portrait-ascii.json', import.meta.url))
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error(r.statusText))))
    .then((data) => document.fonts.load('16px "Geist Mono"').catch(() => {}).then(() => data))
    .then((data) => { ascii = asciiCanvas(portrait, btn, data); })
    .catch((err) => console.warn('[portfolio] ASCII motion unavailable', err));
}

function asciiCanvas(portrait, target, { cols, rows, aspect, chars, alpha }) {
  const RAMP = ' .:-=+*#%@';
  const canvas = document.createElement('canvas');
  canvas.className = 'portrait__canvas';
  canvas.setAttribute('aria-hidden', 'true');
  portrait.append(canvas);
  const ctx = canvas.getContext('2d');

  // One record per visible character: home cell, offset, velocity, heat.
  const glyphs = [];
  for (let r = 0; r < rows; r += 1) {
    for (let c = 0; c < cols; c += 1) {
      const k = RAMP.indexOf(chars[r][c]);
      if (k > 0) glyphs.push({ c, r, k, a: Number(alpha[r][c]) / 9, x: 0, y: 0, vx: 0, vy: 0, heat: 0 });
    }
  }

  let W = 0; let H = 0; let cw = 0; let ch = 0; let ox = 0; let oy = 0; let dpr = 1;
  let color = '#b4380f';
  const pointer = { x: 0, y: 0, active: false, speed: 0 };
  let raf = 0;

  function layout() {
    const rect = portrait.getBoundingClientRect();
    W = rect.width; H = rect.height;
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    cw = W / (cols + 3.3); ch = cw * aspect;
    ox = (W - cols * cw) / 2; oy = (H - rows * ch) / 2;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.font = `${(cw / 0.6).toFixed(2)}px "Geist Mono", ui-monospace, monospace`;
    ctx.textBaseline = 'top';
  }

  function draw() {
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = color;
    for (const g of glyphs) {
      const hot = g.heat;
      ctx.globalAlpha = Math.min(1, g.a + hot * 0.6);
      const k = Math.min(9, g.k + Math.round(hot * 4));
      ctx.fillText(RAMP[k], ox + g.c * cw + g.x, oy + g.r * ch + g.y);
    }
    ctx.globalAlpha = 1;
  }

  function step() {
    raf = 0;
    const R = Math.max(60, W * 0.22);
    const push = 1.6 + Math.min(pointer.speed, 40) * 0.12;
    let moving = false;
    for (const g of glyphs) {
      if (pointer.active) {
        const dx = ox + (g.c + 0.5) * cw + g.x - pointer.x;
        const dy = oy + (g.r + 0.5) * ch + g.y - pointer.y;
        const d2 = dx * dx + dy * dy;
        if (d2 < R * R) {
          const d = Math.sqrt(d2) || 1;
          const f = (1 - d / R) ** 2;
          g.vx += (dx / d) * f * push * 3;
          g.vy += (dy / d) * f * push * 3;
          g.heat = Math.max(g.heat, f);
        }
      }
      g.vx = (g.vx - g.x * 0.08) * 0.82;
      g.vy = (g.vy - g.y * 0.08) * 0.82;
      g.x += g.vx; g.y += g.vy;
      g.heat *= 0.93;
      if (Math.abs(g.x) > 0.05 || Math.abs(g.y) > 0.05 || g.heat > 0.01) moving = true;
      else { g.x = 0; g.y = 0; g.vx = 0; g.vy = 0; g.heat = 0; }
    }
    pointer.speed *= 0.85;
    draw();
    if (moving || pointer.active) wake();
  }

  function wake(refreshColor = false) {
    if (refreshColor) color = getComputedStyle(portrait).getPropertyValue('--accent').trim() || color;
    if (!raf && !portrait.classList.contains('is-photo')) raf = requestAnimationFrame(step);
  }

  const toLocal = (e) => {
    const rect = portrait.getBoundingClientRect();
    const x = e.clientX - rect.left; const y = e.clientY - rect.top;
    pointer.speed = Math.hypot(x - pointer.x, y - pointer.y);
    pointer.x = x; pointer.y = y;
  };
  target.addEventListener('pointermove', (e) => { toLocal(e); pointer.active = true; wake(); });
  target.addEventListener('pointerleave', () => { pointer.active = false; wake(); });
  target.addEventListener('pointercancel', () => { pointer.active = false; wake(); });

  // Follow theme changes (toggle or system) so the ink matches --accent.
  new MutationObserver(() => { wake(true); }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  prefersDark.addEventListener('change', () => wake(true));
  new ResizeObserver(() => { layout(); draw(); }).observe(portrait);

  layout();
  color = getComputedStyle(portrait).getPropertyValue('--accent').trim() || color;
  // Entrance: characters start scattered and fly home.
  for (const g of glyphs) {
    const ang = Math.random() * Math.PI * 2; const dist = (0.15 + Math.random() * 0.5) * W;
    g.x = Math.cos(ang) * dist; g.y = Math.sin(ang) * dist; g.heat = 0.6;
  }
  portrait.classList.add('has-canvas');
  wake();
  return { wake };
}

/* ---------------------------------------------------------------------------
   Cursor spotlight on cards (mouse only): track the pointer as --mx / --my.
--------------------------------------------------------------------------- */
function initSpotlight() {
  if (!window.matchMedia('(hover: hover) and (pointer: fine)').matches) return;
  const cards = $$('.case, .skill-card, .oss__item a, .post a, .principles li, .proof__item a');
  cards.forEach((el) => {
    el.dataset.spotlight = '';
    el.addEventListener('pointermove', (e) => {
      const r = el.getBoundingClientRect();
      el.style.setProperty('--mx', `${e.clientX - r.left}px`);
      el.style.setProperty('--my', `${e.clientY - r.top}px`);
    });
  });
}

/* ---------------------------------------------------------------------------
   Page-wide cursor trail (mouse only, motion allowed): a fixed, faint canvas over the page
   where faint ASCII characters light up around the pointer and fade out. It draws only
   while there is heat left, so an idle page costs nothing.
--------------------------------------------------------------------------- */
function initCursorField() {
  if (reduceMotion.matches || !window.matchMedia('(hover: hover) and (pointer: fine)').matches) return;
  const RAMP = ' .:-=+*#%@';
  const canvas = document.createElement('canvas');
  canvas.className = 'cursor-field';
  canvas.setAttribute('aria-hidden', 'true');
  document.body.prepend(canvas);
  const ctx = canvas.getContext('2d');
  const CW = 12; const CH = 20; const R = 150;
  let cols = 0; let rows = 0; let heat = new Float32Array(0); let seed = new Uint8Array(0);
  let color = '#b4380f'; let raf = 0; let px = -1e4; let py = -1e4; let lastX = 0; let lastY = 0;

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(innerWidth * dpr); canvas.height = Math.round(innerHeight * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.font = '13px "Geist Mono", ui-monospace, monospace';
    ctx.textBaseline = 'top';
    cols = Math.ceil(innerWidth / CW); rows = Math.ceil(innerHeight / CH);
    heat = new Float32Array(cols * rows);
    seed = Uint8Array.from({ length: cols * rows }, () => Math.random() * 255);
  }

  function addHeat(x, y, amount) {
    const c0 = Math.max(0, Math.floor((x - R) / CW)); const c1 = Math.min(cols - 1, Math.ceil((x + R) / CW));
    const r0 = Math.max(0, Math.floor((y - R) / CH)); const r1 = Math.min(rows - 1, Math.ceil((y + R) / CH));
    for (let r = r0; r <= r1; r += 1) {
      for (let c = c0; c <= c1; c += 1) {
        const d = Math.hypot(c * CW + CW / 2 - x, r * CH + CH / 2 - y);
        if (d < R) { const i = r * cols + c; heat[i] = Math.min(1, heat[i] + (1 - d / R) ** 2 * amount); }
      }
    }
  }

  function frame(t) {
    raf = 0;
    ctx.clearRect(0, 0, innerWidth, innerHeight);
    ctx.fillStyle = color;
    let alive = false;
    const tick = Math.floor(t / 90);
    for (let i = 0; i < heat.length; i += 1) {
      const h = heat[i];
      if (h < 0.015) { heat[i] = 0; continue; }
      alive = true;
      // Characters flicker as they cool: denser glyphs where it's hottest.
      const k = Math.max(1, Math.min(9, Math.round(h * 8 + ((seed[i] + tick) % 3) - 1)));
      ctx.globalAlpha = h * 0.32;
      ctx.fillText(RAMP[k], (i % cols) * CW, Math.floor(i / cols) * CH);
      heat[i] = h * 0.94;
    }
    ctx.globalAlpha = 1;
    if (alive) raf = requestAnimationFrame(frame);
  }

  const wake = () => { if (!raf) raf = requestAnimationFrame(frame); };
  window.addEventListener('pointermove', (e) => {
    if (e.pointerType !== 'mouse') return;
    px = e.clientX; py = e.clientY;
    // Fill in along fast moves so the trail stays continuous.
    const steps = Math.min(8, Math.ceil(Math.hypot(px - lastX, py - lastY) / 40));
    for (let s = 1; s <= steps; s += 1) addHeat(lastX + ((px - lastX) * s) / steps, lastY + ((py - lastY) * s) / steps, 0.35 / steps + 0.08);
    lastX = px; lastY = py;
    wake();
  }, { passive: true });
  window.addEventListener('resize', resize);
  const syncColor = () => { color = getComputedStyle(document.body).getPropertyValue('--accent').trim() || color; };
  new MutationObserver(syncColor).observe(root, { attributes: true, attributeFilter: ['data-theme'] });
  prefersDark.addEventListener('change', syncColor);
  resize(); syncColor();
}

// Each feature is isolated so one failure cannot take the others down.
[initTheme, initHeader, initFilters, initCommandMenu, initReveal, initCopy, initPortrait, initSpotlight, initCursorField].forEach((fn) => {
  try { fn(); } catch (err) { console.error(`[portfolio] ${fn.name} failed`, err); }
});
$$('[data-year]').forEach((el) => { el.textContent = String(new Date().getFullYear()); });
root.classList.add('is-ready');
