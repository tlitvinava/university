import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../auth.dart';
import '../util.dart';
import 'goal_form_screen.dart';
import 'roadmap_screen.dart';

class GoalsTab extends StatefulWidget {
  const GoalsTab({super.key});

  @override
  State<GoalsTab> createState() => _GoalsTabState();
}

class _GoalsTabState extends State<GoalsTab> {
  Future<dynamic>? _future;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future ??= context.read<AuthService>().api.get('/goals');
  }

  void _refresh() {
    setState(() {
      _future = context.read<AuthService>().api.get('/goals');
    });
  }

  Future<void> _create() async {
    final created = await Navigator.of(context).push(
      MaterialPageRoute(builder: (_) => const GoalFormScreen()),
    );
    if (created == true) _refresh();
  }

  Future<void> _openGoal(Map<String, dynamic> goal) async {
    final changed = await Navigator.of(context).push(
      MaterialPageRoute(builder: (_) => RoadmapScreen(goal: goal)),
    );
    if (changed == true) _refresh();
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
          return Center(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text('Ошибка: ${snap.error}'),
                TextButton(onPressed: _refresh, child: const Text('Повторить')),
              ],
            ),
          );
        }
        final goals = (snap.data as List?) ?? [];
        return Scaffold(
          floatingActionButton: FloatingActionButton(
            onPressed: _create,
            child: const Icon(Icons.add),
          ),
          body: goals.isEmpty
              ? const _Empty()
              : RefreshIndicator(
                  onRefresh: () async => _refresh(),
                  child: ListView.separated(
                    padding: const EdgeInsets.all(16),
                    itemCount: goals.length,
                    separatorBuilder: (_, __) => const SizedBox(height: 12),
                    itemBuilder: (context, index) => _GoalCard(
                      goal: goals[index] as Map<String, dynamic>,
                      onTap: () => _openGoal(goals[index] as Map<String, dynamic>),
                    ),
                  ),
                ),
        );
      },
    );
  }
}

class _Empty extends StatelessWidget {
  const _Empty();

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.flag_outlined, size: 64, color: Colors.grey),
          const SizedBox(height: 12),
          const Text('Пока нет целей'),
          const SizedBox(height: 4),
          const Text('Нажмите «+», чтобы создать первую цель'),
        ],
      ),
    );
  }
}

class _GoalCard extends StatelessWidget {
  final Map<String, dynamic> goal;
  final VoidCallback onTap;

  const _GoalCard({required this.goal, required this.onTap});

  @override
  Widget build(BuildContext context) {
    final status = s(goal['status']);
    final progress = d(goal['progress']);
    final statusColor = switch (status) {
      'completed' => Colors.green,
      'abandoned' => Colors.grey,
      _ => const Color(0xFF6C63FF),
    };
    return Card(
      child: InkWell(
        borderRadius: BorderRadius.circular(12),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(goal['title'] ?? '',
                        style: Theme.of(context).textTheme.titleMedium),
                  ),
                  Chip(
                    label: Text(goal['category_name'] ?? 'Без категории'),
                    visualDensity: VisualDensity.compact,
                  ),
                ],
              ),
              if (goal['description'] != null && goal['description'].toString().isNotEmpty)
                Padding(
                  padding: const EdgeInsets.only(top: 4),
                  child: Text(goal['description'].toString(),
                      maxLines: 2, overflow: TextOverflow.ellipsis),
                ),
              const SizedBox(height: 12),
              LinearProgressIndicator(value: progress / 100, minHeight: 6, color: statusColor),
              const SizedBox(height: 8),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text('Прогресс: ${progress.toStringAsFixed(0)}%'),
                  Text(goal['deadline'] != null ? 'до ${fmtDateShort(goal['deadline'])}' : ''),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
