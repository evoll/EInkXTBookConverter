import 'dart:typed_data';

// ignore: deprecated_member_use
import 'package:flutter/material.dart';

import 'reader_page_gestures.dart';
import 'reader_hardware_keys.dart';

/// Page-preserving, offline PDF viewer. Only the visible page is rendered.
class LibraryPdfReader extends StatefulWidget {
  const LibraryPdfReader({
    super.key,
    required this.title,
    required this.pageCount,
    required this.position,
    required this.english,
    required this.loadPage,
    required this.onPosition,
    this.volumeKeys = true,
  });
  final String title;
  final int pageCount, position;
  final bool english, volumeKeys;
  final Future<Uint8List> Function(int) loadPage;
  final Future<void> Function(int) onPosition;

  @override
  State<LibraryPdfReader> createState() => _LibraryPdfReaderState();
}

class _LibraryPdfReaderState extends State<LibraryPdfReader> {
  late int _page;
  late int _attemptedPage;
  late final TransformationController _zoom;
  Uint8List? _image;
  bool _loading = false;
  bool _chrome = true;
  ReaderHardwareKeys? _hardwareKeys;
  String? _error;
  String t(String ru, String en) => widget.english ? en : ru;

  @override
  void initState() {
    super.initState();
    _page = widget.position.clamp(0, widget.pageCount - 1).toInt();
    _attemptedPage = _page;
    _zoom = TransformationController();
    _hardwareKeys = ReaderHardwareKeys((forward) {
      if (mounted && ModalRoute.of(context)?.isCurrent == true) {
        _load(_page + (forward ? 1 : -1));
      }
    });
    _hardwareKeys!.enable(widget.volumeKeys);
    _load(_page);
  }

  @override
  void dispose() {
    _hardwareKeys?.dispose();
    _zoom.dispose();
    super.dispose();
  }

  Future<void> _load(int page) async {
    if (_loading || page < 0 || page >= widget.pageCount) return;
    setState(() {
      _attemptedPage = page;
      _loading = true;
      _error = null;
    });
    try {
      final image = await widget.loadPage(page);
      if (!mounted) return;
      _zoom.value = _zoom.value.clone()..setIdentity();
      setState(() {
        _page = page;
        _image = image;
      });
      try {
        await widget.onPosition(page);
      } catch (_) {
        if (mounted) {
          setState(
            () => _error = t(
              'Не удалось сохранить позицию.',
              'Could not save reading position.',
            ),
          );
        }
      }
    } catch (_) {
      if (mounted) {
        setState(
          () => _error = t(
            'Не удалось открыть страницу.',
            'Could not open page.',
          ),
        );
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _jump() async {
    var entered = '${_page + 1}';
    final page = await showDialog<int>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(t('Перейти к странице', 'Go to page')),
        content: TextFormField(
          initialValue: entered,
          onChanged: (value) => entered = value,
          keyboardType: TextInputType.number,
          decoration: InputDecoration(labelText: '1–${widget.pageCount}'),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: Text(t('Отмена', 'Cancel')),
          ),
          TextButton(
            onPressed: () {
              final value = int.tryParse(entered.trim());
              if (value != null && value >= 1 && value <= widget.pageCount) {
                Navigator.pop(context, value - 1);
              }
            },
            child: Text(t('Перейти', 'Go')),
          ),
        ],
      ),
    );
    if (mounted && page != null) await _load(page);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: _chrome
        ? AppBar(title: Text(widget.title, overflow: TextOverflow.ellipsis))
        : null,
    body: SafeArea(
      child: Column(
        children: [
          if (_loading) const LinearProgressIndicator(),
          Expanded(
            child: _image == null
                ? Center(
                    child: _loading
                        ? const CircularProgressIndicator()
                        : Text(_error ?? 'PDF'),
                  )
                : ReaderPageGestures(
                    key: const ValueKey('pdf-page-gestures'),
                    canTurn: () =>
                        !_loading && _zoom.value.getMaxScaleOnAxis() <= 1.01,
                    onPrevious: () => _load(_page - 1),
                    onNext: () => _load(_page + 1),
                    onCenter: () => setState(() => _chrome = !_chrome),
                    child: InteractiveViewer(
                      transformationController: _zoom,
                      minScale: 1,
                      maxScale: 5,
                      child: Center(
                        child: Image.memory(
                          _image!,
                          fit: BoxFit.contain,
                          gaplessPlayback: true,
                        ),
                      ),
                    ),
                  ),
          ),
          if (_error != null)
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Flexible(child: Text(_error!)),
                TextButton(
                  onPressed: _loading ? null : () => _load(_attemptedPage),
                  child: Text(t('Повторить', 'Retry')),
                ),
              ],
            ),
          if (_chrome)
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                IconButton(
                  tooltip: t('Назад', 'Previous'),
                  onPressed: _loading || _page == 0
                      ? null
                      : () => _load(_page - 1),
                  icon: const Icon(Icons.chevron_left),
                ),
                TextButton(
                  onPressed: _loading ? null : _jump,
                  child: Text('${_page + 1} / ${widget.pageCount}'),
                ),
                IconButton(
                  tooltip: t('Далее', 'Next'),
                  onPressed: _loading || _page + 1 >= widget.pageCount
                      ? null
                      : () => _load(_page + 1),
                  icon: const Icon(Icons.chevron_right),
                ),
              ],
            ),
        ],
      ),
    ),
  );
}
