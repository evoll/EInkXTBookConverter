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


def test_new_output_folder_is_committed_before_replacing_the_active_uri() -> None:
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
    result_handler = source.split('if (requestCode == outputDirectoryRequestCode)', 1)[1].split('if (requestCode == directoryRequestCode)', 1)[0]

    commit = result_handler.index('.commit()')
    state_update = result_handler.index('outputTreeUri = selectedUri')
    previous_grant_release = result_handler.rindex('releasePersistableUriPermission(')
    assert commit < state_update < previous_grant_release
    assert 'if (!preferencesSaved)' in result_handler
    assert 'releasePersistableUriPermission(selectedUri, granted)' in result_handler
    assert 'Could not persist the selected output folder.' in result_handler


def test_restored_output_folder_requires_a_live_persisted_read_write_grant() -> None:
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
    restore = source.split("val restoredOutputTreeUri =", 1)[1].split(
        "MethodChannel(flutterEngine.dartExecutor.binaryMessenger, settingsChannel)", 1
    )[0]

    assert "contentResolver.persistedUriPermissions.any" in restore
    assert "permission.uri == restoredUri" in restore
    assert "permission.isReadPermission" in restore
    assert "permission.isWritePermission" in restore
    assert "outputTreeUri = restoredOutputTreeUri.takeIf { hasPersistedOutputAccess }" in restore
    assert "preferences.edit().remove(outputFolderPreferenceKey).commit()" in restore


def test_output_folder_grant_is_revalidated_before_each_batch_write() -> None:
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
    save_method = source.split("private fun saveOutputFile", 1)[1].split(
        "private fun uniqueOutputName", 1
    )[0]

    grant_check = save_method.index("contentResolver.persistedUriPermissions.any")
    document_creation = save_method.index("DocumentsContract.createDocument")
    assert grant_check < document_creation
    assert "permission.uri == treeUri" in save_method
    assert "permission.isReadPermission" in save_method
    assert "permission.isWritePermission" in save_method
    assert "outputTreeUri = null" in save_method
    assert ".remove(outputFolderPreferenceKey)" in save_method
    assert "The selected output folder permission was revoked." in save_method


def test_failed_batch_folder_write_disables_destination_for_remaining_books() -> None:
    source = (ROOT / "mobile" / "flutter" / "lib" / "main.dart").read_text(
        encoding="utf-8"
    )
    save_branch = source.split("if (outputFolder != null)", 1)[1].split(
        "} else {\n            final savedUri = await FilePicker.saveFile(", 1
    )[0]

    failure_handler = save_branch.split("} catch (_) {", 1)[1]
    disable_destination = failure_handler.index("outputFolder = null")
    fallback_picker = failure_handler.index("FilePicker.saveFile(")
    failure_message = failure_handler.split("FilePicker.saveFile(", 1)[0]
    assert disable_destination < fallback_picker
    assert "revoked SAF grant invalidates the batch destination" in failure_handler
    assert "Could not save to the selected folder." in failure_message
    assert "$error" not in failure_message


def test_android_output_picker_errors_do_not_expose_platform_details() -> None:
    source = (ROOT / "mobile" / "flutter" / "lib" / "main.dart").read_text(
        encoding="utf-8"
    )
    output_choice = source.split("Future<void> _chooseOutputFolder()", 1)[1].split(
        "Future<void> _showAdvancedSettings()", 1
    )[0]
    save_flow = source.split("Future<void> _convert()", 1)[1]

    assert "Could not select the output folder." in output_choice
    assert "$error" not in output_choice
    assert "could not save the file. Check access to the save location" in save_flow
    assert "The file was saved but could not be opened." in save_flow
    assert "Could not save to the selected folder." in save_flow



def test_import_folder_read_grant_is_released_after_recursive_copy() -> None:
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
    handler = source.split('if (requestCode == directoryRequestCode)', 1)[1].split(
        'super.onActivityResult(requestCode, resultCode, data)', 1
    )[0]

    acquire = handler.index("contentResolver.takePersistableUriPermission(treeUri, granted)")
    persisted_check = handler.index("contentResolver.persistedUriPermissions.any")
    copy = handler.index("collectBooks(")
    release = handler.index("contentResolver.releasePersistableUriPermission(treeUri, granted)")
    cleanup = handler.index("files.forEach { entry -> entry[\"path\"]?.let { File(it).delete() } }")

    assert acquire < persisted_check < copy < cleanup < release
    assert "finally {" in handler[copy:release]
    assert "no input-tree grant is needed afterwards." in handler



def test_import_folder_preserves_read_grant_when_tree_is_batch_output_destination() -> None:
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
    handler = source.split('if (requestCode == directoryRequestCode)', 1)[1].split(
        'super.onActivityResult(requestCode, resultCode, data)', 1
    )[0]

    preserve_existing_output_grant = handler.index("val isActiveOutputTree = outputTreeUri == treeUri")
    conditional_acquire = handler.index("if (!isActiveOutputTree)")
    grant_acquisition = handler.index("contentResolver.takePersistableUriPermission(treeUri, granted)")
    release = handler.index("contentResolver.releasePersistableUriPermission(treeUri, granted)")
    conditional_release = handler.index("if (!isActiveOutputTree)", release - 300)

    assert preserve_existing_output_grant < conditional_acquire < grant_acquisition
    assert grant_acquisition < conditional_release < release
    assert "which requires a persisted read/write pair" in handler
