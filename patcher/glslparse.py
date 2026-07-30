from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Final, TypeAlias


Reference: TypeAlias = tuple[str, str, int]
Include: TypeAlias = tuple[str, int]


@dataclass(frozen=True, slots=True)
class ShaderSource:
    relative: str
    lines: tuple[str, ...]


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
