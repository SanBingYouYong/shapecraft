import bpy

'''
For bbox generation.
'''

def cube_bounding_box(name="node_name_bbox", position=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1)):
    """
    Create a cube in Blender.
    Suffix node name with _bbox to avoid name conflicts.

    Args:
        name (str): Name of the node/component
        position (tuple): (x, y, z) position coordinates
        rotation (tuple): (x, y, z) rotation in radians
        scale (tuple): (x, y, z) scale factors

    Returns:
        bpy.types.Object: The created cube object
    """
    # Create cube
    bpy.ops.mesh.primitive_cube_add(size=1, location=position)
    cube = bpy.context.active_object

    # Apply rotation, scale, and name
    cube.rotation_euler = rotation
    cube.scale = scale
    cube.name = name

    return cube
