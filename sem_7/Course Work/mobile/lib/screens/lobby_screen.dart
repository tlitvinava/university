import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../auth.dart';
import '../util.dart';

class LobbyTab extends StatefulWidget {
  const LobbyTab({super.key});

  @override
  State<LobbyTab> createState() => _LobbyTabState();
}

class _LobbyTabState extends State<LobbyTab> {
  Future<dynamic>? _future;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future ??= context.read<AuthService>().api.get('/lobbies');
  }

  void _refresh() {
    setState(() {
      _future = context.read<AuthService>().api.get('/lobbies');
    });
  }

  Future<void> _create() async {
    final name = await _prompt('Название лобби');
    if (name == null || name.isEmpty) return;
    try {
      await context.read<AuthService>().api.post('/lobbies', {'name': name, 'mode': 'team'});
      _refresh();
    } catch (e) {
      _snack(e.toString());
    }
  }

  Future<void> _join() async {
    final code = await _prompt('Код приглашения (invite_code)');
    if (code == null || code.isEmpty) return;
    try {
      await context.read<AuthService>().api.post('/lobbies/join', {'invite_code': code});
      _refresh();
    } catch (e) {
      _snack(e.toString());
    }
  }

  Future<String?> _prompt(String label) async {
    final ctrl = TextEditingController();
    final res = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(label),
        content: TextField(controller: ctrl, autofocus: true),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Отмена')),
          FilledButton(onPressed: () => Navigator.pop(ctx, ctrl.text.trim()), child: const Text('OK')),
        ],
      ),
    );
    return res;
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
        if (snap.hasError) {
          return Center(child: Text('Ошибка: ${snap.error}'));
        }
        final lobbies = (snap.data as List?) ?? [];
        return Scaffold(
          body: Column(
            children: [
              Padding(
                padding: const EdgeInsets.all(16),
                child: Row(
                  children: [
                    Expanded(
                      child: FilledButton.icon(
                        onPressed: _create,
                        icon: const Icon(Icons.add),
                        label: const Text('Создать лобби'),
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: OutlinedButton.icon(
                        onPressed: _join,
                        icon: const Icon(Icons.login),
                        label: const Text('Вступить'),
                      ),
                    ),
                  ],
                ),
              ),
              Expanded(
                child: lobbies.isEmpty
                    ? const Center(child: Text('Нет лобби. Создайте или вступите по коду.'))
                    : ListView.builder(
                        padding: const EdgeInsets.symmetric(horizontal: 16),
                        itemCount: lobbies.length,
                        itemBuilder: (context, index) {
                          final l = lobbies[index] as Map<String, dynamic>;
                          return Card(
                            child: ListTile(
                              leading: Icon(
                                l['mode'] == 'solo' ? Icons.person : Icons.groups,
                                color: const Color(0xFF6C63FF),
                              ),
                              title: Text(s(l['name'])),
                              subtitle: Text(l['is_owner'] == true ? 'Владелец' : 'Участник'),
                              onTap: () async {
                                await Navigator.of(context).push(
                                  MaterialPageRoute(
                                    builder: (_) => LobbyDetailScreen(lobby: l),
                                  ),
                                );
                                _refresh();
                              },
                            ),
                          );
                        },
                      ),
              ),
            ],
          ),
        );
      },
    );
  }
}

class LobbyDetailScreen extends StatefulWidget {
  final Map<String, dynamic> lobby;
  const LobbyDetailScreen({super.key, required this.lobby});

  @override
  State<LobbyDetailScreen> createState() => _LobbyDetailScreenState();
}

class _LobbyDetailScreenState extends State<LobbyDetailScreen> {
  List<Map<String, dynamic>> _members = [];
  List<Map<String, dynamic>> _partnerships = [];
  List<Map<String, dynamic>> _feed = [];
  bool _loading = true;

