import * as THREE from 'three';
import { createRibbonFlowTexture } from './textures.js';

/**
 * 1. SKY NEON FISH (空中霓虹鱼)
 * Glides smoothly along a closed 3D spline above Main Street & Plaza,
 * avoiding all buildings, slowing & pausing cleanly at Ground Dock and 2F Dock.
 */
export class SkyFishController {
  constructor(scene, fishModel) {
    this.root = new THREE.Group();
    this.root.name = 'SkyNeonFish';
    this.model = fishModel;
    // Blender model faces +Y (which glTF exports along -Z); align +Z forward for lookAt
    this.model.rotation.y = Math.PI;
    this.root.add(this.model);
    scene.add(this.root);

    // Find articulated Blender pivots for organic swimming motion
    this.tailPivot = this.model.getObjectByName('TailFinPivot');
    this.leftFin = this.model.getObjectByName('LeftFinPivot');
    this.rightFin = this.model.getObjectByName('RightFinPivot');

    // Soft teal-gold magic glow around the fish
    this.light = new THREE.PointLight(0x36e6d8, 3.2, 16, 1.5);
    this.light.position.set(0, -0.3, 0);
    this.root.add(this.light);

    // Smooth closed loop above Main Street, docking cleanly at:
    //   Station 0 (t ≈ 0.0): Ground Boarding Dock (East Main Street, X=3.1, Y=2.1, Z=7.5)
    //   Station 1 (t ≈ 0.5): 2F Walkway Boarding Dock (West 2F, X=-4.1, Y=5.15, Z=-1.5)
    this.curve = new THREE.CatmullRomCurve3(
      [
        new THREE.Vector3(3.0, 2.05, 7.5),    // t = 0.00  Station 0 (Ground Dock)
        new THREE.Vector3(2.8, 3.6, 1.5),     // rising gracefully over plaza approach
        new THREE.Vector3(1.2, 6.4, -3.8),    // sweeping curve above plaza
        new THREE.Vector3(-2.6, 5.9, -4.5),   // curving toward West 2F dock
        new THREE.Vector3(-4.0, 5.15, -1.5),  // t ≈ 0.50  Station 1 (2F Dock)
        new THREE.Vector3(-3.2, 6.2, 6.0),    // gliding South above Main Street
        new THREE.Vector3(0.0, 4.8, 12.2),    // wide south turn over Main Street
        new THREE.Vector3(2.8, 2.9, 11.2),    // descending smoothly into Ground Dock
      ],
      true,
      'centripetal',
      0.5
    );

    this.stations = [
      {
        id: 0,
        t: 0.0,
        name: '主街一层鱼站',
        dockPos: new THREE.Vector3(4.6, 0, 7.5),
        disembarkPos: new THREE.Vector3(4.5, 0, 7.5),
      },
      {
        id: 1,
        t: 0.5,
        name: '二层连廊鱼站',
        dockPos: new THREE.Vector3(-6.4, 4.2, -1.5),
        disembarkPos: new THREE.Vector3(-6.4, 4.2, -1.5),
      },
    ];

    this.t = 0.0;
    this.baseSpeed = 0.042; // ~24s full scenic loop
    this.dwellTimer = 3.5;  // Starts paused briefly at Ground Dock so players can board right away
    this.currentStation = 0;
    this.swimPhase = 0;
    this.playerRiding = false;
    this.currentSpeed = 0;

    this._pos = new THREE.Vector3();
    this._ahead = new THREE.Vector3();
    this._ahead2 = new THREE.Vector3();
    this._saddleWorld = new THREE.Vector3();

    this._applyPose(0.016);
  }

  _wrapDist(a, b) {
    let d = Math.abs(a - b);
    return Math.min(d, 1 - d);
  }

