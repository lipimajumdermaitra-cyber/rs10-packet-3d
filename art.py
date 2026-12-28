"""Realistic cinematic 3D Blender 4+ scene generator for:
'₹10 ka Packet Aaj Bhi ₹10 ka Kaise?' (C · Miniature & Product, 9:16 vertical).

Uses the runtime API injected by stage.py:
  bpy, scene, cam, root, math, Vector
  mat, surface, focus_on, solid, box, cyl, oval, aim, area, pose
"""

import random
import bmesh


# ---------------------------------------------------------------------------
# Blender 4+ safe shader & geometry helpers
# ---------------------------------------------------------------------------

def _set_input(node, names, value):
    if isinstance(names, str):
        names = (names,)
    for n in names:
        sock = node.inputs.get(n)
        if sock is not None:
            sock.default_value = value
            return sock
    return None


def make_pbr(name, rgb, metal=0.0, rough=0.35, coat=0.0, alpha=1.0,
             emission=None, emit_strength=0.0, aniso=0.0,
             freq=None, relief=0.0003, var=0.08):
    m = mat(name, rgb, metal=metal, rough=rough)
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    _set_input(bsdf, ("Coat Weight", "Clearcoat"), coat)
    _set_input(bsdf, "Anisotropic", aniso)
    if alpha < 1.0:
        _set_input(bsdf, "Alpha", alpha)
        if hasattr(m, "blend_method"):
            m.blend_method = "BLEND"
    if emission is not None and emit_strength > 0.0:
        _set_input(bsdf, ("Emission Color", "Emission"), (*emission, 1.0))
        _set_input(bsdf, "Emission Strength", emit_strength)
    if freq is not None:
        surface(m, frequency=freq, relief=relief, variation=var)
    return m


def empty_at(name, loc):
    ob = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    return ob


def make_text_3d(name, body, pos, size=0.22, rgb=(1.0, 0.90, 0.62),
                 emit=2.8, extrude=0.012, rot_deg=(90, 0, 0), align="CENTER", parent=None):
    curve = bpy.data.curves.new(name + "_curve", type="FONT")
    curve.body = body
    curve.size = size
    curve.extrude = extrude
    curve.bevel_depth = extrude * 0.14
    curve.align_x = align
    curve.align_y = "CENTER"
    ob = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(ob)
    ob.location = pos
    ob.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    m = make_pbr(name + "_mat", rgb, metal=0.15, rough=0.24,
                 emission=rgb, emit_strength=emit)
    ob.data.materials.append(m)
    if parent is not None:
        ob.parent = parent
    return ob


def key_linear(ob):
    if not ob.animation_data or not ob.animation_data.action:
        return
    for fc in ob.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


def link_obj(name, mesh, location=(0, 0, 0), rotation=(0, 0, 0), material=None):
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    ob.location = location
    ob.rotation_euler = rotation
    if material is not None:
        ob.data.materials.append(material)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def lathe_mesh(name, profile_rz, segments=72):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    for i in range(segments):
        ang = (2.0 * math.pi * i) / segments
        ca, sa = math.cos(ang), math.sin(ang)
        rings.append([bm.verts.new((r * ca, r * sa, z)) for (r, z) in profile_rz])
    n_prof = len(profile_rz)
    for i in range(segments):
        r0 = rings[i]
        r1 = rings[(i + 1) % segments]
        for j in range(n_prof - 1):
            try:
                bm.faces.new((r0[j], r1[j], r1[j + 1], r0[j + 1]))
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


# ---------------------------------------------------------------------------
# Palette: C · Miniature & Product (warm wood, teal, terracotta, brass)
# ---------------------------------------------------------------------------