  int get lobbyId => i(widget.lobby['lobby_id']);

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final api = context.read<AuthService>().api;
      final m = await api.get('/lobbies/$lobbyId/members');
      final p = await api.get('/partnerships');
      final f = await api.get('/partnerships/feed');
      setState(() {
        _members = (m as List).cast<Map<String, dynamic>>();
        _partnerships = (p as List).where((x) => i(x['lobby_id']) == lobbyId).cast<Map<String, dynamic>>().toList();
        _feed = (f as List).cast<Map<String, dynamic>>();
        _loading = false;
      });
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString())));
      }
      setState(() => _loading = false);
    }
  }

  void _snack(String msg) =>
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));

  Future<void> _propose(int partnerId) async {
    final period = await _choosePeriod();
    if (period == null) return;
    try {
      await context
          .read<AuthService>()
          .api
          .post('/partnerships', {'lobby_id': lobbyId, 'partner_id': partnerId, 'checkup_period': period});
      _snack('Приглашение отправлено');
      _load();
    } catch (e) {
      _snack(e.toString());
    }
  }

  Future<void> _accept(int pid) async {
    final period = await _choosePeriod();
    if (period == null) return;
    try {
      await context.read<AuthService>().api.post('/partnerships/$pid/accept', {'checkup_period': period});
      _load();
    } catch (e) {
      _snack(e.toString());
    }
  }

  Future<void> _decline(int pid) async {
    try {
      await context.read<AuthService>().api.post('/partnerships/$pid/decline');
      _load();
    } catch (e) {
      _snack(e.toString());
    }
  }

  Future<String?> _choosePeriod() async {
    final options = ['1_day', '2_days', '3_days', '4_days', '5_days'];
    final res = await showDialog<String>(
      context: context,
      builder: (ctx) => SimpleDialog(
        title: const Text('Периодичность чекапа'),
        children: options
            .map((o) => SimpleDialogOption(
                  onPressed: () => Navigator.pop(ctx, o),
                  child: Text(o.replaceAll('_', ' ')),
                ))
            .toList(),
      ),
    );
    return res;
  }

  @override
  Widget build(BuildContext context) {
    final inviteCode = s(widget.lobby['invite_code']);
    return Scaffold(
      appBar: AppBar(title: Text(s(widget.lobby['name']))),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _load,
              child: ListView(
                padding: const EdgeInsets.all(16),
                children: [
                  Card(
                    child: ListTile(
                      leading: const Icon(Icons.link),
                      title: const Text('Ссылка-приглашение'),
                      subtitle: Text(inviteCode, style: const TextStyle(fontSize: 12)),
                      onTap: () => _snack('Код: $inviteCode'),
                    ),
                  ),
                  const SizedBox(height: 16),
                  Text('Участники', style: Theme.of(context).textTheme.titleMedium),
                  ..._members.map((m) => ListTile(
                        leading: const Icon(Icons.person),
                        title: Text(s(m['login'])),
                        subtitle: Text(s(m['first_name']) +
                            (s(m['last_name']).isNotEmpty ? ' ${s(m['last_name'])}' : '')),
                        trailing: (i(m['user_id']) != context.read<AuthService>().userId)
                            ? TextButton(
                                onPressed: () => _propose(i(m['user_id'])),
                                child: const Text('Напарником'),
                              )
                            : null,
                      )),
                  const SizedBox(height: 16),
                  Text('Мои напарничества', style: Theme.of(context).textTheme.titleMedium),
                  if (_partnerships.isEmpty) const Text('Пока нет напарников'),
                  ..._partnerships.map((p) {
                    final status = s(p['status']);
                    return Card(
                      child: ListTile(
                        leading: Icon(
                          status == 'active' ? Icons.handshake : Icons.pending,
                          color: status == 'active' ? Colors.green : Colors.orange,
                        ),
                        title: Text('${s(p['user_login'])} ↔ ${s(p['partner_login'])}'),
                        subtitle: Text('Статус: $status, чекап: ${s(p['checkup_period'])}'),
                        trailing: status == 'invited' && i(p['partner_id']) == context.read<AuthService>().userId
                            ? Wrap(children: [
                                TextButton(onPressed: () => _accept(i(p['partnership_id'])), child: const Text('Принять')),
                                TextButton(onPressed: () => _decline(i(p['partnership_id'])), child: const Text('Отклонить')),
                              ])
                            : null,
                      ),
                    );
                  }),
                  const SizedBox(height: 16),
                  Text('Лента анкет (подбор напарника)', style: Theme.of(context).textTheme.titleMedium),
                  if (_feed.isEmpty) const Text('Нет кандидатов'),
                  ..._feed.map((f) => ListTile(
                        leading: const CircleAvatar(child: Icon(Icons.person)),
                        title: Text(s(f['login'])),
                        subtitle: Text('Рейтинг: ${i(f['rating'])}, целей: ${i(f['goals_total'])}'),
                      )),
                ],
              ),
            ),
    );
  }
}
