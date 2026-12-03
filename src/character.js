import * as THREE from 'three';

/**
 * Stylized-realistic proportioned traveler (~1.72m tall) matching doors,
 * stairs, and railings, with warm coat + subtle cyan-amber readability at night.
 */
export class PlayerCharacter {
  constructor() {
    this.group = new THREE.Group();
    this.group.name = 'PlayerCharacter';

    this.bodyPivot = new THREE.Group();
    this.group.add(this.bodyPivot);

    const mCoat = new THREE.MeshStandardMaterial({ color: 0xd9b894, roughness: 0.72, metalness: 0.04 });
    const mInner = new THREE.MeshStandardMaterial({ color: 0x263246, roughness: 0.65 });
    const mPants = new THREE.MeshStandardMaterial({ color: 0x1e2636, roughness: 0.78 });
    const mBoots = new THREE.MeshStandardMaterial({ color: 0x2a1d17, roughness: 0.55 });
    const mSkin = new THREE.MeshStandardMaterial({ color: 0xf0c9ad, roughness: 0.62 });
    const mHair = new THREE.MeshStandardMaterial({ color: 0x25202b, roughness: 0.58 });
    const mScarf = new THREE.MeshStandardMaterial({
      color: 0x35d6c9,
      emissive: 0x1da89e,
      emissiveIntensity: 0.55,
      roughness: 0.45,
    });
    const mLantern = new THREE.MeshStandardMaterial({
      color: 0xffd78a,
      emissive: 0xffb84d,
      emissiveIntensity: 2.2,
      roughness: 0.2,
    });

    // Legs (pivoted at hip Y = 0.84)
    this.legL = this._makeLimb(0.13, 0.76, mPants, mBoots);
    this.legL.position.set(-0.11, 0.84, 0);
    this.legR = this._makeLimb(0.13, 0.76, mPants, mBoots);
    this.legR.position.set(0.11, 0.84, 0);
    this.bodyPivot.add(this.legL, this.legR);

    // Torso & tailored warm coat
    const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.23, 0.62, 12), mCoat);
    torso.position.y = 1.12;
    torso.castShadow = true;
    this.bodyPivot.add(torso);

    const coatSkirt = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.27, 0.34, 12), mCoat);
    coatSkirt.position.y = 0.78;
    coatSkirt.castShadow = true;
    this.bodyPivot.add(coatSkirt);

    const vest = new THREE.Mesh(new THREE.BoxGeometry(0.20, 0.46, 0.28), mInner);
    vest.position.set(0, 1.14, 0.05);
    this.bodyPivot.add(vest);

    // Luminous teal scarf for crisp night readability
    const scarf = new THREE.Mesh(new THREE.TorusGeometry(0.155, 0.048, 8, 16), mScarf);
    scarf.rotation.x = Math.PI / 2;
    scarf.position.y = 1.41;
    this.bodyPivot.add(scarf);

    const scarfTail = new THREE.Mesh(new THREE.BoxGeometry(0.10, 0.32, 0.04), mScarf);
    scarfTail.position.set(-0.08, 1.24, -0.17);
    scarfTail.rotation.x = 0.24;
    this.bodyPivot.add(scarfTail);

    // Small glowing waist charm lantern (casts soft personal readability glow)
    const charm = new THREE.Mesh(new THREE.OctahedronGeometry(0.065, 0), mLantern);
    charm.position.set(0.22, 0.94, -0.08);
    this.bodyPivot.add(charm);

    // Arms (pivoted at shoulder Y = 1.36)
    this.armL = this._makeArm(mCoat, mSkin);
    this.armL.position.set(-0.24, 1.36, 0);
    this.armR = this._makeArm(mCoat, mSkin);
    this.armR.position.set(0.24, 1.36, 0);
    this.bodyPivot.add(this.armL, this.armR);

    // Head & hair
    this.head = new THREE.Group();
    this.head.position.set(0, 1.56, 0);
    const skull = new THREE.Mesh(new THREE.SphereGeometry(0.145, 14, 12), mSkin);
    skull.castShadow = true;
    this.head.add(skull);

    const hairCap = new THREE.Mesh(new THREE.SphereGeometry(0.156, 14, 10, 0, Math.PI * 2, 0, Math.PI * 0.62), mHair);
    hairCap.position.y = 0.02;
    this.head.add(hairCap);

    const hairBack = new THREE.Mesh(new THREE.BoxGeometry(0.25, 0.18, 0.14), mHair);
    hairBack.position.set(0, -0.02, -0.09);
    this.head.add(hairBack);
    this.bodyPivot.add(this.head);

    // Soft contact shadow disc directly beneath feet
    const shadowGeo = new THREE.CircleGeometry(0.36, 18);
    shadowGeo.rotateX(-Math.PI / 2);
    const shadowMat = new THREE.MeshBasicMaterial({
      color: 0x050812,
      transparent: true,
      opacity: 0.48,
      depthWrite: false,
    });
    this.contactShadow = new THREE.Mesh(shadowGeo, shadowMat);
    this.contactShadow.position.y = 0.02;
    this.group.add(this.contactShadow);

    // Animation state
    this.stridePhase = 0;
    this.idlePhase = 0;
    this.facingYaw = Math.PI; // Faces -Z (North down Main Street) initially
    this.group.rotation.y = this.facingYaw;
    this.prevStepSign = 1;
  }

  _makeLimb(radius, length, matUpper, matBoot) {
    const pivot = new THREE.Group();
    const leg = new THREE.Mesh(new THREE.CylinderGeometry(radius * 0.62, radius * 0.48, length * 0.76, 10), matUpper);
    leg.position.y = -length * 0.38;
    leg.castShadow = true;
    pivot.add(leg);

    const boot = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.20, 0.22), matBoot);
    boot.position.set(0, -length + 0.06, 0.04);
    boot.castShadow = true;
    pivot.add(boot);
    return pivot;
  }

  _makeArm(matCoat, matSkin) {
    const pivot = new THREE.Group();
    const sleeve = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.055, 0.48, 8), matCoat);
    sleeve.position.y = -0.24;
    sleeve.castShadow = true;
    pivot.add(sleeve);
    const hand = new THREE.Mesh(new THREE.SphereGeometry(0.052, 8, 8), matSkin);
    hand.position.y = -0.50;
    pivot.add(hand);
    return pivot;
  }

  /**
   * Updates procedural animation; returns true when a footstep strikes the ground.
   */
  update(dt, horizontalSpeed, targetYaw, mode = 'walk') {
    let stepped = false;
    this.idlePhase += dt * 2.4;

    // Smooth shortest-angle yaw turn
    if (targetYaw !== null && targetYaw !== undefined) {
      let diff = targetYaw - this.facingYaw;
      while (diff > Math.PI) diff -= Math.PI * 2;
      while (diff < -Math.PI) diff += Math.PI * 2;
      this.facingYaw += diff * Math.min(1, dt * 11);
      this.group.rotation.y = this.facingYaw;
    }

    if (mode === 'riding') {
      // Relaxed seated/standing riding pose on the Sky Fish saddle
      this.legL.rotation.x = THREE.MathUtils.lerp(this.legL.rotation.x, -0.35, dt * 8);
      this.legR.rotation.x = THREE.MathUtils.lerp(this.legR.rotation.x, -0.35, dt * 8);
      this.armL.rotation.x = THREE.MathUtils.lerp(this.armL.rotation.x, -0.45, dt * 8);
      this.armR.rotation.x = THREE.MathUtils.lerp(this.armR.rotation.x, -0.45, dt * 8);
      this.armL.rotation.z = THREE.MathUtils.lerp(this.armL.rotation.z, 0.25, dt * 8);
      this.armR.rotation.z = THREE.MathUtils.lerp(this.armR.rotation.z, -0.25, dt * 8);
      this.bodyPivot.position.y = Math.sin(this.idlePhase) * 0.02;
      this.bodyPivot.rotation.x = THREE.MathUtils.lerp(this.bodyPivot.rotation.x, 0.08, dt * 6);
      this.contactShadow.visible = false;
      return false;
    }

    if (mode === 'airborne') {
      this.legL.rotation.x = THREE.MathUtils.lerp(this.legL.rotation.x, 0.42, dt * 10);
      this.legR.rotation.x = THREE.MathUtils.lerp(this.legR.rotation.x, -0.32, dt * 10);
      this.armL.rotation.z = THREE.MathUtils.lerp(this.armL.rotation.z, 0.65, dt * 10);
      this.armR.rotation.z = THREE.MathUtils.lerp(this.armR.rotation.z, -0.65, dt * 10);
      this.armL.rotation.x = THREE.MathUtils.lerp(this.armL.rotation.x, -0.5, dt * 10);
      this.armR.rotation.x = THREE.MathUtils.lerp(this.armR.rotation.x, -0.5, dt * 10);
      this.bodyPivot.rotation.x = THREE.MathUtils.lerp(this.bodyPivot.rotation.x, 0.14, dt * 8);
      this.contactShadow.visible = false;
      return false;
    }

    this.contactShadow.visible = true;
    const isMoving = horizontalSpeed > 0.12;

    if (isMoving) {
      // Sync stride phase directly to distance traveled -> eliminates foot sliding
      this.stridePhase += horizontalSpeed * dt * 2.55;
      const swing = Math.sin(this.stridePhase);
      const amp = Math.min(0.68, 0.22 + horizontalSpeed * 0.085);

      this.legL.rotation.x = swing * amp;
      this.legR.rotation.x = -swing * amp;
      this.armL.rotation.x = -swing * amp * 0.78;
      this.armR.rotation.x = swing * amp * 0.78;
      this.armL.rotation.z = THREE.MathUtils.lerp(this.armL.rotation.z, 0.08, dt * 8);
      this.armR.rotation.z = THREE.MathUtils.lerp(this.armR.rotation.z, -0.08, dt * 8);

      // Subtle vertical bob & forward lean
      this.bodyPivot.position.y = Math.abs(Math.cos(this.stridePhase)) * 0.055;
      this.bodyPivot.rotation.x = THREE.MathUtils.lerp(this.bodyPivot.rotation.x, 0.06 + horizontalSpeed * 0.012, dt * 8);

      const sign = Math.cos(this.stridePhase) >= 0 ? 1 : -1;
      if (sign !== this.prevStepSign) {
        this.prevStepSign = sign;
        stepped = true;
      }
    } else {
      // Gentle breathing idle
      this.legL.rotation.x = THREE.MathUtils.lerp(this.legL.rotation.x, 0, dt * 9);
      this.legR.rotation.x = THREE.MathUtils.lerp(this.legR.rotation.x, 0, dt * 9);
      this.armL.rotation.x = THREE.MathUtils.lerp(this.armL.rotation.x, 0, dt * 9);
      this.armR.rotation.x = THREE.MathUtils.lerp(this.armR.rotation.x, 0, dt * 9);
      this.armL.rotation.z = THREE.MathUtils.lerp(this.armL.rotation.z, 0.06, dt * 9);
      this.armR.rotation.z = THREE.MathUtils.lerp(this.armR.rotation.z, -0.06, dt * 9);
      this.bodyPivot.position.y = Math.sin(this.idlePhase) * 0.018;
      this.bodyPivot.rotation.x = THREE.MathUtils.lerp(this.bodyPivot.rotation.x, 0, dt * 9);
    }

    return stepped;
  }
}
