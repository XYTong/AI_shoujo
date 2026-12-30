# 贴图分几步做：每一组里的几个可以同时跑，后一组要用前一组的结果。名字对应 prep/ 里的文件；@blender 表示要在 Blender 里跑
STEPS=[['face'],['hair'],['cloth','body','ears','eyepatch','blush','bake_hair'],['bangs@blender']]
