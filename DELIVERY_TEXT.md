# Delivery - Order 23946

交付 1 个独立可编辑的 Blender「装配体参数系统」GT。公开仓库（匿名可访问，完整包在仓库内）：

https://github.com/2060yxz/clawhunt-order-23946-assembly-gt

主文件 `assembly_params_GT.blend`，构建与验证环境为 Blender 5.3.1。该系统保留原生 Geometry Nodes、修改器、约束、Armature/Rig、驱动器和动画，不以合并网格、最终网格、截图或渲染图替代可编辑结构。

场景是一台模块化辊道输送机：双立柱腿、侧梁、由驱动器控制的横撑阵列、12 根由 Geometry Nodes 求值的辊轮、带布尔开槽的棋盘格防护板、由第二个 Geometry Nodes 挤出的链轮（随动画转一整圈）与轴/减速电机、沿辊道行进的料箱，以及 6 根骨骼的 Rig。控制器上的 9 个参数（count、module_mm、width_mm、height_mm、separation_mm、angle_deg、wire_radius_mm、load_fraction、animation_phase_deg）驱动旋转、缩放和阵列数量。

## 验收标准逐条对应

1. 可打开的 .blend：`assembly_params_GT.blend` 通过 `blender -b assembly_params_GT.blend --python verify.py` 打开并检查，PASS（32 个对象 / 23 个网格）。
2. 完整性：`no_missing_external_resources` 与 `texture_loadable` PASS；程序化材质、生成并打包的棋盘格贴图、全部关键对象、5 张 1920x1080 截图和 72 帧 H.264 动画均在包内。
3. 可编辑性：2 个 Geometry Nodes 修改器、2 个 Array、Bevel、Solidify、Boolean 修改器、COPY_LOCATION/DAMPED_TRACK 约束、6 根骨骼 Armature/Rig、4 条驱动曲线与关键帧动画均保留原生结构，未烘焙或 Apply，PASS。
4. 复杂度：辊道求值几何为 576 vertices / 864 edges / 312 polygons（默认 12 根辊轮），含 9 个装配参数、多材质、三点布光、5 张互不重复的 1920x1080 截图和 72 帧动画，PASS。
5. 可出题可验证：README 给出可执行任务——把 `angle_deg` 从 30 改为 60、`width_mm`/`height_mm` 从 64/120 改为 128/240 并评估 frame 3；`verify.py` 实测旋转 0.5236→1.0472 rad、scale 1.0→2.0、阵列 4→7，链轮 GN 的 `Scale` 使包围尺寸 0.438→0.636，PASS。
6. 来源与授权：全部几何、材质、贴图、代码和动画均为 2026-12-29 针对本单独立生成，与 #23945 不重复（无共用资产、网格、节点树或贴图）；无生产数据、凭证、个人隐私或第三方受限素材；仓库 LICENSE.txt 为 CC0-1.0，覆盖内部 AI 评测、分析、改编造题和二次加工，PASS。

## 可复现验证

在仓库根目录运行：

```bash
/usr/local/bin/blender -b assembly_params_GT.blend --python verify.py
```

本次复跑结果为 `passed: 29 / failed: 0 / total: 29`，退出码 0。视觉证据可量化：5 张截图为 1920x1080，平均亮度 0.501-0.607、对比度 0.177-0.247，两两最小平均亮差 0.163（互不重复）；MP4 为 H.264、1280x720、24 fps、72 帧、3.00 s，首末帧平均亮差 0.0064，料箱贯穿辊道、链轮转满一圈。`REPORT.md`、`verify.log`、`SHA256SUMS.txt` 和仓库文件记录完整证据与哈希。

## 交付物

`assembly_params_GT.blend`、`build_scene.py`、`render_evidence.py`、`verify.py`、`REPORT.md`、`README.md`、`assembly_params_GT.mp4`（1280x720、24 fps、72 帧）、`screenshots/01_overview.png`、`02_roller_bank.png`、`03_drive_sprocket.png`、`04_belt_axis.png`、`05_guard_panel.png`、生成贴图与元数据、`verify.log` 和 SHA-256 哈希。
