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
    patch("flutter/lib/models/native_model.dart", "customClientConfig: '',", "customClientConfig: isAndroid ? await rootBundle.loadString('assets/databk.txt') : '',")
for image in assets.glob("*.png"):
    shutil.copyfile(image, Path("flutter/assets") / image.name)
if data.get("app-name") == "RDESK_ITDISTR":
    if osname == "android":
        patch("flutter/android/app/src/main/AndroidManifest.xml", 'android:label="RustDesk"', 'android:label="RDESK_ITDISTR"')
        patch("flutter/android/app/src/main/res/values/strings.xml", '>RustDesk<', '>RDESK_ITDISTR<')
        for p in Path("flutter/android/app/src/main/res").glob("mipmap-*/ic_launcher*.png"):
            shutil.copyfile(assets / "icon.png", p)
    else:
        patch("flutter/macos/Runner/Info.plist", '<key>CFBundleName</key>', '<key>CFBundleDisplayName</key><string>RDESK_ITDISTR</string><key>CFBundleName</key>')
        for p in Path("flutter/macos").rglob("AppIcon.appiconset/*.png"):
            subprocess.run(["sips","-z",*subprocess.check_output(["sips","-g","pixelHeight","-g","pixelWidth",str(p)],text=True).split()[2::2],str(assets/"icon.png"),"--out",str(p)],check=True)
