import json
import subprocess
import sys
import unittest
from pathlib import Path

SERVER = Path(__file__).resolve().parents[1] / '02_ChatGPT_Plugin/probe/server/probe.py'

def request(method, params=None, id=1):
    return {'jsonrpc': '2.0', 'id': id, 'method': method, 'params': params or {}}

def run(*messages):
    payload = ''.join(json.dumps(m) + '\n' for m in messages)
    p = subprocess.run([sys.executable, str(SERVER)], input=payload, text=True, capture_output=True, timeout=5, check=True)
    assert not p.stderr, p.stderr
    return [json.loads(line) for line in p.stdout.splitlines()]

class ProbeTests(unittest.TestCase):
    def test_initialize(self):
        r, = run(request('initialize', {'protocolVersion': '2025-11-25'}))
        self.assertEqual(r['result']['protocolVersion'], '2025-11-25')
    def test_list(self):
        r, = run(request('tools/list'))
        self.assertEqual([x['name'] for x in r['result']['tools']], ['connector_ping'])
    def test_challenge(self):
        r, = run(request('tools/call', {'name': 'connector_ping', 'arguments': {'challenge': 'BC-TEST-42'}}))
        data = json.loads(r['result']['content'][0]['text'])
        self.assertEqual(data['challenge'], 'BC-TEST-42')
        self.assertFalse(data['blender_connected'])
    def test_invalid(self):
        r, = run(request('tools/call', {'name': 'connector_ping', 'arguments': {'challenge': '../file'}}))
        self.assertEqual(r['error']['code'], -32602)
    def test_unknown_tool(self):
        r, = run(request('tools/call', {'name': 'execute_python'}))
        self.assertEqual(r['error']['code'], -32602)
    def test_notification(self):
        r, = run({'jsonrpc': '2.0', 'method': 'notifications/initialized'}, request('ping', id=2))
        self.assertEqual(r['id'], 2)
    def test_unknown_method(self):
        r, = run(request('unknown'))
        self.assertEqual(r['error']['code'], -32601)
    def test_manifest(self):
        root = SERVER.parents[1]
        self.assertEqual(json.loads((root/'plugin.json').read_text())['version'], '0.0.2')
        self.assertEqual(json.loads((root/'mcp.json').read_text())['mcpServers']['blender-probe']['type'], 'stdio')

if __name__ == '__main__':
    unittest.main()
