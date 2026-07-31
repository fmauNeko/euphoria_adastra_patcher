from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Final
import zipfile

from patcher.engine import PackError


# Iris mounts a `.zip` shaderpack through java.nio ZipFileSystem and resolves the pack
# root by checking `zipSystem.getPath("shaders")` first, only falling back to a full
# `Files.walk(root)` scan for the first directory ending in `shaders`. Writing
# `shaders/` at the archive root keeps Iris on the deterministic fast path.
SHADERS_DIRECTORY: Final = "shaders"

# Fixed metadata keeps the archive byte-reproducible across machines and runs: the ZIP
# epoch floor for timestamps, POSIX permissions, and a pinned create_system so Windows
# and Linux emit identical bytes.
ZIP_EPOCH: Final = (1980, 1, 1, 0, 0, 0)
FILE_PERMISSIONS: Final = 0o644
DIRECTORY_PERMISSIONS: Final = 0o755
UNIX_CREATE_SYSTEM: Final = 3
MSDOS_DIRECTORY_FLAG: Final = 0x10
COMPRESS_LEVEL: Final = 9


@dataclass(frozen=True, slots=True)
class ArchiveReport:
    archive_path: Path
    file_count: int
    directory_count: int


def _zip_info(name: str, *, is_directory: bool) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name, date_time=ZIP_EPOCH)
    info.create_system = UNIX_CREATE_SYSTEM
    if is_directory:
        info.external_attr = (DIRECTORY_PERMISSIONS << 16) | MSDOS_DIRECTORY_FLAG
        info.compress_type = zipfile.ZIP_STORED
    else:
        info.external_attr = FILE_PERMISSIONS << 16
        info.compress_type = zipfile.ZIP_DEFLATED
    return info


def default_archive_path(dist_dir: str | Path) -> Path:
    """Sibling `<dist>.zip` beside the pack tree.

    Built by concatenation rather than `Path.with_suffix`, which would truncate at the
    final dot of a versioned pack name such as `... + EuphoriaPatches_1.9.3 + AdAstra`.
    """
    dist = Path(dist_dir)
    return dist.parent / f"{dist.name}.zip"


def write_archive(dist_dir: str | Path, archive_path: str | Path) -> ArchiveReport:
    """Zip a patched pack tree into an Iris-loadable archive."""
    dist = Path(dist_dir).resolve()
    archive = Path(archive_path).resolve()

    if not dist.is_dir():
        raise PackError(f"dist directory does not exist: {dist}")
    if not (dist / SHADERS_DIRECTORY).is_dir():
        raise PackError(
            f"dist directory has no {SHADERS_DIRECTORY}/ directory, "
            f"Iris would not load it: {dist}",
        )
    if archive == dist or dist in archive.parents:
        raise PackError(f"archive path must be outside the dist directory: {archive}")
    if archive.exists() and not archive.is_file():
        raise PackError(f"archive path exists and is not a file: {archive}")

    entries = sorted(dist.rglob("*"), key=lambda path: path.relative_to(dist).as_posix())
    file_count = 0
    directory_count = 0

    archive.parent.mkdir(parents=True, exist_ok=True)
    staging = archive.parent / f".{archive.name}.tmp"
    try:
        with zipfile.ZipFile(staging, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
            for source in entries:
                name = source.relative_to(dist).as_posix()
                if source.is_dir():
                    bundle.writestr(_zip_info(f"{name}/", is_directory=True), b"")
                    directory_count += 1
                else:
                    bundle.writestr(
                        _zip_info(name, is_directory=False),
                        source.read_bytes(),
                        compresslevel=COMPRESS_LEVEL,
                    )
                    file_count += 1
        staging.replace(archive)
    finally:
        staging.unlink(missing_ok=True)

    return ArchiveReport(archive, file_count, directory_count)
