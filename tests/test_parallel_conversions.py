from concurrent.futures import ThreadPoolExecutor

from einkxt_book_converter.conversion.dispatcher import convert_file
from einkxt_book_converter.importers.epub import import_epub


def test_parallel_native_conversions_do_not_share_staging_files(tmp_path):
    def convert(index):
        source = tmp_path / f"source-{index}.txt"
        destination = tmp_path / f"output-{index}.epub"
        source.write_text(f"Unique book {index}", encoding="utf-8")
        convert_file(source, destination, clean=False)
        book = import_epub(destination)
        assert f"Unique book {index}" in " ".join(n.text or "" for n in book.walk())
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(convert, range(40)))
    assert not list(tmp_path.glob(".*-output-*"))
