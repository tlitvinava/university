String fmtDate(Object? v) {
  if (v == null) return '';
  final d = DateTime.tryParse(v.toString());
  if (d == null) return v.toString();
  final local = d.toLocal();
  String two(int n) => n.toString().padLeft(2, '0');
  return '${two(local.day)}.${two(local.month)}.${local.year} ${two(local.hour)}:${two(local.minute)}';
}

String fmtDateShort(Object? v) {
  if (v == null) return '';
  final d = DateTime.tryParse(v.toString());
  if (d == null) return v.toString();
  final local = d.toLocal();
  String two(int n) => n.toString().padLeft(2, '0');
  return '${two(local.day)}.${two(local.month)}.${local.year}';
}

String s(Object? v) => v?.toString() ?? '';

int i(Object? v) => v is int ? v : int.tryParse(v?.toString() ?? '') ?? 0;

double d(Object? v) => v is num ? v.toDouble() : double.tryParse(v?.toString() ?? '') ?? 0.0;
