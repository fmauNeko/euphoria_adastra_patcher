from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from pathlib import Path, PurePosixPath
from typing import Final, assert_never

from patcher.glslbranch import branch_symbol_parity_diagnostics
from patcher.glslmodel import Diagnostic, ValidationReport
from patcher.glslparse import (
    ADASTRA,
    DEFINE,
    MARKER,
    PROGRAM_SUFFIXES,
    Directive,
    Reference,
    ShaderSource,
    directive as parse_directive,
    includes,
    reachable,
    read_sources,
    references,
)


_DIMENSIONS: Final = (
    ("world_moon", "DIM_ADASTRA_MOON"),
    ("world_mars", "DIM_ADASTRA_MARS"),
    ("world_venus", "DIM_ADASTRA_VENUS"),
    ("world_mercury", "DIM_ADASTRA_MERCURY"),
    ("world_glacio", "DIM_ADASTRA_GLACIO"),
    ("world_orbit", "DIM_ADASTRA_ORBIT"),
)
_COMMON: Final = "lib/common.glsl"
_PRESETS: Final = "lib/shaderSettings/adAstraPresets.glsl"
_DIMENSION_IN_CONDITION: Final = re.compile(
    r"(?:defined\s*\(?\s*)?(DIM_ADASTRA_[A-Z0-9_]+)\s*\)?",
)


def _balance_diagnostics(sources: Iterable[ShaderSource]) -> list[Diagnostic]:
    diagnostics: list[Diagnostic] = []
    for source in sources:
        stack: list[tuple[Directive, int, bool]] = []
        for line_number, line in enumerate(source.lines, start=1):
            parsed = parse_directive(line)
            if parsed is None:
                continue
            directive, _ = parsed
            match directive:
                case Directive.IF | Directive.IFDEF | Directive.IFNDEF:
                    stack.append((directive, line_number, False))
                case Directive.ELIF | Directive.ELSE:
                    if not stack:
                        diagnostics.append(Diagnostic(
                            "preprocessor-balance", source.relative, line_number,
                            f"#{directive} without an open conditional",
                        ))
                    elif stack[-1][2]:
                        diagnostics.append(Diagnostic(
                            "preprocessor-balance", source.relative, line_number,
                            f"#{directive} follows #else in the same conditional",
                        ))
                    elif directive is Directive.ELSE:
                        opening, opening_line, _ = stack[-1]
                        stack[-1] = (opening, opening_line, True)
                case Directive.ENDIF:
                    if stack:
                        stack.pop()
                    else:
                        diagnostics.append(Diagnostic(
                            "preprocessor-balance", source.relative, line_number,
                            "#endif without an open conditional",
                        ))
                case unreachable:
                    assert_never(unreachable)
        diagnostics.extend(
            Diagnostic(
                "preprocessor-balance", source.relative, line_number,
                f"unterminated #{directive} conditional",
            )
            for directive, line_number, _ in stack
        )
    return diagnostics


def _coverage_diagnostics(
    sources: tuple[ShaderSource, ...],
    wrappers: tuple[ShaderSource, ...],
) -> list[Diagnostic]:
    scoped = tuple(
        source for source in sources
        if source.relative.startswith(("lib/", "program/"))
    )
    definitions = {
        match.group(1)
        for source in wrappers
        for line in source.lines
        if (match := DEFINE.match(line)) is not None
    }
    return [
        Diagnostic(
            "macro-definition-coverage", path, line,
            f"{name} is referenced but no generated wrapper defines it",
        )
        for name, path, line in references(scoped, MARKER)
        if name not in definitions
    ]


def _include_resolution_diagnostics(
    shader_root: Path,
    wrappers: Iterable[ShaderSource],
) -> list[Diagnostic]:
    diagnostics: list[Diagnostic] = []
    for source in wrappers:
        for include, line in includes(source):
            relative = PurePosixPath(include.removeprefix("/"))
            if ".." in relative.parts or not (shader_root / relative).is_file():
                diagnostics.append(Diagnostic(
                    "include-resolution", source.relative, line,
                    f"include {include!r} does not resolve within the shaders tree",
                ))
    return diagnostics


def _branch_definitions(source: ShaderSource) -> Mapping[str, frozenset[str]]:
    branches: dict[str, set[str]] = {dimension: set() for _, dimension in _DIMENSIONS}
    stack: list[bool] = []
    current = ""
    for line in source.lines:
        parsed = parse_directive(line)
        if parsed is not None:
            directive, condition = parsed
            match directive:
                case Directive.IF | Directive.IFDEF | Directive.IFNDEF:
                    match = _DIMENSION_IN_CONDITION.fullmatch(condition)
                    dimension = match.group(1) if match is not None else ""
                    stack.append(bool(dimension))
                    if dimension:
                        current = dimension
                case Directive.ELIF:
                    if stack and stack[-1]:
                        match = _DIMENSION_IN_CONDITION.fullmatch(condition)
                        current = match.group(1) if match is not None else ""
                case Directive.ELSE:
                    if stack and stack[-1]:
                        current = ""
                case Directive.ENDIF:
                    if stack and stack.pop():
                        current = ""
                case unreachable:
                    assert_never(unreachable)
        definition = DEFINE.match(line)
        if current in branches and definition is not None and ADASTRA.fullmatch(definition.group(1)):
            branches[current].add(definition.group(1))
    return {dimension: frozenset(names) for dimension, names in branches.items()}


