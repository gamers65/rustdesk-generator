from pathlib import Path
import json,re
cfg=Path('custom-config/update.json')
if cfg.is_file():
    meta=json.loads(cfg.read_text())
    if meta:
        assert set(meta)=={'pub','base','serial','channel'}
        assert meta['base']=='https://mesh.itdistr.ru/api/custom-client/releases/'
        assert re.fullmatch('[a-f0-9]{64}',meta['channel'])
        assert re.fullmatch('[A-Za-z0-9+/]{43}=',meta['pub'])
        assert type(meta['serial']) is int
        main=Path('flutter/lib/main.dart')
        text=main.read_text(encoding='utf-8')
        assert text.count('runApp(App());')==2
        main.write_text("import 'profile_update.dart';\n"+text.replace('runApp(App());','runApp(App());\n  startProfileUpdates();'),encoding='utf-8')
        code=Path(__file__).with_name('profile-update.dart').read_text(encoding='utf-8')
        spec=Path('flutter/pubspec.yaml')
        s=spec.read_text(encoding='utf-8')
        version=re.search(r'^version:\s*(\d+\.\d+\.\d+)',s,re.M).group(1)
        main.with_name('profile_update.dart').write_text(code.replace('__META__',json.dumps(meta)).replace('__VERSION__',version),encoding='utf-8')
        def button(page,anchor,widget):
            path=main.parent/page
            body=path.read_text(encoding='utf-8')
            assert body.count(anchor)==1, page
            body=body.replace(anchor,widget+anchor)
            path.write_text("import '../../profile_update.dart' show checkProfileUpdates;\n"+body,encoding='utf-8')
        button('desktop/pages/desktop_setting_page.dart',
               "              SelectionArea(\n                  child: Text('${translate('Build Date')}: $buildDate')",
               "              TextButton(onPressed: checkProfileUpdates, child: const Text('Проверить обновления')),\n")
        button('mobile/pages/settings_page.dart',
               '            SettingsTile(\n                title: Text(translate("Build Date")),',
               "            SettingsTile(title: const Text('Проверить обновления'), leading: const Icon(Icons.system_update), onPressed: (_) => checkProfileUpdates()),\n")
        assert '\ndependencies:\n' in s
        spec.write_text(s.replace('\ndependencies:\n','\ndependencies:\n  cryptography: ^2.7.0\n'),encoding='utf-8')
        print('Profile update verification enabled')
