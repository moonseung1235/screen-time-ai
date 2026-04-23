import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class AuthStore {
  static const _storage = FlutterSecureStorage();
  static const _kAccessToken = 'access_token';

  static Future<void> saveToken(String token) => _storage.write(key: _kAccessToken, value: token);

  static Future<String?> readToken() => _storage.read(key: _kAccessToken);

  static Future<void> clear() => _storage.delete(key: _kAccessToken);
}

