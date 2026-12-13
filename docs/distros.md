# 发行版适配与升级维护指南

本方案基于标准 **KDE Plasma 6 + XDG** 接口实现，除系统包名、KWin Glass 获取方式与发行版标识外，核心主题、脚本和面板布局均跨发行版通用。

## 1. 各发行版依赖与特性对照

### Fedora KDE

- **依赖安装**：
  ```sh
  sudo dnf install aurorae plasma-breeze breeze-cursor-theme breeze-gtk-gtk3 breeze-gtk-gtk4 kde-gtk-config kf6-kconfig qt6-qttools libkscreen python3-pillow fontconfig google-noto-sans-mono-cjk-vf-fonts konsole unzip
  ```
- **KWin Glass 插件**：
  ```sh
  sudo dnf copr enable ama1470/kwin-effects-glass
  dnf info kwin-effects-glass
  sudo dnf install kwin-effects-glass
  ```
- **发行版标识**：Kickoff 自动选用 `distributor-logo-fedora`，`LookAndFeelPackage` 优先沿用 `org.fedoraproject.fedora.desktop`。
- **可选原机壁纸**：安装 `f45-backgrounds-kde` 后，在部署面板时传入 `python3 restore.py panels --apply --fedora-wallpaper`。

---

### CachyOS / Arch Linux（含 EndeavourOS / Manjaro）

- **依赖安装**：
  ```sh
  sudo pacman -S --needed aurorae breeze breeze-gtk kde-gtk-config kconfig qt6-tools libkscreen python-pillow fontconfig noto-fonts-cjk konsole unzip
  ```
- **可选常用归档工具**（如需 Ark 支持加密 7z/RAR/ZIP）：
  ```sh
  sudo pacman -S --needed ark 7zip unrar unzip
  ```
- **KWin Glass 插件**：
  - 在 AUR 或 CachyOS 仓库查找与当前 `kwin` 版本匹配的 `kwin-effects-glass` 包，或按 [上游说明](https://github.com/4v3ngR/kwin-effects-glass#installation) 源码编译。
  - 若滚动更新导致 KWin ABI 变化、插件尚未跟进，直接省略 `--glass`（或用 `--auto`）即可无缝运行原生模糊 + 壁纸明暗自适应。
- **发行版标识**：
  - **CachyOS**：Kickoff 自动检测并使用 `/usr/share/icons/cachyos.svg`；默认保留系统原有 `CachyOS-Nord` 启动画面（不引入 Apple 标志，也不修改 GRUB/Limine/Plymouth）。
  - **Arch Linux**：Kickoff 自动选用 `distributor-logo-archlinux`。
- **关于系统自带壁纸**：本仓库不会自动删除 `/usr/share/wallpapers` 或卸载 `cachyos-wallpapers`，避免升级重装冲突；如需整理请先手动备份。

---

### Debian / Ubuntu / Kubuntu / KDE Neon

- **依赖安装**（部分包名在不同年份发行版可能略有差异，安装前可用 `apt-cache` 核对）：
  ```sh
  sudo apt update
  sudo apt install breeze breeze-cursor-theme breeze-gtk-theme kde-config-gtk-style libkf6config-bin qdbus-qt6 kscreen python3-pil fontconfig fonts-noto-cjk konsole unzip
  ```
  - 确认已安装 Aurorae 窗口装饰引擎（Plasma 6.4+ 常为独立包 `aurorae`，较早 Plasma 6 版本包含在 `kwin-common` 中）。
- **KWin Glass 插件**：通常需按上游说明从源码编译；如不想维护编译环境，直接运行 `python3 restore.py apply` 使用原生 Blur 即可。
- **发行版标识**：Kickoff 自动选用 `distributor-logo-ubuntu` / `distributor-logo-debian` / `distributor-logo-neon`。

---

### openSUSE Tumbleweed

- **依赖安装**：
  ```sh
  sudo zypper install aurorae6 breeze6 breeze6-cursors breeze6-gtk kde-gtk-config6 kf6-kconfig-tools qt6-tools-qdbus libkscreen6 python3-Pillow fontconfig noto-sans-cjk-fonts konsole unzip
  ```
- **发行版标识**：Kickoff 自动选用 `distributor-logo-opensuse`。

---

## 2. 自定义调整项

- **手动指定启动器图标**：
  ```sh
  python3 restore.py panels --apply --launcher-icon /usr/share/icons/cachyos.svg
  ```
- **调整壁纸明暗切换阈值**：
  `wallpaper-glass` 默认在亮度 `>= 152` 时切为浅色主题（`FedoraGlass-light`）、`< 128` 时切为深色主题（`FedoraGlass-dark`），通过滞回区间避免临界壁纸反复闪烁。如需微调，可通过 systemd override 设置环境变量 `ADAPTIVE_THRESHOLD_LIGHT` 和 `ADAPTIVE_THRESHOLD_DARK`：
  ```sh
  systemctl --user edit wallpaper-glass.service
  ```
  ```ini
  [Service]
  Environment=ADAPTIVE_THRESHOLD_LIGHT=145
  Environment=ADAPTIVE_THRESHOLD_DARK=120
  ```

---

## 3. Plasma / KWin 升级后的排查清单

升级系统或大版本 Plasma 后若发现外观异常，**先只读诊断，不要直接清空 `~/.config`**：

```sh
plasmashell --version
systemctl --user status plasma-plasmashell.service
systemctl --user status wallpaper-glass.path wallpaper-glass.timer
kreadconfig6 --file plasmarc --group Theme --key name
kreadconfig6 --file kdeglobals --group Icons --key Theme
kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme
journalctl --user -u wallpaper-glass.service -b -n 30 --no-pager
```

常见问题处理：

1. **KWin 升级后玻璃折射消失**：第三方 `kwin-effects-glass` 与新 KWin ABI 不兼容。`wallpaper-glass` 会自动为当前会话回退原生 `blur`；等待或重编译新版 `kwin-effects-glass` 后重新登录即可恢复折射。
2. **主题仍在但面板变回默认布局**：可能误触了全局 Look-and-Feel 的“重置布局”。重新执行 `python3 restore.py panels --apply` 即可恢复双面板。
3. **启动器图标变成默认占位符**：检查当前系统图标路径是否变更，重新运行 `python3 restore.py check` 或用 `--launcher-icon` 指定可用图标。
4. **顶部网速或活动应用名未加载**：确认 `~/.local/share/plasma/plasmoids/local.v06.activeapp` 与 `~/.local/share/ksysguard/sensorfaces/local.netspeed.compact` 仍在；如缺失可重新在 TTY 运行 `python3 restore.py apply --auto`。
5. **壁纸切换后面板明暗没有变化**：查看 `journalctl --user -u wallpaper-glass.service`，确认 `kscreen-doctor`、Qt 6 `qdbus` 和 `python-pillow` 均可用。
