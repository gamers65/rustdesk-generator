import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:cryptography/cryptography.dart';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:path_provider/path_provider.dart';
import 'package:url_launcher/url_launcher.dart';
import 'common.dart' show globalKey;

const _meta = __META__;
const _version = '__VERSION__';
final _updates = _ProfileUpdates();
void startProfileUpdates() => _updates.start();
Future<void> checkProfileUpdates() => _updates.check(manual: true);

class _ProfileUpdates with WidgetsBindingObserver {
  bool started = false, busy = false, pending = false;
  Timer? resumeTimer;
  DateTime? lastPrompt;
  int? lastSerial;
  bool get foreground =>
      WidgetsBinding.instance.lifecycleState == AppLifecycleState.resumed;

  void start() {
    if (started) return;
    started = true;
    WidgetsBinding.instance.addObserver(this);
    Timer(const Duration(seconds: 5), () {
      // Ignore the initial resumed event while Flutter is starting.
      pending = true;
      check();
    });
    Timer.periodic(const Duration(hours: 1), (_) => check());
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    resumeTimer?.cancel();
    if (pending && state == AppLifecycleState.resumed) {
      resumeTimer = Timer(const Duration(milliseconds: 750), () => check());
    }
  }

  Future<void> logFailure(String stage, Object error) async {
    // Do not write URLs, response bodies, IDs or credentials.
    final line = '${DateTime.now().toUtc().toIso8601String()} '
        'RDESK $_version update: $stage (${error.runtimeType})';
    debugPrint(line);
    try {
      final dir = await getApplicationSupportDirectory();
      await dir.create(recursive: true);
      final file = File('${dir.path}/rdesk-updates.log');
      final rotate = await file.exists() && (await file.length()) > 262144;
      await file.writeAsString('$line\n',
          mode: rotate ? FileMode.write : FileMode.append, flush: true);
    } catch (e) {
      debugPrint('Update log unavailable: ${e.runtimeType}');
    }
  }

  Future<bool> dialog(String title, String body, {bool download = false}) async {
    if (!foreground) return false;
    final ctx = globalKey.currentState?.overlay?.context;
    if (ctx == null) throw StateError('Navigator unavailable');
    return await showDialog<bool>(
      context: ctx,
      builder: (c) => AlertDialog(
        title: Text(title),
        content: SingleChildScrollView(child: SelectableText(body)),
        actions: [
          TextButton(onPressed: () => Navigator.pop(c, false),
              child: Text(download ? 'Позже' : 'OK')),
          if (download)
            TextButton(onPressed: () => Navigator.pop(c, true),
                child: const Text('Скачать')),
        ],
      ),
    ) ?? false;
  }

  Future<void> check({bool manual = false}) async {
    if (!foreground || busy) return;
    busy = true;
    var stage = 'request';
    try {
      final channel = _meta['channel'] as String;
      final url = Uri.parse((_meta['base'] as String) + channel);
      if (url.scheme != 'https') throw const FormatException();
      final response = await http.get(url).timeout(const Duration(seconds: 12));
      stage = 'HTTP ${response.statusCode}';
      if (response.statusCode != 200 || response.bodyBytes.length > 8192) {
        throw const FormatException();
      }
      stage = 'manifest';
      final envelope = jsonDecode(utf8.decode(response.bodyBytes)) as Map;
      if (!envelope.containsKey('payload')) throw const FormatException();
      if (envelope['payload'] == null) {
        if (manual) await dialog('Обновления не опубликованы', 'Текущая версия: $_version');
        return;
      }
      stage = 'signature';
      final bytes = base64Decode(envelope['payload']);
      final sig = Signature(base64Decode(envelope['signature']), publicKey:
          SimplePublicKey(base64Decode(_meta['pub'] as String), type: KeyPairType.ed25519));
      if (!await Ed25519().verify(bytes, signature: sig)) throw const FormatException();
      stage = 'release';
      final data = jsonDecode(utf8.decode(bytes)) as Map;
      final serial = data['serial'] as int;
      final id = data['id'] as String;
      final sha = data['sha256'] as String;
      final file = data['file'] as String;
      if (data['channel'] != channel || !RegExp(r'^[0-9a-f-]{36}$').hasMatch(id) ||
          !RegExp(r'^[a-fA-F0-9]{64}$').hasMatch(sha)) throw const FormatException();
      final available = RegExp(r'^rustdesk-(\d+\.\d+\.\d+)(?:-|\.)').firstMatch(file)?.group(1);
      if (available == null) throw const FormatException();
      stage = 'dialog';
      if (!_isNewerRelease(available, serial)) {
        if (manual) await dialog('Нет новых обновлений', 'Текущая версия: $_version\nОпубликована: $available');
        return;
      }
      if (!foreground) return;
      if (!manual && lastSerial == serial && lastPrompt != null &&
          DateTime.now().difference(lastPrompt!) < const Duration(hours: 1)) return;
      final open = await dialog('Доступно обновление',
          'Текущая версия: $_version\nДоступная версия: $available\n'
          'Сборка от ${DateTime.fromMillisecondsSinceEpoch(serial).toLocal().toString().split(".")[0]}\n\n'
          '$file\nSHA-256\n$sha\n\nОткрыть ссылку для скачивания в браузере?',
          download: true);
      lastSerial = serial;
      lastPrompt = DateTime.now();
      stage = 'download';
      if (open && !await launchUrl(Uri.parse('$url/$id'), mode: LaunchMode.externalApplication)) {
        throw StateError('Browser unavailable');
      }
    } catch (error) {
      await logFailure(stage, error);
      if ((manual || stage == 'download') && foreground) {
        try {
          await dialog('Ошибка обновления', 'Текущая версия: $_version\n'
              'Не удалось ${stage == "download" ? "открыть ссылку" : "проверить обновления"}. '
              'Повторите попытку позже. Код: $stage');
        } catch (e) { await logFailure('dialog', e); }
      }
    } finally {
      busy = false;
    }
  }

  bool _isNewerRelease(String available, int serial) {
    final current = _version.split('.').map(int.parse).toList();
    final remote = available.split('.').map(int.parse).toList();
    for (var i = 0; i < 3; i++) {
      if (current[i] != remote[i]) return remote[i] > current[i];
    }
    // A lower version can be rebuilt after a higher one was published.
    return serial > (_meta['serial'] as int);
  }
}
