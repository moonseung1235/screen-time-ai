import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:google_sign_in/google_sign_in.dart';

import 'api_client.dart';
import 'auth_store.dart';
import 'config.dart';
import 'dashboard_screen.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  bool _loading = false;
  String? _error;

  final _google = GoogleSignIn(
    scopes: const ['email'],
    serverClientId: AppConfig.googleClientId.isEmpty ? null : AppConfig.googleClientId,
  );

  Future<void> _signIn() async {
    setState(() {
      _loading = true;
      _error = null;
    });

    try {
      final account = await _google.signIn();
      if (account == null) throw Exception('Sign-in cancelled');

      final auth = await account.authentication;
      final idToken = auth.idToken;
      if (idToken == null) throw Exception('Missing idToken');

      final res = await ApiClient.postJson('/auth/google', {
        'id_token': idToken,
        'device_label': AppConfig.deviceLabel,
      });
      if (res.statusCode != 200) {
        throw Exception('auth failed: ${res.statusCode} ${res.body}');
      }

      final decoded = jsonDecode(res.body) as Map<String, dynamic>;
      final token = decoded['access_token'] as String;
      await AuthStore.saveToken(token);

      if (!mounted) return;
      Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const DashboardScreen()));
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('로그인')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text('Google로 로그인합니다.'),
            const SizedBox(height: 12),
            if (_error != null) Text(_error!, style: const TextStyle(color: Colors.red)),
            const SizedBox(height: 12),
            ElevatedButton(
              onPressed: _loading ? null : _signIn,
              child: const Text('Google Sign-In'),
            ),
          ],
        ),
      ),
    );
  }
}

