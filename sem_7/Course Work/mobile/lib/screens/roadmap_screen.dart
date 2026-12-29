import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../auth.dart';
import '../util.dart';
import 'album_screen.dart';
import 'report_form_screen.dart';

class RoadmapScreen extends StatefulWidget {
  final Map<String, dynamic> goal;
  const RoadmapScreen({super.key, required this.goal});

  @override
  State<RoadmapScreen> createState() => _RoadmapScreenState();
}

class _RoadmapScreenState extends State<RoadmapScreen> {
  Map<String, dynamic>? _roadmap;
  bool _loading = true;
  bool _busy = false;
  String? _error;

  int get goalId => i(widget.goal['goal_id']);

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final api = context.read<AuthService>().api;
      Map<String, dynamic>? rm;
      var gid = widget.goal['active_roadmap_id'];
      if (gid == null || i(gid) == 0) {
        gid = widget.goal['latest_roadmap_id'];
      }
      if (gid != null && i(gid) > 0) {
        final r = await api.get('/roadmaps/${i(gid)}');
        rm = (r as Map).cast<String, dynamic>();
      }
      setState(() {
        _roadmap = rm;
        _loading = false;
      });
    } catch (e) {
      setState(() {
        _error = e.toString();
        _loading = false;
      });
    }
  }

  void _snack(String msg) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
  }

  Future<void> _generate() async {
    setState(() => _busy = true);
    try {
      final api = context.read<AuthService>().api;
      final r = await api.post('/roadmaps/generate/$goalId', {'ai_model': 'mock'});
      final detail = await api.get('/roadmaps/${i(r['roadmap_id'])}');
      setState(() => _roadmap = (detail as Map).cast<String, dynamic>());
    } catch (e) {
      _snack(e.toString());
    } finally {
      setState(() => _busy = false);
    }
  }

  Future<void> _addTask() async {
    final title = await _prompt('Новая задача', 'Название');
    if (title == null || title.isEmpty) return;
    try {
      await context.read<AuthService>().api.post('/tasks', {
        'roadmap_id': i(_roadmap!['roadmap_id']),
        'title': title,
      });
      await _load();
    } catch (e) {
      _snack(e.toString());
    }
  }

  Future<void> _editTask(Map<String, dynamic> task) async {
    final title = await _prompt('Редактировать задачу', 'Название', initial: s(task['title']));
    if (title == null || title.isEmpty) return;
    try {
      await context.read<AuthService>().api.patch('/tasks/${i(task['task_id'])}', {'title': title});
      await _load();
    } catch (e) {
      _snack(e.toString());
    }
  }

  Future<void> _deleteTask(Map<String, dynamic> task) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Удалить задачу?'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Отмена')),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Удалить')),
        ],
      ),
    );
    if (ok != true) return;
    try {
      await context.read<AuthService>().api.delete('/tasks/${i(task['task_id'])}');
      await _load();
    } catch (e) {
      _snack(e.toString());
    }
  }

  Future<void> _move(Map<String, dynamic> task, int delta) async {
    final newPos = i(task['position']) + delta;
    if (newPos < 1) return;
    try {
      await context.read<AuthService>().api.post('/tasks/${i(task['task_id'])}/move', {'new_position': newPos});
      await _load();
    } catch (e) {
      _snack(e.toString());
    }
  }

  Future<void> _report(Map<String, dynamic> task) async {
    final done = await Navigator.of(context).push(
      MaterialPageRoute(builder: (_) => ReportFormScreen(task: task)),
    );
    if (done == true) await _load();
  }

  void _album() {
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => AlbumScreen(roadmapId: i(_roadmap!['roadmap_id'])),
      ),
    );
  }

  Future<String?> _prompt(String title, String label, {String? initial}) async {
    final ctrl = TextEditingController(text: initial ?? '');
    final res = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(title),
        content: TextField(controller: ctrl, autofocus: true, decoration: InputDecoration(labelText: label)),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Отмена')),
          FilledButton(onPressed: () => Navigator.pop(ctx, ctrl.text.trim()), child: const Text('OK')),
        ],
      ),
    );
    return res;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(s(widget.goal['title']))),
      body: _buildBody(),
    );
  }

  Widget _buildBody() {
    if (_loading) return const Center(child: CircularProgressIndicator());
    if (_error != null) {
      return Center(child: Text('Ошибка: $_error'));
    }
    final rm = _roadmap;
    if (rm == null) {
      return Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.auto_awesome, size: 64, color: Color(0xFF6C63FF)),
            const SizedBox(height: 12),
            const Text('Роадмап ещё не создан'),
            const SizedBox(height: 4),
            const Text('Сгенерируйте пошаговый план достижения цели'),
            const SizedBox(height: 20),
            FilledButton.icon(
              onPressed: _busy ? null : _generate,
              icon: const Icon(Icons.auto_awesome),
              label: Text(_busy ? 'Генерация…' : 'Сгенерировать роадмап'),
            ),
          ],
        ),
      );
    }

    final tasks = (rm['tasks'] as List?)?.cast<Map<String, dynamic>>() ?? [];
    final progress = d(rm['progress']);
    final completed = s(rm['status']) == 'completed';

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 8),
          child: Column(
            children: [
              Row(
                children: [
                  Expanded(child: Text('Прогресс: ${progress.toStringAsFixed(0)}%')),
                  if (completed)
                    FilledButton.tonalIcon(
                      onPressed: _album,
                      icon: const Icon(Icons.photo_album),
                      label: const Text('Альбом достижений'),
                    ),
                ],
              ),
              const SizedBox(height: 8),
              LinearProgressIndicator(value: progress / 100, minHeight: 8),
            ],
          ),
        ),
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceEvenly,
          children: [
            TextButton.icon(onPressed: _addTask, icon: const Icon(Icons.add), label: const Text('Задача')),
            TextButton.icon(onPressed: _busy ? null : _generate, icon: const Icon(Icons.refresh), label: const Text('Заново')),
          ],
        ),
        const Divider(height: 1),
        Expanded(
          child: tasks.isEmpty
              ? const Center(child: Text('Задач пока нет'))
              : ListView.builder(
                  padding: const EdgeInsets.all(8),
                  itemCount: tasks.length,
                  itemBuilder: (context, index) => _taskTile(tasks[index], index, tasks.length),
                ),
        ),
      ],
    );
  }

  Widget _taskTile(Map<String, dynamic> task, int index, int total) {
    final status = s(task['status']);
    return Card(
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
        child: Row(
          children: [
            Column(
              children: [
                IconButton(
                  iconSize: 18,
                  visualDensity: VisualDensity.compact,
                  onPressed: index > 0 ? () => _move(task, -1) : null,
                  icon: const Icon(Icons.arrow_upward),
                ),
                IconButton(
                  iconSize: 18,
                  visualDensity: VisualDensity.compact,
                  onPressed: index < total - 1 ? () => _move(task, 1) : null,
                  icon: const Icon(Icons.arrow_downward),
                ),
              ],
            ),
            const SizedBox(width: 4),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('${task['position']}. ${task['title']}',
                      style: const TextStyle(fontWeight: FontWeight.w600)),
                  if (task['due_date'] != null)
                    Text('до ${fmtDateShort(task['due_date'])}',
                        style: const TextStyle(fontSize: 12, color: Colors.grey)),
                  _statusChip(status),
                ],
              ),
            ),
            PopupMenuButton<String>(
              onSelected: (v) {
                if (v == 'report') _report(task);
                if (v == 'edit') _editTask(task);
                if (v == 'delete') _deleteTask(task);
              },
              itemBuilder: (_) => [
                const PopupMenuItem(value: 'report', child: Text('Отправить отчёт')),
                const PopupMenuItem(value: 'edit', child: Text('Редактировать')),
                const PopupMenuItem(value: 'delete', child: Text('Удалить')),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _statusChip(String status) {
    Color c;
    String label;
    switch (status) {
      case 'done':
        c = Colors.green;
        label = 'Выполнена';
        break;
      case 'on_review':
        c = Colors.orange;
        label = 'На проверке';
        break;
      default:
        c = Colors.grey;
        label = 'Не выполнена';
    }
    return Chip(
      label: Text(label, style: const TextStyle(fontSize: 12)),
      backgroundColor: c.withValues(alpha: 0.15),
      side: BorderSide(color: c),
      visualDensity: VisualDensity.compact,
      padding: EdgeInsets.zero,
    );
  }
}
