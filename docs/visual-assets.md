# 生产中的视觉资产

从历史单集、本地 CAD、Blend、EAS 配置、已核实部件和许可证记录查起。选定型号后查原厂工程下载和备件，再查有明确模型级授权的来源。拆解视频和产品图可提供观察依据。把首次发现、后续设计取舍、可展示的动作和资料范围写进 Treatment，按实际镜头决定保留外观、接触和装配的几何精度。

## 用于 Blender 镜头

把资产记录放在单集目录的 `*.asset.json`。参考 [TT-02R 转向摆臂记录](../productions/tt02-differential/steering.asset.json)。记录型号、来源、作者、许可原文位置、允许的用途、修改和再分发条件、署名、原始文件哈希、尺寸范围、部件对应和当前适用范围。外部下载使用固定内容的 HTTPS 地址，本地源路径相对记录。许可判断由 Producer 核对具体作品及使用范围。允许单零件资产。需要真实装配时用 `assembly: true` 并登记实际各部件名称。

```sh
uv run --extra cad python scripts/import_asset.py --record productions/tt02-differential/steering.asset.json
```

也可直接在单集镜头的 `asset_records` 引用记录，正式 `produce --episode` 会准备和验证依赖。Blender 场景使用 `blender/production_asset.py` 的 `append_parts`，按记录中稳定的机械部件名取对象，核对装配坐标、比例、轴线、实际运动和接触。保留呈现网格在机械求值的位姿绑定，独立的替代件示意明确说明适用范围。正式入口将记录、转换 Blend 和网格清单计入相关镜头的缓存身份。

STEP/STP 用 build123d 和 OpenCascade 读取装配标签及位置，通过 GLB 中转。IGES 中转支持几何导入，部件层级和接触身份还需资料支持。STL 和 OBJ 的常用单位由记录显式指定，FBX 和 GLB/glTF 使用导入器的文件变换。Blend 附加对象，源库和引用纹理需要自包含。优先下载 GLB 或带齐依赖的本地场景。一个合并网格可以作为外壳或展示件，拆装镜头需要核实独立部件。

CAD 的 `tessellation.linear_mm` 与 `angular_rad` 影响渲染网格，缺省为 0.08 mm 与 0.20 rad。取影响轮廓和接触的场景尺度，微距可单独换更高的曲面离散精度。验证使用独立原件和运动核证。原始字节存于 `assets/assemblies/originals`，转换与 Blender 清单存于 `assets/assemblies/converted`。两者均在本地忽略目录。制片分别记录首次转换、缓存重放、资料和建模耗时以及真实渲染消耗。原作者许可允许的情况下，按许可条款处理必要的署名和再分发。

## 预演中的检查

在原厂照片、产品视图和动稿里定位相同轮廓、装配面、紧固件和材质。对资料比例推断、教学剖面、实际尺寸及未知内部结构留各自的证据。沿用实际全片动稿和手机版记录带时码的外观差异、关键接触、局部遮挡和后续视觉发现。复查修过的区间及相邻切点。最终感知与机械精度以实际覆盖为准。
