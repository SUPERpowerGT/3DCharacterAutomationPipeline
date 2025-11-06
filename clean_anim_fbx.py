import bpy, sys, os, traceback

argv = sys.argv
input_path = argv[-2]
output_path = argv[-1]

print("=" * 60)
print("🧹 Clean Mixamo Animation FBX")
print(f"Input : {input_path}")
print(f"Output: {output_path}")
print("=" * 60)

try:
    # 1️⃣ 清空场景
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

    # 2️⃣ 导入 Mixamo FBX
    bpy.ops.import_scene.fbx(filepath=input_path)
    print("✅ Imported Mixamo FBX")

    # 3️⃣ 删除所有 Mesh 对象，只保留 Armature
    for obj in list(bpy.data.objects):
        if obj.type != "ARMATURE":
            bpy.data.objects.remove(obj, do_unlink=True)
    print("🧠 Removed all mesh objects, kept only armature.")

    # 4️⃣ 规范动作命名
    for action in bpy.data.actions:
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        action.name = f"{base_name}_Action"
    print(f"🏷️ Action renamed to {action.name if bpy.data.actions else 'N/A'}")

    # 5️⃣ 导出干净动画
    bpy.ops.export_scene.fbx(
        filepath=output_path,
        use_selection=False,
        add_leaf_bones=False,
        bake_space_transform=True,
        apply_scale_options='FBX_SCALE_UNITS',
        axis_forward='-Z',
        axis_up='Y'
    )
    print(f"🎉 Exported cleaned animation → {output_path}")

except Exception:
    traceback.print_exc()
finally:
    print("🧭 Done.")
    print("=" * 60)
