from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Final, Literal, TypeAlias, assert_never


Reference: TypeAlias = tuple[str, str, int]
Include: TypeAlias = tuple[str, int]
_BranchState: TypeAlias = Literal["inactive", "preset", "overworld"]
_BranchFrame: TypeAlias = tuple[bool, _BranchState, bool, set[str], set[str]]


@dataclass(frozen=True, slots=True)
class ShaderSource:
    relative: str
    lines: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class BranchDeclarations:
    preset: frozenset[str]
    overworld: frozenset[str]


class Directive(StrEnum):
    IF = "if"
    IFDEF = "ifdef"
    IFNDEF = "ifndef"
    ELIF = "elif"
    ELSE = "else"
    ENDIF = "endif"


SHADER_SUFFIXES: Final = frozenset({".vsh", ".fsh", ".csh", ".glsl"})
PROGRAM_SUFFIXES: Final = frozenset({".vsh", ".fsh", ".csh"})
DEFINE: Final = re.compile(r"^\s*#\s*define\s+([A-Z][A-Z0-9_]*)\b")
MARKER: Final = re.compile(r"\b(?:DIM_ADASTRA_[A-Z0-9_]+|ADASTRA_PRESET)\b")
ADASTRA: Final = re.compile(r"\bADASTRA_[A-Z0-9_]+\b")
_DIRECTIVE: Final = re.compile(r"^\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b(.*)$")
_INCLUDE: Final = re.compile(r'^\s*#\s*include\s+"(/[^"]+)"')
_ANY_DEFINE: Final = re.compile(r"^\s*#\s*define\s+([A-Za-z_]\w*)\b")
_PREPROCESSOR: Final = re.compile(r"^\s*#")
_DEFINED_NAME: Final = re.compile(
    r"(?:defined\s+([A-Za-z_]\w*)|defined\s*\(\s*([A-Za-z_]\w*)\s*\))",
)
_IDENTIFIER: Final = r"[A-Za-z_]\w*"
GLSL_TYPE_NAMES: Final = frozenset({
    "atomic_uint", "bool", "double", "float", "int", "uint",
    *(f"{prefix}vec{size}" for prefix in ("", "b", "d", "i", "u") for size in range(2, 5)),
    *(f"{prefix}mat{columns}{suffix}" for prefix in ("", "d") for columns in range(2, 5)
      for suffix in ("", *(f"x{rows}" for rows in range(2, 5)))),
})
_TYPE_NAME: Final = rf"(?:{'|'.join(sorted(GLSL_TYPE_NAMES))}|[iu]?sampler\w*|[iu]?image\w*)"
_QUALIFIER: Final = (
    r"(?:attribute|buffer|centroid|coherent|const|flat|highp|in|inout|invariant|"
    r"layout\s*\([^)]*\)|lowp|mediump|noperspective|out|patch|precise|readonly|"
    r"restrict|sample|shared|smooth|uniform|varying|volatile|writeonly)"
)
_DECLARATION_START: Final = re.compile(
    rf"^\s*(?:(?:{_QUALIFIER})\s+)*(?:{_TYPE_NAME})\s+({_IDENTIFIER})(.*)$",
)
_PARAMETER_DECLARATION: Final = re.compile(
    rf"(?:[(,]\s*)(?:(?:{_QUALIFIER})\s+)*(?:{_TYPE_NAME})\s+({_IDENTIFIER})\b",
)
_DECLARATOR_NAME: Final = re.compile(rf"^\s*({_IDENTIFIER})\b")


def _strip_comments(text: str) -> tuple[str, ...]:
    lines: list[str] = []
    in_block = False
    for raw_line in text.splitlines():
        clean: list[str] = []
        index = 0
        while index < len(raw_line):
            if in_block:
                end = raw_line.find("*/", index)
                if end < 0:
                    index = len(raw_line)
                else:
                    in_block = False
                    index = end + 2
            elif raw_line.startswith("//", index):
                index = len(raw_line)
            elif raw_line.startswith("/*", index):
                in_block = True
                index += 2
            else:
                clean.append(raw_line[index])
                index += 1
        lines.append("".join(clean))
    return tuple(lines)


def read_sources(shader_root: Path) -> tuple[ShaderSource, ...]:
    paths = sorted(
        (path for path in shader_root.rglob("*") if path.suffix in SHADER_SUFFIXES),
        key=lambda path: path.relative_to(shader_root).as_posix(),
    )
    return tuple(
        ShaderSource(
            path.relative_to(shader_root).as_posix(),
            _strip_comments(path.read_text(encoding="utf-8")),
        )
        for path in paths
    )


def directive(line: str) -> tuple[Directive, str] | None:
    match = _DIRECTIVE.match(line)
    if match is None:
        return None
    return Directive(match.group(1)), match.group(2).strip()


