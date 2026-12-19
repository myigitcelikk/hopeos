// HopeOS düzeni: üstte ince bar (HopeOS + sistem tepsisi), altta ortalanmış dock.
var desk = desktops()[0];
desk.wallpaperPlugin = "org.kde.color";
desk.currentConfigGroup = ["Wallpaper", "org.kde.color", "General"];
desk.writeConfig("Color", "255,255,255");

var top = new Panel;
top.location = "top";
top.height = 30;
top.addWidget("org.kde.plasma.kickoff");
top.addWidget("org.kde.plasma.panelspacer");
top.addWidget("org.kde.plasma.systemtray");
top.addWidget("org.kde.plasma.digitalclock");

var dock = new Panel;
dock.location = "bottom";
dock.height = 72;
dock.lengthMode = "fit";
dock.alignment = "center";
dock.floating = true;
var tasks = dock.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", [
  "applications:com.brave.Browser.desktop",
  "applications:org.kde.dolphin.desktop",
  "applications:hope.desktop"
]);
