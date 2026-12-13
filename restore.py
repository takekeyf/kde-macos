#!/usr/bin/env python3
"""Cross-distro macOS Liquid Glass appearance installer for KDE Plasma 6."""
import argparse
import configparser
import contextlib
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
from datetime import datetime


ROOT = Path(__file__).resolve().parent
STATE_NAME = 'kde-macos'
LEGACY_STATE_NAME = 'fedora-kde-macos'
PANEL_FILES = ('config/plasma-org.kde.plasma.desktop-appletsrc', 'config/plasmashellrc')
ICON_DIRS = ('MacTahoe', 'MacTahoe-light')
UNITS = ('wallpaper-glass.path', 'wallpaper-glass.timer')
PACKAGE_DIRS = (
    'data/plasma/desktoptheme/FedoraGlass-dark', 'data/plasma/desktoptheme/FedoraGlass-light',
    'data/aurorae/themes/MacLiquidGlass-light', 'data/plasma/plasmoids/local.v06.activeapp',
    'data/kwin/scripts/smart-center-windows', 'data/ksysguard/sensorfaces/local.netspeed.compact',
)
DISTRO_PACKAGES = {
    'fedora': {
        'package_manager': 'dnf',
        'install_cmd': (
            'sudo dnf install aurorae plasma-breeze breeze-cursor-theme '
            'breeze-gtk-gtk3 breeze-gtk-gtk4 kde-gtk-config kf6-kconfig '
            'qt6-qttools libkscreen python3-pillow fontconfig '
            'google-noto-sans-mono-cjk-vf-fonts konsole unzip'
        ),
        'glass_hint': 'sudo dnf copr enable ama1470/kwin-effects-glass && sudo dnf install kwin-effects-glass',
    },
    'cachyos': {
        'package_manager': 'pacman',
        'install_cmd': (
            'sudo pacman -S --needed aurorae breeze breeze-gtk kde-gtk-config '
            'kconfig qt6-tools libkscreen python-pillow fontconfig '
            'noto-fonts-cjk konsole unzip'
        ),
        'glass_hint': 'Check CachyOS/AUR for kwin-effects-glass matching your KWin version, or omit --glass for native blur.',
    },
    'arch': {
        'package_manager': 'pacman',
        'install_cmd': (
            'sudo pacman -S --needed aurorae breeze breeze-gtk kde-gtk-config '
            'kconfig qt6-tools libkscreen python-pillow fontconfig '
            'noto-fonts-cjk konsole unzip'
        ),
        'glass_hint': 'Install kwin-effects-glass from AUR matching your KWin version, or omit --glass for native blur.',
    },
    'debian': {
        'package_manager': 'apt',
        'install_cmd': (
            'sudo apt install breeze breeze-cursor-theme breeze-gtk-theme '
            'kde-config-gtk-style libkf6config-bin qdbus-qt6 kscreen '
            'python3-pil fontconfig fonts-noto-cjk konsole unzip'
        ),
        'glass_hint': 'Build kwin-effects-glass against your KWin 6 headers, or omit --glass for native blur.',
    },
    'opensuse': {
        'package_manager': 'zypper',
        'install_cmd': (
            'sudo zypper install aurorae6 breeze6 breeze6-cursors breeze6-gtk '
            'kde-gtk-config6 kf6-kconfig-tools qt6-tools-qdbus libkscreen6 '
            'python3-Pillow fontconfig noto-sans-cjk-fonts konsole unzip'
        ),
        'glass_hint': 'Install or build kwin-effects-glass matching your KWin version, or omit --glass for native blur.',
    },
    'unknown': {
        'package_manager': 'unknown',
        'install_cmd': 'See docs/distros.md to map Plasma 6, Aurorae, Breeze, KConfig6, Qt 6 qdbus, libkscreen, and Python Pillow.',
        'glass_hint': 'See https://github.com/4v3ngR/kwin-effects-glass#installation or omit --glass for native blur.',
    },
}


def xdg(key, default):
    value = os.environ.get(key, '')
    return Path(value) if os.path.isabs(value) else Path.home() / default


def directories(target):
    if target:
        base = target.resolve()
        return {'config': base / '.config', 'data': base / '.local/share',
                'bin': base / '.local/bin', 'state': base / '.local/state'}
    return {'config': xdg('XDG_CONFIG_HOME', '.config'), 'data': xdg('XDG_DATA_HOME', '.local/share'),
            'bin': Path.home() / '.local/bin', 'state': xdg('XDG_STATE_HOME', '.local/state')}


