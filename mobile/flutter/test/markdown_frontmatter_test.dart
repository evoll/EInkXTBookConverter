import 'package:einkxt_book_converter/markdown_frontmatter.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('reads supported Markdown metadata and preserves body', () {
    final result = readMarkdownFrontmatter(
        '---\ntitle: Белые ночи\nauthor: Ф. Достоевский\nlang: ru\ntags:\n- fiction\n---\n# Глава\nТекст.');
    expect(result, isNotNull);
    expect(result!.metadata['title'], 'Белые ночи');
    expect(result.metadata['authors'], ['Ф. Достоевский']);
    expect(result.metadata['subjects'], ['fiction']);
    expect(result.body, '# Глава\nТекст.');
  });

  test('leaves unsupported YAML and ordinary separators untouched', () {
    expect(readMarkdownFrontmatter('---\ntitle: &alias Book\nauthor: *alias\n---\nBody'), isNull);
    expect(readMarkdownFrontmatter('---\nOrdinary text\n---\nBody'), isNull);
  });

  test('reads plain and quoted inline lists', () {
    final result = readMarkdownFrontmatter(
        '---\ntitle: Book\ntags: [fiction, "history, Europe", \'reader\'\'s\']\n---\nBody');
    expect(result!.metadata['subjects'], ['fiction', 'history, Europe', "reader's"]);
    expect(readMarkdownFrontmatter('---\ntitle: Book\ntags: [broken, ]\n---\nBody'), isNull);
  });
  test('ignores comments outside quoted metadata', () {
    final result = readMarkdownFrontmatter(
        '---\ntitle: "Book #1" # title comment\nauthor: Writer # author comment\ntags: [fiction, prose] # tags\n---\nBody');
    expect(result!.metadata['title'], 'Book #1');
    expect(result.metadata['authors'], ['Writer']);
    expect(result.metadata['subjects'], ['fiction', 'prose']);
  });
  test('reads literal description blocks', () {
    final result = readMarkdownFrontmatter(
        '---\ntitle: Book\ndescription: |-\n  First line\n  Second line\nauthor: Writer\n---\nBody');
    expect(result!.metadata['description'], 'First line\nSecond line');
    expect(result.metadata['authors'], ['Writer']);
  });
  test('folds uniformly indented descriptions', () {
    final result = readMarkdownFrontmatter(
        '---\ntitle: Book\ndescription: >-\n  First line\n  second line\n\n  Next paragraph\n---\nBody');
    expect(result!.metadata['description'], 'First line second line\nNext paragraph');
    expect(readMarkdownFrontmatter('---\ntitle: Book\ndescription: >\n  first\n    indented\n---\nBody'), isNull);
  });
}