def build_materials():
    return {
        "wood": make_pbr(
            "WarmWalnut", (0.28, 0.16, 0.085), metal=0.0, rough=0.38,
            coat=0.18, freq=28.0, relief=0.0005, var=0.10
        ),
        "wood_dark": make_pbr(
            "DarkWalnutTrim", (0.14, 0.08, 0.04), metal=0.0, rough=0.44,
            freq=34.0, relief=0.0004, var=0.08
        ),
        "teal_wall": make_pbr(
            "TealCeramicWall", (0.065, 0.24, 0.26), metal=0.0, rough=0.36,
            coat=0.22, freq=38.0, relief=0.0003, var=0.07
        ),
        "brass": make_pbr(
            "BrushedBrass", (0.90, 0.68, 0.24), metal=0.98, rough=0.22,
            aniso=0.50, freq=140.0, relief=0.0002, var=0.06
        ),
        "coin_gold": make_pbr(
            "CoinGold", (0.96, 0.74, 0.22), metal=0.98, rough=0.18,
            aniso=0.40, freq=120.0, relief=0.00018, var=0.05
        ),
        "terracotta": make_pbr(
            "TerracottaFoil", (0.76, 0.22, 0.11), metal=0.38, rough=0.24,
            coat=0.55, freq=95.0, relief=0.00018, var=0.06
        ),
        "cream_band": make_pbr(
            "CreamLabel", (0.95, 0.88, 0.72), metal=0.08, rough=0.30,
            coat=0.28, freq=80.0, relief=0.0001, var=0.04
        ),
        "foil_silver": make_pbr(
            "SilverFoil", (0.80, 0.82, 0.84), metal=0.96, rough=0.20,
            aniso=0.55, freq=150.0, relief=0.00015, var=0.05
        ),
        "scale_body": make_pbr(
            "ScaleTeal", (0.09, 0.34, 0.36), metal=0.25, rough=0.26,
            coat=0.45, freq=90.0, relief=0.00015, var=0.05
        ),
        "screen_dark": make_pbr(
            "ScaleScreen", (0.03, 0.05, 0.05), metal=0.1, rough=0.16, coat=0.65
        ),
        "ceramic_white": make_pbr(
            "CeramicWhite", (0.92, 0.90, 0.86), metal=0.0, rough=0.24, coat=0.45
        ),
        "flour": make_pbr(
            "WheatFlour", (0.96, 0.93, 0.84), metal=0.0, rough=0.82,
            freq=180.0, relief=0.0006, var=0.06
        ),
        "sugar": make_pbr(
            "SugarCrystals", (0.98, 0.97, 0.94), metal=0.0, rough=0.36,
            coat=0.3, freq=220.0, relief=0.0005, var=0.08
        ),
        "oil_amber": make_pbr(
            "CookingOil", (0.94, 0.62, 0.10), metal=0.0, rough=0.08,
            coat=0.85, alpha=0.88
        ),
        "glass_jar": make_pbr(
            "ClearJar", (0.86, 0.94, 0.95), metal=0.05, rough=0.06,
            coat=0.90, alpha=0.32
        ),
        "cardboard": make_pbr(
            "CrateKraft", (0.58, 0.40, 0.24), metal=0.0, rough=0.72,
            freq=60.0, relief=0.0005, var=0.09
        ),
        "arrow_terra": make_pbr(
            "CostArrow", (0.98, 0.34, 0.12), metal=0.1, rough=0.24,
            emission=(0.98, 0.34, 0.12), emit_strength=3.6
        ),
        "cross_red": make_pbr(
            "CrossRed", (0.95, 0.22, 0.14), metal=0.1, rough=0.24,
            emission=(0.95, 0.20, 0.12), emit_strength=4.2
        ),
        "tag_card": make_pbr(
            "PriceTag", (0.96, 0.90, 0.76), metal=0.0, rough=0.40, coat=0.15
        ),
    }


# ---------------------------------------------------------------------------
# Tabletop miniature studio set & soft window lighting
# ---------------------------------------------------------------------------