def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True, timeout=60).stdout.strip()


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b''):
            digest.update(chunk)
    return digest.hexdigest()


def read_os_release():
    info = {}
    path = Path('/etc/os-release')
    if path.is_file():
        for raw in path.read_text(errors='replace').splitlines():
            line = raw.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, value = line.split('=', 1)
            info[key.strip()] = value.strip().strip('"').strip("'")
    distro_id = info.get('ID', 'unknown').lower()
    likes = [part.lower() for part in info.get('ID_LIKE', '').split()]
    if distro_id == 'cachyos':
        family = 'cachyos'
    elif distro_id in ('arch', 'endeavouros', 'manjaro', 'garuda') or 'arch' in likes:
        family = 'arch'
    elif distro_id == 'fedora' or 'fedora' in likes:
        family = 'fedora'
    elif distro_id in ('debian', 'ubuntu', 'kubuntu', 'neon', 'linuxmint', 'pop') or 'debian' in likes or 'ubuntu' in likes:
        family = 'debian'
    elif distro_id.startswith('opensuse') or 'suse' in likes:
        family = 'opensuse'
    else:
        family = 'unknown'
    return {
        'id': distro_id,
        'id_like': likes,
        'family': family,
        'pretty_name': info.get('PRETTY_NAME', distro_id),
        'version_id': info.get('VERSION_ID', ''),
    }


def find_data_file(relpath):
    xdg_data_home = os.environ.get('XDG_DATA_HOME') or str(Path.home() / '.local/share')
    xdg_data_dirs = os.environ.get('XDG_DATA_DIRS') or '/usr/local/share:/usr/share'
    for directory in [xdg_data_home, *xdg_data_dirs.split(':')]:
        if directory and (Path(directory) / relpath).is_file():
            return Path(directory) / relpath
    return None


def resolve_launcher_icon(override, distro):
    if override:
        return override
    by_id = {
        'cachyos': ('/usr/share/icons/cachyos.svg', 'distributor-logo-cachyos', 'cachyos', 'distributor-logo-archlinux'),
        'fedora': ('distributor-logo-fedora',),
        'arch': ('distributor-logo-archlinux', 'archlinux-logo'),
        'endeavouros': ('/usr/share/endeavouros/EndeavourOS-icon.png', 'endeavouros', 'distributor-logo-archlinux'),
        'manjaro': ('distributor-logo-manjaro',),
        'garuda': ('garuda', 'distributor-logo-archlinux'),
        'ubuntu': ('distributor-logo-ubuntu',),
        'kubuntu': ('distributor-logo-kubuntu', 'distributor-logo-ubuntu'),
        'debian': ('distributor-logo-debian',),
        'neon': ('distributor-logo-neon', 'start-here-kde-symbolic'),
        'opensuse-tumbleweed': ('distributor-logo-opensuse',),
        'opensuse-leap': ('distributor-logo-opensuse',),
        'opensuse': ('distributor-logo-opensuse',),
    }
    by_family = {
        'cachyos': ('/usr/share/icons/cachyos.svg', 'distributor-logo-cachyos', 'distributor-logo-archlinux'),
        'arch': ('distributor-logo-archlinux',),
        'fedora': ('distributor-logo-fedora',),
        'debian': ('distributor-logo-debian',),
        'opensuse': ('distributor-logo-opensuse',),
    }
    candidates = by_id.get(distro['id']) or by_family.get(distro['family']) or ()
    for item in candidates:
        if item.startswith('/'):
            if Path(item).is_file():
                return item
        else:
            return item
    return 'start-here-kde-symbolic'


def resolve_look_and_feel(distro):
    candidates = ['org.kde.breeze.desktop']
    if distro['family'] == 'fedora':
        candidates.insert(0, 'org.fedoraproject.fedora.desktop')
    for pkg in candidates:
        if find_data_file(f'plasma/look-and-feel/{pkg}/metadata.json'):
            return pkg
    return 'org.kde.breeze.desktop'


def has_custom_ksplash(path):
    if not path.is_file():
        return False
    ini = configparser.RawConfigParser(delimiters=('=',))
    ini.optionxform = str
    try:
        ini.read(path)
    except configparser.Error:
        return False
    return bool(ini.get('KSplash', 'Theme', fallback='').strip())