  update(dt) {
    // Check station docking slowdown / dwell
    let nearStation = -1;
    let speedFactor = 1.0;

    for (const st of this.stations) {
      const d = this._wrapDist(this.t, st.t);
      if (d < 0.065) {
        speedFactor = Math.min(speedFactor, THREE.MathUtils.lerp(0.24, 1.0, d / 0.065));
      }
      if (d < 0.008) {
        nearStation = st.id;
      }
    }

    if (this.dwellTimer > 0) {
      this.dwellTimer -= dt;
      this.currentSpeed = 0;
      if (this.dwellTimer <= 0) {
        // Nudge slightly past station point so it departs cleanly
        this.t = (this.t + 0.011) % 1.0;
        this.currentStation = -1;
      }
    } else {
      const step = this.baseSpeed * speedFactor * dt;
      this.currentSpeed = speedFactor;
      this.t = (this.t + step) % 1.0;
      if (nearStation !== -1 && nearStation !== this.currentStation) {
        this.currentStation = nearStation;
        this.dwellTimer = 4.2; // Comfortable boarding & disembarking pause
      }
    }

    this._applyPose(dt);
  }

  _applyPose(dt) {
    const swimRate = this.dwellTimer > 0 ? 2.2 : 5.2;
    this.swimPhase += dt * swimRate;

    this.curve.getPointAt(this.t, this._pos);
    this.curve.getPointAt((this.t + 0.015) % 1.0, this._ahead);
    this.curve.getPointAt((this.t + 0.035) % 1.0, this._ahead2);

    // Subtle organic hover float
    this._pos.y += Math.sin(this.swimPhase * 0.7) * 0.08;
    this.root.position.copy(this._pos);
    this.root.lookAt(this._ahead);

    // Compute natural turn banking (roll)
    const dir1 = this._ahead.clone().sub(this._pos).normalize();
    const dir2 = this._ahead2.clone().sub(this._ahead).normalize();
    const crossY = dir1.x * dir2.z - dir1.z * dir2.x;
    const bank = THREE.MathUtils.clamp(crossY * 2.4, -0.28, 0.28);
    this.model.rotation.z = THREE.MathUtils.lerp(this.model.rotation.z, bank, Math.min(1, dt * 4));
    // Gentle body sway coordinated with tail
    this.model.rotation.y = Math.PI + Math.sin(this.swimPhase) * 0.055;

    if (this.tailPivot) {
      this.tailPivot.rotation.y = Math.sin(this.swimPhase - 0.6) * (this.dwellTimer > 0 ? 0.22 : 0.44);
    }
    if (this.leftFin) {
      this.leftFin.rotation.z = Math.sin(this.swimPhase * 0.9) * 0.28;
    }
    if (this.rightFin) {
      this.rightFin.rotation.z = -Math.sin(this.swimPhase * 0.9) * 0.28;
    }
  }

  getSaddleWorldPosition(target = new THREE.Vector3()) {
    // Saddle deck sits neatly atop the fish spine at local (0, 1.06, -0.35)
    target.set(0, 1.06, 0.2).applyMatrix4(this.root.matrixWorld);
    return target;
  }

  getNearestDockedStation() {
    for (const st of this.stations) {
      if (this._wrapDist(this.t, st.t) < 0.055) return st;
    }
    return null;
  }

  canBoard(playerPos) {
    if (this.playerRiding) return false;
    const st = this.getNearestDockedStation();
    if (!st) return false;
    const dist = playerPos.distanceTo(st.dockPos);
    return dist < 4.2 && Math.abs(playerPos.y - st.dockPos.y) < 1.8;
  }

  getDisembarkStation() {
    return this.getNearestDockedStation();
  }
}

/**
 * 2. BOUNCE FLOWER (广场弹跳花)
 * Placed in Central Plaza (1.5, 0, -5.5), launches player along a deterministic
 * smooth parabolic arc onto the West 2F Walkway (-6.6, 4.2, -5.5).
 */
