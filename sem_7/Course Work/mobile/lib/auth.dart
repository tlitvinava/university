import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'api.dart';

class AuthService extends ChangeNotifier {
  final ApiClient api = ApiClient();
  bool initializing = true;
  String? _token;
  Map<String, dynamic>? user;

  bool get isLoggedIn => _token != null;
  bool get isAdmin => user?['role'] == 'admin';
  int? get userId => user?['user_id'] as int?;

  Future<void> init() async {
    final prefs = await SharedPreferences.getInstance();
    _token = prefs.getString('token');
    if (_token != null) {
      api.token = _token;
      try {
        user = await api.get('/auth/me');
      } catch (_) {
        _token = null;
        user = null;
      }
    }
    initializing = false;
    notifyListeners();
  }

  Future<void> _persist(String token, Map<String, dynamic> u) async {
    _token = token;
    user = u;
    api.token = token;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('token', token);
    notifyListeners();
  }

  Future<void> login(String login, String password) async {
    final data = await api.post('/auth/login', {'login': login, 'password': password});
    await _persist(data['token'] as String, data['user'] as Map<String, dynamic>);
  }

  Future<void> register(Map<String, dynamic> payload) async {
    final data = await api.post('/auth/register', payload);
    await _persist(data['token'] as String, data['user'] as Map<String, dynamic>);
  }

  Future<void> refreshMe() async {
    if (_token == null) return;
    user = await api.get('/auth/me');
    notifyListeners();
  }

  Future<void> logout() async {
    _token = null;
    user = null;
    api.token = null;
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove('token');
    notifyListeners();
  }
}
