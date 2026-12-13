# KDE Plasma 6 的 macOS Liquid Glass 风格桌面

一套**跨发行版、可原子备份回滚、面向 AI Agent 自动执行**的 **KDE Plasma 6** macOS 风格桌面方案。

它以双原生 Plasma 面板构建满宽顶栏与悬浮 Dock，用 Aurorae 绘制左侧三色窗口按钮，内置 MacTahoe 图标、Liquid Glass 明暗双主题、活动应用名小部件、紧凑网速显示、窗口智能居中脚本与 Konsole 配色，并通过壁纸亮度采样服务自动切换深浅玻璃对比度（支持第三方 **KWin Glass** 折射特效，也可无缝回退到 **KDE 原生 Blur**）。

同时保留各发行版自身辨识度：自动识别当前发行版并匹配对应的应用启动器 Logo（如 Fedora、CachyOS、Arch、Ubuntu、Debian、openSUSE 等），默认保留系统原有启动画面与用户壁纸。

> **交给 AI Agent 自动美化**
> 直接把本仓库交给任意 Coding Agent（例如 Antigravity、Claude Code、Codex、Cursor），让它先阅读 [AGENTS.md](AGENTS.md) 并运行 `python3 restore.py check --json`，即可按标准流程完成依赖映射、字体校验、演练、应用与验收。

## 效果与核心组件

| 模块 | 说明 |
| --- | --- |
| **顶部状态栏** | 34 逻辑像素，满宽浮动、半透明、窗口避让。依次为：活动应用名、弹性间隔、日期与时钟（Maple Mono）、弹性间隔、紧凑实时网速（↓/↑）、系统托盘 |
| **底部 Dock** | 68 逻辑像素，居中收缩、浮动半透明、窗口避让。当前发行版 Logo 启动器 + 仅图标任务管理器（`iconSpacing=0`） |
| **窗口与装饰** | Aurorae `MacLiquidGlass-light`（左侧关闭/最小化/最大化三色按钮、标题居中）+ `smart-center-windows` 智能居中初始尺寸 |
| **玻璃与壁纸自适应** | 内置 `Liquid Glass Light / Dark`（内部 ID：`FedoraGlass-light / dark`）双 Plasma 主题。配合 `wallpaper-glass` 服务自动采样壁纸亮度切换明暗；安装 `kwin-effects-glass` 后额外动态调节折射、边缘高光与通透度 |
| **图标与字体** | 内置 `MacTahoe` / `MacTahoe-light` 图标包（含 SHA-256 校验），搭配 **Maple Mono NF CN v7.9** 与 Fontconfig CJK 后备 |
| **应用与终端** | Qt BreezeLight + GTK 3/4 统一配色与左侧窗口按钮 + Konsole `LiquidGlass-Light` 浅色半透明配置 |
| **安全机制** | `kwriteconfig6` 逐键合并（不覆盖无关配置）、运行时动态生成面板 ID、操作前原子快照备份、支持 `--target` 独立目录演练与按编号回滚 |

## 支持环境

- **桌面环境**：KDE Plasma 6（Wayland 优先，X11 兼容）
- **Python**：3.10 或更高版本（仅使用标准库；壁纸自适应服务需 Python Pillow）
- **发行版**：已内置自动识别与依赖映射，覆盖 **Fedora KDE**、**CachyOS / Arch Linux**、**Debian / Ubuntu / KDE Neon**、**openSUSE Tumbleweed** 等，详见 [发行版适配指南](docs/distros.md)。

---

## 1. 克隆并检查环境

在目标机以**普通桌面用户**（不要用 root）克隆仓库并运行检测：

```sh
git clone https://github.com/takekeyf/kde-macos.git
cd kde-macos
python3 restore.py check
```

> 若仓库尚未在 GitHub 上改名，克隆地址请使用 `https://github.com/takekeyf/fedora-kde-macos.git`。

`check` 会自动识别当前发行版、输出推荐的系统依赖安装命令、检查必需工具、`Python Pillow`、KWin Glass 插件、自动匹配的启动器图标以及字体状态。给 Agent 解析可使用 `python3 restore.py check --json`。

### 安装系统依赖

参考 `check` 输出的推荐命令或 [发行版适配指南](docs/distros.md)：

- **Fedora KDE**：
  ```sh
  sudo dnf install aurorae plasma-breeze breeze-cursor-theme breeze-gtk-gtk3 breeze-gtk-gtk4 kde-gtk-config kf6-kconfig qt6-qttools libkscreen python3-pillow fontconfig google-noto-sans-mono-cjk-vf-fonts konsole unzip
  ```
- **CachyOS / Arch Linux**：
  ```sh
  sudo pacman -S --needed aurorae breeze breeze-gtk kde-gtk-config kconfig qt6-tools libkscreen python-pillow fontconfig noto-fonts-cjk konsole unzip
  ```
- **Debian / Ubuntu / openSUSE** 以及可选工具（如 Ark/7zip/unrar 归档支持）见 [docs/distros.md](docs/distros.md)。

### 安装字体（Maple Mono NF CN v7.9）

