from __future__ import annotations

import argparse
from collections.abc import Callable
import json
from pathlib import Path
import shutil
import sys
from tempfile import mkdtemp, TemporaryDirectory
from time import sleep
from typing import Final, TypeAlias

from patcher.archive import default_archive_path, write_archive
from patcher.baseline import verify, write as write_baseline
from patcher.document import DocumentError, write_documents
from patcher.engine import OpError, PackError, apply, check
from patcher.glslcheck import ValidationReport, validate
from patcher.manifest import ManifestError, load_manifest


DEFAULT_PACK: Final = Path("ComplementaryReimagined_r5.8.1 + EuphoriaPatches_1.9.3")
DEFAULT_OUT: Final = Path(
    "dist/ComplementaryReimagined_r5.8.1 + EuphoriaPatches_1.9.3 + AdAstra",
)
MANIFEST_PATH: Final = Path("patches/manifest.toml")
BASELINE_PATH: Final = Path("patches/baseline.json")
FILESYSTEM_RETRY_ATTEMPTS: Final = 3
FILESYSTEM_RETRY_DELAY_SECONDS: Final = 0.05
JsonValue: TypeAlias = (
    str | int | float | bool | None | list["JsonValue"] | dict[str, "JsonValue"]
)
FileSystemOperation: TypeAlias = Callable[[], Path | None]


def _not_implemented(_args: argparse.Namespace) -> int:
    print("not implemented", file=sys.stderr)
    return 2


def _load_baseline() -> dict[str, JsonValue]:
    with BASELINE_PATH.open("rb") as handle:
        try:
            baseline = json.load(handle)
        except json.JSONDecodeError as error:
            raise PackError(f"baseline {BASELINE_PATH}: invalid JSON: {error}") from error
    if not isinstance(baseline, dict):
        raise PackError(f"baseline {BASELINE_PATH}: must be a JSON object")
    return baseline


def _retry_filesystem_operation(operation: FileSystemOperation) -> None:
    for attempt in range(FILESYSTEM_RETRY_ATTEMPTS):
        try:
            operation()
        except OSError:
            if attempt == FILESYSTEM_RETRY_ATTEMPTS - 1:
                raise
            sleep(FILESYSTEM_RETRY_DELAY_SECONDS * (2**attempt))
        else:
            return


