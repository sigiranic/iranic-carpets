const slider = document.querySelector('.compare input');
if (slider) {
  const box = slider.parentElement;
  const set = () => box.style.setProperty('--cut', slider.value + '%');
  slider.addEventListener('input', set);
  set();
}

// Knot map viewer: drag to move, wheel, pinch or buttons to zoom.
const view = document.querySelector('.map');
if (view) {
  const canvas = view.querySelector('canvas'), ctx = canvas.getContext('2d'), out = document.querySelector('.tools output');
  const names = JSON.parse(view.dataset.colours), img = new Image();
  let z = 1, ox = 0, oy = 0, px;
  const dpr = () => window.devicePixelRatio || 1;
  const fit = () => Math.min(view.clientWidth / img.width, view.clientHeight / img.height);
  function draw() {
    const d = dpr(), w = view.clientWidth, h = view.clientHeight;
    if (canvas.width !== w * d || canvas.height !== h * d) { canvas.width = w * d; canvas.height = h * d; }
    ctx.setTransform(d, 0, 0, d, 0, 0);
    ctx.clearRect(0, 0, w, h);
    ctx.imageSmoothingEnabled = z < 1;
    ctx.drawImage(img, ox, oy, img.width * z, img.height * z);
    if (z < 7) return;
    for (let x = Math.max(0, Math.ceil(-ox / z)); x <= img.width && ox + x * z < w; x++) line(x % 10 === 0, ox + x * z, Math.max(0, oy), ox + x * z, Math.min(h, oy + img.height * z));
    for (let y = Math.max(0, Math.ceil(-oy / z)); y <= img.height && oy + y * z < h; y++) line((img.height - y) % 10 === 0, Math.max(0, ox), oy + y * z, Math.min(w, ox + img.width * z), oy + y * z);
  }
  function line(strong, a, b, c, d) {
    ctx.strokeStyle = strong ? 'rgba(0,0,0,.9)' : 'rgba(0,0,0,.25)';
    ctx.lineWidth = strong ? 1.5 : .5;
    ctx.beginPath(); ctx.moveTo(a, b); ctx.lineTo(c, d); ctx.stroke();
  }
  function centre() { z = fit(); ox = (view.clientWidth - img.width * z) / 2; oy = (view.clientHeight - img.height * z) / 2; draw(); }
  function zoom(f, x = view.clientWidth / 2, y = view.clientHeight / 2) {
    const n = Math.min(40, Math.max(fit(), z * f));
    ox = x - (x - ox) * n / z; oy = y - (y - oy) * n / z; z = n; draw();
  }
  function read(x, y) {
    const c = Math.floor((x - ox) / z), r = Math.floor((y - oy) / z);
    if (!px || c < 0 || r < 0 || c >= img.width || r >= img.height) { out.textContent = ''; return; }
    const i = (r * img.width + c) * 4;
    const hex = '#' + [0, 1, 2].map(k => px[i + k].toString(16).padStart(2, '0')).join('').toUpperCase();
    out.textContent = `Column ${c + 1}, row ${img.height - r}: ${names[hex] || hex}`;
  }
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
  document.querySelector('[data-fit]').onclick = centre;
  new ResizeObserver(() => px && draw()).observe(view);
  img.onload = () => {
    const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
    const g = c.getContext('2d', { colorSpace: 'srgb' }); g.drawImage(img, 0, 0);
    px = g.getImageData(0, 0, img.width, img.height).data;
    centre();
  };
  img.src = view.dataset.src;
}
