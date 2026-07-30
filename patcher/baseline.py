from __future__ import annotations

import json
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Any, Literal, TypeAlias

from patcher.engine import PackError
from patcher.manifest import Manifest


BaselineStatus: TypeAlias = Literal["ok", "changed", "missing"]


@dataclass(frozen=True, slots=True)
class BaselineResult:
    path: str
    status: BaselineStatus


@dataclass(frozen=True, slots=True)
class BaselineReport:
    pack_name_matches: bool
    results: tuple[BaselineResult, ...]

    @property
    def all_ok(self) -> bool:
        return self.pack_name_matches and all(result.status == "ok" for result in self.results)


def _sha256_file(path: Path) -> tuple[str, int]:
    digest = sha256(path.read_bytes()).hexdigest()
    return digest, path.stat().st_size


def _file_entries(pack_dir: Path, manifest: Manifest) -> list[Path]:
    required_paths: set[Path] = set()
    for op in manifest.ops:
        target = pack_dir / op.target
        if target.is_file():
            required_paths.add(Path(op.target))
        elif target.is_dir():
            for path in target.rglob("*"):
                if path.is_file():
                    required_paths.add(path.relative_to(pack_dir))
    required_paths.add(Path("shaders/dimension.properties"))

    world0_root = pack_dir / "shaders" / "world0"
    if world0_root.exists():
        for path in world0_root.rglob("*"):
            if path.is_file():
                required_paths.add(path.relative_to(pack_dir))

    return sorted(required_paths, key=lambda path: path.as_posix())


def generate(pack_dir: str | Path, manifest: Manifest) -> dict[str, Any]:
    pack = Path(pack_dir).resolve()
    if not pack.is_dir():
        raise PackError(f"pack directory does not exist: {pack}")

    files: list[dict[str, Any]] = []
    for relative_path in _file_entries(pack, manifest):
        absolute_path = pack / relative_path
        if not absolute_path.is_file():
            raise PackError(f"baseline source missing: {relative_path.as_posix()}")
        digest, size = _sha256_file(absolute_path)
        files.append({"path": relative_path.as_posix(), "sha256": digest, "size": size})

    return {"pack_name": pack.name, "files": files}


def write(pack_dir: str | Path, manifest: Manifest, baseline_path: str | Path) -> dict[str, Any]:
    baseline = generate(pack_dir, manifest)
    destination = Path(baseline_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(baseline, sort_keys=True, indent=2)
    with destination.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(f"{payload}\n")
    return baseline


def _baseline_files(
    baseline: dict[str, Any],
    baseline_path: str | Path,
) -> list[dict[str, Any]]:
    files = baseline.get("files")
    if not isinstance(files, list):
        raise PackError(f"baseline {baseline_path}: 'files' must be an array")
    result: list[dict[str, Any]] = []
    for index, entry in enumerate(files, start=1):
        if not isinstance(entry, dict):
            raise PackError(f"baseline {baseline_path}: file entry {index} must be a table")
        path = entry.get("path")
        sha = entry.get("sha256")
        size = entry.get("size")
        if not isinstance(path, str) or not isinstance(sha, str) or not isinstance(size, int):
            raise PackError(
                f"baseline {baseline_path}: file entry {index} must contain string path, "
                "string sha256, and integer size",
            )
        result.append({"path": path, "sha256": sha, "size": size})
    return sorted(result, key=lambda entry: entry["path"])


def verify(
    pack_dir: str | Path,
    baseline: dict[str, Any],
    baseline_path: str | Path,
) -> BaselineReport:
    pack = Path(pack_dir).resolve()
    if not pack.is_dir():
        raise PackError(f"pack directory does not exist: {pack}")

    baseline_pack_name = baseline.get("pack_name")
    if not isinstance(baseline_pack_name, str):
        raise PackError(f"baseline {baseline_path}: 'pack_name' must be a string")

    results: list[BaselineResult] = []
    for entry in _baseline_files(baseline, baseline_path):
        relative_path = entry["path"]
        absolute_path = pack / Path(relative_path)
        if not absolute_path.exists():
            results.append(BaselineResult(relative_path, "missing"))
            continue
        if not absolute_path.is_file():
            results.append(BaselineResult(relative_path, "changed"))
            continue
        digest, size = _sha256_file(absolute_path)
        status: BaselineStatus = "ok" if digest == entry["sha256"] and size == entry["size"] else "changed"
        results.append(BaselineResult(relative_path, status))

    return BaselineReport(pack.name == baseline_pack_name, tuple(results))