def find_qdbus():
    for name in ('qdbus-qt6', 'qdbus6', '/usr/lib/qt6/bin/qdbus', '/usr/lib64/qt6/bin/qdbus'):
        found = shutil.which(name)
        if found:
            return found
    return None


def qdbus():
    found = find_qdbus()
    if found:
        return found
    raise RuntimeError('需要 Qt 6 的 qdbus（例如 qt6-qttools / qt6-tools / qdbus-qt6）。')


def glass_plugin():
    for name in ('qtpaths6', 'qtpaths-qt6'):
        if shutil.which(name):
            root = Path(run(name, '--query', 'QT_INSTALL_PLUGINS'))
            path = root / 'kwin/effects/plugins/glass.so'
            if path.is_file():
                return path
    return None


def adaptive_missing_deps():
    missing = []
    if not find_qdbus():
        missing.append('qdbus6/qdbus-qt6')
    for name in ('kscreen-doctor', 'kreadconfig6', 'plasma-apply-desktoptheme'):
        if not shutil.which(name):
            missing.append(name)
    if importlib.util.find_spec('PIL') is None:
        missing.append('Python Pillow')
    return missing


def fixed_assets():
    result = {name: ROOT / 'files' / name for name in PACKAGE_DIRS}
    for path in sorted((ROOT / 'files').rglob('*')):
        name = path.relative_to(ROOT / 'files').as_posix()
        if path.is_file() and not any(name.startswith(d + '/') for d in PACKAGE_DIRS):
            result[name] = path
    return result


def setting_files():
    root = ROOT / 'settings'
    return {'config/' + p.relative_to(root).as_posix(): p for p in sorted(root.rglob('*')) if p.is_file()}


def link_path(unit):
    return 'config/systemd/user/graphical-session.target.wants/' + unit


def destinations():
    return (set(fixed_assets()) | set(setting_files()) | set(PANEL_FILES)
            | {'data/icons/' + name for name in ICON_DIRS} | {link_path(u) for u in UNITS})


def location(dirs, name):
    base, rel = name.split('/', 1)
    return dirs[base] / rel


def copy_entry(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_symlink():
        dst.symlink_to(os.readlink(src))
    elif src.is_dir():
        shutil.copytree(src, dst, symlinks=True)
    else:
        shutil.copy2(src, dst)


def put_entry(src, dst):
    # The old entry stays recoverable until the prepared replacement is in place.
    if src is None and not os.path.lexists(dst):
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.kde-macos-', dir=dst.parent) as tmp:
        new, old = Path(tmp) / 'new', Path(tmp) / 'old'
        if src is not None:
            copy_entry(src, new)
        if os.path.lexists(dst):
            dst.rename(old)
        try:
            if src is not None:
                new.rename(dst)
        except BaseException:
            if os.path.lexists(old):
                old.rename(dst)
            raise


def state_root(dirs):
    return dirs['state'] / STATE_NAME


def find_backup(dirs, backup_id):
    for name in (STATE_NAME, LEGACY_STATE_NAME):
        candidate = dirs['state'] / name / 'backups' / backup_id
        if (candidate / 'backup.json').is_file():
            return candidate
    raise RuntimeError(f'未找到备份 {backup_id}（已检查 {STATE_NAME} 与 {LEGACY_STATE_NAME} 备份目录）。')


@contextlib.contextmanager
def locked(dirs):
    folder = state_root(dirs)
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (folder / 'restore.lock').open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def snapshot(dirs, names, action):
    base = state_root(dirs) / 'backups'
    base.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix=datetime.now().strftime('%Y%m%d-%H%M%S-') + action + '-', dir=base))
    names = sorted(names)
    present = []
    for name in names:
        path = location(dirs, name)
        if os.path.lexists(path):
            copy_entry(path, root / 'before' / name)
            present.append(name)
    record = {'roots': {k: str(v) for k, v in dirs.items()}, 'entries': names, 'present': present}
    (root / 'backup.json').write_text(json.dumps(record, indent=2))
    print('备份编号', root.name, flush=True)
    return root


def revert(dirs, root, only=None):
    record = json.loads((root / 'backup.json').read_text())
    if record['roots'] != {k: str(v) for k, v in dirs.items()}:
        raise RuntimeError('此备份属于另一套用户目录。请在创建备份时的账户及 XDG 环境下恢复。')
    names = list(record['entries'] if only is None else only)
    if not set(names) <= destinations() or not set(names) <= set(record['entries']):
        raise RuntimeError('备份清单含有当前项目无法识别的目标。')
    present = set(record['present'])
    for name in reversed(names):
        put_entry(root / 'before' / name if name in present else None, location(dirs, name))


