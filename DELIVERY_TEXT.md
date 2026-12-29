# Delivery draft - Order 23946

交付 1 个独立可编辑的 Blender 装配体参数系统 GT，主文件为 `assembly_params_GT.blend`，构建环境为 Blender 5.3.1。系统保留原生 Geometry Nodes、修改器、约束、Armature/Rig、驱动器和动画，不以合并网格或截图替代可编辑结构。

系统包含独立核心对象、程序化材质、已打包贴图、至少 9 个装配参数、Geometry Nodes、Array 修改器、原生约束、骨骼、驱动器，以及 72 帧 24 fps 动画。`verify.py` 可 headless 校验打开、资源、原生结构、参数变化和授权；将 `ASSEMBLY_Controller > angle_deg` 从 30 改为 60 后，装配旋转、缩放和阵列数量都会发生可测量变化。

动画使用本机 NVIDIA Tesla P4 的 Cycles CUDA 渲染，输出 1920x1080、24 fps、72 帧 H.264 MP4。随附构建脚本、验收脚本、截图、README、REPORT、CC0-1.0 授权和 SHA-256 哈希。

全部内容均为本单新生成，未使用真实生产数据、凭证、个人隐私或第三方受限素材，并允许内部 AI 评测、分析、改编造题和二次加工。
