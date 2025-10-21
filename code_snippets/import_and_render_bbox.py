import bpy
import os
import sys
import json

def vis_bbox(obj_name: str|None=None, color: tuple=(1, 0, 0)):
    """
    Duplicates an object, applies materials, and adds a wireframe modifier.
    
    Parameters:
    obj_name (str|None): Name of the object to duplicate. If None, uses the active object.
    color (tuple): RGB color for the materials (values between 0 and 1).
    """
    # Get the original object
    if obj_name:
        obj = bpy.data.objects.get(obj_name)
    else:
        obj = bpy.context.active_object
    if not obj:
        print(f"Object '{obj_name}' not found.")
        return
    
    # Duplicate the object
    obj_copy = obj.copy()
    obj_copy.data = obj.data.copy()
    obj_copy.name = obj.name + "_wireframe"
    bpy.context.collection.objects.link(obj_copy)
    
    # Create a material for the original object
    mat_orig = bpy.data.materials.new(name="Original_Material")
    mat_orig.use_nodes = True
    bsdf = mat_orig.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        # Set base color to the provided color with alpha 1
        bsdf.inputs[0].default_value = (*color, 1)  # RGB with 1 alpha
        # Set alpha separately
        bsdf.inputs[4].default_value = 0.3  # Alpha input
    
    # Assign the material to the original object
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat_orig)
    else:
        obj.data.materials[0] = mat_orig
    
    # Create a material for the copied object
    mat_copy = bpy.data.materials.new(name="Wireframe_Material")
    mat_copy.use_nodes = True
    bsdf_copy = mat_copy.node_tree.nodes.get("Principled BSDF")
    if bsdf_copy:
        # Set base color to the provided color with alpha 1
        bsdf_copy.inputs[0].default_value = (*color, 1)  # Fully opaque RGB
        # Set alpha separately (fully opaque)
        bsdf_copy.inputs[18].default_value = 1  # Alpha input for full opacity
    
    # Assign the material to the copied object
    if len(obj_copy.data.materials) == 0:
        obj_copy.data.materials.append(mat_copy)
    else:
        obj_copy.data.materials[0] = mat_copy
    
    # Add a wireframe modifier to the copied object
    wire_mod = obj_copy.modifiers.new(name="Wireframe", type='WIREFRAME')
    wire_mod.thickness = 0.02
    
    # print(f"Duplicated '{obj_name}' as '{obj_copy.name}' and applied materials & wireframe modifier.")

argv = sys.argv
argv = argv[argv.index("--") + 1:]  # get all args after "--"

try:
    import_obj_path = argv[0]
    render_img_paths = argv[1:-1]  # list of render paths for each view, excluding the last argument
    colours = argv[-1]  # json str
except IndexError:
    print("Error: Not enough arguments provided. Expected import path, render paths, and colours.", file=sys.stderr)
    sys.exit(1)

try:
    colours = json.loads(colours)
except json.JSONDecodeError:
    print("Error: Failed to parse colours JSON string.", file=sys.stderr)
    sys.exit(1)

bpy.ops.wm.obj_import(filepath=import_obj_path)  # let it crash for now

# get imported object names by excluding Empty and Camera
imported_objects = [
    obj for obj in bpy.context.selected_objects if obj.type not in {'EMPTY', 'CAMERA'}
]
for obj in imported_objects:
    # Apply the vis_bbox function to each imported object
    colour = colours.get(obj.name[:-5], None)  # remove the _bbox suffix
    if not colour:
        print(f"Warning: No colour found for object '{obj.name}'. Using default red.", file=sys.stdout)
        colour = (1, 0, 0)
    else:
        colour = tuple(colour["rgb"])
    vis_bbox(obj_name=obj.name, color=colour)

# Render from multiple views
# MULTI_RENDER_VIEWS = ["FrontRightTop", "FRONT", "BACK", "LEFT", "RIGHT", "TOP", "BOTTOM"]
# MULTI_RENDER_VIEWS = ["FrontRightTop"]
MULTI_RENDER_VIEWS = ["FrontRightTop", "FrontLeftTop", "BackTop"]
if len(render_img_paths) != len(MULTI_RENDER_VIEWS):
    print("Error: Number of render paths does not match the number of views.", file=sys.stderr)
    sys.exit(1)

for view, render_path in zip(MULTI_RENDER_VIEWS, render_img_paths):
    # Set the active camera to the one corresponding to the view
    camera = bpy.data.objects.get(view)
    if not camera:
        print(f"Error: Camera '{view}' not found.", file=sys.stderr)
        sys.exit(1)
    bpy.context.scene.camera = camera

    # Set the render output path
    bpy.context.scene.render.filepath = render_path

    # Render and save the image
    bpy.ops.render.render(write_still=True)