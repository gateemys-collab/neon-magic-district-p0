import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/GLTFLoader.js';
import { mergeGeometries } from 'three/addons/BufferGeometryUtils.js';
import {
  createWetAsphaltTextures,
  createStonePaverTextures,
  createFacadeTexture,
  createTimberDeckTexture,
  createNeonSignTexture,
  createShopfrontInteriorTexture,
  createUpperWindowTexture,
  createGlowSpriteTexture,
  createPainterlyPlasterTexture,
  createSlateRoofTexture,
  createPuddleMaskTexture,
} from './textures.js';
import { WetPuddleReflector } from './reflector.js';

const loader = new GLTFLoader();

async function loadGLB(url) {
  return new Promise((resolve, reject) => {
    loader.load(
      url,
      (gltf) => {
        gltf.scene.traverse((child) => {
          if (child.isMesh) {
            child.castShadow = true;
            child.receiveShadow = true;
          }
        });
        resolve(gltf.scene);
      },
      undefined,
      reject
    );
  });
}

/**
 * Merges static sub-meshes of a loaded Blender GLB by material to preserve
 * full sculpted geometric detail while cutting draw calls by ~85%.
 */
function mergeStaticGLB(root) {
  root.updateMatrixWorld(true);
  const buckets = new Map();
  const toRemove = [];
  root.traverse((obj) => {
    if (!obj.isMesh || !obj.geometry) return;
    const mat = obj.material;
    const g = obj.geometry.index ? obj.geometry.toNonIndexed() : obj.geometry.clone();
    g.applyMatrix4(obj.matrixWorld);
    if (!g.attributes.normal) g.computeVertexNormals();
    if (!g.attributes.uv) {
      const cnt = g.attributes.position.count;
      g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(cnt * 2), 2));
    }
    const keep = ['position', 'normal', 'uv'];
    for (const k of Object.keys(g.attributes)) {
      if (!keep.includes(k)) g.deleteAttribute(k);
    }
    if (!buckets.has(mat)) buckets.set(mat, []);
    buckets.get(mat).push(g);
    toRemove.push(obj);
  });

  const mergedGroup = new THREE.Group();
  mergedGroup.name = root.name + '_Merged';
  const shopIntTex = createShopfrontInteriorTexture('#ffb864');
  const plasterTex = createPainterlyPlasterTexture('#8e6c5c');
  const brickTex = createPainterlyPlasterTexture('#7d5446');
  const slateTex = createSlateRoofTexture();
  const ceramicTex = createPainterlyPlasterTexture('#485c7a');

  for (const [mat, geos] of buckets.entries()) {
    const merged = mergeGeometries(geos, false);
    if (merged) {
      const mName = (mat && mat.name) || '';
      if (mName.includes('CafeWarmGlow') || mName.includes('BoutiqueGlow')) {
        mat.map = shopIntTex;
        mat.emissiveMap = shopIntTex;
        mat.emissive = new THREE.Color(0xffffff);
        mat.emissiveIntensity = 1.05;
        mat.needsUpdate = true;
      } else if (mName.includes('PainterlyPlasterWarm')) {
        mat.map = plasterTex;
        mat.needsUpdate = true;
      } else if (mName.includes('OchreBrick')) {
        mat.map = brickTex;
        mat.needsUpdate = true;
      } else if (mName.includes('BlueSlateRoof')) {
        mat.map = slateTex;
        mat.needsUpdate = true;
      } else if (mName.includes('SlateBlueCeramic')) {
        mat.map = ceramicTex;
        mat.needsUpdate = true;
      }
      const m = new THREE.Mesh(merged, mat);
      m.castShadow = !mat.transparent;
      m.receiveShadow = true;
      mergedGroup.add(m);
    }
    geos.forEach((g) => g.dispose());
  }
  return mergedGroup;
}

/**
 * Helper to create an architectural building with genuine 3D relief:
 * granite plinth, recessed illuminated shopfront + awning, 3D window bays with sills & frames,
 * belt cornices, parapet roof, and optional rooftop equipment.
 */
