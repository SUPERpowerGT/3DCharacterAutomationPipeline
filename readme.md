# 🧩 3D Character Automation Pipeline

This repository implements a fully automated pipeline for generating rigged and animated 3D characters from a single image.

## Workflow
1. Image → 3D Model (via Hunyuan3D)
2. Model Optimization (`prepare_for_mixamo.py`)
3. Auto Rigging (`auto_rigify_bind.py`)
4. Animation Retargeting (`apply_anim_to_rigged.py`)
5. Web Export (`.glb`)

## Usage
```bash
blender -b -P prepare_for_mixamo.py -- input.fbx output_optimized.fbx
blender -b -P auto_rigify_bind.py -- input_optimized.fbx output_rigged.fbx
blender -b -P apply_anim_to_rigged.py -- rigged.fbx anim.fbx output_animated.fbx
