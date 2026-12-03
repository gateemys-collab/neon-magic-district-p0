import * as THREE from 'three';

/**
 * Ambient city life:
 * - Distant elevated neon tram gliding smoothly along the far viaduct
 * - Gently swaying hanging lanterns in the Side Alley
 * - Slowly breathing neon sign accents (never harsh strobing)
 * - Soft floating magic motes near Plaza and Transit hubs
 */
export class AmbientSystem {
  constructor(scene, quality = 'high') {
    this.scene = scene;
    this.time = 0;
    this.swayLanterns = [];
    this.breathingSigns = [];

    // 1. Distant Elevated Neon Tram (fixed viaduct track at Z = -39, Y = 11.4)
    this.tram = new THREE.Group();
    const tramBodyMat = new THREE.MeshStandardMaterial({ color: 0x1a2438, roughness: 0.4, metalness: 0.6 });
    const tramWinMat = new THREE.MeshBasicMaterial({ color: 0xffd78a });
    const tramTrimMat = new THREE.MeshBasicMaterial({ color: 0x36e6d8 });
    for (let car = 0; car < 3; car++) {
      const cx = (car - 1) * 5.2;
      const body = new THREE.Mesh(new THREE.BoxGeometry(4.6, 1.55, 1.6), tramBodyMat);
      body.position.set(cx, 0, 0);
      this.tram.add(body);
      const win = new THREE.Mesh(new THREE.BoxGeometry(4.2, 0.52, 1.66), tramWinMat);
      win.position.set(cx, 0.18, 0);
      this.tram.add(win);
      const stripe = new THREE.Mesh(new THREE.BoxGeometry(4.65, 0.12, 1.65), tramTrimMat);
      stripe.position.set(cx, -0.45, 0);
      this.tram.add(stripe);
    }
    this.tram.position.set(-40, 11.6, -39);
    scene.add(this.tram);

    // Viaduct bridge beam supporting the distant tram
    const viaduct = new THREE.Mesh(
      new THREE.BoxGeometry(110, 0.9, 2.4),
      new THREE.MeshStandardMaterial({ color: 0x141b2b, roughness: 0.8 })
    );
    viaduct.position.set(0, 10.4, -39);
    scene.add(viaduct);

    // 2. Subtle floating magic motes (Points with soft count controlled by quality)
    const count = quality === 'high' ? 90 : 38;
    const positions = new Float32Array(count * 3);
    const colors = new Float32Array(count * 3);
    this.moteSeeds = new Float32Array(count);

    const palette = [
      new THREE.Color(0x4cf0e2),
      new THREE.Color(0xffc978),
      new THREE.Color(0xff7e86),
    ];

    for (let i = 0; i < count; i++) {
      // Concentrate around Main Street, Plaza, and Ribbon Bridge
      positions[i * 3 + 0] = (Math.random() - 0.5) * 20;
      positions[i * 3 + 1] = 1.2 + Math.random() * 8.5;
      positions[i * 3 + 2] = -14 + Math.random() * 28;
      const c = palette[i % palette.length];
      colors[i * 3 + 0] = c.r;
      colors[i * 3 + 1] = c.g;
      colors[i * 3 + 2] = c.b;
      this.moteSeeds[i] = Math.random() * Math.PI * 2;
    }

    const pGeo = new THREE.BufferGeometry();
    pGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    pGeo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    this.moteGeo = pGeo;

    const pMat = new THREE.PointsMaterial({
      size: 0.16,
      vertexColors: true,
      transparent: true,
      opacity: 0.72,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    });
    this.motes = new THREE.Points(pGeo, pMat);
    scene.add(this.motes);
  }

  registerLantern(obj, phase = 0) {
    this.swayLanterns.push({ obj, phase });
  }

  registerBreathingSign(mat, baseIntensity = 1.25, phase = 0) {
    this.breathingSigns.push({ mat, baseIntensity, phase });
  }

  update(dt) {
    this.time += dt;

    // Distant tram glides smoothly across the horizon (-55 -> +55)
    this.tram.position.x = -55 + ((this.time * 7.5) % 110);

    // Gentle side-alley lantern breeze sway
    for (const l of this.swayLanterns) {
      l.obj.rotation.z = Math.sin(this.time * 1.45 + l.phase) * 0.08;
      l.obj.rotation.x = Math.cos(this.time * 1.1 + l.phase) * 0.04;
    }

    // Slow, warm breathing neon glow (never harsh flicker)
    for (const s of this.breathingSigns) {
      s.mat.emissiveIntensity = s.baseIntensity + Math.sin(this.time * 1.15 + s.phase) * 0.18;
    }

    // Gentle upward float of magic motes
    const pos = this.moteGeo.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      let y = pos.getY(i) + dt * 0.18;
      if (y > 9.8) y = 1.1;
      pos.setY(i, y);
      const x = pos.getX(i) + Math.sin(this.time * 0.9 + this.moteSeeds[i]) * dt * 0.08;
      pos.setX(i, x);
    }
    pos.needsUpdate = true;
  }

  getTramProximity(playerPos) {
    const d = playerPos.distanceTo(this.tram.position);
    return Math.max(0, 1 - d / 60);
  }
}