def merged_ini(source, current, out, use_glass, distro, reset_splash):
    # Let KConfig preserve unrelated sections and its own escaping semantics.
    if source.name == 'ksplashrc' and not reset_splash and has_custom_ksplash(current):
        return False
    ini = configparser.RawConfigParser(delimiters=('=',))
    ini.optionxform = str
    ini.read(source)
    if source.name == 'kwinrc' and not use_glass:
        ini['Plugins'].update({'glassEnabled': 'false', 'blurEnabled': 'true'})
    if source.name == 'kdeglobals':
        ini['KDE']['LookAndFeelPackage'] = resolve_look_and_feel(distro)
    if source.name == 'ksplashrc' and distro['family'] == 'cachyos':
        if (find_data_file('plasma/look-and-feel/CachyOS-Nord/metadata.json')
                or find_data_file('plasma/ksplash/CachyOS-Nord/metadata.json')):
            ini['KSplash']['Theme'] = 'CachyOS-Nord'
    out.parent.mkdir(parents=True, exist_ok=True)
    if current.is_file():
        shutil.copy2(current, out)
    for group in ini.sections():
        groups = [arg for part in group.split('][') for arg in ('--group', part)]
        for key, value in ini.items(group):
            run('kwriteconfig6', '--file', str(out), *groups, '--key', key, value)
    return True


def prepare(dirs, temp, use_glass, no_adaptive, reset_splash, distro):
    if not shutil.which('kwriteconfig6'):
        raise RuntimeError('缺少 kwriteconfig6。请先安装 KDE Frameworks 6 的 KConfig 工具。')
    if use_glass and not glass_plugin():
        raise RuntimeError('未找到当前 Qt 6 插件目录下的 glass.so。请安装匹配的 KWin Glass，或省略 --glass 使用原生模糊。')
    missing_adaptive = adaptive_missing_deps()
    if no_adaptive:
        enable_adaptive = False
    elif use_glass:
        if missing_adaptive:
            raise RuntimeError('自适应服务缺少依赖：' + ', '.join(missing_adaptive))
        enable_adaptive = True
    else:
        enable_adaptive = not missing_adaptive
        if not enable_adaptive:
            print('提示：未启用壁纸自适应服务（缺少：' + ', '.join(missing_adaptive) + '），仍将写入静态外观。', flush=True)
    result = fixed_assets()
    for key in list(result):
        if key.startswith('bin/') and result[key] is not None and result[key].is_file():
            executable = temp / key
            executable.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(result[key], executable)
            executable.chmod(0o755)
            result[key] = executable
    for name, src in setting_files().items():
        out = temp / name
        if merged_ini(src, location(dirs, name), out, use_glass, distro, reset_splash):
            result[name] = out
    profile_key = 'data/konsole/LiquidGlass-Light.profile'
    if not Path('/usr/bin/zsh').is_file():
        profile = temp / profile_key
        profile.parent.mkdir(parents=True, exist_ok=True)
        text = result[profile_key].read_text().replace('Command=/usr/bin/zsh\n', '')
        profile.write_text(text)
        result[profile_key] = profile
    tarpath = ROOT / 'third-party/mactahoe-icons.tar.xz'
    digest = sha256_file(tarpath)
    if digest != (ROOT / 'third-party/mactahoe-icons.sha256').read_text().split()[0]:
        raise RuntimeError('MacTahoe 图标归档校验失败。')
    icons = temp / 'icons'
    with tarfile.open(tarpath) as archive:
        if hasattr(tarfile, 'data_filter'):
            archive.extractall(icons, filter='data')
        else:
            archive.extractall(icons)
    for name in ICON_DIRS:
        result['data/icons/' + name] = icons / name
    for unit in UNITS:
        key = link_path(unit)
        result[key] = None
        if enable_adaptive:
            link = temp / key
            link.parent.mkdir(parents=True, exist_ok=True)
            link.symlink_to('../' + unit)
            result[key] = link
    return result, enable_adaptive


