import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../auth.dart';
import '../util.dart';

class AdminTab extends StatelessWidget {
  const AdminTab({super.key});

  @override
  Widget build(BuildContext context) {
    return DefaultTabController(
      length: 4,
      child: Scaffold(
        appBar: AppBar(
          title: const Text('Администрирование'),
          bottom: const TabBar(
            isScrollable: true,
            tabs: [
              Tab(text: 'Пользователи'),
              Tab(text: 'Аудит'),
              Tab(text: 'Категории'),
              Tab(text: 'Статистика'),
            ],
          ),
        ),
        body: const TabBarView(
          children: [
            _UsersView(),
            _AuditView(),
            _CategoriesView(),
            _StatsView(),
          ],
        ),
      ),
    );
  }
}

class _UsersView extends StatefulWidget {
  const _UsersView();

  @override
  State<_UsersView> createState() => _UsersViewState();
}

class _UsersViewState extends State<_UsersView> {
  Future<dynamic>? _future;

  @override
  void initState() {
    super.initState();
    _future = context.read<AuthService>().api.get('/admin/users');
  }

  void _refresh() {
    setState(() {
      _future = context.read<AuthService>().api.get('/admin/users');
    });
  }

  Future<void> _setActive(int id, bool active) async {
    try {
      await context.read<AuthService>().api.patch('/admin/users/$id', {'is_active': active});
      _refresh();
    } catch (e) {
      _snack(e.toString());
    }
  }

  Future<void> _setRole(int id, String role) async {
    try {
      await context.read<AuthService>().api.patch('/admin/users/$id', {'role': role});
      _refresh();
    } catch (e) {
      _snack(e.toString());
    }
  }

  void _snack(String msg) =>
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));

  @override
  Widget build(BuildContext context) {
    return FutureBuilder(
      future: _future,
      builder: (context, snap) {
        if (snap.connectionState == ConnectionState.waiting) {
          return const Center(child: CircularProgressIndicator());
        }
        if (snap.hasError) return Center(child: Text('Ошибка: ${snap.error}'));
        final users = (snap.data as List?) ?? [];
        return ListView.separated(
          padding: const EdgeInsets.all(16),
          itemCount: users.length,
          separatorBuilder: (_, __) => const Divider(height: 1),
          itemBuilder: (context, index) {
            final u = users[index] as Map<String, dynamic>;
            return ListTile(
              title: Text('${s(u['login'])} (${s(u['email'])})'),
              subtitle: Text('Рейтинг: ${i(u['rating'])} · Роль: ${s(u['role'])}'),
              trailing: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  DropdownButton<String>(
                    value: s(u['role']),
                    items: const ['guest', 'user', 'admin']
                        .map((r) => DropdownMenuItem(value: r, child: Text(r)))
                        .toList(),
                    onChanged: (v) => _setRole(i(u['user_id']), v!),
                  ),
                  IconButton(
                    tooltip: u['is_active'] == true ? 'Заблокировать' : 'Разблокировать',
                    icon: Icon(
                      u['is_active'] == true ? Icons.block : Icons.check_circle,
                      color: u['is_active'] == true ? Colors.red : Colors.green,
                    ),
                    onPressed: () => _setActive(i(u['user_id']), u['is_active'] != true),
                  ),
                ],
              ),
            );
          },
        );
      },
    );
  }
}

class _AuditView extends StatefulWidget {
  const _AuditView();

  @override
  State<_AuditView> createState() => _AuditViewState();
}

class _AuditViewState extends State<_AuditView> {
  Future<dynamic>? _future;

  @override
  void initState() {
    super.initState();
    _future = context.read<AuthService>().api.get('/admin/audit?limit=100');
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder(
      future: _future,
      builder: (context, snap) {
        if (snap.connectionState == ConnectionState.waiting) {
          return const Center(child: CircularProgressIndicator());
        }
        if (snap.hasError) return Center(child: Text('Ошибка: ${snap.error}'));
        final events = (snap.data as List?) ?? [];
        return ListView.separated(
          padding: const EdgeInsets.all(16),
          itemCount: events.length,
          separatorBuilder: (_, __) => const Divider(height: 1),
          itemBuilder: (context, index) {
            final e = events[index] as Map<String, dynamic>;
            return ListTile(
              leading: const Icon(Icons.history),
              title: Text('${s(e['code'])} — ${s(e['entity_name'])}#${s(e['entity_id'])}'),
              subtitle: Text('${s(e['login'] ?? '—')} · ${fmtDate(e['created_at'])}'),
              onTap: () => _showDiff(context, e),
            );
          },
        );
      },
    );
  }

