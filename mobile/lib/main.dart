import 'package:flutter/material.dart';

import 'auth_store.dart';
import 'dashboard_screen.dart';
import 'login_screen.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final token = await AuthStore.readToken();
  runApp(App(initialRoute: token == null ? const LoginScreen() : const DashboardScreen()));
}

class App extends StatelessWidget {
  final Widget initialRoute;
  const App({super.key, required this.initialRoute});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'AI Screentime MVP',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.indigo),
        useMaterial3: true,
      ),
      home: initialRoute,
    );
  }
}

