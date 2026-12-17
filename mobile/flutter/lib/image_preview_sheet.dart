// ignore: deprecated_member_use
import 'package:flutter/material.dart';

import 'conversion_service.dart';

class ImagePreviewSheet extends StatefulWidget {
  const ImagePreviewSheet({
    super.key,
    required this.load,
    required this.render,
    required this.english,
    required this.optimizationEnabled,
    this.optimizeCoverImages = true,
    this.optimizeInteriorImages = true,
    this.coverEditingEnabled = true,
    this.coverOverride = const {},
    this.imageOptimizationExclusions = const {},
  });

  final Future<List<BookAsset>> Function() load;
  final Future<BookImagePreview> Function(BookAsset, bool optimize) render;
  final bool english;
  final bool optimizationEnabled;
  final bool optimizeCoverImages;
  final bool optimizeInteriorImages;
  final bool coverEditingEnabled;
  final Map<String, Object> coverOverride;
  final Set<String> imageOptimizationExclusions;

  @override
  State<ImagePreviewSheet> createState() => _ImagePreviewSheetState();
}

class _ImagePreviewSheetState extends State<ImagePreviewSheet> {
  late final Future<List<BookAsset>> _images;
  Future<BookImagePreview>? _preview;
  var _index = 0;
  late Map<String, Object> _coverOverride;
  late Set<String> _imageOptimizationExclusions;
  var _coverEditCleared = false;

  String _t(String ru, String en) => widget.english ? en : ru;

  bool _scopeEnabled(BookAsset asset) => asset.isCover
      ? widget.optimizeCoverImages
      : widget.optimizeInteriorImages;

  @override
  void initState() {
    super.initState();
    _images = widget.load();
    _coverOverride = Map.of(widget.coverOverride);
    _imageOptimizationExclusions = Set.of(widget.imageOptimizationExclusions);
  }

  void _close() => Navigator.pop(context, {
    'coverOverride': _coverOverride,
    'imageOptimizationExclusions': _imageOptimizationExclusions.toList()..sort(),
  });

  String _imageKey(BookAsset asset) => asset.optimizationKey;

  void _move(List<BookAsset> images, int delta) {
    setState(() {
      _index += delta;
      _preview = widget.render(images[_index], _scopeEnabled(images[_index]) && !_imageOptimizationExclusions.contains(_imageKey(images[_index])));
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
                  onPressed: _close,
                  icon: const Icon(Icons.close),
                ),
              ],
            ),
            Expanded(
              child: FutureBuilder<List<BookAsset>>(
                future: _images,
                builder: (context, snapshot) {
                  if (snapshot.hasError) return _error();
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

  Widget _error() => Center(
    child: Text(_t(
      'Не удалось показать изображения. Проверьте книгу и повторите попытку.',
      'Could not display the images. Check the book and try again.',
    )),
  );

  Widget _buildPreview(List<BookAsset> images) {
    final asset = images[_index];
    _preview ??= widget.render(asset, _scopeEnabled(asset) && !_imageOptimizationExclusions.contains(_imageKey(asset)));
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
              if (snapshot.hasError) return _error();
              final preview = snapshot.data;
              if (preview == null) {
                return const Center(child: CircularProgressIndicator());
              }
              final originalSize = preview.originalSize;
              if (originalSize == null) {
                return Center(
                  child: Text(
                    asset.previewable
                        ? _t(
                            'Предпросмотр недоступен. ${asset.mediaType} · ${asset.bytes.length} байт',
                            'Preview unavailable. ${asset.mediaType} · ${asset.bytes.length} bytes',
                          )
                        : _t(
                            'Предпросмотр недоступен для этого формата изображения.',
                            'Preview unavailable for this image format.',
                          ),
                  ),
                );
              }
              return ListView(
                children: [
                  _PreviewPane(
                    title: _t('Оригинал', 'Original'),
                    asset: preview.original ?? asset,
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
        Padding(
          padding: const EdgeInsets.symmetric(vertical: 8),
          child: Column(
            children: [
              if (_coverOverride['action'] == 'set')
                Text(_t('Это изображение станет обложкой при экспорте.', 'This image will be used as the cover on export.'))
              else if (_coverOverride['action'] == 'remove')
                Text(_t('Обложка будет удалена при экспорте.', 'The cover will be removed on export.'))
              else if (_coverEditCleared)
                Text(_t('Изменение обложки отменено.', 'The selected cover edit was cleared.')),
              if (!widget.coverEditingEnabled)
                Text(_t(
                  'Для изменения обложки выберите поддерживаемый формат и встроенный движок.',
                  'Choose a supported output and the native engine to edit the cover.',
                )),
              OverflowBar(
                alignment: MainAxisAlignment.center,
                children: [
                  TextButton.icon(
                    onPressed: !widget.coverEditingEnabled ||
                            asset.id.isEmpty ||
                            asset.sourcePath == ''
                        ? null
                        : () => setState(() {
                      _coverOverride = {'action': 'set', 'path': asset.sourcePath ?? asset.id};
                      _coverEditCleared = false;
                    }),
                    icon: const Icon(Icons.image_outlined),
                    label: Text(_t('Использовать как обложку', 'Use as cover')),
                  ),
                  TextButton.icon(
                    onPressed: !widget.coverEditingEnabled
                        ? null
                        : () => setState(() {
                      _coverOverride = {'action': 'remove'};
                      _coverEditCleared = false;
                    }),
                    icon: const Icon(Icons.hide_image_outlined),
                    label: Text(_t('Удалить обложку', 'Remove cover')),
                  ),
                  TextButton(
                    onPressed: _coverOverride.isEmpty ? null : () => setState(() {
                      _coverOverride = {};
                      _coverEditCleared = true;
                    }),
                    child: Text(_t('Оставить исходную', 'Keep original')),
                  ),
                ],
              ),
              CheckboxListTile(
                dense: true,
                contentPadding: EdgeInsets.zero,
                value: !_imageOptimizationExclusions.contains(_imageKey(asset)),
                title: Text(_t('Оптимизировать это изображение при экспорте', 'Optimize this image on export')),
                onChanged: widget.optimizationEnabled && _scopeEnabled(asset) ? (enabled) => setState(() {
                  final key = _imageKey(asset);
                  if (enabled == true) {
                    _imageOptimizationExclusions.remove(key);
                  } else {
                    _imageOptimizationExclusions.add(key);
                  }
                  _preview = widget.render(asset, enabled == true);
                }) : null,
              ),
            ],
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
