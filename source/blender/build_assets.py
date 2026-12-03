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
# HELPER: Extruded Polygon Footprint & Steep Pitched Gable Roof Builders
# ===========================================================================
def add_extruded_poly(name, pts_2d, z0, z1, mat=None, bevel=0.04, parent=None):
    bm = bmesh.new()
    bottom = [bm.verts.new((x, y, z0)) for (x, y) in pts_2d]
    top = [bm.verts.new((x, y, z1)) for (x, y) in pts_2d]
    n = len(pts_2d)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((bottom[i], bottom[ni], top[ni], top[i]))
    bm.faces.new(bottom[::-1])
    bm.faces.new(top)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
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


def add_pitched_gable_roof(name, w, d, ridge_h, z_base, ridge_axis="y", overhang=0.38, mat=None, parent=None):
    """Builds a true steep pitched gable roof prism (NOT a flat box!)."""
    bm = bmesh.new()
    hw = w * 0.5 + overhang
    hd = d * 0.5 + overhang
    if ridge_axis == "y":
        v0 = bm.verts.new((-hw, -hd, z_base))
        v1 = bm.verts.new((hw, -hd, z_base))
        v2 = bm.verts.new((hw, hd, z_base))
        v3 = bm.verts.new((-hw, hd, z_base))
        r0 = bm.verts.new((0.0, -hd, z_base + ridge_h))
        r1 = bm.verts.new((0.0, hd, z_base + ridge_h))
        bm.faces.new((v0, v1, r0))
        bm.faces.new((v2, v3, r1))
        bm.faces.new((v1, v2, r1, r0))
        bm.faces.new((v3, v0, r0, r1))
        bm.faces.new((v0, v3, v2, v1))
    else:
        v0 = bm.verts.new((-hw, -hd, z_base))
        v1 = bm.verts.new((hw, -hd, z_base))
        v2 = bm.verts.new((hw, hd, z_base))
        v3 = bm.verts.new((-hw, hd, z_base))
        r0 = bm.verts.new((-hw, 0.0, z_base + ridge_h))
        r1 = bm.verts.new((hw, 0.0, z_base + ridge_h))
        bm.faces.new((v0, r0, v3))
        bm.faces.new((v1, v2, r1))
        bm.faces.new((v0, v1, r1, r0))
        bm.faces.new((v2, v3, r0, r1))
        bm.faces.new((v0, v3, v2, v1))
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


def add_oriel_bay(objs, prefix, loc, rot_z, w, h, m_wall, m_trim, m_frame, m_glow, m_roof, parent):
    """Sculpts a cantilevered projecting hexagonal Oriel Bay Window on tapered stone corbels."""
    piv = bpy.data.objects.new(f"{prefix}_Pivot", None)
    bpy.context.collection.objects.link(piv)
    piv.location = loc
    piv.rotation_euler = (0, 0, rot_z)
    piv.parent = parent

    # Hexagonal half-bay extending toward +X
    hw = w * 0.5
    pts = [(0.0, -hw), (0.68, -hw * 0.62), (0.68, hw * 0.62), (0.0, hw)]
    objs.append(add_extruded_poly(f"{prefix}_Body", pts, 0.0, h, mat=m_wall, bevel=0.03, parent=piv))
    # Tapered stone corbel base underneath
    bm_c = bmesh.new()
    top = [bm_c.verts.new((x, y, 0.0)) for (x, y) in pts]
    bot = [bm_c.verts.new((x * 0.2, y * 0.45, -0.82)) for (x, y) in pts]
    for i in range(4):
        ni = (i + 1) % 4
        bm_c.faces.new((bot[i], bot[ni], top[ni], top[i]))
    bm_c.faces.new(bot[::-1])
    bm_c.faces.new(top)
    cm = bpy.data.meshes.new(f"{prefix}_Corbel")
    bm_c.to_mesh(cm)
    bm_c.free()
    co = bpy.data.objects.new(f"{prefix}_Corbel", cm)
    bpy.context.collection.objects.link(co)
    co.data.materials.append(m_trim)
    co.parent = piv
    objs.append(co)

    # Steep pyramidal slate turret cap on top of bay
    bm_r = bmesh.new()
    base = [bm_r.verts.new((x * 1.15, y * 1.12, h)) for (x, y) in pts]
    apex = bm_r.verts.new((0.18, 0.0, h + 1.15))
    for i in range(4):
        ni = (i + 1) % 4
        bm_r.faces.new((base[i], base[ni], apex))
    bm_r.faces.new(base[::-1])
    rm = bpy.data.meshes.new(f"{prefix}_Cap")
    bm_r.to_mesh(rm)
    bm_r.free()
    ro = bpy.data.objects.new(f"{prefix}_Cap", rm)
    bpy.context.collection.objects.link(ro)
    ro.data.materials.append(m_roof)
    ro.parent = piv
    objs.append(ro)

    # Glowing lancet panes on the 3 projecting bay faces
    objs.append(add_box(f"{prefix}_GlowF", (0.08, w * 0.50, h * 0.66), (0.68, 0, h * 0.50), mat=m_glow, parent=piv))
    objs.append(add_box(f"{prefix}_MulF", (0.11, 0.05, h * 0.68), (0.69, 0, h * 0.50), mat=m_frame, parent=piv))


