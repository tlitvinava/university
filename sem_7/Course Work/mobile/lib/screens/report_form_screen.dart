import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../auth.dart';
import '../util.dart';

class ReportFormScreen extends StatefulWidget {
  final Map<String, dynamic> task;
  const ReportFormScreen({super.key, required this.task});

  @override
  State<ReportFormScreen> createState() => _ReportFormScreenState();
}

class _ReportFormScreenState extends State<ReportFormScreen> {
  final _content = TextEditingController();
  final List<_AttachmentField> _attachments = [];
  bool _busy = false;

  Future<void> _submit() async {
    if (_content.text.trim().isEmpty) {
      ScaffoldMessenger.of(context)
          .showSnackBar(const SnackBar(content: Text('Опишите, что сделано')));
      return;
    }
    setState(() => _busy = true);
    try {
      final attachments = _attachments
          .where((a) => a.urlCtrl.text.trim().isNotEmpty)
          .map((a) => {
                'type': a.type,
                'url': a.urlCtrl.text.trim(),
                'metadata': {},
              })
          .toList();
      await context.read<AuthService>().api.post('/reports/tasks/${i(widget.task['task_id'])}', {
        'content': _content.text.trim(),
        'attachments': attachments,
      });
      if (mounted) Navigator.of(context).pop(true);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString())));
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('Отчёт: ${s(widget.task['title'])}')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            TextField(
              controller: _content,
              maxLines: 5,
              decoration: const InputDecoration(
                labelText: 'Что сделано',
                border: OutlineInputBorder(),
                alignLabelWithHint: true,
              ),
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                Expanded(
                  child: Text('Вложения', style: Theme.of(context).textTheme.titleMedium),
                ),
                TextButton.icon(
                  onPressed: () => setState(() => _attachments.add(_AttachmentField())),
                  icon: const Icon(Icons.add),
                  label: const Text('Добавить'),
                ),
              ],
            ),
            ..._attachments.map((a) => _attachmentField(a)),
            const SizedBox(height: 24),
            FilledButton(
              onPressed: _busy ? null : _submit,
              child: _busy
                  ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2))
                  : const Text('Отправить отчёт'),
            ),
          ],
        ),
      ),
    );
  }

  Widget _attachmentField(_AttachmentField a) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Row(
        children: [
          DropdownButton<String>(
            value: a.type,
            onChanged: (v) => setState(() => a.type = v!),
            items: const [
              DropdownMenuItem(value: 'photo', child: Text('Фото')),
              DropdownMenuItem(value: 'video', child: Text('Видео')),
              DropdownMenuItem(value: 'url', child: Text('Ссылка')),
            ],
          ),
          const SizedBox(width: 8),
          Expanded(
            child: TextField(
              controller: a.urlCtrl,
              decoration: const InputDecoration(
                hintText: 'URL файла или ссылки',
                border: OutlineInputBorder(),
                isDense: true,
              ),
            ),
          ),
          IconButton(
            onPressed: () => setState(() => _attachments.remove(a)),
            icon: const Icon(Icons.close),
          ),
        ],
      ),
    );
  }
}

class _AttachmentField {
  String type = 'url';
  final TextEditingController urlCtrl = TextEditingController();
}
