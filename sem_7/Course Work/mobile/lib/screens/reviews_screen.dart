import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../auth.dart';
import '../util.dart';

class ReviewsTab extends StatefulWidget {
  const ReviewsTab({super.key});

  @override
  State<ReviewsTab> createState() => _ReviewsTabState();
}

class _ReviewsTabState extends State<ReviewsTab> {
  Future<dynamic>? _future;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future ??= context.read<AuthService>().api.get('/reviews/pending');
  }

  void _refresh() {
    setState(() {
      _future = context.read<AuthService>().api.get('/reviews/pending');
    });
  }

  Future<void> _review(Map<String, dynamic> r, String decision) async {
    String? comment;
    if (decision == 'rejected') {
      final ctrl = TextEditingController();
      comment = await showDialog<String>(
        context: context,
        builder: (ctx) => AlertDialog(
          title: const Text('Комментарий к отказу'),
          content: TextField(controller: ctrl),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Отмена')),
            FilledButton(onPressed: () => Navigator.pop(ctx, ctrl.text.trim()), child: const Text('OK')),
          ],
        ),
      );
      if (comment == null) return;
    }
    try {
      await context.read<AuthService>().api.post('/reviews/reports/${i(r['report_id'])}', {
        'decision': decision,
        'comment': comment,
      });
      _refresh();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString())));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder(
      future: _future,
      builder: (context, snap) {
        if (snap.connectionState == ConnectionState.waiting) {
          return const Center(child: CircularProgressIndicator());
        }
        if (snap.hasError) {
          return Center(child: Text('Ошибка: ${snap.error}'));
        }
        final reports = (snap.data as List?) ?? [];
        if (reports.isEmpty) {
          return const Center(child: Text('Нет отчётов, ожидающих проверки'));
        }
        return ListView.builder(
          padding: const EdgeInsets.all(16),
          itemCount: reports.length,
          itemBuilder: (context, index) {
            final r = reports[index] as Map<String, dynamic>;
            return Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('${s(r['author_login'])} → ${s(r['task_title'])}',
                        style: Theme.of(context).textTheme.titleMedium),
                    Text('Цель: ${s(r['goal_title'])}',
                        style: const TextStyle(fontSize: 12, color: Colors.grey)),
                    const SizedBox(height: 8),
                    Text(s(r['content'])),
                    const SizedBox(height: 12),
                    Row(
                      children: [
                        Expanded(
                          child: FilledButton.icon(
                            onPressed: () => _review(r, 'approved'),
                            icon: const Icon(Icons.check),
                            label: const Text('Подтвердить'),
                          ),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: OutlinedButton.icon(
                            onPressed: () => _review(r, 'rejected'),
                            icon: const Icon(Icons.close),
                            label: const Text('Отклонить'),
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            );
          },
        );
      },
    );
  }
}
