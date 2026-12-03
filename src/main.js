import * as THREE from 'three';
import { DistrictCollision } from './collision.js';
import { PlayerCharacter } from './character.js';
import { buildDistrictWorld } from './world.js';
import { SkyFishController, BounceFlowerController, LuminousRibbonController } from './magic.js';
import { AmbientSystem } from './ambient.js';
import { SoundEngine } from './audio.js';

const SAVE_KEY = 'neon_magic_district_p0_save_v1';

const canvas = document.getElementById('game');
const loadingEl = document.getElementById('loading');
const loadStatusEl = document.getElementById('loadStatus');
const zoneNameEl = document.getElementById('zoneName');
const zoneSubEl = document.getElementById('zoneSub');
const camBtn = document.getElementById('camBtn');
const camLabel = document.getElementById('camLabel');
const muteBtn = document.getElementById('muteBtn');
const settingsBtn = document.getElementById('settingsBtn');
const helpBtn = document.getElementById('helpBtn');
const settingsModal = document.getElementById('settingsModal');
const helpModal = document.getElementById('helpModal');
const volSlider = document.getElementById('volSlider');
const volVal = document.getElementById('volVal');
const resetPosBtn = document.getElementById('resetPosBtn');
const perfLine = document.getElementById('perfLine');
const promptEl = document.getElementById('prompt');
const promptBadge = document.getElementById('promptBadge');
const promptTitle = document.getElementById('promptTitle');
const promptSub = document.getElementById('promptSub');
const actBtn = document.getElementById('actBtn');
const actLabel = document.getElementById('actLabel');
const toastEl = document.getElementById('toast');
const joyEl = document.getElementById('joy');
const knobEl = document.getElementById('knob');

// Load saved settings or query-string quality override (?q=low|high)
function loadSavedState() {
  try {
    const raw = localStorage.getItem(SAVE_KEY);
    return raw ? JSON.parse(raw) : {};
  } catch {
    return {};
  }
}

const saved = loadSavedState();
const urlQ = new URLSearchParams(location.search).get('q');
let currentQuality = urlQ === 'low' || urlQ === 'high' ? urlQ : saved.quality || 'high';
let cameraMode = saved.cameraMode === 'oblique' ? 'oblique' : 'third'; // 'third' | 'oblique'

// Toast helper
let toastTimer = null;
function showToast(msg) {
  toastEl.textContent = msg;
  toastEl.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastEl.classList.remove('show'), 2600);
}

// Renderer setup (ACESFilmicToneMapping + SRGBColorSpace + PMREM twilight env map)
const renderer = new THREE.WebGLRenderer({
  canvas,
  antialias: currentQuality === 'high',
  powerPreference: 'high-performance',
});
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.16;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

function applyPixelRatio() {
  const maxDpr = currentQuality === 'high' ? 2 : 1.15;
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, maxDpr));
  renderer.setSize(window.innerWidth, window.innerHeight, false);
}
applyPixelRatio();

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x13244a);
scene.fog = new THREE.FogExp2(0x1b2e59, 0.0082);

