from pathlib import Path
import base64, json, os, shutil
root = Path("custom-config")
payload = base64.b64decode((root / "custom.txt").read_bytes())[64:]
config = json.loads(payload)
app = config.get("app-name")
if app == "SPP_RDESK":
    assets = Path(__file__).parent / "spp"
    logos = root / "logos"
    logos.mkdir(exist_ok=True)
    incoming = config.get("conn-type") == "incoming"
    locked = config.get("disable-settings") == "Y"
    profile = "disable_all" if incoming else ("disable_settings" if locked else "enable_settings")
    logo = assets / ("icon.png" if incoming else "logo.png")
    if not (root / "profile-assets").exists():
        for filename in ("logo.png", "logo_light.png", "logo_dark.png"):
            shutil.copyfile(logo, logos / filename)
        for filename in ("icon.png", "icon.ico"):
            shutil.copyfile(assets / filename, logos / filename)
    with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as f:
        f.write("SPP_PROFILE=" + profile + "\n")
    print("Selected SPP artwork:", profile)
ico = root / "logos/icon.ico"
if ico.is_file():
    for target in ("res/icon.ico", "flutter/windows/runner/resources/app_icon.ico"):
        shutil.copyfile(ico, target)
if app in ("RDESK_ITDISTR", "SPP_RDESK"):
    with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as f:
        f.write("BRAND_APP=" + app + "\n")
    def patch(path, pairs):
        p = Path(path)
        text = p.read_text(encoding="utf-8")
        for old, new in pairs:
            if old not in text:
                raise ValueError(f"{path}: missing {old}")
            text = text.replace(old, new.replace("RDESK_ITDISTR", "RDESK"))
        p.write_text(text, encoding="utf-8")
    patch("libs/portable/build.rs", [('res.set_icon("../../res/icon.ico")',
        'res.set_icon("../../res/icon.ico").set("CompanyName", "ITDISTR.RU").set("ProductName", "RDESK_ITDISTR").set("FileDescription", "RDESK_ITDISTR")')])
    patch("flutter/windows/runner/Runner.rc", [
        ('"CompanyName", "Purslane Tech Pte. Ltd."', '"CompanyName", "ITDISTR.RU"'),
        ('"ProductName", "RustDesk"', '"ProductName", "RDESK_ITDISTR"'),
        ('"FileDescription", "RustDesk Remote Desktop"', '"FileDescription", "RDESK_ITDISTR"')])
    patch("res/msi/preprocess.py", [
        ('"https://github.com/rustdesk/rustdesk/issues/"', '"https://itdistr.ru/pages/versions.html"'),
        ('"https://github.com/rustdesk/rustdesk"', '"https://itdistr.ru/"')])
    with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as f:
        f.write("ITDISTR_BUILD=true\n")

    import runpy
    runpy.run_path(str(Path(__file__).with_name("rdesk-display.py")))

    patch("res/msi/Package/Package.wxs", [('<Package Name="$(var.Product)"', '<Package Name="RDESK"')])
    patch("res/msi/Package/Components/RustDesk.wxs", [('Name="!(loc.SC_Client)"','Name="RDESK"')])
