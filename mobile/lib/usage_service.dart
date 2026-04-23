import 'package:usage_stats/usage_stats.dart';

class UsageService {
  static Future<bool> ensurePermission() async {
    final granted = await UsageStats.checkUsagePermission() ?? false;
    if (granted) return true;
    await UsageStats.grantUsagePermission();
    return await UsageStats.checkUsagePermission() ?? false;
  }

  static Future<List<UsageInfo>> queryAppUsage({required DateTime start, required DateTime end}) async {
    // Note: plugin returns UsageInfo list aggregated for the range.
    final stats = await UsageStats.queryUsageStats(start.millisecondsSinceEpoch, end.millisecondsSinceEpoch);
    return stats ?? <UsageInfo>[];
  }
}

