import * as THREE from 'three';

/**
 * Lightweight Planar Wet-Puddle Reflector for Three.js.
 * Renders a real mirrored reflection of the 3D buildings, glowing windows,
 * dome, and magic objects strictly inside an organic puddle mask texture,
 * keeping surrounding cobblestones matte and textured.
 */
export class WetPuddleReflector {
  constructor(width, depth, puddleMaskTex, resolution = 512) {
    this.renderTarget = new THREE.WebGLRenderTarget(resolution, resolution, {
      minFilter: THREE.LinearFilter,
      magFilter: THREE.LinearFilter,
      format: THREE.RGBAFormat,
    });

    this.virtualCamera = new THREE.PerspectiveCamera();
    this.textureMatrix = new THREE.Matrix4();

    const geo = new THREE.PlaneGeometry(width, depth);
    geo.rotateX(-Math.PI / 2);

    this.material = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      uniforms: {
        tDiffuse: { value: this.renderTarget.texture },
        tMask: { value: puddleMaskTex },
        uTexMatrix: { value: this.textureMatrix },
        uOpacity: { value: 0.72 },
        uTint: { value: new THREE.Color(0x9bc4e8) },
        uTime: { value: 0 },
      },
      vertexShader: `
        uniform mat4 uTexMatrix;
        varying vec4 vProjUv;
        varying vec2 vUv;
        void main() {
          vUv = uv;
          vec4 worldPos = modelMatrix * vec4(position, 1.0);
          vProjUv = uTexMatrix * worldPos;
          gl_Position = projectionMatrix * viewMatrix * worldPos;
        }
      `,
      fragmentShader: `
        uniform sampler2D tDiffuse;
        uniform sampler2D tMask;
        uniform float uOpacity;
        uniform vec3 uTint;
        uniform float uTime;
        varying vec4 vProjUv;
        varying vec2 vUv;
        void main() {
          float mask = texture2D(tMask, vUv).r;
          if (mask < 0.04) discard;
          vec2 projUv = vProjUv.xy / max(vProjUv.w, 0.0001);
          // Subtle rain-ripple distortion inside wet puddles
          float rip = sin(vUv.y * 85.0 + uTime * 1.8) * 0.0018 + cos(vUv.x * 64.0 - uTime * 1.4) * 0.0014;
          vec3 refl = texture2D(tDiffuse, clamp(projUv + vec2(rip, rip * 0.7), 0.002, 0.998)).rgb;
          // Boost emissive highlights slightly & blend cool wet stone tint
          vec3 col = mix(refl * uTint, refl * 1.28, smoothstep(0.35, 0.95, max(refl.r, max(refl.g, refl.b))));
          gl_FragColor = vec4(col, mask * uOpacity);
        }
      `,
    });

    this.mesh = new THREE.Mesh(geo, this.material);
    this.mesh.position.y = 0.022;
    this.mesh.renderOrder = 2;
    this.enabled = true;
  }

  update(renderer, scene, camera, time) {
    if (!this.enabled) {
      this.mesh.visible = false;
      return;
    }
    this.material.uniforms.uTime.value = time;

    // Mirror camera across plane Y = this.mesh.position.y
    const planeY = this.mesh.position.y;
    const camPos = camera.position;
    const lookDir = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion);
    const target = camPos.clone().add(lookDir);

    this.virtualCamera.position.set(camPos.x, 2 * planeY - camPos.y, camPos.z);
    const mirroredTarget = new THREE.Vector3(target.x, 2 * planeY - target.y, target.z);

    this.virtualCamera.fov = camera.fov;
    this.virtualCamera.aspect = camera.aspect;
    this.virtualCamera.near = camera.near;
    this.virtualCamera.far = camera.far;
    this.virtualCamera.up.set(0, -1, 0);
    this.virtualCamera.lookAt(mirroredTarget);
    this.virtualCamera.updateMatrixWorld();
    this.virtualCamera.updateProjectionMatrix();

    // Build projective texture matrix
    this.textureMatrix.set(
      0.5, 0.0, 0.0, 0.5,
      0.0, 0.5, 0.0, 0.5,
      0.0, 0.0, 0.5, 0.5,
      0.0, 0.0, 0.0, 1.0
    );
    this.textureMatrix.multiply(this.virtualCamera.projectionMatrix);
    this.textureMatrix.multiply(this.virtualCamera.matrixWorldInverse);

    // Render mirrored scene to offscreen target
    const prevTarget = renderer.getRenderTarget();
    const prevShadow = renderer.shadowMap.autoUpdate;
    renderer.shadowMap.autoUpdate = false;
    this.mesh.visible = false;

    renderer.setRenderTarget(this.renderTarget);
    renderer.clear();
    renderer.render(scene, this.virtualCamera);

    this.mesh.visible = true;
    renderer.setRenderTarget(prevTarget);
    renderer.shadowMap.autoUpdate = prevShadow;
  }

  setResolution(res) {
    this.renderTarget.setSize(res, res);
  }
}