export class BounceFlowerController {
  constructor(scene, flowerModel) {
    this.position = new THREE.Vector3(1.5, 0, -5.5);
    this.launchStart = new THREE.Vector3(1.5, 0.92, -5.5);
    this.landingTarget = new THREE.Vector3(-6.6, 4.2, -5.5);
    this.apexY = 7.45;

    this.root = new THREE.Group();
    this.root.name = 'PlazaBounceFlower';
    this.root.position.copy(this.position);
    this.root.add(flowerModel);
    scene.add(this.root);

    this.padPivot = flowerModel.getObjectByName('CenterPadPivot');
    this.petals = [];
    for (let i = 0; i < 8; i++) {
      const p = flowerModel.getObjectByName(`PetalPivot_${i}`);
      if (p) {
        this.petals.push({ obj: p, baseRotZ: p.rotation.z, baseRotX: p.rotation.x });
      }
    }

    // Soft coral-gold glow
    this.light = new THREE.PointLight(0xff8e72, 2.8, 12, 1.5);
    this.light.position.set(0, 1.4, 0);
    this.root.add(this.light);

    // Subtle visual landing ring on the 2F Walkway so destination is unmistakably clear
    const ringGeo = new THREE.RingGeometry(0.68, 0.92, 28);
    ringGeo.rotateX(-Math.PI / 2);
    const ringMat = new THREE.MeshBasicMaterial({
      color: 0x36e6d8,
      transparent: true,
      opacity: 0.65,
      side: THREE.DoubleSide,
    });
    this.landingRing = new THREE.Mesh(ringGeo, ringMat);
    this.landingRing.position.set(this.landingTarget.x, this.landingTarget.y + 0.04, this.landingTarget.z);
    scene.add(this.landingRing);

    // Subtle dotted arc guide spheres showing the flight path
    this.arcDots = [];
    const dotGeo = new THREE.SphereGeometry(0.08, 8, 8);
    const dotMat = new THREE.MeshBasicMaterial({ color: 0xffd584, transparent: true, opacity: 0.55 });
    for (let i = 1; i <= 7; i++) {
      const u = i / 8;
      const pos = this.sampleFlightPosition(u);
      const dot = new THREE.Mesh(dotGeo, dotMat);
      dot.position.copy(pos);
      scene.add(dot);
      this.arcDots.push({ mesh: dot, u });
    }

    this.state = 'idle'; // 'idle' | 'charging' | 'launching' | 'recovering'
    this.timer = 0;
    this.idleTime = 0;
    this.onFlightComplete = null;
  }

  sampleFlightPosition(u, target = new THREE.Vector3()) {
    // Quadratic Bezier curve with elevated apex for smooth, readable arc
    const midX = (this.launchStart.x + this.landingTarget.x) * 0.5;
    const midZ = (this.launchStart.z + this.landingTarget.z) * 0.5;
    const inv = 1 - u;
    target.set(
      inv * inv * this.launchStart.x + 2 * inv * u * midX + u * u * this.landingTarget.x,
      inv * inv * this.launchStart.y + 2 * inv * u * this.apexY + u * u * this.landingTarget.y,
      inv * inv * this.launchStart.z + 2 * inv * u * midZ + u * u * this.landingTarget.z
    );
    return target;
  }

  canTrigger(playerPos) {
    if (this.state !== 'idle') return false;
    return playerPos.distanceTo(this.position) < 2.85 && playerPos.y < 1.6;
  }

  trigger(onComplete) {
    if (this.state !== 'idle') return false;
    this.state = 'charging';
    this.timer = 0;
    this.onFlightComplete = onComplete;
    return true;
  }