  void _showDiff(BuildContext context, Map<String, dynamic> e) {
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(s(e['code'])),
        content: SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('До:', style: TextStyle(fontWeight: FontWeight.bold)),
              Text(e['old_data']?.toString() ?? '—'),
              const SizedBox(height: 8),
              const Text('После:', style: TextStyle(fontWeight: FontWeight.bold)),
              Text(e['new_data']?.toString() ?? '—'),
            ],
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Закрыть')),
        ],
      ),
    );
  }
}

class _CategoriesView extends StatefulWidget {
  const _CategoriesView();

  @override
  State<_CategoriesView> createState() => _CategoriesViewState();
}

class _CategoriesViewState extends State<_CategoriesView> {
  Future<dynamic>? _future;

  @override
  void initState() {
    super.initState();
    _future = context.read<AuthService>().api.get('/goals/categories');
  }

  void _refresh() {
    setState(() {
      _future = context.read<AuthService>().api.get('/goals/categories');
    });
  }

  Future<void> _add() async {
    final ctrl = TextEditingController();
    final name = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Новая категория'),
        content: TextField(controller: ctrl, autofocus: true),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Отмена')),
          FilledButton(onPressed: () => Navigator.pop(ctx, ctrl.text.trim()), child: const Text('OK')),
        ],
      ),
    );
    if (name == null || name.isEmpty) return;
    try {
      await context.read<AuthService>().api.post('/admin/categories', {'name': name});
      _refresh();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString())));
      }
    }
  }

  Future<void> _delete(int id) async {
    try {
      await context.read<AuthService>().api.delete('/admin/categories/$id');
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
        if (snap.hasError) return Center(child: Text('Ошибка: ${snap.error}'));
        final cats = (snap.data as List?) ?? [];
        return Scaffold(
          floatingActionButton: FloatingActionButton(onPressed: _add, child: const Icon(Icons.add)),
          body: ListView.separated(
            padding: const EdgeInsets.all(16),
            itemCount: cats.length,
            separatorBuilder: (_, __) => const Divider(height: 1),
            itemBuilder: (context, index) {
              final c = cats[index] as Map<String, dynamic>;
              return ListTile(
                title: Text(s(c['name'])),
                trailing: IconButton(
                  icon: const Icon(Icons.delete, color: Colors.red),
                  onPressed: () => _delete(i(c['category_id'])),
                ),
              );
            },
          ),
        );
      },
    );
  }
}

class _StatsView extends StatefulWidget {
  const _StatsView();

  @override
  State<_StatsView> createState() => _StatsViewState();
}

class _StatsViewState extends State<_StatsView> {
  Future<dynamic>? _future;

  @override
  void initState() {
    super.initState();
    _future = context.read<AuthService>().api.get('/admin/stats');
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder(
      future: _future,
      builder: (context, snap) {
        if (snap.connectionState == ConnectionState.waiting) {
          return const Center(child: CircularProgressIndicator());
        }
        if (snap.hasError) return Center(child: Text('Ошибка: ${snap.error}'));
        final data = (snap.data as Map?) ?? {};
        final counts = (data['counts'] as Map?) ?? {};
        final pop = (data['popularity'] as List?) ?? [];
        return ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Text('Сводка', style: Theme.of(context).textTheme.titleMedium),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                Chip(label: Text('Пользователей: ${i(counts['users'])}')),
                Chip(label: Text('Целей: ${i(counts['goals'])}')),
                Chip(label: Text('Роадмапов: ${i(counts['roadmaps'])}')),
                Chip(label: Text('Отчётов: ${i(counts['reports'])}')),
                Chip(label: Text('Кубков: ${i(counts['cups'])}')),
              ],
            ),
            const SizedBox(height: 16),
            Text('Популярность категорий', style: Theme.of(context).textTheme.titleMedium),
            ...pop.map((p) => ListTile(
                  title: Text(s(p['category'])),
                  subtitle: Text('Всего: ${i(p['goals_total'])} · Завершено: ${i(p['goals_completed'])}'),
                )),
          ],
        );
      },
    );
  }
}
