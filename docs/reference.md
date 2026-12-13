# 原机基线记录（Fedora 45 参考样本）

本文件保留了本方案最初的实测基线，采集自 2026 年 11 月 28 日晚的 Fedora KDE 会话（Asia/Shanghai），供跨发行版复现与 Agent 验收对照使用。新设备应保留自身显示模式、发行版 Logo 与启动画面，无需套用原机硬件参数。

显示模式来自 `kscreen-doctor -j`，面板属性、顺序和壁纸来自运行中的 Plasma，特效状态来自 KWin D-Bus。软件版本来自 RPM，字体用 Fontconfig 和发布包 SHA-256 核实。

| 项目 | 原机实测 |
| --- | --- |
| 系统与会话 | Fedora Linux 45 KDE Plasma Desktop Edition，x86_64，Wayland，zh_CN.UTF-8 |
| 内核 | 7.3.6-300.fc45.x86_64 |
| 桌面栈 | Plasma 6.8.3、KWin 6.8.3、KDE Frameworks 6.32.0（KCoreAddons）、Qt 6.11.2 |
| 应用 | Konsole 26.08.3、Dolphin 26.08.3 |
| 笔记本 | HKC JingHong NB14sAAS，Intel Core Ultra 5 125H，18 个逻辑 CPU |
| GPU / 内存 | Intel Arc（Meteor Lake-P），Mesa 26.2.7。内核可用总内存约 30.9 GiB |
| 屏幕 | 单内屏 eDP-1，面板报告 301 × 188 mm，约 14 英寸，横向，主屏 |
| 显示模式 | 2880 × 1800 @ 120 Hz，缩放 1.75，原点 (0, 0)，逻辑尺寸 1646 × 1029 |
| 显示偏好 | 原机保存的 HDR、广色域均关闭，VRR 为 Never，XWayland 缩放记录为 1.75 |

## 桌面与原生 KDE 的差异

| 部分 | 原机状态及核对方法 |
| --- | --- |
| 基础样式 | 原机全局主题 `org.fedoraproject.fedora.desktop`（跨发行版默认回退 `org.kde.breeze.desktop`），Qt 控件 Breeze，应用配色 BreezeLight |
| Plasma 外壳 | 采集时 `FedoraGlass-dark`（显示名 `Liquid Glass Dark`）。浅色壁纸下自动切至 `FedoraGlass-light`（`Liquid Glass Light`）。两套背景 SVG、透明区域、控件与面板资源均随仓库提供 |
| 桌面与壁纸 | Folder View，图片插件 `org.kde.image`。跨发行版默认保留目标机现有壁纸；Fedora 可通过 `--fedora-wallpaper` 选用 F45 壁纸 |
| 顶栏 | 上方浮动铺满，34 逻辑像素，采集时宽 1646。左侧显示活动应用名，中间为日期与时钟，右侧紧凑网速与系统托盘。两段弹性间隔。时钟使用 Maple Mono NF CN 10 pt、字重 500，日期在时间旁 |
| Dock | 下方居中浮动，68 逻辑像素，按内容定长，采集时宽 499。启动器图标跨发行版自动匹配（原机为 `distributor-logo-fedora`，CachyOS 自动匹配 `/usr/share/icons/cachyos.svg`），任务管理器仅显示图标，`iconSpacing=0` |
| 面板行为 | 两条均为 `floating=true`、`opacity=translucent`、`hiding=dodgewindows`、偏移 0 |
| 窗口与特效 | Aurorae `MacLiquidGlass-light`，标题居中，左侧按钮 `XIA`（关闭、最小化、最大化），右侧为空。Glass 模式下 `glass=true`、内置 `blur=false`、`translucency=false`；原生模糊模式下 `blur=true` |
| 窗口打开方式 | KWin `Placement=Centered` 加本地脚本 `smart-center-windows`。普通可调整尺寸的窗口以屏宽约 72%、扣除上下留白后高度约 80% 起步。脚本会考虑窗口本身的尺寸限制 |
| 图标与指针 | 应用和 Shell 图标为 `MacTahoe-light`，依赖 `MacTahoe` 共用目录。指针为 Breeze `breeze_cursors`，24 |
| 字体 | 界面、菜单、工具栏 11 pt，窗口活动标题 11 pt、字重 600，等宽 12 pt，最小字号 10 pt。字体族均为 Maple Mono NF CN，Fontconfig 配有 Noto Sans Mono CJK SC 后备、轻微微调和抗锯齿 |
| GTK | 偏好浅色，GTK 3 主题 Breeze，GTK 3/4 同用 Maple、MacTahoe-light、Ocean 声音与左侧窗口按钮。原机 DPI 为 168，新机由自己的会话决定 |
| Konsole | 默认配置 `LiquidGlass-Light.profile`。Maple Mono NF CN 13 pt，内边距 12、行距 2，浅色背景、不透明度 0.72、启用模糊。找不到 `/usr/bin/zsh` 时自动改用默认 Shell |

## 自适应玻璃

原机安装的包为 `kwin-effects-glass-20261016-6.8.0_support.plasma6.8.3.fc45.x86_64`，KWin 插件 ID 为 `glass`。参数写在历史名称为 `Effect-blurplus` 的配置组。采集时的完整数值见 [kwinrc](../settings/kwinrc)，包括圆角、边缘光、折射与模糊强度。图形会话确认 `wallpaper-glass.path` 和 `wallpaper-glass.timer` 均已启用并在运行。

控制器读取主屏桌面背景的缩略图，分别采样顶部、底部和整图亮度。较亮时使用浅色主题，较暗时使用深色主题，两条切换阈值可以防止反复跳变。在 KWin Glass 模式下，它还根据亮度写入 Glass 的色调、边缘发光、亮度和对比度；在原生模糊模式下，仅负责深浅 Plasma 主题切换。配置变化会触发检查，定时器约每 30 秒再检查一次。

在新机可将工具版本、`kscreen-doctor -o` 的当前模式及 `restore.py panels` 的结果与上表对照。刷新率、物理接口名、亮度或分辨率变化时，保留新机的显示设置即可。
