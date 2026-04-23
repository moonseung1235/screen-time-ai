class UsageDaily {
  final DateTime date;
  final String packageName;
  final int totalMs;

  UsageDaily({required this.date, required this.packageName, required this.totalMs});

  factory UsageDaily.fromJson(Map<String, dynamic> json) {
    return UsageDaily(
      date: DateTime.parse(json['date'] as String),
      packageName: json['package_name'] as String,
      totalMs: json['total_ms'] as int,
    );
  }
}

