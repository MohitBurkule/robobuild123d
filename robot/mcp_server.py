"""`robot mcp` stdio server (B5): the verifier as MCP tools for an LLM client.

JSON-RPC 2.0 over stdio (one JSON object per line). Tools:
  schema()                      design.json JSON Schema + buildable summary
  catalog(kind?, query?)        catalogue entries with props
  validate(design)              validate a design.json, errors in the one envelope
  explain(id)                   what a finding id means
  diff(a, b)                    two report dicts -> regression diff
  guide(section?)               the GUIDE.md text (optionally one ## section)
  build(design, out?)           design.json -> spec.json, verified at the inner tier
  verify(spec, tier?)           a spec.json path or object -> the compact report; only tier "full" can pass

Responses are capped (default 16 kB) - oversize results are truncated with a
note, and catalog/validate page long output. `handle(msg)` is the testable core;
`main()` runs the stdin loop.
"""

from __future__ import annotations

import json
import sys

MAX_BYTES = 16_000
PROTOCOL_VERSION = "2024-11-05"


def _tool(name, description, props=None, required=None):
    return {"name": name, "description": description,
            "inputSchema": {"type": "object", "properties": props or {}, "required": required or []}}


TOOLS = [
    _tool("schema", "JSON Schema of design.json plus what the generator can build today"),
    _tool("catalog", "Catalogue entries; kind filters (motor, battery, esc, wheel...), query is a substring",
          {"kind": {"type": "string"}, "query": {"type": "string"}, "offset": {"type": "integer"}}),
    _tool("validate", "Validate a design.json; returns the hypothesis or errors in the one envelope",
          {"design": {"type": "object"}}, ["design"]),
    _tool("explain", "What a finding id means and how to act on it", {"id": {"type": "string"}}, ["id"]),
    _tool("diff", "Diff two report dicts; regressed=true when findings got worse",
          {"a": {"type": "object"}, "b": {"type": "object"}}, ["a", "b"]),
    _tool("build", "Build a design.json into a spec.json and judge it at the inner tier; `complete` false means it is not a pass yet",
          {"design": {"type": "object"}, "out": {"type": "string"}}, ["design"]),
    _tool("verify", "Verify a spec (path to spec.json, or the object). tier `inner` while editing; only `full` can pass",
          {"spec": {"type": ["string", "object"]}, "tier": {"type": "string", "enum": ["inner", "full"]}}, ["spec"]),
    _tool("guide", "The verifier guide (optionally one '## Section')", {"section": {"type": "string"}}),
]


def _cap(text, limit=MAX_BYTES):
    if len(text) <= limit:
        return text, False
    return text[:limit] + "\n...[truncated]", True


def _result(payload):
    return {"content": [{"type": "text", "text": payload if isinstance(payload, str) else json.dumps(payload)}]}


def guide_section(section=None) -> tuple:
    """(text, found): the guide, or the `##` section whose heading starts with (else contains) `section`."""
    from pathlib import Path

    text = (Path(__file__).parent / "GUIDE.md").read_text()
    if not section:
        return text, True
    parts = text.split("\n## ")
    heads = [p.split("\n", 1)[0].lstrip("# ") for p in parts]
    want = section.lower().lstrip("# ")
    hit = next((k for k, h in enumerate(heads) if h.lower().startswith(want)), None)
    if hit is None:
        hit = next((k for k, h in enumerate(heads) if want in h.lower()), None)
    if hit is None:
        return f"no section matching {section!r}; sections: " + ", ".join(heads), False
    return ("## " if hit else "") + parts[hit], True


def _build(design, out):
    import tempfile
    from pathlib import Path

    from . import build_cmd

    out = Path(out or tempfile.mkdtemp(prefix="robot_"))
    out.mkdir(parents=True, exist_ok=True)
    path = out / "design.json"
    path.write_text(json.dumps(design))
    res = build_cmd.run(path, out, export=False)
    return {**res, "spec": str(out / build_cmd.slug_of(design, path) / "spec.json") if res["files"] else None}


