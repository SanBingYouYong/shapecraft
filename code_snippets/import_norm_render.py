import bpy
import os
import sys

from mathutils import Matrix, Vector
def norm_and_move():
    def get_world_vertices(obj):
        # 获取应用了修改器后的顶点世界坐标
        depsgraph = bpy.context.evaluated_depsgraph_get()
        evaluated_obj = obj.evaluated_get(depsgraph)
        mesh = evaluated_obj.to_mesh()
        matrix_world = evaluated_obj.matrix_world
        vertices = [matrix_world @ vert.co for vert in mesh.vertices]
        evaluated_obj.to_mesh_clear()
        return vertices

    # 获取选中的网格物体  # TODO: convert llm output to mesh if not
    selected_objects = [obj for obj in bpy.context.selected_objects if obj.type == 'MESH']

    if not selected_objects:
        print("Cannot locate the object\n^^^\nNo objects selected after executing your code. Please mark your object as selected.", file=sys.stderr)
        sys.exit(1)

    # 收集所有顶点的世界坐标
    world_verts = []
    for obj in selected_objects:
        world_verts.extend(get_world_vertices(obj))

    if not world_verts:
        print(f"Problematic object\n^^^\nNo vertices found in selected objects. Might be caused by a wrong boolean operation. ", file=sys.stderr)
        sys.exit(1)

    # 计算包围盒的边界
    min_co = Vector((
        min(v.x for v in world_verts),
        min(v.y for v in world_verts),
        min(v.z for v in world_verts)
    ))
    max_co = Vector((
        max(v.x for v in world_verts),
        max(v.y for v in world_verts),
        max(v.z for v in world_verts)
    ))

    # 计算中心点和尺寸
    center = (min_co + max_co) / 2
    size = max_co - min_co
    max_size = max(size)

    # 计算缩放因子
    scale_factor = 1.0 / max_size if max_size != 0 else 1.0

    # 创建变换矩阵
    translation = Matrix.Translation(-center)
    scaling = Matrix.Scale(scale_factor, 4)

    # 对每个物体应用变换
    for obj in selected_objects:
        obj.matrix_world = scaling @ translation @ obj.matrix_world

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

# deselect all
bpy.ops.object.select_all(action='DESELECT')

# Import the object
bpy.ops.wm.obj_import(filepath=import_obj_path)

# norm
norm_and_move()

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