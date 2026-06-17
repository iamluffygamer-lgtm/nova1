import sqlite3

import threading

class NovaDBConnection:
    def __init__(self, path: str):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.lock = threading.Lock()

    def execute(self, sql: str, *args):
        if len(args) == 1 and isinstance(args[0], (list, tuple)):
            params = args[0]
        else:
            params = args
            
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute(sql, params)
            self.conn.commit()

    def query(self, sql: str, *args):
        if len(args) == 1 and isinstance(args[0], (list, tuple)):
            params = args[0]
        else:
            params = args
            
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def close(self):
        self.conn.close()
