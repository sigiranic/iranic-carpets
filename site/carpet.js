const slider = document.querySelector('.compare input');
if (slider) {
  const box = slider.parentElement;
  const set = () => box.style.setProperty('--cut', slider.value + '%');
  slider.addEventListener('input', set);
  set();
}

// Zoom viewer: photo, restoration and knot map share one position, so switching compares the same spot.
const view = document.querySelector('.map');
if (view) {
  const canvas = view.querySelector('canvas'), ctx = canvas.getContext('2d'), out = document.querySelector('.tools output');
  const { layers, colours, knots, ratio } = JSON.parse(view.dataset.view);
  const tabs = [...document.querySelectorAll('[data-layer]')], cache = {};
  // The carpet measures W x H units. With a map, one unit is the width of one knot.
  let W = knots ? knots[0] : 0, H = knots ? knots[1] / ratio : 0;
  let z = 0, ox = 0, oy = 0, px = null, now = null;
  const rowH = 1 / (ratio || 1);
  const fit = () => Math.min(view.clientWidth / W, view.clientHeight / H);
  const most = () => knots ? 44 : 12 * Math.max(1, now.width / W);
  function draw() {
    if (!now) return;
    const d = window.devicePixelRatio || 1, w = view.clientWidth, h = view.clientHeight;
    if (canvas.width !== Math.round(w * d) || canvas.height !== Math.round(h * d)) { canvas.width = Math.round(w * d); canvas.height = Math.round(h * d); }
    ctx.setTransform(d, 0, 0, d, 0, 0);
    ctx.clearRect(0, 0, w, h);
    const map = now === cache.map;
    ctx.imageSmoothingEnabled = !map || z < 1.5;
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(now, ox, oy, W * z, H * z);
    if (!map || z * Math.min(1, rowH) < 6) return;
    const [cols, rows] = knots, s = z * rowH;
    for (let x = Math.max(0, Math.ceil(-ox / z)); x <= cols && ox + x * z < w; x++) line(x % 10 === 0, ox + x * z, Math.max(0, oy), ox + x * z, Math.min(h, oy + rows * s));
    for (let y = Math.max(0, Math.ceil(-oy / s)); y <= rows && oy + y * s < h; y++) line((rows - y) % 10 === 0, Math.max(0, ox), oy + y * s, Math.min(w, ox + cols * z), oy + y * s);
  }
  function line(strong, a, b, c, d) {
    ctx.strokeStyle = strong ? 'rgba(0,0,0,.9)' : 'rgba(0,0,0,.25)';
    ctx.lineWidth = strong ? 1.5 : .5;
    ctx.beginPath(); ctx.moveTo(a, b); ctx.lineTo(c, d); ctx.stroke();
  }
  function centre() { z = fit(); ox = (view.clientWidth - W * z) / 2; oy = (view.clientHeight - H * z) / 2; draw(); }
  function zoom(f, x = view.clientWidth / 2, y = view.clientHeight / 2) {
    if (!now) return;
    const n = Math.min(most(), Math.max(fit(), z * f));
    ox = x - (x - ox) * n / z; oy = y - (y - oy) * n / z; z = n; draw();
  }
  function read(x, y) {
    if (!knots) return;
    const c = Math.floor((x - ox) / z), r = Math.floor((y - oy) / z / rowH);
    if (c < 0 || r < 0 || c >= knots[0] || r >= knots[1]) { out.textContent = ''; return; }
    let name = '';
    if (px) {
      const i = (r * knots[0] + c) * 4;
      const hex = '#' + [0, 1, 2].map(k => px[i + k].toString(16).padStart(2, '0')).join('').toUpperCase();
      name = ': ' + (colours[hex] || hex);
    }
    out.textContent = `Column ${c + 1}, row ${knots[1] - r}${name}`;
  }
  function show(id) {
    tabs.forEach(t => t.setAttribute('aria-pressed', t.dataset.layer === id));
    const ready = im => {
      if (tabs.length && document.querySelector('[data-layer][aria-pressed=true]').dataset.layer !== id) return;
      now = im;
      if (!W) { W = 1000; H = 1000 * im.height / im.width; }
      if (id === 'map' && !px) {
        const c = document.createElement('canvas'); c.width = im.width; c.height = im.height;
        const g = c.getContext('2d', { colorSpace: 'srgb' }); g.drawImage(im, 0, 0);
        px = g.getImageData(0, 0, im.width, im.height).data;
      }
      out.textContent = '';
      z ? draw() : centre();
    };
    if (cache[id]) return ready(cache[id]);
    out.textContent = 'Loading…';
    const im = new Image();
    im.onload = () => { cache[id] = im; ready(im); };
    im.onerror = () => { out.textContent = 'This picture could not be loaded.'; };
    im.src = layers[id];
  }
  tabs.forEach(t => t.onclick = () => show(t.dataset.layer));
  const at = e => { const b = canvas.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
  const down = new Map();
  canvas.addEventListener('pointerdown', e => { down.set(e.pointerId, at(e)); canvas.setPointerCapture(e.pointerId); read(...at(e)); });
  canvas.addEventListener('pointermove', e => {
    const p = at(e), was = down.get(e.pointerId);
    if (was) {
      const other = [...down].find(([id]) => id !== e.pointerId);
      if (other) {
        const o = other[1], len = q => Math.hypot(q[0] - o[0], q[1] - o[1]);
        zoom(len(p) / Math.max(1, len(was)), (p[0] + o[0]) / 2, (p[1] + o[1]) / 2);
      } else { ox += p[0] - was[0]; oy += p[1] - was[1]; draw(); }
      down.set(e.pointerId, p);
    }
    read(...p);
  });
  for (const t of ['pointerup', 'pointercancel']) canvas.addEventListener(t, e => down.delete(e.pointerId));
  canvas.addEventListener('wheel', e => { e.preventDefault(); zoom(Math.exp(-e.deltaY * .0015), ...at(e)); }, { passive: false });
  document.querySelector('[data-in]').onclick = () => zoom(1.8);
  document.querySelector('[data-out]').onclick = () => zoom(1 / 1.8);
  document.querySelector('[data-fit]').onclick = () => now && centre();
  new ResizeObserver(draw).observe(view);
  show(tabs.length ? tabs.find(t => t.getAttribute('aria-pressed') === 'true').dataset.layer : Object.keys(layers)[0]);
}