def _apply_command(args: argparse.Namespace) -> int:
    try:
        manifest = load_manifest(MANIFEST_PATH)
        output = args.out.resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        staging_root = Path(
            mkdtemp(prefix=f".{output.name}.tmp-", dir=output.parent),
        )
        cleanup_safe = True
        try:
            staged_output = staging_root / "new"
            previous_output = staging_root / "previous"
            apply(args.pack, manifest, staged_output)
            if output.exists() and not output.is_dir():
                raise PackError(f"output path already exists: {output}")
            if output.exists():
                _retry_filesystem_operation(lambda: output.rename(previous_output))
            try:
                _retry_filesystem_operation(lambda: staged_output.rename(output))
            except OSError:
                if previous_output.exists():
                    try:
                        _retry_filesystem_operation(lambda: previous_output.rename(output))
                    except OSError:
                        cleanup_safe = False
                        raise
                raise
        finally:
            if cleanup_safe:
                _retry_filesystem_operation(lambda: shutil.rmtree(staging_root))
    except (ManifestError, OpError, PackError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


def _package_command(args: argparse.Namespace) -> int:
    archive_path = args.out if args.out is not None else default_archive_path(args.dist)
    try:
        report = write_archive(args.dist, archive_path)
    except (PackError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    print(
        f"packaged {report.file_count} files and "
        f"{report.directory_count} directories into {report.archive_path}",
    )
    return 0


def _check_command(args: argparse.Namespace) -> int:
    try:
        manifest = load_manifest(MANIFEST_PATH)
        report = check(args.pack, manifest)
    except (ManifestError, OpError, PackError, OSError) as error:
        print(error, file=sys.stderr)
        return 1

    id_width = max((len(result.op_id) for result in report.results), default=len("op id"))
    id_width = max(id_width, len("op id"))
    print(f"{'op id':<{id_width}} | status")
    print(f"{'-' * id_width}-+-----------------")
    for result in report.results:
        print(f"{result.op_id:<{id_width}} | {result.status}")
    if not report.all_ok:
        return 1
    if not args.deep:
        return 0

    try:
        with TemporaryDirectory(prefix="adastra-patcher-") as temporary:
            output = Path(temporary) / "applied"
            apply(args.pack, manifest, output)
            validation = validate(output)
    except (OpError, PackError, OSError, UnicodeError) as error:
        print(error, file=sys.stderr)
        return 1
    return _print_validation(validation)


def _print_validation(report: ValidationReport) -> int:
    for diagnostic in report.diagnostics:
        print(diagnostic, file=sys.stderr)
    if not report.all_ok:
        return 1
    print(
        "GLSL validation ok: "
        f"{report.shader_file_count} shader files, "
        f"{report.wrapper_file_count} generated wrappers, "
        f"{report.consumed_macro_count} consumed ADASTRA macros",
    )
    return 0


def _validate_command(args: argparse.Namespace) -> int:
    try:
        report = validate(args.dist)
    except (OSError, UnicodeError) as error:
        print(error, file=sys.stderr)
        return 1
    return _print_validation(report)


def _verify_base_command(args: argparse.Namespace) -> int:
    try:
        baseline = _load_baseline()
        report = verify(args.pack, baseline, BASELINE_PATH)
    except (OSError, PackError) as error:
        print(error, file=sys.stderr)
        return 1

    if not report.pack_name_matches:
        print(
            f"baseline {BASELINE_PATH}: pack name does not match pack folder name: "
            f"{baseline['pack_name']!r}",
            file=sys.stderr,
        )

    path_width = max((len(result.path) for result in report.results), default=len("path"))
    path_width = max(path_width, len("path"))
    print(f"{'path':<{path_width}} | status")
    print(f"{'-' * path_width}-+-----------------")
    for result in report.results:
        print(f"{result.path:<{path_width}} | {result.status}")
    return 0 if report.all_ok else 1


def _baseline_command(args: argparse.Namespace) -> int:
    if not args.write:
        print("not implemented", file=sys.stderr)
        return 2
    try:
        manifest = load_manifest(MANIFEST_PATH)
        write_baseline(args.pack, manifest, BASELINE_PATH)
    except (ManifestError, OpError, PackError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


def _document_command(_args: argparse.Namespace) -> int:
    try:
        write_documents(
            MANIFEST_PATH,
            BASELINE_PATH,
            Path("docs/PATCHES.md"),
            Path("README.md"),
        )
    except (DocumentError, ManifestError, OSError, UnicodeError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="patcher")
    subparsers = parser.add_subparsers(dest="command")

    apply_parser = subparsers.add_parser("apply")
    apply_parser.add_argument("--pack", type=Path, default=DEFAULT_PACK)
    apply_parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    apply_parser.set_defaults(handler=_apply_command)

    package_parser = subparsers.add_parser("package")
    package_parser.add_argument("--dist", type=Path, default=DEFAULT_OUT)
    package_parser.add_argument("--out", type=Path, default=None)
    package_parser.set_defaults(handler=_package_command)

    check_parser = subparsers.add_parser("check")
    check_parser.add_argument("--pack", type=Path, default=DEFAULT_PACK)
    check_parser.add_argument("--deep", action="store_true")
    check_parser.set_defaults(handler=_check_command)

    validate_parser = subparsers.add_parser("validate")
    validate_parser.add_argument("--dist", type=Path, required=True)
    validate_parser.set_defaults(handler=_validate_command)

    verify_base_parser = subparsers.add_parser("verify-base")
    verify_base_parser.add_argument("--pack", type=Path, default=DEFAULT_PACK)
    verify_base_parser.set_defaults(handler=_verify_base_command)

    baseline_parser = subparsers.add_parser("baseline")
    baseline_parser.add_argument("--pack", type=Path, default=DEFAULT_PACK)
    baseline_parser.add_argument("--write", action="store_true")
    baseline_parser.set_defaults(handler=_baseline_command)

    document_parser = subparsers.add_parser("document")
    document_parser.set_defaults(handler=_document_command)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if getattr(args, "handler", None) is None:
        parser.print_usage()
        return 0

    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