def add_dormer_gable(objs, prefix, loc, rot_z, w, h, m_trim, m_roof, m_glow, parent):
    """Adds a sharp triangular gothic/deco dormer protruding from a steep pitched roof."""
    piv = bpy.data.objects.new(f"{prefix}_Dormer", None)
    bpy.context.collection.objects.link(piv)
    piv.location = loc
    piv.rotation_euler = (0, 0, rot_z)
    piv.parent = parent
    objs.append(add_box(f"{prefix}_DWall", (1.15, w, h), (0.15, 0, h * 0.5), mat=m_trim, bevel=0.02, parent=piv))
    objs.append(add_box(f"{prefix}_DGlow", (0.08, w * 0.62, h * 0.68), (0.74, 0, h * 0.52), mat=m_glow, parent=piv))
    objs.append(add_pitched_gable_roof(f"{prefix}_DRoof", 1.35, w + 0.16, h * 0.72, h - 0.05, ridge_axis="x", overhang=0.14, mat=m_roof, parent=piv))


# ===========================================================================
# 1. HERO CORNER BUILDING (B1 - 45° Chamfered Fantasy-Deco Emporium)
#    Inspired by stylized-painted Arcane/Piltover architecture:
#    - 45° chamfered corner entrance facing Main Street & Plaza
#    - Monumental Art-Deco glowing emerald crystal spine & diamond crest
#    - Ribbed glowing emerald glass dome + brass astrolabe ring finial
#    - Steep slate mansard/gabled wings + triangular dormers + hexagonal oriel bays
# ===========================================================================
def build_hero_building_corner():
    clear_scene()
    root = bpy.data.objects.new("HeroBuildingRoot", None)
    bpy.context.collection.objects.link(root)

    m_plaster = make_pbr_mat("PainterlyPlasterWarm", (0.44, 0.34, 0.30), roughness=0.78, metallic=0.02)
    m_plinth = make_pbr_mat("WeatheredGranite", (0.17, 0.19, 0.24), roughness=0.58, metallic=0.06)
    m_trim = make_pbr_mat("CarvedLimestone", (0.55, 0.48, 0.42), roughness=0.52, metallic=0.12)
    m_slate = make_pbr_mat("BlueSlateRoof", (0.16, 0.22, 0.34), roughness=0.44, metallic=0.22)
    m_bronze = make_pbr_mat("ArtDecoBrass", (0.28, 0.24, 0.18), roughness=0.30, metallic=0.84)
    m_iron = make_pbr_mat("DarkWroughtIron", (0.11, 0.13, 0.17), roughness=0.36, metallic=0.82)
    m_emerald = make_pbr_mat("EmeraldMagicGlow", (0.22, 0.96, 0.56), roughness=0.18,
                             emission_color=(0.18, 0.96, 0.52), emission_strength=1.85)
    m_dome_glass = make_pbr_mat("EmeraldDomeGlass", (0.16, 0.72, 0.44), roughness=0.14, metallic=0.12,
                                emission_color=(0.14, 0.78, 0.42), emission_strength=1.25, alpha=0.86)
    m_amber_win = make_pbr_mat("WarmAmberDecoWin", (1.0, 0.72, 0.34), roughness=0.22,
                               emission_color=(1.0, 0.68, 0.28), emission_strength=1.55)
    m_glass = make_pbr_mat("TintedGlass", (0.14, 0.24, 0.32), roughness=0.08, metallic=0.20, alpha=0.36)
    m_curtain = make_pbr_mat("IndigoCurtain", (0.16, 0.18, 0.28), roughness=0.85)

    objs = []
    # Chamfered footprint (South-East corner at +X, -Y in Blender -> +X, +Z in glTF facing Main Street!)
    W, D, C = 8.4, 10.4, 2.85
    hw, hd = W * 0.5, D * 0.5
    chamfer_pts = [
        (-hw, -hd),
        (hw - C, -hd),
        (hw, -hd + C),
        (hw, hd),
        (-hw, hd),
    ]
    chamfer_plinth = [
        (-hw - 0.18, -hd - 0.18),
        (hw - C + 0.08, -hd - 0.18),
        (hw + 0.18, -hd + C - 0.08),
        (hw + 0.18, hd + 0.18),
        (-hw - 0.18, hd + 0.18),
    ]
    chamfer_cornice = [
        (-hw - 0.38, -hd - 0.38),
        (hw - C + 0.16, -hd - 0.38),
        (hw + 0.38, -hd + C - 0.16),
        (hw + 0.38, hd + 0.38),
        (-hw - 0.38, hd + 0.38),
    ]

    # Non-boxy chamfered stone plinth, main walls, belt course & top cornice
    objs.append(add_extruded_poly("HeroPlinth", chamfer_plinth, 0.0, 0.58, mat=m_plinth, bevel=0.04, parent=root))
    objs.append(add_extruded_poly("HeroBody", chamfer_pts, 0.55, 10.6, mat=m_plaster, bevel=0.05, parent=root))
    objs.append(add_extruded_poly("HeroBelt1", chamfer_cornice, 3.95, 4.35, mat=m_trim, bevel=0.04, parent=root))
    objs.append(add_extruded_poly("HeroBelt2", chamfer_cornice, 10.45, 10.95, mat=m_trim, bevel=0.04, parent=root))

    # Steep sloped slate-blue mansard roof hugging the chamfered footprint!
    bm_mr = bmesh.new()
    z0, z1 = 10.92, 13.45
    b_ring = [bm_mr.verts.new((x * 1.03, y * 1.03, z0)) for (x, y) in chamfer_pts]
    t_ring = [bm_mr.verts.new((x * 0.78, y * 0.80, z1)) for (x, y) in chamfer_pts]
    for i in range(5):
        ni = (i + 1) % 5
        bm_mr.faces.new((b_ring[i], b_ring[ni], t_ring[ni], t_ring[i]))
    bm_mr.faces.new(t_ring)
    bm_mr.faces.new(b_ring[::-1])
    mr_mesh = bpy.data.meshes.new("HeroSlateMansard")
    bm_mr.to_mesh(mr_mesh)
    bm_mr.free()
    mr_obj = bpy.data.objects.new("HeroSlateMansard", mr_mesh)
    bpy.context.collection.objects.link(mr_obj)
    mr_obj.data.materials.append(m_slate)
    mr_obj.parent = root
    objs.append(mr_obj)

    # Steep gabled North wing roof accent (breaks flat skyline!)
    objs.append(add_pitched_gable_roof("HeroNorthGable", 7.8, 4.6, 3.6, 10.95, ridge_axis="x", overhang=0.35, mat=m_slate, parent=root))
    objs[-1].location = (0.0, 2.6, 0.0)

    # ---- GRAND 45° CHAMFERED CORNER FOCAL DESIGN (Arcane Emporium Signature!) ----
    # Midpoint of chamfer face: (hw - C/2, -hd + C/2), outward normal = (+0.707, -0.707) -> rotZ = -pi/4
    cf_piv = bpy.data.objects.new("ChamferFacadePivot", None)
    bpy.context.collection.objects.link(cf_piv)
    cf_piv.location = (hw - C * 0.5, -hd + C * 0.5, 0.0)
    cf_piv.rotation_euler = (0, 0, -math.pi * 0.25)
    cf_piv.parent = root

    # Grand recessed glowing emerald Art-Deco doorway + curved marquee + stone steps
    objs.append(add_box("CornerSteps1", (0.95, 2.85, 0.22), (0.45, 0, 0.11), mat=m_trim, bevel=0.03, parent=cf_piv))
    objs.append(add_box("CornerSteps2", (0.62, 2.55, 0.22), (0.30, 0, 0.33), mat=m_trim, bevel=0.03, parent=cf_piv))
    objs.append(add_box("CornerDoorGlow", (0.14, 2.10, 3.05), (-0.06, 0, 1.98), mat=m_emerald, parent=cf_piv))
    # Art-Deco chevron doorway mullions
    objs.append(add_box("CornerDoorFrameL", (0.28, 0.24, 3.25), (0.06, -1.12, 2.02), mat=m_bronze, bevel=0.02, parent=cf_piv))
    objs.append(add_box("CornerDoorFrameR", (0.28, 0.24, 3.25), (0.06, 1.12, 2.02), mat=m_bronze, bevel=0.02, parent=cf_piv))
    objs.append(add_box("CornerDoorChevL", (0.12, 0.08, 1.85), (0.08, -0.46, 2.25), rot=(0.24, 0, 0), mat=m_bronze, parent=cf_piv))
    objs.append(add_box("CornerDoorChevR", (0.12, 0.08, 1.85), (0.08, 0.46, 2.25), rot=(-0.24, 0, 0), mat=m_bronze, parent=cf_piv))
    objs.append(add_box("CornerMarquee", (1.35, 3.55, 0.36), (0.62, 0, 3.92), mat=m_trim, bevel=0.05, parent=cf_piv))

    # Monumental Vertical Glowing Emerald Crystal Spine + Art-Deco Diamond Crest (Z = 4.6 -> 11.8)
    objs.append(add_box("CrystalSpineBack", (0.32, 0.96, 5.65), (0.16, 0, 7.35), mat=m_bronze, bevel=0.04, parent=cf_piv))
    objs.append(add_box("CrystalSpineCore", (0.20, 0.44, 5.10), (0.28, 0, 7.35), mat=m_emerald, bevel=0.02, parent=cf_piv))
    # Iconic large diamond crest crowning the corner cornice!
    objs.append(add_box("CrestOuterDiamond", (0.42, 2.05, 2.05), (0.26, 0, 10.95), rot=(math.pi * 0.25, 0, 0), mat=m_bronze, bevel=0.05, parent=cf_piv))
    objs.append(add_box("CrestInnerDiamond", (0.24, 1.25, 1.25), (0.42, 0, 10.95), rot=(math.pi * 0.25, 0, 0), mat=m_emerald, bevel=0.03, parent=cf_piv))
    objs.append(add_box("CrestCoreGem", (0.26, 0.55, 0.55), (0.50, 0, 10.95), rot=(math.pi * 0.25, 0, 0), mat=m_bronze, bevel=0.02, parent=cf_piv))

    # ---- RIBBED GLOWING EMERALD GLASS DOME + BRASS ASTROLABE FINIAL ----
    dome_cx, dome_cy, dome_z = 0.85, -1.65, 13.35
    objs.append(add_cyl("DomeDrum", 2.75, 2.65, 0.85, 16, (dome_cx, dome_cy, dome_z + 0.35), mat=m_trim, parent=root))
    # Sculpted ribbed hemisphere dome
    bm_d = bmesh.new()
    bmesh.ops.create_uvsphere(bm_d, u_segments=20, v_segments=12, radius=2.55)
    for v in list(bm_d.verts):
        if v.co.z < -0.05:
            bm_d.verts.remove(v)
    dmesh = bpy.data.meshes.new("EmeraldGlassDome")
    bm_d.to_mesh(dmesh)
    bm_d.free()
    dobj = bpy.data.objects.new("EmeraldGlassDome", dmesh)
    bpy.context.collection.objects.link(dobj)
    dobj.location = (dome_cx, dome_cy, dome_z + 0.72)
    dobj.scale = (1.0, 1.0, 0.92)
    dobj.data.materials.append(m_dome_glass)
    dobj.parent = root
    objs.append(dobj)

    # 8 Curved Bronze Meridian Ribs hugging the emerald dome
    for ri in range(8):
        ang = 2.0 * math.pi * ri / 8.0
        rib_pts = []
        for si in range(9):
            phi = (si / 8.0) * (math.pi * 0.48)
            rr = math.cos(phi) * 2.58
            rz = math.sin(phi) * 2.38 + dome_z + 0.72
            rib_pts.append((dome_cx + math.cos(ang) * rr, dome_cy + math.sin(ang) * rr, rz))
        objs.append(add_tube_curve(f"DomeRib_{ri}", rib_pts, 0.065, 6, m_bronze, root))

    # Cupola Lantern + Tilted Brass Astrolabe Rings + Spire Finial!
    cup_z = dome_z + 3.25
    objs.append(add_cyl("DomeCupola", 0.62, 0.48, 0.85, 12, (dome_cx, dome_cy, cup_z), mat=m_bronze, parent=root))
    objs.append(add_cyl("DomeSpire", 0.14, 0.02, 1.85, 8, (dome_cx, dome_cy, cup_z + 1.25), mat=m_bronze, parent=root))
    for ai, tilt in enumerate((0.48, -0.52)):
        ring_pts = []
        for si in range(25):
            a = 2.0 * math.pi * si / 24.0
            rx = math.cos(a) * 1.18
            ry = math.sin(a) * 1.18 * math.cos(tilt)
            rz = math.sin(a) * 1.18 * math.sin(tilt)
            ring_pts.append((dome_cx + rx, dome_cy + ry, cup_z + 0.25 + rz))
        objs.append(add_tube_curve(f"AstrolabeRing_{ai}", ring_pts, 0.045, 6, m_bronze, root))

    # ---- FLANKING WINGS: Projecting Hexagonal Oriel Bays, Emerald/Amber Windows & Dormers ----
    # East Wing (+X) facing Main Street: Cantilevered Oriel Bay + Recessed Windows + Dormers
    add_oriel_bay(objs, "HeroOrielE", (hw - 0.04, 1.45, 5.4), 0.0, 2.35, 3.6, m_plaster, m_trim, m_bronze, m_emerald, m_slate, root)
    add_recessed_window_unit(objs, "HeroWinE1", (hw, -1.15, 6.9), "x", 1, 1.15, 2.15, m_bronze, m_trim, m_glass, m_emerald, m_curtain, root)
    add_recessed_window_unit(objs, "HeroWinE2", (hw, 3.65, 6.9), "x", 1, 1.15, 2.15, m_bronze, m_trim, m_glass, m_amber_win, m_curtain, root)
    # Ground floor warm illuminated display windows along East & South wings
    add_recessed_window_unit(objs, "HeroShopE1", (hw, 0.85, 2.2), "x", 1, 2.45, 2.55, m_bronze, m_trim, m_glass, m_amber_win, m_curtain, root)
    add_recessed_window_unit(objs, "HeroShopE2", (hw, 3.55, 2.2), "x", 1, 1.85, 2.55, m_bronze, m_trim, m_glass, m_emerald, m_curtain, root)
    add_recessed_window_unit(objs, "HeroShopS1", (-1.8, -hd, 2.2), "y", -1, 2.25, 2.55, m_bronze, m_trim, m_glass, m_amber_win, m_curtain, root)
    add_recessed_window_unit(objs, "HeroWinS1", (-2.1, -hd, 6.9), "y", -1, 1.20, 2.15, m_bronze, m_trim, m_glass, m_emerald, m_curtain, root)

    # Triangular Roof Dormers protruding from the steep slate mansard
    add_dormer_gable(objs, "DormE1", (hw - 0.55, -0.8, 10.95), 0.0, 1.25, 1.45, m_trim, m_slate, m_emerald, root)
    add_dormer_gable(objs, "DormE2", (hw - 0.55, 1.45, 10.95), 0.0, 1.25, 1.45, m_trim, m_slate, m_emerald, root)
    add_dormer_gable(objs, "DormS1", (-2.0, -hd + 0.55, 10.95), -math.pi * 0.5, 1.25, 1.45, m_trim, m_slate, m_amber_win, root)

    # Sign mounting brackets on East facade
    for bz in (6.4, 9.8):
        objs.append(add_box(f"SignBracket_{bz}", (1.30, 0.12, 0.12), (hw + 0.65, -hd + 0.55, bz), mat=m_iron, parent=root))

    auto_uv_and_smooth(objs)
    save_and_export("hero_building_corner")


