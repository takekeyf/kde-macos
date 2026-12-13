# Agent 操作手册：为任意 KDE Plasma 6 发行版应用 macOS Liquid Glass 桌面

本文件面向负责执行桌面美化的 AI Agent。以 [README.md](README.md) 为用户流程，以 [发行版适配指南](docs/distros.md) 为包名与特效参考，以 [原机基线记录](docs/reference.md) 和 `settings/` 为验收核对依据。面板布局由 `layout/panels.js` 定义。

## 执行边界（必守红线）

- **严禁以 `root` 运行 `restore.py`**；所有用户级外观与面板写入必须由目标普通桌面用户执行，仅在安装系统软件包时请求 `sudo`。
- **禁止调用全局 Look-and-Feel 的“重置布局”选项**，否则会破坏面板。
- **不覆盖发行版原生身份**：Kickoff 启动器图标由 `restore.py` 按 `/etc/os-release` 自动解析为当前发行版 Logo（如 CachyOS 用 `/usr/share/icons/cachyos.svg`，Fedora 用 `distributor-logo-fedora`，Arch 用 `distributor-logo-archlinux`）；现有 `ksplashrc`（如 `CachyOS-Nord`）与当前壁纸默认保留。
- **不硬编码私有 ID**：面板 ID、Applet ID、活动 UUID、屏幕接口名均由运行时动态发现，绝不从其它机器直接拷贝 `plasma-org.kde.plasma.desktop-appletsrc`。
- **不触碰桌面外观以外的系统层**：不修改音频（PipeWire/ALSA）、GRUB/Limine、Plymouth、内核参数或 `/usr` 下已有主题文件。
- **先读后写、全程记录备份编号**：每次写入前都会生成时间戳备份，向用户汇报每次打印的备份编号。

## 标准执行步骤

### 1. 只读环境勘测

在目标机以普通用户运行：

```sh
python3 restore.py check --json
plasmashell --version
kscreen-doctor -o
```

核对要点：
- 确认 KDE Plasma 6、普通桌面用户（`running_as_root == false`）、图形会话类型（Wayland/X11）、主屏编号及当前分辨率/缩放。
- 读取 JSON 中的 `distro`、`install_cmd`、`commands`、`pillow_installed`、`glass_plugin`、`launcher_icon` 和 `maple_font_match`。

### 2. 安装系统依赖与字体

1. 对照 `docs/distros.md` 和 `check --json` 给出的 `install_cmd`，使用当前发行版包管理器安装缺失的 Plasma 6 / KConfig / Qt 6 D-Bus / `libkscreen` / Python Pillow / Noto CJK 依赖。
2. 若 `maple_font_match` 未匹配到 `Maple Mono NF CN`，按 `README.md` 下载 **Maple Mono NF CN v7.9 unhinted**，校验 SHA-256（`ab88522932cf4015dffeaef6dedc59a22a5fefecdcc6e583d9fcd997da5b7cac`），解压至用户字体目录并执行 `fc-cache -f`，再用 `fc-match` 复核。
3. 下列资源已随本仓库内置，**无需克隆外部主题仓库**：
   - `MacTahoe` / `MacTahoe-light` 图标归档（`third-party/mactahoe-icons.tar.xz`）
   - `FedoraGlass-dark` / `FedoraGlass-light`（Liquid Glass 明暗 Plasma 主题）
   - `MacLiquidGlass-light`（Aurorae 左侧三色窗口按钮装饰）
   - `local.v06.activeapp`（活动应用名小部件）、`local.netspeed.compact`（紧凑网速）、`smart-center-windows`（窗口智能居中脚本）、Konsole 配色。

### 3. 决定玻璃特效模式（KWin Glass vs 原生 Blur）

