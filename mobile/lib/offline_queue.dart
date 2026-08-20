import 'dart:convert';
import 'package:shared_preferences/shared_preferences.dart';
import 'api.dart';

class OfflineQueue {
  static const _key = 'offline_ops';

  static Future<List<Map<String,dynamic>>> _load() async {
    final p = await SharedPreferences.getInstance();
    final raw = p.getStringList(_key) ?? [];
    return raw.map((x)=>Map<String,dynamic>.from(jsonDecode(x))).toList();
  }

  static Future<void> addStatus(int callId, String status, {int? facilityId}) async {
    final p = await SharedPreferences.getInstance();
    final raw = p.getStringList(_key) ?? [];
    raw.add(jsonEncode({'type':'status','call_id':callId,'status':status,'facility_id':facilityId}));
    await p.setStringList(_key, raw);
  }

  static Future<int> sync() async {
    final ops = await _load();
    final pending = <String>[];
    var sent = 0;
    for (final op in ops) {
      try {
        if (op['type'] == 'status') {
          await Api.status(op['call_id'] as int, op['status'] as String, facilityId: op['facility_id'] as int?);
          sent++;
        }
      } catch (_) {
        pending.add(jsonEncode(op));
      }
    }
    final p = await SharedPreferences.getInstance();
    await p.setStringList(_key,pending);
    return sent;
  }
}