def _verify(target, tier):
    from . import checks, spec as spec_mod
    from .llm_report import compact

    if tier not in ("inner", "full"):
        raise ValueError(f"tier {tier!r}: use `inner` or `full`")
    sp = spec_mod.load(target) if isinstance(target, str) else spec_mod.Spec(target)
    opts = checks.Options()
    opts.tier = tier
    rep = checks.verify(sp, opts)
    return {"verdict": rep.verdict, "not_judged": list(rep.unjudged), **compact(rep.to_dict(), budget_chars=MAX_BYTES - 2000)}


def _call_tool(name, args):
    from . import catalog as catalog_mod
    from .checks.explain import explain
    from .design_io import schema as schema_fn, validate
    from .diffcmd import diff_reports

    if name == "schema":
        return _result(schema_fn())
    if name == "catalog":
        rows = []
        for e in catalog_mod.catalog():
            if args.get("kind") and e.kind != args["kind"]:
                continue
            if args.get("query") and args["query"].lower() not in e.id.lower() and args["query"].lower() not in e.name.lower():
                continue
            rows.append({"id": e.id, "kind": e.kind, "name": e.name, "mass_g": e.mass_g, "props": e.props})
        kinds = sorted({e.kind for e in catalog_mod.catalog()})
        if args.get("kind") and args["kind"] not in kinds:
            return {**_result({"error": f"no kind {args['kind']!r}", "kinds": kinds}), "isError": True}
        start, page = max(int(args.get("offset") or 0), 0), []
        for row in rows[start:]:
            if len(json.dumps([*page, row])) > MAX_BYTES - 500:
                break
            page.append(row)
        nxt = start + len(page)
        return _result({"count": len(rows), "shown": len(page), "offset": start, "next_offset": nxt if nxt < len(rows) else None, "entries": page})
    if name == "validate":
        design = args.get("design") or {}
        if isinstance(design, dict) and "parts" in design:
            return {**_result({"ok": False, "errors": [{"code": "wrong_file", "field": "parts", "message": "this is a spec.json (it has `parts`), not a design.json",
                                                        "hint": "judge it with the tool `verify`; `validate` and `build` take a design.json (tool `schema`)"}]}), "isError": True}
        h, user, errors = validate(design)
        return _result({"ok": not errors, "hypothesis": h.to_dict() if h is not None else None,
                        "user": user, "errors": errors})
    if name == "explain":
        return _result(explain(args.get("id", "")))
    if name == "diff":
        return _result(diff_reports(args.get("a") or {}, args.get("b") or {}))
    if name == "guide":
        return _result(_cap(guide_section(args.get("section"))[0])[0])
    if name == "build":
        return _result(_build(args.get("design") or {}, args.get("out")))
    if name == "verify":
        return _result(_verify(args.get("spec"), args.get("tier") or "full"))
    return {"content": [{"type": "text", "text": f"unknown tool {name!r}"}], "isError": True}


def handle(msg: dict) -> dict | None:
    """One JSON-RPC message in, response dict out (None for notifications)."""
    method = msg.get("method", "")
    mid = msg.get("id")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": mid, "result": {"protocolVersion": PROTOCOL_VERSION,
                "serverInfo": {"name": "robot-antweight", "version": "1.0"},
                "capabilities": {"tools": {}}}}
    if method == "notifications/initialized" or mid is None:
        return None
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = msg.get("params") or {}
        try:
            return {"jsonrpc": "2.0", "id": mid, "result": _call_tool(params.get("name", ""), params.get("arguments") or {})}
        except Exception as e:
            return {"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": f"{type(e).__name__}: {e}"}],
                    "isError": True}}
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"unknown method {method!r}"}}


def main():
    wire, sys.stdout = sys.stdout, sys.stderr       # progress lines of a build or verify must not mix with the protocol
    try:
        _serve(wire)
    finally:
        sys.stdout = wire


def _serve(wire):
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            msg = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
            wire.write(json.dumps(msg) + "\n")
            wire.flush()
            continue
        resp = handle(msg)
        if resp is not None:
            wire.write(json.dumps(resp) + "\n")
            wire.flush()


def add_cli(sub):
    p = sub.add_parser("mcp", help="run the MCP stdio server (JSON-RPC over stdin/stdout)")
    p.set_defaults(func=lambda a: (main(), 0)[1])
