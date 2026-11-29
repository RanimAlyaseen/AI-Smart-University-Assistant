"""Example-based mock server for frontend work (V0.2). Standard library + PyYAML only.
Serves the contract in openapi.yaml under /api/v1:
* returns the named example chosen with header `Prefer: example=<name>` (else the first example, else a value synthesised
  from the schema's required fields);
* enforces the contract's request rules that the frontend must handle: unsafe methods without X-CSRF-Token -> 403,
  If-Match missing -> 428, weak or non-numeric If-Match -> 412; returns ETag "1" where the contract declares one.
It keeps no state and performs no business logic. Usage: python tools/mock_server.py openapi/openapi.yaml [port]"""
import sys, re, json, yaml
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
spec = yaml.safe_load(open(sys.argv[1])); PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 4010
S = spec["components"]["schemas"]; BASE = "/api/v1"
ROUTES = [(re.compile("^" + re.sub(r"\{[^}]+\}", "[^/]+", p) + "$"), p) for p in sorted(spec["paths"], key=lambda p: p.count("{"))]
def synth(s, depth=0):
    if "$ref" in s: return synth(S[s["$ref"].split("/")[-1]], depth + 1)
    for k in ("allOf", "anyOf", "oneOf"):
        if k in s and "properties" not in s: return synth(s[k][0], depth + 1)
    if "const" in s: return s["const"]
    if "examples" in s: return s["examples"][0]
    if "enum" in s: return s["enum"][0]
    t = s.get("type"); t = t[0] if isinstance(t, list) else t
    if t == "object" or "properties" in s:
        return {k: synth(v, depth + 1) for k, v in s.get("properties", {}).items() if k in s.get("required", [])} if depth < 8 else {}
    if t == "array": return []
    if t == "integer": return s.get("minimum", 1)
    if t == "number": return s.get("minimum", 0)
    if t == "boolean": return False
    if t == "null": return None
    f = s.get("format")
    return {"uuid": "00000000-0000-4000-8000-000000000000", "date": "2026-12-01", "date-time": "2026-12-01T09:00:00Z"}.get(f, "string")
class H(BaseHTTPRequestHandler):
    def _send(self, code, body=None, ctype="application/json", headers=()):
        self.send_response(code)
        for k, v in headers: self.send_header(k, v)
        if body is not None:
            data = json.dumps(body).encode(); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
        else: self.send_header("Content-Length", "0"); self.end_headers()
    def _problem(self, status, code, title): self._send(status, {"type": f"https://sua.example/problems/{code.lower()}", "title": title, "status": status, "code": code}, "application/problem+json")
    def _handle(self, method):
        path = self.path.split("?")[0]
        if not path.startswith(BASE): return self._problem(404, "NOT_FOUND", "Not found")
        path = path[len(BASE):]
        tpl = next((p for rx, p in ROUTES if rx.match(path)), None)
        if tpl is None or method not in spec["paths"][tpl]: return self._problem(404, "NOT_FOUND", "Not found")
        op = spec["paths"][tpl][method]
        if method in ("post", "put", "patch", "delete") and op["security"] != [] and not self.headers.get("X-CSRF-Token"):
            return self._problem(403, "CSRF_FAILED", "CSRF token missing")
        if any(p.get("$ref", "").endswith("/IfMatch") for p in op.get("parameters", [])):
            im = self.headers.get("If-Match")
            if im is None: return self._problem(428, "PRECONDITION_REQUIRED", "If-Match header is required")
            if not re.fullmatch(r'"[1-9][0-9]*"', im): return self._problem(412, "PRECONDITION_FAILED", "Strong ETag required")
        n = int(self.headers.get("Content-Length") or 0)
        if n: self.rfile.read(n)
        code = next(c for c in op["responses"] if c.startswith("2"))
        resp = op["responses"][code]; hdrs = [("ETag", '"1"')] if "headers" in resp and "ETag" in resp["headers"] else []
        if code == "204": return self._send(204, None, headers=hdrs)
        c = resp["content"]["application/json"]; want = (self.headers.get("Prefer") or "").removeprefix("example=")
        exs = c.get("examples", {})
        body = exs[want]["value"] if want in exs else (next(iter(exs.values()))["value"] if exs else c.get("example", synth(c["schema"])))
        self._send(int(code), body, headers=hdrs + [("X-Mock-Example", want if want in exs else ("first" if exs else "synthesised"))])
    def do_GET(self): self._handle("get")
    def do_POST(self): self._handle("post")
    def do_PUT(self): self._handle("put")
    def do_PATCH(self): self._handle("patch")
    def do_DELETE(self): self._handle("delete")
    def log_message(self, *a): pass
if __name__ == "__main__":
    print(f"mock API on http://127.0.0.1:{PORT}{BASE}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
