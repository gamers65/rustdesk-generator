from pathlib import Path
import base64, json, shutil, sys, subprocess
cfg = Path('custom-config/custom.txt')
assert cfg.stat().st_size > 64
data = json.loads(base64.b64decode(cfg.read_bytes())[64:])
assets = Path('custom-config/logos')
osname = sys.argv[1]
def patch(path, old, new):
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    if old not in text: raise RuntimeError(path + ": source changed")
    p.write_text(text.replace(old, new), encoding="utf-8")
if osname == "android":
    settings = 'flutter/lib/mobile/pages/settings_page.dart'
    patch(settings, """                onPressed: (context) async {
                  await launchUrl(Uri.parse(url));
                },
                title: Text('${translate('Version')}: $version'),
                value: Padding(
                  padding: EdgeInsets.symmetric(vertical: 8),
                  child: Text('rustdesk.com',
                      style: TextStyle(
                        decoration: TextDecoration.underline,
                      )),
                ),
""", "                title: Text('${translate('Version')}: $version'),\n")
    patch(settings, """        InkWell(
            onTap: () async {
              const url = 'https://rustdesk.com/';
              await launchUrl(Uri.parse(url));
            },
            child: Padding(
              padding: EdgeInsets.symmetric(vertical: 8),
              child: Text('rustdesk.com',
                  style: TextStyle(
                    decoration: TextDecoration.underline,
                  )),
            )),
""", '')
    patch(settings, "const url = 'https://rustdesk.com/';\n", '')
    patch("flutter/lib/models/native_model.dart", "customClientConfig: '',", "customClientConfig: isAndroid ? await rootBundle.loadString('assets/databk.txt') : '',")
for image in assets.glob("*.png"):
    shutil.copyfile(image, Path("flutter/assets") / image.name)
if data.get("app-name") in ("RDESK_ITDISTR","SPP_RDESK"):
    import runpy
    runpy.run_path(str(Path(__file__).with_name("rdesk-display.py")))
    if osname == "android":
        patch("flutter/android/app/src/main/AndroidManifest.xml", 'android:label="RustDesk"', 'android:label="RDESK"')
        patch("flutter/android/app/src/main/res/values/strings.xml", '>RustDesk<', '>RDESK<')
        for p in Path("flutter/android/app/src/main/res").glob("mipmap-*/ic_launcher*.png"):
            shutil.copyfile(assets / "icon.png", p)
        # Adaptive masks clip a full-bleed foreground. Place the logo in the inner 56%.
        res=Path("flutter/android/app/src/main/res")
        draw=res/"drawable-v26"
        draw.mkdir(exist_ok=True)
        (draw/"rdesk_foreground.xml").write_text(
            '<inset xmlns:android="http://schemas.android.com/apk/res/android" android:drawable="@mipmap/ic_launcher_foreground" android:inset="22%" />', encoding="utf-8")
        for xml in (res/"mipmap-anydpi-v26").glob("ic_launcher*.xml"):
            patch(str(xml),"@mipmap/ic_launcher_foreground","@drawable/rdesk_foreground")
    else:
        patch("flutter/macos/Runner/Info.plist", '<key>CFBundleName</key>', '<key>CFBundleDisplayName</key><string>RDESK</string><key>CFBundleName</key>')
        patch("flutter/macos/Runner/Info.plist", "<key>CFBundleName</key>\n\t<string>$(PRODUCT_NAME)</string>", "<key>CFBundleName</key>\n\t<string>RDESK</string>")
        for p in Path("flutter/macos").rglob("AppIcon.appiconset/*.png"):
            subprocess.run(["sips","-z",*subprocess.check_output(["sips","-g","pixelHeight","-g","pixelWidth",str(p)],text=True).split()[2::2],str(assets/"icon.png"),"--out",str(p)],check=True)
