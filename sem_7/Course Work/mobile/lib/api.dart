import 'dart:convert';

import 'package:http/http.dart' as http;

class ApiException implements Exception {
  final int statusCode;
  final String message;

  ApiException(this.statusCode, this.message);

  @override
  String toString() => message;
}

/// Простой HTTP-клиент к REST API Uply.
/// Адрес сервера задаётся при сборке/запуске: --dart-define=API_URL=http://127.0.0.1:8000
class ApiClient {
  static const String baseUrl = String.fromEnvironment(
    'API_URL',
    defaultValue: 'http://127.0.0.1:8000',
  );

  String? token;

  Map<String, String> get _headers => {
        'Content-Type': 'application/json',
        if (token != null) 'Authorization': 'Bearer $token',
      };

  Future<dynamic> _request(String method, String path, [Object? body]) async {
    final uri = Uri.parse('$baseUrl$path');
    final headers = _headers;
    http.Response resp;
    switch (method) {
      case 'GET':
        resp = await http.get(uri, headers: headers);
        break;
      case 'POST':
        resp = await http.post(uri,
            headers: headers, body: body == null ? null : jsonEncode(body));
        break;
      case 'PUT':
        resp = await http.put(uri,
            headers: headers, body: body == null ? null : jsonEncode(body));
        break;
      case 'PATCH':
        resp = await http.patch(uri,
            headers: headers, body: body == null ? null : jsonEncode(body));
        break;
      case 'DELETE':
        resp = await http.delete(uri, headers: headers);
        break;
      default:
        throw ApiException(500, 'Неизвестный метод');
    }

    final text = resp.body.isEmpty ? '' : utf8.decode(resp.bodyBytes);
    dynamic json;
    try {
      json = text.isEmpty ? null : jsonDecode(text);
    } catch (_) {
      json = text;
    }

    if (resp.statusCode >= 200 && resp.statusCode < 300) {
      return json;
    }
    final msg = (json is Map && json['detail'] != null)
        ? json['detail'].toString()
        : 'Ошибка ${resp.statusCode}';
    throw ApiException(resp.statusCode, msg);
  }

  Future<dynamic> get(String path) => _request('GET', path);
  Future<dynamic> post(String path, [Object? body]) => _request('POST', path, body);
  Future<dynamic> put(String path, Object body) => _request('PUT', path, body);
  Future<dynamic> patch(String path, Object body) => _request('PATCH', path, body);
  Future<dynamic> delete(String path) => _request('DELETE', path);
}