  /**
   * Updates flower animation & returns current player flight position if launching.
   */
  update(dt) {
    this.idleTime += dt;
    // Animate subtle landing ring pulse & arc guide beads
    const pulse = 1 + Math.sin(this.idleTime * 2.8) * 0.08;
    this.landingRing.scale.set(pulse, 1, pulse);
    for (const d of this.arcDots) {
      d.mesh.position.y =
        this.sampleFlightPosition(d.u).y + Math.sin(this.idleTime * 3.0 - d.u * 6.0) * 0.10;
    }

    let petalOpen = Math.sin(this.idleTime * 1.8) * 0.08;
    let padLift = Math.sin(this.idleTime * 1.8) * 0.04;
    let flightPos = null;

    if (this.state === 'charging') {
      this.timer += dt;
      const p = Math.min(1, this.timer / 0.30);
      petalOpen = -0.35 * p; // Petals curl inward to build spring tension
      padLift = -0.22 * p;
      this.light.intensity = 2.8 + p * 3.0;
      flightPos = this.launchStart.clone().add(new THREE.Vector3(0, padLift, 0));
      if (p >= 1) {
        this.state = 'launching';
        this.timer = 0;
      }
    } else if (this.state === 'launching') {
      this.timer += dt;
      const u = Math.min(1, this.timer / 1.15);
      // Smooth ease-in-out along flight arc
      const smoothU = u * u * (3 - 2 * u);
      flightPos = this.sampleFlightPosition(smoothU);
      const bloom = Math.sin(Math.min(1, u * 2.5) * Math.PI * 0.5);
      petalOpen = 0.58 * bloom;
      padLift = 0.34 * Math.sin(Math.min(1, u * 3.0) * Math.PI);
      this.light.intensity = 5.5 - u * 2.5;

      if (u >= 1) {
        this.state = 'recovering';
        this.timer = 0;
        if (this.onFlightComplete) {
          this.onFlightComplete(this.landingTarget.clone());
          this.onFlightComplete = null;
        }
      }
    } else if (this.state === 'recovering') {
      this.timer += dt;
      const p = Math.min(1, this.timer / 0.65);
      petalOpen = 0.58 * (1 - p);
      padLift = 0;
      this.light.intensity = 2.8;
      if (p >= 1) {
        this.state = 'idle';
        this.timer = 0;
      }
    } else {
      this.light.intensity = 2.6 + Math.sin(this.idleTime * 2.2) * 0.35;
    }

    if (this.padPivot) {
      this.padPivot.position.y = 0.88 + padLift;
    }
    for (const p of this.petals) {
      p.obj.rotation.z = p.baseRotZ;
      // Rotate radially outward around local Z/X axis depending on glTF Y-up conversion
      p.obj.rotation.x = p.baseRotX;
      p.obj.scale.set(1 + petalOpen * 0.22, 1 + petalOpen * 0.14, 1 + petalOpen * 0.22);
    }

    return flightPos;
  }
}

/**
 * 3. LUMINOUS RIBBON BRIDGE (发光长带)
 * Arched glowing sky-ribbon spanning Main Street between West 2F Walkway (Y=4.2)
 * and East 2F Gallery (Y=4.6). Visual shimmer is decoupled from rock-solid walkway collision,
 * and footsteps trigger a traveling luminous ripple beneath the player!
 */
export class LuminousRibbonController {
  constructor(scene, collision) {
    this.collision = collision;
    this.rb = collision.ribbon;
    this.group = new THREE.Group();
    this.group.name = 'LuminousRibbonBridge';

    this.flowTex = createRibbonFlowTexture();

    // Build smoothly arched 3D ribbon with genuine cross-section thickness (0.14m) & cambered edges
    const segsX = 40;
    const width = this.rb.halfWidth * 2;
    const len = this.rb.maxX - this.rb.minX;
    const geo = new THREE.BoxGeometry(len, 0.14, width, segsX, 1, 6);

    const pos = geo.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      const lx = pos.getX(i);
      const ly = pos.getY(i);
      const lz = pos.getZ(i);
      const wx = lx + (this.rb.minX + this.rb.maxX) * 0.5;
      const wy = collision.getRibbonY(wx);
      // Subtle transverse camber (edges gently curl +0.05m for silk-bridge silhouette)
      const edgeNorm = Math.abs(lz) / this.rb.halfWidth;
      const camber = edgeNorm * edgeNorm * 0.055;
      pos.setY(i, wy + ly - 0.07 + camber);
    }
    geo.computeVertexNormals();

    this.ribbonMat = new THREE.MeshStandardMaterial({
      map: this.flowTex,
      emissive: new THREE.Color(0x28ded2),
      emissiveMap: this.flowTex,
      emissiveIntensity: 1.45,
      roughness: 0.14,
      metalness: 0.16,
      transparent: true,
      opacity: 0.90,
    });

    this.mesh = new THREE.Mesh(geo, this.ribbonMat);
    this.mesh.position.set((this.rb.minX + this.rb.maxX) * 0.5, 0, this.rb.centerZ);
    this.group.add(this.mesh);

