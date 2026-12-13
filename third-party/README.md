# 资源与来源

| 资源 | 来源与版本 |
| --- | --- |
| MacTahoe 图标 | 从原机已安装的 `MacTahoe`、`MacTahoe-light` 打包，保留相对符号链接及各自的 AUTHORS、COPYING。省略了生成缓存和未启用的指针图像。压缩包的 SHA-256 在同目录，许可证 GPL-3.0。[MacTahoe-icon-theme](https://github.com/vinceliuice/MacTahoe-icon-theme) |
| Maple Mono NF CN | v7.9 unhinted，从发布页下载，LICENSE.txt 随字体安装。原机 Regular 字体 SHA-256 为 `8b4f149beaead3eac78ffb84adf31513ebf06fe6dbc6e181ccd9debad3c70f1a`。[官方发布](https://github.com/subframe7536/maple-font/releases/tag/v7.9) |
| KWin Glass | 可选第三方插件，由目标发行版安装与 KWin 相配的版本（Fedora COPR `ama1470/kwin-effects-glass`、AUR 或源码编译），许可证 GPL-3.0-or-later。[插件上游](https://github.com/4v3ngR/kwin-effects-glass) |
| Liquid Glass Plasma 主题 & MacLiquidGlass | 内置明暗 Plasma 主题（保留历史插件 ID `FedoraGlass-dark` / `FedoraGlass-light` 以维持兼容性，显示名为 `Liquid Glass Dark` / `Liquid Glass Light`）与 Aurorae 标题栏。原 metadata 保存在各资源目录内，分别标记 LGPL 与 GPL。标准许可证文本在 `licenses/` |
| 当前应用名、紧凑网速、窗口居中与自适应服务 | 内置 QML 小部件、SensorFace、KWin JavaScript、Python 控制器与 systemd 用户单元。居中脚本元数据标记 GPL-2.0-or-later。控制器支持跨发行版 Qt 6 D-Bus 自动查找、原生 Blur / Glass 双模式自适应与 KWin 升级回退 |
| Breeze、Ocean、Aurorae 引擎与发行版图标 | 使用目标系统自带软件包与发行版 Logo 资源；仓库仅提供跨发行版样式配置与用户侧 GTK 配色资源 |

Plasma 布局脚本按 KDE 的面板 API 创建原生小部件。可查阅 [KDE Plasma Scripting API](https://develop.kde.org/docs/plasma/scripting/api/)。
