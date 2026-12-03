"""
Neon Magic District (P0) - Headless Blender 4.0 Asset Pipeline
Generates .blend source files and exports optimized .glb runtime assets.

Run via:
  blender --background --python games/neon-magic-district/source/blender/build_assets.py
"""
import os
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
GAME_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
GLB_DIR = os.path.join(GAME_ROOT, "assets", "glb")
BLEND_DIR = SCRIPT_DIR
os.makedirs(GLB_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_pbr_mat(name, base_color, roughness=0.5, metallic=0.0,
                 emission_color=None, emission_strength=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission_color is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emission_color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        mat.blend_method = "BLEND"
    return mat


def add_box(name, size, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.0, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel,
            segments=2,
            affect="EDGES",
            clamp_overlap=True,
        )
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    if mat:
        obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def add_cylinder(name, radius, depth, vertices=16, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=vertices,
        radius1=radius,
        radius2=radius,
        depth=depth,
    )
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    if mat:
        obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def add_tapered_cyl(name, r1, r2, depth, vertices=16, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=vertices,
        radius1=r1,
        radius2=r2,
        depth=depth,
    )
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    if mat:
        obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def auto_uv_and_smooth(objects, smooth_angle_deg=35.0):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        if obj.type != "MESH":
            continue
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        mesh = obj.data
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        # Generate clean box/cubic UVs via bmesh projection for reliable tiling
        bm = bmesh.new()
        bm.from_mesh(mesh)
        uv_layer = bm.loops.layers.uv.verify()
        for face in bm.faces:
            n = face.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for loop in face.loops:
                co = loop.vert.co
                if az >= ax and az >= ay:
                    loop[uv_layer].uv = (co.x * 0.5, co.y * 0.5)
                elif ax >= ay and ax >= az:
                    loop[uv_layer].uv = (co.y * 0.5, co.z * 0.5)
                else:
                    loop[uv_layer].uv = (co.x * 0.5, co.z * 0.5)
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        obj.select_set(False)


def save_and_export(name):
    blend_path = os.path.join(BLEND_DIR, f"{name}.blend")
    glb_path = os.path.join(GLB_DIR, f"{name}.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    print(f"[Blender] Exported {name}.glb ({os.path.getsize(glb_path)} bytes)")


# ---------------------------------------------------------------------------
# 1. HERO CORNER BUILDING (Starlight Lamp Workshop / 星灯工坊)
#    Blender Z-up -> exported as Y-up glTF. Footprint: 8.6m x 10.6m, Height: 12.6m
# ---------------------------------------------------------------------------
def build_hero_building_corner():
    clear_scene()
    root = bpy.data.objects.new("HeroBuildingRoot", None)
    bpy.context.collection.objects.link(root)

    m_stone = make_pbr_mat("WarmLimestone", (0.29, 0.27, 0.26), roughness=0.78, metallic=0.02)
    m_plinth = make_pbr_mat("DarkGranitePlinth", (0.13, 0.14, 0.16), roughness=0.58, metallic=0.05)
    m_trim = make_pbr_mat("ChampagneTrim", (0.45, 0.39, 0.33), roughness=0.42, metallic=0.35)
    m_bronze = make_pbr_mat("DarkBronze", (0.12, 0.11, 0.10), roughness=0.32, metallic=0.82)
    m_wood = make_pbr_mat("WarmWalnut", (0.24, 0.14, 0.09), roughness=0.55, metallic=0.0)
    m_glass = make_pbr_mat("ShopGlass", (0.14, 0.22, 0.28), roughness=0.10, metallic=0.15, alpha=0.45)
    m_warm_int = make_pbr_mat("WarmInteriorGlow", (0.98, 0.72, 0.38), roughness=0.4,
                              emission_color=(1.0, 0.72, 0.36), emission_strength=2.2)
    m_amber_lamp = make_pbr_mat("PendantLamp", (1.0, 0.80, 0.45), roughness=0.2,
                                emission_color=(1.0, 0.76, 0.38), emission_strength=4.5)
    m_teal_accent = make_pbr_mat("TealNeonTrim", (0.18, 0.90, 0.84), roughness=0.2,
                                 emission_color=(0.16, 0.92, 0.85), emission_strength=3.2)
    m_coral_accent = make_pbr_mat("CoralNeonTrim", (1.0, 0.42, 0.45), roughness=0.2,
                                  emission_color=(1.0, 0.40, 0.44), emission_strength=3.4)

    objs = []
    W, D = 8.4, 10.4

    # Ground plinth & main upper shell
    objs.append(add_box("Plinth", (W + 0.24, D + 0.24, 0.55), (0, 0, 0.275), mat=m_plinth, bevel=0.04, parent=root))
    # Ground floor recessed interior core (visible through shopfront glass)
    objs.append(add_box("ShopInteriorCore", (W - 1.2, D - 1.2, 3.6), (0, 0, 2.2), mat=m_warm_int, parent=root))
    # Shopfront interior display counter & hanging pendant lamps (east facade faces +X in Blender -> +X in glTF)
    objs.append(add_box("DisplayCounterE", (0.7, 5.2, 0.95), (W / 2 - 0.85, 0, 1.0), mat=m_wood, bevel=0.03, parent=root))
    for iy in (-2.2, 0.0, 2.2):
        objs.append(add_cylinder(f"LampCord_{iy}", 0.015, 0.9, 8, (W / 2 - 0.75, iy, 3.45), mat=m_bronze, parent=root))
        objs.append(add_tapered_cyl(f"LampShade_{iy}", 0.22, 0.10, 0.24, 12, (W / 2 - 0.75, iy, 2.95), mat=m_amber_lamp, parent=root))

    # Ground floor structural stone piers (creating genuine 3D recessed shopfront bays)
    for px in (-W / 2 + 0.38, W / 2 - 0.38):
        for py in (-D / 2 + 0.38, -1.65, 1.65, D / 2 - 0.38):
            objs.append(add_box(f"Pier_{px:.1f}_{py:.1f}", (0.76, 0.76, 3.85), (px, py, 2.45), mat=m_stone, bevel=0.04, parent=root))
    # Shopfront glass panes on East (+X) and South (-Y) facades
    objs.append(add_box("ShopGlassE", (0.06, D - 1.2, 3.3), (W / 2 - 0.22, 0, 2.25), mat=m_glass, parent=root))
    objs.append(add_box("ShopGlassS", (W - 1.2, 0.06, 3.3), (0, -D / 2 + 0.22, 2.25), mat=m_glass, parent=root))
    # Bronze mullions for shopfront
    for my in (-3.3, -1.65, 0.0, 1.65, 3.3):
        objs.append(add_box(f"ShopMullionE_{my}", (0.10, 0.08, 3.35), (W / 2 - 0.18, my, 2.25), mat=m_bronze, parent=root))
    # Ground floor awning over East shopfront
    objs.append(add_box("AwningBeamE", (1.35, D - 0.6, 0.16), (W / 2 + 0.55, 0, 3.85), rot=(0, 0.14, 0), mat=m_bronze, bevel=0.02, parent=root))
    objs.append(add_box("AwningNeonStrip", (0.08, D - 0.8, 0.08), (W / 2 + 1.18, 0, 3.74), mat=m_coral_accent, parent=root))

    # 2nd & 3rd floor main massing (Y=4.2 to 11.4 in glTF -> Z=4.2 to 11.4 in Blender)
    objs.append(add_box("UpperMass", (W, D, 7.2), (0, 0, 7.8), mat=m_stone, bevel=0.05, parent=root))
    # Belt courses / cornices with 3D overhang
    for cz, h, ov in ((4.25, 0.34, 0.32), (7.85, 0.26, 0.24), (11.45, 0.42, 0.48)):
        objs.append(add_box(f"Cornice_{cz}", (W + ov * 2, D + ov * 2, h), (0, 0, cz), mat=m_trim, bevel=0.04, parent=root))

    # Recessed Upper Windows with 3D frames, sills, and warm backlit glass (East +X & South -Y)
    for floor_z in (5.95, 9.55):
        for wy in (-3.2, -1.1, 1.1, 3.2):
            # Window surround & protruding sill
            objs.append(add_box(f"WinFrameE_{floor_z}_{wy}", (0.24, 1.35, 1.95), (W / 2 + 0.02, wy, floor_z), mat=m_bronze, bevel=0.02, parent=root))
            objs.append(add_box(f"WinSillE_{floor_z}_{wy}", (0.36, 1.52, 0.14), (W / 2 + 0.10, wy, floor_z - 0.98), mat=m_trim, bevel=0.02, parent=root))
            objs.append(add_box(f"WinPaneE_{floor_z}_{wy}", (0.08, 1.16, 1.72), (W / 2 + 0.08, wy, floor_z), mat=m_warm_int, parent=root))
            # Center mullion bar
            objs.append(add_box(f"WinMulE_{floor_z}_{wy}", (0.14, 0.06, 1.76), (W / 2 + 0.10, wy, floor_z), mat=m_bronze, parent=root))
            objs.append(add_box(f"WinMulH_{floor_z}_{wy}", (0.14, 1.18, 0.06), (W / 2 + 0.10, wy, floor_z + 0.22), mat=m_bronze, parent=root))
        for wx in (-2.4, 0.0, 2.4):
            objs.append(add_box(f"WinFrameS_{floor_z}_{wx}", (1.35, 0.24, 1.95), (wx, -D / 2 - 0.02, floor_z), mat=m_bronze, bevel=0.02, parent=root))
            objs.append(add_box(f"WinSillS_{floor_z}_{wx}", (1.52, 0.36, 0.14), (wx, -D / 2 - 0.10, floor_z - 0.98), mat=m_trim, bevel=0.02, parent=root))
            objs.append(add_box(f"WinPaneS_{floor_z}_{wx}", (1.16, 0.08, 1.72), (wx, -D / 2 - 0.08, floor_z), mat=m_warm_int, parent=root))

    # Rooftop parapet & glass conservatory pergola
    objs.append(add_box("ParapetN", (W + 0.3, 0.38, 0.95), (0, D / 2 - 0.1, 12.05), mat=m_stone, bevel=0.03, parent=root))
    objs.append(add_box("ParapetS", (W + 0.3, 0.38, 0.95), (0, -D / 2 + 0.1, 12.05), mat=m_stone, bevel=0.03, parent=root))
    objs.append(add_box("ParapetW", (0.38, D + 0.3, 0.95), (-W / 2 + 0.1, 0, 12.05), mat=m_stone, bevel=0.03, parent=root))
    objs.append(add_box("ParapetE", (0.38, D + 0.3, 0.95), (W / 2 - 0.1, 0, 12.05), mat=m_stone, bevel=0.03, parent=root))
    # Rooftop glowing conservatory pavilion
    objs.append(add_box("RoofPavilionCore", (4.2, 5.2, 2.3), (-0.6, 0.4, 12.8), mat=m_warm_int, parent=root))
    for px in (-2.7, 1.5):
        for py in (-2.2, 0.4, 3.0):
            objs.append(add_box(f"RoofCol_{px}_{py}", (0.22, 0.22, 2.6), (px, py, 12.95), mat=m_bronze, parent=root))
    objs.append(add_box("RoofCanopy", (4.9, 5.8, 0.22), (-0.6, 0.4, 14.3), mat=m_bronze, bevel=0.03, parent=root))
    objs.append(add_box("RoofHaloNeon", (4.98, 5.88, 0.08), (-0.6, 0.4, 14.22), mat=m_teal_accent, parent=root))

    # Structural sign mounting brackets on East facade (for vertical neon sign)
    for bz in (6.4, 9.8):
        objs.append(add_box(f"SignBracket_{bz}", (1.25, 0.12, 0.12), (W / 2 + 0.62, -D / 2 + 0.55, bz), mat=m_bronze, parent=root))

    auto_uv_and_smooth(objs)
    save_and_export("hero_building_corner")


# ---------------------------------------------------------------------------
# 2. SKY NEON FISH (空中霓虹鱼)
#    Graceful, slender, translucent core + luminous neon ribs + articulated fins.
#    Faces +Y in Blender -> -Z in glTF (or we orient cleanly along +Z forward).
# ---------------------------------------------------------------------------
def build_neon_fish():
    clear_scene()
    root = bpy.data.objects.new("NeonFishRoot", None)
    bpy.context.collection.objects.link(root)

    m_core = make_pbr_mat("FishGlassCore", (0.06, 0.58, 0.72), roughness=0.14, metallic=0.12,
                          emission_color=(0.06, 0.52, 0.68), emission_strength=0.85, alpha=0.72)
    m_neon_teal = make_pbr_mat("FishNeonTeal", (0.10, 0.88, 0.86), roughness=0.22,
                               emission_color=(0.08, 0.88, 0.86), emission_strength=1.65)
    m_neon_gold = make_pbr_mat("FishNeonGold", (0.98, 0.54, 0.20), roughness=0.22,
                               emission_color=(0.98, 0.52, 0.18), emission_strength=1.65)
    m_frame = make_pbr_mat("FishBronzeSpine", (0.16, 0.14, 0.14), roughness=0.28, metallic=0.88)
    m_saddle = make_pbr_mat("FishSaddle", (0.28, 0.18, 0.13), roughness=0.45, metallic=0.2)

    objs = []

    # Sculpted streamlined body (lofted elliptical rings along Y: +2.4 head to -2.2 tail)
    bm = bmesh.new()
    profile = [
        (2.45, 0.04, 0.04),
        (2.10, 0.32, 0.42),
        (1.45, 0.58, 0.78),
        (0.55, 0.68, 0.92),
        (-0.35, 0.54, 0.74),
        (-1.25, 0.30, 0.42),
        (-2.00, 0.10, 0.16),
    ]
    seg = 16
    rings = []
    for y, rx, rz in profile:
        ring = []
        for i in range(seg):
            a = 2.0 * math.pi * i / seg
            v = bm.verts.new((math.cos(a) * rx, y, math.sin(a) * rz))
            ring.append(v)
        rings.append(ring)
    for r_idx in range(len(rings) - 1):
        r0, r1 = rings[r_idx], rings[r_idx + 1]
        for i in range(seg):
            ni = (i + 1) % seg
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    # Cap nose and tail
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    mesh = bpy.data.meshes.new("BodyCore")
    bm.to_mesh(mesh)
    bm.free()
    body = bpy.data.objects.new("BodyCore", mesh)
    bpy.context.collection.objects.link(body)
    body.data.materials.append(m_core)
    body.parent = root
    objs.append(body)

    # Luminous Neon Contour Ribs wrapping the body (structural elegance, no cartoon eyes!)
    for idx, (y, rx, rz) in enumerate(profile[1:-1]):
        bm_r = bmesh.new()
        r_seg = 24
        tube_r = 0.038
        ring_verts = []
        for i in range(r_seg):
            a = 2.0 * math.pi * i / r_seg
            cx, cz = math.cos(a) * (rx + 0.05), math.sin(a) * (rz + 0.05)
            nx, nz = math.cos(a), math.sin(a)
            sub = []
            for j in range(6):
                b = 2.0 * math.pi * j / 6
                vx = cx + nx * math.cos(b) * tube_r
                vy = y + math.sin(b) * tube_r
                vz = cz + nz * math.cos(b) * tube_r
                sub.append(bm_r.verts.new((vx, vy, vz)))
            ring_verts.append(sub)
        for i in range(r_seg):
            ni = (i + 1) % r_seg
            for j in range(6):
                nj = (j + 1) % 6
                bm_r.faces.new((ring_verts[i][j], ring_verts[ni][j], ring_verts[ni][nj], ring_verts[i][nj]))
        rmesh = bpy.data.meshes.new(f"NeonRib_{idx}")
        bm_r.to_mesh(rmesh)
        bm_r.free()
        robj = bpy.data.objects.new(f"NeonRib_{idx}", rmesh)
        bpy.context.collection.objects.link(robj)
        robj.data.materials.append(m_neon_teal if idx % 2 == 0 else m_neon_gold)
        robj.parent = root
        objs.append(robj)

    # Metallic Spine Keel & Boarding Saddle Platform on top of fish
    objs.append(add_box("SpineKeel", (0.10, 3.8, 0.14), (0, 0.3, 0.88), mat=m_frame, bevel=0.02, parent=root))
    objs.append(add_box("SaddleDeck", (0.95, 1.35, 0.12), (0, 0.35, 0.98), mat=m_saddle, bevel=0.03, parent=root))
    objs.append(add_box("SaddleRailL", (0.06, 1.25, 0.36), (-0.46, 0.35, 1.18), mat=m_frame, parent=root))
    objs.append(add_box("SaddleRailR", (0.06, 1.25, 0.36), (0.46, 0.35, 1.18), mat=m_frame, parent=root))
    objs.append(add_box("SaddleGlow", (0.86, 1.25, 0.04), (0, 0.35, 1.05), mat=m_neon_gold, parent=root))

    # Articulated Tail Fin (pivoted at Y = -1.95 for smooth swimming wave in Three.js)
    tail_pivot = bpy.data.objects.new("TailFinPivot", None)
    bpy.context.collection.objects.link(tail_pivot)
    tail_pivot.location = (0, -1.95, 0)
    tail_pivot.parent = root

    bm_t = bmesh.new()
    # Flowing forked ribbon tail
    v0 = bm_t.verts.new((-0.05, 0.0, 0.14))
    v1 = bm_t.verts.new((0.05, 0.0, 0.14))
    v2 = bm_t.verts.new((-0.05, 0.0, -0.14))
    v3 = bm_t.verts.new((0.05, 0.0, -0.14))
    v4 = bm_t.verts.new((-0.02, -1.55, 1.25))
    v5 = bm_t.verts.new((0.02, -1.55, 1.25))
    v6 = bm_t.verts.new((-0.02, -0.85, 0.0))
    v7 = bm_t.verts.new((0.02, -0.85, 0.0))
    v8 = bm_t.verts.new((-0.02, -1.45, -1.10))
    v9 = bm_t.verts.new((0.02, -1.45, -1.10))
    # Upper lobe & lower lobe
    bm_t.faces.new((v0, v1, v5, v4))
    bm_t.faces.new((v0, v4, v6, v2))
    bm_t.faces.new((v1, v3, v7, v5))
    bm_t.faces.new((v2, v6, v8))
    bm_t.faces.new((v3, v9, v7))
    bm_t.faces.new((v2, v8, v9, v3))
    bm_t.faces.new((v4, v5, v7, v6))
    bm_t.faces.new((v6, v7, v9, v8))
    tmesh = bpy.data.meshes.new("TailFinMesh")
    bm_t.to_mesh(tmesh)
    bm_t.free()
    tail_obj = bpy.data.objects.new("TailFinMesh", tmesh)
    bpy.context.collection.objects.link(tail_obj)
    tail_obj.data.materials.append(m_neon_gold)
    tail_obj.parent = tail_pivot
    objs.append(tail_obj)

    # Articulated Pectoral Fins (Left & Right)
    for side, sgn in (("LeftFinPivot", -1.0), ("RightFinPivot", 1.0)):
        fp = bpy.data.objects.new(side, None)
        bpy.context.collection.objects.link(fp)
        fp.location = (sgn * 0.62, 0.75, -0.18)
        fp.parent = root
        fin = add_box(f"{side}_Blade", (1.25, 0.75, 0.045), (sgn * 0.58, -0.22, -0.08),
                      rot=(0.12, sgn * 0.25, sgn * -0.45), mat=m_neon_teal, bevel=0.015, parent=fp)
        objs.append(fin)

    # Dorsal Ribbon Fin
    objs.append(add_box("DorsalFin", (0.045, 1.55, 0.55), (0, -0.55, 1.02), rot=(-0.22, 0, 0), mat=m_neon_teal, bevel=0.015, parent=root))

    auto_uv_and_smooth(objs)
    save_and_export("neon_fish")


# ---------------------------------------------------------------------------
# 3. BOUNCE FLOWER (广场弹跳花)
#    Stone architectural planter + 8 individually pivoted petals + glowing center pad.
# ---------------------------------------------------------------------------
def build_bounce_flower():
    clear_scene()
    root = bpy.data.objects.new("BounceFlowerRoot", None)
    bpy.context.collection.objects.link(root)

    m_stone = make_pbr_mat("PlanterStone", (0.20, 0.22, 0.25), roughness=0.72, metallic=0.05)
    m_bronze = make_pbr_mat("FlowerBronze", (0.22, 0.19, 0.16), roughness=0.35, metallic=0.80)
    m_petal_outer = make_pbr_mat("PetalCoral", (0.96, 0.30, 0.42), roughness=0.28,
                                 emission_color=(0.95, 0.28, 0.40), emission_strength=1.15)
    m_petal_inner = make_pbr_mat("PetalTeal", (0.10, 0.82, 0.78), roughness=0.25,
                                 emission_color=(0.08, 0.80, 0.76), emission_strength=1.35)
    m_pad = make_pbr_mat("CenterGlowPad", (1.0, 0.72, 0.28), roughness=0.20,
                         emission_color=(1.0, 0.68, 0.24), emission_strength=1.75)

    objs = []
    # Octagonal stepped stone planter
    objs.append(add_cylinder("PlanterBase", 2.05, 0.36, 8, (0, 0, 0.18), mat=m_stone, parent=root))
    objs.append(add_tapered_cyl("PlanterRim", 1.85, 1.98, 0.26, 8, (0, 0, 0.46), mat=m_bronze, parent=root))
    objs.append(add_cylinder("CalyxCore", 1.05, 0.42, 16, (0, 0, 0.65), mat=m_bronze, parent=root))

    # Glowing Center Pad (moves vertically on bounce)
    pad_pivot = bpy.data.objects.new("CenterPadPivot", None)
    bpy.context.collection.objects.link(pad_pivot)
    pad_pivot.location = (0, 0, 0.88)
    pad_pivot.parent = root
    objs.append(add_tapered_cyl("CenterPad", 0.96, 0.82, 0.22, 16, (0, 0, 0), mat=m_pad, parent=pad_pivot))

    # 8 Outer Petals with individual radial pivots so Three.js can open/close them smoothly
    for i in range(8):
        angle = 2.0 * math.pi * i / 8.0
        pp = bpy.data.objects.new(f"PetalPivot_{i}", None)
        bpy.context.collection.objects.link(pp)
        pp.location = (math.cos(angle) * 0.85, math.sin(angle) * 0.85, 0.72)
        pp.rotation_euler = (0, 0, angle)
        pp.parent = root

        # Sculpted curved petal
        p_main = add_box(f"PetalBlade_{i}", (1.15, 0.62, 0.10), (0.58, 0, 0.28),
                         rot=(0, -0.42, 0), mat=m_petal_outer if i % 2 == 0 else m_petal_inner, bevel=0.035, parent=pp)
        p_tip = add_box(f"PetalTip_{i}", (0.58, 0.42, 0.08), (1.28, 0, 0.56),
                        rot=(0, -0.18, 0), mat=m_petal_inner if i % 2 == 0 else m_petal_outer, bevel=0.025, parent=pp)
        objs.extend([p_main, p_tip])

    auto_uv_and_smooth(objs)
    save_and_export("bounce_flower")


# ---------------------------------------------------------------------------
# 4. BOARDING DOCK (魔法候乘平台)
# ---------------------------------------------------------------------------
def build_boarding_dock():
    clear_scene()
    root = bpy.data.objects.new("BoardingDockRoot", None)
    bpy.context.collection.objects.link(root)

    m_stone = make_pbr_mat("DockStone", (0.18, 0.20, 0.23), roughness=0.62)
    m_bronze = make_pbr_mat("DockBronze", (0.15, 0.14, 0.13), roughness=0.30, metallic=0.85)
    m_glass = make_pbr_mat("DockGlass", (0.20, 0.38, 0.48), roughness=0.10, metallic=0.1, alpha=0.45)
    m_teal = make_pbr_mat("DockBeaconTeal", (0.20, 0.94, 0.88), roughness=0.2,
                          emission_color=(0.18, 0.96, 0.88), emission_strength=3.6)

    objs = []
    # Platform step
    objs.append(add_box("DockDeck", (2.8, 4.4, 0.22), (0, 0, 0.11), mat=m_stone, bevel=0.04, parent=root))
    objs.append(add_box("DockEdgeGlow", (0.08, 4.2, 0.06), (-1.36, 0, 0.22), mat=m_teal, parent=root))
    # Canopy posts & curved roof
    for py in (-1.65, 1.65):
        objs.append(add_cylinder(f"CanopyPost_{py}", 0.08, 3.0, 12, (1.1, py, 1.65), mat=m_bronze, parent=root))
    objs.append(add_box("CanopyFrame", (2.4, 3.9, 0.12), (0.35, 0, 3.18), rot=(0, -0.10, 0), mat=m_bronze, bevel=0.02, parent=root))
    objs.append(add_box("CanopyGlass", (2.1, 3.6, 0.06), (0.35, 0, 3.24), rot=(0, -0.10, 0), mat=m_glass, parent=root))
    # Glowing Transit Totem
    objs.append(add_box("TotemPost", (0.24, 0.24, 2.55), (1.05, -2.0, 1.38), mat=m_bronze, bevel=0.03, parent=root))
    objs.append(add_cylinder("TotemBeacon", 0.22, 0.62, 12, (1.05, -2.0, 2.75), mat=m_teal, parent=root))

    auto_uv_and_smooth(objs)
    save_and_export("boarding_dock")


# ---------------------------------------------------------------------------
# 5. DISTANT LANDMARK SPIRE (远景地标 · 星穹塔)
# ---------------------------------------------------------------------------
def build_landmark_spire():
    clear_scene()
    root = bpy.data.objects.new("LandmarkSpireRoot", None)
    bpy.context.collection.objects.link(root)

    m_body = make_pbr_mat("SpireSteel", (0.11, 0.14, 0.20), roughness=0.45, metallic=0.65)
    m_teal = make_pbr_mat("SpireTeal", (0.20, 0.90, 0.88), roughness=0.2,
                          emission_color=(0.18, 0.92, 0.88), emission_strength=3.0)
    m_amber = make_pbr_mat("SpireAmber", (1.0, 0.72, 0.36), roughness=0.2,
                           emission_color=(1.0, 0.70, 0.34), emission_strength=3.2)
    m_violet = make_pbr_mat("SpireViolet", (0.64, 0.45, 0.96), roughness=0.2,
                            emission_color=(0.62, 0.42, 0.96), emission_strength=2.6)

    objs = []
    # Tiered setbacks
    objs.append(add_box("SpireBase", (10.0, 10.0, 18.0), (0, 0, 9.0), mat=m_body, bevel=0.25, parent=root))
    objs.append(add_box("SpireMid", (6.8, 6.8, 16.0), (0, 0, 25.0), mat=m_body, bevel=0.20, parent=root))
    objs.append(add_tapered_cyl("SpireUpper", 3.4, 1.4, 15.0, 8, (0, 0, 40.0), mat=m_body, parent=root))
    objs.append(add_tapered_cyl("SpireNeedle", 0.55, 0.08, 11.0, 8, (0, 0, 52.5), mat=m_teal, parent=root))

    # Glowing architectural crown rings & vertical light flutes
    for z, r, mat in ((18.2, 5.4, m_amber), (33.2, 3.8, m_teal), (45.5, 2.8, m_violet)):
        objs.append(add_cylinder(f"CrownRing_{z}", r, 0.65, 16, (0, 0, z), mat=mat, parent=root))
    for ang in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
        cx, cy = math.cos(ang) * 3.48, math.sin(ang) * 3.48
        objs.append(add_box(f"Flute_{ang:.1f}", (0.35, 0.35, 28.0), (cx, cy, 19.0), mat=m_amber, parent=root))

    auto_uv_and_smooth(objs)
    save_and_export("landmark_spire")


# ---------------------------------------------------------------------------
# 6. STREET LAMP (暖光街灯)
# ---------------------------------------------------------------------------
def build_street_lamp():
    clear_scene()
    root = bpy.data.objects.new("StreetLampRoot", None)
    bpy.context.collection.objects.link(root)

    m_iron = make_pbr_mat("WroughtIron", (0.10, 0.11, 0.13), roughness=0.36, metallic=0.85)
    m_bulb = make_pbr_mat("WarmLampGlass", (1.0, 0.72, 0.34), roughness=0.18,
                          emission_color=(1.0, 0.66, 0.26), emission_strength=1.85)

    objs = []
    objs.append(add_tapered_cyl("LampBase", 0.22, 0.13, 0.65, 12, (0, 0, 0.325), mat=m_iron, parent=root))
    objs.append(add_tapered_cyl("LampShaft", 0.09, 0.06, 3.8, 12, (0, 0, 2.55), mat=m_iron, parent=root))
    objs.append(add_box("LampArm", (0.95, 0.08, 0.08), (0.45, 0, 4.35), mat=m_iron, bevel=0.015, parent=root))
    objs.append(add_tapered_cyl("LampCap", 0.28, 0.12, 0.18, 12, (0.85, 0, 4.24), mat=m_iron, parent=root))
    objs.append(add_tapered_cyl("LampGlass", 0.16, 0.22, 0.36, 12, (0.85, 0, 3.98), mat=m_bulb, parent=root))

    auto_uv_and_smooth(objs)
    save_and_export("street_lamp")


def main():
    build_hero_building_corner()
    build_neon_fish()
    build_bounce_flower()
    build_boarding_dock()
    build_landmark_spire()
    build_street_lamp()
    print("[Blender] All 6 hero assets built and exported successfully.")


if __name__ == "__main__":
    main()
