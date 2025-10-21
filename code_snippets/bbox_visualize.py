import bpy
import os
import sys
import json


color_json = """
{
    "blue": [
        0.011764705882352941,
        0.2627450980392157,
        0.8745098039215686
    ],
    "green": [
        0.08235294117647059,
        0.6901960784313725,
        0.10196078431372549
    ],
    "red": [
        0.8980392156862745,
        0.0,
        0.0
    ],
    "purple": [
        0.49411764705882355,
        0.11764705882352941,
        0.611764705882353
    ],
    "yellow": [
        1.0,
        1.0,
        0.0784313725490196
    ],
    "pink": [
        1.0,
        0.5058823529411764,
        0.7529411764705882
    ],
    "brown": [
        0.396078431372549,
        0.21568627450980393,
        0.0
    ],
    "orange": [
        0.9764705882352941,
        0.45098039215686275,
        0.023529411764705882
    ],
    "grey": [
        0.5725490196078431,
        0.5843137254901961,
        0.5686274509803921
    ],
    "cyan": [
        0.0,
        1.0,
        1.0
    ],
    "magenta": [
        0.7607843137254902,
        0.0,
        0.47058823529411764
    ],
    "lime": [
        0.6666666666666666,
        1.0,
        0.19607843137254902
    ],
    "teal": [
        0.00784313725490196,
        0.5764705882352941,
        0.5254901960784314
    ],
    "navy blue": [
        0.0,
        0.06666666666666667,
        0.27450980392156865
    ],
    "coral": [
        0.9882352941176471,
        0.35294117647058826,
        0.3137254901960784
    ],
    "golden": [
        0.9607843137254902,
        0.7490196078431373,
        0.011764705882352941
    ],
    "lavender": [
        0.7803921568627451,
        0.6235294117647059,
        0.9372549019607843
    ],
    "olive": [
        0.43137254901960786,
        0.4588235294117647,
        0.054901960784313725
    ],
    "peach": [
        1.0,
        0.6901960784313725,
        0.48627450980392156
    ],
    "indigo": [
        0.2196078431372549,
        0.00784313725490196,
        0.5098039215686274
    ]
}
"""

colors = list(json.loads(color_json).values())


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


objects_to_process = [
    obj for obj in bpy.context.scene.objects
        if obj.name.endswith("_bbox")
]

for i, obj in enumerate(objects_to_process):
    color = colors[i % len(colors)]
    vis_bbox(obj_name=obj.name, color=color)

