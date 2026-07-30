from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, TypeAlias


CheckName: TypeAlias = Literal[
    "layout",
    "preprocessor-balance",
    "macro-definition-coverage",
    "include-resolution",
    "macro-completeness",
    "branch-symbol-parity",
    "include-order",
]


@dataclass(frozen=True, slots=True)
class Diagnostic:
    check: CheckName
    path: str
    line: int
    message: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: [{self.check}] {self.message}"


@dataclass(frozen=True, slots=True)
class ValidationReport:
    diagnostics: tuple[Diagnostic, ...]
    shader_file_count: int
    wrapper_file_count: int
    consumed_macro_count: int

    @property
    def all_ok(self) -> bool:
        return not self.diagnostics