    // Underside delicate bronze-and-gold structural spine ribs (architectural elegance from street view!)
    const ribMat = new THREE.MeshStandardMaterial({ color: 0x262220, roughness: 0.30, metalness: 0.85 });
    for (let r = 1; r <= 7; r++) {
      const rx = THREE.MathUtils.lerp(this.rb.minX, this.rb.maxX, r / 8);
      const ry = collision.getRibbonY(rx);
      const rib = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.07, width + 0.10), ribMat);
      rib.position.set(rx, ry - 0.14, this.rb.centerZ);
      this.group.add(rib);
    }

    // Dual braided luminous edge guide rails (clear in both 3rd-person and oblique overview)
    for (const side of [-1, 1]) {
      const pts = [];
      for (let i = 0; i <= 24; i++) {
        const t = i / 24;
        const x = THREE.MathUtils.lerp(this.rb.minX, this.rb.maxX, t);
        const y = collision.getRibbonY(x) + 0.09;
        pts.push(new THREE.Vector3(x, y, this.rb.centerZ + side * (this.rb.halfWidth - 0.04)));
      }
      const railCurve = new THREE.CatmullRomCurve3(pts);
      const railGeo = new THREE.TubeGeometry(railCurve, 32, 0.055, 8, false);
      const railMat = new THREE.MeshBasicMaterial({ color: side === -1 ? 0x52f2e8 : 0xffcb7a });
      this.group.add(new THREE.Mesh(railGeo, railMat));
    }

    // Entry/exit glowing threshold arches connecting seamlessly to 2F decks
    const anchorMat = new THREE.MeshStandardMaterial({
      color: 0x1c2434,
      roughness: 0.35,
      metalness: 0.8,
    });
    const anchorGlowMat = new THREE.MeshBasicMaterial({ color: 0x4df2e6 });
    for (const [ax, ay] of [[this.rb.minX, this.rb.yStart], [this.rb.maxX, this.rb.yEnd]]) {
      for (const side of [-1, 1]) {
        const post = new THREE.Mesh(new THREE.BoxGeometry(0.24, 1.35, 0.24), anchorMat);
        post.position.set(ax, ay + 0.65, this.rb.centerZ + side * (this.rb.halfWidth + 0.08));
        this.group.add(post);
        const cap = new THREE.Mesh(new THREE.SphereGeometry(0.14, 10, 8), anchorGlowMat);
        cap.position.set(ax, ay + 1.38, this.rb.centerZ + side * (this.rb.halfWidth + 0.08));
        this.group.add(cap);
      }
    }

    // Interactive luminous footstep ripple & localized light when player walks across
    const rippleGeo = new THREE.RingGeometry(0.22, 0.78, 24);
    rippleGeo.rotateX(-Math.PI / 2);
    this.rippleMat = new THREE.MeshBasicMaterial({
      color: 0xffe49e,
      transparent: true,
      opacity: 0.0,
      side: THREE.DoubleSide,
      depthWrite: false,
    });
    this.rippleMesh = new THREE.Mesh(rippleGeo, this.rippleMat);
    this.group.add(this.rippleMesh);

    this.stepLight = new THREE.PointLight(0x52f2e8, 0, 8, 1.6);
    this.group.add(this.stepLight);

    scene.add(this.group);
    this.time = 0;
  }

  update(dt, playerPos) {
    this.time += dt;
    this.flowTex.offset.x = -(this.time * 0.26) % 1;

    const onRibbon = this.collision.isOnRibbon(playerPos.x, playerPos.z, playerPos.y);
    if (onRibbon) {
      const ry = this.collision.getRibbonY(playerPos.x);
      this.rippleMesh.position.set(playerPos.x, ry + 0.06, playerPos.z);
      const pulse = 0.85 + Math.sin(this.time * 6.5) * 0.22;
      this.rippleMesh.scale.set(pulse, 1, pulse);
      this.rippleMat.opacity = THREE.MathUtils.lerp(this.rippleMat.opacity, 0.85, dt * 8);
      this.ribbonMat.emissiveIntensity = THREE.MathUtils.lerp(this.ribbonMat.emissiveIntensity, 2.25, dt * 6);
      this.stepLight.position.set(playerPos.x, ry + 0.65, playerPos.z);
      this.stepLight.intensity = THREE.MathUtils.lerp(this.stepLight.intensity, 3.2, dt * 8);
    } else {
      this.rippleMat.opacity = THREE.MathUtils.lerp(this.rippleMat.opacity, 0.0, dt * 6);
      this.ribbonMat.emissiveIntensity = THREE.MathUtils.lerp(
        this.ribbonMat.emissiveIntensity,
        1.45 + Math.sin(this.time * 1.6) * 0.15,
        dt * 4
      );
      this.stepLight.intensity = THREE.MathUtils.lerp(this.stepLight.intensity, 0.0, dt * 6);
    }
  }
}