下载官方 **Maple Mono NF CN v7.9 unhinted**（约 152 MiB），核对 SHA-256 后安装至当前用户字体目录。[官方发布页](https://github.com/subframe7536/maple-font/releases/tag/v7.9)

```sh
(
  set -eu
  tmpdir=$(mktemp -d)
  trap 'rm -rf -- "$tmpdir"' EXIT
  cd "$tmpdir"
  curl -fL --retry 3 -o maple.zip https://github.com/subframe7536/maple-font/releases/download/v7.9/MapleMono-NF-CN-unhinted.zip
  printf '%s  maple.zip\n' ab88522932cf4015dffeaef6dedc59a22a5fefecdcc6e583d9fcd997da5b7cac | sha256sum -c -
  fontdir="${XDG_DATA_HOME:-$HOME/.local/share}/fonts/MapleMono-NF-CN-v7.9"
  mkdir -p "$fontdir"
  unzip -o -j maple.zip '*.ttf' LICENSE.txt -d "$fontdir"
  fc-cache -f "$fontdir"
)
fc-match -f '%{family} | %{style}\n' 'Maple Mono NF CN'
```

### 选择玻璃特效（可选第三方 KWin Glass）

- **KWin Glass 模式（折射 + 边缘高光 + 自适应通透）**：按 [docs/distros.md](docs/distros.md) 或 [kwin-effects-glass 上游说明](https://github.com/4v3ngR/kwin-effects-glass#installation) 安装与当前 KWin 版本匹配的 `kwin-effects-glass`。
- **原生 Blur 模式（零编译、全发行版通用）**：无需安装第三方插件，直接使用 KDE 内置模糊，依然支持壁纸明暗自适应切换深浅玻璃主题。

---

## 2. 写入外观配置

先保存工作，退出图形会话，按 **Ctrl+Alt+F3** 进入文字控制台并用同一普通账户登录，回到仓库目录执行：

```sh
# 自动模式：检测到 glass.so 则启用 KWin Glass，否则使用原生 Blur
python3 restore.py apply --auto
```

也可以显式指定模式：
- `python3 restore.py apply --glass`：强制启用 KWin Glass（未检测到 `glass.so` 时报错退出）
- `python3 restore.py apply`：使用 KDE 原生 Blur（若已装 Python Pillow 仍会自动启用壁纸明暗自适应）
- 常用附加选项：`--no-adaptive`（不启用壁纸监听服务）、`--reset-splash`（覆盖现有 `ksplashrc`；默认保留发行版启动画面如 `CachyOS-Nord`）

脚本会先打印**外观备份编号**，再写入主题与图标，并用 `kwriteconfig6` 逐项合并 KDE、GTK 和 Konsole 配置。若找不到 `/usr/bin/zsh`，Konsole 会自动回退目标账户默认 Shell。

想先预演查看落盘文件，可运行：

```sh
python3 restore.py --target ./preview-home apply --auto
```

---

## 3. 在图形会话中部署顶栏与 Dock

重新登录 Plasma 图形桌面，打开终端回到仓库目录：

```sh
python3 restore.py panels
python3 restore.py panels --apply
python3 restore.py panels
```

最后一次预览应显示 `"installed": true`。

常用面板参数：
- `--screen N`：多屏环境下指定目标 Plasma 屏幕编号（默认 `0`，先用 `panels` 查看 `screens` 列表）。
- `--launcher-icon <名称或路径>`：覆盖自动识别的发行版启动器图标（例如 `/usr/share/icons/cachyos.svg` 或 `distributor-logo-fedora`）。
- `--wallpaper <本地路径或URI>`：可选，顺带设置目标屏幕壁纸；默认保留你现有的壁纸。
- `--fedora-wallpaper`：在安装了 `f45-backgrounds-kde` 的 Fedora 系统上应用 F45 壁纸。

---

## 4. 验收与回滚

在「系统设置 → 显示与监视器」保留目标显示器自身合适的分辨率、刷新率与缩放，然后核对关键状态：

```sh
kscreen-doctor -o
kreadconfig6 --file kdeglobals --group Icons --key Theme
kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme
systemctl --user is-active wallpaper-glass.path wallpaper-glass.timer
```

查询 KWin 生效特效（按系统实际命令用 `qdbus6` 或 `qdbus-qt6`）：

```sh
# Glass 模式应返回 true；原生 Blur 模式把 glass 换成 blur 查询
qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.isEffectLoaded glass
```

检查自适应日志：

```sh
journalctl --user -u wallpaper-glass.service -n 15 --no-pager
```

- 图标应为 `MacTahoe-light`，窗口装饰应为 `__aurorae__svg__MacLiquidGlass-light`。
- 换一张亮度差异明显的壁纸后，顶栏与 Dock 应在 `FedoraGlass-light` 与 `FedoraGlass-dark` 间自动切换。
- 若 KWin 升级后原 Glass 插件暂时不兼容，自适应服务会自动在当前会话回退加载原生 `blur`，防止玻璃效果丢失。

### 回滚

备份位于 `${XDG_STATE_HOME:-$HOME/.local/state}/kde-macos/backups/`（兼容读取旧版 `fedora-kde-macos/backups/`）。需要撤销时，**先退出图形会话**，在文字控制台按时间倒序回滚（先面板，再外观）：

```sh
python3 restore.py rollback '替换为面板备份编号'
python3 restore.py rollback '替换为外观备份编号'
```

## 相关文档与许可

- [AGENTS.md](AGENTS.md)：AI Agent 专用自动化操作规范
- [docs/distros.md](docs/distros.md)：各发行版依赖映射、KWin Glass 安装指引与 Plasma 升级排查
- [docs/reference.md](docs/reference.md)：原机（Fedora 45 / Plasma 6.8.3）完整基线实测记录
- [third-party/README.md](third-party/README.md)：内置图标、主题与组件来源及许可证说明

本仓库脚本与文档采用 [MIT License](LICENSE)；第三方图标、主题与脚本遵循各自上游许可证（见 `third-party/`）。