def apply(dirs, use_glass, no_adaptive, reset_splash, distro):
    with tempfile.TemporaryDirectory(prefix='kde-macos-') as td:
        updates, enable_adaptive = prepare(dirs, Path(td), use_glass, no_adaptive, reset_splash, distro)
        backup = snapshot(dirs, updates, 'appearance')
        completed = []
        try:
            for name, source in updates.items():
                put_entry(source, location(dirs, name))
                completed.append(name)
        except BaseException:
            revert(dirs, backup, completed)
            raise
    mode_desc = 'KWin Glass' if use_glass else '原生 Blur'
    adapt_desc = '已启用壁纸明暗自适应' if enable_adaptive else '未启用壁纸自适应'
    print(f'外观已写入（{mode_desc}，{adapt_desc}）。登录 Plasma 后执行 python3 restore.py panels 预览面板变更。')


def normalize_wallpaper(value, fedora_wallpaper):
    if value:
        if value.startswith('file://'):
            return value
        path = Path(value).expanduser().resolve()
        if not path.exists():
            raise RuntimeError(f'壁纸路径不存在：{path}')
        uri = path.as_uri()
        return uri + '/' if path.is_dir() and not uri.endswith('/') else uri
    if fedora_wallpaper:
        if Path('/usr/share/wallpapers/F45/metadata.json').is_file():
            return 'file:///usr/share/wallpapers/F45/'
        raise RuntimeError('未找到 /usr/share/wallpapers/F45/metadata.json，请先安装 f45-backgrounds-kde。')
    return ''


def panels(dirs, write, screen, launcher_icon, wallpaper):
    call = [qdbus(), 'org.kde.plasmashell', '/PlasmaShell', 'org.kde.PlasmaShell.evaluateScript']
    script = (ROOT / 'layout/panels.js').read_text()
    def evaluate(apply_changes):
        options = {
            'apply': apply_changes,
            'screen': screen,
            'launcherIcon': launcher_icon,
            'wallpaper': wallpaper,
        }
        value = run(*call, 'var options = ' + json.dumps(options) + ';\n' + script)
        try:
            return json.loads(value)
        except ValueError as e:
            raise RuntimeError('Plasma 面板脚本返回：' + value[:1000]) from e
    plan = evaluate(False)
    print(json.dumps(plan, ensure_ascii=False, indent=2))
    if not write or plan['installed']:
        return
    backup = snapshot(dirs, PANEL_FILES, 'panels')
    try:
        print(json.dumps(evaluate(True), ensure_ascii=False, indent=2))
    except BaseException:
        print('面板备份', backup.name, '可在退出 Plasma 后回滚。', file=sys.stderr)
        raise


def gather_check(dirs, distro, launcher_override):
    pkg = DISTRO_PACKAGES.get(distro['family'], DISTRO_PACKAGES['unknown'])
    glass = glass_plugin()
    missing_adaptive = adaptive_missing_deps()
    maple = None
    if shutil.which('fc-match'):
        try:
            maple = run('fc-match', '-f', '%{family} | %{style}', 'Maple Mono NF CN')
        except subprocess.SubprocessError:
            maple = None
    return {
        'distro': distro,
        'package_manager': pkg['package_manager'],
        'install_cmd': pkg['install_cmd'],
        'glass_hint': pkg['glass_hint'],
        'running_as_root': os.geteuid() == 0,
        'session_type': os.environ.get('XDG_SESSION_TYPE', ''),
        'config_dir': str(dirs['config']),
        'backup_dir': str(state_root(dirs) / 'backups'),
        'commands': {
            'kwriteconfig6': shutil.which('kwriteconfig6'),
            'kreadconfig6': shutil.which('kreadconfig6'),
            'kscreen-doctor': shutil.which('kscreen-doctor'),
            'plasma-apply-desktoptheme': shutil.which('plasma-apply-desktoptheme'),
            'qdbus': find_qdbus(),
            'fc-match': shutil.which('fc-match'),
        },
        'pillow_installed': importlib.util.find_spec('PIL') is not None,
        'adaptive_ready': not missing_adaptive,
        'adaptive_missing': missing_adaptive,
        'glass_plugin': str(glass) if glass else None,
        'launcher_icon': resolve_launcher_icon(launcher_override, distro),
        'look_and_feel': resolve_look_and_feel(distro),
        'maple_font_match': maple,
        'f45_wallpaper_available': Path('/usr/share/wallpapers/F45/metadata.json').is_file(),
    }


