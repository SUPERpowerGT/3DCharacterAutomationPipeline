import os, time, subprocess

UPLOAD_DIR = "./uploads"
OUTPUT_DIR = "./outputs"
PROCESSED = set()

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

def process_file(filepath):
    filename = os.path.basename(filepath)
    name, ext = os.path.splitext(filename)
    output_path = os.path.join(OUTPUT_DIR, f"{name}_ready.fbx")

    print(f"New file detected: {filename}")
    cmd = [
        "blender", "-b",
        "-P", "prepare_for_mixamo.py", "--",
        filepath, output_path
    ]
    print(f"▶️ Running Blender: {cmd}")
    subprocess.run(cmd)
    print(f"✅ Done: {output_path}\n")

while True:
    for file in os.listdir(UPLOAD_DIR):
        if file not in PROCESSED and file.endswith((".obj", ".fbx", ".glb")):
            full_path = os.path.join(UPLOAD_DIR, file)
            process_file(full_path)
            PROCESSED.add(file)
    time.sleep(5)
