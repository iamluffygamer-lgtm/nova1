import math
import time
import json
from typing import Dict, Any
from .memory import NovaModule, NovaRuntimeError

class ModuleLoader:
    def __init__(self, vm=None):
        self.vm = vm
        self.module_cache: Dict[str, NovaModule] = {}
        self.register_stdlib()

    def register_stdlib(self):
        # --- math ---
        math_attrs = {
            "sqrt": math.sqrt,
            "abs": abs,
            "pow": math.pow,
            "min": min,
            "max": max
        }
        self.module_cache["math"] = NovaModule("math", math_attrs)

        # --- io ---
        def io_read(path: str) -> str:
            with open(path, "r", encoding="utf-8") as f:
                return f.read()

        def io_write(path: str, text: str):
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)

        io_attrs = {
            "read": io_read,
            "write": io_write
        }
        self.module_cache["io"] = NovaModule("io", io_attrs)

        # --- string ---
        string_attrs = {
            "upper": lambda s: str(s).upper(),
            "lower": lambda s: str(s).lower(),
            "trim": lambda s: str(s).strip(),
            "split": lambda s, d: str(s).split(d)
        }
        self.module_cache["string"] = NovaModule("string", string_attrs)

        # --- time ---
        time_attrs = {
            "now": time.time,
            "sleep": time.sleep
        }
        self.module_cache["time"] = NovaModule("time", time_attrs)

        # --- json ---
        json_attrs = {
            "parse": json.loads,
            "stringify": json.dumps
        }
        self.module_cache["json"] = NovaModule("json", json_attrs)

        # --- web ---
        try:
            from stdlib.web import NovaWebApp, escape, safe_text, redirect
            self.module_cache["web"] = NovaModule("web", {
                "App": lambda: NovaWebApp(self.vm),
                "escape": escape,
                "safe_text": safe_text,
                "redirect": redirect
            })
        except ImportError:
            pass

        # --- db ---
        try:
            from stdlib.db import NovaDBConnection
            self.module_cache["db"] = NovaModule("db", {
                "connect": lambda path: NovaDBConnection(path)
            })
        except ImportError:
            pass

        # --- auth ---
        try:
            import stdlib.auth
            self.module_cache["auth"] = NovaModule("auth", {
                "register": stdlib.auth.register,
                "login": stdlib.auth.login,
                "set_session": stdlib.auth.set_session,
                "logged_in": stdlib.auth.logged_in,
                "current_user": stdlib.auth.current_user,
                "clear_session": stdlib.auth.clear_session,
                "register_form": stdlib.auth.register_form,
                "login_form": stdlib.auth.login_form
            })
        except ImportError:
            pass

    def import_module(self, module_name: str) -> NovaModule:
        if module_name in self.module_cache:
            return self.module_cache[module_name]
        
        # Here we would normally load and compile .nova files
        # But for now, we just raise an error if not found since only stdlib is requested
        raise NovaRuntimeError(f"Module '{module_name}' not found")
