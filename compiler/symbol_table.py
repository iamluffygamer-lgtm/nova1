from enum import Enum, auto
from typing import Optional, Dict

class ScopeLevel(Enum):
    GLOBAL = auto()
    LOCAL = auto()

class SymbolTable:
    """Tracks variable declarations and their scopes."""
    def __init__(self, parent: Optional['SymbolTable'] = None):
        self.parent = parent
        self.symbols: Dict[str, ScopeLevel] = {}
        
        if parent is None:
            self.scope_level = ScopeLevel.GLOBAL
        else:
            self.scope_level = ScopeLevel.LOCAL

    def define(self, name: str) -> None:
        """Define a symbol in the current scope."""
        self.symbols[name] = self.scope_level

    def resolve(self, name: str) -> Optional[ScopeLevel]:
        """Look up a symbol's scope, traversing upwards if necessary."""
        if name in self.symbols:
            return self.symbols[name]
        
        if self.parent is not None:
            return self.parent.resolve(name)
            
        return None
