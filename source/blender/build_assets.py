"""
Neon Magic District (P0.1 Art Quality Upgrade) - Headless Blender 4.0 Pipeline
Builds high-craft architectural buildings, sculpted organic magic objects,
and ornate street furniture with bevels, recessed reveals, curved lofts,
clean UVs, and PBR materials. Saves .blend sources and exports .glb assets.

Run via:
  blender --background --python source/blender/build_assets.py
"""
import os
import math
import bpy
import bmesh
from mathutils import Vector, Matrix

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
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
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


def add_box(name, size, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.0, segs=2, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm, geom=list(bm.edges), offset=bevel, segments=segs,
            affect="EDGES", clamp_overlap=True,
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


def add_cyl(name, r1, r2, depth, verts=16, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=verts,
        radius1=r1, radius2=r2, depth=depth,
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


def add_tube_curve(name, points, radius=0.04, radial_segs=8, mat=None, parent=None):
    """Creates a smooth 3D bent tube along a list of Vector/tuple points."""
    bm = bmesh.new()
    pts = [Vector(p) for p in points]
    rings = []
    for idx, p in enumerate(pts):
        if idx == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif idx == len(pts) - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            tan = (pts[idx + 1] - pts[idx - 1]).normalized()
        up = Vector((0, 0, 1)) if abs(tan.z) < 0.92 else Vector((1, 0, 0))
        side = tan.cross(up).normalized()
        binorm = side.cross(tan).normalized()
        ring = []
        for s in range(radial_segs):
            a = 2.0 * math.pi * s / radial_segs
            v = p + (side * math.cos(a) + binorm * math.sin(a)) * radius
            ring.append(bm.verts.new(v))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(radial_segs):
            ns = (s + 1) % radial_segs
            bm.faces.new((r0[s], r0[ns], r1[ns], r1[s]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def add_recessed_window_unit(objs, prefix, center, axis, sign, w, h, m_frame, m_trim, m_glass, m_int, m_curtain, parent, has_balcony=False):
    """
    Builds a genuinely recessed 3D architectural window bay:
    - Outer carved architrave frame + protruding molded sill + corbel brackets + keystone lintel
    - Recessed warm-lit interior backing + 3D side curtains
    - Cross mullions + tinted reflective glass pane
    - Optional wrought-iron Juliet balcony railing
    """
    cx, cy, cz = center
    is_x = (axis == "x")
    s = sign

    def place(name, sx, sy, sz, ox, oy, oz, mat, bev=0.0):
        if is_x:
            objs.append(add_box(name, (sx, sy, sz), (cx + s * ox, cy + oy, cz + oz), mat=mat, bevel=bev, parent=parent))
        else:
            objs.append(add_box(name, (sy, sx, sz), (cx + oy, cy + s * ox, cz + oz), mat=mat, bevel=bev, parent=parent))

    # Recessed interior warm backdrop & 3D draped side curtains
    place(f"{prefix}_Int", 0.08, w - 0.16, h - 0.16, -0.10, 0, 0, m_int)
    place(f"{prefix}_CurtL", 0.08, 0.22, h - 0.20, -0.02, -(w * 0.5 - 0.19), 0, m_curtain)
    place(f"{prefix}_CurtR", 0.08, 0.22, h - 0.20, -0.02, (w * 0.5 - 0.19), 0, m_curtain)

    # Outer surround jambs, lintel & keystone (genuine 3D reveal depth)
    place(f"{prefix}_JambL", 0.28, 0.14, h + 0.08, 0.04, -(w * 0.5 + 0.02), 0, m_trim, 0.02)
    place(f"{prefix}_JambR", 0.28, 0.14, h + 0.08, 0.04, (w * 0.5 + 0.02), 0, m_trim, 0.02)
    place(f"{prefix}_Lintel", 0.34, w + 0.32, 0.20, 0.08, 0, h * 0.5 + 0.08, m_trim, 0.03)
    place(f"{prefix}_Keystone", 0.38, 0.24, 0.28, 0.11, 0, h * 0.5 + 0.10, m_trim, 0.02)

    # Protruding sill & twin corbel brackets underneath
    place(f"{prefix}_Sill", 0.40, w + 0.36, 0.14, 0.12, 0, -h * 0.5 - 0.06, m_trim, 0.025)
    place(f"{prefix}_CorbL", 0.28, 0.12, 0.22, 0.08, -(w * 0.38), -h * 0.5 - 0.22, m_trim, 0.02)
    place(f"{prefix}_CorbR", 0.28, 0.12, 0.22, 0.08, (w * 0.38), -h * 0.5 - 0.22, m_trim, 0.02)

    # Bronze mullions & reflective tinted glass
    place(f"{prefix}_MulV", 0.08, 0.06, h - 0.10, 0.06, 0, 0, m_frame)
    place(f"{prefix}_MulH", 0.08, w - 0.10, 0.06, 0.06, 0, h * 0.16, m_frame)
    place(f"{prefix}_Glass", 0.03, w - 0.12, h - 0.12, 0.03, 0, 0, m_glass)

    # Optional wrought-iron Juliet balcony
    if has_balcony:
        place(f"{prefix}_BalSlab", 0.52, w + 0.36, 0.12, 0.28, 0, -h * 0.5 - 0.06, m_trim, 0.02)
        place(f"{prefix}_BalTop", 0.05, w + 0.32, 0.05, 0.50, 0, -h * 0.5 + 0.58, m_frame)
        place(f"{prefix}_BalSideL", 0.48, 0.05, 0.05, 0.26, -(w * 0.5 + 0.14), -h * 0.5 + 0.58, m_frame)
        place(f"{prefix}_BalSideR", 0.48, 0.05, 0.05, 0.26, (w * 0.5 + 0.14), -h * 0.5 + 0.58, m_frame)
        for bi in range(-3, 4):
            by = bi * (w * 0.16)
            place(f"{prefix}_BalBar_{bi}", 0.035, 0.035, 0.62, 0.50, by, -h * 0.5 + 0.28, m_frame)


def auto_uv_and_smooth(objects):
    for obj in objects:
        if obj.type != "MESH":
            continue
        mesh = obj.data
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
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
    print(f"[Blender P0.1] Exported {name}.glb ({os.path.getsize(glb_path):,} bytes)")


# ===========================================================================
# 1. HERO CORNER BUILDING (B1 - Starlight Lamp Workshop / 星灯工坊)
#    Rich limestone masonry, recessed shopfront with interior counter & lamps,
#    recessed 3D windows with curtains & Juliet balconies, dentil cornice,
#    and ribbed glass-and-bronze rooftop conservatory.
# ===========================================================================
def build_hero_building_corner():
    clear_scene()
    root = bpy.data.objects.new("HeroBuildingRoot", None)
    bpy.context.collection.objects.link(root)

    m_stone = make_pbr_mat("LimestoneWarm", (0.31, 0.29, 0.28), roughness=0.76, metallic=0.02)
    m_rustic = make_pbr_mat("RusticatedStone", (0.24, 0.23, 0.24), roughness=0.70, metallic=0.04)
    m_plinth = make_pbr_mat("GranitePlinth", (0.12, 0.13, 0.16), roughness=0.52, metallic=0.08)
    m_trim = make_pbr_mat("ChampagneCornice", (0.48, 0.42, 0.36), roughness=0.44, metallic=0.22)
    m_bronze = make_pbr_mat("AgedBronze", (0.13, 0.12, 0.11), roughness=0.28, metallic=0.86)
    m_copper = make_pbr_mat("PatinaCopper", (0.22, 0.38, 0.36), roughness=0.40, metallic=0.72)
    m_wood = make_pbr_mat("WalnutCounter", (0.26, 0.15, 0.09), roughness=0.48, metallic=0.02)
    m_curtain = make_pbr_mat("VelvetCurtain", (0.22, 0.16, 0.22), roughness=0.85, metallic=0.0)
    m_glass = make_pbr_mat("ReflectiveGlass", (0.16, 0.24, 0.32), roughness=0.08, metallic=0.18, alpha=0.38)
    m_warm_int = make_pbr_mat("WarmRoomGlow", (0.96, 0.68, 0.34), roughness=0.45,
                              emission_color=(0.98, 0.68, 0.32), emission_strength=1.45)
    m_amber_lamp = make_pbr_mat("ArtisanGlobe", (1.0, 0.76, 0.40), roughness=0.18,
                                emission_color=(1.0, 0.72, 0.34), emission_strength=2.4)
    m_teal_trim = make_pbr_mat("TealAccent", (0.14, 0.86, 0.82), roughness=0.22,
                               emission_color=(0.12, 0.86, 0.82), emission_strength=1.8)
    m_coral_trim = make_pbr_mat("CoralAccent", (0.98, 0.38, 0.44), roughness=0.22,
                                emission_color=(0.96, 0.36, 0.42), emission_strength=1.9)

    objs = []
    W, D = 8.4, 10.4

    # Stepped granite plinth
    objs.append(add_box("PlinthLower", (W + 0.36, D + 0.36, 0.32), (0, 0, 0.16), mat=m_plinth, bevel=0.03, parent=root))
    objs.append(add_box("PlinthUpper", (W + 0.20, D + 0.20, 0.28), (0, 0, 0.44), mat=m_rustic, bevel=0.02, parent=root))

    # Recessed illuminated shopfront interior + walnut counter + display pedestals + hanging lamps
    objs.append(add_box("ShopInteriorCore", (W - 1.35, D - 1.35, 3.55), (0, 0, 2.25), mat=m_warm_int, parent=root))
    objs.append(add_box("DisplayCounterE", (0.78, 6.2, 0.92), (W / 2 - 0.95, 0, 1.02), mat=m_wood, bevel=0.03, parent=root))
    for iy in (-2.4, -0.8, 0.8, 2.4):
        objs.append(add_cyl(f"LampCord_{iy}", 0.014, 0.014, 0.85, 8, (W / 2 - 0.85, iy, 3.42), mat=m_bronze, parent=root))
        objs.append(add_cyl(f"LampGlobe_{iy}", 0.18, 0.11, 0.26, 12, (W / 2 - 0.85, iy, 2.92), mat=m_amber_lamp, parent=root))
        objs.append(add_cyl(f"DisplayVase_{iy}", 0.11, 0.14, 0.32, 10, (W / 2 - 0.92, iy, 1.64), mat=m_teal_trim if iy > 0 else m_coral_trim, parent=root))

    # Ground-floor rusticated stone piers with carved capitals
    for px in (-W / 2 + 0.40, W / 2 - 0.40):
        for py in (-D / 2 + 0.40, -1.70, 1.70, D / 2 - 0.40):
            objs.append(add_box(f"Pier_{px:.1f}_{py:.1f}", (0.80, 0.80, 3.72), (px, py, 2.40), mat=m_rustic, bevel=0.04, parent=root))
            objs.append(add_box(f"PierCap_{px:.1f}_{py:.1f}", (0.94, 0.94, 0.22), (px, py, 4.14), mat=m_trim, bevel=0.03, parent=root))

    # Shopfront glass + vertical/horizontal bronze mullions
    objs.append(add_box("ShopGlassE", (0.04, D - 1.1, 3.35), (W / 2 - 0.24, 0, 2.25), mat=m_glass, parent=root))
    objs.append(add_box("ShopGlassS", (W - 1.1, 0.04, 3.35), (0, -D / 2 + 0.24, 2.25), mat=m_glass, parent=root))
    for my in (-3.4, -1.7, 0.0, 1.7, 3.4):
        objs.append(add_box(f"ShopMulE_{my}", (0.10, 0.08, 3.38), (W / 2 - 0.18, my, 2.25), mat=m_bronze, parent=root))
    objs.append(add_box("ShopTransomE", (0.10, D - 1.0, 0.09), (W / 2 - 0.18, 0, 3.25), mat=m_bronze, parent=root))

    # Art-Deco curved copper & bronze shopfront marquee with bracket struts
    objs.append(add_box("MarqueeRoofE", (1.42, D - 0.5, 0.14), (W / 2 + 0.62, 0, 3.88), rot=(0, 0.12, 0), mat=m_copper, bevel=0.03, parent=root))
    objs.append(add_box("MarqueeFasciaE", (0.10, D - 0.45, 0.24), (W / 2 + 1.30, 0, 3.76), mat=m_bronze, bevel=0.02, parent=root))
    objs.append(add_box("MarqueeGlowE", (0.05, D - 0.7, 0.06), (W / 2 + 1.36, 0, 3.74), mat=m_coral_trim, parent=root))
    for sy in (-3.8, -1.3, 1.3, 3.8):
        objs.append(add_tube_curve(f"MarqueeStrut_{sy}", [(W / 2, sy, 4.45), (W / 2 + 1.18, sy, 3.85)], 0.028, 6, m_bronze, root))

    # Main 2F & 3F stone volume with corner quoins (stone relief)
    objs.append(add_box("UpperMass", (W, D, 7.25), (0, 0, 7.85), mat=m_stone, bevel=0.05, parent=root))
    for qz in (4.8, 5.7, 6.6, 8.4, 9.3, 10.2):
        for qx in (-W / 2, W / 2):
            for qy in (-D / 2, D / 2):
                objs.append(add_box(f"Quoin_{qz}_{qx:.0f}_{qy:.0f}", (0.44, 0.44, 0.42), (qx, qy, qz), mat=m_trim, bevel=0.02, parent=root))

    # Molded belt courses & top dentil cornice
    for cz, h, ov in ((4.28, 0.34, 0.34), (7.86, 0.28, 0.26), (11.48, 0.42, 0.54)):
        objs.append(add_box(f"Cornice_{cz}", (W + ov * 2, D + ov * 2, h), (0, 0, cz), mat=m_trim, bevel=0.04, parent=root))
    # Dentil blocks under top cornice (East & South facades)
    for dy in range(-5, 6):
        objs.append(add_box(f"DentilE_{dy}", (0.22, 0.26, 0.22), (W / 2 + 0.26, dy * 0.90, 11.18), mat=m_trim, parent=root))
    for dx in range(-4, 5):
        objs.append(add_box(f"DentilS_{dx}", (0.26, 0.22, 0.22), (dx * 0.90, -D / 2 - 0.26, 11.18), mat=m_trim, parent=root))

    # Genuine Recessed 3D Window Units with Curtains & 2F Juliet Balconies
    for fi, fz in enumerate((6.05, 9.62)):
        for wy in (-3.25, -1.10, 1.10, 3.25):
            add_recessed_window_unit(
                objs, f"WinE_{fi}_{wy:.1f}", (W / 2, wy, fz), "x", 1, 1.24, 1.92,
                m_bronze, m_trim, m_glass, m_warm_int, m_curtain, root, has_balcony=(fi == 1)
            )
        for wx in (-2.4, 0.0, 2.4):
            add_recessed_window_unit(
                objs, f"WinS_{fi}_{wx:.1f}", (wx, -D / 2, fz), "y", -1, 1.24, 1.92,
                m_bronze, m_trim, m_glass, m_warm_int, m_curtain, root, has_balcony=(fi == 0)
            )

    # Rooftop stone parapet + ribbed vaulted glass conservatory pavilion
    for nm, sz, loc in (
        ("ParN", (W + 0.36, 0.38, 0.95), (0, D / 2 - 0.1, 12.10)),
        ("ParS", (W + 0.36, 0.38, 0.95), (0, -D / 2 + 0.1, 12.10)),
        ("ParW", (0.38, D + 0.36, 0.95), (-W / 2 + 0.1, 0, 12.10)),
        ("ParE", (0.38, D + 0.36, 0.95), (W / 2 - 0.1, 0, 12.10)),
    ):
        objs.append(add_box(nm, sz, loc, mat=m_stone, bevel=0.03, parent=root))

    objs.append(add_box("ConservatoryCore", (4.2, 5.2, 2.15), (-0.5, 0.3, 12.75), mat=m_warm_int, parent=root))
    for px in (-2.6, 1.6):
        for py in (-2.3, 0.3, 2.9):
            objs.append(add_box(f"ConsCol_{px}_{py}", (0.20, 0.20, 2.55), (px, py, 12.90), mat=m_bronze, parent=root))
    # Ribbed vaulted conservatory roof
    for ry in (-2.3, -1.0, 0.3, 1.6, 2.9):
        arch_pts = [Vector((-2.6 + (i / 8.0) * 4.2, ry, 14.15 + math.sin((i / 8.0) * math.pi) * 0.95)) for i in range(9)]
        objs.append(add_tube_curve(f"ConsRib_{ry}", arch_pts, 0.065, 8, m_bronze, root))
    objs.append(add_box("ConsRidge", (0.14, 5.4, 0.14), (-0.5, 0.3, 15.10), mat=m_teal_trim, parent=root))

    # Sign mounting brackets on East facade
    for bz in (6.4, 9.8):
        objs.append(add_box(f"SignBracket_{bz}", (1.30, 0.12, 0.12), (W / 2 + 0.65, -D / 2 + 0.55, bz), mat=m_bronze, parent=root))

    auto_uv_and_smooth(objs)
    save_and_export("hero_building_corner")


# ===========================================================================
# 2. WARM MIST CAFE BUILDING (B5 - 暖雾咖啡)
#    Warm ochre brick, arched ground-floor cafe windows, striped brass awning,
#    2F bay window with shutters, and sloped standing-seam zinc mansard roof!
# ===========================================================================
def build_cafe_building():
    clear_scene()
    root = bpy.data.objects.new("CafeBuildingRoot", None)
    bpy.context.collection.objects.link(root)

    m_brick = make_pbr_mat("OchreBrick", (0.36, 0.25, 0.20), roughness=0.80, metallic=0.02)
    m_plinth = make_pbr_mat("CafePlinth", (0.14, 0.13, 0.14), roughness=0.58, metallic=0.05)
    m_trim = make_pbr_mat("CreamStoneTrim", (0.52, 0.45, 0.37), roughness=0.52, metallic=0.10)
    m_zinc = make_pbr_mat("StandingSeamZinc", (0.16, 0.19, 0.24), roughness=0.38, metallic=0.72)
    m_bronze = make_pbr_mat("CafeBronze", (0.15, 0.13, 0.11), roughness=0.30, metallic=0.84)
    m_shutter = make_pbr_mat("ForestShutter", (0.12, 0.24, 0.20), roughness=0.62, metallic=0.04)
    m_awning_a = make_pbr_mat("AwningTerracotta", (0.52, 0.20, 0.18), roughness=0.78)
    m_awning_b = make_pbr_mat("AwningCream", (0.76, 0.66, 0.52), roughness=0.78)
    m_glass = make_pbr_mat("CafeGlass", (0.18, 0.24, 0.30), roughness=0.08, metallic=0.18, alpha=0.38)
    m_warm_int = make_pbr_mat("CafeWarmGlow", (0.98, 0.70, 0.34), roughness=0.4,
                              emission_color=(0.98, 0.68, 0.30), emission_strength=1.55)
    m_curtain = make_pbr_mat("CafeCurtain", (0.32, 0.20, 0.16), roughness=0.85)

    objs = []
    W, D = 6.8, 8.4  # Front faces -X in glTF -> -X in Blender

    # Granite plinth + main 2-story brick massing (Z = 0 to 7.6) + Mansard roof (Z = 7.6 to 10.6)
    objs.append(add_box("CafePlinth", (W + 0.28, D + 0.28, 0.50), (0, 0, 0.25), mat=m_plinth, bevel=0.03, parent=root))
    objs.append(add_box("CafeBody", (W, D, 7.4), (0, 0, 3.95), mat=m_brick, bevel=0.04, parent=root))
    objs.append(add_box("CafeBelt1", (W + 0.42, D + 0.42, 0.28), (0, 0, 3.85), mat=m_trim, bevel=0.03, parent=root))
    objs.append(add_box("CafeEave", (W + 0.58, D + 0.58, 0.32), (0, 0, 7.62), mat=m_trim, bevel=0.04, parent=root))

    # Recessed Cafe Shopfront on -X facade with warm interior, espresso counter & striped fabric awning
    objs.append(add_box("CafeIntGlow", (0.20, D - 1.4, 3.05), (-W / 2 + 0.04, 0, 2.08), mat=m_warm_int, parent=root))
    objs.append(add_box("CafeFrontGlass", (0.05, D - 1.3, 3.05), (-W / 2 - 0.08, 0, 2.08), mat=m_glass, parent=root))
    for my in (-3.4, -1.7, 0.0, 1.7, 3.4):
        objs.append(add_box(f"CafePier_{my}", (0.38, 0.32, 3.35), (-W / 2 - 0.04, my, 2.15), mat=m_trim, bevel=0.02, parent=root))

    # Striped fabric awning slats along -X facade
    stripes = 12
    sw = (D - 0.8) / stripes
    for i in range(stripes):
        sy = -(D - 0.8) / 2 + (i + 0.5) * sw
        objs.append(add_box(
            f"AwningSlat_{i}", (1.35, sw + 0.01, 0.09), (-W / 2 - 0.62, sy, 3.55),
            rot=(0, -0.26, 0), mat=m_awning_a if i % 2 == 0 else m_awning_b, bevel=0.015, parent=root
        ))
    # Brass awning valence & scroll brackets
    objs.append(add_box("AwningValence", (0.06, D - 0.78, 0.20), (-W / 2 - 1.26, 0, 3.30), mat=m_awning_a, parent=root))
    for by in (-3.2, 0.0, 3.2):
        objs.append(add_tube_curve(f"AwningBrk_{by}", [(-W / 2, by, 2.85), (-W / 2 - 0.55, by, 3.15), (-W / 2 - 1.15, by, 3.38)], 0.025, 6, m_bronze, root))

    # 2F Recessed Windows with Forest-Green Shutters on -X facade
    for wy in (-2.45, 0.0, 2.45):
        add_recessed_window_unit(
            objs, f"CafeWin2F_{wy:.1f}", (-W / 2, wy, 5.75), "x", -1, 1.20, 1.78,
            m_bronze, m_trim, m_glass, m_warm_int, m_curtain, root, has_balcony=(wy == 0.0)
        )
        # Paired shutters flanking each 2F window
        objs.append(add_box(f"ShutL_{wy:.1f}", (0.08, 0.42, 1.74), (-W / 2 - 0.14, wy - 0.86, 5.75), mat=m_shutter, bevel=0.015, parent=root))
        objs.append(add_box(f"ShutR_{wy:.1f}", (0.08, 0.42, 1.74), (-W / 2 - 0.14, wy + 0.86, 5.75), mat=m_shutter, bevel=0.015, parent=root))

    # Sloped Standing-Seam Mansard Roof (tapered frustum built via bmesh)
    bm_m = bmesh.new()
    hw0, hd0 = W * 0.5 + 0.12, D * 0.5 + 0.12
    hw1, hd1 = W * 0.5 - 0.85, D * 0.5 - 0.85
    z0, z1 = 7.75, 10.45
    b0 = [bm_m.verts.new((-hw0, -hd0, z0)), bm_m.verts.new((hw0, -hd0, z0)), bm_m.verts.new((hw0, hd0, z0)), bm_m.verts.new((-hw0, hd0, z0))]
    t0 = [bm_m.verts.new((-hw1, -hd1, z1)), bm_m.verts.new((hw1, -hd1, z1)), bm_m.verts.new((hw1, hd1, z1)), bm_m.verts.new((-hw1, hd1, z1))]
    for i in range(4):
        ni = (i + 1) % 4
        bm_m.faces.new((b0[i], b0[ni], t0[ni], t0[i]))
    bm_m.faces.new(t0)
    bm_m.faces.new(b0[::-1])
    mmesh = bpy.data.meshes.new("MansardZinc")
    bm_m.to_mesh(mmesh)
    bm_m.free()
    mobj = bpy.data.objects.new("MansardZinc", mmesh)
    bpy.context.collection.objects.link(mobj)
    mobj.data.materials.append(m_zinc)
    mobj.parent = root
    objs.append(mobj)

    # Pedimented Dormer Windows protruding from Mansard roof (-X facade)
    for dy in (-2.0, 2.0):
        objs.append(add_box(f"DormerBox_{dy}", (1.05, 1.25, 1.55), (-W / 2 + 0.35, dy, 8.95), mat=m_trim, bevel=0.02, parent=root))
        objs.append(add_box(f"DormerGlow_{dy}", (0.08, 0.88, 1.12), (-W / 2 - 0.18, dy, 8.95), mat=m_warm_int, parent=root))
        objs.append(add_box(f"DormerCap_{dy}", (1.28, 1.48, 0.22), (-W / 2 + 0.30, dy, 9.78), mat=m_zinc, bevel=0.03, parent=root))

    # Chimney stack + twin terracotta pots
    objs.append(add_box("ChimneyStack", (1.1, 1.4, 1.8), (1.4, -1.8, 10.95), mat=m_brick, bevel=0.03, parent=root))
    for cy in (-2.1, -1.5):
        objs.append(add_cyl(f"ChimneyPot_{cy}", 0.16, 0.12, 0.55, 10, (1.4, cy, 12.10), mat=m_awning_a, parent=root))

    auto_uv_and_smooth(objs)
    save_and_export("building_cafe_corner")


# ===========================================================================
# 3. AZURE CERAMIC BOUTIQUE (B2 - West South Main Street)
#    Distinct slate-blue fluted ceramic piers, tall ground-floor vitrine,
#    cantilevered 2F wrought-iron balcony, copper cornice & rooftop skylight.
# ===========================================================================
def build_boutique_west():
    clear_scene()
    root = bpy.data.objects.new("BoutiqueWestRoot", None)
    bpy.context.collection.objects.link(root)

    m_ceramic = make_pbr_mat("SlateBlueCeramic", (0.20, 0.28, 0.36), roughness=0.38, metallic=0.12)
    m_plinth = make_pbr_mat("DarkStonePlinth", (0.12, 0.14, 0.18), roughness=0.55, metallic=0.08)
    m_trim = make_pbr_mat("WarmLimestoneTrim", (0.50, 0.44, 0.38), roughness=0.46, metallic=0.18)
    m_bronze = make_pbr_mat("BoutiqueBronze", (0.14, 0.13, 0.12), roughness=0.28, metallic=0.86)
    m_glass = make_pbr_mat("VitrineGlass", (0.16, 0.28, 0.34), roughness=0.08, metallic=0.20, alpha=0.36)
    m_warm_int = make_pbr_mat("BoutiqueGlow", (0.98, 0.72, 0.38), roughness=0.42,
                              emission_color=(0.98, 0.70, 0.34), emission_strength=1.45)
    m_teal = make_pbr_mat("BoutiqueTeal", (0.14, 0.86, 0.82), roughness=0.22,
                          emission_color=(0.12, 0.86, 0.82), emission_strength=1.7)
    m_curtain = make_pbr_mat("BoutiqueCurtain", (0.18, 0.22, 0.30), roughness=0.82)

    objs = []
    W, D = 7.4, 10.2  # Front faces +X

    objs.append(add_box("BoutiquePlinth", (W + 0.30, D + 0.30, 0.48), (0, 0, 0.24), mat=m_plinth, bevel=0.03, parent=root))
    objs.append(add_box("BoutiqueMass", (W, D, 10.2), (0, 0, 5.55), mat=m_ceramic, bevel=0.04, parent=root))
    objs.append(add_box("BoutiqueBelt", (W + 0.44, D + 0.44, 0.30), (0, 0, 4.05), mat=m_trim, bevel=0.03, parent=root))
    objs.append(add_box("BoutiqueCrown", (W + 0.62, D + 0.62, 0.40), (0, 0, 10.75), mat=m_trim, bevel=0.04, parent=root))

    # Fluted decorative vertical pilasters along +X facade
    for py in (-4.4, -2.2, 0.0, 2.2, 4.4):
        objs.append(add_box(f"Pilaster_{py}", (0.34, 0.42, 10.3), (W / 2 + 0.08, py, 5.55), mat=m_trim, bevel=0.03, parent=root))

    # Recessed shopfront vitrine (+X) with interior display pedestals & canopy
    objs.append(add_box("VitrineInt", (0.20, D - 1.5, 3.15), (W / 2 - 0.02, 0, 2.15), mat=m_warm_int, parent=root))
    objs.append(add_box("VitrineGlass", (0.05, D - 1.4, 3.15), (W / 2 + 0.10, 0, 2.15), mat=m_glass, parent=root))
    objs.append(add_box("BoutiqueCanopy", (1.35, D - 0.6, 0.14), (W / 2 + 0.68, 0, 3.85), rot=(0, 0.08, 0), mat=m_bronze, bevel=0.02, parent=root))
    objs.append(add_box("BoutiqueCanopyGlow", (0.06, D - 0.8, 0.06), (W / 2 + 1.36, 0, 3.78), mat=m_teal, parent=root))

    # 2F & 3F Recessed Windows with balconies on 2F
    for fi, fz in enumerate((5.85, 8.95)):
        for wy in (-3.3, -1.1, 1.1, 3.3):
            add_recessed_window_unit(
                objs, f"BoutWin_{fi}_{wy:.1f}", (W / 2, wy, fz), "x", 1, 1.18, 1.82,
                m_bronze, m_trim, m_glass, m_warm_int, m_curtain, root, has_balcony=(fi == 0)
            )

    # Rooftop parapet + pitched glass skylight
    objs.append(add_box("ParapetTop", (W + 0.30, D + 0.30, 0.72), (0, 0, 11.25), mat=m_ceramic, bevel=0.03, parent=root))
    objs.append(add_box("SkylightBase", (3.2, 4.6, 0.65), (-0.4, 0, 11.85), mat=m_bronze, bevel=0.03, parent=root))
    objs.append(add_box("SkylightGlow", (2.8, 4.2, 0.55), (-0.4, 0, 12.18), mat=m_warm_int, bevel=0.04, parent=root))

    auto_uv_and_smooth(objs)
    save_and_export("building_boutique_west")


# ===========================================================================
# 4. SCULPTED KINETIC SKY NEON FISH (P0.1 - 空中霓虹鱼)
#    Smooth 24-seg lofted koi-manta body, bronze gill louvers, tapering luminous
#    filigree ribs, gossamer curved wings, articulated veil tail, brass gondola saddle.
# ===========================================================================
def build_neon_fish():
    clear_scene()
    root = bpy.data.objects.new("NeonFishRoot", None)
    bpy.context.collection.objects.link(root)

    m_core = make_pbr_mat("FishOpalescentCore", (0.06, 0.54, 0.68), roughness=0.10, metallic=0.15,
                          emission_color=(0.06, 0.48, 0.64), emission_strength=0.78, alpha=0.74)
    m_neon_teal = make_pbr_mat("FishNeonTeal", (0.10, 0.88, 0.86), roughness=0.18,
                               emission_color=(0.08, 0.88, 0.86), emission_strength=1.60)
    m_neon_gold = make_pbr_mat("FishNeonGold", (0.98, 0.56, 0.22), roughness=0.20,
                               emission_color=(0.98, 0.54, 0.18), emission_strength=1.65)
    m_veil = make_pbr_mat("FishGossamerVeil", (0.18, 0.84, 0.88), roughness=0.14, metallic=0.08,
                          emission_color=(0.14, 0.78, 0.84), emission_strength=1.15, alpha=0.68)
    m_bronze = make_pbr_mat("FishBrushedBronze", (0.20, 0.16, 0.14), roughness=0.26, metallic=0.88)
    m_velvet = make_pbr_mat("SaddleVelvet", (0.46, 0.24, 0.16), roughness=0.72, metallic=0.04)

    objs = []

    # High-resolution smooth lofted koi-manta body (10 stations x 24 radial segments)
    bm = bmesh.new()
    stations = [
        (2.55, 0.03, 0.03, 0.00),
        (2.32, 0.24, 0.28, 0.02),
        (1.88, 0.48, 0.60, 0.06),
        (1.25, 0.66, 0.84, 0.10),
        (0.50, 0.72, 0.94, 0.08),
        (-0.25, 0.60, 0.80, 0.04),
        (-0.95, 0.42, 0.56, 0.00),
        (-1.55, 0.24, 0.34, -0.02),
        (-2.05, 0.11, 0.16, -0.02),
    ]
    seg = 24
    rings = []
    for y, rx, rz, zoff in stations:
        ring = []
        for i in range(seg):
            a = 2.0 * math.pi * i / seg
            # Subtle streamlined dorsal ridge & flatter belly
            r_mod = 1.0 + 0.06 * math.sin(a)
            v = bm.verts.new((math.cos(a) * rx * r_mod, y, math.sin(a) * rz * r_mod + zoff))
            ring.append(v)
        rings.append(ring)
    for r_idx in range(len(rings) - 1):
        r0, r1 = rings[r_idx], rings[r_idx + 1]
        for i in range(seg):
            ni = (i + 1) % seg
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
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

    # Graceful luminous contour filigree ribs + bronze gill arches
    for idx, (y, rx, rz, zoff) in enumerate(stations[2:-1]):
        ring_pts = []
        for i in range(25):
            a = 2.0 * math.pi * i / 24.0
            ring_pts.append((math.cos(a) * (rx + 0.045), y, math.sin(a) * (rz + 0.045) + zoff))
        mat_r = m_bronze if idx == 0 else (m_neon_teal if idx % 2 == 1 else m_neon_gold)
        objs.append(add_tube_curve(f"ContourRib_{idx}", ring_pts, 0.032 if idx != 0 else 0.042, 8, mat_r, root))

    # Delicate flowing luminous whisker barbels (pure kinetic sculpture, zero cartoon eyes)
    for sgn in (-1.0, 1.0):
        barbel_pts = [
            (sgn * 0.22, 2.20, -0.05),
            (sgn * 0.52, 1.92, -0.22),
            (sgn * 0.78, 1.45, -0.35),
            (sgn * 0.92, 0.85, -0.28),
        ]
        objs.append(add_tube_curve(f"Barbel_{sgn:.0f}", barbel_pts, 0.022, 6, m_neon_gold, root))

    # Artisanal Curved Brass Gondola Saddle Platform
    objs.append(add_box("SpineKeel", (0.12, 3.6, 0.14), (0, 0.3, 0.96), mat=m_bronze, bevel=0.03, parent=root))
    objs.append(add_box("SaddleDeck", (1.06, 1.46, 0.12), (0, 0.35, 1.05), mat=m_bronze, bevel=0.04, parent=root))
    objs.append(add_box("SaddleCushion", (0.88, 1.26, 0.07), (0, 0.35, 1.13), mat=m_velvet, bevel=0.025, parent=root))
    for sx in (-0.50, 0.50):
        rail_pts = [(sx, -0.32, 1.12), (sx, -0.22, 1.42), (sx, 0.35, 1.46), (sx, 0.92, 1.42), (sx, 1.02, 1.12)]
        objs.append(add_tube_curve(f"SaddleRail_{sx:.2f}", rail_pts, 0.026, 8, m_bronze, root))
    # Tiny warm golden lantern at front of saddle
    objs.append(add_cyl("SaddleLantern", 0.07, 0.09, 0.18, 10, (0, 1.12, 1.26), mat=m_neon_gold, parent=root))

    # Helper: smooth multi-section curved gossamer fin
    def make_gossamer_fin(name, sections, mat, parent_obj):
        bm_f = bmesh.new()
        rings_f = []
        for c, s, t in sections:
            c_v, s_v = Vector(c), Vector(s)
            up = Vector((0, 0, t))
            rings_f.append((
                bm_f.verts.new(c_v - s_v * 0.5),
                bm_f.verts.new(c_v + up),
                bm_f.verts.new(c_v + s_v * 0.5),
                bm_f.verts.new(c_v - up),
            ))
        for i in range(len(rings_f) - 1):
            r0, r1 = rings_f[i], rings_f[i + 1]
            for j in range(4):
                nj = (j + 1) % 4
                bm_f.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
        bm_f.faces.new(rings_f[0][::-1])
        bm_f.faces.new(rings_f[-1])
        fmesh = bpy.data.meshes.new(name)
        bm_f.to_mesh(fmesh)
        bm_f.free()
        fobj = bpy.data.objects.new(name, fmesh)
        bpy.context.collection.objects.link(fobj)
        fobj.data.materials.append(mat)
        fobj.parent = parent_obj
        return fobj

    # Articulated Flowing Veil Tail Fin (pivoted at Y = -2.02)
    tail_pivot = bpy.data.objects.new("TailFinPivot", None)
    bpy.context.collection.objects.link(tail_pivot)
    tail_pivot.location = (0, -2.02, -0.02)
    tail_pivot.parent = root

    objs.append(make_gossamer_fin("TailUpperVeil", [
        ((0, 0.0, 0.04), (0, 0, 0.24), 0.04),
        ((0, -0.58, 0.44), (0, 0, 0.64), 0.028),
        ((0, -1.32, 0.96), (0, 0, 0.54), 0.020),
        ((0, -2.18, 1.44), (0, 0, 0.14), 0.012),
    ], m_veil, tail_pivot))
    objs.append(add_tube_curve("TailUpperSpine", [(0, 0, 0.12), (0, -0.62, 0.66), (0, -1.40, 1.18), (0, -2.22, 1.48)], 0.024, 6, m_neon_gold, tail_pivot))

    objs.append(make_gossamer_fin("TailLowerVeil", [
        ((0, 0.0, -0.04), (0, 0, 0.22), 0.04),
        ((0, -0.54, -0.38), (0, 0, 0.54), 0.028),
        ((0, -1.24, -0.86), (0, 0, 0.44), 0.020),
        ((0, -2.02, -1.26), (0, 0, 0.12), 0.012),
    ], m_veil, tail_pivot))
    objs.append(add_tube_curve("TailLowerSpine", [(0, 0, -0.10), (0, -0.58, -0.58), (0, -1.30, -1.04), (0, -2.05, -1.30)], 0.022, 6, m_neon_teal, tail_pivot))

    # Articulated Gossamer Pectoral Wings with Luminous Leading-Edge Rib
    for side, sgn in (("LeftFinPivot", -1.0), ("RightFinPivot", 1.0)):
        fp = bpy.data.objects.new(side, None)
        bpy.context.collection.objects.link(fp)
        fp.location = (sgn * 0.60, 0.88, -0.14)
        fp.parent = root
        objs.append(make_gossamer_fin(f"{side}_Veil", [
            ((0.0, 0.0, 0.0), (0, 0.78, 0), 0.036),
            ((sgn * 0.62, -0.26, -0.05), (0, 0.94, 0), 0.026),
            ((sgn * 1.26, -0.72, -0.10), (0, 0.64, 0), 0.018),
            ((sgn * 1.82, -1.28, -0.02), (0, 0.16, 0), 0.010),
        ], m_veil, fp))
        objs.append(add_tube_curve(f"{side}_LeadingRib", [
            (0.0, 0.36, 0.02),
            (sgn * 0.64, 0.18, -0.03),
            (sgn * 1.28, -0.38, -0.08),
            (sgn * 1.84, -1.24, -0.01),
        ], 0.026, 6, m_neon_gold, fp))

    # Swept Dorsal Veil Crest
    objs.append(make_gossamer_fin("DorsalVeil", [
        ((0, -0.40, 0.92), (0, 0.56, 0), 0.032),
        ((0, -0.92, 1.28), (0, 0.74, 0), 0.022),
        ((0, -1.55, 1.52), (0, 0.44, 0), 0.015),
        ((0, -2.08, 1.60), (0, 0.10, 0), 0.008),
    ], m_veil, root))

    auto_uv_and_smooth(objs)
    save_and_export("neon_fish")


# ===========================================================================
# 5. SCULPTED 3-TIER LOTUS BOUNCE FLOWER (P0.1 - 广场弹跳花)
#    Molded limestone planter + 24 double-curved lotus petals (3 tiers) +
#    curved golden stamen filaments + luminous woven center pad.
# ===========================================================================
def build_bounce_flower():
    clear_scene()
    root = bpy.data.objects.new("BounceFlowerRoot", None)
    bpy.context.collection.objects.link(root)

    m_stone = make_pbr_mat("CarvedLimestone", (0.24, 0.26, 0.30), roughness=0.68, metallic=0.04)
    m_bronze = make_pbr_mat("FlowerAgedBronze", (0.20, 0.17, 0.14), roughness=0.30, metallic=0.84)
    m_petal_coral = make_pbr_mat("PetalRoseCoral", (0.96, 0.32, 0.44), roughness=0.24,
                                 emission_color=(0.95, 0.30, 0.42), emission_strength=1.12)
    m_petal_teal = make_pbr_mat("PetalPearlTeal", (0.14, 0.84, 0.80), roughness=0.22,
                                emission_color=(0.12, 0.82, 0.78), emission_strength=1.28)
    m_petal_gold = make_pbr_mat("PetalWarmGold", (1.0, 0.74, 0.34), roughness=0.20,
                                emission_color=(1.0, 0.70, 0.28), emission_strength=1.45)
    m_pad = make_pbr_mat("CenterPollenPad", (1.0, 0.76, 0.34), roughness=0.26,
                         emission_color=(1.0, 0.72, 0.28), emission_strength=1.70)

    objs = []
    # Stepped carved octagonal planter with recessed teal waterline groove
    objs.append(add_cyl("PlanterStep", 2.26, 2.18, 0.18, 8, (0, 0, 0.09), mat=m_stone, parent=root))
    objs.append(add_cyl("PlanterWall", 2.08, 2.04, 0.26, 8, (0, 0, 0.31), mat=m_stone, parent=root))
    objs.append(add_cyl("PlanterGlowGroove", 1.96, 1.96, 0.08, 8, (0, 0, 0.47), mat=m_petal_teal, parent=root))
    objs.append(add_cyl("PlanterBronzeRim", 1.92, 2.06, 0.16, 8, (0, 0, 0.58), mat=m_bronze, parent=root))
    objs.append(add_cyl("CalyxCup", 1.15, 0.96, 0.36, 16, (0, 0, 0.72), mat=m_bronze, parent=root))

    # Glowing Center Pad + Curved Stamen Ring
    pad_pivot = bpy.data.objects.new("CenterPadPivot", None)
    bpy.context.collection.objects.link(pad_pivot)
    pad_pivot.location = (0, 0, 0.90)
    pad_pivot.parent = root
    objs.append(add_cyl("CenterPad", 0.92, 0.76, 0.22, 24, (0, 0, 0), mat=m_pad, parent=pad_pivot))
    for si in range(12):
        sa = 2.0 * math.pi * si / 12.0
        st_pts = [
            (math.cos(sa) * 0.72, math.sin(sa) * 0.72, 0.04),
            (math.cos(sa) * 0.92, math.sin(sa) * 0.92, 0.28),
            (math.cos(sa) * 0.84, math.sin(sa) * 0.84, 0.46),
        ]
        objs.append(add_tube_curve(f"Stamen_{si}", st_pts, 0.018, 6, m_petal_gold, pad_pivot))

    # Double-curved pointed lotus petal loft
    def make_lotus_petal(name, sl, sw, lz, mat, parent_obj):
        bm_p = bmesh.new()
        prof = [
            (0.00, 0.16 * sw, 0.00, 0.03, 0.042),
            (0.36 * sl, 0.42 * sw, 0.14 * lz, 0.11, 0.038),
            (0.84 * sl, 0.50 * sw, 0.42 * lz, 0.16, 0.030),
            (1.32 * sl, 0.32 * sw, 0.72 * lz, 0.12, 0.022),
            (1.68 * sl, 0.12 * sw, 0.92 * lz, 0.05, 0.015),
            (1.88 * sl, 0.02 * sw, 0.98 * lz, 0.01, 0.010),
        ]
        rings_p = []
        for x, hw, zc, cup, th in prof:
            rings_p.append((
                bm_p.verts.new((x, -hw, zc + cup)),
                bm_p.verts.new((x, 0.0, zc + th)),
                bm_p.verts.new((x, hw, zc + cup)),
                bm_p.verts.new((x, 0.0, zc - th)),
            ))
        for i in range(len(rings_p) - 1):
            r0, r1 = rings_p[i], rings_p[i + 1]
            for j in range(4):
                nj = (j + 1) % 4
                bm_p.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
        bm_p.faces.new(rings_p[0][::-1])
        bm_p.faces.new(rings_p[-1])
        pmesh = bpy.data.meshes.new(name)
        bm_p.to_mesh(pmesh)
        bm_p.free()
        pobj = bpy.data.objects.new(name, pmesh)
        bpy.context.collection.objects.link(pobj)
        pobj.data.materials.append(mat)
        pobj.parent = parent_obj
        return pobj

    # 8 Pivots each carrying Outer Coral/Teal + Mid Staggered + Inner Gold-Cupped Petals (24 total!)
    for i in range(8):
        angle = 2.0 * math.pi * i / 8.0
        pp = bpy.data.objects.new(f"PetalPivot_{i}", None)
        bpy.context.collection.objects.link(pp)
        pp.location = (math.cos(angle) * 0.74, math.sin(angle) * 0.74, 0.72)
        pp.rotation_euler = (0, 0, angle)
        pp.parent = root

        objs.append(make_lotus_petal(f"PetalOuter_{i}", 1.12, 1.08, 0.64, m_petal_coral, pp))

        mid_p = bpy.data.objects.new(f"PetalMidSub_{i}", None)
        bpy.context.collection.objects.link(mid_p)
        mid_p.rotation_euler = (0, 0, math.pi / 8.0)
        mid_p.location = (0, 0, 0.12)
        mid_p.parent = pp
        objs.append(make_lotus_petal(f"PetalMid_{i}", 0.86, 0.90, 0.84, m_petal_teal, mid_p))

        in_p = bpy.data.objects.new(f"PetalInSub_{i}", None)
        bpy.context.collection.objects.link(in_p)
        in_p.location = (-0.08, 0, 0.22)
        in_p.parent = pp
        objs.append(make_lotus_petal(f"PetalInner_{i}", 0.56, 0.68, 0.96, m_petal_gold, in_p))

    auto_uv_and_smooth(objs)
    save_and_export("bounce_flower")


# ===========================================================================
# 6. VAULTED GLASS-AND-BRONZE BOARDING DOCK (P0.1 - 魔法候乘站)
# ===========================================================================
def build_boarding_dock():
    clear_scene()
    root = bpy.data.objects.new("BoardingDockRoot", None)
    bpy.context.collection.objects.link(root)

    m_stone = make_pbr_mat("DockGranite", (0.19, 0.21, 0.25), roughness=0.58, metallic=0.06)
    m_bronze = make_pbr_mat("DockAgedBronze", (0.14, 0.13, 0.12), roughness=0.28, metallic=0.86)
    m_glass = make_pbr_mat("DockVaultGlass", (0.18, 0.36, 0.46), roughness=0.08, metallic=0.14, alpha=0.40)
    m_teal = make_pbr_mat("DockBeaconTeal", (0.14, 0.88, 0.84), roughness=0.20,
                          emission_color=(0.12, 0.88, 0.84), emission_strength=1.95)
    m_gold = make_pbr_mat("DockWarmAccent", (1.0, 0.72, 0.32), roughness=0.22,
                          emission_color=(1.0, 0.68, 0.28), emission_strength=1.75)

    objs = []
    # Beveled granite platform + luminous safety edge
    objs.append(add_box("DockDeck", (2.85, 4.5, 0.22), (0, 0, 0.11), mat=m_stone, bevel=0.04, parent=root))
    objs.append(add_box("DockEdgeGlow", (0.08, 4.3, 0.06), (-1.38, 0, 0.22), mat=m_teal, parent=root))

    # Fluted bronze columns with bases & curved arched canopy ribs
    for py in (-1.75, 0.0, 1.75):
        objs.append(add_cyl(f"ColBase_{py}", 0.14, 0.10, 0.36, 12, (1.12, py, 0.38), mat=m_bronze, parent=root))
        objs.append(add_cyl(f"ColShaft_{py}", 0.075, 0.065, 2.65, 12, (1.12, py, 1.85), mat=m_bronze, parent=root))
        rib_pts = [
            (1.22, py, 3.12),
            (0.45, py, 3.46),
            (-0.35, py, 3.42),
            (-1.05, py, 3.18),
        ]
        objs.append(add_tube_curve(f"CanopyRib_{py}", rib_pts, 0.045, 8, m_bronze, root))

    # Curved canopy roof panes & longitudinal beams
    objs.append(add_box("CanopyGlassA", (1.20, 3.9, 0.05), (0.62, 0, 3.36), rot=(0, -0.22, 0), mat=m_glass, parent=root))
    objs.append(add_box("CanopyGlassB", (1.25, 3.9, 0.05), (-0.42, 0, 3.34), rot=(0, 0.20, 0), mat=m_glass, parent=root))
    objs.append(add_box("CanopyRidge", (0.10, 4.0, 0.10), (0.10, 0, 3.48), mat=m_bronze, parent=root))
    objs.append(add_box("CanopyLightStrip", (0.06, 3.8, 0.05), (0.10, 0, 3.40), mat=m_gold, parent=root))

    # Ornate glowing transit beacon totem
    objs.append(add_box("TotemBase", (0.36, 0.36, 0.40), (1.08, -2.05, 0.42), mat=m_bronze, bevel=0.03, parent=root))
    objs.append(add_box("TotemPost", (0.20, 0.20, 2.25), (1.08, -2.05, 1.65), mat=m_bronze, bevel=0.02, parent=root))
    objs.append(add_cyl("TotemBeacon", 0.20, 0.20, 0.62, 12, (1.08, -2.05, 2.95), mat=m_teal, parent=root))
    objs.append(add_cyl("TotemFinial", 0.24, 0.04, 0.26, 12, (1.08, -2.05, 3.38), mat=m_bronze, parent=root))

    auto_uv_and_smooth(objs)
    save_and_export("boarding_dock")


# ===========================================================================
# 7. ORNATE WROUGHT-IRON STREET LAMP (P0.1 - 暖光铁艺街灯)
# ===========================================================================
def build_street_lamp():
    clear_scene()
    root = bpy.data.objects.new("StreetLampRoot", None)
    bpy.context.collection.objects.link(root)

    m_iron = make_pbr_mat("CastIron", (0.10, 0.11, 0.13), roughness=0.32, metallic=0.88)
    m_brass = make_pbr_mat("LampBrass", (0.58, 0.46, 0.28), roughness=0.30, metallic=0.84)
    m_bulb = make_pbr_mat("FrostedAmberGlass", (1.0, 0.72, 0.34), roughness=0.20,
                          emission_color=(1.0, 0.66, 0.26), emission_strength=1.85)

    objs = []
    # Molded cast-iron pedestal base & tapered fluted post
    objs.append(add_cyl("BasePlinth", 0.24, 0.20, 0.28, 10, (0, 0, 0.14), mat=m_iron, parent=root))
    objs.append(add_cyl("BaseMold", 0.20, 0.11, 0.48, 12, (0, 0, 0.52), mat=m_iron, parent=root))
    objs.append(add_cyl("CollarLow", 0.13, 0.13, 0.08, 12, (0, 0, 0.80), mat=m_brass, parent=root))
    objs.append(add_cyl("LampShaft", 0.085, 0.055, 3.55, 12, (0, 0, 2.58), mat=m_iron, parent=root))
    objs.append(add_cyl("CollarTop", 0.09, 0.09, 0.08, 12, (0, 0, 4.32), mat=m_brass, parent=root))

    # Gracefully curved gooseneck arm + decorative under-scroll
    arm_pts = [(0, 0, 4.32), (0.18, 0, 4.62), (0.55, 0, 4.70), (0.85, 0, 4.50), (0.90, 0, 4.30)]
    objs.append(add_tube_curve("GooseneckArm", arm_pts, 0.036, 8, m_iron, root))
    scroll_pts = [(0.05, 0, 3.85), (0.28, 0, 4.02), (0.48, 0, 4.25), (0.55, 0, 4.62)]
    objs.append(add_tube_curve("ScrollBrace", scroll_pts, 0.020, 6, m_brass, root))

    # Hexagonal lantern cage & warm frosted amber glass
    objs.append(add_cyl("LanternCap", 0.28, 0.08, 0.22, 6, (0.90, 0, 4.22), mat=m_iron, parent=root))
    objs.append(add_cyl("LanternGlass", 0.15, 0.22, 0.38, 6, (0.90, 0, 3.94), mat=m_bulb, parent=root))
    objs.append(add_cyl("LanternBottom", 0.06, 0.15, 0.12, 6, (0.90, 0, 3.70), mat=m_iron, parent=root))

    auto_uv_and_smooth(objs)
    save_and_export("street_lamp")


# ===========================================================================
# 8. DISTANT LANDMARK SPIRE (P0.1 - 星穹塔)
# ===========================================================================
def build_landmark_spire():
    clear_scene()
    root = bpy.data.objects.new("LandmarkSpireRoot", None)
    bpy.context.collection.objects.link(root)

    m_body = make_pbr_mat("SpireSteel", (0.12, 0.15, 0.22), roughness=0.42, metallic=0.68)
    m_teal = make_pbr_mat("SpireTeal", (0.16, 0.88, 0.86), roughness=0.22,
                          emission_color=(0.14, 0.88, 0.86), emission_strength=2.1)
    m_amber = make_pbr_mat("SpireAmber", (1.0, 0.70, 0.34), roughness=0.22,
                           emission_color=(1.0, 0.68, 0.30), emission_strength=2.2)
    m_violet = make_pbr_mat("SpireViolet", (0.58, 0.42, 0.94), roughness=0.22,
                            emission_color=(0.56, 0.40, 0.92), emission_strength=1.9)

    objs = []
    objs.append(add_box("SpireBase", (10.2, 10.2, 18.0), (0, 0, 9.0), mat=m_body, bevel=0.30, parent=root))
    objs.append(add_box("SpireMid", (7.0, 7.0, 16.0), (0, 0, 25.0), mat=m_body, bevel=0.24, parent=root))
    objs.append(add_cyl("SpireUpper", 3.5, 1.35, 15.0, 8, (0, 0, 40.0), mat=m_body, parent=root))
    objs.append(add_cyl("SpireNeedle", 0.52, 0.08, 12.0, 8, (0, 0, 53.0), mat=m_teal, parent=root))

    for z, r, mat in ((18.2, 5.5, m_amber), (33.2, 3.9, m_teal), (45.8, 2.9, m_violet)):
        objs.append(add_cyl(f"CrownRing_{z}", r, r, 0.65, 16, (0, 0, z), mat=mat, parent=root))
    for ang in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
        cx, cy = math.cos(ang) * 3.55, math.sin(ang) * 3.55
        objs.append(add_box(f"Flute_{ang:.1f}", (0.36, 0.36, 28.5), (cx, cy, 19.0), mat=m_amber, parent=root))

    auto_uv_and_smooth(objs)
    save_and_export("landmark_spire")


def main():
    build_hero_building_corner()
    build_cafe_building()
    build_boutique_west()
    build_neon_fish()
    build_bounce_flower()
    build_boarding_dock()
    build_street_lamp()
    build_landmark_spire()
    print("[Blender P0.1] All 8 high-craft assets built and exported successfully.")


if __name__ == "__main__":
    main()
