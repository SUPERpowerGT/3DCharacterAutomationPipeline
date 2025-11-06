import bpy, sys, os, math, traceback

argv = sys.argv
input_path = argv[-2]
output_path = argv[-1]

RAD90 = math.pi / 2

print("=" * 60)
print("🚀 Final: Clean + Decimate + Align + Normalize + Export for Mixamo")
print(f"Input : {input_path}")
print(f"Output: {output_path}")
print("=" * 60)

def world_bbox(obj):
    mw = obj.matrix_world
    vs = [mw @ v.co for v in obj.data.vertices]
    xs = [v.x for v in vs]; ys = [v.y for v in vs]; zs = [v.z for v in vs]
    return (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs))

try:
    # === 1️⃣ 清场 & 导入 ===
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    ext = os.path.splitext(input_path)[-1].lower()
    if ext == ".obj":
        bpy.ops.import_scene.obj(filepath=input_path)
    elif ext in [".glb", ".gltf"]:
        bpy.ops.import_scene.gltf(filepath=input_path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=input_path, use_image_search=False)
    else:
        raise ValueError("❌ Unsupported format")

    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        raise RuntimeError("❌ No mesh found!")

    # === 2️⃣ 合并 Mesh ===
    if len(meshes) > 1:
        print(f"🔗 Found {len(meshes)} meshes, merging ...")
        bpy.ops.object.select_all(action='DESELECT')
        for m in meshes:
            m.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.join()
        obj = meshes[0]
    else:
        obj = meshes[0]

    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    # === 3️⃣ 删除骨骼、ShapeKey、动作、蒙皮 ===
    print("🦴 Cleaning skeleton / shape keys / animations ...")
    for o in list(bpy.context.scene.objects):
        if o.type == 'ARMATURE':
            bpy.data.objects.remove(o, do_unlink=True)
    obj.vertex_groups.clear()
    if obj.data.shape_keys:
        obj.shape_key_clear()
    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act, do_unlink=True)
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_remove(modifier=mod.name)
    print("✅ Cleared armatures, vertex groups, shape keys, actions.")

    # === 4️⃣ Mesh 清理（去重 / 法线 / 三角化）===
    print("🔧 Cleaning mesh geometry ...")
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=0.001)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.mesh.delete_loose()
    bpy.ops.mesh.quads_convert_to_tris()  # 三角化
    bpy.ops.object.mode_set(mode='OBJECT')
    print("✅ Geometry cleaned and triangulated.")

    # === 5️⃣ 自动检测方向（躺着则旋转） ===
    dims = obj.dimensions
    max_axis = max(dims.x, dims.y, dims.z)
    vertical_ratio = dims.z / max_axis
    if vertical_ratio < 0.7:
        print("↻ Model not upright, rotating to stand...")
        if dims.z < dims.y and dims.y >= dims.x:
            obj.rotation_euler[0] += RAD90
        elif dims.z < dims.x and dims.x >= dims.y:
            obj.rotation_euler[1] -= RAD90
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    else:
        print("✅ Model already upright.")

    # === 6️⃣ 朝向标准化 ===
    obj.rotation_euler[2] = 0.0
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

    # === 7️⃣ 地面对齐 + 原点重设 ===
    (xmin, xmax), (ymin, ymax), (zmin, zmax) = world_bbox(obj)
    obj.location.z -= zmin
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
    cx = (xmin + xmax) / 2
    cy = (ymin + ymax) / 2
    bpy.context.scene.cursor.location = (cx, cy, 0.0)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    print(f"✅ Grounded: foot Z=0, origin=({cx:.3f}, {cy:.3f}, 0)")

    # === 8️⃣ 智能减面优化（目标约 50k 面）===
    print("⚙️ Adaptive Decimation ...")

    current_faces = len(obj.data.polygons)
    target_faces = 50000
    if current_faces > target_faces:
        dec_ratio = target_faces / current_faces
        print(f"🔹 Current faces: {current_faces:,} → target {target_faces:,} ({dec_ratio:.3f} ratio)")
        dec = obj.modifiers.new(name='AutoDecimate', type='DECIMATE')
        dec.ratio = dec_ratio
        bpy.ops.object.modifier_apply(modifier=dec.name)
    else:
        print(f"✅ Faces already under target ({current_faces:,}), skip decimation.")

    print(f"🎯 Result faces: {len(obj.data.polygons):,}")

    # === 9.9️⃣ 彻底清理骨骼元数据（通过 .glb 中转，无需 OBJ 插件）===
    print("🧼 Export as .glb and re-import to strip hidden rig data ...")
    tmp_dir = os.path.join(os.path.dirname(output_path), "_tmp_clean")
    os.makedirs(tmp_dir, exist_ok=True)

    tmp_glb = os.path.join(tmp_dir, "mesh_clean.glb")

    # 导出为 GLB（GLTF 2.0 格式，不会保存骨骼、动画）
    bpy.ops.export_scene.gltf(
        filepath=tmp_glb,
        export_format='GLB',
        use_selection=True,
        export_yup=True
    )

    # 清空场景
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

    # 重新导入刚导出的 GLB
    bpy.ops.import_scene.gltf(filepath=tmp_glb)

    clean_objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not clean_objs:
        raise RuntimeError("❌ Re-imported GLB not found.")
    obj = clean_objs[0]
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    print("✅ Re-imported clean mesh (no rig metadata, via GLB).")

    # === 🔟 导出 FBX ===
    print("💾 Exporting Mixamo-ready FBX ...")
    bpy.ops.export_scene.fbx(
        filepath=output_path,
        object_types={'MESH'},
        use_selection=True,
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_UNITS',
        use_mesh_modifiers=True,
        mesh_smooth_type='OFF',
        add_leaf_bones=False,
        bake_anim=False,
        axis_forward='-Z',
        axis_up='Y',
        bake_space_transform=True,
    )
    print(f"✅ Export success: {output_path} ({os.path.getsize(output_path)/(1024*1024):.2f} MB)")

except Exception:
    traceback.print_exc()
finally:
    print("🧭 Done.")
    print("=" * 60)
