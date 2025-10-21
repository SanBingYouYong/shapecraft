import bpy
import sys
import os
import json

def get_args():
    argv = sys.argv
    if "--" in argv:
        idx = argv.index("--")
        args = argv[idx + 1:]
        if len(args) >= 2:
            return args[0], args[1]
    raise ValueError("Usage: blender --background --python count_faces.py -- /abs/path/to/model.obj /abs/path/to/output.json")

def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()

def import_obj(filepath):
    if not os.path.isfile(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")
    bpy.ops.wm.obj_import(filepath=filepath)


def count_faces():
    total_faces = 0
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH':
            total_faces += len(obj.data.polygons)
    return total_faces

def write_json(output_path, n_faces):
    data = {"n_faces": n_faces}
    with open(output_path, 'w') as f:
        json.dump(data, f)

def main():
    obj_path, json_path = get_args()
    clear_scene()
    import_obj(obj_path)
    n_faces = count_faces()
    write_json(json_path, n_faces)
    print(f"Wrote face count ({n_faces}) to {json_path}")

if __name__ == "__main__":
    main()
