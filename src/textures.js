import * as THREE from 'three';

function makeCanvas(w, h) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  return c;
}

// Deterministic pseudo-random helper for repeatable organic variation
function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/**
 * Rain-slicked wet asphalt: distinct dry curb edges, damp stone aggregates,
 * and glossy low-lying rain puddles with natural roughness variation (never a flat mirror).
 */
export function createWetAsphaltTextures() {
  const size = 512;
  const rng = mulberry32(4021);

  const albedoC = makeCanvas(size, size);
  const aCtx = albedoC.getContext('2d');
  aCtx.fillStyle = '#232833';
  aCtx.fillRect(0, 0, size, size);

  const roughC = makeCanvas(size, size);
  const rCtx = roughC.getContext('2d');
  // Base damp asphalt roughness ~0.72 (184)
  rCtx.fillStyle = 'rgb(184,184,184)';
  rCtx.fillRect(0, 0, size, size);

  const bumpC = makeCanvas(size, size);
  const bCtx = bumpC.getContext('2d');
  bCtx.fillStyle = 'rgb(128,128,128)';
  bCtx.fillRect(0, 0, size, size);

  // Mineral aggregate speckle
  for (let i = 0; i < 6500; i++) {
    const x = rng() * size;
    const y = rng() * size;
    const r = 0.7 + rng() * 1.8;
    const v = 28 + Math.floor(rng() * 34);
    aCtx.fillStyle = `rgb(${v},${v + 3},${v + 10})`;
    aCtx.fillRect(x, y, r, r);

    const bv = 105 + Math.floor(rng() * 48);
    bCtx.fillStyle = `rgb(${bv},${bv},${bv})`;
    bCtx.fillRect(x, y, r, r);
  }

  // Subtle asphalt expansion joints
  aCtx.strokeStyle = 'rgba(12, 15, 22, 0.55)';
  aCtx.lineWidth = 2;
  bCtx.strokeStyle = 'rgb(70,70,70)';
  bCtx.lineWidth = 2;
  for (let y = 128; y < size; y += 128) {
    aCtx.beginPath();
    aCtx.moveTo(0, y);
    aCtx.lineTo(size, y);
    aCtx.stroke();
    bCtx.beginPath();
    bCtx.moveTo(0, y);
    bCtx.lineTo(size, y);
    bCtx.stroke();
  }

  // Organic rain puddles: darker albedo + smooth low roughness (0.08 - 0.16) + flat bump
  const puddles = [
    { x: 140, y: 150, rx: 78, ry: 48, rot: 0.35 },
    { x: 370, y: 290, rx: 92, ry: 54, rot: -0.25 },
    { x: 210, y: 410, rx: 68, ry: 38, rot: 0.18 },
    { x: 420, y: 95, rx: 56, ry: 34, rot: 0.6 },
  ];
  for (const p of puddles) {
    // Darken wet zone slightly
    aCtx.save();
    aCtx.translate(p.x, p.y);
    aCtx.rotate(p.rot);
    const ag = aCtx.createRadialGradient(0, 0, p.rx * 0.15, 0, 0, p.rx);
    ag.addColorStop(0, 'rgba(10, 14, 24, 0.58)');
    ag.addColorStop(0.7, 'rgba(14, 18, 28, 0.32)');
    ag.addColorStop(1, 'rgba(14, 18, 28, 0)');
    aCtx.fillStyle = ag;
    aCtx.scale(1, p.ry / p.rx);
    aCtx.beginPath();
    aCtx.arc(0, 0, p.rx, 0, Math.PI * 2);
    aCtx.fill();
    aCtx.restore();

    // Smooth glossy puddle in roughness map (dark = smooth)
    rCtx.save();
    rCtx.translate(p.x, p.y);
    rCtx.rotate(p.rot);
    const rg = rCtx.createRadialGradient(0, 0, p.rx * 0.25, 0, 0, p.rx);
    rg.addColorStop(0, 'rgba(22, 22, 22, 0.96)');
    rg.addColorStop(0.62, 'rgba(42, 42, 42, 0.85)');
    rg.addColorStop(0.85, 'rgba(115, 115, 115, 0.45)');
    rg.addColorStop(1, 'rgba(184, 184, 184, 0)');
    rCtx.fillStyle = rg;
    rCtx.scale(1, p.ry / p.rx);
    rCtx.beginPath();
    rCtx.arc(0, 0, p.rx, 0, Math.PI * 2);
    rCtx.fill();
    rCtx.restore();

    // Flatten bump inside puddle water surface
    bCtx.save();
    bCtx.translate(p.x, p.y);
    bCtx.rotate(p.rot);
    bCtx.fillStyle = 'rgba(128,128,128,0.82)';
    bCtx.scale(1, p.ry / p.rx);
    bCtx.beginPath();
    bCtx.arc(0, 0, p.rx * 0.72, 0, Math.PI * 2);
    bCtx.fill();
    bCtx.restore();
  }

  // Subtle muted road markings
  aCtx.fillStyle = 'rgba(220, 200, 162, 0.26)';
  aCtx.fillRect(size * 0.492, 24, size * 0.016, 175);
  aCtx.fillRect(size * 0.492, 275, size * 0.016, 175);

  const map = new THREE.CanvasTexture(albedoC);
  const roughnessMap = new THREE.CanvasTexture(roughC);
  const bumpMap = new THREE.CanvasTexture(bumpC);
  map.colorSpace = THREE.SRGBColorSpace;
  for (const t of [map, roughnessMap, bumpMap]) {
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(3, 10);
    t.anisotropy = 4;
  }
  return { map, roughnessMap, bumpMap };
}

