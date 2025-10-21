import bpy
import os
import sys

argv = sys.argv
argv = argv[argv.index("--") + 1:]  # get all args after "--"

try:
    import_ply_path = argv[0]
    export_obj_path = argv[1]
except IndexError:
    print("Error: Not enough arguments provided. Expected at least 2 arguments: import_ply_path and export_obj_path.", file=sys.stderr)
    sys.exit(1)  # this exits blender it seems

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Import the object
bpy.ops.wm.ply_import(filepath=import_ply_path)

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


norm_and_move()

# Export the object
bpy.ops.wm.obj_export(filepath=export_obj_path, export_materials=False)  # we don't need the mtl file for now