function buildDetailedBuilding(opts) {
  const {
    w,
    d,
    floors,
    floorH = 3.2,
    groundH = 3.8,
    facadeColor = '#3f4554',
    facadeStyle = 'stone',
    trimColor = '#6e655c',
    windowTint = '#ffcf86',
    accentColor = 0xff7075,
    frontFace = '+x', // '+x' | '-x' | '+z' | '-z'
    flatWalkableRoof = false,
  } = opts;

  const group = new THREE.Group();
  const totalH = groundH + (floors - 1) * floorH;

  const facadeTex = createFacadeTexture(facadeColor, facadeStyle);
  facadeTex.repeat.set(Math.max(1, Math.round(w / 4)), Math.max(1, Math.round(totalH / 4)));

  const mWall = new THREE.MeshStandardMaterial({
    map: facadeTex,
    roughness: facadeStyle === 'tile' ? 0.45 : 0.78,
    metalness: 0.04,
  });
  const mPlinth = new THREE.MeshStandardMaterial({ color: 0x222630, roughness: 0.62, metalness: 0.08 });
  const mTrim = new THREE.MeshStandardMaterial({ color: trimColor, roughness: 0.48, metalness: 0.25 });
  const mFrame = new THREE.MeshStandardMaterial({ color: 0x1a1d24, roughness: 0.34, metalness: 0.75 });
  const winTex = createUpperWindowTexture(windowTint);
  const mWin = new THREE.MeshStandardMaterial({
    map: winTex,
    emissive: new THREE.Color(0xffffff),
    emissiveMap: winTex,
    emissiveIntensity: 0.95,
    roughness: 0.24,
  });
  const shopTex = createShopfrontInteriorTexture(windowTint);
  const mShopInterior = new THREE.MeshStandardMaterial({
    map: shopTex,
    emissive: new THREE.Color(0xffffff),
    emissiveMap: shopTex,
    emissiveIntensity: 0.92,
    roughness: 0.22,
    metalness: 0.08,
  });
  const mShopGlass = new THREE.MeshStandardMaterial({
    color: 0x2c4054,
    roughness: 0.10,
    metalness: 0.22,
    transparent: true,
    opacity: 0.26,
  });
  const mAccent = new THREE.MeshBasicMaterial({ color: accentColor });

  // Ground granite plinth
  const plinth = new THREE.Mesh(new THREE.BoxGeometry(w + 0.22, 0.5, d + 0.22), mPlinth);
  plinth.position.y = 0.25;
  plinth.receiveShadow = true;
  group.add(plinth);

  // Main upper body
  const body = new THREE.Mesh(new THREE.BoxGeometry(w, totalH, d), mWall);
  body.position.y = totalH / 2;
  body.castShadow = true;
  body.receiveShadow = true;
  group.add(body);

  // Belt courses / protruding cornices
  const c1 = new THREE.Mesh(new THREE.BoxGeometry(w + 0.44, 0.28, d + 0.44), mTrim);
  c1.position.y = groundH;
  group.add(c1);

  const topCornice = new THREE.Mesh(new THREE.BoxGeometry(w + 0.56, 0.34, d + 0.56), mTrim);
  topCornice.position.y = totalH + 0.12;
  group.add(topCornice);

  // Rooftop parapet (unless flat walkable roof which gets its own railings)
  if (!flatWalkableRoof) {
    const pH = 0.75;
    const pT = 0.28;
    const pN = new THREE.Mesh(new THREE.BoxGeometry(w + 0.2, pH, pT), mWall);
    pN.position.set(0, totalH + pH / 2 + 0.2, d / 2 - pT / 2);
    const pS = pN.clone();
    pS.position.z = -d / 2 + pT / 2;
    const pE = new THREE.Mesh(new THREE.BoxGeometry(pT, pH, d + 0.2), mWall);
    pE.position.set(w / 2 - pT / 2, totalH + pH / 2 + 0.2, 0);
    const pW = pE.clone();
    pW.position.x = -w / 2 + pT / 2;
    group.add(pN, pS, pE, pW);

    // Subtle rooftop skylight / HVAC unit for realistic urban skyline
    const hvac = new THREE.Mesh(new THREE.BoxGeometry(Math.min(2.2, w * 0.35), 1.1, Math.min(2.4, d * 0.32)), mPlinth);
    hvac.position.set(-w * 0.15, totalH + 0.75, d * 0.1);
    group.add(hvac);
  }

  // Front facade shopfront bay + awning + upper 3D framed windows
  const isXFace = frontFace === '+x' || frontFace === '-x';
  const sign = frontFace === '+x' || frontFace === '+z' ? 1 : -1;
  const span = isXFace ? d : w;
  const halfDepth = (isXFace ? w : d) / 2;

  // Recessed warm shopfront glow + glass + structural awning
  const shopW = span - 1.4;
  const shopBack = new THREE.Mesh(
    new THREE.BoxGeometry(isXFace ? 0.16 : shopW, groundH - 0.9, isXFace ? shopW : 0.16),
    mShopInterior
  );
  const shopGlass = new THREE.Mesh(
    new THREE.BoxGeometry(isXFace ? 0.06 : shopW + 0.1, groundH - 0.85, isXFace ? shopW + 0.1 : 0.06),
    mShopGlass
  );
  const awning = new THREE.Mesh(
    new THREE.BoxGeometry(isXFace ? 1.15 : span - 0.6, 0.14, isXFace ? span - 0.6 : 1.15),
    mFrame
  );
  const awningStrip = new THREE.Mesh(
    new THREE.BoxGeometry(isXFace ? 0.07 : span - 0.8, 0.07, isXFace ? span - 0.8 : 0.07),
    mAccent
  );

  if (isXFace) {
    shopBack.position.set(sign * (halfDepth + 0.02), groundH * 0.5 + 0.1, 0);
    shopGlass.position.set(sign * (halfDepth + 0.14), groundH * 0.5 + 0.1, 0);
    awning.position.set(sign * (halfDepth + 0.52), groundH - 0.32, 0);
    awning.rotation.z = -sign * 0.12;
    awningStrip.position.set(sign * (halfDepth + 1.08), groundH - 0.40, 0);
  } else {
    shopBack.position.set(0, groundH * 0.5 + 0.1, sign * (halfDepth + 0.02));
    shopGlass.position.set(0, groundH * 0.5 + 0.1, sign * (halfDepth + 0.14));
    awning.position.set(0, groundH - 0.32, sign * (halfDepth + 0.52));
    awning.rotation.x = sign * 0.12;
    awningStrip.position.set(0, groundH - 0.40, sign * (halfDepth + 1.08));
  }
  group.add(shopBack, shopGlass, awning, awningStrip);

  // Upper floor 3D framed windows with protruding stone sills
  const cols = Math.max(2, Math.floor((span - 1.4) / 2.2));
  for (let f = 1; f < floors; f++) {
    const wy = groundH + (f - 0.5) * floorH + 0.05;
    for (let c = 0; c < cols; c++) {
      const offset = ((c + 0.5) / cols - 0.5) * (span - 1.8);
      const isLit = (f + c) % 3 !== 0; // Natural lived-in rhythm (not every window equally lit)
      const paneMat = isLit ? mWin : mPlinth;

      const frame = new THREE.Mesh(
        new THREE.BoxGeometry(isXFace ? 0.22 : 1.24, 1.68, isXFace ? 1.24 : 0.22),
        mFrame
      );
      const sill = new THREE.Mesh(
        new THREE.BoxGeometry(isXFace ? 0.34 : 1.42, 0.14, isXFace ? 1.42 : 0.34),
        mTrim
      );
      const pane = new THREE.Mesh(
        new THREE.BoxGeometry(isXFace ? 0.08 : 1.04, 1.48, isXFace ? 1.04 : 0.08),
        paneMat
      );
      if (isXFace) {
        frame.position.set(sign * (halfDepth + 0.04), wy, offset);
        sill.position.set(sign * (halfDepth + 0.10), wy - 0.86, offset);
        pane.position.set(sign * (halfDepth + 0.12), wy, offset);
      } else {
        frame.position.set(offset, wy, sign * (halfDepth + 0.04));
        sill.position.set(offset, wy - 0.86, sign * (halfDepth + 0.10));
        pane.position.set(offset, wy, sign * (halfDepth + 0.12));
      }
      group.add(frame, sill, pane);
    }
  }

  // Merge static sub-meshes by material to cut draw calls dramatically
  const buckets = new Map();
  group.updateMatrixWorld(true);
  for (const child of [...group.children]) {
    if (!child.isMesh) continue;
    const mat = child.material;
    const g = child.geometry.index ? child.geometry.toNonIndexed() : child.geometry.clone();
    g.applyMatrix4(child.matrix);
    if (!buckets.has(mat)) buckets.set(mat, []);
    buckets.get(mat).push(g);
    group.remove(child);
  }
  for (const [mat, geos] of buckets.entries()) {
    const merged = mergeGeometries(geos, false);
    if (merged) {
      const m = new THREE.Mesh(merged, mat);
      m.castShadow = mat === mWall || mat === mTrim;
      m.receiveShadow = true;
      group.add(m);
    }
    geos.forEach((g) => g.dispose());
  }

  return group;
}