# ===========================================================================
# 2. STEEP-GABLED CAFE TOWNHOUSE (B5 - 暖雾咖啡)
#    True 50° steep pitched gable roof facing Main Street, cantilevered
#    hexagonal oriel bay window, warm amber Art-Deco shopfront & striped awning.
# ===========================================================================
def build_cafe_building():
    clear_scene()
    root = bpy.data.objects.new("CafeBuildingRoot", None)
    bpy.context.collection.objects.link(root)

    m_brick = make_pbr_mat("OchreBrick", (0.42, 0.28, 0.23), roughness=0.80, metallic=0.02)
    m_plinth = make_pbr_mat("CafePlinth", (0.16, 0.16, 0.20), roughness=0.58, metallic=0.05)
    m_trim = make_pbr_mat("CreamStoneTrim", (0.56, 0.48, 0.40), roughness=0.52, metallic=0.10)
    m_slate = make_pbr_mat("BlueSlateRoof", (0.16, 0.22, 0.34), roughness=0.42, metallic=0.24)
    m_bronze = make_pbr_mat("CafeBronze", (0.20, 0.17, 0.14), roughness=0.30, metallic=0.84)
    m_shutter = make_pbr_mat("ForestShutter", (0.12, 0.26, 0.22), roughness=0.62)
    m_awning_a = make_pbr_mat("AwningTerracotta", (0.54, 0.20, 0.19), roughness=0.78)
    m_awning_b = make_pbr_mat("AwningCream", (0.78, 0.68, 0.54), roughness=0.78)
    m_glass = make_pbr_mat("CafeGlass", (0.18, 0.24, 0.32), roughness=0.08, metallic=0.18, alpha=0.36)
    m_warm_int = make_pbr_mat("CafeWarmGlow", (1.0, 0.72, 0.34), roughness=0.4,
                              emission_color=(1.0, 0.68, 0.28), emission_strength=1.55)
    m_curtain = make_pbr_mat("CafeCurtain", (0.24, 0.18, 0.24), roughness=0.85)

    objs = []
    W, D = 6.8, 8.4  # Front faces -X

    objs.append(add_box("CafePlinth", (W + 0.28, D + 0.28, 0.52), (0, 0, 0.26), mat=m_plinth, bevel=0.03, parent=root))
    objs.append(add_box("CafeBody", (W, D, 7.35), (0, 0, 3.98), mat=m_brick, bevel=0.04, parent=root))
    objs.append(add_box("CafeBelt1", (W + 0.44, D + 0.44, 0.28), (0, 0, 3.85), mat=m_trim, bevel=0.03, parent=root))
    objs.append(add_box("CafeEave", (W + 0.56, D + 0.56, 0.32), (0, 0, 7.62), mat=m_trim, bevel=0.04, parent=root))

    # True Steep 50° Pitched Gable Roof (ridge along X so dramatic triangle gable faces Main Street!)
    objs.append(add_pitched_gable_roof("CafeSteepGable", W, D, 4.35, 7.65, ridge_axis="x", overhang=0.45, mat=m_slate, parent=root))
    # Gable attic rose/diamond window on -X gable face
    objs.append(add_box("GableWinFrame", (0.28, 1.35, 1.35), (-W / 2 - 0.05, 0, 9.35), rot=(math.pi * 0.25, 0, 0), mat=m_trim, bevel=0.03, parent=root))
    objs.append(add_box("GableWinGlow", (0.14, 0.92, 0.92), (-W / 2 - 0.14, 0, 9.35), rot=(math.pi * 0.25, 0, 0), mat=m_warm_int, parent=root))
    # Roof ridge finial & tall ornate brick chimney
    objs.append(add_cyl("GableFinial", 0.08, 0.02, 1.25, 8, (-W / 2 - 0.35, 0, 12.55), mat=m_bronze, parent=root))
    objs.append(add_box("ChimneyStack", (1.1, 1.3, 2.8), (1.4, -2.2, 10.95), mat=m_brick, bevel=0.03, parent=root))
    for cy in (-2.5, -1.9):
        objs.append(add_cyl(f"ChimneyPot_{cy}", 0.16, 0.12, 0.60, 10, (1.4, cy, 12.60), mat=m_awning_a, parent=root))

    # Ground-floor Cafe Shopfront + Striped Fabric Awning (-X)
    objs.append(add_box("CafeIntGlow", (0.20, D - 1.4, 3.05), (-W / 2 + 0.04, 0, 2.08), mat=m_warm_int, parent=root))
    objs.append(add_box("CafeFrontGlass", (0.05, D - 1.3, 3.05), (-W / 2 - 0.08, 0, 2.08), mat=m_glass, parent=root))
    for my in (-3.4, -1.7, 0.0, 1.7, 3.4):
        objs.append(add_box(f"CafePier_{my}", (0.38, 0.32, 3.35), (-W / 2 - 0.04, my, 2.15), mat=m_trim, bevel=0.02, parent=root))
    stripes = 12
    sw = (D - 0.8) / stripes
    for i in range(stripes):
        sy = -(D - 0.8) / 2 + (i + 0.5) * sw
        objs.append(add_box(
            f"AwningSlat_{i}", (1.38, sw + 0.01, 0.09), (-W / 2 - 0.62, sy, 3.55),
            rot=(0, -0.28, 0), mat=m_awning_a if i % 2 == 0 else m_awning_b, bevel=0.015, parent=root
        ))
    objs.append(add_box("AwningValence", (0.06, D - 0.78, 0.22), (-W / 2 - 1.28, 0, 3.28), mat=m_awning_a, parent=root))

    # Cantilevered Hexagonal Oriel Bay Window on 2F (-X facade, center) + Shuttered flanking windows!
    add_oriel_bay(objs, "CafeOriel2F", (-W / 2 + 0.04, 0.0, 4.95), math.pi, 2.25, 2.55, m_brick, m_trim, m_bronze, m_warm_int, m_slate, root)
    for wy in (-2.75, 2.75):
        add_recessed_window_unit(
            objs, f"CafeWin2F_{wy:.1f}", (-W / 2, wy, 5.75), "x", -1, 1.12, 1.78,
            m_bronze, m_trim, m_glass, m_warm_int, m_curtain, root
        )
        objs.append(add_box(f"ShutL_{wy:.1f}", (0.08, 0.38, 1.74), (-W / 2 - 0.14, wy - 0.82, 5.75), mat=m_shutter, bevel=0.015, parent=root))
        objs.append(add_box(f"ShutR_{wy:.1f}", (0.08, 0.38, 1.74), (-W / 2 - 0.14, wy + 0.82, 5.75), mat=m_shutter, bevel=0.015, parent=root))

    auto_uv_and_smooth(objs)
    save_and_export("building_cafe_corner")


