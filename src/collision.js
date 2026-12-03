import * as THREE from 'three';

/**
 * Multi-level walkable surfaces, ramps/stairs, Luminous Ribbon bridge,
 * building AABB colliders, and safe recovery bounds.
 */
export class DistrictCollision {
  constructor() {
    this.solids = []; // { minX, maxX, minZ, maxZ, minY, maxY }
    this.decks = [];  // { minX, maxX, minZ, maxZ, y, name }
    this.ramps = [];  // { minX, maxX, minZ, maxZ, axis:'z'|'x', startVal, endVal, yStart, yEnd }
    this.ribbon = {
      minX: -5.6,
      maxX: 5.6,
      centerZ: -8.5,
      halfWidth: 1.35,
      yStart: 4.2,
      yEnd: 4.6,
      archLift: 0.85,
    };
    this.worldBounds = { minX: -21, maxX: 22, minZ: -23.2, maxZ: 21.5 };
    this.safeSpawn = new THREE.Vector3(0, 0, 14.5);
  }

  addSolidBox(cx, cz, w, d, maxY = 20, minY = 0) {
    this.solids.push({
      minX: cx - w / 2,
      maxX: cx + w / 2,
      minZ: cz - d / 2,
      maxZ: cz + d / 2,
      minY,
      maxY,
    });
  }

  addDeck(minX, maxX, minZ, maxZ, y, name = 'deck') {
    this.decks.push({ minX, maxX, minZ, maxZ, y, name });
  }

  addRamp(minX, maxX, minZ, maxZ, axis, startVal, endVal, yStart, yEnd) {
    this.ramps.push({ minX, maxX, minZ, maxZ, axis, startVal, endVal, yStart, yEnd });
  }

  getRibbonY(x) {
    const r = this.ribbon;
    const t = THREE.MathUtils.clamp((x - r.minX) / (r.maxX - r.minX), 0, 1);
    const linear = THREE.MathUtils.lerp(r.yStart, r.yEnd, t);
    const arch = Math.sin(t * Math.PI) * r.archLift;
    return linear + arch;
  }

  isOnRibbon(x, z, y) {
    const r = this.ribbon;
    if (x < r.minX - 0.35 || x > r.maxX + 0.35) return false;
    if (Math.abs(z - r.centerZ) > r.halfWidth) return false;
    const ry = this.getRibbonY(x);
    return Math.abs(y - ry) < 1.35;
  }

  /**
   * Computes walkable support height at (x, z) given currentY so upper decks
   * don't snap ground walkers upward and walking off a ledge drops smoothly.
   */
  sampleSurfaceHeight(x, z, currentY) {
    let bestY = 0; // Main ground street / plaza / alley

    // 1. Check elevated decks
    for (const d of this.decks) {
      if (x >= d.minX && x <= d.maxX && z >= d.minZ && z <= d.maxZ) {
        if (currentY >= d.y - 0.75 && d.y > bestY) {
          bestY = d.y;
        }
      }
    }

    // 2. Check stairs / ramps
    for (const r of this.ramps) {
      if (x >= r.minX && x <= r.maxX && z >= r.minZ && z <= r.maxZ) {
        const val = r.axis === 'z' ? z : x;
        const t = THREE.MathUtils.clamp((val - r.startVal) / (r.endVal - r.startVal), 0, 1);
        const ry = THREE.MathUtils.lerp(r.yStart, r.yEnd, t);
        if (currentY >= ry - 0.95 && ry > bestY) {
          bestY = ry;
        }
      }
    }

    // 3. Check Luminous Ribbon bridge
    const rb = this.ribbon;
    if (x >= rb.minX - 0.35 && x <= rb.maxX + 0.35 && Math.abs(z - rb.centerZ) <= rb.halfWidth) {
      const ry = this.getRibbonY(x);
      if (currentY >= ry - 0.95 && ry > bestY) {
        bestY = ry;
      }
    }

    return bestY;
  }

