import bpy
import os
import sys

argv = sys.argv
argv = argv[argv.index("--") + 1:]  # get all args after "--"

try:
    import_obj_path = argv[0]
    img_paths = argv[1:]  # list of image paths for each view
except IndexError:
    print("Error: Not enough arguments provided. Expected at least 2 arguments: import_obj_path and img_paths.", file=sys.stderr)
    sys.exit(1)  # this exits blender it seems

# MULTI_RENDER_VIEWS = ["FrontRightTop", "FRONT", "BACK", "LEFT", "RIGHT", "TOP", "BOTTOM"]
# MULTI_RENDER_VIEWS = ["FrontRightTop"]
MULTI_RENDER_VIEWS = ["FrontRightTop", "FrontLeftTop", "BackTop"]

if len(img_paths) != len(MULTI_RENDER_VIEWS):
    print(f"Error: Number of image paths ({len(img_paths)}) does not match the number of views ({len(MULTI_RENDER_VIEWS)}).", file=sys.stderr)
    sys.exit(1)

# Import the object
bpy.ops.wm.obj_import(filepath=import_obj_path)

# Enable auto smooth using shade_auto_smooth operator
bpy.ops.object.shade_flat()

# Render for each view
for view_name, render_img_path in zip(MULTI_RENDER_VIEWS, img_paths):
    # Set the active camera to the one matching the view name
    if view_name in bpy.data.objects:
        bpy.context.scene.camera = bpy.data.objects[view_name]
    else:
        print(f"Error: Camera '{view_name}' not found in the scene.", sys.stderr)
        sys.exit(1)

    # Set the render output path
    bpy.context.scene.render.filepath = render_img_path

    # Render the image
    bpy.ops.render.render(write_still=True)