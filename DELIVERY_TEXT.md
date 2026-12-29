# Delivery - Order 23946

交付 1 个独立可编辑的 Blender「装配体参数系统」GT。公开仓库（匿名可访问，完整包在仓库内）：

https://github.com/2060yxz/clawhunt-order-23946-assembly-gt

主文件 `assembly_params_GT.blend`，构建与验证环境为 Blender 5.3.1。该系统保留原生 Geometry Nodes、修改器、约束、Armature/Rig、驱动器和动画，不以合并网格、最终网格、截图或渲染图替代可编辑结构。

## 验收标准逐条对应

1. 可打开的 .blend：`assembly_params_GT.blend` 通过 `blender -b assembly_params_GT.blend --python verify.py` 打开并检查，PASS。
2. 完整性：`verify.py` 输出 `no_missing_external_resources` 和 `texture_loadable` PASS；程序化材质、生成贴图、关键对象和动画均在仓库中，外部资源可加载。
3. 可编辑性：Geometry Nodes、Array/Bevel/Solidify/Boolean 修改器、COPY_LOCATION/DAMPED_TRACK 约束、5 根骨骼 Armature/Rig、驱动器和关键帧动画均保留原生结构，未烘焙或 Apply，PASS。
4. 复杂度：装配几何为 864 vertices / 864 edges / 216 polygons，含多个核心对象、至少 9 个装配参数、4 张 1920x1080 截图和 72 帧 H.264 动画；`verify.py` 对应检查 PASS。
5. 可出题可验证：README 给出可执行任务——把 `ASSEMBLY_Controller > angle_deg` 从 30 改为 60 并评估 frame 3；`verify.py` 验证旋转、缩放和阵列数量发生可测量变化，PASS。
6. 来源与授权：全部几何、材质、贴图、代码和动画均为 2026-12-29 针对本单独立生成，与 #23945 不重复；无生产数据、凭证、个人隐私或第三方受限素材；仓库 LICENSE.txt 为 CC0-1.0，覆盖内部 AI 评测、分析、改编造题和二次加工，PASS。

## 可复现验证

在仓库根目录运行：

```bash
/usr/local/bin/blender -b assembly_params_GT.blend --python verify.py
```

本次复跑结果为 `passed: 21 / failed: 0 / total: 21`，退出码 0。`REPORT.md`、`SHA256SUMS.txt` 和仓库文件记录完整证据与哈希。
