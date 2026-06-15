from dataclasses import dataclass
from typing import Optional

@dataclass
class ParserError(Exception):
    line: int
    column: int
    expected: str
    actual: str

    def __str__(self) -> str:
        return (f"ParserError at line {self.line}, col {self.column}: "
                f"Expected '{self.expected}', but got '{self.actual}'.")
