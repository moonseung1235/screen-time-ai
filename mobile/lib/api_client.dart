import 'dart:convert';

import 'package:http/http.dart' as http;

import 'auth_store.dart';
import 'config.dart';

class ApiClient {
  static Uri _uri(String path, [Map<String, String>? query]) {
    return Uri.parse('${AppConfig.backendBaseUrl}$path').replace(queryParameters: query);
  }

  static Future<http.Response> postJson(String path, Map<String, dynamic> body) async {
    final token = await AuthStore.readToken();
    return http.post(
      _uri(path),
      headers: {
        'Content-Type': 'application/json',
        if (token != null) 'Authorization': 'Bearer $token',
      },
      body: jsonEncode(body),
    );
  }

  static Future<http.Response> get(String path, [Map<String, String>? query]) async {
    final token = await AuthStore.readToken();
    return http.get(
      _uri(path, query),
      headers: {
        if (token != null) 'Authorization': 'Bearer $token',
      },
    );
  }
}