/**
 * Creates a framed Neon Sign with structural mounting brackets.
 */
function addNeonSign(scene, ambient, opts) {
  const {
    x, y, z,
    rotY = 0,
    w = 1.2,
    h = 3.0,
    text,
    sub = '',
    border = '#ff6e75',
    glow = '#ffdfa0',
    vertical = false,
    icon = '✦',
    breathePhase = 0,
  } = opts;

  const tex = createNeonSignTexture({ text, sub, border, glow, vertical, icon });
  const signMat = new THREE.MeshStandardMaterial({
    map: tex,
    emissive: new THREE.Color(0xffffff),
    emissiveMap: tex,
    emissiveIntensity: 1.32,
    roughness: 0.28,
    metalness: 0.1,
  });
  const frameMat = new THREE.MeshStandardMaterial({ color: 0x161b26, roughness: 0.35, metalness: 0.82 });

  const g = new THREE.Group();
  g.position.set(x, y, z);
  g.rotation.y = rotY;

  const box = new THREE.Mesh(new THREE.BoxGeometry(w + 0.12, h + 0.12, 0.16), frameMat);
  g.add(box);

  // Double-sided lit faces so vertical signs read cleanly from both directions
  const faceGeo = new THREE.PlaneGeometry(w, h);
  const f1 = new THREE.Mesh(faceGeo, signMat);
  f1.position.z = 0.09;
  const f2 = new THREE.Mesh(faceGeo, signMat);
  f2.position.z = -0.09;
  f2.rotation.y = Math.PI;
  g.add(f1, f2);

  scene.add(g);
  ambient.registerBreathingSign(signMat, 1.32, breathePhase);
  return g;
}

/**
 * Builds the entire Neon Magic District P0 world, loads all 6 Blender .glb hero assets,
 * populates buildings, streets, plaza, side alley, 2F walkway, rooftop terrace,
 * distant landmark, lighting, and collision geometry.
 */
