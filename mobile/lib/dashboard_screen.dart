import 'dart:convert';

import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';

import 'api_client.dart';
import 'config.dart';
import 'models.dart';
import 'usage_service.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  bool _loading = false;
  String? _error;
  List<UsageDaily> _days = const [];

  @override
  void initState() {
    super.initState();
    _refresh();
  }

  Future<void> _refresh() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final res = await ApiClient.get('/usage/summary', {'range': '7d'});
      if (res.statusCode != 200) {
        throw Exception('summary failed: ${res.statusCode} ${res.body}');
      }
      final decoded = jsonDecode(res.body) as Map<String, dynamic>;
      final list = (decoded['days'] as List<dynamic>).cast<Map<String, dynamic>>();
      setState(() {
        _days = list.map(UsageDaily.fromJson).toList();
      });
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      setState(() => _loading = false);
    }
  }

  Future<void> _collectAndUpload() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final ok = await UsageService.ensurePermission();
      if (!ok) throw Exception('Usage permission not granted');

      final end = DateTime.now();
      final start = end.subtract(const Duration(days: 1));
      final stats = await UsageService.queryAppUsage(start: start, end: end);

      final events = <Map<String, dynamic>>[];
      for (final s in stats) {
        final pkg = s.packageName;
        final totalMs = int.tryParse(s.totalTimeInForeground ?? '0') ?? 0;
        if (pkg == null || pkg.isEmpty) continue;
        if (totalMs <= 0) continue;
        events.add({
          'package_name': pkg,
          'start_ts': start.toUtc().toIso8601String(),
          'end_ts': end.toUtc().toIso8601String(),
          'duration_ms': totalMs,
        });
      }

      final res = await ApiClient.postJson('/usage/events:batch', {
        'device_label': AppConfig.deviceLabel,
        'events': events,
      });
      if (res.statusCode != 200) {
        throw Exception('upload failed: ${res.statusCode} ${res.body}');
      }
      await _refresh();
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final byDay = <DateTime, int>{};
    for (final d in _days) {
      final key = DateTime(d.date.year, d.date.month, d.date.day);
      byDay[key] = (byDay[key] ?? 0) + d.totalMs;
    }
    final sortedDays = byDay.keys.toList()..sort();

    final spots = <FlSpot>[];
    for (var i = 0; i < sortedDays.length; i++) {
      final ms = byDay[sortedDays[i]] ?? 0;
      spots.add(FlSpot(i.toDouble(), ms / 60000.0));
    }

    return Scaffold(
      appBar: AppBar(
        title: const Text('대시보드'),
        actions: [
          IconButton(
            onPressed: _loading ? null : _refresh,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (_error != null)
              Text(
                _error!,
                style: const TextStyle(color: Colors.red),
              ),
            SizedBox(
              height: 220,
              child: LineChart(
                LineChartData(
                  titlesData: const FlTitlesData(show: false),
                  lineBarsData: [
                    LineChartBarData(
                      spots: spots,
                      isCurved: true,
                      dotData: const FlDotData(show: false),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),
            ElevatedButton.icon(
              onPressed: _loading ? null : _collectAndUpload,
              icon: const Icon(Icons.upload),
              label: const Text('어제 사용량 수집 후 업로드'),
            ),
            const SizedBox(height: 8),
            Expanded(
              child: ListView.builder(
                itemCount: _days.length,
                itemBuilder: (context, i) {
                  final d = _days[i];
                  final mins = (d.totalMs / 60000).round();
                  return ListTile(
                    dense: true,
                    title: Text(d.packageName),
                    subtitle: Text(d.date.toIso8601String().substring(0, 10)),
                    trailing: Text('$mins min'),
                  );
                },
              ),
            ),
          ],
        ),
      ),
    );
  }
}

