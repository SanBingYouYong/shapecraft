import bpy
import os
import sys
import json
from mathutils import Matrix, Vector

def normalize_objects_by_name(object_names, bbox_object_name, uniform_scale=True):
    """
    将指定名称的物体适配到目标包围盒范围内
    :param object_names: 要处理的物体名称列表
    :param bbox_object_name: 包围盒物体名称
    :param uniform_scale: 是否等比例缩放 (默认True)
    """
    def get_world_vertices(obj):
        """获取应用修改器后的世界坐标顶点"""
        depsgraph = bpy.context.evaluated_depsgraph_get()
        evaluated_obj = obj.evaluated_get(depsgraph)
        mesh = evaluated_obj.to_mesh()
        vertices = [evaluated_obj.matrix_world @ vert.co for vert in mesh.vertices]
        evaluated_obj.to_mesh_clear()
        return vertices

    # === 验证输入参数 ===
    if not object_names:
        print(f"No active object\n^^^\nNo object for fitting to bbox, check if corresponding node method actually produce anything for bbox {bbox_object_name}", file=sys.stderr)
        sys.exit(1)
    
    # === 获取并验证包围盒物体 ===
    bbox_obj = bpy.data.objects.get(bbox_object_name)
    if not bbox_obj:
        print(f"BBox Object Not Found\n^^^\nCannot locate the bbox object {bbox_object_name}", file=sys.stderr)
        sys.exit(1)
    if bbox_obj.type != 'MESH':
        print(f"BBox Object Type Error\n^^^\nThe bbox object {bbox_object_name} is not a mesh type, please convert it to mesh in corresponding methods", file=sys.stderr)
        sys.exit(1)
    
    # === 获取目标包围盒参数 ===
    bbox_verts = get_world_vertices(bbox_obj)
    if not bbox_verts:
        print(f"BBox Object No Vertices\n^^^\nThe bbox object {bbox_object_name} has no vertices, please check the bbox method", file=sys.stderr)
        sys.exit(1)
    
    target_min = Vector((
        min(v.x for v in bbox_verts),
        min(v.y for v in bbox_verts),
        min(v.z for v in bbox_verts)
    ))
    target_max = Vector((
        max(v.x for v in bbox_verts),
        max(v.y for v in bbox_verts),
        max(v.z for v in bbox_verts)
    ))
    target_center = (target_min + target_max) / 2
    target_size = target_max - target_min

    # === 转换名称到物体引用 ===
    valid_objects = []
    for obj_name in object_names:
        obj = bpy.data.objects.get(obj_name)
        if not obj:
            print(f"Object Not Found\n^^^\nCannot locate the object {obj_name}", file=sys.stderr)
            sys.exit(1)
        if obj.type != 'MESH':
            print(f"Object Type Error\n^^^\nThe object {obj_name} is not a mesh type, please convert it to mesh in corresponding methods", file=sys.stderr)
            sys.exit(1)
        valid_objects.append(obj)

    # === 收集源物体顶点数据 ===
    src_verts = []
    for obj in valid_objects:
        try:
            src_verts.extend(get_world_vertices(obj))
        except Exception as e:
            print(f"Object Vertex Data Error\n^^^\nFailed to get vertex data for object {obj.name}: {str(e)}", file=sys.stderr)
            sys.exit(1)

    if not src_verts:
        print(f"Source Object No Vertices\n^^^\nAll target objects have no valid vertex data", file=sys.stderr)
        sys.exit(1)

    # === 计算原始包围盒 ===
    src_min = Vector((
        min(v.x for v in src_verts),
        min(v.y for v in src_verts),
        min(v.z for v in src_verts)
    ))
    src_max = Vector((
        max(v.x for v in src_verts),
        max(v.y for v in src_verts),
        max(v.z for v in src_verts)
    ))
    src_center = (src_min + src_max) / 2
    src_size = src_max - src_min

    # === 构建缩放矩阵 ===
    if uniform_scale:
        max_src_dim = max(src_size.x, src_size.y, src_size.z)
        if max_src_dim == 0:
            scale_factor = 1.0
        else:
            max_target_dim = max(target_size.x, target_size.y, target_size.z)
            scale_factor = max_target_dim / max_src_dim
        scaling = Matrix.Scale(scale_factor, 4)
    else:
        scale_factors = []
        for axis in [0, 1, 2]:  # x,y,z
            src_dim = src_size[axis]
            target_dim = target_size[axis]
            if src_dim == 0:
                scale_factors.append(1.0)
            else:
                scale_factors.append(target_dim / src_dim)
        scaling = Matrix.Diagonal(scale_factors).to_4x4()

    # === 构建变换矩阵 ===
    transform = (
        Matrix.Translation(target_center) @
        scaling @
        Matrix.Translation(-src_center)
    )
    
    # === 应用变换 ===
    for obj in valid_objects:
        try:
            obj.matrix_world = transform @ obj.matrix_world
        except Exception as e:
            print(f"Transform Application Error\n^^^\nFailed to apply transformation to object {obj.name}: {str(e)}", file=sys.stderr)
            sys.exit(1)


# remove default scene objects
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

argv = sys.argv
argv = argv[argv.index("--") + 1:]  # get all args after "--"

try:
    node_objects = argv[0]  # node_name: abs obj path
    bbox_obj_path = argv[1]  # abs bbox obj path
    obj_export_path = argv[2]  # abs final obj export path
except IndexError:
    raise Exception("Please provide the node_objects, bbox_obj_path and obj_export_path arguments.")

try:
    node_objects = node_objects[1:-1]  # remove the first and last single quotes
    node_objects = json.loads(node_objects)
except json.JSONDecodeError:
    raise ValueError("node_objects should be a valid JSON string.")
except Exception as e:
    raise Exception(f"Error parsing node_objects: {e}")

# bbox objects are in the same obj file (multi-cubes)
bpy.ops.wm.obj_import(filepath=bbox_obj_path)

for node_name, obj_abs_path in node_objects.items():
    # import node_obj
    bpy.ops.wm.obj_import(filepath=node_objects[node_name])
    # record selected objects (after the import)
    obj_names = [obj.name for obj in bpy.context.selected_objects]
    bbox_name = node_name + "_bbox"
    normalize_objects_by_name(obj_names, bbox_name, uniform_scale=False)  # not uniform scale to avoid overflowing bbox
    # remove corresponding bbox object
    bpy.data.objects.remove(bpy.data.objects[bbox_name])

# make sure all _bbox objects are removed
any_bbox_names = [name for name in bpy.data.objects.keys() if "_bbox" in name]
if any_bbox_names != []:
    print(f"Warning: {any_bbox_names} are not removed. Please check the bbox names' correspondence with DAG Nodes. Manually removing")
    for name in any_bbox_names:
        bpy.data.objects.remove(bpy.data.objects[name])

bpy.ops.wm.obj_export(filepath=obj_export_path, export_materials=False)
# for render, re-use import_and_render_job.py
