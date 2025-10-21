import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector

def get_world_aabb(obj):
    """获取物体在世界空间中的轴对齐包围盒（AABB）"""
    matrix = obj.matrix_world
    world_coords = [matrix @ Vector(v) for v in obj.bound_box]
    min_co = Vector((min(v.x for v in world_coords), 
                    min(v.y for v in world_coords), 
                    min(v.z for v in world_coords)))
    max_co = Vector((max(v.x for v in world_coords), 
                    max(v.y for v in world_coords), 
                    max(v.z for v in world_coords)))
    return (min_co, max_co)

def aabb_intersect(aabb1, aabb2, threshold=0.001):
    """改进版AABB相交检测，包含表面接触容差"""
    (min1, max1), (min2, max2) = aabb1, aabb2
    
    # 扩展包围盒范围（各方向增加threshold）
    expanded_min1 = Vector((min1.x - threshold, min1.y - threshold, min1.z - threshold))
    expanded_max1 = Vector((max1.x + threshold, max1.y + threshold, max1.z + threshold))
    expanded_min2 = Vector((min2.x - threshold, min2.y - threshold, min2.z - threshold))
    expanded_max2 = Vector((max2.x + threshold, max2.y + threshold, max2.z + threshold))

    # 判断扩展后的包围盒是否相交
    return (
        expanded_max1.x >= expanded_min2.x and
        expanded_min1.x <= expanded_max2.x and
        expanded_max1.y >= expanded_min2.y and
        expanded_min1.y <= expanded_max2.y and
        expanded_max1.z >= expanded_min2.z and
        expanded_min1.z <= expanded_max2.z
    )

def are_objects_connected(obj1, obj2, threshold=0.001):
    """精确检测两个物体是否接触或距离小于阈值"""
    if obj1.type != 'MESH' or obj2.type != 'MESH':
        return False
    
    # 快速AABB检测
    if not aabb_intersect(get_world_aabb(obj1), get_world_aabb(obj2), threshold):
        return False
    
    # BVH精确检测
    depsgraph = bpy.context.evaluated_depsgraph_get()
    try:
        bvh1 = BVHTree.FromObject(obj1, depsgraph)
        bvh2 = BVHTree.FromObject(obj2, depsgraph)
    except:
        return False

    # 1. 检测直接接触
    if bvh1.overlap(bvh2):
        return True

    # 2. 检测顶点到表面的最近距离
    def check_vertices(obj, target_bvh):
        matrix = obj.matrix_world
        for v in obj.data.vertices:
            world_co = matrix @ v.co
            _, _, _, distance = target_bvh.find_nearest(world_co)
            if distance < threshold:
                return True
        return False

    # 双向检测：A的顶点到B的表面，B的顶点到A的表面
    return check_vertices(obj1, bvh2) or check_vertices(obj2, bvh1)

class UnionFind:
    """并查集数据结构用于检测连通性"""
    def __init__(self, elements):
        self.parent = {e: e for e in elements}
    
    def find(self, element):
        if self.parent[element] != element:
            self.parent[element] = self.find(self.parent[element])
        return self.parent[element]
    
    def union(self, a, b):
        root_a = self.find(a)
        root_b = self.find(b)
        if root_a != root_b:
            self.parent[root_b] = root_a

def check_scene_connectivity(threshold=0.001):
    """主检测函数"""
    # 获取所有网格物体
    objects = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    if len(objects) < 2:
        print("场景需要至少两个网格物体")
        return True
    
    # 初始化并查集
    uf = UnionFind(objects)
    
    # 遍历所有物体对
    total = len(objects)
    for i in range(total):
        obj_i = objects[i]
        for j in range(i+1, total):
            obj_j = objects[j]
            if are_objects_connected(obj_i, obj_j, threshold):
                uf.union(obj_i, obj_j)
    
    # 分析连通性
    roots = set(uf.find(obj) for obj in objects)
    if len(roots) == 1:
        print("✅ 所有物体均连通")
        return True
    else:
        # 找出每个连通分量的物体
        groups = {}
        for obj in objects:
            root = uf.find(obj)
            groups.setdefault(root, []).append(obj.name)
        
        print(f"❌ 发现 {len(roots)} 个独立组:")
        for idx, (root, members) in enumerate(groups.items(), 1):
            print(f"组 {idx} 包含物体: {', '.join(members)}")
        return False

# 执行检测（示例阈值0.001米）
check_scene_connectivity(threshold=0.001)