def build_studio(mats):
    # Warm walnut tabletop
    box((0, 0, -0.25), (14.0, 10.0, 0.50), mats["wood"], bevel=0.04)
    # Front bevelled table lip
    box((0, -4.95, -0.26), (14.0, 0.18, 0.56), mats["wood_dark"], bevel=0.03)
    # Teal ceramic rear wall
    box((0, 3.8, 3.8), (14.0, 0.35, 8.6), mats["teal_wall"], bevel=0.02)
    # Brass wainscot trim bars
    for z in (1.1, 2.5, 3.9):
        box((0, 3.60, z), (13.6, 0.04, 0.045), mats["brass"], bevel=0.006)


def setup_window_lights(hero_pos=(0, 0, 1.1)):
    hx, hy, hz = hero_pos
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.18, 0.24, 0.26, 1.0)
    bg.inputs[1].default_value = 0.45

    # Soft warm afternoon window key from front-right
    area((hx + 3.8, hy - 3.6, hz + 3.6), hero_pos, watts=460, size=2.8, rgb=(1.0, 0.90, 0.74))
    # Subtle cool teal rim from back-left
    area((hx - 3.8, hy + 2.6, hz + 2.9), hero_pos, watts=280, size=2.4, rgb=(0.66, 0.88, 0.92))
    # Soft warm bounce from front-left low
    area((hx - 2.6, hy - 3.4, hz + 1.0), hero_pos, watts=120, size=3.0, rgb=(0.95, 0.88, 0.78))


# ---------------------------------------------------------------------------
# Hero miniature assets
# ---------------------------------------------------------------------------

def build_packet(mats, pos=(0, 0, 0.0), width=1.18, depth=0.46, height=1.62,
                 label_top="BISCUIT", label_main="Rs.10", sub_text="80g", name="Packet"):
    """Build a realistic pillowed biscuit packet with crimped sealed ends."""
    root_ob = empty_at(name, pos)
    # Slightly puffed pillow body
    body = box((0, 0, height * 0.5), (width, depth, height * 0.86), mats["terracotta"], bevel=0.10)
    body.parent = root_ob
    # Top and bottom crimped metallic foil fins
    for sz in (height * 0.055, height * 0.945):
        fin = box((0, 0, sz), (width * 1.02, depth * 0.22, height * 0.11), mats["foil_silver"], bevel=0.015)
        fin.parent = root_ob
        # Fine crimp ridges
        for k in range(-3, 4):
            ridge = box((k * width * 0.125, -depth * 0.115, sz), (0.025, 0.015, height * 0.095),
                        mats["brass"], bevel=0.002)
            ridge.parent = root_ob
    # Cream front band
    band = box((0, -depth * 0.49, height * 0.50), (width * 0.88, 0.03, height * 0.46),
               mats["cream_band"], bevel=0.01)
    band.parent = root_ob
    # Crisp printed front text
    make_text_3d(name + "_top", label_top, (0, -depth * 0.52, height * 0.64),
                 size=0.105 * (width / 1.18), rgb=(0.45, 0.16, 0.08), emit=0.15,
                 extrude=0.006, parent=root_ob)
    make_text_3d(name + "_main", label_main, (0, -depth * 0.52, height * 0.47),
                 size=0.22 * (width / 1.18), rgb=(0.76, 0.18, 0.08), emit=0.35,
                 extrude=0.010, parent=root_ob)
    if sub_text:
        make_text_3d(name + "_sub", sub_text, (0, -depth * 0.52, height * 0.33),
                     size=0.115 * (width / 1.18), rgb=(0.14, 0.34, 0.36), emit=0.15,
                     extrude=0.006, parent=root_ob)
    return root_ob


def build_coin(mats, pos=(0, 0, 0.0), radius=0.46, thick=0.095, label="10"):
    root_ob = empty_at("Coin10", pos)
    rim = cyl((0, 0, radius), radius, thick, mats["coin_gold"], bevel=0.015)
    rim.rotation_euler = (math.radians(90), 0, 0)
    rim.parent = root_ob
    inner = cyl((0, -thick * 0.51, radius), radius * 0.78, 0.018, mats["brass"], bevel=0.004)
    inner.rotation_euler = (math.radians(90), 0, 0)
    inner.parent = root_ob
    make_text_3d("CoinTxt", label, (0, -thick * 0.62, radius), size=0.34,
                 rgb=(0.98, 0.90, 0.56), emit=1.6, extrude=0.014, parent=root_ob)
    return root_ob


