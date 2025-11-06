import bpy, sys, os, traceback, math

argv = sys.argv
rigged_path = argv[-3]
anim_path = argv[-2]
output_path = argv[-1]

print("=" * 60)
print("🦴 Auto Mapping Mixamo → Rigify v3 (Axis Correction)")
print(f"Rigged Model : {rigged_path}")
print(f"Animation FBX: {anim_path}")
print(f"Output       : {output_path}")
print("=" * 60)

# === Mixamo → Rigify 名称映射 ===
name_map = {
    "mixamorig:Hips": "spine",
    "mixamorig:Spine": "spine.001",
    "mixamorig:Spine1": "spine.002",
    "mixamorig:Spine2": "spine.003",
    "mixamorig:Neck": "spine.004",
    "mixamorig:LeftShoulder": "shoulder.L",
    "mixamorig:RightShoulder": "shoulder.R",
    "mixamorig:LeftArm": "upper_arm.L",
    "mixamorig:LeftForeArm": "forearm.L",
    "mixamorig:LeftHand": "hand.L",
    "mixamorig:RightArm": "upper_arm.R",
    "mixamorig:RightForeArm": "forearm.R",
    "mixamorig:RightHand": "hand.R",
    "mixamorig:LeftUpLeg": "thigh.L",
    "mixamorig:LeftLeg": "shin.L",
    "mixamorig:LeftFoot": "foot.L",
    "mixamorig:LeftToeBase": "toe.L",
    "mixamorig:RightUpLeg": "thigh.R",
    "mixamorig:RightLeg": "shin.R",
    "mixamorig:RightFoot": "foot.R",
    "mixamorig:RightToeBase": "toe.R",
}

def import_fbx(path):
    bpy.ops.import_scene.fbx(filepath=path, use_image_search=False)
    print(f"📦 Imported: {path}")

try:
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

    import_fbx(rigged_path)
    import_fbx(anim_path)

    rigs = [o for o in bpy.context.scene.objects if o.type == 'ARMATURE']
    rig_model, rig_anim = rigs[0], rigs[1]
    print(f"✅ Found rigs: Model={rig_model.name}, Anim={rig_anim.name}")

    # === 获取动画 Action ===
    action = bpy.data.actions[0]
    print(f"🎬 Using animation: {action.name}")

    # === 骨骼映射 ===
    for fcurve in action.fcurves:
        if '"' not in fcurve.data_path:
            continue
        old_name = fcurve.data_path.split('"')[1]
        if old_name in name_map:
            new_name = name_map[old_name]
            fcurve.data_path = fcurve.data_path.replace(old_name, new_name)
    print("🔁 Bone mapping complete ✅")

    rig_model.animation_data_create()
    rig_model.animation_data.action = action

    # === 删除动画骨架 ===
    bpy.data.objects.remove(rig_anim, do_unlink=True)

    # === ⚙️ 旋转校正（Mixamo +Z → Blender +Y）===
    bpy.ops.object.mode_set(mode='OBJECT')
    rig_model.rotation_euler = (math.radians(-90), 0, 0)
    rig_model.location = (0, 0, 0)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    print("🧭 Applied global rotation fix (-90° X axis)")

    # === 导出结果 ===
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    bpy.ops.export_scene.fbx(
        filepath=output_path,
        use_selection=False,
        add_leaf_bones=False,
        bake_space_transform=True,
        apply_scale_options='FBX_SCALE_UNITS',
        axis_forward='-Z',
        axis_up='Y'
    )
    print(f"🎯 Exported corrected animation → {output_path}")

except Exception:
    traceback.print_exc()
finally:
    print("✅ Done.")
    print("=" * 60)
