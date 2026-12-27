from pathlib import Path
import os, re

def patch(path, pairs):
    p=Path(path)
    text=p.read_text(encoding="utf-8")
    for old,new in pairs:
        if old not in text: raise RuntimeError(f"{path}: missing {old}")
        text=text.replace(old,new)
    p.write_text(text,encoding="utf-8")

app="RDESK"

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
patch("flutter/lib/desktop/pages/desktop_home_page.dart", [
    ("      if (bind.isCustomClient())\n        Align(\n          alignment: Alignment.center,\n          child: loadPowered(context),\n        ),\n","")])
patch("flutter/lib/common.dart", [("final name = bind.mainGetAppNameSync();","const name = 'RDESK';")])
patch("flutter/lib/main.dart", [(": bind.mainGetAppNameSync(),",": 'RDESK',")])
patch("flutter/lib/mobile/pages/home_page.dart", [("Text(bind.mainGetAppNameSync())","Text('RDESK')")])
for page in ("desktop/pages/desktop_setting_page","mobile/pages/settings_page"):
    patch("flutter/lib/"+page+".dart", [("translate('About RustDesk')", "translate('About RustDesk').replaceAll(bind.mainGetAppNameSync(), 'RDESK').replaceAll('RustDesk','RDESK')")])

# Embed the same defaults as the signed profile before native compilation.
import base64, json
from urllib.parse import urlsplit

def embed_server():
    profile = json.loads(base64.b64decode(Path("custom-config/custom.txt").read_bytes())[64:])
    settings = {**profile.get("default-settings", {}), **profile.get("override-settings", {})}
    address = settings["custom-rendezvous-server"]
    key = settings["key"]
    api = settings["api-server"].rstrip("/")
    if not re.fullmatch(r"[a-zA-Z0-9.-]+(?::[0-9]+)?", address):
        raise ValueError("Invalid rendezvous host")
    host = urlsplit("//" + address)
    port = 21116 if host.port is None else host.port
    if not 3 <= port <= 65532 or len(base64.b64decode(key, validate=True)) != 32:
        raise ValueError("Invalid port or public key")
    if not re.fullmatch(r"https://[a-zA-Z0-9.-]+(?::[0-9]+)?(?:/[\w./-]*)?", api):
        raise ValueError("Invalid API URL")
    config = Path("libs/hbb_common/src/config.rs")
    common = Path("src/common.rs")
    for path, replacements in [
        (config, [('"rs-ny.rustdesk.com"', json.dumps(host.hostname)),
                  ('"OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw="', json.dumps(key))] +
                 [(f"pub const {name}_PORT: i32 = {21116+i};", f"pub const {name}_PORT: i32 = {port+i};")
                  for i,name in enumerate(("RENDEZVOUS","RELAY","WS_RENDEZVOUS","WS_RELAY"))]),
        (common, [('"https://admin.rustdesk.com".to_owned()', json.dumps(api)+'.to_owned()')])
    ]:
        source = path.read_text(encoding="utf-8")
        for old,new in replacements:
            if source.count(old) != 1:
                raise RuntimeError(f"Unexpected RustDesk defaults in {path}")
            source = source.replace(old,new)
        path.write_text(source, encoding="utf-8")
    print("Native RustDesk server defaults verified")

embed_server()

# Add a browser-safe alias without changing the app/service identity.
import sys
target = sys.argv[1] if len(sys.argv) > 1 else 'windows'
patch('flutter/lib/common.dart', [
    ('if (args[0].startsWith(bind.mainUriPrefixSync())) {',
     'if (args[0].startsWith(bind.mainUriPrefixSync()) || args[0].startsWith("rdesk://")) {'),
    ('List<String>? urlLinkToCmdArgs(Uri uri) {', '''List<String>? urlLinkToCmdArgs(Uri uri) {
  // The RDESK browser alias only accepts device actions, never configuration or credentials.
  if (uri.scheme == 'rdesk' &&
      (!const {'connect', 'file-transfer', 'view-camera', 'terminal', 'terminal-admin',
               'port-forward', 'rdp'}.contains(uri.authority) ||
       uri.hasQuery || uri.hasFragment ||
       !RegExp(r'^/[a-zA-Z0-9][a-zA-Z0-9_-]*$').hasMatch(uri.path))) {
    return null;
  }''')])
patch('flutter/lib/models/model.dart', [
    ('if (url.startsWith(bind.mainUriPrefixSync()) &&',
     'if ((url.startsWith(bind.mainUriPrefixSync()) || url.startsWith("rdesk://")) &&')])
if target == 'android':
    scheme = '<data android:scheme="rustdesk" />'
    patch('flutter/android/app/src/main/AndroidManifest.xml', [
        (scheme, scheme + '\n                <data android:scheme="rdesk" />')])
elif target == 'macos':
    patch('flutter/macos/Runner/Info.plist', [
        ('<key>CFBundleURLSchemes</key>\n\t\t\t<array>',
         '<key>CFBundleURLSchemes</key>\n\t\t\t<array>\n\t\t\t\t<string>rdesk</string>')])
elif target == 'windows':
    win = Path('src/platform/windows.rs')
    source = win.read_text(encoding='utf-8')
    # Reuse the upstream quoted command and literal batch %1 handling.
    prefix = r'    reg add HKEY_CLASSES_ROOT\\{ext} '
    start = source.index(prefix)
    block = source[start:source.index('\n',source.index(r'\\shell\\open\\command /f /ve',start))]
    assert '%%1' in block and 'URL Protocol' in block and '{nested_exe}' in block
    alias = block.replace('{ext}', 'rdesk')
    remove = r'    reg delete HKEY_CLASSES_ROOT\\{ext} /f'
    patch(win, [
        (block, block + '\n' + alias),
        ('{rename_exe}\n{remove_meta_toml}', '{rename_exe}\n' +
         alias.replace('{nested_exe}', '{rdesk_exe}') + '\n{remove_meta_toml}'),
        ('remove_meta_toml = remove_meta_toml_cmd(is_msi.unwrap_or(true), &path),',
         'rdesk_exe = escape_nested_cmd_ampersands(&exe),\n        remove_meta_toml = remove_meta_toml_cmd(is_msi.unwrap_or(true), &path),'),
        (remove, remove + '\n' + r'    reg query HKEY_CLASSES_ROOT\\rdesk\\shell\\open\\command /ve | findstr /I /L /C:\"{app_name}.exe\" >nul && reg delete HKEY_CLASSES_ROOT\\rdesk /f')])
    regs = Path('res/msi/Package/Components/Regs.wxs')
    xml = regs.read_text(encoding='utf-8')
    # Each alias lives in the same installer component as its original value.
    for suffix in ('', r'\shell\open\command'):
        key = '<RegistryKey Root="HKCR" Key="$(var.ProductLower)' + suffix + '">'
        start = xml.index(key)
        entry = xml[start:xml.index('</RegistryKey>',start)+len('</RegistryKey>')]
        patch(regs, [(entry, entry + '\n\t\t\t\t' + entry.replace('$(var.ProductLower)', 'rdesk'))])
else:
    raise ValueError('Unknown RDESK platform')