def build_scale(mats, pos=(0, 0, 0.0), readout="80g"):
    root_ob = empty_at("Scale", pos)
    # Sloped teal chassis
    base = box((0, 0, 0.22), (1.75, 1.45, 0.44), mats["scale_body"], bevel=0.05)
    base.parent = root_ob
    # Brass weighing pan on top
    stem = cyl((0, 0.08, 0.50), 0.16, 0.16, mats["brass"], bevel=0.01)
    stem.parent = root_ob
    pan = cyl((0, 0.08, 0.58), 0.76, 0.07, mats["brass"], top=0.80, bevel=0.015)
    pan.parent = root_ob
    # Front dark digital LCD panel
    scr = box((0, -0.73, 0.22), (0.98, 0.04, 0.26), mats["screen_dark"], bevel=0.01)
    scr.parent = root_ob
    make_text_3d("ScaleReadout", readout, (0, -0.76, 0.22), size=0.17,
                 rgb=(1.0, 0.80, 0.32), emit=4.2, extrude=0.006, parent=root_ob)
    return root_ob


def build_ingredients(mats):
    # Flour bowl (left)
    bowl_prof = [(0.0, 0.0), (0.32, 0.0), (0.50, 0.14), (0.56, 0.40), (0.52, 0.42), (0.44, 0.18), (0.0, 0.12)]
    bmesh_bowl = lathe_mesh("FlourBowl", bowl_prof, segments=64)
    bowl = link_obj("FlourBowl", bmesh_bowl, (-1.28, -0.15, 0.0), material=mats["ceramic_white"])
    oval((-1.28, -0.15, 0.36), (0.44, 0.44, 0.18), mats["flour"])
    make_text_3d("LblAata", "AATA", (-1.28, -0.52, 0.72), size=0.15, rgb=(1.0, 0.90, 0.64), emit=2.6)

    # Sugar jar (back-center-right)
    jar = cyl((0.0, 0.78, 0.55), 0.38, 1.10, mats["glass_jar"], bevel=0.02)
    cyl((0.0, 0.78, 0.36), 0.34, 0.68, mats["sugar"], bevel=0.01)
    cyl((0.0, 0.78, 1.14), 0.35, 0.12, mats["brass"], bevel=0.015)
    make_text_3d("LblCheeni", "CHEENI", (0.0, 0.45, 1.48), size=0.15, rgb=(1.0, 0.90, 0.64), emit=2.6)

    # Oil bottle (right)
    oil_prof = [(0.0, 0.0), (0.30, 0.0), (0.32, 0.08), (0.32, 0.68), (0.14, 1.00), (0.12, 1.24), (0.14, 1.28)]
    bmesh_oil = lathe_mesh("OilBottle", oil_prof, segments=64)
    link_obj("OilBottle", bmesh_oil, (1.28, -0.10, 0.0), material=mats["oil_amber"])
    cyl((1.28, -0.10, 1.30), 0.13, 0.10, mats["brass"], bevel=0.01)
    make_text_3d("LblTel", "TEL", (1.28, -0.45, 1.56), size=0.15, rgb=(1.0, 0.90, 0.64), emit=2.6)
    return bowl, jar


def build_arrow(mats, pos, length=0.45):
    parent = empty_at("CostArrow", pos)
    shaft = cyl((0, 0, -length * 0.25), 0.032, length * 0.65, mats["arrow_terra"], bevel=0.004)
    shaft.parent = parent
    head = cyl((0, 0, length * 0.22), 0.085, length * 0.34, mats["arrow_terra"], top=0.004, bevel=0.004)
    head.parent = parent
    return parent


