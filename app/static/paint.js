// Paints the grainy spheres behind ECHO, off the main thread. Runs as a Web Worker.
//
// The shapes are drawn smooth first. Then every pixel takes its colour from a random pixel
// close by, so the colours turn to sand and their edges dissolve into dust, the way light
// does on grainy film. The rims of light are drawn last and stay crisp, as a backlit edge does.
//
// A message is {id, W, H, spec}. The worker answers twice: a smooth preview at a third of the
// size, which arrives at once, and then the final grainy picture.
//
// In a spec, x is a fraction of the width and y of the height. Sizes (r, blur, scatter, rim width,
// glow) are fractions of u, the width, or the height times spec.aspect when that is smaller.
// Angles are in degrees, clockwise from the right, because the y axis points down.
// With spec.mirror the picture is painted left to right reversed, for Arabic.

const RAD = Math.PI / 180;

self.onmessage = (e) => {
  const { id, W, H, spec } = e.data;
  // spec.floor keeps the shapes from shrinking too far on a tall, narrow phone screen.
  const u = Math.max(Math.min(W, H * (spec.aspect || Infinity)), H * (spec.floor || 0));

  const k = 1 / 3, pw = Math.max(1, Math.round(W * k)), ph = Math.max(1, Math.round(H * k));
  const preview = new OffscreenCanvas(pw, ph);
  const pg = preview.getContext("2d");
  flip(pg, pw, spec);
  base(pg, pw, ph, spec, u * k);
  for (const s of spec.shapes) for (const rim of s.rims || []) drawRim(pg, s, rim, pw, ph, u * k);
  const first = preview.transferToImageBitmap();
  self.postMessage({ id, kind: "preview", bitmap: first }, [first]);

  const full = new OffscreenCanvas(W, H);
  const g = full.getContext("2d", { willReadFrequently: true });
  flip(g, W, spec);
  base(g, W, H, spec, u);
  const src = g.getImageData(0, 0, W, H), out = g.createImageData(W, H);
  scatter(src.data, out.data, W, H, spec.scatter * u, spec.grain, spec.seed || 7, spec.dust ?? 0.035, spec.reach ?? 2.6);
  g.putImageData(out, 0, 0);
  for (const s of spec.shapes) for (const rim of s.rims || []) drawRim(g, s, rim, W, H, u);
  const last = full.transferToImageBitmap();
  self.postMessage({ id, kind: "final", bitmap: last }, [last]);
};

function flip(g, W, spec) {
  if (spec.mirror) g.setTransform(-1, 0, 0, 1, W, 0);
}