export async function buildDistrictWorld(scene, collision, ambient, quality = 'high') {
  // Load all 8 Blender P0.1 GLB models in parallel
  const [
    heroBuildingRaw,
    cafeBuildingRaw,
    boutiqueWestRaw,
    neonFishGLB,
    bounceFlowerGLB,
    boardingDockRaw,
    landmarkSpireRaw,
    streetLampRaw,
  ] = await Promise.all([
    loadGLB('./assets/glb/hero_building_corner.glb'),
    loadGLB('./assets/glb/building_cafe_corner.glb'),
    loadGLB('./assets/glb/building_boutique_west.glb'),
    loadGLB('./assets/glb/neon_fish.glb'),
    loadGLB('./assets/glb/bounce_flower.glb'),
    loadGLB('./assets/glb/boarding_dock.glb'),
    loadGLB('./assets/glb/landmark_spire.glb'),
    loadGLB('./assets/glb/street_lamp.glb'),
  ]);

  // Batch static Blender assets by material for crisp high detail at low draw calls
  const heroBuildingGLB = mergeStaticGLB(heroBuildingRaw);
  const cafeBuildingGLB = mergeStaticGLB(cafeBuildingRaw);
  const boutiqueWestGLB = mergeStaticGLB(boutiqueWestRaw);
  const boardingDockGLB = mergeStaticGLB(boardingDockRaw);
  const landmarkSpireGLB = mergeStaticGLB(landmarkSpireRaw);
  const streetLampGLB = mergeStaticGLB(streetLampRaw);

  const occludableBuildings = [];

  // -------------------------------------------------------------------------
  // 1. GROUND: Rain-Slicked Main Street, Curbed Sidewalks, Plaza, Side Alley
  // -------------------------------------------------------------------------
  const wetAsphalt = createWetAsphaltTextures();
  const roadMat = new THREE.MeshStandardMaterial({
    map: wetAsphalt.map,
    roughnessMap: wetAsphalt.roughnessMap,
    bumpMap: wetAsphalt.bumpMap,
    bumpScale: 0.025,
    roughness: 1.0, // Driven by roughnessMap (0.08 puddles -> 0.74 damp stone)
    metalness: 0.12,
  });

  const mainGround = new THREE.Mesh(new THREE.PlaneGeometry(70, 82), roadMat);
  mainGround.rotation.x = -Math.PI / 2;
  mainGround.position.set(0, 0, -4);
  mainGround.receiveShadow = true;
  scene.add(mainGround);

  // Sidewalks with beveled curb edges
  const sidewalkTex = createStonePaverTextures(2, 16, '#363d4c');
  const sidewalkMat = new THREE.MeshStandardMaterial({
    map: sidewalkTex.map,
    roughnessMap: sidewalkTex.roughnessMap,
    roughness: 0.88,
    metalness: 0.05,
  });
  const curbMat = new THREE.MeshStandardMaterial({ color: 0x4b5364, roughness: 0.72 });

  const swWest = new THREE.Mesh(new THREE.BoxGeometry(2.8, 0.14, 46), sidewalkMat);
  swWest.position.set(-6.6, 0.07, -1);
  swWest.receiveShadow = true;
  scene.add(swWest);

  const swEastSouth = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.14, 14), sidewalkMat);
  swEastSouth.position.set(6.5, 0.07, 14.5);
  swEastSouth.receiveShadow = true;
  scene.add(swEastSouth);

  // Central Plaza Mosaic Stone Deck (汐花街心广场)
  const plazaTex = createStonePaverTextures(6, 5, '#3b4254');
  const plazaMat = new THREE.MeshStandardMaterial({
    map: plazaTex.map,
    roughnessMap: plazaTex.roughnessMap,
    roughness: 0.82,
    metalness: 0.08,
  });
  const plazaDeck = new THREE.Mesh(new THREE.BoxGeometry(15.5, 0.10, 13.5), plazaMat);
  plazaDeck.position.set(1.6, 0.05, -5.5);
  plazaDeck.receiveShadow = true;
  scene.add(plazaDeck);

  // Decorative glowing stone inlay ring around Plaza
  const plazaInlay = new THREE.Mesh(
    new THREE.RingGeometry(3.8, 4.02, 36),
    new THREE.MeshBasicMaterial({ color: 0x36e6d8, transparent: true, opacity: 0.45, side: THREE.DoubleSide })
  );
  plazaInlay.rotation.x = -Math.PI / 2;
  plazaInlay.position.set(1.5, 0.115, -5.5);
  scene.add(plazaInlay);

  // Side Alley cobblestone paving (琥珀侧巷)
  const alleyTex = createStonePaverTextures(2, 10, '#3a3742');
  const alleyMat = new THREE.MeshStandardMaterial({
    map: alleyTex.map,
    roughnessMap: alleyTex.roughnessMap,
    roughness: 0.76,
    metalness: 0.08,
  });
  const alleyStrip = new THREE.Mesh(new THREE.BoxGeometry(4.4, 0.08, 25.5), alleyMat);
  alleyStrip.position.set(14.5, 0.04, -1.2);
  alleyStrip.receiveShadow = true;
  scene.add(alleyStrip);

  // Drainage grates along Main Street curb edges (urban realism detail)
  const grateMat = new THREE.MeshStandardMaterial({ color: 0x1b2028, roughness: 0.45, metalness: 0.78 });
  for (const gz of [-14, -4, 4, 12]) {
    for (const gx of [-5.1, 5.1]) {
      const grate = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.04, 0.72), grateMat);
      grate.position.set(gx, 0.02, gz);
      scene.add(grate);
    }
  }

  // -------------------------------------------------------------------------
  // 2. 10 ARCHITECTURAL BUILDINGS (Blender Hero Corner + 9 Distinct Volumes)
  // -------------------------------------------------------------------------

  // B1: Hero Corner Building (Blender GLB — Starlight Lamp Workshop / 星灯工坊)
  heroBuildingGLB.position.set(-12.2, 0, -4.5);
  scene.add(heroBuildingGLB);
  collision.addSolidBox(-12.2, -4.5, 8.6, 10.6, 15.0);
  occludableBuildings.push(heroBuildingGLB);

  // B2: West South Azure Ceramic Boutique (Blender GLB — fluted pilasters, balconies, skylight)
  boutiqueWestGLB.position.set(-11.8, 0, 11.2);
  scene.add(boutiqueWestGLB);
  collision.addSolidBox(-11.8, 11.2, 7.6, 10.4, 14);
  occludableBuildings.push(boutiqueWestGLB);

  // B3: West North Lantern & Tea House
  const b3 = buildDetailedBuilding({
    w: 7.8, d: 9.6, floors: 4, facadeColor: '#544644', facadeStyle: 'brick',
    trimColor: '#7a695f', windowTint: '#ffc67c', accentColor: 0xff757a, frontFace: '+x',
  });
  b3.position.set(-12.0, 0, -16.2);
  scene.add(b3);
  collision.addSolidBox(-12.0, -16.2, 8.0, 9.8, 16);
  occludableBuildings.push(b3);

  // B4: East South Building WITH TRAVERSABLE ROOFTOP TERRACE (Y = 8.2, future personal space!)
  const b4 = buildDetailedBuilding({
    w: 6.4, d: 8.6, floors: 2, floorH: 4.4, groundH: 3.8,
    facadeColor: '#484d59', facadeStyle: 'stone', trimColor: '#8e8070',
    windowTint: '#ffd696', accentColor: 0xf6b25b, frontFace: '-x', flatWalkableRoof: true,
  });
  b4.position.set(9.8, 0, 4.8);
  scene.add(b4);
  // Solid ONLY up to Y = 8.15 so player walks freely on top at Y = 8.2!
  collision.addSolidBox(9.8, 4.8, 6.4, 8.6, 8.15, 0);

  // B5: East South Corner Cafe (Blender GLB — Warm Mist Cafe / 暖雾咖啡, striped awning & zinc mansard roof)
  cafeBuildingGLB.position.set(10.0, 0, 15.8);
  scene.add(cafeBuildingGLB);
  collision.addSolidBox(10.0, 15.8, 7.0, 8.6, 14);
  occludableBuildings.push(cafeBuildingGLB);

  // B6: East North Gallery & Ribbon Anchor Building
  const b6 = buildDetailedBuilding({
    w: 6.4, d: 7.4, floors: 3, facadeColor: '#363d4d', facadeStyle: 'stone',
    trimColor: '#6b788c', windowTint: '#b8f0ea', accentColor: 0x36e6d8, frontFace: '-x',
  });
  b6.position.set(11.6, 0, -8.5);
  scene.add(b6);
  collision.addSolidBox(11.6, -8.5, 6.6, 7.6, 14);
  occludableBuildings.push(b6);

  // B7: East North Bookshop (夜光书屋)
  const b7 = buildDetailedBuilding({
    w: 7.2, d: 8.4, floors: 4, facadeColor: '#424c4a', facadeStyle: 'tile',
    trimColor: '#7c786a', windowTint: '#ffd898', accentColor: 0xffb36b, frontFace: '-x',
  });
  b7.position.set(11.4, 0, -18.2);
  scene.add(b7);
  collision.addSolidBox(11.4, -18.2, 7.4, 8.6, 16);
  occludableBuildings.push(b7);

  // B8: Side Alley East Shophouse South
  const b8 = buildDetailedBuilding({
    w: 6.4, d: 10.0, floors: 3, facadeColor: '#4b434b', facadeStyle: 'brick',
    trimColor: '#7a6c66', windowTint: '#ffca7e', accentColor: 0xff7075, frontFace: '-x',
  });
  b8.position.set(20.0, 0, 4.5);
  scene.add(b8);
  collision.addSolidBox(20.0, 4.5, 6.6, 10.2, 14);

  // B9: Side Alley East Shophouse North (小巷茶室)
  const b9 = buildDetailedBuilding({
    w: 6.4, d: 10.4, floors: 4, facadeColor: '#3c4552', facadeStyle: 'stone',
    trimColor: '#746c64', windowTint: '#ffd690', accentColor: 0x36e6d8, frontFace: '-x',
  });
  b9.position.set(20.0, 0, -7.2);
  scene.add(b9);
  collision.addSolidBox(20.0, -7.2, 6.6, 10.6, 16);

  // B10: North Gatehouse Framing the Next-District Portal Archway (云汐港入口)
  const gateMat = new THREE.MeshStandardMaterial({ color: 0x242c3d, roughness: 0.48, metalness: 0.45 });
  const gateGlow = new THREE.MeshBasicMaterial({ color: 0x36e6d8 });
  for (const gx of [-6.0, 6.0]) {
    const pillar = new THREE.Mesh(new THREE.BoxGeometry(1.4, 8.2, 1.4), gateMat);
    pillar.position.set(gx, 4.1, -22.5);
    pillar.castShadow = true;
    scene.add(pillar);
    collision.addSolidBox(gx, -22.5, 1.5, 1.5, 8.5);
  }
  const gateBeam = new THREE.Mesh(new THREE.BoxGeometry(13.8, 1.2, 1.6), gateMat);
  gateBeam.position.set(0, 8.1, -22.5);
  scene.add(gateBeam);
  const gateStrip = new THREE.Mesh(new THREE.BoxGeometry(12.2, 0.14, 1.68), gateGlow);
  gateStrip.position.set(0, 7.45, -22.5);
  scene.add(gateStrip);

  // -------------------------------------------------------------------------
  // 3. WALKABLE ELEVATED STRUCTURES: 2F Walkway, Stairs, East Gallery, Rooftop
  // -------------------------------------------------------------------------
  const deckMetalMat = new THREE.MeshStandardMaterial({ color: 0x262e3d, roughness: 0.45, metalness: 0.65 });
  const timberTex = createTimberDeckTexture();
  const timberMat = new THREE.MeshStandardMaterial({ map: timberTex, roughness: 0.68, metalness: 0.04 });
  const railGlassMat = new THREE.MeshStandardMaterial({
    color: 0x6cd8df,
    roughness: 0.12,
    metalness: 0.1,
    transparent: true,
    opacity: 0.34,
  });
  const warmEdgeMat = new THREE.MeshBasicMaterial({ color: 0xffcc7e });

  // (a) West 2F Walkway (Y = 4.2, X ∈ [-8.2, -5.2], Z ∈ [-10.5, 1.8])
  const w2fDeck = new THREE.Mesh(new THREE.BoxGeometry(3.1, 0.28, 12.4), timberMat);
  w2fDeck.position.set(-6.7, 4.06, -4.35);
  w2fDeck.receiveShadow = true;
  w2fDeck.castShadow = true;
  scene.add(w2fDeck);
  collision.addDeck(-8.2, -5.1, -10.5, 1.8, 4.2, 'West2FWalkway');

  // Support columns under West 2F Walkway
  for (const cz of [-9.8, -5.2, -0.6, 1.4]) {
    const col = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.16, 4.0, 10), deckMetalMat);
    col.position.set(-5.35, 2.0, cz);
    scene.add(col);
  }
  // 2F Walkway edge trim & glass railings (leaving opening at Z=-8.5 for Ribbon & Z=-1.5 for Fish Dock)
  const w2fTrim = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.08, 12.4), warmEdgeMat);
  w2fTrim.position.set(-5.15, 4.18, -4.35);
  scene.add(w2fTrim);
  for (const [zA, zB] of [[-6.8, -3.2], [0.2, 1.7]]) {
    const len = zB - zA;
    const rail = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.92, len), railGlassMat);
    rail.position.set(-5.2, 4.68, (zA + zB) * 0.5);
    const cap = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.06, len), deckMetalMat);
    cap.position.set(-5.2, 5.16, (zA + zB) * 0.5);
    scene.add(rail, cap);
  }

  // (b) Public West Staircase (ground Z=7.2 -> West 2F Walkway Z=1.6, Y: 0 -> 4.2)
  const stairSteps = 14;
  for (let i = 0; i < stairSteps; i++) {
    const t = (i + 0.5) / stairSteps;
    const sy = t * 4.2;
    const sz = THREE.MathUtils.lerp(7.2, 1.6, t);
    const step = new THREE.Mesh(new THREE.BoxGeometry(1.9, 0.24, 0.44), deckMetalMat);
    step.position.set(-6.7, sy - 0.12, sz);
    step.receiveShadow = true;
    scene.add(step);
  }
  collision.addRamp(-7.7, -5.7, 1.5, 7.3, 'z', 7.2, 1.6, 0, 4.2);

  // (c) East 2F Gallery (Y = 4.6, X ∈ [5.1, 8.6], Z ∈ [-11.2, -5.0]) — Ribbon landing & Rooftop stair start
  const e2fDeck = new THREE.Mesh(new THREE.BoxGeometry(3.6, 0.28, 6.2), timberMat);
  e2fDeck.position.set(6.85, 4.46, -8.1);
  e2fDeck.receiveShadow = true;
  scene.add(e2fDeck);
  collision.addDeck(5.1, 8.6, -11.2, -5.0, 4.6, 'East2FGallery');

  for (const cz of [-10.8, -5.4]) {
    const col = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.16, 4.4, 10), deckMetalMat);
    col.position.set(5.35, 2.2, cz);
    scene.add(col);
  }

  // (d) East Staircase climbing from East 2F Gallery (Z=-5.0, Y=4.6) -> Rooftop Terrace (Z=0.6, Y=8.2)
  const roofSteps = 12;
  for (let i = 0; i < roofSteps; i++) {
    const t = (i + 0.5) / roofSteps;
    const sy = THREE.MathUtils.lerp(4.6, 8.2, t);
    const sz = THREE.MathUtils.lerp(-5.0, 0.6, t);
    const step = new THREE.Mesh(new THREE.BoxGeometry(1.9, 0.22, 0.48), deckMetalMat);
    step.position.set(7.4, sy - 0.11, sz);
    step.receiveShadow = true;
    scene.add(step);
  }
  collision.addRamp(6.4, 8.4, -5.1, 0.7, 'z', -5.0, 0.6, 4.6, 8.2);

  // (e) Rooftop Terrace Deck (Y = 8.2 on top of Building B4, X ∈ [6.6, 13.0], Z ∈ [0.5, 9.1])
  const roofDeck = new THREE.Mesh(new THREE.BoxGeometry(6.4, 0.18, 8.6), timberMat);
  roofDeck.position.set(9.8, 8.15, 4.8);
  roofDeck.receiveShadow = true;
  scene.add(roofDeck);
  collision.addDeck(6.6, 13.0, 0.5, 9.1, 8.24, 'RooftopTerrace');

  // Rooftop glass safety railings (leaving stair entry open on North edge)
  const rWest = new THREE.Mesh(new THREE.BoxGeometry(0.08, 1.0, 8.5), railGlassMat);
  rWest.position.set(6.65, 8.75, 4.8);
  const rEast = rWest.clone();
  rEast.position.x = 12.95;
  const rSouth = new THREE.Mesh(new THREE.BoxGeometry(6.3, 1.0, 0.08), railGlassMat);
  rSouth.position.set(9.8, 8.75, 9.05);
  scene.add(rWest, rEast, rSouth);

  // Soft radial glow halo materials (zero expensive bloom blowout, crisp warm atmosphere)
  const warmHaloTex = createGlowSpriteTexture('rgba(255,238,195,0.9)', 'rgba(255,170,84,0.45)');
  const tealHaloTex = createGlowSpriteTexture('rgba(195,255,250,0.85)', 'rgba(52,224,210,0.42)');
  const warmHaloMat = new THREE.SpriteMaterial({
    map: warmHaloTex,
    blending: THREE.AdditiveBlending,
    transparent: true,
    opacity: 0.58,
    depthWrite: false,
  });
  const tealHaloMat = new THREE.SpriteMaterial({
    map: tealHaloTex,
    blending: THREE.AdditiveBlending,
    transparent: true,
    opacity: 0.52,
    depthWrite: false,
  });

  function addHalo(x, y, z, scale = 1.9, isTeal = false) {
    const sp = new THREE.Sprite(isTeal ? tealHaloMat : warmHaloMat);
    sp.position.set(x, y, z);
    sp.scale.set(scale, scale, 1);
    scene.add(sp);
    return sp;
  }

  // Helper: stone planter with lush dark-green shrubs & warm fairy-light accents
  const foliageMat = new THREE.MeshStandardMaterial({ color: 0x244638, roughness: 0.82 });
  const foliageLightMat = new THREE.MeshStandardMaterial({ color: 0x2f5a46, roughness: 0.78 });
  const planterStoneMat = new THREE.MeshStandardMaterial({ color: 0x2d3340, roughness: 0.72 });
  const fairyBulbMat = new THREE.MeshBasicMaterial({ color: 0xffe09e });

  function addPlanter(x, y, z, w = 1.4, d = 0.75) {
    const pg = new THREE.Group();
    pg.position.set(x, y, z);
    const box = new THREE.Mesh(new THREE.BoxGeometry(w, 0.52, d), planterStoneMat);
    box.position.y = 0.26;
    box.castShadow = true;
    box.receiveShadow = true;
    pg.add(box);
    const count = Math.max(2, Math.round(w / 0.55));
    for (let i = 0; i < count; i++) {
      const fx = ((i + 0.5) / count - 0.5) * (w - 0.35);
      const bush = new THREE.Mesh(
        new THREE.DodecahedronGeometry(0.32 + (i % 2) * 0.06, 1),
        i % 2 === 0 ? foliageMat : foliageLightMat
      );
      bush.position.set(fx, 0.64, (i % 2 === 0 ? 0.05 : -0.05));
      bush.scale.set(1.05, 0.82, 0.95);
      pg.add(bush);
      const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.045, 6, 6), fairyBulbMat);
      bulb.position.set(fx + 0.12, 0.84, 0.14);
      pg.add(bulb);
    }
    scene.add(pg);
  }

  // Crosswalk stripes at Main Street -> Plaza transition (Z = 1.8)
  const stripeMat = new THREE.MeshStandardMaterial({ color: 0xd4cbb8, roughness: 0.62, metalness: 0.05 });
  for (let i = -4; i <= 4; i++) {
    const st = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.015, 1.85), stripeMat);
    st.position.set(i * 0.96, 0.012, 1.8);
    st.receiveShadow = true;
    scene.add(st);
  }

  // Sidewalk lush planters along Main Street & Plaza edges
  addPlanter(-5.8, 0.14, 12.8, 1.5, 0.72);
  addPlanter(-5.8, 0.14, 9.2, 1.5, 0.72);
  addPlanter(5.8, 0.14, 10.6, 1.4, 0.72);
  addPlanter(6.0, 0.10, -2.5, 1.6, 0.78);
  addPlanter(-4.2, 0.10, -10.8, 1.6, 0.78);

  // Cozy outdoor bistro tables with glowing table lamps outside Warm Mist Cafe (暖雾咖啡)
  for (const bz of [13.2, 15.8]) {
    const tblPost = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.06, 0.72, 8), deckMetalMat);
    tblPost.position.set(5.9, 0.50, bz);
    const tblTop = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.05, 14), timberMat);
    tblTop.position.set(5.9, 0.87, bz);
    const tblLamp = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.08, 0.18, 8), fairyBulbMat);
    tblLamp.position.set(5.9, 0.98, bz);
    scene.add(tblPost, tblTop, tblLamp);
    addHalo(5.9, 1.02, bz, 0.95, false);
  }

  // Warm cross-street festoon light strand framing South Main Street vista (Z = 10.6)
  const festoonPts = [];
  for (let i = 0; i <= 12; i++) {
    const t = i / 12;
    const fx = THREE.MathUtils.lerp(-7.6, 6.6, t);
    const fy = 6.95 - Math.sin(t * Math.PI) * 0.85;
    festoonPts.push(new THREE.Vector3(fx, fy, 10.6));
    if (i > 0 && i < 12 && i % 2 === 1) {
      const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.085, 8, 8), fairyBulbMat);
      bulb.position.set(fx, fy - 0.10, 10.6);
      scene.add(bulb);
      addHalo(fx, fy - 0.10, 10.6, 1.05, false);
    }
  }
  const festoonCurve = new THREE.CatmullRomCurve3(festoonPts);
  scene.add(new THREE.Mesh(new THREE.TubeGeometry(festoonCurve, 20, 0.02, 5, false), deckMetalMat));

  // Rooftop Cozy Lantern Pergola, String Lights, Planters & Lounge Table
  for (const px of [8.2, 11.8]) {
    for (const pz of [3.2, 7.6]) {
      const post = new THREE.Mesh(new THREE.BoxGeometry(0.18, 2.7, 0.18), deckMetalMat);
      post.position.set(px, 9.55, pz);
      scene.add(post);
    }
  }
  for (let i = 0; i < 5; i++) {
    const rz = 3.2 + i * 1.1;
    const slat = new THREE.Mesh(new THREE.BoxGeometry(4.0, 0.12, 0.18), timberMat);
    slat.position.set(10.0, 10.9, rz);
    scene.add(slat);
    // Warm string-light bulbs along pergola rafters
    for (const bx of [8.6, 10.0, 11.4]) {
      const b = new THREE.Mesh(new THREE.SphereGeometry(0.06, 6, 6), fairyBulbMat);
      b.position.set(bx, 10.78, rz);
      scene.add(b);
    }
  }
  const roofBench = new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.45, 0.72), timberMat);
  roofBench.position.set(10.8, 8.46, 5.4);
  const roofTable = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.42, 0.65), timberMat);
  roofTable.position.set(9.1, 8.45, 5.4);
  const tableLantern = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.11, 0.24, 10), fairyBulbMat);
  tableLantern.position.set(9.1, 8.78, 5.4);
  scene.add(roofBench, roofTable, tableLantern);
  addHalo(9.1, 8.85, 5.4, 1.35, false);

  // Rooftop corner planters & warm perimeter deck glow strip
  addPlanter(7.6, 8.24, 8.2, 1.5, 0.75);
  addPlanter(11.8, 8.24, 2.0, 1.5, 0.75);
  const roofEdgeW = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.06, 8.5), warmEdgeMat);
  roofEdgeW.position.set(6.65, 8.26, 4.8);
  scene.add(roofEdgeW);

  const roofLantern = new THREE.Mesh(
    new THREE.SphereGeometry(0.22, 12, 10),
    new THREE.MeshBasicMaterial({ color: 0xffd584 })
  );
  roofLantern.position.set(10.0, 10.45, 5.4);
  scene.add(roofLantern);
  addHalo(10.0, 10.45, 5.4, 2.2, false);

  // -------------------------------------------------------------------------
  // 4. BLENDER PROPS: Boarding Docks, Street Lamps, Distant Spire Landmark
  // -------------------------------------------------------------------------

  // Ground Fish Boarding Dock (East Main Street, Z = 7.5)
  const dockGround = boardingDockGLB.clone();
  dockGround.position.set(5.4, 0, 7.5);
  scene.add(dockGround);
  addHalo(6.45, 2.75, 5.5, 1.9, true);

  // 2F Fish Boarding Dock (West 2F Walkway, Z = -1.5)
  const dock2F = boardingDockGLB.clone();
  dock2F.position.set(-7.1, 4.2, -1.5);
  dock2F.rotation.y = Math.PI;
  scene.add(dock2F);
  addHalo(-8.15, 6.95, 0.5, 1.7, true);

  // Volumetric warm light cone shader for Street Lamps (soft atmospheric haze)
  const lampConeGeo = new THREE.ConeGeometry(2.1, 4.1, 16, 1, true);
  const lampConeMat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    uniforms: {
      uColor: { value: new THREE.Color(0xffbe68) },
    },
    vertexShader: `
      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vViewDir;
      void main() {
        vUv = uv;
        vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
        vNormal = normalize(normalMatrix * normal);
        vViewDir = normalize(-mvPos.xyz);
        gl_Position = projectionMatrix * mvPos;
      }
    `,
    fragmentShader: `
      uniform vec3 uColor;
      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vViewDir;
      void main() {
        float vert = smoothstep(0.0, 0.85, vUv.y) * smoothstep(1.0, 0.72, vUv.y);
        float edge = pow(abs(dot(vNormal, vViewDir)), 1.6);
        gl_FragColor = vec4(uColor, vert * edge * 0.16);
      }
    `,
  });

  // Warm Street Lamps along Main Street & Plaza with soft glow halos + volumetric cones
  const lampSpecs = [
    [-5.4, 15.5, 0],
    [5.4, 14.0, Math.PI],
    [-5.4, 3.5, 0],
    [5.6, -1.5, Math.PI],
    [-5.4, -14.5, 0],
    [5.4, -15.5, Math.PI],
  ];
  for (const [lx, lz, lrot] of lampSpecs) {
    const lamp = streetLampGLB.clone();
    lamp.position.set(lx, 0, lz);
    lamp.rotation.y = lrot;
    scene.add(lamp);
    const dir = lrot === 0 ? 0.90 : -0.90;
    addHalo(lx + dir, 3.94, lz, 2.25, false);
    const cone = new THREE.Mesh(lampConeGeo, lampConeMat);
    cone.position.set(lx + dir, 1.95, lz);
    scene.add(cone);
  }

  // Real Planar Wet-Puddle Reflector across Main Street & Plaza
  const puddleMask = createPuddleMaskTexture();
  const reflector = new WetPuddleReflector(15.5, 34.0, puddleMask, quality === 'high' ? 512 : 256);
  reflector.mesh.position.set(0.2, 0.024, 1.2);
  scene.add(reflector.mesh);

  // Plaza Benches & Planter Bollards
  for (const [bx, bz, ry] of [[5.6, -5.5, Math.PI / 2], [1.5, -10.4, 0]]) {
    const bench = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.44, 0.62), timberMat);
    bench.position.set(bx, 0.28, bz);
    bench.rotation.y = ry;
    bench.castShadow = true;
    scene.add(bench);
  }

  // Side Alley Swaying Hanging Lanterns (warm amber-coral atmosphere)
  const lanternBulbMat = new THREE.MeshBasicMaterial({ color: 0xffb366 });
  for (let i = 0; i < 6; i++) {
    const lz = 8.0 - i * 3.8;
    const wire = new THREE.Mesh(new THREE.BoxGeometry(5.6, 0.03, 0.03), deckMetalMat);
    wire.position.set(14.8, 5.4, lz);
    scene.add(wire);

    const pivot = new THREE.Group();
    const px = 14.8 + (i % 2 === 0 ? -0.8 : 0.8);
    pivot.position.set(px, 5.38, lz);
    const body = new THREE.Mesh(new THREE.SphereGeometry(0.24, 10, 8), lanternBulbMat);
    body.scale.set(0.85, 1.25, 0.85);
    body.position.y = -0.35;
    pivot.add(body);
    const lh = new THREE.Sprite(warmHaloMat);
    lh.position.y = -0.35;
    lh.scale.set(1.6, 1.6, 1);
    pivot.add(lh);
    scene.add(pivot);
    ambient.registerLantern(pivot, i * 1.1);
  }

  // Distant Gothic-Fantasy Citadel Silhouette (星穹圣殿) + Atmospheric Mist Glow
  landmarkSpireGLB.position.set(-2.5, 0, -54);
  landmarkSpireGLB.scale.setScalar(1.32);
  scene.add(landmarkSpireGLB);
  addHalo(-2.5, 42, -56, 38.0, true);

  const farTowerMat = new THREE.MeshStandardMaterial({ color: 0x1b2b4a, roughness: 0.72, metalness: 0.15 });
  const farWinMat = new THREE.MeshBasicMaterial({ color: 0x8bb6e8 });
  const skylineSpecs = [
    [-26, -54, 11, 10, 32],
    [-16, -62, 10, 10, 40],
    [16, -60, 12, 11, 36],
    [28, -52, 11, 10, 29],
    [-34, -36, 12, 12, 24],
    [35, -38, 12, 12, 26],
  ];
  for (const [sx, sz, sw, sd, sh] of skylineSpecs) {
    const t = new THREE.Mesh(new THREE.BoxGeometry(sw, sh, sd), farTowerMat);
    t.position.set(sx, sh / 2, sz);
    scene.add(t);
    const band = new THREE.Mesh(new THREE.BoxGeometry(sw + 0.2, 0.4, sd + 0.2), farWinMat);
    band.position.set(sx, sh - 2.2, sz);
    scene.add(band);
  }

  // -------------------------------------------------------------------------
  // 5. NEON SIGNAGE HIERARCHY (Varied sizes, orientations, crisp typography)
  // -------------------------------------------------------------------------
  // Hero vertical coral-amber sign on Hero Corner Building (mounted to Blender brackets!)
  addNeonSign(scene, ambient, {
    x: -7.1, y: 8.1, z: -8.6, rotY: Math.PI / 2,
    w: 1.35, h: 4.1, text: '星灯工坊', border: '#38f09c', glow: '#e8fff3', vertical: true, icon: '✦', breathePhase: 0.2,
  });
  // Cafe horizontal storefront sign on East South Cafe (cleanly clear of 2F balcony)
  addNeonSign(scene, ambient, {
    x: 6.32, y: 4.18, z: 13.45, rotY: -Math.PI / 2,
    w: 3.1, h: 1.05, text: '暖雾咖啡', sub: 'WARM MIST CAFE', border: '#f6b25b', glow: '#fff0cf', icon: '☕', breathePhase: 1.4,
  });
  // Magic Fish Transit Station Sign (teal guidance, cleanly above dock canopy)
  addNeonSign(scene, ambient, {
    x: 6.3, y: 4.18, z: 7.5, rotY: -Math.PI / 2,
    w: 2.3, h: 0.85, text: '虹鱼站 1F', sub: '空中环线候乘', border: '#34e0d2', glow: '#d8fffb', icon: '◈', breathePhase: 2.1,
  });
  // East Bookshop vertical sign
  addNeonSign(scene, ambient, {
    x: 7.5, y: 8.6, z: -16.8, rotY: -Math.PI / 2,
    w: 1.15, h: 3.4, text: '夜光书屋', border: '#ffb36b', glow: '#fff2d4', vertical: true, icon: '❖', breathePhase: 3.0,
  });
  // Side Alley cozy tea-bar sign
  addNeonSign(scene, ambient, {
    x: 16.5, y: 4.8, z: -5.8, rotY: -Math.PI / 2,
    w: 2.4, h: 0.9, text: '小巷茶室', sub: '琥珀侧巷', border: '#ff7b82', glow: '#ffe7c4', icon: '✿', breathePhase: 0.9,
  });
  // Next-District Gate Portal Sign
  addNeonSign(scene, ambient, {
    x: 0, y: 8.2, z: -21.6, rotY: 0,
    w: 5.4, h: 1.4, text: '云汐港 · 下一街区', sub: 'NEXT DISTRICT ↗', border: '#34e0d2', glow: '#eefcff', icon: '✧', breathePhase: 2.6,
  });

  // -------------------------------------------------------------------------
  // 6. LIGHTING ARCHITECTURE (Arcane Cobalt-Blue Sky + Warm Honey Street + Emerald Focal)
  // -------------------------------------------------------------------------
  const hemi = new THREE.HemisphereLight(0x5d88d6, 0x4f352a, 1.18);
  scene.add(hemi);

  // Soft moonlight directional shadow caster (tight shadow frustum per threejs-haussmann-pbr)
  const moonDir = new THREE.DirectionalLight(0xa6c8ff, 1.05);
  moonDir.position.set(16, 36, 18);
  moonDir.castShadow = true;
  moonDir.shadow.mapSize.set(quality === 'high' ? 1024 : 512, quality === 'high' ? 1024 : 512);
  moonDir.shadow.camera.left = -26;
  moonDir.shadow.camera.right = 26;
  moonDir.shadow.camera.top = 26;
  moonDir.shadow.camera.bottom = -26;
  moonDir.shadow.camera.near = 5;
  moonDir.shadow.camera.far = 75;
  moonDir.shadow.normalBias = 0.03;
  moonDir.shadow.bias = -0.0004;
  scene.add(moonDir);

  // 4 strategic local fill lights (Warm Honey Street + Emerald Hero Corner + Teal Plaza + Cozy Alley)
  const localLights = [
    { color: 0xffb85c, intensity: 6.2, dist: 25, pos: [0.0, 4.8, 12.2] },   // Main Street warm honey wash
    { color: 0x36f296, intensity: 6.0, dist: 22, pos: [-6.8, 4.8, 0.2] },   // Hero Chamfer Corner emerald focal wash!
    { color: 0x34e2d4, intensity: 4.8, dist: 22, pos: [1.5, 5.5, -7.5] },   // Plaza & Ribbon teal magic wash
    { color: 0xffb664, intensity: 5.2, dist: 24, pos: [13.5, 6.2, 2.5] },   // Side Alley & Rooftop warm wash
  ];
  const pointLights = [];
  for (const cfg of localLights) {
    const pl = new THREE.PointLight(cfg.color, cfg.intensity, cfg.dist, 1.4);
    pl.position.set(...cfg.pos);
    scene.add(pl);
    pointLights.push(pl);
  }

  return {
    neonFishGLB,
    bounceFlowerGLB,
    occludableBuildings,
    moonDir,
    pointLights,
    reflector,
  };
}
