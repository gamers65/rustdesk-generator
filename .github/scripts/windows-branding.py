from pathlib import Path
import base64, json, os, shutil
root = Path("custom-config")
ico = root / "logos/icon.ico"
if ico.is_file():
    for target in ("res/icon.ico", "flutter/windows/runner/resources/app_icon.ico", "res/msi/Package/Resources/icon.ico"):
        shutil.copyfile(ico, target)
payload = base64.b64decode((root / "custom.txt").read_bytes())[64:]
if json.loads(payload).get("app-name") == "RDESK_ITDISTR":
    def patch(path, pairs):
        p = Path(path)
        text = p.read_text(encoding="utf-8")
        for old, new in pairs:
            if old not in text:
                raise ValueError(f"{path}: missing {old}")
            text = text.replace(old, new)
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
