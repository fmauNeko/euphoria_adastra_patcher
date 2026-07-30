from __future__ import annotations

from patcher.glslmodel import Diagnostic
from patcher.glslparse import (
    GLSL_TYPE_NAMES,
    ShaderSource,
    declared_identifiers,
    identifier_reference_lines,
    macro_definitions,
    preset_overworld_branches,
)


def branch_symbol_parity_diagnostics(
    sources: tuple[ShaderSource, ...],
) -> list[Diagnostic]:
    libraries = tuple(
        source for source in sources if source.relative.startswith("lib/")
    )
    declarations = {
        source.relative: declared_identifiers(source) for source in libraries
    }
    macros = frozenset(
        name for source in sources for name in macro_definitions(source)
    )
    diagnostics: list[Diagnostic] = []
    reported: set[tuple[str, str, str, int]] = set()
    for branch_source in sources:
        for branch in preset_overworld_branches(branch_source):
            missing = branch.overworld - branch.preset - macros - GLSL_TYPE_NAMES
            for name in sorted(missing):
                for consumer in libraries:
                    if (
                        consumer.relative == branch_source.relative
                        or name in declarations[consumer.relative]
                    ):
                        continue
                    for line in identifier_reference_lines(consumer, name):
                        key = (branch_source.relative, name, consumer.relative, line)
                        if key in reported:
                            continue
                        reported.add(key)
                        diagnostics.append(Diagnostic(
                            "branch-symbol-parity", consumer.relative, line,
                            f"{name} is declared by the OVERWORLD branch in "
                            f"{branch_source.relative} but missing from its ADASTRA_PRESET branch",
                        ))
    return diagnostics
