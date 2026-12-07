"""Guard Android Storage Access Framework batch-output persistence."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_batch_output_tree_uri_is_restored_and_persisted() -> None:
    source = (
        ROOT
        / "mobile"
        / "flutter"
        / "android"
        / "app"
        / "src"
        / "main"
        / "kotlin"
        / "com"
        / "einkxt"
        / "flutter"
        / "MainActivity.kt"
    ).read_text(encoding="utf-8")

    assert 'private val outputFolderPreferenceKey = "batch_output_tree_uri"' in source
    assert '.getString(outputFolderPreferenceKey, null)' in source
    assert 'Uri.parse(it).getOrNull()' in source or 'Uri.parse(it)' in source
    assert '.putString(outputFolderPreferenceKey, selectedUri.toString())' in source
    assert 'contentResolver.takePersistableUriPermission(selectedUri, granted)' in source
    assert 'contentResolver.releasePersistableUriPermission(' in source
    assert 'previousOutputTreeUri != selectedUri' in source


def test_cancelling_output_folder_picker_keeps_the_previous_selection() -> None:
    source = (
        ROOT
        / "mobile"
        / "flutter"
        / "android"
        / "app"
        / "src"
        / "main"
        / "kotlin"
        / "com"
        / "einkxt"
        / "flutter"
        / "MainActivity.kt"
    ).read_text(encoding="utf-8")
    picker = source.split('"pickOutputDirectory" -> {', 1)[1].split('"saveOutputFile" -> {', 1)[0]
    result_handler = source.split('if (requestCode == outputDirectoryRequestCode)', 1)[1].split('if (requestCode == directoryRequestCode)', 1)[0]

    assert 'outputTreeUri = null' not in picker
    assert 'callback.success(outputTreeUri?.let' in result_handler
    assert 'outputTreeUri = selectedUri' in result_handler


def test_batch_output_requires_a_persistable_write_grant() -> None:
    source = (
        ROOT
        / "mobile"
        / "flutter"
        / "android"
        / "app"
        / "src"
        / "main"
        / "kotlin"
        / "com"
        / "einkxt"
        / "flutter"
        / "MainActivity.kt"
    ).read_text(encoding="utf-8")
    assert '(granted and requiredGrants) != requiredGrants' in source
    assert 'The selected folder did not grant read and write access.' in source