def report(dirs, distro, launcher_override, as_json):
    data = gather_check(dirs, distro, launcher_override)
    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    print('发行版', f"{distro['pretty_name']} (id={distro['id']}, family={distro['family']})")
    if data['running_as_root']:
        print('警告', '当前为 root，请切换到普通桌面用户执行')
    print('配置目录', data['config_dir'])
    print('启动器图标', data['launcher_icon'])
    print('基础全局主题', data['look_and_feel'])
    for label, key in [('配置写入', 'kwriteconfig6'), ('配置读取', 'kreadconfig6'),
                       ('Qt 6 D-Bus', 'qdbus'), ('屏幕查询', 'kscreen-doctor'), ('字体查询', 'fc-match')]:
        print(label, data['commands'][key] or '缺少 ' + key)
    print('壁纸自适应', '就绪' if data['adaptive_ready'] else '缺少：' + ', '.join(data['adaptive_missing']))
    print('KWin Glass', data['glass_plugin'] or '未发现，可使用原生模糊')
    if data['maple_font_match']:
        print('Maple 字体匹配到', data['maple_font_match'])
    print('推荐依赖命令', data['install_cmd'])
    print('备份位置', data['backup_dir'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', type=Path, help='将文件恢复到独立目录中进行演练')
    sub = parser.add_subparsers(dest='mode')

    cp = sub.add_parser('check', help='读取发行版、依赖、图标与备份位置')
    cp.add_argument('--json', action='store_true', help='输出结构化 JSON（便于 Agent 解析）')
    cp.add_argument('--launcher-icon', help='预览自定义启动器图标值')

    ap = sub.add_parser('apply', help='写入外观与所选特效')
    mode_group = ap.add_mutually_exclusive_group()
    mode_group.add_argument('--glass', action='store_true', help='强制启用第三方 KWin Glass（需要已安装 glass.so）')
    mode_group.add_argument('--auto', action='store_true', help='自动检测：存在 glass.so 则用 Glass，否则用原生模糊')
    ap.add_argument('--no-adaptive', action='store_true', help='不启用壁纸明暗自适应 systemd 用户服务')
    ap.add_argument('--reset-splash', action='store_true', help='覆盖现有 ksplashrc（默认保留发行版原生启动画面）')

    pp = sub.add_parser('panels', help='在目标 Plasma 会话中预览当前屏幕面板')
    pp.add_argument('--apply', action='store_true', help='备份并替换目标屏幕面板')
    pp.add_argument('--screen', type=int, default=0, help='目标 Plasma 屏幕编号，默认 0')
    pp.add_argument('--launcher-icon', help='自定义 Kickoff 启动器图标名或绝对路径（默认自动识别发行版 Logo）')
    wall_group = pp.add_mutually_exclusive_group()
    wall_group.add_argument('--wallpaper', help='可选：将目标屏幕壁纸设置为指定本地路径或 file:// URI')
    wall_group.add_argument('--fedora-wallpaper', action='store_true', help='可选：在安装了 F45 壁纸包的系统上应用 F45 壁纸')

    rb = sub.add_parser('rollback', help='在退出 Plasma 后恢复指定的备份')
    rb.add_argument('backup', help='命令打印的备份编号')

    args = parser.parse_args()
    dirs = directories(args.target)
    distro = read_os_release()

    if args.mode in (None, 'check'):
        report(dirs, distro, getattr(args, 'launcher_icon', None), getattr(args, 'json', False))
        return
    if os.geteuid() == 0 and not args.target:
        raise RuntimeError('请勿以 root 运行此脚本；请使用普通桌面用户账户执行。')
    if args.mode == 'panels' and args.target:
        parser.error('panels 只能操作当前用户的 Plasma 会话。')
    if args.mode == 'panels':
        launcher_icon = resolve_launcher_icon(args.launcher_icon, distro)
        wallpaper = normalize_wallpaper(args.wallpaper, args.fedora_wallpaper)
        if not args.apply:
            panels(dirs, False, args.screen, launcher_icon, wallpaper)
            return
        with locked(dirs):
            panels(dirs, True, args.screen, launcher_icon, wallpaper)
        return
    with locked(dirs):
        if args.mode == 'apply':
            use_glass = True if args.glass else (glass_plugin() is not None if args.auto else False)
            apply(dirs, use_glass, args.no_adaptive, args.reset_splash, distro)
        else:
            if not args.backup or Path(args.backup).name != args.backup or args.backup in ('.', '..'):
                parser.error('请指定单个备份编号。')
            revert(dirs, find_backup(dirs, args.backup))
            print('已恢复备份', args.backup)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, tarfile.TarError, subprocess.SubprocessError) as exc:
        print('操作失败', str(exc), getattr(exc, 'stderr', '') or '', file=sys.stderr)
        sys.exit(1)
