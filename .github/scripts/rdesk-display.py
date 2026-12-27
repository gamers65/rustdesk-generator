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
# Keep only read-only About accessible when full settings are disabled.
patch("flutter/lib/desktop/pages/desktop_tab_page.dart", [
    ("tail: Offstage(\n                offstage: bind.isIncomingOnly() || bind.isDisableSettings(),",
     "tail: (bind.isIncomingOnly() || bind.isDisableSettings()) ? IconButton(icon: const Icon(Icons.info_outline), tooltip: 'О приложении', onPressed: () => showRdeskAbout(context)) : Offstage(\n                offstage: false,")])
with Path("flutter/lib/desktop/pages/desktop_setting_page.dart").open("a",encoding="utf-8") as out:
    out.write('''
void showRdeskAbout(BuildContext context) {
  showDialog<void>(context:context,builder:(ctx)=>AlertDialog(
    content:const SizedBox(width:560,height:420,child:_About()),
    actions:[TextButton(onPressed:()=>Navigator.of(ctx).pop(),child:const Text('Закрыть'))]));
}
''')
