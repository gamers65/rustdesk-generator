import 'dart:async';
import 'dart:convert';
import 'package:cryptography/cryptography.dart';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:url_launcher/url_launcher.dart';
import 'common.dart' show globalKey;

const _meta = __META__;
bool _active = false;
void startProfileUpdates() {
  if (_active) return;
  _active = true;
  Timer(const Duration(seconds: 25), _check);
  Timer.periodic(const Duration(hours: 12), (_) => _check());
}
Future<void> _check() async {
  try {
    if (WidgetsBinding.instance.lifecycleState != AppLifecycleState.resumed) return;
    final channel = _meta['channel'] as String;
    final url = Uri.parse((_meta['base'] as String) + channel);
    if (url.scheme != 'https') return;
    final response = await http.get(url).timeout(const Duration(seconds: 12));
    if (response.statusCode != 200 || response.bodyBytes.length > 8192) return;
    final envelope = jsonDecode(utf8.decode(response.bodyBytes));
    if (envelope['payload'] == null) return;
    final bytes = base64Decode(envelope['payload']);
    final sig = Signature(base64Decode(envelope['signature']),publicKey:
      SimplePublicKey(base64Decode(_meta['pub'] as String),type: KeyPairType.ed25519));
    if (!await Ed25519().verify(bytes,signature:sig)) return;
    final data = jsonDecode(utf8.decode(bytes));
    if (data['channel'] != channel || data['serial'] <= _meta['serial']) return;
    final id = data['id'] as String;
    if (!RegExp(r'^[0-9a-f-]{36}$').hasMatch(id)) return;
    final ctx = globalKey.currentState?.overlay?.context;
    if (ctx == null || WidgetsBinding.instance.lifecycleState != AppLifecycleState.resumed) return;
    final open = await showDialog<bool>(context:ctx,builder:(c)=>AlertDialog(
      title:const Text('Доступно обновление'),
      content:SingleChildScrollView(child:SelectableText("${data['file']}\nСборка от ${DateTime.fromMillisecondsSinceEpoch(data['serial']).toLocal().toString().split('.')[0]}\n\nSHA-256\n${data['sha256']}\n\nОткрыть ссылку для скачивания в браузере?")),
      actions:[
        TextButton(onPressed:()=>Navigator.pop(c,false),child:const Text('Позже')),
        TextButton(onPressed:()=>Navigator.pop(c,true),child:const Text('Скачать')),
      ]));
    if(open==true) await launchUrl(Uri.parse('$url/$id'),mode:LaunchMode.externalApplication);
  } catch (_) { /* An unavailable update feed must not interrupt a session. */ }
}