def build_foil_roll(mats, pos=(-1.25, 0.0, 0.0)):
    root_ob = empty_at("FoilRoll", pos)
    roll = cyl((0, 0, 0.42), 0.38, 0.92, mats["foil_silver"], bevel=0.015)
    roll.rotation_euler = (0, math.radians(90), 0)
    roll.parent = root_ob
    core = cyl((0, 0, 0.42), 0.16, 0.98, mats["cardboard"], bevel=0.008)
    core.rotation_euler = (0, math.radians(90), 0)
    core.parent = root_ob
    sheet = box((0, -0.45, 0.04), (0.90, 0.95, 0.02), mats["foil_silver"], bevel=0.003)
    sheet.parent = root_ob
    return root_ob


def build_crates(mats, pos=(0.0, 0.35, 0.0)):
    root_ob = empty_at("Crates", pos)
    for lx, lz in ((-0.36, 0.26), (0.36, 0.26), (0.0, 0.78)):
        c = box((lx, 0, lz), (0.64, 0.56, 0.50), mats["cardboard"], bevel=0.02)
        c.parent = root_ob
        band = box((lx, -0.285, lz), (0.62, 0.015, 0.09), mats["terracotta"], bevel=0.004)
        band.parent = root_ob
    return root_ob


# ---------------------------------------------------------------------------
# Shot builder — called by stage.py / render_fast.py
# ---------------------------------------------------------------------------

