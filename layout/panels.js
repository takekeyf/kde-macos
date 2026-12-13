// Executed by Plasma's scripting API. restore.py supplies the options object.
(function () {
    var target = options.screen;
    var launcherIcon = options.launcherIcon || 'start-here-kde-symbolic';
    var targetWallpaper = options.wallpaper || '';
    var shortName = 'org.kde.plasma.';
    var layouts = [
        {edge: 'top', height: 34, length: 'fill', widgets: [
            'local.v06.activeapp', shortName + 'panelspacer', shortName + 'digitalclock',
            shortName + 'panelspacer', shortName + 'systemmonitor.net', shortName + 'systemtray']},
        {edge: 'bottom', height: 68, length: 'fit', widgets: [
            shortName + 'kickoff', shortName + 'icontasks']}
    ];
    var settings = {};
    settings[shortName + 'systemmonitor.net'] = {
        Appearance: {chartFace: 'local.netspeed.compact'},
        SensorLabels: {'network/all/download': '↓', 'network/all/upload': '↑'}
    };
    settings[shortName + 'digitalclock'] = {Appearance: {
        autoFontAndSize: false, dateDisplayFormat: 'BesideTime', fontFamily: 'Maple Mono NF CN',
        fontSize: 10, fontWeight: 500, showDate: true}};
    settings[shortName + 'kickoff'] = {General: {icon: launcherIcon}};
    settings[shortName + 'icontasks'] = {General: {iconSpacing: 0}};

    var screens = [];
    for (var i = 0; i < screenCount; i++) {
        var rect = screenGeometry(i);
        screens.push({screen: i, x: rect.x, y: rect.y, width: rect.width, height: rect.height});
    }
    if (target < 0 || target >= screens.length) {
        throw new Error('目标屏幕不存在。可选屏幕 ' + JSON.stringify(screens));
    }
    var existing = panels().filter(function (p) { return p.screen === target; });
    function ordered(p) { return p.widgets().sort(function (a, b) { return a.index - b.index; }); }
    function names(p) { return ordered(p).map(function (w) { return w.type; }); }
    function configMatches(widget) {
        var groups = settings[widget.type] || {};
        return Object.keys(groups).every(function (group) {
            widget.currentConfigGroup = [group];
            return Object.keys(groups[group]).every(function (key) {
                return String(widget.readConfig(key, '')) === String(groups[group][key]);
            });
        });
    }
    function matches(p, spec) {
        return p.location === spec.edge && p.height === spec.height && p.lengthMode === spec.length &&
            p.alignment === 'center' && p.hiding === 'dodgewindows' && p.offset === 0 &&
            p.floating && p.opacity === 'translucent' &&
            JSON.stringify(names(p)) === JSON.stringify(spec.widgets) && ordered(p).every(configMatches);
    }
    var matched = existing.length === 2 && layouts.every(function (spec) {
        return existing.some(function (panel) { return matches(panel, spec); });
    });
    var desktop = desktopForScreen(target);
    function stripSlash(value) { return String(value || '').replace(/\/+$/, ''); }
    function wallpaperMatches() {
        if (!targetWallpaper) { return true; }
        if (!desktop || desktop.wallpaperPlugin !== 'org.kde.image') { return false; }
        desktop.currentConfigGroup = ['Wallpaper', 'org.kde.image', 'General'];
        return stripSlash(desktop.readConfig('Image', '')) === stripSlash(targetWallpaper);
    }
    var useWallpaper = !wallpaperMatches();
    var summary = {
        screen: target, screens: screens, launcherIcon: launcherIcon,
        installed: matched && !useWallpaper,
        panels: existing.map(function (p) { return {edge: p.location, height: p.height, widgets: names(p)}; }),
        planned: matched ? [] : layouts,
        setWallpaper: useWallpaper ? targetWallpaper : null
    };
    if (!options.apply || summary.installed) {
        print(JSON.stringify(summary));
        return;
    }
    if (useWallpaper && !desktop) { throw new Error('目标屏幕尚无桌面容器。'); }
    var created = [];
    try {
        if (!matched) {
            layouts.forEach(function (spec) {
                var p = new Panel();
                created.push(p);
                p.screen = target;
                p.location = spec.edge;
                p.height = spec.height;
                p.lengthMode = spec.length;
                p.alignment = 'center';
                p.offset = 0;
                p.floating = true;
                p.opacity = 'translucent';
                p.hiding = 'dodgewindows';
                var widgets = spec.widgets.map(function (type) {
                    if (knownWidgetTypes.indexOf(type) < 0) { throw new Error('缺少小部件 ' + type); }
                    var w = p.addWidget(type);
                    if (!w || w.type !== type) { throw new Error('无法添加小部件 ' + type); }
                    var groups = settings[type] || {};
                    Object.keys(groups).forEach(function (group) {
                        w.currentConfigGroup = [group];
                        Object.keys(groups[group]).forEach(function (key) { w.writeConfig(key, groups[group][key]); });
                    });
                    return w;
                });
                // Move each applet to the front after Plasma has created every slot.
                widgets.reverse().forEach(function (w) { w.index = 0; });
                if (p.screen !== target) { throw new Error('新面板未出现在选定的屏幕上。'); }
            });
        }
        if (useWallpaper) {
            desktop.wallpaperPlugin = 'org.kde.image';
            desktop.currentConfigGroup = ['Wallpaper', 'org.kde.image', 'General'];
            desktop.writeConfig('Image', targetWallpaper);
        }
    } catch (error) {
        created.forEach(function (p) { p.remove(); });
        throw error;
    }
    if (!matched) { existing.forEach(function (p) { p.remove(); }); }
    print(JSON.stringify({
        applied: true, screen: target, launcherIcon: launcherIcon,
        panelsCreated: created.length, wallpaperChanged: useWallpaper
    }));
})();
