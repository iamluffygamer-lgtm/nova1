import json
import html
from flask import Flask, request, Response

import re

def escape(text):
    return html.escape(str(text))

def safe_text(text):
    return escape(text)

def redirect(url: str):
    return NovaResponse(
        body="",
        status=302,
        headers={"Location": url}
    )

class NovaRequest:
    def __init__(self, flask_req, path_kwargs=None):
        self.method = flask_req.method
        self.path = flask_req.path
        self.params = dict(flask_req.args)
        if path_kwargs:
            self.params.update(path_kwargs)
        self.form = dict(flask_req.form)
        self.headers = dict(flask_req.headers)
        self.cookies = dict(flask_req.cookies)
        if flask_req.is_json:
            self.body = flask_req.get_json(silent=True) or {}
        else:
            self.body = {}

class NovaResponse:
    def __init__(self, body, status=200, headers=None):
        self.body = body
        self.status = status
        self.headers = headers or {}
        self._cookies_to_set = []
        self._cookies_to_clear = []

    def set_cookie(self, name: str, value: str):
        self._cookies_to_set.append((name, value))
        return self

    def clear_cookie(self, name: str):
        self._cookies_to_clear.append(name)
        return self

class NovaWebApp:
    def __init__(self, vm):
        self._vm = vm
        self._routes = {}
        self._flask = Flask(__name__)

    def _dispatch(self, handler, **kwargs):
        nova_req = NovaRequest(request, kwargs)
        result = self._vm.call_nova_function(handler, [nova_req])
        flask_response = Response(result.body, status=result.status, headers=result.headers)
        for name, value in getattr(result, "_cookies_to_set", []):
            flask_response.set_cookie(name, value, httponly=True, samesite="Lax")
        for name in getattr(result, "_cookies_to_clear", []):
            flask_response.delete_cookie(name)
        return flask_response

    def _register_route(self, method, path, handler):
        self._routes[(method, path)] = handler
        flask_path = re.sub(r':([a-zA-Z_][a-zA-Z0-9_]*)', r'<\1>', path)
        self._flask.add_url_rule(
            flask_path,
            endpoint=f"{method}_{path}",
            view_func=lambda h=handler, **kwargs: self._dispatch(h, **kwargs),
            methods=[method]
        )

    def get(self, path, handler):
        self._register_route("GET", path, handler)

    def post(self, path, handler):
        self._register_route("POST", path, handler)

    def put(self, path, handler):
        self._register_route("PUT", path, handler)

    def delete(self, path, handler):
        self._register_route("DELETE", path, handler)

    def json(self, data):
        return NovaResponse(
            body=json.dumps(data),
            status=200,
            headers={"Content-Type": "application/json"}
        )

    def html(self, content):
        return NovaResponse(
            body=content,
            status=200,
            headers={"Content-Type": "text/html"}
        )

    def redirect(self, location, status=302):
        return NovaResponse(
            body="",
            status=status,
            headers={"Location": location}
        )

    def error(self, status, message):
        return NovaResponse(
            body=json.dumps({"error": message}),
            status=status,
            headers={"Content-Type": "application/json"}
        )

    def run(self, port):
        print(f"Nova web server running on port {port}")
        self._flask.run(port=port)