  /**
   * Resolves horizontal movement against building colliders and district perimeter.
   * Respects elevated surfaces so players on Rooftop/2F decks aren't blocked by lower walls.
   */
  resolveHorizontal(nextX, nextZ, currentY, radius = 0.42) {
    let x = THREE.MathUtils.clamp(nextX, this.worldBounds.minX + radius, this.worldBounds.maxX - radius);
    let z = THREE.MathUtils.clamp(nextZ, this.worldBounds.minZ + radius, this.worldBounds.maxZ - radius);

    // Keep player safely inside Luminous Ribbon width while crossing
    const rb = this.ribbon;
    if (currentY > 3.5 && x > rb.minX + 0.25 && x < rb.maxX - 0.25) {
      const minZ = rb.centerZ - (rb.halfWidth - 0.28);
      const maxZ = rb.centerZ + (rb.halfWidth - 0.28);
      z = THREE.MathUtils.clamp(z, minZ, maxZ);
    }

    for (let iter = 0; iter < 2; iter++) {
      for (const s of this.solids) {
        // Ignore colliders entirely below our feet or above our head
        if (currentY >= s.maxY - 0.25 || currentY + 1.65 <= s.minY) continue;

        const closestX = THREE.MathUtils.clamp(x, s.minX, s.maxX);
        const closestZ = THREE.MathUtils.clamp(z, s.minZ, s.maxZ);
        const dx = x - closestX;
        const dz = z - closestZ;
        const distSq = dx * dx + dz * dz;

        if (distSq < radius * radius) {
          if (distSq > 1e-6) {
            const dist = Math.sqrt(distSq);
            const push = radius - dist;
            x += (dx / dist) * push;
            z += (dz / dist) * push;
          } else {
            // Inside box: push out via nearest face
            const dl = Math.abs(x - s.minX);
            const dr = Math.abs(s.maxX - x);
            const dn = Math.abs(z - s.minZ);
            const ds = Math.abs(s.maxZ - z);
            const m = Math.min(dl, dr, dn, ds);
            if (m === dl) x = s.minX - radius;
            else if (m === dr) x = s.maxX + radius;
            else if (m === dn) z = s.minZ - radius;
            else z = s.maxZ + radius;
          }
        }
      }
    }

    return { x, z };
  }

  /**
   * Returns friendly zone label for the top-left HUD.
   */
  getZoneInfo(pos) {
    if (pos.y > 7.4 && pos.x > 5.5) {
      return { name: '星露屋顶平台', sub: '高空观景 · 预留个人空间' };
    }
    if (this.isOnRibbon(pos.x, pos.z, pos.y)) {
      return { name: '流光空中长带', sub: '魔法浮空通道' };
    }
    if (pos.y > 3.5) {
      return { name: '二层霓虹连廊', sub: '俯瞰主街 · 连接长带与鱼站' };
    }
    if (pos.z < -19.5) {
      return { name: '云汐港入口', sub: '后续街区衔接门廊' };
    }
    if (pos.x > 10.5) {
      return { name: '琥珀侧巷', sub: '暖灯小径 · 街区环路' };
    }
    if (pos.z < 1.5 && pos.z > -12.5 && pos.x > -6.5 && pos.x < 10.5) {
      return { name: '汐花街心广场', sub: '弹跳花互动 · 公共活动区' };
    }
    return { name: '星霓主街', sub: '霓虹魔法街区 · P0' };
  }

  isSafePosition(pos) {
    if (!pos || !Number.isFinite(pos.x) || !Number.isFinite(pos.y) || !Number.isFinite(pos.z)) return false;
    if (pos.y < -1.5 || pos.y > 22) return false;
    if (pos.x < this.worldBounds.minX || pos.x > this.worldBounds.maxX) return false;
    if (pos.z < this.worldBounds.minZ || pos.z > this.worldBounds.maxZ) return false;
    return true;
  }
}
