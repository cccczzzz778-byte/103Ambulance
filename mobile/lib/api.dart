import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

class ApiException implements Exception {
  final String message;
  ApiException(this.message);
  @override String toString() => message;
}

class Api {
  // Android emulator: http://10.0.2.2:8000/api/v1
  // Real telefon: server LAN yoki HTTPS domenini yozing.
  static String baseUrl = 'http://10.0.2.2:8000/api/v1';
  static String? token;

  static Future<void> init() async {
    final p = await SharedPreferences.getInstance();
    token = p.getString('token');
    baseUrl = p.getString('base_url') ?? baseUrl;
  }

  static Future<void> setBaseUrl(String value) async {
    baseUrl = value.replaceAll(RegExp(r'/$'), '');
    final p = await SharedPreferences.getInstance();
    await p.setString('base_url', baseUrl);
  }

  static Map<String,String> get headers => {
    'Content-Type':'application/json',
    if(token != null) 'Authorization':'Bearer $token',
  };

  static Future<dynamic> _request(String method, String path, {Object? body}) async {
    final uri = Uri.parse('$baseUrl$path');
    late http.Response r;
    if (method == 'GET') r = await http.get(uri, headers: headers);
    else if (method == 'POST') r = await http.post(uri, headers: headers, body: body == null ? null : jsonEncode(body));
    else if (method == 'PUT') r = await http.put(uri, headers: headers, body: body == null ? null : jsonEncode(body));
    else throw ApiException('Noma’lum HTTP metod');
    dynamic data;
    try { data = r.body.isEmpty ? {} : jsonDecode(r.body); } catch (_) { data = {'detail':r.body}; }
    if (r.statusCode >= 300) throw ApiException(data is Map ? (data['detail']?.toString() ?? 'Server xatosi') : 'Server xatosi');
    return data;
  }

  static Future<Map<String,dynamic>> login(String username, String password) async {
    final data = await _request('POST','/auth/login',body:{'username':username,'password':password}) as Map<String,dynamic>;
    token = data['access_token'] as String;
    final p = await SharedPreferences.getInstance();
    await p.setString('token',token!);
    return Map<String,dynamic>.from(data['user'] as Map);
  }

  static Future<void> logout() async {
    token = null;
    final p = await SharedPreferences.getInstance();
    await p.remove('token');
  }

  static Future<Map<String,dynamic>> me() async => Map<String,dynamic>.from(await _request('GET','/auth/me') as Map);
  static Future<List<dynamic>> calls() async => List<dynamic>.from(await _request('GET','/calls') as List);
  static Future<List<dynamic>> facilities() async => List<dynamic>.from(await _request('GET','/facilities') as List);

  static Future<void> status(int callId, String status, {int? facilityId}) async {
    await _request('POST','/calls/$callId/status',body:{'status':status,'facility_id':facilityId});
  }

  static Future<void> clinical(int callId, Map<String,dynamic> values) async {
    await _request('PUT','/calls/$callId/clinical',body:values);
  }

  static Future<void> location(int brigadeId, double lat, double lon, {double? speedKmh, double? heading, double? accuracyM, int? callId}) async {
    await _request('POST','/brigades/$brigadeId/location',body:{'lat':lat,'lon':lon,'speed_kmh':speedKmh,'heading':heading,'accuracy_m':accuracyM,'call_id':callId});
  }
}