- 检查目标发行版及当前 KWin 版本是否有匹配的 `kwin-effects-glass` 构建（见 `docs/distros.md`）。
- **有匹配插件**（`glass_plugin` 非空）：下一步使用 `python3 restore.py apply --glass`（或 `--auto`）。
- **无匹配插件或版本不兼容**：下一步使用 `python3 restore.py apply`（或 `--auto`），并明确告知用户当前使用 KDE 原生模糊——仍具备完整的图标、窗口按钮、字体、顶栏/Dock 以及壁纸明暗自适应切换，但无第三方 Glass 折射与边缘高光。

### 4. 演练与写入外观（建议在退出图形会话后执行）

1. 可先做无副作用演练检查落盘内容：
   ```sh
   python3 restore.py --target ./preview-home apply --auto
   ```
   确认无误后删除 `./preview-home`。
2. **外观写入和回滚应在退出当前图形会话后，从 TTY 文字控制台（如 Ctrl+Alt+F3）以同一普通用户执行**，避免运行中的 Plasma/KWin 在退出时把旧配置写回覆盖：
   ```sh
   python3 restore.py apply --auto
   ```
   （或显式指定 `--glass` / 省略参数用原生 Blur。）
   如果 Agent 运行在图形会话内无法切换 TTY，应先向用户说明风险，或让用户在 TTY 中执行该条命令；务必保存终端打印的外观**备份编号**。

### 5. 在新的图形会话中部署顶栏与 Dock

重新登录 Plasma 图形桌面后，先预览再写入：

```sh
python3 restore.py panels
```

检查输出的 JSON：
- 确认 `screens` 中的目标屏幕编号（多屏设备逐屏确认或使用 `--screen N`）。
- 确认 `launcherIcon` 符合目标发行版（需要自定义时传入 `--launcher-icon <名称或绝对路径>`）。
- 若用户明确要求保留旧面板上的私人固定应用，先记录下来，部署后再重新固定。

执行应用并复核：

```sh
python3 restore.py panels --apply --screen 0
python3 restore.py panels --screen 0
```

最后一次预览应返回 `"installed": true`。保存面板**备份编号**。

### 6. 验收与交付

逐项核对（参考 `README.md` 与 `docs/reference.md`）：
1. **显示设置**：保留目标屏原生分辨率、刷新率与合适缩放（不套用原机的 `eDP-1` / `175%`）。
2. **外观键**：
   - `kreadconfig6 --file kdeglobals --group Icons --key Theme` -> `MacTahoe-light`
   - `kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme` -> `__aurorae__svg__MacLiquidGlass-light`
   - 顶栏（34px 满宽浮动避让）与底部 Dock（68px 居中收缩浮动避让、当前发行版 Logo）。
3. **特效与自适应**：
   - `systemctl --user is-active wallpaper-glass.path wallpaper-glass.timer` 均为 `active`。
   - Glass 模式下检查 `qdbus` 查询 `isEffectLoaded glass` 为 `true`；原生 Blur 模式下检查 `isEffectLoaded blur` 为 `true`。
   - 更换一张亮度差异明显的壁纸后，查看 `journalctl --user -u wallpaper-glass.service -n 15`，确认主题在 `FedoraGlass-light`（Liquid Glass Light）与 `FedoraGlass-dark`（Liquid Glass Dark）之间切换。
4. **应用体验**：窗口左侧三色按钮、Maple Mono 字体、Konsole 浅色毛玻璃配置、新窗口居中尺寸脚本均正常工作。

## 回滚与仓库维护

- **回滚**：必须先退出图形会话，在 TTY 按时间倒序执行（先回滚面板备份，再回滚外观备份）：
  ```sh
  python3 restore.py rollback '<面板备份编号>'
  python3 restore.py rollback '<外观备份编号>'
  ```
- **提交规范**：后续更新仓库时，仅提交经核对的外观键、跨发行版脚本与静态资源；绝不提交个人壁纸、完整家目录、活动历史、剪贴板、钱包、原始 EDID、私有面板配置或本地回滚备份。系统实测与文档冲突时，以目标机实际会话读数为准。