def _completeness_diagnostics(
    source_by_path: Mapping[str, ShaderSource],
    consumed: Mapping[str, Reference],
) -> list[Diagnostic]:
    presets = source_by_path.get(_PRESETS)
    if presets is None:
        return [Diagnostic("macro-completeness", _PRESETS, 1, "preset definition file is missing")]
    branches = _branch_definitions(presets)
    return [
        Diagnostic(
            "macro-completeness", reference[1], reference[2],
            f"{name} is consumed but missing from the {dimension} branch in {_PRESETS}",
        )
        for name, reference in consumed.items()
        for _, dimension in _DIMENSIONS
        if name not in branches[dimension]
    ]


def _include_order_diagnostics(
    source_by_path: Mapping[str, ShaderSource],
    consumed: Mapping[str, Reference],
) -> list[Diagnostic]:
    diagnostics: list[Diagnostic] = []
    programs = tuple(
        source for source in source_by_path.values()
        if Path(source.relative).suffix in PROGRAM_SUFFIXES
    )
    for source in programs:
        source_includes = includes(source)
        first_include = source_includes[0][0] if source_includes else ""
        target = source_by_path.get(first_include.removeprefix("/"))
        target_includes = includes(target) if target is not None else ()
        enters_common = first_include == f"/{_COMMON}" or (
            bool(target_includes) and target_includes[0][0] == f"/{_COMMON}"
        )
        if not enters_common:
            line = source_includes[0][1] if source_includes else 1
            diagnostics.append(Diagnostic(
                "include-order", source.relative, line,
                'first program include chain must enter "/lib/common.glsl"',
            ))

    common = source_by_path.get(_COMMON)
    if common is None:
        diagnostics.append(Diagnostic("include-order", _COMMON, 1, "common include file is missing"))
        return diagnostics
    preset_includes = tuple(
        line for include, line in includes(common) if include == f"/{_PRESETS}"
    )
    common_references = references((common,), ADASTRA)
    first_reference = min((line for _, _, line in common_references), default=None)
    if not preset_includes:
        diagnostics.append(Diagnostic(
            "include-order", _COMMON, 1,
            f'common.glsl must include "/{_PRESETS}"',
        ))
    elif first_reference is not None and preset_includes[0] >= first_reference:
        diagnostics.append(Diagnostic(
            "include-order", _COMMON, first_reference,
            "preset include must precede the first ADASTRA_* reference",
        ))

    graph = {
        path: tuple(include.removeprefix("/") for include, _ in includes(source))
        for path, source in source_by_path.items()
    }
    reachable_paths = reachable((source.relative for source in programs), graph)
    diagnostics.extend(
        Diagnostic(
            "include-order", path, line,
            f"{name} is consumed in a file unreachable from any program include chain",
        )
        for name, path, line in consumed.values()
        if path not in {_COMMON, _PRESETS} and path not in reachable_paths
    )
    return diagnostics


def validate(dist_dir: str | Path) -> ValidationReport:
    """Run textual structural checks; this is not a GLSL compiler."""
    shader_root = Path(dist_dir).resolve() / "shaders"
    if not shader_root.is_dir():
        diagnostic = Diagnostic("layout", "shaders", 1, "applied shaders directory is missing")
        return ValidationReport((diagnostic,), 0, 0, 0)

    sources = read_sources(shader_root)
    source_by_path = {source.relative: source for source in sources}
    wrapper_prefixes = tuple(f"{folder}/" for folder, _ in _DIMENSIONS)
    wrappers = tuple(
        source for source in sources if source.relative.startswith(wrapper_prefixes)
    )
    macro_references = references(sources, ADASTRA)
    consumed = {
        name: (name, path, line)
        for name, path, line in macro_references
        if name != "ADASTRA_PRESET"
    }
    diagnostics = _balance_diagnostics(sources)
    diagnostics.extend(_coverage_diagnostics(sources, wrappers))
    diagnostics.extend(_include_resolution_diagnostics(shader_root, wrappers))
    diagnostics.extend(_completeness_diagnostics(source_by_path, consumed))
    diagnostics.extend(branch_symbol_parity_diagnostics(sources))
    diagnostics.extend(_include_order_diagnostics(source_by_path, consumed))
    diagnostics.sort(key=lambda diagnostic: (
        diagnostic.path, diagnostic.line, diagnostic.check, diagnostic.message,
    ))
    return ValidationReport(
        tuple(diagnostics), len(sources), len(wrappers), len(consumed),
    )
