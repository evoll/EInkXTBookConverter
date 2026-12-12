import 'dart:io';

import 'package:einkxt_book_converter/batch_output_service.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('batch output selects one folder and safely transfers every generated file', () async {
    const channel = MethodChannel('einkxt/directory');
    final messenger = TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
    var folderSelections = 0;
    final savedNames = <String>[];
    final savedBytes = <List<int>>[];
    final overwriteFlags = <bool>[];

    messenger.setMockMethodCallHandler(channel, (call) async {
      if (call.method == 'pickOutputDirectory') {
        folderSelections++;
        return 'Batch folder';
      }
      if (call.method == 'saveOutputFile') {
        final arguments = Map<String, Object?>.from(call.arguments as Map);
        final temporary = File(arguments['tempPath']! as String);
        expect(await temporary.exists(), isTrue);
        final bytes = await temporary.readAsBytes();
        expect(bytes, isNotEmpty);
        savedNames.add(arguments['fileName']! as String);
        savedBytes.add(bytes);
        overwriteFlags.add(arguments['overwrite'] as bool? ?? false);
        return arguments['fileName'];
      }
      return null;
    });
    addTearDown(() => messenger.setMockMethodCallHandler(channel, null));

    const output = BatchOutputService(channel: channel);
    final folder = await output.pickOutputDirectory();
    expect(folder, 'Batch folder');

    final firstBytes = Uint8List.fromList([1, 2, 3]);
    final secondBytes = Uint8List.fromList([4, 5, 6, 7]);
    final firstName = await output.saveFile(
      fileName: 'first.fb2',
      bytes: firstBytes,
      mimeType: 'application/xml',
    );
    final secondName = await output.saveFile(
      fileName: 'second.fb2',
      bytes: secondBytes,
      mimeType: 'application/xml',
      overwrite: true,
    );

    expect(folderSelections, 1);
    expect(savedNames, ['first.fb2', 'second.fb2']);
    expect(firstName, 'first.fb2');
    expect(secondName, 'second.fb2');
    expect(savedBytes, [firstBytes, secondBytes]);
    expect(overwriteFlags, [false, true]);
  });
  test('concurrent batch saves reserve distinct temporary handoff files', () async {
    const channel = MethodChannel('einkxt/directory');
    final messenger = TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
    final temporaryPaths = <String>[];
    messenger.setMockMethodCallHandler(channel, (call) async {
      if (call.method != 'saveOutputFile') return null;
      final arguments = Map<String, Object?>.from(call.arguments as Map);
      final path = arguments['tempPath']! as String;
      temporaryPaths.add(path);
      final temporary = File(path);
      expect(await temporary.exists(), isTrue);
      expect(await temporary.readAsBytes(), isNotEmpty);
      return arguments['fileName'];
    });
    addTearDown(() => messenger.setMockMethodCallHandler(channel, null));

    const output = BatchOutputService(channel: channel);
    await Future.wait(List.generate(32, (index) => output.saveFile(
      fileName: 'book-$index.fb2',
      bytes: Uint8List.fromList([index + 1, 2, 3]),
      mimeType: 'application/xml',
    )));

    expect(temporaryPaths, hasLength(32));
    expect(temporaryPaths.toSet(), hasLength(32));
    for (final path in temporaryPaths) {
      expect(await File(path).exists(), isFalse);
    }
  });

}
