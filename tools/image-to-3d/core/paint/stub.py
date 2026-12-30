# 贴图脚本要用头发形状里的几何函数，但不在 Blender 里运行：给 bpy 等模块放空壳
import sys,types
for n in ('bpy','bmesh','mathutils','mathutils.geometry','mathutils.kdtree','mathutils.bvhtree'): sys.modules.setdefault(n,types.ModuleType(n))
sys.modules['mathutils'].Vector=None; sys.modules['mathutils'].Matrix=None; sys.modules['mathutils.geometry'].delaunay_2d_cdt=None; sys.modules['mathutils.kdtree'].KDTree=None; sys.modules['mathutils.bvhtree'].BVHTree=None