// Procedural Twilight + Warm Street Bounce PMREM Environment Map (gives realistic metallic/wet reflections)
function buildNightEnvironment() {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  const skyGeo = new THREE.SphereGeometry(40, 24, 16);
  const skyMat = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    uniforms: {
      topColor: { value: new THREE.Color(0x10224d) },
      horizonColor: { value: new THREE.Color(0x36528a) },
      bottomColor: { value: new THREE.Color(0x4d342a) }, // Warm street bounce
    },
    vertexShader: `
      varying vec3 vWorldPos;
      void main() {
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform vec3 topColor;
      uniform vec3 horizonColor;
      uniform vec3 bottomColor;
      varying vec3 vWorldPos;
      void main() {
        float h = normalize(vWorldPos).y;
        vec3 col = h >= 0.0
          ? mix(horizonColor, topColor, pow(h, 0.58))
          : mix(horizonColor, bottomColor, pow(-h, 0.52));
        gl_FragColor = vec4(col, 1.0);
      }
    `,
  });
  envScene.add(new THREE.Mesh(skyGeo, skyMat));

  // Luminous reflector cards in env map so wet puddles & brass catch emerald, teal, and warm gold
  const cards = [
    { c: 0xffb85c, p: [-12, 4, 8] },
    { c: 0x36f296, p: [-10, 6, -4] },
    { c: 0x36e6d8, p: [10, 5, -6] },
    { c: 0xffcf82, p: [12, 4, 12] },
  ];
  for (const card of cards) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(8, 5), new THREE.MeshBasicMaterial({ color: card.c, side: THREE.DoubleSide }));
    m.position.set(...card.p);
    m.lookAt(0, 0, 0);
    envScene.add(m);
  }

  const rt = pmrem.fromScene(envScene, 0.04);
  scene.environment = rt.texture;
  pmrem.dispose();

  // Arcane-inspired Moonlit Twilight Sky Dome with Huge Luminous Full Moon & Painted Mist Clouds
  const domeGeo = new THREE.SphereGeometry(128, 32, 20);
  const domeMat = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    fog: false,
    uniforms: {
      zenith: { value: new THREE.Color(0x0c1b44) },
      midSky: { value: new THREE.Color(0x1f3a75) },
      horizon: { value: new THREE.Color(0x475c8f) },
      moonDir: { value: new THREE.Vector3(-0.18, 0.28, -0.94).normalize() },
    },
    vertexShader: `
      varying vec3 vDir;
      void main() {
        vDir = normalize(position);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: `
      uniform vec3 zenith;
      uniform vec3 midSky;
      uniform vec3 horizon;
      uniform vec3 moonDir;
      varying vec3 vDir;
      float hash(vec2 p) {
        return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
      }
      float noise(vec2 p) {
        vec2 i = floor(p);
        vec2 f = fract(p);
        f = f * f * (3.0 - 2.0 * f);
        return mix(
          mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
          mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x),
          f.y
        );
      }
      void main() {
        float h = clamp(vDir.y, 0.0, 1.0);
        vec3 col = mix(horizon, midSky, smoothstep(0.0, 0.28, h));
        col = mix(col, zenith, smoothstep(0.24, 0.82, h));

        // Soft painterly sky mist clouds
        vec2 cloudUv = vec2(atan(vDir.z, vDir.x) * 2.2, vDir.y * 5.0);
        float c1 = noise(cloudUv * 2.4);
        float c2 = noise(cloudUv * 5.2 + 3.1);
        float cloud = smoothstep(0.42, 0.82, c1 * 0.65 + c2 * 0.35) * smoothstep(0.02, 0.22, h) * smoothstep(0.68, 0.25, h);
        col = mix(col, vec3(0.32, 0.50, 0.82), cloud * 0.42);

        // Huge luminous full moon & atmospheric moon-halo behind the Gothic Citadel!
        float md = dot(normalize(vDir), moonDir);
        float moonHalo = pow(max(md, 0.0), 12.0) * 0.58 + pow(max(md, 0.0), 48.0) * 0.45;
        float moonDisc = smoothstep(0.9942, 0.9956, md);
        col += vec3(0.55, 0.78, 1.0) * moonHalo;
        col = mix(col, vec3(0.96, 0.98, 1.0), moonDisc);

        // Crisp starfield in upper sky
        vec2 suv = floor(vec2(atan(vDir.z, vDir.x), asin(vDir.y)) * 105.0);
        float s = step(0.993, hash(suv)) * smoothstep(0.16, 0.52, h);
        col += vec3(0.90, 0.95, 1.0) * s * 0.72;
        gl_FragColor = vec4(col, 1.0);
      }
    `,
  });
  scene.add(new THREE.Mesh(domeGeo, domeMat));
}
buildNightEnvironment();

const camera = new THREE.PerspectiveCamera(52, window.innerWidth / window.innerHeight, 0.2, 180);

// Core Systems
const collision = new DistrictCollision();
const sound = new SoundEngine();
if (typeof saved.volume === 'number') {
  sound.setVolume(saved.volume);
  volSlider.value = Math.round(saved.volume * 100);
  volVal.textContent = `${Math.round(saved.volume * 100)}%`;
}
if (saved.muted) {
  sound.setMuted(true);
  muteBtn.textContent = '🔇';
}

const player = new PlayerCharacter();
scene.add(player.group);

// Restore safe position or default to South Main Street spawn looking North
const playerPos = collision.safeSpawn.clone();
if (saved.pos) {
  const candidate = new THREE.Vector3(saved.pos.x, saved.pos.y, saved.pos.z);
  if (collision.isSafePosition(candidate)) {
    playerPos.copy(candidate);
  }
}
player.group.position.copy(playerPos);

// Camera State (smoothly blends between Third-Person Follow & Oblique Overview)
const camState = {
  yaw: 0, // 0 = camera behind player looking North (-Z)
  pitch: 0.28,
  dist: 7.4,
  obliqueYaw: 0.58,
  obliquePitch: 0.72,
  obliqueDist: 23.5,
  obliquePan: new THREE.Vector3(0, 0, 0),
  curPos: new THREE.Vector3(0, 4.5, 22),
  curLook: new THREE.Vector3(0, 1.5, 14.5),
  initialized: false,
};

function updateCamUI() {
  if (cameraMode === 'third') {
    camLabel.textContent = '第三人称';
    camBtn.classList.remove('is-oblique');
  } else {
    camLabel.textContent = '斜俯视';
    camBtn.classList.add('is-oblique');
  }
}
updateCamUI();

function saveState() {
  try {
    const safePos = collision.isSafePosition(playerPos) ? playerPos : collision.safeSpawn;
    localStorage.setItem(
      SAVE_KEY,
      JSON.stringify({
        pos: { x: +safePos.x.toFixed(2), y: +safePos.y.toFixed(2), z: +safePos.z.toFixed(2) },
        quality: currentQuality,
        volume: sound.volume,
        muted: sound.muted,
        cameraMode,
      })
    );
  } catch {
    // Storage quota or private browsing
  }
}

// Input state
const keys = new Set();
const joyVec = { x: 0, y: 0, active: false, id: null };
let clickMoveTarget = null;
const raycaster = new THREE.Raycaster();
const groundPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);

// Pointer drag orbit / pan / click-to-move
let dragPointerId = null;
let dragStartX = 0;
let dragStartY = 0;
let dragLastX = 0;
let dragLastY = 0;
let dragMoved = false;

canvas.addEventListener('pointerdown', (e) => {
  sound.unlock();
  if (dragPointerId !== null) return;
  dragPointerId = e.pointerId;
  dragStartX = dragLastX = e.clientX;
  dragStartY = dragLastY = e.clientY;
  dragMoved = false;
  canvas.setPointerCapture(e.pointerId);
});

canvas.addEventListener('pointermove', (e) => {
  if (e.pointerId !== dragPointerId) return;
  const dx = e.clientX - dragLastX;
  const dy = e.clientY - dragLastY;
  dragLastX = e.clientX;
  dragLastY = e.clientY;
  if (Math.hypot(e.clientX - dragStartX, e.clientY - dragStartY) > 6) {
    dragMoved = true;
  }

  if (cameraMode === 'third') {
    camState.yaw -= dx * 0.0055;
    camState.pitch = THREE.MathUtils.clamp(camState.pitch + dy * 0.0045, 0.08, 0.92);
  } else {
    // In oblique mode, dragging orbits smoothly (or Shift+drag pans)
    if (e.shiftKey) {
      const cos = Math.cos(camState.obliqueYaw);
      const sin = Math.sin(camState.obliqueYaw);
      const s = 0.035;
      camState.obliquePan.x = THREE.MathUtils.clamp(camState.obliquePan.x - (dx * cos - dy * sin) * s, -16, 16);
      camState.obliquePan.z = THREE.MathUtils.clamp(camState.obliquePan.z - (dx * sin + dy * cos) * s, -16, 16);
    } else {
      camState.obliqueYaw -= dx * 0.005;
      camState.obliquePitch = THREE.MathUtils.clamp(camState.obliquePitch + dy * 0.0038, 0.48, 1.08);
    }
  }
});

canvas.addEventListener('pointerup', (e) => {
  if (e.pointerId !== dragPointerId) return;
  dragPointerId = null;
  // Tap/click ground in Oblique mode to walk directly there
  if (!dragMoved && cameraMode === 'oblique' && !playerState.riding && !playerState.airborne) {
    const ndc = new THREE.Vector2(
      (e.clientX / window.innerWidth) * 2 - 1,
      -(e.clientY / window.innerHeight) * 2 + 1
    );
    raycaster.setFromCamera(ndc, camera);
    groundPlane.constant = -playerPos.y;
    const hit = new THREE.Vector3();
    if (raycaster.ray.intersectPlane(groundPlane, hit)) {
      clickMoveTarget = hit;
    }
  }
});

canvas.addEventListener('wheel', (e) => {
  e.preventDefault();
  if (cameraMode === 'third') {
    camState.dist = THREE.MathUtils.clamp(camState.dist + e.deltaY * 0.006, 4.2, 12.5);
  } else {
    camState.obliqueDist = THREE.MathUtils.clamp(camState.obliqueDist + e.deltaY * 0.015, 14.0, 38.0);
  }
}, { passive: false });

// Virtual Joystick touch/pointer handling
joyEl.addEventListener('pointerdown', (e) => {
  e.stopPropagation();
  sound.unlock();
  joyVec.active = true;
  joyVec.id = e.pointerId;
  joyEl.setPointerCapture(e.pointerId);
  updateJoy(e);
});
joyEl.addEventListener('pointermove', (e) => {
  if (!joyVec.active || e.pointerId !== joyVec.id) return;
  updateJoy(e);
});
function endJoy(e) {
  if (!joyVec.active || e.pointerId !== joyVec.id) return;
  joyVec.active = false;
  joyVec.id = null;
  joyVec.x = 0;
  joyVec.y = 0;
  knobEl.style.transform = 'translate(0px, 0px)';
}
joyEl.addEventListener('pointerup', endJoy);
joyEl.addEventListener('pointercancel', endJoy);

function updateJoy(e) {
  const rect = joyEl.getBoundingClientRect();
  const cx = rect.left + rect.width / 2;
  const cy = rect.top + rect.height / 2;
  const maxR = rect.width * 0.36;
  let dx = e.clientX - cx;
  let dy = e.clientY - cy;
  const len = Math.hypot(dx, dy);
  if (len > maxR) {
    dx = (dx / len) * maxR;
    dy = (dy / len) * maxR;
  }
  knobEl.style.transform = `translate(${dx}px, ${dy}px)`;
  joyVec.x = dx / maxR;
  joyVec.y = dy / maxR;
  clickMoveTarget = null;
}

// Keyboard listeners
window.addEventListener('keydown', (e) => {
  sound.unlock();
  keys.add(e.code);
  if (e.code === 'KeyE' || e.code === 'Space') {
    if (settingsModal.hidden && helpModal.hidden) {
      e.preventDefault();
      triggerInteraction();
    }
  } else if (e.code === 'KeyV') {
    toggleCameraMode();
  } else if (e.code === 'Escape') {
    settingsModal.hidden = true;
    helpModal.hidden = true;
  }
});
window.addEventListener('keyup', (e) => keys.delete(e.code));

// UI Buttons
function toggleCameraMode() {
  sound.unlock();
  cameraMode = cameraMode === 'third' ? 'oblique' : 'third';
  camState.obliquePan.set(0, 0, 0);
  // Preserve orientation reference smoothly when switching
  if (cameraMode === 'oblique') {
    camState.obliqueYaw = camState.yaw + 0.45;
  } else {
    camState.yaw = camState.obliqueYaw - 0.35;
  }
  updateCamUI();
  saveState();
  showToast(cameraMode === 'third' ? '已切换：第三人称漫步视角' : '已切换：斜俯视街区全局视角');
}

camBtn.addEventListener('click', toggleCameraMode);
promptEl.addEventListener('click', () => triggerInteraction());
actBtn.addEventListener('click', () => triggerInteraction());

muteBtn.addEventListener('click', () => {
  sound.unlock();
  sound.setMuted(!sound.muted);
  muteBtn.textContent = sound.muted ? '🔇' : '🔊';
  saveState();
});

settingsBtn.addEventListener('click', () => {
  sound.unlock();
  helpModal.hidden = true;
  settingsModal.hidden = !settingsModal.hidden;
});
helpBtn.addEventListener('click', () => {
  sound.unlock();
  settingsModal.hidden = true;
  helpModal.hidden = !helpModal.hidden;
});
document.querySelectorAll('[data-close]').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.getElementById(btn.dataset.close).hidden = true;
  });
});

volSlider.addEventListener('input', () => {
  sound.unlock();
  const v = Number(volSlider.value) / 100;
  volVal.textContent = `${volSlider.value}%`;
  sound.setVolume(v);
  if (v > 0 && sound.muted) {
    sound.setMuted(false);
    muteBtn.textContent = '🔊';
  }
  saveState();
});

resetPosBtn.addEventListener('click', () => {
  playerState.riding = false;
  playerState.airborne = false;
  if (skyFish) skyFish.playerRiding = false;
  playerPos.copy(collision.safeSpawn);
  player.group.position.copy(playerPos);
  clickMoveTarget = null;
  settingsModal.hidden = true;
  saveState();
  showToast('已返回主街起点');
});

// Quality switcher
function updateQualityButtons() {
  document.querySelectorAll('#qualityGroup .seg-btn').forEach((b) => {
    b.classList.toggle('active', b.dataset.q === currentQuality);
  });
}
updateQualityButtons();

let worldRefs = null;
function applyQuality(q) {
  currentQuality = q;
  updateQualityButtons();
  applyPixelRatio();
  if (worldRefs) {
    const sSize = q === 'high' ? 1024 : 512;
    worldRefs.moonDir.shadow.mapSize.set(sSize, sSize);
    if (worldRefs.moonDir.shadow.map) {
      worldRefs.moonDir.shadow.map.dispose();
      worldRefs.moonDir.shadow.map = null;
    }
    renderer.shadowMap.enabled = true;
    worldRefs.pointLights.forEach((pl, idx) => {
      pl.visible = q === 'high' || idx < 2;
    });
  }
  saveState();
}

document.querySelectorAll('#qualityGroup .seg-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    applyQuality(btn.dataset.q);
    showToast(btn.dataset.q === 'high' ? '已切换至高画质' : '已切换至低画质（流畅优先）');
  });
});

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  applyPixelRatio();
});

// Player & Magic Interaction State
const playerState = {
  riding: false,
  airborne: false,
  velY: 0,
  currentPrompt: null,
};

let skyFish = null;
let bounceFlower = null;
let luminousRibbon = null;
let ambient = null;

function setPrompt(info) {
  playerState.currentPrompt = info;
  if (!info) {
    promptEl.hidden = true;
    actBtn.disabled = true;
    actLabel.textContent = '互动';
    return;
  }
  promptEl.hidden = false;
  promptBadge.textContent = info.badge || '✦';
  promptTitle.textContent = info.title;
  promptSub.textContent = info.sub;
  actBtn.disabled = false;
  actLabel.textContent = info.shortLabel || '互动';
}

function triggerInteraction() {
  sound.unlock();
  const p = playerState.currentPrompt;
  if (!p) return;

  if (p.type === 'board_fish' && skyFish) {
    playerState.riding = true;
    skyFish.playerRiding = true;
    clickMoveTarget = null;
    sound.playChime('board');
    showToast('已搭乘空中霓虹鱼 · 到站可按互动键登台');
  } else if (p.type === 'disembark_fish' && skyFish) {
    const st = skyFish.getDisembarkStation();
    if (st) {
      playerState.riding = false;
      skyFish.playerRiding = false;
      playerPos.copy(st.disembarkPos);
      player.group.position.copy(playerPos);
      sound.playChime('disembark');
      saveState();
      showToast(`已安全抵达：${st.name}`);
    }
  } else if (p.type === 'bounce_flower' && bounceFlower) {
    if (bounceFlower.trigger((landPos) => {
      playerState.airborne = false;
      playerPos.copy(landPos);
      player.group.position.copy(playerPos);
      saveState();
      showToast('已抵达二层霓虹连廊 · 前方即发光长带');
    })) {
      playerState.airborne = true;
      clickMoveTarget = null;
      sound.playChime('bounce');
      showToast('弹跳花蓄力舒展中…');
    }
  }
}

// Main Boot
async function boot() {
  try {
    loadStatusEl.textContent = '正在加载 Blender 模型与街区灯光…';
    ambient = new AmbientSystem(scene, currentQuality);
    worldRefs = await buildDistrictWorld(scene, collision, ambient, currentQuality);

    skyFish = new SkyFishController(scene, worldRefs.neonFishGLB);
    bounceFlower = new BounceFlowerController(scene, worldRefs.bounceFlowerGLB);
    luminousRibbon = new LuminousRibbonController(scene, collision);

    applyQuality(currentQuality);

    loadingEl.classList.add('done');
    setTimeout(() => loadingEl.remove(), 600);

    startLoop();
  } catch (err) {
    console.error(err);
    loadStatusEl.textContent = `场景加载失败：${err.message}`;
  }
}

// FPS & Telemetry
let fpsFrames = 0;
let fpsAccum = 0;
let currentFps = 60;
let saveAccum = 0;
let lastZoneName = '';

function updateCamera(dt) {
  const focus = playerPos.clone().add(new THREE.Vector3(0, 1.55, 0));

  let desiredPos = new THREE.Vector3();
  let desiredLook = focus.clone();

  if (cameraMode === 'third') {
    const dist = playerState.riding ? camState.dist + 2.6 : camState.dist;
    const hDist = Math.cos(camState.pitch) * dist;
    const vDist = Math.sin(camState.pitch) * dist;
    desiredPos.set(
      focus.x + Math.sin(camState.yaw) * hDist,
      focus.y + vDist,
      focus.z + Math.cos(camState.yaw) * hDist
    );

    // Prevent camera from clipping inside building solid boxes
    for (const s of collision.solids) {
      if (desiredPos.y < s.maxY && desiredPos.y > s.minY) {
        if (
          desiredPos.x > s.minX - 0.4 &&
          desiredPos.x < s.maxX + 0.4 &&
          desiredPos.z > s.minZ - 0.4 &&
          desiredPos.z < s.maxZ + 0.4
        ) {
          // Pull camera closer toward player along view ray
          desiredPos.lerp(focus, 0.52);
        }
      }
    }
    desiredPos.y = Math.max(desiredPos.y, playerPos.y + 0.75);
  } else {
    // Oblique Isometric Overview centered around player + optional pan
    desiredLook.add(camState.obliquePan);
    const hDist = Math.cos(camState.obliquePitch) * camState.obliqueDist;
    const vDist = Math.sin(camState.obliquePitch) * camState.obliqueDist;
    desiredPos.set(
      desiredLook.x + Math.sin(camState.obliqueYaw) * hDist,
      desiredLook.y + vDist,
      desiredLook.z + Math.cos(camState.obliqueYaw) * hDist
    );
  }

  if (!camState.initialized) {
    camState.curPos.copy(desiredPos);
    camState.curLook.copy(desiredLook);
    camState.initialized = true;
  } else {
    const smooth = Math.min(1, dt * 6.5);
    camState.curPos.lerp(desiredPos, smooth);
    camState.curLook.lerp(desiredLook, smooth);
  }

  camera.position.copy(camState.curPos);
  camera.lookAt(camState.curLook);
}

let loopPaused = false;
function startLoop() {
  let prev = performance.now();

  function tick(now) {
    const dt = Math.min(0.05, (now - prev) / 1000);
    prev = now;

    // 1. Update Magic & Ambient Systems
    skyFish.update(dt);
    const flowerPos = bounceFlower.update(dt);
    ambient.update(dt);

    // 2. Player Movement / Magic State
    let horizSpeed = 0;
    let targetYaw = null;
    let animMode = 'walk';

    if (playerState.riding) {
      animMode = 'riding';
      skyFish.getSaddleWorldPosition(playerPos);
      player.group.position.copy(playerPos);
      // Face forward along fish heading
      targetYaw = skyFish.root.rotation.y;
    } else if (playerState.airborne && flowerPos) {
      animMode = 'airborne';
      playerPos.copy(flowerPos);
      player.group.position.copy(playerPos);
      targetYaw = -Math.PI / 2; // Facing West 2F landing platform
    } else {
      // Standard walking / running (works in BOTH Third-Person and Oblique Overview!)
      let ix = 0;
      let iy = 0;
      if (keys.has('KeyW') || keys.has('ArrowUp')) iy -= 1;
      if (keys.has('KeyS') || keys.has('ArrowDown')) iy += 1;
      if (keys.has('KeyA') || keys.has('ArrowLeft')) ix -= 1;
      if (keys.has('KeyD') || keys.has('ArrowRight')) ix += 1;

      if (joyVec.active) {
        ix += joyVec.x;
        iy += joyVec.y;
      }

      if (Math.hypot(ix, iy) > 0.08) {
        clickMoveTarget = null;
      }

      const activeYaw = cameraMode === 'third' ? camState.yaw : camState.obliqueYaw;
      let moveX = 0;
      let moveZ = 0;

      if (Math.hypot(ix, iy) > 0.08) {
        const len = Math.min(1, Math.hypot(ix, iy));
        const nx = ix / Math.hypot(ix, iy);
        const ny = iy / Math.hypot(ix, iy);
        const cos = Math.cos(activeYaw);
        const sin = Math.sin(activeYaw);
        const speed = (keys.has('ShiftLeft') || keys.has('ShiftRight') ? 6.2 : 4.2) * len;
        moveX = (nx * cos + ny * sin) * speed;
        moveZ = (-nx * sin + ny * cos) * speed;
      } else if (clickMoveTarget) {
        const dx = clickMoveTarget.x - playerPos.x;
        const dz = clickMoveTarget.z - playerPos.z;
        const d = Math.hypot(dx, dz);
        if (d < 0.35) {
          clickMoveTarget = null;
        } else {
          const speed = 4.3;
          moveX = (dx / d) * speed;
          moveZ = (dz / d) * speed;
        }
      }

      horizSpeed = Math.hypot(moveX, moveZ);
      if (horizSpeed > 0.05) {
        const resolved = collision.resolveHorizontal(
          playerPos.x + moveX * dt,
          playerPos.z + moveZ * dt,
          playerPos.y
        );
        playerPos.x = resolved.x;
        playerPos.z = resolved.z;
        targetYaw = Math.atan2(moveX, moveZ);
      }

      // Smooth vertical elevation on decks, stairs, and Luminous Ribbon
      const supportY = collision.sampleSurfaceHeight(playerPos.x, playerPos.z, playerPos.y);
      if (playerPos.y > supportY + 0.06) {
        playerState.velY -= 18 * dt;
        playerPos.y = Math.max(supportY, playerPos.y + playerState.velY * dt);
      } else {
        playerState.velY = 0;
        playerPos.y = THREE.MathUtils.lerp(playerPos.y, supportY, Math.min(1, dt * 16));
      }

      // Safety fallback if ever out of bounds
      if (!collision.isSafePosition(playerPos)) {
        playerPos.copy(collision.safeSpawn);
        showToast('已自动返回安全区域');
      }

      player.group.position.copy(playerPos);
    }

    // Update ribbon interactive ripple after player position is updated
    luminousRibbon.update(dt, playerPos);

    // Character procedural animation + synchronized footsteps
    const stepped = player.update(dt, horizSpeed, targetYaw, animMode);
    if (stepped && animMode === 'walk') {
      sound.playFootstep(collision.isOnRibbon(playerPos.x, playerPos.z, playerPos.y));
    }

    // 3. Context-sensitive Interaction Detection
    if (playerState.riding) {
      const st = skyFish.getDisembarkStation();
      if (st) {
        setPrompt({
          type: 'disembark_fish',
          badge: '↓',
          title: `下鱼登台 · ${st.name}`,
          sub: '按 E 或点击右侧按钮安全下鱼',
          shortLabel: '登台',
        });
      } else {
        setPrompt(null);
      }
    } else if (!playerState.airborne) {
      if (skyFish.canBoard(playerPos)) {
        setPrompt({
          type: 'board_fish',
          badge: '◈',
          title: '搭乘空中霓虹鱼',
          sub: '连接主街一层与二层连廊',
          shortLabel: '搭乘',
        });
      } else if (bounceFlower.canTrigger(playerPos)) {
        setPrompt({
          type: 'bounce_flower',
          badge: '✿',
          title: '触发广场弹跳花',
          sub: '弹射前往二层霓虹连廊',
          shortLabel: '弹跳',
        });
      } else {
        setPrompt(null);
      }
    } else {
      setPrompt(null);
    }

    // 4. Update Camera & Spatial Audio
    updateCamera(dt);

    const dFish = playerPos.distanceTo(skyFish.root.position);
    const dFlower = playerPos.distanceTo(bounceFlower.position);
    const magicProx = Math.max(0, 1 - Math.min(dFish, dFlower) / 14);
    sound.updateSpatial(magicProx, ambient.getTramProximity(playerPos));

    // 5. Update Zone HUD & Periodic Autosave
    const zInfo = collision.getZoneInfo(playerPos);
    if (zInfo.name !== lastZoneName) {
      lastZoneName = zInfo.name;
      zoneNameEl.textContent = zInfo.name;
      zoneSubEl.textContent = zInfo.sub;
    }

    saveAccum += dt;
    if (saveAccum > 4.0 && !playerState.riding && !playerState.airborne) {
      saveAccum = 0;
      saveState();
    }

    // 6. Render Planar Wet-Puddle Reflection + Main Scene & Telemetry
    if (!skipNextRender) {
      if (worldRefs && worldRefs.reflector) {
        worldRefs.reflector.enabled = currentQuality === 'high';
        worldRefs.reflector.update(renderer, scene, camera, now * 0.001);
      }
      renderer.render(scene, camera);
    }
    fpsFrames++;
    fpsAccum += dt;
    if (fpsAccum >= 0.5) {
      currentFps = Math.round(fpsFrames / fpsAccum);
      fpsFrames = 0;
      fpsAccum = 0;
      perfLine.textContent = `FPS: ${currentFps} · Draw Calls: ${renderer.info.render.calls} · Tris: ${renderer.info.render.triangles}`;
    }

    if (!loopPaused) {
      requestAnimationFrame(tick);
    }
  }

  let skipNextRender = false;
  window.__NEON_DISTRICT__.setPaused = (p) => {
    loopPaused = !!p;
    if (!loopPaused) {
      prev = performance.now();
      requestAnimationFrame(tick);
    }
  };
  window.__NEON_DISTRICT__.stepFrame = (dtSec = 0.033, doRender = true) => {
    skipNextRender = !doRender;
    prev = performance.now() - dtSec * 1000;
    tick(performance.now());
    skipNextRender = false;
  };

  requestAnimationFrame(tick);
}

// Verification & Screenshot API for automated testing (does not affect normal gameplay)
window.__NEON_DISTRICT__ = {
  getStats: () => ({
    fps: currentFps,
    quality: currentQuality,
    cameraMode,
    drawCalls: renderer.info.render.calls,
    triangles: renderer.info.render.triangles,
    geometries: renderer.info.memory.geometries,
    textures: renderer.info.memory.textures,
    playerPos: { x: playerPos.x, y: playerPos.y, z: playerPos.z },
    zone: lastZoneName,
    riding: playerState.riding,
    airborne: playerState.airborne,
    prompt: playerState.currentPrompt ? playerState.currentPrompt.type : null,
  }),
  setQuality: (q) => applyQuality(q),
  setCameraMode: (m) => {
    cameraMode = m;
    camState.obliquePan.set(0, 0, 0);
    camState.initialized = false;
    updateCamUI();
  },
  setCameraAngles: ({ yaw, pitch, dist }) => {
    if (cameraMode === 'third') {
      if (yaw !== undefined) camState.yaw = yaw;
      if (pitch !== undefined) camState.pitch = pitch;
      if (dist !== undefined) camState.dist = dist;
    } else {
      if (yaw !== undefined) camState.obliqueYaw = yaw;
      if (pitch !== undefined) camState.obliquePitch = pitch;
      if (dist !== undefined) camState.obliqueDist = dist;
    }
    camState.initialized = false;
  },
  teleport: (x, y, z, facingYaw = Math.PI) => {
    playerState.riding = false;
    playerState.airborne = false;
    if (skyFish) skyFish.playerRiding = false;
    playerPos.set(x, y, z);
    player.group.position.copy(playerPos);
    player.facingYaw = facingYaw;
    player.group.rotation.y = facingYaw;
    camState.initialized = false;
  },
  dockFishAtStation: (stationIdx) => {
    if (!skyFish) return;
    const st = skyFish.stations[stationIdx] || skyFish.stations[0];
    skyFish.t = st.t;
    skyFish.currentStation = st.id;
    skyFish.dwellTimer = 4.2;
    skyFish._applyPose(0.016);
  },
  interact: () => triggerInteraction(),
};

boot();