/**
 * Plaza mosaic stone & sidewalk pavers with subtle damp sheen variation.
 */
export function createStonePaverTextures(repeatX = 4, repeatY = 4, tint = '#303643') {
  const size = 256;
  const rng = mulberry32(9912);
  const c = makeCanvas(size, size);
  const ctx = c.getContext('2d');
  const rc = makeCanvas(size, size);
  const rctx = rc.getContext('2d');

  ctx.fillStyle = tint;
  ctx.fillRect(0, 0, size, size);
  rctx.fillStyle = 'rgb(168,168,168)';
  rctx.fillRect(0, 0, size, size);

  const rows = 4;
  const cols = 4;
  const bw = size / cols;
  const bh = size / rows;

  for (let r = 0; r < rows; r++) {
    const offset = (r % 2) * (bw * 0.5);
    for (let col = -1; col <= cols; col++) {
      const x = col * bw + offset;
      const y = r * bh;
      const delta = Math.floor((rng() - 0.5) * 18);
      ctx.fillStyle = `rgba(${180 + delta}, ${186 + delta}, ${198 + delta}, 0.09)`;
      ctx.fillRect(x + 2, y + 2, bw - 4, bh - 4);
      ctx.strokeStyle = 'rgba(12, 16, 26, 0.55)';
      ctx.lineWidth = 2;
      ctx.strokeRect(x + 1, y + 1, bw - 2, bh - 2);

      const rv = 110 + Math.floor(rng() * 80);
      rctx.fillStyle = `rgb(${rv},${rv},${rv})`;
      rctx.fillRect(x + 2, y + 2, bw - 4, bh - 4);
    }
  }

  const map = new THREE.CanvasTexture(c);
  const roughnessMap = new THREE.CanvasTexture(rc);
  map.colorSpace = THREE.SRGBColorSpace;
  for (const t of [map, roughnessMap]) {
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(repeatX, repeatY);
    t.anisotropy = 4;
  }
  return { map, roughnessMap };
}

/**
 * Architectural facade material (masonry / ceramic tile / warm plaster with subtle rain streaks).
 */
