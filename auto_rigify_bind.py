import bpy, sys, os, math, traceback, addon_utils
import mathutils

argv = sys.argv
input_path = argv[-2]
output_path = argv[-1]

print("=" * 60)
print("🧍 Auto Rigify Simplified v4.0 — Clean Face + Fingers + Align Arms & Head")
print(f"Input : {input_path}")
print(f"Output: {output_path}")
print("=" * 60)

# ---------- 工具 ----------
def import_any(path):
    ext = os.path.splitext(path)[-1].lower()
    if ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path, use_image_search=False)
    elif ext in [".glb", ".gltf"]:
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".obj":
        bpy.ops.import_scene.obj(filepath=path)
    else:
        raise ValueError(f"❌ Unsupported format: {ext}")

def get_world_bbox(obj):
    mw = obj.matrix_world
    vs = [mw @ v.co for v in obj.data.vertices]
    xs = [v.x for v in vs]; ys = [v.y for v in vs]; zs = [v.z for v in vs]
    return (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs))

def clean_mesh(obj):
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=0.0005)
    bpy.ops.mesh.delete_loose()
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    print("🧹 Mesh cleaned & normalized.")

def try_auto_bind(obj, arm, mode):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type=mode)
    print(f"🦴 Bound using {mode} mode.")

# ---------- 主流程 ----------
try:
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

    # === 导入模型 ===
    import_any(input_path)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        raise RuntimeError("❌ No mesh found!")

    if len(meshes) > 1:
        bpy.ops.object.select_all(action='DESELECT')
        for m in meshes: m.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.join()

    obj = meshes[0]
    obj.name = "CharacterMesh"
    clean_mesh(obj)

    (xmin, xmax), (ymin, ymax), (zmin, zmax) = get_world_bbox(obj)
    mid_x, mid_y = (xmin + xmax)/2, (ymin + ymax)/2
    height = zmax - zmin
    print(f"📏 Model height = {height:.2f} m")

    # === 计算关键高度 ===
    verts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    head_z = zmax
    left_candidates = [v for v in verts if v.x > (xmax - 0.05 * (xmax - xmin))]
    right_candidates = [v for v in verts if v.x < (xmin + 0.05 * (xmax - xmin))]
    left_shoulder_z = max(v.z for v in left_candidates) if left_candidates else zmax * 0.9
    right_shoulder_z = max(v.z for v in right_candidates) if right_candidates else zmax * 0.9
    avg_shoulder_z = (left_shoulder_z + right_shoulder_z) / 2
    print(f"🧠 Shoulder height: {avg_shoulder_z:.3f}, Head top: {head_z:.3f}")

    # === Rigify 骨架 ===
    addon_utils.enable("rigify", default_set=True, persistent=True)
    bpy.ops.object.armature_human_metarig_add()
    arm = bpy.context.active_object
    arm.name = "AutoRig"

    rig_height = 1.8
    scale_factor = height / rig_height
    arm.scale = (scale_factor, scale_factor, scale_factor)
    arm.location = (mid_x, mid_y, zmin)
    bpy.ops.object.transform_apply(location=True, scale=True)

    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones

    # === 手臂水平调整 ===
    for side in (".L", ".R"):
        shoulder = eb.get(f"shoulder{side}")
        upper = eb.get(f"upper_arm{side}")
        fore = eb.get(f"forearm{side}")
        hand = eb.get(f"hand{side}")

        if shoulder:
            shoulder.head.z = avg_shoulder_z
            shoulder.tail.z = avg_shoulder_z

        bones = [b for b in (upper, fore, hand) if b]
        for i, b in enumerate(bones):
            b.head.z = avg_shoulder_z
            b.tail.z = avg_shoulder_z
            if i > 0:
                b.head = bones[i-1].tail.copy()

    # === 头部骨骼对齐模型头顶 ===
    head = eb.get("head")
    neck = eb.get("neck")
    if head:
        head.tail.z = head_z
        if neck:
            head.head.z = neck.tail.z
        print(f"🤖 Head bone aligned to z={head_z:.3f}")

    # === 删除手指和面部骨骼 ===
    delete_patterns = ("palm.", "thumb.", "f_index.", "f_middle.", "f_ring.", "f_pinky.")
    to_delete = [b for b in eb if any(p in b.name for p in delete_patterns)]
    for b in to_delete:
        eb.remove(b)
    print(f"🖐️ Removed {len(to_delete)} finger/palm bones.")

    face_root = eb.get("face")
    if face_root:
        def delete_children_recursive(bone):
            for child in list(bone.children):
                delete_children_recursive(child)
                eb.remove(child)
        delete_children_recursive(face_root)
        eb.remove(face_root)
        print("🗑️ Removed full face bone hierarchy.")

    bpy.ops.object.mode_set(mode='OBJECT')

    # === 自动绑定 ===
    try:
        try_auto_bind(obj, arm, "ARMATURE_AUTO")
    except Exception as e:
        print(f"⚠️ Auto bind failed: {e}")
        try_auto_bind(obj, arm, "ARMATURE_ENVELOPE")

    # === 导出 FBX ===
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(
        filepath=output_path,
        use_selection=True,
        add_leaf_bones=False,
        bake_space_transform=True,
        apply_scale_options='FBX_SCALE_UNITS',
        axis_forward='-Z',
        axis_up='Y'
    )
    print(f"🎉 Export success: {output_path}")

except Exception:
    traceback.print_exc()
finally:
    print("🧭 Done.")
    print("=" * 60)