def _variable_names(line: str) -> tuple[str, ...]:
    match = _DECLARATION_START.match(line)
    if match is None or match.group(2).lstrip().startswith("("):
        return ()
    declaration = f"{match.group(1)}{match.group(2)}"
    segments: list[str] = []
    start = 0
    depth = 0
    for index, character in enumerate(declaration):
        if character in "([{":
            depth += 1
        elif character in ")]}" and depth:
            depth -= 1
        elif character == "," and depth == 0:
            segments.append(declaration[start:index])
            start = index + 1
    segments.append(declaration[start:])
    return tuple(
        name_match.group(1)
        for segment in segments
        if (name_match := _DECLARATOR_NAME.match(segment)) is not None
    )


def declared_identifiers(source: ShaderSource) -> frozenset[str]:
    declared = {
        match.group(1)
        for line in source.lines
        if (match := _ANY_DEFINE.match(line)) is not None
    }
    for line in source.lines:
        declaration = _DECLARATION_START.match(line)
        if declaration is not None:
            declared.add(declaration.group(1))
            declared.update(_variable_names(line))
        declared.update(
            match.group(1) for match in _PARAMETER_DECLARATION.finditer(line)
        )
    return frozenset(declared)


def macro_definitions(source: ShaderSource) -> frozenset[str]:
    return frozenset(
        match.group(1)
        for line in source.lines
        if (match := _ANY_DEFINE.match(line)) is not None
    )


def identifier_reference_lines(source: ShaderSource, name: str) -> tuple[int, ...]:
    pattern = re.compile(rf"(?<![.\w]){re.escape(name)}\b")
    return tuple(
        line_number
        for line_number, line in enumerate(source.lines, start=1)
        if _PREPROCESSOR.match(line) is None and pattern.search(line) is not None
    )


def preset_overworld_branches(source: ShaderSource) -> tuple[BranchDeclarations, ...]:
    branches: list[BranchDeclarations] = []
    stack: list[_BranchFrame] = []
    brace_depth = 0
    for line in source.lines:
        parsed = directive(line)
        if parsed is not None:
            current_directive, condition = parsed
            match current_directive:
                case Directive.IF | Directive.IFDEF | Directive.IFNDEF:
                    defined = _DEFINED_NAME.fullmatch(condition)
                    is_split = (
                        current_directive is Directive.IF
                        and defined is not None
                        and (defined.group(1) or defined.group(2)) == "ADASTRA_PRESET"
                    )
                    state: _BranchState = "preset" if is_split else "inactive"
                    stack.append((is_split, state, False, set(), set()))
                case Directive.ELIF:
                    if stack and stack[-1][0]:
                        is_split, _, _, preset, overworld = stack[-1]
                        defined = _DEFINED_NAME.fullmatch(condition)
                        is_overworld = (
                            defined is not None
                            and (defined.group(1) or defined.group(2)) == "OVERWORLD"
                        )
                        state = "overworld" if is_overworld else "inactive"
                        stack[-1] = (is_split, state, is_overworld, preset, overworld)
                case Directive.ELSE:
                    if stack and stack[-1][0]:
                        is_split, _, saw_overworld, preset, overworld = stack[-1]
                        stack[-1] = (is_split, "inactive", saw_overworld, preset, overworld)
                case Directive.ENDIF:
                    if stack:
                        is_split, _, saw_overworld, preset, overworld = stack.pop()
                        if is_split and saw_overworld:
                            branches.append(BranchDeclarations(
                                frozenset(preset), frozenset(overworld),
                            ))
                case unreachable:
                    assert_never(unreachable)

        if parsed is None and brace_depth == 0:
            names = _variable_names(line)
            active = next((frame for frame in reversed(stack) if frame[0]), None)
            if names and active is not None:
                match active[1]:
                    case "preset":
                        active[3].update(names)
                    case "overworld":
                        active[4].update(names)
                    case "inactive":
                        pass
                    case unreachable:
                        assert_never(unreachable)
        if parsed is None:
            brace_depth += line.count("{") - line.count("}")
    return tuple(branches)


def references(
    sources: Iterable[ShaderSource],
    pattern: re.Pattern[str],
) -> tuple[Reference, ...]:
    found: list[Reference] = []
    for source in sources:
        for line_number, line in enumerate(source.lines, start=1):
            definition = DEFINE.match(line)
            defined_name = definition.group(1) if definition is not None else ""
            found.extend(
                (match.group(0), source.relative, line_number)
                for match in pattern.finditer(line)
                if match.group(0) != defined_name
            )
    return tuple(found)


def includes(source: ShaderSource) -> tuple[Include, ...]:
    return tuple(
        (match.group(1), line_number)
        for line_number, line in enumerate(source.lines, start=1)
        if (match := _INCLUDE.match(line)) is not None
    )


def reachable(starts: Iterable[str], graph: Mapping[str, tuple[str, ...]]) -> frozenset[str]:
    pending = list(starts)
    reached: set[str] = set()
    while pending:
        path = pending.pop()
        if path in reached:
            continue
        reached.add(path)
        pending.extend(graph.get(path, ()))
    return frozenset(reached)
