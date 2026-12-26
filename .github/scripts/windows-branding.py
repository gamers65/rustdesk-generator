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
            text = text.replace(old, new.replace("RDESK_ITDISTR", app))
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

    # Keep notices accessible even in the incoming-only edition without Settings.
    import re
    sha = os.environ["GITHUB_SHA"]
    assert re.fullmatch("[0-9a-f]{40}", sha)
    common = Path("flutter/lib/common.dart")
    body = common.read_text(encoding="utf-8")
    start = body.index("Widget loadPowered(BuildContext context) {")
    end = body.index("\n}", start) + 2
    widget = r"""
Widget loadPowered(BuildContext context) {
  return InkWell(
    onTap: () {
      showDialog<void>(
        context: context,
        builder: (ctx) => AlertDialog(
          title: const Text('Лицензия и исходный код'),
          content: SizedBox(width: 520, child: SingleChildScrollView(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              const SelectableText('RustDesk · Copyright © 2026 Purslane Tech Pte. Ltd.\n'
                'RDESK_ITDISTR · изменения и оформление © 2026 ITDISTR.RU\n'
                'Изменено 26.12.2026. Программа распространяется без гарантий. '
                'Вы можете изменять и распространять её на условиях GNU AGPL v3.'),
              TextButton(onPressed: () { launchUrl(Uri.parse('https://github.com/gamers65/rustdesk-generator/blob/__REV__/ITDISTR-SOURCE.md')); },
                child: const Text('Исходный код и инструкции по сборке')),
              const ExpansionTile(title: Text('GNU AGPL v3'), children: [
                SelectableText(r'''__LICENSE__''')
              ])
            ]),
          )),
          actions: [TextButton(onPressed: () => Navigator.of(ctx).pop(), child: const Text('Закрыть'))],
        ),
      );
    },
    child: const Padding(padding: EdgeInsets.symmetric(vertical: 5),
      child: Text('Лицензия и исходный код', style: TextStyle(fontSize: 12, decoration: TextDecoration.underline))),
  );
}
"""
    licence = Path("LICENCE").read_text(encoding="utf-8")
    assert "'''" not in licence
    common.write_text(body[:start] + widget.replace("RDESK_ITDISTR", app).replace("__REV__",sha).replace("__LICENSE__",licence) + body[end:], encoding="utf-8")
    patch("flutter/lib/desktop/pages/desktop_setting_page.dart", [
        ("launchUrlString('https://rustdesk.com');", "launchUrlString('https://itdistr.ru/');"),
        ("              Container(\n                decoration: const BoxDecoration(color: Color(0xFF2c8cff)),",
         "              loadPowered(context),\n              Container(\n                decoration: const BoxDecoration(color: Color(0xFF007BFF)),"),
        (r"Purslane Tech Pte. Ltd.\n$license",r"ITDISTR.RU — модификации и оформление\n$license")])
