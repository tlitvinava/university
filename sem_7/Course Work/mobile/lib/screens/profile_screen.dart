import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../auth.dart';
import '../util.dart';

class ProfileTab extends StatefulWidget {
  const ProfileTab({super.key});

  @override
  State<ProfileTab> createState() => _ProfileTabState();
}

class _ProfileTabState extends State<ProfileTab> {
  Map<String, dynamic>? _profile;
  List<Map<String, dynamic>> _ratingEvents = [];
  List<Map<String, dynamic>> _cups = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final api = context.read<AuthService>().api;
      final p = await api.get('/users/me/profile');
      final r = await api.get('/users/me/rating');
      final c = await api.get('/users/me/cups');
      if (!mounted) return;
      setState(() {
        _profile = (p as Map?)?.cast<String, dynamic>();
        _ratingEvents = ((r as Map)['events'] as List).cast<Map<String, dynamic>>();
        _cups = (c as List).cast<Map<String, dynamic>>();
        _loading = false;
      });
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString())));
      }
      setState(() => _loading = false);
    }
  }

  Future<void> _editProfile() async {
    final first = TextEditingController(text: s(_profile?['first_name']));
    final last = TextEditingController(text: s(_profile?['last_name']));
    final about = TextEditingController(text: s(_profile?['about']));
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Редактировать профиль'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(controller: first, decoration: const InputDecoration(labelText: 'Имя')),
            TextField(controller: last, decoration: const InputDecoration(labelText: 'Фамилия')),
            TextField(controller: about, maxLines: 3, decoration: const InputDecoration(labelText: 'О себе')),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Отмена')),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Сохранить')),
        ],
      ),
    );
    if (ok != true) return;
    try {
      await context.read<AuthService>().api.put('/users/me/profile', {
        'first_name': first.text.trim(),
        'last_name': last.text.trim(),
        'about': about.text.trim(),
      });
      _load();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString())));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final user = context.watch<AuthService>().user ?? {};
    return Scaffold(
      appBar: AppBar(title: const Text('Профиль')),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.all(16),
              children: [
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      children: [
                        const CircleAvatar(radius: 32, child: Icon(Icons.person, size: 40)),
                        const SizedBox(height: 8),
                        Text(
                          '${s(_profile?['first_name'])} ${s(_profile?['last_name'])}'.trim(),
                          style: Theme.of(context).textTheme.titleLarge,
                        ),
                        Text('@${s(user['login'])} · ${s(user['email'])}'),
                        const SizedBox(height: 8),
                        Wrap(
                          spacing: 8,
                          children: [
                            Chip(label: Text('Роль: ${s(user['role'])}')),
                            Chip(label: Text('Рейтинг: ${i(user['rating'])}')),
                            Chip(label: Text('Кубков: ${_cups.length}')),
                          ],
                        ),
                        if (s(_profile?['about']).isNotEmpty)
                          Padding(
                            padding: const EdgeInsets.only(top: 8),
                            child: Text(s(_profile?['about'])),
                          ),
                        TextButton.icon(
                          onPressed: _editProfile,
                          icon: const Icon(Icons.edit),
                          label: const Text('Редактировать'),
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                OutlinedButton.icon(
                  onPressed: () => Navigator.of(context).push(
                    MaterialPageRoute(builder: (_) => const LeaderboardScreen()),
                  ),
                  icon: const Icon(Icons.leaderboard),
                  label: const Text('Таблица лидеров'),
                ),
                const SizedBox(height: 16),
                Text('Кубки', style: Theme.of(context).textTheme.titleMedium),
                if (_cups.isEmpty) const Text('Пока нет кубков'),
                ..._cups.map((c) => ListTile(
                      leading: const Icon(Icons.emoji_events, color: Colors.amber),
                      title: Text(s(c['title'])),
                      subtitle: Text('${s(c['goal_title'])} · ${fmtDate(c['awarded_at'])}'),
                    )),
                const SizedBox(height: 16),
                Text('История рейтинга', style: Theme.of(context).textTheme.titleMedium),
                if (_ratingEvents.isEmpty) const Text('Изменений пока нет'),
                ..._ratingEvents.map((e) => ListTile(
                      leading: Icon(
                        i(e['delta']) > 0 ? Icons.arrow_upward : Icons.arrow_downward,
                        color: i(e['delta']) > 0 ? Colors.green : Colors.red,
                      ),
                      title: Text('${i(e['delta']) > 0 ? '+' : ''}${i(e['delta'])} — ${_reason(s(e['reason']))}'),
                      subtitle: Text(fmtDate(e['created_at'])),
                    )),
                const SizedBox(height: 24),
                OutlinedButton.icon(
                  onPressed: () => context.read<AuthService>().logout(),
                  icon: const Icon(Icons.logout),
                  label: const Text('Выйти'),
                ),
              ],
            ),
    );
  }

  String _reason(String r) {
    switch (r) {
      case 'timely_review':
        return 'своевременная проверка';
      case 'missed_checkup':
        return 'пропуск чекапа';
      case 'roadmap_completed':
        return 'завершение роадмапа';
      default:
        return r;
    }
  }
}

class LeaderboardScreen extends StatefulWidget {
  const LeaderboardScreen({super.key});

  @override
  State<LeaderboardScreen> createState() => _LeaderboardScreenState();
}

class _LeaderboardScreenState extends State<LeaderboardScreen> {
  Future<dynamic>? _future;

  @override
  void initState() {
    super.initState();
    _future = context.read<AuthService>().api.get('/users/leaderboard');
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Таблица лидеров')),
      body: FutureBuilder(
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
            separatorBuilder: (_, __) => const SizedBox(height: 8),
            itemBuilder: (context, index) {
              final u = users[index] as Map<String, dynamic>;
              return ListTile(
                leading: CircleAvatar(
                  child: Text('${index + 1}'),
                  backgroundColor: index < 3 ? Colors.amber : null,
                ),
                title: Text('${s(u['first_name'])} ${s(u['last_name'])}'.trim().isEmpty
                    ? s(u['login'])
                    : '${s(u['first_name'])} ${s(u['last_name'])} (${s(u['login'])})'),
                trailing: Text('${i(u['rating'])}', style: const TextStyle(fontWeight: FontWeight.bold)),
              );
            },
          );
        },
      ),
    );
  }
}
