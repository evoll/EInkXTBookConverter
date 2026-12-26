"""Guard Android SAF output policy and its framework-free JVM regression suite."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ANDROID = (
    ROOT / "mobile" / "flutter" / "android" / "app" / "src" / "main"
    / "kotlin" / "com" / "einkxt" / "flutter"
)
ACTIVITY = (ANDROID / "MainActivity.kt").read_text(encoding="utf-8")
POLICY = (ANDROID / "SafOutputPolicy.kt").read_text(encoding="utf-8")
JVM_TEST = (
    ROOT / "mobile" / "flutter" / "android" / "app" / "src" / "test"
    / "kotlin" / "com" / "einkxt" / "flutter" / "SafOutputPolicyTest.kt"
).read_text(encoding="utf-8")
CACHE_POLICY = (ANDROID / "CacheTempPolicy.kt").read_text(encoding="utf-8")
CACHE_POLICY_TEST = (
    ROOT / "mobile" / "flutter" / "android" / "app" / "src" / "test"
    / "kotlin" / "com" / "einkxt" / "flutter" / "CacheTempPolicyTest.kt"
).read_text(encoding="utf-8")


def test_saf_output_name_is_sanitized_before_document_creation() -> None:
    save = ACTIVITY.split("private fun saveOutputFile", 1)[1].split(
        "private fun uniqueOutputName", 1
    )[0]
    assert "SafOutputPolicy.sanitizeOutputFileName(fileName)" in save
    assert "DocumentsContract.createDocument(" in save
    assert "ensureOutputDirectories(treeUri, rootId, relativeDirectory)" in save
    assert "uniqueOutputName(treeUri, parentId, safeName)" in save
    assert "SafOutputPolicy.outputMimeType(safeName)" in save


def test_output_name_policy_removes_paths_controls_and_format_spoofing() -> None:
    assert "Character.isISOControl(codePoint)" in POLICY
    assert "Character.FORMAT.toInt()" in POLICY
    assert "codePoint == 0x2F" in POLICY and "codePoint == 0x5C" in POLICY
    assert "trimEnd('.', ' ')" in POLICY
    assert "reservedDeviceNames" in POLICY
    assert "MAX_INPUT_STEM_CODE_POINTS = 512" in POLICY
    assert "MAX_OUTPUT_NAME_LENGTH = 180" in POLICY
    assert "boundedStem.length + codePointLength > boundedStemLength" in POLICY


def test_long_titles_preserve_simple_and_compound_extensions_for_mime() -> None:
    assert "compoundExtensions = listOf(\".kepub.epub\", \".fb2.zip\", \".fb3.zip\")" in POLICY
    assert "val rawStem = if (extension.isNotEmpty()) trimmed.dropLast(extension.length) else trimmed" in POLICY
    assert "return boundedStem.toString() + extension" in POLICY
    assert "lower.endsWith(\".kepub.epub\")" in POLICY
    assert "lower.endsWith(\".fb2.zip\")" in POLICY
    assert "lower.endsWith(\".pdf\")" in POLICY


def test_collision_names_preserve_extensions_and_stay_within_the_saf_bound() -> None:
    unique = ACTIVITY.split("private fun uniqueOutputName", 1)[1].split(
        "private fun queryDisplayName", 1
    )[0]
    assert "SafOutputPolicy.collisionName(requested, index)" in unique
    assert "MAX_OUTPUT_NAME_LENGTH - extension.length - suffix.length" in POLICY
    assert "boundedStem.appendCodePoint(codePoint)" in POLICY
    assert "collisionSuffixPreservesSimpleAndCompoundExtensionsWithinTheBound" in JVM_TEST
    assert "collisionSuffixNeverSplitsUnicodeSurrogatePairs" in JVM_TEST


def test_framework_free_jvm_tests_cover_saf_filename_edge_cases() -> None:
    assert "testImplementation \"junit:junit:4.13.2\"" in (
        ROOT / "mobile" / "flutter" / "android" / "app" / "build.gradle"
    ).read_text(encoding="utf-8")
    assert "preservesSimpleExtensionAfterVeryLongTitle" in JVM_TEST
    assert "preservesCompoundEbookExtensionsAfterVeryLongTitle" in JVM_TEST
    assert "sanitizesTraversalControlsAndReservedDeviceNames" in JVM_TEST
    assert "doesNotSplitUnicodeSurrogatePairsWhenBoundingTheName" in JVM_TEST
    assert "mapsSupportedFormatsToCanonicalMimeTypes" in JVM_TEST


def test_untrusted_method_channel_mime_argument_is_not_used_for_saf_creation() -> None:
    handler = ACTIVITY.split('\"saveOutputFile\" -> {', 1)[1].split(
        "else -> result.notImplemented()", 1
    )[0]
    assert "call.argument<String>(\"mimeType\")" not in handler
    assert "val overwrite = call.argument<Boolean>(\"overwrite\") ?: false" in handler
    assert "val relativeDirectory = call.argument<String>(\"relativeDirectory\") ?: \"\"" in handler
    assert "saveOutputFile(fileName, tempPath, overwrite, relativeDirectory, treeUri)" in handler
    assert "outputExecutor.execute" in handler
    assert "runOnUiThread" in handler


def test_provider_output_stream_is_closed_even_when_source_open_fails() -> None:
    writer = (
        ROOT / "mobile" / "flutter" / "android" / "app" / "src" / "main"
        / "kotlin" / "com" / "einkxt" / "flutter" / "SafOutputWriter.kt"
    ).read_text(encoding="utf-8")
    save = ACTIVITY.split("private fun saveOutputFile", 1)[1].split(
        "private fun uniqueOutputName", 1
    )[0]

    assert "SafOutputWriter.copyFileToOutput(temporary)" in save
    assert "openOutput().use { destination ->" in writer
    assert "sourceFile.inputStream().use { source ->" in writer
    assert writer.index("openOutput().use") < writer.index("sourceFile.inputStream().use")
    assert "closesProviderOutputWhenTemporarySourceCannotBeOpened" in JVM_TEST
    assert "copiesTemporarySourceAndClosesProviderOutput" in JVM_TEST


def test_saf_output_handoff_accepts_only_converter_owned_cache_files() -> None:
    save = ACTIVITY.split("private fun saveOutputFile", 1)[1].split(
        "private fun uniqueOutputName", 1
    )[0]
    assert "CacheTempPolicy.validateOutputFile(cacheDir, tempPath)" in save
    assert 'candidate.parentFile != root' in CACHE_POLICY
    assert 'OWNED_PREFIX = "einkxt-output-"' in CACHE_POLICY
    assert 'OWNED_SUFFIX = ".bin"' in CACHE_POLICY
    assert "candidate.length() > MAX_OUTPUT_BYTES" in CACHE_POLICY
    assert "acceptsOnlyOwnedTopLevelOutputHandoffs" in CACHE_POLICY_TEST
    assert "rejectsFilesOutsideCacheAndFilesAboveTheTransferLimit" in CACHE_POLICY_TEST
    assert "rejectsMissingHandoffs" in CACHE_POLICY_TEST