function rgba(c, a = 1) {
  const n = parseInt(c.slice(1), 16);
  return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`;
}

function base(g, W, H, spec, u) {
  if (spec.bg) {
    const b = g.createLinearGradient(0, 0, W, H);
    spec.bg.forEach(([t, c]) => b.addColorStop(t, c));
    g.fillStyle = b;
    g.fillRect(0, 0, W, H);
  }
  for (const s of spec.shapes) drawShape(g, s, W, H, u);
}

function drawShape(g, s, W, H, u) {
  const x = s.x * W, y = s.y * H, r = s.r * u;
  g.filter = s.blur ? `blur(${(s.blur * u).toFixed(1)}px)` : "none";
  if (s.glow) {
    // A light with no body: the orange glow, the blue haze, the dark smudge.
    const gr = g.createRadialGradient(x, y, 0, x, y, r);
    s.glow.forEach(([t, c, a]) => gr.addColorStop(t, rgba(c, a)));
    g.fillStyle = gr;
    g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill();
    g.filter = "none";
    return;
  }
  if (s.haze) {
    // The haze leans toward the light, so the lit side fades out softly and the other stays crisp.
    const [color, reach, alpha, toward = 0, lean = 0] = s.haze;
    const hx = x + Math.cos(toward * RAD) * r * lean, hy = y + Math.sin(toward * RAD) * r * lean;
    const h = g.createRadialGradient(hx, hy, r * 0.7, hx, hy, r * (1 + reach));
    h.addColorStop(0, rgba(color, alpha));
    h.addColorStop(1, rgba(color, 0));
    g.fillStyle = h;
    g.beginPath(); g.arc(hx, hy, r * (1 + reach), 0, Math.PI * 2); g.fill();
  }
  // The body is drawn on its own canvas, clipped to the circle, so the blur softens its edge.
  const pad = Math.ceil(r * 0.2), size = Math.max(1, Math.ceil(2 * r + 2 * pad));
  const bc = new OffscreenCanvas(size, size), bg = bc.getContext("2d");
  const ox = x - r - pad, oy = y - r - pad;
  bg.translate(-ox, -oy);
  bg.beginPath(); bg.arc(x, y, r, 0, Math.PI * 2); bg.clip();
  bg.fillStyle = s.core;
  bg.fillRect(x - r, y - r, 2 * r, 2 * r);
  for (const l of s.lights || []) {
    // A light just outside the sphere colours the side that faces it.
    const lx = x + Math.cos(l.a * RAD) * r * (l.d ?? 1.1), ly = y + Math.sin(l.a * RAD) * r * (l.d ?? 1.1);
    const lg = bg.createRadialGradient(lx, ly, 0, lx, ly, r * l.spread);
    l.stops.forEach(([t, c, a]) => lg.addColorStop(t, rgba(c, a)));
    bg.fillStyle = lg;
    bg.fillRect(x - r, y - r, 2 * r, 2 * r);
  }
  g.drawImage(bc, ox, oy);
  g.filter = "none";
}

function drawRim(g, s, rim, W, H, u) {
  // A thin arc of light along the edge, brightest in the middle and fading at both ends.
  const x = s.x * W, y = s.y * H, r = s.r * u * (rim.at ?? 1);
  const a0 = rim.from * RAD, a1 = rim.to * RAD, n = 64;
  g.save();
  g.lineCap = "round";
  g.shadowColor = rgba(rim.color, 0.9);
  g.shadowBlur = rim.glow * u;
  for (let i = 0; i < n; i++) {
    const t0 = i / n, t1 = (i + 1) / n, f = Math.sin(((t0 + t1) / 2) * Math.PI);
    g.strokeStyle = rgba(rim.color, Math.pow(f, 1.4) * (rim.alpha ?? 1));
    g.lineWidth = Math.max(0.5, rim.width * u * (0.35 + 0.65 * f));
    g.beginPath();
    g.arc(x, y, r, a0 + (a1 - a0) * t0, a0 + (a1 - a0) * t1 + 0.002);
    g.stroke();
  }
  g.restore();
}

function scatter(a, b, W, H, S, grain, seed, dust, reach) {
  let st = seed >>> 0 || 1;
  const rnd = () => { st ^= st << 13; st ^= st >>> 17; st ^= st << 5; return (st >>> 0) / 4294967296; };
  const COS = new Float32Array(1024), SIN = new Float32Array(1024);
  for (let i = 0; i < 1024; i++) { COS[i] = Math.cos((i / 1024) * Math.PI * 2); SIN[i] = Math.sin((i / 1024) * Math.PI * 2); }
  const C = 2, cw = Math.ceil(W / C) + 1, DX = new Float32Array(cw), DY = new Float32Array(cw);
  for (let y = 0; y < H; y++) {
    if (y % C === 0) {
      for (let c = 0; c < cw; c++) {
        // Grains of two pixels move a short way, which gives the sand inside each colour.
        const k = (rnd() * 1024) | 0, q = rnd(), m = S * q * q;
        DX[c] = COS[k] * m;
        DY[c] = SIN[k] * m;
      }
    }
    for (let x = 0; x < W; x++) {
      const c = (x / C) | 0;
      let sx = x + DX[c], sy = y + DY[c];
      // A few single pixels travel far, which leaves the sparse dust around each edge.
      if (rnd() < dust) { const k = (rnd() * 1024) | 0, m = S * (1 + rnd() * reach); sx += COS[k] * m; sy += SIN[k] * m; }
      sx |= 0; sy |= 0;
      if (sx < 0) sx = 0; else if (sx >= W) sx = W - 1;
      if (sy < 0) sy = 0; else if (sy >= H) sy = H - 1;
      const i = (y * W + x) * 4, j = (sy * W + sx) * 4, n = (rnd() - 0.5) * grain;
      b[i] = a[j] + n;
      b[i + 1] = a[j + 1] + n;
      b[i + 2] = a[j + 2] + n;
      b[i + 3] = a[j + 3];
    }
  }
}
