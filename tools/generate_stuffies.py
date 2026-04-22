"""
Legacy procedural stuffie generator.

This file remains as a lightweight fallback for node naming and quick local
animation tests, but it is no longer the production source of truth for
Hozy-quality stuffies.

Production path:
  1. Build named HOZY_stuffie_* collections in
     /home/p/PenelopeGame/assets_source/hozy_authoring_scene.blend
     via build_hozy_authoring_scene.py
  2. Export with:
     blender --background /home/p/PenelopeGame/assets_source/hozy_authoring_scene.blend \
       --python /home/p/PenelopeGame/tools/export_hozy_collections.py

Legacy fallback run:
  blender --background --python /home/p/PenelopeGame/tools/generate_stuffies.py

Legacy output:
  /home/p/PenelopeGame/threejs/models/{name}.glb

GLTF hierarchy per stuffie (all are scene-level siblings so Three.js can animate independently):
  body   — torso, belly, legs, feet, static accessories
  head   — head sphere, snout, nose, ears (joined), eyes, bow, blush  [origin=neck joint]
  lArm   — left arm + paw                                              [origin=left shoulder]
  rArm   — right arm + paw                                             [origin=right shoulder]
  tail   — tail chain (cat/fox only)                                   [origin=tail base]
  lWing  — left wing (dragon only)                                     [origin=wing root]
  rWing  — right wing (dragon only)                                    [origin=wing root]
"""

import bpy, math, os

OUT_DIR = "/home/p/PenelopeGame/threejs/models"
ASSET_DIR = "/home/p/PenelopeGame/threejs/assets"
os.makedirs(OUT_DIR, exist_ok=True)

print(
    "[WARN] generate_stuffies.py is a legacy fallback. "
    "Use assets_source/hozy_authoring_scene.blend + export_hozy_collections.py "
    "for final Hozy-quality stuffie exports.",
    flush=True,
)

# ─── helpers ─────────────────────────────────────────────────────────────────

def hex_rgb(h):
    h = h & 0xFFFFFF
    return ((h>>16)/255, ((h>>8)&0xFF)/255, (h&0xFF)/255, 1.0)

def clear():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for m in list(bpy.data.meshes):    bpy.data.meshes.remove(m)
    for m in list(bpy.data.materials): bpy.data.materials.remove(m)

def plush_mat(name, color_hex, roughness=0.95):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes; nodes.clear()
    out  = nodes.new('ShaderNodeOutputMaterial')
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    mat.node_tree.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    r,g,b,_ = hex_rgb(color_hex)
    tex = nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(os.path.join(ASSET_DIR, 'plush_fabric_hd.png'), check_existing=True)
    tex.interpolation = 'Smart'
    mix = nodes.new('ShaderNodeMixRGB')
    mix.blend_type = 'MULTIPLY'
    mix.inputs['Fac'].default_value = 1.0
    mix.inputs['Color2'].default_value = (r, g, b, 1)
    mat.node_tree.links.new(tex.outputs['Color'], mix.inputs['Color1'])
    mat.node_tree.links.new(mix.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value     = roughness
    bsdf.inputs['Subsurface Weight'].default_value = 0.10
    bsdf.inputs['Subsurface Radius'].default_value = (max(r*.45, 0.05), max(g*.45, 0.05), max(b*.45, 0.05))
    bsdf.inputs['Specular IOR Level'].default_value = 0.28
    bsdf.inputs['Sheen Weight'].default_value  = 0.58
    bsdf.inputs['Sheen Roughness'].default_value = 0.42
    return mat

def eye_mat(name, color_hex, roughness=0.05):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes; nodes.clear()
    out  = nodes.new('ShaderNodeOutputMaterial')
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    mat.node_tree.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    r,g,b,_ = hex_rgb(color_hex)
    bsdf.inputs['Base Color'].default_value = (r, g, b, 1)
    bsdf.inputs['Roughness'].default_value  = roughness
    if roughness < 0.3:
        bsdf.inputs['Specular IOR Level'].default_value = 0.6
    return mat

def SPH(name, mat, loc, scale):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=22, location=loc)
    obj = bpy.context.active_object
    obj.name = name; obj.scale = scale
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return obj