export function createFacadeTexture(baseHex, style = 'stone') {
  const size = 256;
  const rng = mulberry32(baseHex.charCodeAt(1) * 137 + style.length * 31);
  const c = makeCanvas(size, size);
  const ctx = c.getContext('2d');
  ctx.fillStyle = baseHex;
  ctx.fillRect(0, 0, size, size);

  if (style === 'tile') {
    const step = 32;
    for (let y = 0; y < size; y += step) {
      for (let x = 0; x < size; x += step) {
        const v = (rng() - 0.5) * 20;
        ctx.fillStyle = v > 0 ? `rgba(255,255,255,${v * 0.004})` : `rgba(0,0,0,${-v * 0.005})`;
        ctx.fillRect(x + 1, y + 1, step - 2, step - 2);
        ctx.strokeStyle = 'rgba(10,14,22,0.32)';
        ctx.lineWidth = 1.5;
        ctx.strokeRect(x, y, step, step);
      }
    }
  } else if (style === 'brick') {
    const bh = 16;
    const bw = 42;
    for (let row = 0; row < size / bh; row++) {
      const off = (row % 2) * (bw * 0.5);
      for (let x = -bw; x < size + bw; x += bw) {
        const shade = (rng() - 0.5) * 26;
        ctx.fillStyle = shade > 0 ? `rgba(255,235,210,${shade * 0.004})` : `rgba(10,8,12,${-shade * 0.005})`;
        ctx.fillRect(x + off + 1, row * bh + 1, bw - 2, bh - 2);
        ctx.strokeStyle = 'rgba(20,16,18,0.28)';
        ctx.strokeRect(x + off, row * bh, bw, bh);
      }
    }
  } else {
    // Stone courses + subtle vertical rain-weathering streaks
    for (let y = 0; y < size; y += 42) {
      ctx.strokeStyle = 'rgba(14,16,24,0.25)';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(size, y);
      ctx.stroke();
    }
    for (let i = 0; i < 18; i++) {
      const sx = rng() * size;
      const g = ctx.createLinearGradient(sx, 0, sx, size * (0.4 + rng() * 0.5));
      g.addColorStop(0, 'rgba(10, 14, 24, 0.16)');
      g.addColorStop(1, 'rgba(10, 14, 24, 0)');
      ctx.fillStyle = g;
      ctx.fillRect(sx, 0, 4 + rng() * 8, size);
    }
  }

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(2, 2);
  tex.anisotropy = 4;
  return tex;
}

/**
 * Warm timber decking texture for Rooftop Terrace & 2F Walkway accents.
 */
