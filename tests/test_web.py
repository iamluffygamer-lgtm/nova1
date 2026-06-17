import pytest
import json
from unittest.mock import Mock

from compiler.lexer.lexer import Lexer
from compiler.parser.parser import Parser
from compiler.compiler import Compiler
from vm.vm import VirtualMachine

from stdlib.web import NovaRequest, NovaResponse, NovaWebApp

def test_vm_bridge():
    code = """
def add(a, b):
    return a + b
"""
    lexer = Lexer(code)
    parser = Parser(lexer.tokenize())
    ast = parser.parse_program()
    compiler = Compiler()
    bytecode = compiler.compile(ast)
    vm = VirtualMachine()
    vm.load_program(bytecode)
    vm.run()

    fn = vm.heap.get('add')
    result = vm.call_nova_function(fn, [3, 4])
    assert result == 7

def test_nova_request_parsing():
    mock_flask_req = Mock()
    mock_flask_req.method = "GET"
    mock_flask_req.path = "/greet"
    mock_flask_req.args = {"name": "Kapil"}
    mock_flask_req.form = {}
    mock_flask_req.headers = {"X-Test": "123"}
    mock_flask_req.cookies = {}
    mock_flask_req.cookies = {}
    mock_flask_req.is_json = False

    req = NovaRequest(mock_flask_req)
    assert req.method == "GET"
    assert req.path == "/greet"
    assert req.params["name"] == "Kapil"
    assert req.headers["X-Test"] == "123"
    assert req.body == {}

def test_app_json():
    vm = VirtualMachine()
    app = NovaWebApp(vm)
    res = app.json({"message": "hello"})
    assert res.status == 200
    assert res.headers["Content-Type"] == "application/json"
    assert json.loads(res.body) == {"message": "hello"}

def test_app_error():
    vm = VirtualMachine()
    app = NovaWebApp(vm)
    res = app.error(404, "not found")
    assert res.status == 404
    assert res.headers["Content-Type"] == "application/json"
    assert json.loads(res.body) == {"error": "not found"}

def test_route_registration():
    vm = VirtualMachine()
    app = NovaWebApp(vm)
    
    mock_handler = Mock()
    app.get("/", mock_handler)
    
    assert ("GET", "/") in app._routes
    assert app._routes[("GET", "/")] == mock_handler

def test_handler_dispatch():
    code = """
import web
let app = web.App()

def mock_handler(req):
    return app.html("ok")
"""
    lexer = Lexer(code)
    parser = Parser(lexer.tokenize())
    ast = parser.parse_program()
    compiler = Compiler()
    bytecode = compiler.compile(ast)
    vm = VirtualMachine()
    vm.load_program(bytecode)
    vm.run()

    handler = vm.heap.get('mock_handler')
    
    mock_flask_req = Mock()
    mock_flask_req.method = "GET"
    mock_flask_req.path = "/"
    mock_flask_req.args = {}
    mock_flask_req.form = {}
    mock_flask_req.headers = {}
    mock_flask_req.cookies = {}
    mock_flask_req.cookies = {}
    mock_flask_req.is_json = False

    req = NovaRequest(mock_flask_req)
    result = vm.call_nova_function(handler, [req])
    
    assert isinstance(result, NovaResponse)
    assert result.status == 200
    assert result.body == "ok"

def test_escape():
    from stdlib.web import escape, safe_text
    
    # Test 1
    assert escape("<html>") == "&lt;html&gt;"
    
    # Test 2
    escaped_script = escape("<script>alert('Nova')</script>")
    assert "<script>" not in escaped_script
    assert escaped_script == "&lt;script&gt;alert(&#x27;Nova&#x27;)&lt;/script&gt;"
    
    # Test 3
    assert escape("Hello & Goodbye") == "Hello &amp; Goodbye"
    
    # Test 4
    assert escape('"Nova"') == "&quot;Nova&quot;"
    
    # Verify safe_text wrapper
    assert safe_text("<html>") == "&lt;html&gt;"


def test_route_params_single():
    mock_flask_req = Mock()
    mock_flask_req.method = 'GET'
    mock_flask_req.path = '/user/5'
    mock_flask_req.args = {}
    mock_flask_req.form = {}
    mock_flask_req.headers = {}
    mock_flask_req.cookies = {}
    mock_flask_req.is_json = False
    
    req = NovaRequest(mock_flask_req, {'id': '5'})
    assert req.params['id'] == '5'

def test_route_params_multiple():
    mock_flask_req = Mock()
    mock_flask_req.method = 'GET'
    mock_flask_req.path = '/user/7/post/12'
    mock_flask_req.args = {}
    mock_flask_req.form = {}
    mock_flask_req.headers = {}
    mock_flask_req.cookies = {}
    mock_flask_req.is_json = False
    
    req = NovaRequest(mock_flask_req, {'user_id': '7', 'post_id': '12'})
    assert req.params['user_id'] == '7'
    assert req.params['post_id'] == '12'

def test_route_params_existing_query():
    mock_flask_req = Mock()
    mock_flask_req.method = 'GET'
    mock_flask_req.path = '/search'
    mock_flask_req.args = {'q': 'nova'}
    mock_flask_req.form = {}
    mock_flask_req.headers = {}
    mock_flask_req.cookies = {}
    mock_flask_req.is_json = False
    
    req = NovaRequest(mock_flask_req)
    assert req.params['q'] == 'nova'

def test_route_params_merge():
    mock_flask_req = Mock()
    mock_flask_req.method = 'GET'
    mock_flask_req.path = '/user/5'
    mock_flask_req.args = {'q': 'test'}
    mock_flask_req.form = {}
    mock_flask_req.headers = {}
    mock_flask_req.cookies = {}
    mock_flask_req.is_json = False
    
    req = NovaRequest(mock_flask_req, {'id': '5'})
    assert req.params['id'] == '5'
    assert req.params['q'] == 'test'

def test_route_params_override():
    mock_flask_req = Mock()
    mock_flask_req.method = 'GET'
    mock_flask_req.path = '/user/5'
    mock_flask_req.args = {'id': '999'}
    mock_flask_req.form = {}
    mock_flask_req.headers = {}
    mock_flask_req.cookies = {}
    mock_flask_req.is_json = False
    
    req = NovaRequest(mock_flask_req, {'id': '5'})
    assert req.params['id'] == '5'