def CYL(name, mat, loc, scale, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name; obj.scale = scale
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return obj

def CONE(name, mat, loc, scale, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cone_add(vertices=16, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name; obj.scale = scale
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return obj

def TORUS(name, mat, loc, major_r, minor_r, rot=(math.pi/2,0,0)):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_r, minor_radius=minor_r,
        major_segments=28, minor_segments=14,
        location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return obj

def CIRCLE(name, mat, loc, radius, rot=(math.pi/2,0,0)):
    bpy.ops.mesh.primitive_circle_add(vertices=16, radius=radius, fill_type='TRIFAN', location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj

def join_to(parts, new_name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    r = bpy.context.active_object
    r.name = new_name
    return r

def set_origin_to(obj, world_pt):
    saved = bpy.context.scene.cursor.location.copy()
    bpy.context.scene.cursor.location = world_pt
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    bpy.context.scene.cursor.location = saved

def button_eye(x, y, z, iris_col, r=0.040):
    """3D button eye: black sphere + iris disc + white highlight. No dark socket ring."""
    parts = []
    em_black = eye_mat(f"eblk_{x:.2f}", 0x080408, 0.25)
    parts.append(SPH(f"eb_{x:.2f}", em_black, (x, y, z), (r, r*0.60, r)))
    em_iris = eye_mat(f"eiris_{x:.2f}", iris_col, 0.08)
    iris = CIRCLE(f"ei_{x:.2f}", em_iris, (x, y - r*0.42, z), r*0.62)
    parts.append(iris)
    em_hi = eye_mat(f"ehi_{x:.2f}", 0xFFFFFF, 0.04)
    parts.append(SPH(f"eh_{x:.2f}", em_hi, (x + r*.22, y - r*.44, z + r*.30), (r*.20, r*.15, r*.18)))
    return parts

def stitch(mst, p1, p2, n=3, r=0.005):
    parts = []
    for i in range(n):
        t = i/(n-1) if n>1 else 0.5
        loc = tuple(p1[j]*(1-t)+p2[j]*t for j in range(3))
        parts.append(SPH(f"st_{i}_{p1[0]:.2f}", mst, loc, (r, r*.5, r*.8)))
    return parts

def export_glb(name):
    path = os.path.join(OUT_DIR, f"{name}.glb")
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format='GLB',
        export_apply=True,
        export_yup=True,
        export_materials='EXPORT',
        export_image_format='AUTO',
        export_normals=True,
        export_texcoords=True,
    )
    sz = os.path.getsize(path)
    print(f"[OK] {path}  ({sz//1024}KB)")


# ─── BEAR ─────────────────────────────────────────────────────────────────────

def build_bear():
    clear()
    NECK_Z = 0.38
    mBody  = plush_mat("body",  0xC47A3A)
    mBelly = plush_mat("belly", 0xE8C070)
    mPad   = plush_mat("pad",   0x8B5208, 0.85)
    mHoney = plush_mat("honey", 0xF4C430, 0.15)
    mLid   = plush_mat("lid",   0xD2691E, 0.60)
    mEarI  = plush_mat("eri",   0xFFB0A0)
    mBow   = plush_mat("bow",   0xFF6688)
    mNose  = eye_mat("nose",    0x1A0808, 0.15)
    mBlush = eye_mat("blush",   0xFFB0C0, 0.90)
    mSt    = eye_mat("stitch",  0x1A0808, 0.60)

    # BODY group
    torso  = SPH("torso", mBody, (0,0,0), (.38,.30,.40))
    belly  = SPH("belly", mBelly, (0,-.28,.06), (.22,.05,.26))
    lleg   = SPH("ll", mBody, (-.18,0,-.38), (.14,.13,.18))
    rleg   = SPH("rl", mBody, ( .18,0,-.38), (.14,.13,.18))
    lfpad  = SPH("lfp", mPad, (-.18,-.06,-.53), (.10,.06,.12))
    rfpad  = SPH("rfp", mPad, ( .18,-.06,-.53), (.10,.06,.12))
    jar    = CYL("jar", mHoney, (-.58,-.04,.08), (.055,.06,.055))
    jlid   = CYL("jlid", mLid, (-.58,-.04,.16), (.062,.015,.062))
    body   = join_to([torso,belly,lleg,rleg,lfpad,rfpad,jar,jlid], "body")

    # LEFT ARM (origin=left shoulder)
    larm   = SPH("la", mBody, (-.38,0,.14), (.13,.11,.22))
    lpad   = SPH("lp", mPad, (-.50,0,.02), (.07,.06,.06))
    lArm   = join_to([larm,lpad], "lArm")
    set_origin_to(lArm, (-.24, 0, .14))  # shoulder point

    # RIGHT ARM
    rarm   = SPH("ra", mBody, (.38,0,.14), (.13,.11,.22))
    rpad   = SPH("rp", mPad, (.50,0,.02), (.07,.06,.06))
    rArm   = join_to([rarm,rpad], "rArm")
    set_origin_to(rArm, (.24, 0, .14))

    # HEAD group (origin=neck joint)
    head  = SPH("hd", mBody, (0,0,NECK_Z+.30), (.32,.28,.30))
    snout = SPH("sn", mBelly, (0,-.24,NECK_Z+.26), (.14,.10,.12))
    nose  = SPH("ns", mNose, (0,-.33,NECK_Z+.30), (.040,.025,.035))
    lear  = SPH("le", mBody, (-.26,0,NECK_Z+.55), (.10,.07,.10))
    rear  = SPH("re", mBody, (.26,0,NECK_Z+.55), (.10,.07,.10))
    lear_i= SPH("lei",mEarI, (-.26,-.02,NECK_Z+.55), (.055,.04,.055))
    rear_i= SPH("rei",mEarI, (.26,-.02,NECK_Z+.55), (.055,.04,.055))
    bow_l = SPH("bwl",mBow, (-.10,-.02,NECK_Z+.62), (.07,.04,.05))
    bow_r = SPH("bwr",mBow, (.10,-.02,NECK_Z+.62), (.07,.04,.05))
    bow_c = SPH("bwc",mBow, (0,-.02,NECK_Z+.62), (.025,.03,.025))
    lb = CIRCLE("lb",mBlush, (-.165,-.265,NECK_Z+.30), .065)
    rb = CIRCLE("rb",mBlush, (.165,-.265,NECK_Z+.30), .065)
    st_l = stitch(mSt, (-.045,-.34,NECK_Z+.23),(0,-.35,NECK_Z+.20))
    st_r = stitch(mSt, (0,-.35,NECK_Z+.20),(.045,-.34,NECK_Z+.23))
    leye_p = button_eye(-.105, -.24, NECK_Z+.36, 0x8B5208, .042)
    reye_p = button_eye( .105, -.24, NECK_Z+.36, 0x8B5208, .042)
    head_parts = [head,snout,nose,lear,rear,lear_i,rear_i,bow_l,bow_r,bow_c,lb,rb]+st_l+st_r+leye_p+reye_p
    head_obj = join_to(head_parts, "head")
    set_origin_to(head_obj, (0.0, 0.0, NECK_Z))

    export_glb("bear")


# ─── BUNNY ────────────────────────────────────────────────────────────────────

def build_bunny():
    clear()
    NECK_Z = 0.38
    mBody  = plush_mat("body",  0xF5E0E8)
    mBelly = plush_mat("belly", 0xFFEFF5)
    mEarO  = plush_mat("earO",  0xFFCFDF)
    mEarI  = plush_mat("earI",  0xFF9DC0)
    mBow   = plush_mat("bow",   0xFF3399)
    mHrt   = plush_mat("heart", 0xFF4488)
    mNose  = eye_mat("nose",    0xFF6699, 0.20)
    mBlush = eye_mat("blush",   0xFF99CC, 0.90)
    mSt    = eye_mat("stitch",  0x882244, 0.60)

    # BODY
    torso  = SPH("torso",mBody, (0,0,0), (.36,.28,.38))
    belly  = SPH("belly",mBelly,(0,-.26,.05),(.20,.05,.24))
    lleg   = SPH("ll",mBody,(-.16,0,-.36),(.13,.12,.16))
    rleg   = SPH("rl",mBody,(.16,0,-.36),(.13,.12,.16))
    tail   = SPH("tl",mBelly,(0,.26,-.28),(.09,.09,.09))
    hrt    = SPH("hr",mHrt,(-.50,-.04,.10),(.055,.04,.055))
    body   = join_to([torso,belly,lleg,rleg,tail,hrt], "body")

    # ARMS
    la     = SPH("la",mBody,(-.36,0,.12),(.11,.09,.20))
    lArm   = join_to([la], "lArm")
    set_origin_to(lArm, (-.24,0,.12))

    ra     = SPH("ra",mBody,(.36,0,.12),(.11,.09,.20))
    rArm   = join_to([ra], "rArm")
    set_origin_to(rArm, (.24,0,.12))

    # HEAD (including long bunny ears)
    head   = SPH("hd",mBody,(0,0,NECK_Z+.28),(.29,.26,.28))
    snout  = SPH("sn",mBelly,(0,-.22,NECK_Z+.24),(.13,.09,.11))
    nose   = SPH("ns",mNose,(0,-.30,NECK_Z+.28),(.038,.022,.030))
    # Ears (tall cylinders + tops + inner)
    lecyl  = CYL("lec",mEarO,(-.13,-.01,NECK_Z+.66),(.06,.06,.22))
    recyl  = CYL("rec",mEarO,(.13,-.01,NECK_Z+.66),(.06,.06,.22))
    letop  = SPH("let",mEarO,(-.13,-.01,NECK_Z+.89),(.06,.055,.07))
    retop  = SPH("ret",mEarO,(.13,-.01,NECK_Z+.89),(.06,.055,.07))
    leinn  = SPH("lei",mEarI,(-.13,-.04,NECK_Z+.72),(.035,.018,.14))
    reinn  = SPH("rei",mEarI,(.13,-.04,NECK_Z+.72),(.035,.018,.14))
    bow_l  = SPH("bwl",mBow,(-.09,-.02,NECK_Z+.58),(.065,.038,.045))
    bow_r  = SPH("bwr",mBow,(.09,-.02,NECK_Z+.58),(.065,.038,.045))
    bow_c  = SPH("bwc",mBow,(0,-.02,NECK_Z+.58),(.022,.028,.022))
    lb     = CIRCLE("lb",mBlush,(-.155,-.255,NECK_Z+.27),.058)
    rb     = CIRCLE("rb",mBlush,(.155,-.255,NECK_Z+.27),.058)
    st_l   = stitch(mSt,(-.04,-.31,NECK_Z+.21),(0,-.32,NECK_Z+.19))
    st_r   = stitch(mSt,(0,-.32,NECK_Z+.19),(.04,-.31,NECK_Z+.21))
    leye_p = button_eye(-.10,-.22,NECK_Z+.34,0xE066AA,.040)
    reye_p = button_eye(.10,-.22,NECK_Z+.34,0xE066AA,.040)
    head_parts = [head,snout,nose,lecyl,recyl,letop,retop,leinn,reinn,
                  bow_l,bow_r,bow_c,lb,rb]+st_l+st_r+leye_p+reye_p
    head_obj = join_to(head_parts, "head")
    set_origin_to(head_obj, (0.0, 0.0, NECK_Z))

    export_glb("bunny")


# ─── CAT ──────────────────────────────────────────────────────────────────────

def build_cat():
    clear()
    NECK_Z = 0.38
    mBody  = plush_mat("body",  0x808080)
    mBelly = plush_mat("belly", 0xD0D0D0)
    mStrip = plush_mat("strip", 0x585858)
    mEarO  = plush_mat("earO",  0x585858)
    mEarI  = plush_mat("earI",  0xFFAAAA)
    mBow   = plush_mat("bow",   0xFF4466)
    mCollar= plush_mat("collar",0xFF6060)
    mBell  = eye_mat("bell",    0xFFD700, 0.05)
    mNose  = eye_mat("nose",    0xFF9999, 0.20)
    mWh    = eye_mat("wh",      0x303030, 0.50)
    mBlush = eye_mat("blush",   0xFFAAAA, 0.90)
    mSt    = eye_mat("stitch",  0x180808, 0.60)

    # BODY
    torso  = SPH("torso",mBody,(0,0,0),(.34,.27,.38))
    belly  = SPH("belly",mBelly,(0,-.25,.05),(.19,.05,.23))
    s1     = SPH("s1",mStrip,(0,-.28,.20),(.06,.03,.14))
    s2     = SPH("s2",mStrip,(-.08,-.28,.08),(.04,.03,.12))
    s3     = SPH("s3",mStrip,(.08,-.28,.08),(.04,.03,.12))
    lleg   = SPH("ll",mBody,(-.15,0,-.35),(.12,.11,.16))
    rleg   = SPH("rl",mBody,(.15,0,-.35),(.12,.11,.16))
    collar = TORUS("cl",mCollar,(0,0,NECK_Z-.02),.155,.012)
    bell   = SPH("bell",mBell,(0,-.165,NECK_Z-.04),(.030,.026,.030))
    body   = join_to([torso,belly,s1,s2,s3,lleg,rleg,collar,bell], "body")

    # ARMS
    la     = SPH("la",mBody,(-.34,0,.12),(.10,.09,.19))
    lArm   = join_to([la],"lArm")
    set_origin_to(lArm,(-.22,0,.12))

    ra     = SPH("ra",mBody,(.34,0,.12),(.10,.09,.19))
    rArm   = join_to([ra],"rArm")
    set_origin_to(rArm,(.22,0,.12))

    # TAIL (curled sphere chain, origin at tail base on body back)
    tc = []
    for i,pos in enumerate([(-.20,.18,-.38),(-.30,.10,-.26),(-.36,0,-.14),(-.34,-.06,-.04)]):
        tc.append(SPH(f"tc{i}",mBody,pos,(.065-.003*i,)*3))
    tail_obj = join_to(tc,"tail")
    set_origin_to(tail_obj,(-.12,0,-.36))  # base of tail on body

    # HEAD
    head   = SPH("hd",mBody,(0,0,NECK_Z+.26),(.28,.25,.27))
    snout  = SPH("sn",mBelly,(0,-.21,NECK_Z+.22),(.14,.08,.10))
    nose   = SPH("ns",mNose,(0,-.28,NECK_Z+.26),(.032,.016,.026))
    wh_pos = [(-.095,-.26,NECK_Z+.23),(-.165,-.24,NECK_Z+.23),(-.235,-.22,NECK_Z+.23),
              (.095,-.26,NECK_Z+.23),(.165,-.24,NECK_Z+.23),(.235,-.22,NECK_Z+.23)]
    whiskers = [SPH(f"wh{i}",mWh,p,(.012,.004,.008)) for i,p in enumerate(wh_pos)]
    lear   = CONE("le",mEarO,(-.16,-.01,NECK_Z+.52),(.07,.07,.10))
    rear   = CONE("re",mEarO,(.16,-.01,NECK_Z+.52),(.07,.07,.10))
    lear_i = CONE("lei",mEarI,(-.16,-.03,NECK_Z+.50),(.040,.040,.065))
    rear_i = CONE("rei",mEarI,(.16,-.03,NECK_Z+.50),(.040,.040,.065))
    bow_l  = SPH("bwl",mBow,(-.09,-.02,NECK_Z+.54),(.060,.036,.042))
    bow_r  = SPH("bwr",mBow,(.09,-.02,NECK_Z+.54),(.060,.036,.042))
    bow_c  = SPH("bwc",mBow,(0,-.02,NECK_Z+.54),(.020,.026,.020))
    lb     = CIRCLE("lb",mBlush,(-.155,-.25,NECK_Z+.25),.055)
    rb     = CIRCLE("rb",mBlush,(.155,-.25,NECK_Z+.25),.055)
    st_l   = stitch(mSt,(-.04,-.34,NECK_Z+.21),(0,-.35,NECK_Z+.19))
    st_r   = stitch(mSt,(0,-.35,NECK_Z+.19),(.04,-.34,NECK_Z+.21))
    leye_p = button_eye(-.098,-.20,NECK_Z+.33,0x40C060,.044)
    reye_p = button_eye(.098,-.20,NECK_Z+.33,0x40C060,.044)
    head_parts = [head,snout,nose,lear,rear,lear_i,rear_i,bow_l,bow_r,bow_c,lb,rb]+whiskers+st_l+st_r+leye_p+reye_p
    head_obj = join_to(head_parts,"head")
    set_origin_to(head_obj,(0.0,0.0,NECK_Z))

    export_glb("cat")


# ─── FOX ──────────────────────────────────────────────────────────────────────

def build_fox():
    clear()
    NECK_Z = 0.38
    mBody  = plush_mat("body",  0xE06020)
    mBelly = plush_mat("belly", 0xF8DEC0)
    mEarI  = plush_mat("earI",  0xFF9966)
    mBow   = plush_mat("bow",   0x44AAFF)
    mNose  = eye_mat("nose",    0x100808, 0.15)
    mBlush = eye_mat("blush",   0xFFAA88, 0.90)
    mSt    = eye_mat("stitch",  0x180808, 0.60)

    # BODY
    torso  = SPH("torso",mBody,(0,0,0),(.35,.27,.38))
    belly  = SPH("belly",mBelly,(0,-.26,.04),(.20,.05,.24))
    lleg   = SPH("ll",mBody,(-.16,0,-.36),(.12,.11,.16))
    rleg   = SPH("rl",mBody,(.16,0,-.36),(.12,.11,.16))
    body   = join_to([torso,belly,lleg,rleg],"body")

    # ARMS
    la     = SPH("la",mBody,(-.35,0,.12),(.10,.09,.20))
    lArm   = join_to([la],"lArm")
    set_origin_to(lArm,(-.22,0,.12))

    ra     = SPH("ra",mBody,(.35,0,.12),(.10,.09,.20))
    rArm   = join_to([ra],"rArm")
    set_origin_to(rArm,(.22,0,.12))

    # TAIL (fluffy fox tail, origin at body attachment)
    t0     = SPH("t0",mBody,(.22,.16,-.38),(.10,.10,.14))
    t1     = SPH("t1",mBody,(.34,.08,-.26),(.10,.10,.12))
    t2     = SPH("t2",mBody,(.40,0,-.12),(.095,.095,.10))
    t3     = SPH("t3",mBody,(.38,-.05,.00),(.090,.090,.09))
    t_tip  = SPH("tt",mBelly,(.35,-.06,.08),(.065,.065,.065))
    tail_obj = join_to([t0,t1,t2,t3,t_tip],"tail")
    set_origin_to(tail_obj,(.12,0,-.36))

    # HEAD
    head   = SPH("hd",mBody,(0,0,NECK_Z+.26),(.28,.24,.27))
    snout  = SPH("sn",mBelly,(0,-.25,NECK_Z+.22),(.11,.10,.13))
    nose   = SPH("ns",mNose,(0,-.33,NECK_Z+.26),(.035,.018,.030))
    lchk   = SPH("lc",mBelly,(-.145,-.22,NECK_Z+.24),(.075,.04,.065))
    rchk   = SPH("rc",mBelly,(.145,-.22,NECK_Z+.24),(.075,.04,.065))
    lear   = CONE("le",mBody,(-.16,-.01,NECK_Z+.51),(.075,.075,.11))
    rear   = CONE("re",mBody,(.16,-.01,NECK_Z+.51),(.075,.075,.11))
    lear_i = CONE("lei",mEarI,(-.16,-.03,NECK_Z+.49),(.044,.044,.070))
    rear_i = CONE("rei",mEarI,(.16,-.03,NECK_Z+.49),(.044,.044,.070))
    bow_l  = SPH("bwl",mBow,(-.088,-.02,NECK_Z+.56),(.060,.036,.042))
    bow_r  = SPH("bwr",mBow,(.088,-.02,NECK_Z+.56),(.060,.036,.042))
    bow_c  = SPH("bwc",mBow,(0,-.02,NECK_Z+.56),(.020,.026,.020))
    lb     = CIRCLE("lb",mBlush,(-.160,-.255,NECK_Z+.26),.058)
    rb     = CIRCLE("rb",mBlush,(.160,-.255,NECK_Z+.26),.058)
    st_l   = stitch(mSt,(-.04,-.34,NECK_Z+.21),(0,-.35,NECK_Z+.19))
    st_r   = stitch(mSt,(0,-.35,NECK_Z+.19),(.04,-.34,NECK_Z+.21))
    leye_p = button_eye(-.100,-.20,NECK_Z+.34,0xE08020,.042)
    reye_p = button_eye(.100,-.20,NECK_Z+.34,0xE08020,.042)
    head_parts = [head,snout,nose,lchk,rchk,lear,rear,lear_i,rear_i,
                  bow_l,bow_r,bow_c,lb,rb]+st_l+st_r+leye_p+reye_p
    head_obj = join_to(head_parts,"head")
    set_origin_to(head_obj,(0.0,0.0,NECK_Z))

    export_glb("fox")


# ─── DRAGON ───────────────────────────────────────────────────────────────────

def build_dragon():
    clear()
    NECK_Z = 0.38
    mBody  = plush_mat("body",  0x44AA66)
    mBelly = plush_mat("belly", 0xB0EED0)
    mSpine = plush_mat("spine", 0xFF8844)
    mWng   = plush_mat("wing",  0x228855)
    mEar   = plush_mat("ear",   0x228855)
    mGem   = eye_mat("gem",     0xFF44AA, 0.02)
    mNose  = eye_mat("nose",    0x100810, 0.20)
    mBlush = eye_mat("blush",   0x88FFCC, 0.90)
    mSt    = eye_mat("stitch",  0x100810, 0.60)

    # BODY
    torso  = SPH("torso",mBody,(0,0,0),(.36,.28,.40))
    belly  = SPH("belly",mBelly,(0,-.26,.06),(.22,.05,.26))
    # Body spines
    sps = [CONE(f"sp{i}",mSpine,pos,(.04,.04,.08+i*.015))
           for i,pos in enumerate([(0,.30,.30),(0,.30,.14),(0,.30,-.02),(0,.30,-.18)])]
    lleg   = SPH("ll",mBody,(-.18,0,-.36),(.13,.12,.18))
    rleg   = SPH("rl",mBody,(.18,0,-.36),(.13,.12,.18))
    # Tail
    t0     = SPH("t0",mBody,(0,.22,-.42),(.09,.09,.13))
    t1     = SPH("t1",mBody,(0,.18,-.56),(.075,.075,.10))
    t2     = SPH("t2",mBody,(.06,.12,-.66),(.055,.055,.07))
    t_tip  = CONE("tt",mSpine,(.10,.08,-.74),(.04,.04,.06))
    body   = join_to([torso,belly]+sps+[lleg,rleg,t0,t1,t2,t_tip],"body")

    # ARMS
    la     = SPH("la",mBody,(-.36,0,.14),(.11,.09,.21))
    lArm   = join_to([la],"lArm")
    set_origin_to(lArm,(-.23,0,.14))

    ra     = SPH("ra",mBody,(.36,0,.14),(.11,.09,.21))
    rArm   = join_to([ra],"rArm")
    set_origin_to(rArm,(.23,0,.14))

    # WINGS (flat ellipsoid wings, origin at wing root)
    lwin   = SPH("lw",mWng,(-.52,.12,.22),(.22,.04,.26))
    lWing  = join_to([lwin],"lWing")
    set_origin_to(lWing,(-.34,.08,.22))

    rwin   = SPH("rw",mWng,(.52,.12,.22),(.22,.04,.26))
    rWing  = join_to([rwin],"rWing")
    set_origin_to(rWing,(.34,.08,.22))

    # HEAD
    head   = SPH("hd",mBody,(0,0,NECK_Z+.28),(.30,.26,.29))
    snout  = SPH("sn",mBelly,(0,-.26,NECK_Z+.22),(.13,.12,.16))
    ns_l   = SPH("nsl",mNose,(-.04,-.36,NECK_Z+.28),(.022,.012,.018))
    ns_r   = SPH("nsr",mNose,(.04,-.36,NECK_Z+.28),(.022,.012,.018))
    hs0    = CONE("hs0",mSpine,(0,0,NECK_Z+.60),(.04,.04,.09))
    hs1    = CONE("hs1",mSpine,(-.07,0,NECK_Z+.56),(.030,.030,.065))
    hs2    = CONE("hs2",mSpine,(.07,0,NECK_Z+.56),(.030,.030,.065))
    lear   = SPH("le",mEar,(-.22,-.01,NECK_Z+.52),(.07,.05,.08))
    rear   = SPH("re",mEar,(.22,-.01,NECK_Z+.52),(.07,.05,.08))
    gem    = SPH("gem",mGem,(0,-.18,NECK_Z+.46),(.038,.020,.038))
    lb     = CIRCLE("lb",mBlush,(-.165,-.255,NECK_Z+.27),.060)
    rb     = CIRCLE("rb",mBlush,(.165,-.255,NECK_Z+.27),.060)
    st_l   = stitch(mSt,(-.04,-.37,NECK_Z+.21),(0,-.38,NECK_Z+.19))
    st_r   = stitch(mSt,(0,-.38,NECK_Z+.19),(.04,-.37,NECK_Z+.21))
    leye_p = button_eye(-.105,-.20,NECK_Z+.36,0x88DDFF,.046)
    reye_p = button_eye(.105,-.20,NECK_Z+.36,0x88DDFF,.046)
    head_parts = [head,snout,ns_l,ns_r,hs0,hs1,hs2,lear,rear,gem,lb,rb]+st_l+st_r+leye_p+reye_p
    head_obj = join_to(head_parts,"head")
    set_origin_to(head_obj,(0.0,0.0,NECK_Z))

    export_glb("dragon")


# ─── UNICORN ──────────────────────────────────────────────────────────────────

def build_unicorn():
    clear()
    NECK_Z = 0.38
    mBody  = plush_mat("body",  0xEECCFF)
    mBelly = plush_mat("belly", 0xFFEEFF)
    mMane  = plush_mat("mane",  0xFF88CC)
    mHorn  = plush_mat("horn",  0xFFEE66, 0.30)
    mHoof  = plush_mat("hoof",  0xDDAACF, 0.85)
    mEarO  = plush_mat("earO",  0xEECCFF)
    mEarI  = plush_mat("earI",  0xFF88CC)
    mBow   = plush_mat("bow",   0xAA44FF)
    mStar  = eye_mat("star",    0xFFDD66, 0.10)
    mNose  = eye_mat("nose",    0xDD88BB, 0.20)
    mBlush = eye_mat("blush",   0xFFCCEE, 0.90)
    mLash  = eye_mat("lash",    0x440066, 0.50)
    mSt    = eye_mat("stitch",  0x440055, 0.60)

    # BODY
    torso  = SPH("torso",mBody,(0,0,0),(.35,.27,.38))
    belly  = SPH("belly",mBelly,(0,-.26,.04),(.20,.05,.24))
    lleg   = SPH("ll",mBody,(-.16,0,-.36),(.12,.11,.16))
    rleg   = SPH("rl",mBody,(.16,0,-.36),(.12,.11,.16))
    lfhoof = SPH("lfh",mHoof,(-.16,-.02,-.52),(.080,.06,.090))
    rfhoof = SPH("rfh",mHoof,(.16,-.02,-.52),(.080,.06,.090))
    stars  = [SPH(f"str{i}",mStar,p,(.025,.008,.025))
              for i,p in enumerate([(-.05,-.30,.35),(.10,-.30,.22),(-.12,-.30,.10)])]
    body   = join_to([torso,belly,lleg,rleg,lfhoof,rfhoof]+stars,"body")

    # ARMS
    la     = SPH("la",mBody,(-.35,0,.12),(.10,.09,.20))
    lhoof  = SPH("lh",mHoof,(-.46,-.01,.00),(.065,.06,.065))
    lArm   = join_to([la,lhoof],"lArm")
    set_origin_to(lArm,(-.23,0,.12))

    ra     = SPH("ra",mBody,(.35,0,.12),(.10,.09,.20))
    rhoof  = SPH("rh",mHoof,(.46,-.01,.00),(.065,.06,.065))
    rArm   = join_to([ra,rhoof],"rArm")
    set_origin_to(rArm,(.23,0,.12))

    # HEAD (with mane, horn, ears)
    head   = SPH("hd",mBody,(0,0,NECK_Z+.27),(.28,.25,.27))
    snout  = SPH("sn",mBelly,(0,-.21,NECK_Z+.22),(.13,.09,.11))
    nose   = SPH("ns",mNose,(0,-.29,NECK_Z+.26),(.034,.018,.028))
    horn   = CONE("hn",mHorn,(0,-.02,NECK_Z+.58),(.040,.040,.15))
    lear   = SPH("le",mEarO,(-.18,-.01,NECK_Z+.52),(.07,.055,.09))
    rear   = SPH("re",mEarO,(.18,-.01,NECK_Z+.52),(.07,.055,.09))
    lear_i = SPH("lei",mEarI,(-.18,-.03,NECK_Z+.52),(.040,.025,.055))
    rear_i = SPH("rei",mEarI,(.18,-.03,NECK_Z+.52),(.040,.025,.055))
    # Mane puffs
    mane_pos = [(-.05,-.02,NECK_Z+.54),(-.10,-.02,NECK_Z+.50),(-.14,-.01,NECK_Z+.44),
                (-.15,0,NECK_Z+.38),(-.14,.01,NECK_Z+.30),(-.11,.01,NECK_Z+.22),
                (.05,-.02,NECK_Z+.54),(.10,-.02,NECK_Z+.50),(.14,-.01,NECK_Z+.44)]
    mane   = [SPH(f"mn{i}",mMane,p,(.050+i%3*.008,.040,.050+i%3*.008)) for i,p in enumerate(mane_pos)]
    bow_l  = SPH("bwl",mBow,(-.09,-.02,NECK_Z+.58),(.060,.038,.045))
    bow_r  = SPH("bwr",mBow,(.09,-.02,NECK_Z+.58),(.060,.038,.045))
    bow_c  = SPH("bwc",mBow,(0,-.02,NECK_Z+.58),(.022,.028,.022))
    lb     = CIRCLE("lb",mBlush,(-.152,-.248,NECK_Z+.26),.055)
    rb     = CIRCLE("rb",mBlush,(.152,-.248,NECK_Z+.26),.055)
    lash_l = SPH("lsl",mLash,(-.096,-.195,NECK_Z+.374),(.044,.008,.012))
    lash_r = SPH("lsr",mLash,(.096,-.195,NECK_Z+.374),(.044,.008,.012))
    st_l   = stitch(mSt,(-.04,-.30,NECK_Z+.21),(0,-.31,NECK_Z+.19))
    st_r   = stitch(mSt,(0,-.31,NECK_Z+.19),(.04,-.30,NECK_Z+.21))
    leye_p = button_eye(-.096,-.20,NECK_Z+.33,0xAA44FF,.044)
    reye_p = button_eye(.096,-.20,NECK_Z+.33,0xAA44FF,.042)
    head_parts = [head,snout,nose,horn,lear,rear,lear_i,rear_i,
                  bow_l,bow_r,bow_c,lb,rb,lash_l,lash_r]+mane+st_l+st_r+leye_p+reye_p
    head_obj = join_to(head_parts,"head")
    set_origin_to(head_obj,(0.0,0.0,NECK_Z))

    export_glb("unicorn")


# ─── MAIN ─────────────────────────────────────────────────────────────────────

for name, fn in [("bear",build_bear),("bunny",build_bunny),("cat",build_cat),
                  ("fox",build_fox),("dragon",build_dragon),("unicorn",build_unicorn)]:
    print(f"\n=== {name} ===")
    try:
        fn()
    except Exception as e:
        import traceback; traceback.print_exc()

print("\n=== ALL DONE ===")
