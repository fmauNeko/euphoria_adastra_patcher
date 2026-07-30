from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys
import tomllib
from typing import TypeAlias

import pytest

from patcher.document import DocumentError, load_baseline, render_patches_doc
from patcher.manifest import load_manifest


ROOT = Path(__file__).resolve().parents[1]
JsonValue: TypeAlias = (
    str | int | float | bool | None | list["JsonValue"] | dict[str, "JsonValue"]
)


def _run_document() -> bytes:
    result = subprocess.run(
        [sys.executable, "-m", "patcher", "document"],
        cwd=ROOT,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr.decode()
    return (ROOT / "docs" / "PATCHES.md").read_bytes()


def test_patches_doc_drift() -> None:
    first = _run_document()
    second = _run_document()
    expected = render_patches_doc(
        load_manifest(ROOT / "patches" / "manifest.toml"),
        load_baseline(ROOT / "patches" / "baseline.json"),
    ).encode("utf-8")

    assert first == second
    assert (ROOT / "docs" / "PATCHES.md").read_bytes() == expected
    assert first == expected

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    expected_steps = (
        "1. **Drop the new pack version next to the old one.**",
        "2. **Run `verify-base --pack <new>` to see drift.**",
        "3. **Run `check --pack <new>` for per-operation anchor status.**",
        "4. **Fix stale anchors in the manifest.**",
        "5. **Run `baseline --write`.**",
        "6. **Run `apply` and `validate`.**",
        "7. **Run `pytest`.**",
        "8. **Run `document` and commit.**",
    )
    assert all(step in readme for step in expected_steps)


@pytest.mark.parametrize(
    ("payload", "expected_message"),
    [
        ([], "must be a JSON object"),
        ({"pack_name": 1, "files": []}, "'pack_name' must be a non-empty string"),
        ({"pack_name": "fixture", "files": {}}, "'files' must be an array"),
        ({"pack_name": "fixture", "files": [None]}, "file entry 1 must be an object"),
        (
            {"pack_name": "fixture", "files": [{"path": "x", "sha256": "y", "size": "1"}]},
            "file entry 1 must contain path, sha256, and size",
        ),
        (
            {"pack_name": "fixture", "files": [{"path": "../x", "sha256": "y", "size": 1}]},
            "must be a relative POSIX path",
        ),
    ],
)
def test_baseline_schema_errors_name_source_file(
    tmp_path: Path,
    payload: list[JsonValue] | dict[str, JsonValue],
    expected_message: str,
) -> None:
    # Given
    baseline_path = tmp_path / "patches" / "baseline.json"
    baseline_path.parent.mkdir()
    baseline_path.write_text(json.dumps(payload), encoding="utf-8")

    # When
    with pytest.raises(DocumentError) as error:
        load_baseline(baseline_path)

    # Then
    assert str(baseline_path) in str(error.value)
    assert expected_message in str(error.value)


def test_science_doc() -> None:
    manifest = tomllib.loads(
        (ROOT / "patches" / "manifest.toml").read_text(encoding="utf-8"),
    )
    preset_op = next(
        op for op in manifest["op"] if op["id"] == "create-adastra-presets"
    )
    macro_names = set(
        re.findall(
            r"^\s*#define\s+(ADASTRA_[A-Z0-9_]+)\b",
            preset_op["content"],
            re.MULTILINE,
        ),
    )
    science = (ROOT / "docs" / "SCIENCE.md").read_text(encoding="utf-8")

    assert len(macro_names) == 25
    assert all(macro in science for macro in macro_names)

    section_matches = list(
        re.finditer(r"^## (Moon|Mercury|Mars|Venus|Glacio|Orbits)\s*$", science, re.MULTILINE),
    )
    assert [match.group(1) for match in section_matches] == [
        "Moon",
        "Mercury",
        "Mars",
        "Venus",
        "Glacio",
        "Orbits",
    ]
    for index, match in enumerate(section_matches):
        end = section_matches[index + 1].start() if index + 1 < len(section_matches) else len(science)
        section = science[match.start() : end]
        assert "### Tempering deviations" in section
        assert len(re.findall(r"https?://[^)\s]+", section)) >= 3


def test_audit_and_qa_docs() -> None:
    inventory = json.loads(
        (ROOT / "patches" / "directive_inventory.json").read_text(encoding="utf-8"),
    )
    audit = (ROOT / "docs" / "AUDIT-shaders-properties.md").read_text(
        encoding="utf-8",
    )
    rendered_directives = set(
        re.findall(r"^\|\s*\d+\s*\|\s*`([^`]+)`\s*\|", audit, re.MULTILINE),
    )
    inventory_directives = {entry["directive"] for entry in inventory}
    assert rendered_directives == inventory_directives
    assert all(
        marker in audit
        for marker in ("STATUS: OPEN", "a123", "ShaderPack.java", "sunPathRotation")
    )

    qa = (ROOT / "docs" / "INGAME_QA.md").read_text(encoding="utf-8")
    dimension_ids = (
        "ad_astra:moon",
        "ad_astra:mars",
        "ad_astra:venus",
        "ad_astra:mercury",
        "ad_astra:glacio",
        "ad_astra:earth_orbit",
        "ad_astra:moon_orbit",
        "ad_astra:mars_orbit",
        "ad_astra:venus_orbit",
        "ad_astra:mercury_orbit",
        "ad_astra:glacio_orbit",
    )
    assert all(dimension_id in qa for dimension_id in dimension_ids)
    assert "Mars sun path visibly tilted" in qa
    assert "SHADOW_QUALITY/COLORED_LIGHTING settings-interaction check" in qa