def build(s):
    mats = build_materials()
    build_studio(mats)
    idx = s.index

    # Shot 0: Hero miniature biscuit packet + brass ₹10 coin on warm wood
    if idx == 0:
        build_packet(mats, (-0.18, 0.0, 0.0), width=1.22, depth=0.48, height=1.70,
                     label_top="CLASSIC", label_main="Rs.10", sub_text="10 SAAL PEHLE")
        coin = build_coin(mats, (0.82, -0.35, 0.0), radius=0.42)
        pose(coin, 0.0, deg=(0, 0, -28))
        pose(coin, s.u, deg=(0, 0, -8))
        pose(coin, 1.0, deg=(0, 0, 8))

        setup_window_lights((0.1, 0, 0.95))
        tgt = empty_at("Focus", (0.12, -0.1, 0.92))
        pose(cam, 0.0, pos=(0.65, -5.6, 2.15), target=(0.1, 0, 0.88))
        pose(cam, s.u, pos=(0.15, -4.9, 1.95), target=(0.12, 0, 0.92))
        pose(cam, 1.0, pos=(-0.35, -4.7, 1.85), target=(0.12, 0, 0.94))
        focus_on(tgt, lens_mm=50, fstop=4.2)

    # Shot 1: Price tag flips smoothly -> TODAY · Rs.10
    elif idx == 1:
        build_packet(mats, (-0.15, 0.0, 0.0), width=1.22, depth=0.48, height=1.70,
                     label_top="AAJ BHI", label_main="Rs.10", sub_text="SAME PRICE")
        build_coin(mats, (0.82, -0.38, 0.0), radius=0.42)
        tag = box((0.0, -0.25, 2.22), (1.42, 0.06, 0.50), mats["tag_card"], bevel=0.02)
        make_text_3d("TagNow", "AAJ:  Rs.10", (0.0, -0.05, 0.0), size=0.21,
                     rgb=(0.76, 0.18, 0.08), emit=0.5, extrude=0.01, parent=tag)
        pose(tag, 0.0, deg=(0, 90, 0))
        pose(tag, s.u, deg=(0, 0, 0))
        pose(tag, 1.0, deg=(0, -4, 0))

        setup_window_lights((0.1, 0, 1.15))
        tgt = empty_at("Focus", (0.1, -0.1, 1.18))
        pose(cam, 0.0, pos=(0.25, -5.8, 2.35), target=(0.1, 0, 1.18))
        pose(cam, 1.0, pos=(-0.15, -5.3, 2.15), target=(0.1, 0, 1.20))
        focus_on(tgt, lens_mm=48, fstop=4.5)

    # Shot 2: Ingredient trio (aata, cheeni, tel) with rising cost arrows
    elif idx == 2:
        build_ingredients(mats)
        for ax in (-1.28, 0.0, 1.28):
            ay = -0.35 if ax != 0.0 else 0.35
            az = 1.05 if ax == -1.28 else (1.85 if ax == 0.0 else 1.92)
            arr = build_arrow(mats, (ax, ay, az), length=0.38)
            pose(arr, 0.0, pos=(ax, ay, az - 0.18))
            pose(arr, s.u, pos=(ax, ay, az + 0.18))
            pose(arr, 1.0, pos=(ax, ay, az + 0.34))
            key_linear(arr)

        setup_window_lights((0, 0, 1.05))
        tgt = empty_at("Focus", (0, 0.1, 0.95))
        pose(cam, 0.0, pos=(0.25, -8.3, 3.05), target=(0, 0.1, 0.98))
        pose(cam, 1.0, pos=(-0.20, -7.6, 2.75), target=(0, 0.1, 1.05))
        focus_on(tgt, lens_mm=40, fstop=5.0)

    # Shot 3: Biscuit packet lowers smoothly onto brass weighing scale
    elif idx == 3:
        build_scale(mats, (0, 0, 0.0), readout="80g")
        pkt = build_packet(mats, (0, 0.08, 1.55), width=1.10, depth=0.44, height=1.50,
                           label_top="WEIGHT", label_main="Rs.10", sub_text="CHECK")
        pose(pkt, 0.0, pos=(0, 0.08, 1.95))
        pose(pkt, s.u, pos=(0, 0.08, 0.61))
        pose(pkt, 1.0, pos=(0, 0.08, 0.61))

        setup_window_lights((0, 0, 1.15))
        tgt = empty_at("Focus", (0, -0.1, 1.05))
        pose(cam, 0.0, pos=(1.05, -5.8, 2.45), target=(0, 0, 1.12))
        pose(cam, s.u, pos=(0.25, -5.2, 2.05), target=(0, 0, 1.02))
        pose(cam, 1.0, pos=(-0.15, -5.0, 1.95), target=(0, 0, 1.02))
        focus_on(tgt, lens_mm=48, fstop=4.2)

    # Shot 4: Price fixed (Rs.10 coin), packet physically shrinks in size
    elif idx == 4:
        build_scale(mats, (-0.18, 0.0, 0.0), readout="65g")
        pkt = build_packet(mats, (-0.18, 0.08, 0.61), width=1.12, depth=0.46, height=1.56,
                           label_top="SAME PRICE", label_main="Rs.10", sub_text="LIGHTER")
        pose(pkt, 0.0, scale=(1.0, 1.0, 1.0))
        pose(pkt, s.u, scale=(0.88, 0.86, 0.78))
        pose(pkt, 1.0, scale=(0.85, 0.82, 0.74))
        build_coin(mats, (1.02, -0.42, 0.0), radius=0.40)

        setup_window_lights((0.05, 0, 1.10))
        tgt = empty_at("Focus", (0.05, 0, 1.05))
        pose(cam, 0.0, pos=(0.15, -5.4, 3.65), target=(0.05, 0, 0.95))
        pose(cam, 1.0, pos=(-0.15, -5.0, 3.05), target=(0.05, 0, 0.98))
        focus_on(tgt, lens_mm=45, fstop=4.8)

    # Shot 5: Side-by-side comparison — 80g (left) vs 65g (right)
    elif idx == 5:
        build_packet(mats, (-0.82, 0.0, 0.0), width=1.08, depth=0.44, height=1.78,
                     label_top="PEHLE", label_main="Rs.10", sub_text="80g")
        build_packet(mats, (0.82, 0.0, 0.0), width=0.92, depth=0.38, height=1.34,
                     label_top="AB", label_main="Rs.10", sub_text="65g")
        make_text_3d("Tag80", "80g", (-0.82, -0.25, 2.22), size=0.34, rgb=(0.92, 0.94, 0.96), emit=2.6)
        make_text_3d("Tag65", "65g", (0.82, -0.25, 1.88), size=0.36, rgb=(1.0, 0.76, 0.24), emit=4.2)

        setup_window_lights((0, 0, 1.15))
        tgt = empty_at("Focus", (0, -0.1, 1.12))
        pose(cam, 0.0, pos=(-0.35, -6.5, 2.45), target=(0, 0, 1.12))
        pose(cam, s.u, pos=(0.15, -6.0, 2.25), target=(0, 0, 1.10))
        pose(cam, 1.0, pos=(0.35, -5.8, 2.18), target=(0.1, 0, 1.10))
        focus_on(tgt, lens_mm=44, fstop=4.8)

    # Shot 6: Hero 3D SHRINKFLATION reveal
    elif idx == 6:
        build_packet(mats, (-0.76, 0.15, 0.0), width=1.04, depth=0.42, height=1.68,
                     label_top="PEHLE", label_main="Rs.10", sub_text="80g")
        build_packet(mats, (0.76, -0.10, 0.0), width=0.90, depth=0.36, height=1.28,
                     label_top="AB", label_main="Rs.10", sub_text="65g")
        title = make_text_3d("ShrinkTitle", "SHRINKFLATION", (0.0, -0.25, 2.38),
                             size=0.30, rgb=(1.0, 0.78, 0.28), emit=4.5, extrude=0.018)
        pose(title, 0.0, pos=(0.0, -0.25, 2.65), scale=0.82)
        pose(title, s.u, pos=(0.0, -0.25, 2.38), scale=1.05)
        pose(title, 1.0, pos=(0.0, -0.25, 2.38), scale=1.0)

        setup_window_lights((0, 0, 1.35))
        tgt = empty_at("Focus", (0, -0.1, 1.35))
        pose(cam, 0.0, pos=(0.25, -6.6, 2.45), target=(0, 0, 1.35))
        pose(cam, 1.0, pos=(-0.15, -6.1, 2.25), target=(0, 0, 1.38))
        focus_on(tgt, lens_mm=42, fstop=4.6)

    # Shot 7: "Kya sirf wazan kam karna kaafi hai? NAHI."
    elif idx == 7:
        build_packet(mats, (0, 0, 0.0), width=0.96, depth=0.40, height=1.38,
                     label_top="SIRF", label_main="65g", sub_text="KAAFI?")
        bar1 = box((0, -0.32, 0.72), (1.35, 0.05, 0.11), mats["cross_red"], bevel=0.01)
        bar2 = box((0, -0.32, 0.72), (1.35, 0.05, 0.11), mats["cross_red"], bevel=0.01)
        for ob, ang in ((bar1, 38), (bar2, -38)):
            pose(ob, 0.0, deg=(0, ang, 0), scale=0.01)
            pose(ob, max(0.05, s.u - 0.12), deg=(0, ang, 0), scale=0.01)
            pose(ob, s.u, deg=(0, ang, 0), scale=1.06)
            pose(ob, 1.0, deg=(0, ang, 0), scale=1.0)

        setup_window_lights((0, 0, 0.95))
        tgt = empty_at("Focus", (0, -0.1, 0.82))
        pose(cam, 0.0, pos=(0.25, -4.6, 1.75), target=(0, 0, 0.82))
        pose(cam, s.u, pos=(-0.1, -5.2, 1.95), target=(0, 0, 0.82))
        pose(cam, 1.0, pos=(-0.2, -5.4, 2.0), target=(0, 0, 0.82))
        focus_on(tgt, lens_mm=50, fstop=4.2)

    # Shot 8: Three secrets — foil packaging roll, transport crates, packet scale
    elif idx == 8:
        build_foil_roll(mats, (-1.15, -0.25, 0.0))
        build_crates(mats, (0.0, 0.45, 0.0))
        build_packet(mats, (1.15, -0.25, 0.0), width=0.80, depth=0.34, height=1.18,
                     label_top="SCALE", label_main="Rs.10", sub_text="CRORE+")
        make_text_3d("S1", "PACKAGING", (-1.15, -0.55, 1.18), size=0.14, rgb=(0.95, 0.96, 0.98), emit=2.8)
        make_text_3d("S2", "TRANSPORT", (0.0, 0.10, 1.38), size=0.14, rgb=(1.0, 0.82, 0.36), emit=3.2)
        make_text_3d("S3", "SCALE", (1.15, -0.55, 1.48), size=0.16, rgb=(1.0, 0.82, 0.36), emit=3.4)

        setup_window_lights((0, 0, 0.95))
        tgt = empty_at("Focus", (0, 0.0, 0.82))
        pose(cam, 0.0, pos=(-0.45, -8.4, 2.75), target=(-0.15, 0, 0.78))
        pose(cam, 0.5, pos=(0.0, -8.6, 2.85), target=(0.0, 0.1, 0.82))
        pose(cam, 1.0, pos=(0.45, -8.2, 2.70), target=(0.15, 0, 0.82))
        focus_on(tgt, lens_mm=38, fstop=5.2)

    # Shot 9: High overhead view — multiplying packet volume grid
    elif idx == 9:
        rng = random.Random(101)
        idx_c = 0
        for row in range(4):
            for col in range(3):
                px = (col - 1) * 0.96
                py = (row - 1.5) * 0.88
                pkt = build_packet(mats, (px, py, 0.0), width=0.72, depth=0.28, height=1.02,
                                   label_top="", label_main="Rs.10", sub_text="", name=f"GridP_{idx_c}")
                delay = min(0.75, idx_c * 0.055)
                pose(pkt, 0.0, pos=(px, py, 0.0), scale=0.01 if idx_c > 0 else 1.0)
                pose(pkt, max(0.02, delay), pos=(px, py, 0.0), scale=0.01 if idx_c > 0 else 1.0)
                pose(pkt, min(0.95, delay + 0.18), pos=(px, py, 0.0), scale=1.04)
                pose(pkt, 1.0, pos=(px, py, 0.0), scale=1.0)
                idx_c += 1

        setup_window_lights((0, 0, 0.8))
        tgt = empty_at("Focus", (0, 0, 0.55))
        pose(cam, 0.0, pos=(0.0, -4.2, 4.9), target=(0, 0, 0.45))
        pose(cam, 1.0, pos=(0.0, -5.0, 5.8), target=(0, 0, 0.50))
        focus_on(tgt, lens_mm=38, fstop=5.6)

    # Shot 10: Hero payoff — packet + brass scale + "GRAM DEKHO"
    else:
        build_scale(mats, (-0.15, 0.0, 0.0), readout="65g")
        build_packet(mats, (-0.15, 0.08, 0.61), width=1.06, depth=0.42, height=1.42,
                     label_top="CHECK", label_main="Rs.10", sub_text="65g")
        build_coin(mats, (0.95, -0.35, 0.0), radius=0.38)
        make_text_3d("PayTop", "GRAM DEKHO", (0.0, -0.35, 2.58), size=0.34,
                     rgb=(1.0, 0.78, 0.28), emit=4.8, extrude=0.016)
        make_text_3d("PaySub", "PRICE NAHI  •  WEIGHT CHECK", (0.0, -0.35, 2.18), size=0.14,
                     rgb=(0.90, 0.96, 0.96), emit=2.8, extrude=0.008)

        setup_window_lights((0, 0, 1.35))
        tgt = empty_at("Focus", (0, -0.1, 1.38))
        pose(cam, 0.0, pos=(0.35, -5.6, 2.25), target=(0, 0, 1.32))
        pose(cam, 1.0, pos=(-0.25, -6.2, 2.50), target=(0, 0, 1.42))
        focus_on(tgt, lens_mm=44, fstop=4.8)
