"""Re-extract JetBrains IDE plugins whose install was interrupted.

Gateway downloads each plugin as a zip into the IDE system directory and
extracts it into the plugins path while the IDE backend is starting; the
backend launch can cut the extraction short, leaving a plugin directory with
missing or truncated jars (observed with Air: "Failed to load the ACP
registry"). Gateway only reinstalls a plugin whose directory is missing, so the
broken state persists in the IDE data volume across restarts and rebuilds.

This compares every downloaded plugin zip with its extracted directory and
re-extracts it (staged, then swapped in with a rename) when files are missing
or truncated, including when the directory is missing altogether.
Restart the IDE backend after a repair. Never fails the container start.
"""

import shutil
import sys
import zipfile
from pathlib import Path

DEVCONTAINER_ROOT = Path("/.jbdevcontainer")
# Gateway's per-IDE system directory, holding the downloaded plugin zips.
DOWNLOADS_GLOB = "JetBrains/*/plugins/*.zip"
# idea.plugins.path, inside the IDE data volume.
PLUGINS_ROOT = DEVCONTAINER_ROOT / "data" / "JetBrains"


def plugin_directory_name(archive: zipfile.ZipFile) -> str | None:
    top_levels = {name.split("/", 1)[0] for name in archive.namelist()}
    return top_levels.pop() if len(top_levels) == 1 else None


def is_complete(archive: zipfile.ZipFile, plugins_path: Path) -> bool:
    for entry in archive.infolist():
        if entry.is_dir():
            continue
        extracted = plugins_path / entry.filename
        if not extracted.is_file() or extracted.stat().st_size != entry.file_size:
            return False
    return True


def reextract(archive: zipfile.ZipFile, plugins_path: Path, directory_name: str) -> None:
    staging = plugins_path / f".{directory_name}.staging"
    shutil.rmtree(staging, ignore_errors=True)
    archive.extractall(staging)
    target = plugins_path / directory_name
    shutil.rmtree(target, ignore_errors=True)
    (staging / directory_name).rename(target)
    shutil.rmtree(staging, ignore_errors=True)


def repair_plugin(zip_path: Path) -> None:
    plugins_path = PLUGINS_ROOT / zip_path.parent.parent.name
    try:
        with zipfile.ZipFile(zip_path) as archive:
            directory_name = plugin_directory_name(archive)
            if directory_name is None or archive.testzip() is not None:
                return
            if is_complete(archive, plugins_path):
                return
            reextract(archive, plugins_path, directory_name)
    except (OSError, zipfile.BadZipFile) as error:
        print(f"repair_ide_plugins: skipped {zip_path.name}: {error}", file=sys.stderr)
        return
    print(f"repair_ide_plugins: re-extracted {directory_name} (restart the IDE backend)")


def main() -> None:
    for zip_path in sorted(DEVCONTAINER_ROOT.glob(DOWNLOADS_GLOB)):
        repair_plugin(zip_path)


if __name__ == "__main__":
    main()