export function createTimberDeckTexture() {
  const size = 256;
  const rng = mulberry32(7731);
  const c = makeCanvas(size, size);
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#5c3c28';
  ctx.fillRect(0, 0, size, size);

  const plankH = 24;
  for (let y = 0; y < size; y += plankH) {
    const shade = (rng() - 0.5) * 28;
    ctx.fillStyle = shade > 0 ? `rgba(255,220,180,${shade * 0.004})` : `rgba(18,10,6,${-shade * 0.006})`;
    ctx.fillRect(0, y + 1, size, plankH - 2);
    ctx.fillStyle = 'rgba(16, 10, 8, 0.55)';
    ctx.fillRect(0, y, size, 2);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(4, 4);
  tex.anisotropy = 4;
  return tex;
}

/**
 * Crisp, readable Neon Sign CanvasTexture (vertical or horizontal).
 */
export function createNeonSignTexture({
  text = '星灯工坊',
  sub = '',
  bg = '#111829',
  border = '#ff7276',
  glow = '#ffd699',
  vertical = false,
  icon = '✦',
}) {
  const w = vertical ? 256 : 512;
  const h = vertical ? 640 : 192;
  const c = makeCanvas(w, h);
  const ctx = c.getContext('2d');

  // Deep matte backing plate so neon graphics remain crisp & high-contrast
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, w, h);

  // Outer neon tube border
  ctx.save();
  ctx.strokeStyle = border;
  ctx.lineWidth = 8;
  ctx.shadowColor = border;
  ctx.shadowBlur = 18;
  ctx.strokeRect(14, 14, w - 28, h - 28);
  ctx.restore();

  // Inner thin accent border
  ctx.strokeStyle = 'rgba(255,255,255,0.22)';
  ctx.lineWidth = 2;
  ctx.strokeRect(26, 26, w - 52, h - 52);

  ctx.save();
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillStyle = glow;
  ctx.shadowColor = border;
  ctx.shadowBlur = 16;

  if (vertical) {
    // Emblem at top
    ctx.font = 'bold 54px system-ui, sans-serif';
    ctx.fillStyle = border;
    ctx.fillText(icon, w / 2, 76);

    ctx.fillStyle = glow;
    const chars = [...text];
    const step = (h - 190) / Math.max(chars.length, 1);
    ctx.font = '700 84px "PingFang SC", "Microsoft YaHei", sans-serif';
    chars.forEach((ch, idx) => {
      ctx.fillText(ch, w / 2, 165 + idx * step + step * 0.35);
    });
  } else {
    ctx.font = '700 62px "PingFang SC", "Microsoft YaHei", sans-serif';
    ctx.fillText(`${icon} ${text}`, w / 2, sub ? h * 0.42 : h * 0.52);
    if (sub) {
      ctx.shadowBlur = 8;
      ctx.fillStyle = border;
      ctx.font = '600 28px "PingFang SC", "Microsoft YaHei", sans-serif';
      ctx.fillText(sub, w / 2, h * 0.76);
    }
  }
  ctx.restore();

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

/**
 * Flowing Luminous Ribbon Bridge texture (translucent cyan-gold energy weave).
 */
export function createRibbonFlowTexture() {
  const w = 512;
  const h = 128;
  const c = makeCanvas(w, h);
  const ctx = c.getContext('2d');

  // Soft translucent gradient across ribbon width
  const grad = ctx.createLinearGradient(0, 0, 0, h);
  grad.addColorStop(0.0, 'rgba(52, 224, 210, 0.95)');
  grad.addColorStop(0.14, 'rgba(36, 176, 198, 0.65)');
  grad.addColorStop(0.5, 'rgba(255, 214, 146, 0.42)');
  grad.addColorStop(0.86, 'rgba(36, 176, 198, 0.65)');
  grad.addColorStop(1.0, 'rgba(52, 224, 210, 0.95)');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, w, h);

  // Flowing luminous silk streams along length
  for (let i = 0; i < 6; i++) {
    const yBase = 16 + i * 19;
    ctx.beginPath();
    for (let x = 0; x <= w; x += 8) {
      const y = yBase + Math.sin((x / w) * Math.PI * 4 + i * 1.1) * 5;
      if (x === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.strokeStyle = i % 2 === 0 ? 'rgba(255, 240, 200, 0.72)' : 'rgba(110, 255, 244, 0.75)';
    ctx.lineWidth = i === 2 || i === 3 ? 3.5 : 2;
    ctx.stroke();
  }

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.repeat.set(3, 1);
  return tex;
}

/**
 * Rich warm backlit shopfront interior texture: wooden mullions, display counters,
 * glowing pendant lamps, and cozy interior depth (eliminates flat white shop rectangles).
 */
export function createShopfrontInteriorTexture(tint = '#ffb966') {
  const w = 512;
  const h = 256;
  const c = makeCanvas(w, h);
  const ctx = c.getContext('2d');

  // Warm atmospheric depth gradient (darker ceiling & floor, cozy glowing center)
  const bg = ctx.createLinearGradient(0, 0, 0, h);
  bg.addColorStop(0.0, '#2a1d1a');
  bg.addColorStop(0.32, '#6b4228');
  bg.addColorStop(0.68, tint);
  bg.addColorStop(1.0, '#241816');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, w, h);

  // Subtle interior display shelves & silhouettes
  ctx.fillStyle = 'rgba(34, 20, 16, 0.62)';
  ctx.fillRect(0, h * 0.68, w, h * 0.32); // Lower counter
  ctx.fillStyle = 'rgba(54, 32, 22, 0.55)';
  ctx.fillRect(16, h * 0.44, w - 32, 8);  // Mid shelf
  ctx.fillRect(16, h * 0.28, w - 32, 6);  // Upper shelf

  // Warm hanging pendant lamp pools
  for (let i = 0; i < 4; i++) {
    const lx = (i + 0.5) * (w / 4);
    const ly = h * 0.25;
    const g = ctx.createRadialGradient(lx, ly, 4, lx, ly, 68);
    g.addColorStop(0, 'rgba(255, 240, 198, 0.95)');
    g.addColorStop(0.35, 'rgba(255, 190, 108, 0.52)');
    g.addColorStop(1, 'rgba(255, 160, 80, 0)');
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(lx, ly, 68, 0, Math.PI * 2);
    ctx.fill();

    // Lamp cord & shade
    ctx.fillStyle = '#1b1614';
    ctx.fillRect(lx - 1.5, 0, 3, ly - 10);
    ctx.beginPath();
    ctx.moveTo(lx - 16, ly);
    ctx.lineTo(lx + 16, ly);
    ctx.lineTo(lx + 8, ly - 14);
    ctx.lineTo(lx - 8, ly - 14);
    ctx.closePath();
    ctx.fill();
  }

  // Crisp dark bronze storefront mullions & transom bar
  ctx.fillStyle = '#191d24';
  ctx.fillRect(0, 0, w, 12);
  ctx.fillRect(0, h - 14, w, 14);
  ctx.fillRect(0, h * 0.20, w, 6);
  for (let i = 0; i <= 4; i++) {
    ctx.fillRect(i * (w / 4) - 5, 0, 10, h);
  }

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

/**
 * Warm lived-in upper-floor window texture with curtains, interior lamp glow,
 * subtle bookshelf silhouettes, and cross-mullions (eliminates flat cream boxes).
 */
export function createUpperWindowTexture(tint = '#ffcf86') {
  const w = 128;
  const h = 192;
  const c = makeCanvas(w, h);
  const ctx = c.getContext('2d');

  // Cozy warm room gradient (darker ceiling, warm amber center-lower)
  const g = ctx.createLinearGradient(0, 0, 0, h);
  g.addColorStop(0.0, '#3a2722');
  g.addColorStop(0.28, '#9b643b');
  g.addColorStop(0.68, tint);
  g.addColorStop(1.0, '#4a2e20');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, w, h);

  // Soft interior table lamp radial glow
  const lg = ctx.createRadialGradient(w * 0.56, h * 0.62, 4, w * 0.56, h * 0.62, 54);
  lg.addColorStop(0, 'rgba(255, 244, 214, 0.92)');
  lg.addColorStop(0.5, 'rgba(255, 198, 122, 0.42)');
  lg.addColorStop(1, 'rgba(255, 180, 90, 0)');
  ctx.fillStyle = lg;
  ctx.fillRect(0, 0, w, h);

  // Side drapes / curtains for realistic residential depth
  ctx.fillStyle = 'rgba(26, 22, 34, 0.55)';
  ctx.fillRect(0, 0, 18, h);
  ctx.fillRect(w - 18, 0, 18, h);

  // Subtle interior silhouette (plant/shelf) at bottom
  ctx.fillStyle = 'rgba(28, 18, 18, 0.52)';
  ctx.fillRect(14, h * 0.78, w - 28, h * 0.22);

  // Crisp dark bronze cross-mullions
  ctx.fillStyle = '#181c24';
  ctx.fillRect(w * 0.5 - 3, 0, 6, h);
  ctx.fillRect(0, h * 0.36 - 3, w, 6);

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

/**
 * Soft radial additive glow halo texture for street lamps, lanterns, and spire crown.
 */
export function createGlowSpriteTexture(innerHex = '#ffe2a8', midHex = '#ff9f4d') {
  const size = 128;
  const c = makeCanvas(size, size);
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(size / 2, size / 2, 2, size / 2, size / 2, size / 2);
  g.addColorStop(0.0, innerHex);
  g.addColorStop(0.28, midHex);
  g.addColorStop(0.65, 'rgba(255, 140, 70, 0.14)');
  g.addColorStop(1.0, 'rgba(0, 0, 0, 0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, size, size);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

/**
 * Hand-painted Arcane/stylized plaster-over-brick masonry texture:
 * warm painterly brush strokes, exposed weathered brick patches, cool shadow patina.
 */
export function createPainterlyPlasterTexture(baseHex = '#8c6958') {
  const size = 512;
  const rng = mulberry32(8842);
  const c = makeCanvas(size, size);
  const ctx = c.getContext('2d');

  // Rich base wash
  ctx.fillStyle = baseHex;
  ctx.fillRect(0, 0, size, size);

  // Broad painterly brush strokes (warm ochre + muted rose + cool slate undertones)
  const tones = [
    'rgba(182, 132, 98, 0.24)',
    'rgba(130, 88, 76, 0.24)',
    'rgba(74, 88, 128, 0.16)',
    'rgba(218, 174, 132, 0.18)',
  ];
  for (let i = 0; i < 240; i++) {
    ctx.fillStyle = tones[Math.floor(rng() * tones.length)];
    const x = rng() * size;
    const y = rng() * size;
    const bw = 28 + rng() * 90;
    const bh = 12 + rng() * 44;
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate((rng() - 0.5) * 0.35);
    ctx.fillRect(-bw / 2, -bh / 2, bw, bh);
    ctx.restore();
  }

  // Exposed weathered terracotta brick clusters peeking through plaster
  const patches = [
    { x: 95, y: 140, w: 120, h: 90 },
    { x: 330, y: 310, w: 140, h: 105 },
    { x: 180, y: 390, w: 110, h: 80 },
  ];
  for (const p of patches) {
    for (let ry = p.y; ry < p.y + p.h; ry += 16) {
      const off = ((ry / 16) % 2) * 18;
      for (let rx = p.x; rx < p.x + p.w; rx += 36) {
        if (rng() < 0.32) continue;
        ctx.fillStyle = rng() > 0.5 ? 'rgba(136, 72, 58, 0.72)' : 'rgba(104, 56, 48, 0.68)';
        ctx.fillRect(rx + off, ry, 32, 13);
        ctx.strokeStyle = 'rgba(38, 28, 34, 0.45)';
        ctx.strokeRect(rx + off, ry, 32, 13);
      }
    }
  }

  // Soft vertical AO & rain-weathering gradient (darker at top eave and damp base)
  const ao = ctx.createLinearGradient(0, 0, 0, size);
  ao.addColorStop(0.0, 'rgba(20, 28, 52, 0.36)');
  ao.addColorStop(0.22, 'rgba(20, 28, 52, 0.0)');
  ao.addColorStop(0.78, 'rgba(20, 28, 52, 0.0)');
  ao.addColorStop(1.0, 'rgba(16, 22, 42, 0.42)');
  ctx.fillStyle = ao;
  ctx.fillRect(0, 0, size, size);

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(1.5, 1.5);
  tex.anisotropy = 4;
  return tex;
}

/**
 * Overlapping stylized blue-slate roof shingles with cobalt painterly highlights.
 */
export function createSlateRoofTexture() {
  const size = 256;
  const rng = mulberry32(5519);
  const c = makeCanvas(size, size);
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#243554';
  ctx.fillRect(0, 0, size, size);

  const shW = 32;
  const shH = 24;
  for (let row = 0; row < size / shH + 1; row++) {
    const off = (row % 2) * (shW * 0.5);
    for (let x = -shW; x < size + shW; x += shW) {
      const shade = Math.floor((rng() - 0.5) * 32);
      ctx.fillStyle = `rgb(${38 + shade}, ${58 + shade}, ${92 + shade})`;
      ctx.fillRect(x + off + 1, row * shH + 1, shW - 2, shH - 2);
      // Soft moonlight highlight along bottom shingle edge
      ctx.fillStyle = 'rgba(130, 172, 235, 0.16)';
      ctx.fillRect(x + off + 2, row * shH + shH - 4, shW - 4, 2);
      ctx.strokeStyle = 'rgba(10, 16, 30, 0.55)';
      ctx.strokeRect(x + off, row * shH, shW, shH);
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(3, 3);
  tex.anisotropy = 4;
  return tex;
}

/**
 * Organic wet-puddle mask texture (white = mirror puddle, black = dry matte cobblestone)
 * for the Planar Wet-Puddle Reflector along Main Street & Central Plaza.
 */
export function createPuddleMaskTexture() {
  const w = 512;
  const h = 512;
  const c = makeCanvas(w, h);
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#000000';
  ctx.fillRect(0, 0, w, h);

  // Place generous organic rain puddles along Main Street & in front of Hero Corner / Plaza
  const blobs = [
    { x: 256, y: 345, rx: 135, ry: 78, rot: 0.08 }, // Main Street foreground puddle
    { x: 185, y: 245, rx: 115, ry: 68, rot: -0.18 }, // Hero Corner emerald reflection puddle!
    { x: 320, y: 205, rx: 110, ry: 62, rot: 0.22 }, // Plaza & Fish reflection puddle
    { x: 240, y: 120, rx: 95, ry: 55, rot: -0.10 }, // North Plaza puddle
    { x: 295, y: 425, rx: 95, ry: 48, rot: 0.14 },  // South entrance puddle
  ];
  for (const b of blobs) {
    ctx.save();
    ctx.translate(b.x, b.y);
    ctx.rotate(b.rot);
    ctx.scale(1, b.ry / b.rx);
    const g = ctx.createRadialGradient(0, 0, b.rx * 0.28, 0, 0, b.rx);
    g.addColorStop(0.0, 'rgba(255,255,255,0.96)');
    g.addColorStop(0.62, 'rgba(220,220,220,0.82)');
    g.addColorStop(0.86, 'rgba(90,90,90,0.32)');
    g.addColorStop(1.0, 'rgba(0,0,0,0)');
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(0, 0, b.rx, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.ClampToEdgeWrapping;
  return tex;
}
