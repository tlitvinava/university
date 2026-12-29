import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../auth.dart';
import '../util.dart';

class AlbumScreen extends StatefulWidget {
  final int roadmapId;
  const AlbumScreen({super.key, required this.roadmapId});

  @override
  State<AlbumScreen> createState() => _AlbumScreenState();
}

class _AlbumScreenState extends State<AlbumScreen> {
  Future<dynamic>? _future;

  @override
  void initState() {
    super.initState();
    _future = context.read<AuthService>().api.get('/roadmaps/${widget.roadmapId}/album');
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Альбом достижений')),
      body: FutureBuilder(
        future: _future,
        builder: (context, snap) {
          if (snap.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snap.hasError) {
            return Center(child: Text('Ошибка: ${snap.error}'));
          }
          final items = (snap.data as List?) ?? [];
          if (items.isEmpty) {
            return const Center(child: Text('Альбом пуст'));
          }
          return ListView.builder(
            padding: const EdgeInsets.all(16),
            itemCount: items.length,
            itemBuilder: (context, index) {
              final it = items[index] as Map<String, dynamic>;
              final attachments = (it['attachments'] as List?) ?? [];
              return Card(
                margin: const EdgeInsets.only(bottom: 12),
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text('Шаг ${it['task_position']}. ${it['task_title']}',
                          style: Theme.of(context).textTheme.titleMedium),
                      if (it['completed_at'] != null)
                        Text('Выполнено: ${fmtDate(it['completed_at'])}',
                            style: const TextStyle(fontSize: 12, color: Colors.grey)),
                      const SizedBox(height: 8),
                      Text(it['report_text'] ?? ''),
                      if (attachments.isNotEmpty) ...[
                        const SizedBox(height: 8),
                        Wrap(
                          spacing: 8,
                          runSpacing: 8,
                          children: attachments.map((a) {
                            final type = s(a['type']);
                            final url = s(a['url']);
                            final icon = type == 'photo'
                                ? Icons.photo
                                : type == 'video'
                                    ? Icons.videocam
                                    : Icons.link;
                            return ActionChip(
                              avatar: Icon(icon, size: 18),
                              label: Text(type),
                              onPressed: () => _openUrl(context, url),
                            );
                          }).toList(),
                        ),
                      ],
                    ],
                  ),
                ),
              );
            },
          );
        },
      ),
    );
  }

  void _openUrl(BuildContext context, String url) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(url)));
  }
}
