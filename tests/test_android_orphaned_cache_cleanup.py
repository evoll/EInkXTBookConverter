"""Guard startup cleanup of interrupted Android SAF cache handoffs."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ANDROID = (
    ROOT / "mobile" / "flutter" / "android" / "app" / "src" / "main"
    / "kotlin" / "com" / "einkxt" / "flutter"
)
ACTIVITY = (ANDROID / "MainActivity.kt").read_text(encoding="utf-8")
CLEANUP = (ANDROID / "CacheTempCleanup.kt").read_text(encoding="utf-8")
JVM_TEST = (
    ROOT / "mobile" / "flutter" / "android" / "app" / "src" / "test"
    / "kotlin" / "com" / "einkxt" / "flutter" / "CacheTempCleanupTest.kt"
).read_text(encoding="utf-8")


def test_startup_removes_orphaned_saf_cache_handoffs() -> None:
    configure = ACTIVITY.split("override fun configureFlutterEngine", 1)[1].split(
        "MethodChannel(", 1
    )[0]
    assert "synchronized(startupCleanupLock)" in configure
    assert "if (!startupCleanupCompleted)" in configure
    assert "CacheTempCleanup.removeOrphanedFiles(cacheDir)" in configure


def test_cleanup_is_limited_to_owned_top_level_regular_files() -> None:
    assert 'listOf("einkxt-folder-", "einkxt-output-")' in CLEANUP
    assert "cacheDir.listFiles() ?: return 0" in CLEANUP
    assert "!entry.isFile" in CLEANUP
    assert "entry.name.startsWith(prefix)" in CLEANUP
    assert "runCatching { entry.delete() }" in CLEANUP


def test_cleanup_policy_has_jvm_regression_coverage() -> None:
    assert "removesOnlyOwnedTopLevelTemporaryFiles" in JVM_TEST
    assert "handlesMissingOrNonDirectoryCacheRoots" in JVM_TEST
    assert "other-cache.bin" in JVM_TEST
    assert "einkxt-folder-nested" in JVM_TEST
