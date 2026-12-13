// ignore: deprecated_member_use
import 'package:flutter/material.dart';

import 'conversion_service.dart';

class ImagePreviewSheet extends StatefulWidget {
  const ImagePreviewSheet({
    super.key,
    required this.load,
    required this.render,
    required this.english,
  });

  final Future<List<BookAsset>> Function() load;
  final Future<BookImagePreview> Function(BookAsset) render;
  final bool english;

  @override
  State<ImagePreviewSheet> createState() => _ImagePreviewSheetState();
}

class _ImagePreviewSheetState extends State<ImagePreviewSheet> {
  late final Future<List<BookAsset>> _images;
  Future<BookImagePreview>? _preview;
  var _index = 0;

  String _t(String ru, String en) => widget.english ? en : ru;

  @override
  void initState() {
    super.initState();
    _images = widget.load();
  }

  void _move(List<BookAsset> images, int delta) {
    setState(() {
      _index += delta;
      _preview = widget.render(images[_index]);
    });
  }

  @override
  Widget build(BuildContext context) => SafeArea(
    child: FractionallySizedBox(
      heightFactor: 0.9,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    _t('Изображения книги', 'Book images'),
                    style: Theme.of(context).textTheme.titleLarge,
                  ),
                ),
                IconButton(
                  tooltip: _t('Закрыть', 'Close'),
                  onPressed: () => Navigator.pop(context),
                  icon: const Icon(Icons.close),
                ),
              ],
            ),
            Expanded(
              child: FutureBuilder<List<BookAsset>>(
                future: _images,
                builder: (context, snapshot) {
                  if (snapshot.hasError) return _error(snapshot.error);
                  final images = snapshot.data;
                  if (images == null) {
                    return const Center(child: CircularProgressIndicator());
                  }
                  if (images.isEmpty) {
                    return Center(
                      child: Text(
                        _t(
                          'В книге нет встроенных изображений.',
                          'This book has no embedded images.',
                        ),
                      ),
                    );
                  }
                  return _buildPreview(images);
                },
              ),
            ),
          ],
        ),
      ),
    ),
  );

  Widget _error(Object? error) => Center(
    child: Text(_t('Ошибка предпросмотра: $error', 'Preview failed: $error')),
  );

  Widget _buildPreview(List<BookAsset> images) {
    final asset = images[_index];
    _preview ??= widget.render(asset);
    final name = asset.isCover
        ? _t('Обложка', 'Cover')
        : asset.sourcePath ?? asset.id;
    return Column(
      children: [
        Text('${_index + 1} / ${images.length} · $name'),
        Expanded(
          child: FutureBuilder<BookImagePreview>(
            key: ValueKey(_index),
            future: _preview,
            builder: (context, snapshot) {
              if (snapshot.hasError) return _error(snapshot.error);
              final preview = snapshot.data;
              if (preview == null) {
                return const Center(child: CircularProgressIndicator());
              }
              final originalSize = preview.originalSize;
              if (originalSize == null) {
                return Center(
                  child: Text(
                    _t(
                      'Предпросмотр недоступен. ${asset.mediaType} · ${asset.bytes.length} байт',
                      'Preview unavailable. ${asset.mediaType} · ${asset.bytes.length} bytes',
                    ),
                  ),
                );
              }
              return ListView(
                children: [
                  _PreviewPane(
                    title: _t('Оригинал', 'Original'),
                    asset: asset,
                    size: originalSize,
                    byteUnit: _t('байт', 'bytes'),
                  ),
                  if (preview.processed case final processed?)
                    _PreviewPane(
                      title: _t('После обработки', 'Processed'),
                      asset: processed,
                      size: preview.processedSize!,
                      byteUnit: _t('байт', 'bytes'),
                    )
                  else
                    Text(
                      _t(
                        'Включите оптимизацию изображений, чтобы увидеть результат.',
                        'Enable image optimization to preview the processed image.',
                      ),
                    ),
                ],
              );
            },
          ),
        ),
        OverflowBar(
          alignment: MainAxisAlignment.spaceBetween,
          children: [
            TextButton(
              onPressed: _index == 0 ? null : () => _move(images, -1),
              child: Text(_t('Предыдущее', 'Previous')),
            ),
            TextButton(
              onPressed: _index + 1 == images.length
                  ? null
                  : () => _move(images, 1),
              child: Text(_t('Следующее', 'Next')),
            ),
          ],
        ),
      ],
    );
  }
}

class _PreviewPane extends StatefulWidget {
  const _PreviewPane({
    required this.title,
    required this.asset,
    required this.size,
    required this.byteUnit,
  });

  final String title;
  final BookAsset asset;
  final (int, int) size;
  final String byteUnit;

  @override
  State<_PreviewPane> createState() => _PreviewPaneState();
}

class _PreviewPaneState extends State<_PreviewPane> {
  late final ImageProvider _image = ResizeImage(
    MemoryImage(widget.asset.bytes),
    width: 512,
    height: 512,
    policy: ResizeImagePolicy.fit,
  );

  @override
  void dispose() {
    _image.evict();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Column(
    children: [
      Text(widget.title),
      SizedBox(
        height: 180,
        child: Image(
          image: _image,
          fit: BoxFit.contain,
          semanticLabel: widget.title,
          errorBuilder: (context, error, stackTrace) =>
              const Icon(Icons.broken_image_outlined),
        ),
      ),
      Text(
        '${widget.size.$1} × ${widget.size.$2} · ${widget.asset.bytes.length} ${widget.byteUnit}',
      ),
      const SizedBox(height: 12),
    ],
  );
}