# ===========================================================================
# 3. STEEP-ROOFED SLATE & STONE BOUTIQUE (B2 - West South Main Street)
#    Steep asymmetric gabled roof + dormers + cantilevered bay + glowing arch door.
# ===========================================================================
def build_boutique_west():
    clear_scene()
    root = bpy.data.objects.new("BoutiqueWestRoot", None)
    bpy.context.collection.objects.link(root)

    m_ceramic = make_pbr_mat("SlateBlueCeramic", (0.24, 0.30, 0.40), roughness=0.48, metallic=0.10)
    m_plinth = make_pbr_mat("DarkStonePlinth", (0.14, 0.16, 0.22), roughness=0.58, metallic=0.06)
    m_trim = make_pbr_mat("WarmLimestoneTrim", (0.54, 0.47, 0.40), roughness=0.48, metallic=0.14)
    m_slate = make_pbr_mat("BlueSlateRoof", (0.15, 0.21, 0.33), roughness=0.42, metallic=0.22)
    m_bronze = make_pbr_mat("BoutiqueBronze", (0.20, 0.17, 0.14), roughness=0.28, metallic=0.86)
    m_glass = make_pbr_mat("VitrineGlass", (0.16, 0.28, 0.36), roughness=0.08, metallic=0.20, alpha=0.36)
    m_warm_int = make_pbr_mat("BoutiqueGlow", (1.0, 0.74, 0.38), roughness=0.42,
                              emission_color=(1.0, 0.70, 0.32), emission_strength=1.50)
    m_teal = make_pbr_mat("BoutiqueTeal", (0.16, 0.90, 0.78), roughness=0.22,
                          emission_color=(0.14, 0.90, 0.76), emission_strength=1.7)
    m_curtain = make_pbr_mat("BoutiqueCurtain", (0.18, 0.22, 0.32), roughness=0.82)

    objs = []
    W, D = 7.4, 10.2  # Front faces +X

    objs.append(add_box("BoutiquePlinth", (W + 0.30, D + 0.30, 0.52), (0, 0, 0.26), mat=m_plinth, bevel=0.03, parent=root))
    objs.append(add_box("BoutiqueMass", (W, D, 8.65), (0, 0, 4.82), mat=m_ceramic, bevel=0.04, parent=root))
    objs.append(add_box("BoutiqueBelt", (W + 0.46, D + 0.46, 0.30), (0, 0, 4.05), mat=m_trim, bevel=0.03, parent=root))
    objs.append(add_box("BoutiqueEave", (W + 0.62, D + 0.62, 0.36), (0, 0, 9.15), mat=m_trim, bevel=0.04, parent=root))

    # Steep Pitched Main Roof (ridge along Y) + Cross-Gable Dormer Bay facing Main Street (+X)
    objs.append(add_pitched_gable_roof("BoutiqueMainRoof", W, D, 4.15, 9.18, ridge_axis="y", overhang=0.45, mat=m_slate, parent=root))
    add_dormer_gable(objs, "BoutDorm1", (W / 2 - 0.45, -2.5, 9.35), 0.0, 1.55, 1.75, m_trim, m_slate, m_warm_int, root)
    add_dormer_gable(objs, "BoutDorm2", (W / 2 - 0.45, 2.5, 9.35), 0.0, 1.55, 1.75, m_trim, m_slate, m_warm_int, root)

    # Tapered stone buttresses & fluted pilasters along +X facade
    for py in (-4.4, -2.1, 2.1, 4.4):
        objs.append(add_box(f"Pilaster_{py}", (0.36, 0.42, 8.75), (W / 2 + 0.08, py, 4.80), mat=m_trim, bevel=0.03, parent=root))

    # Recessed shopfront vitrine (+X) + sloped copper-teal rain canopy
    objs.append(add_box("VitrineInt", (0.20, D - 1.5, 3.15), (W / 2 - 0.02, 0, 2.15), mat=m_warm_int, parent=root))
    objs.append(add_box("VitrineGlass", (0.05, D - 1.4, 3.15), (W / 2 + 0.10, 0, 2.15), mat=m_glass, parent=root))
    objs.append(add_box("BoutiqueCanopy", (1.42, D - 0.6, 0.14), (W / 2 + 0.68, 0, 3.78), rot=(0, 0.22, 0), mat=m_slate, bevel=0.02, parent=root))
    objs.append(add_box("BoutiqueCanopyGlow", (0.06, D - 0.8, 0.06), (W / 2 + 1.38, 0, 3.60), mat=m_teal, parent=root))

    # Cantilevered Hexagonal Oriel Bay (center 2F) + Recessed Balcony Windows flanking it!
    add_oriel_bay(objs, "BoutOriel2F", (W / 2 - 0.04, 0.0, 4.85), 0.0, 2.55, 3.35, m_ceramic, m_trim, m_bronze, m_warm_int, m_slate, root)
    for wy in (-3.25, 3.25):
        add_recessed_window_unit(
            objs, f"BoutWin_{wy:.1f}", (W / 2, wy, 6.45), "x", 1, 1.18, 2.05,
            m_bronze, m_trim, m_glass, m_warm_int, m_curtain, root, has_balcony=True
        )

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
# 8. DISTANT GOTHIC-FANTASY CITADEL SILHOUETTE (星穹圣殿)
# ===========================================================================
def build_landmark_spire():
    clear_scene()
    root = bpy.data.objects.new("LandmarkSpireRoot", None)
    bpy.context.collection.objects.link(root)

    m_body = make_pbr_mat("CitadelMistBlue", (0.14, 0.21, 0.34), roughness=0.58, metallic=0.18)
    m_roof = make_pbr_mat("CitadelSlate", (0.10, 0.16, 0.28), roughness=0.45, metallic=0.25)
    m_teal = make_pbr_mat("CitadelTealGlow", (0.18, 0.90, 0.78), roughness=0.22,
                          emission_color=(0.16, 0.90, 0.76), emission_strength=1.8)
    m_amber = make_pbr_mat("CitadelAmberGlow", (1.0, 0.72, 0.34), roughness=0.22,
                           emission_color=(1.0, 0.68, 0.28), emission_strength=1.9)

    objs = []
    # Main cathedral keep & steep gable roof
    objs.append(add_box("KeepBase", (13.0, 10.0, 22.0), (0, 0, 11.0), mat=m_body, bevel=0.25, parent=root))
    objs.append(add_pitched_gable_roof("KeepGable", 13.0, 10.0, 9.5, 21.8, ridge_axis="y", overhang=0.5, mat=m_roof, parent=root))
    # Tall central gothic bell-tower & pointed spire
    objs.append(add_box("CentralTower", (6.2, 6.2, 18.0), (0, 0, 31.0), mat=m_body, bevel=0.18, parent=root))
    objs.append(add_cyl("CentralSpire", 4.1, 0.12, 19.0, 6, (0, 0, 49.0), mat=m_roof, parent=root))
    # Glowing tall gothic rose & lancet windows
    objs.append(add_box("KeepLancetC", (1.4, 10.3, 9.5), (0, 0, 14.5), mat=m_amber, parent=root))
    objs.append(add_box("TowerLancet", (1.2, 6.5, 7.5), (0, 0, 33.0), mat=m_teal, parent=root))

    # 4 Flanking pointed corner turrets for unmistakable fantasy castle skyline
    for tx, ty, th in ((-7.2, -3.2, 26.0), (7.2, -3.2, 28.0), (-5.5, 3.8, 32.0), (5.5, 3.8, 30.0)):
        objs.append(add_cyl(f"Turret_{tx}_{ty}", 2.2, 2.0, th, 8, (tx, ty, th * 0.5), mat=m_body, parent=root))
        objs.append(add_cyl(f"TurretCap_{tx}_{ty}", 2.55, 0.08, 10.5, 8, (tx, ty, th + 5.1), mat=m_roof, parent=root))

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
