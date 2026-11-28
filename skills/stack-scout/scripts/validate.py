"""Check a stack.json before it is rendered: schema, facts behind every subject, required fields, prose rules.

  python validate.py STACK_JSON [--facts FILE]
      prints {"ok": true} (exit 0; with "warnings" when a string may name the client) or
      {"ok": false, "errors": [...]} (exit 2). Each error starts with the JSON path of the field to fix.

Prose may name tools and versions, but no fact-shaped piece: a count, a percentage, a price, a date or a
licence. Those come only from the facts file. No private term may appear anywhere in the stack.
"""
import json
import pathlib
import re
import sys

import common
import guard
import schema

MONTHS = ("january|february|march|april|may|june|july|august|september|october|november|december|"
          "jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec")
FACT_SHAPES = [re.compile(p, re.IGNORECASE) for p in [
    r"\b\d+(?:\.\d+)?\s?[kKmM]\b",                                         # 40k, 1.2M
    r"\b\d{1,3}(?:,\d{3})+\b",                                             # 12,000
    r"\b\d[\d,.]*\s+(?:stars?|forks?|downloads?|contributors?|commits?|users?|issues?)\b",
    r"\d\s?%|\bpercent\b",
    r"[$€£₹]\s?\d[\d,.]*|\d[\d,.]*\s?[$€£₹]",
    r"\b(?:USD|INR|EUR|GBP|Rs\.?)\s?\d[\d,.]*|\d[\d,.]*\s?(?:USD|INR|EUR|GBP)\b",
    r"\b\d{4}-\d{2}-\d{2}\b",
    rf"\b(?:{MONTHS})\.?\s+\d{{4}}\b",
    r"\b(?:in|since|by|until)\s+(?:19[9]\d|20\d\d)\b",
    r"\d\s?★",                                                        # 40 stars drawn as a symbol
    r"\b\d+(?:\.\d+)?\s+(?:thousand|million|billion)\b",                  # 1.2 million
    r"\bQ[1-4]\s+(?:19|20)\d\d\b",                                         # Q3 2024
    r"\b(?:L|A)?GPL(?:v\d)?\b",                                            # GPLv3, LGPL: a licence with no id
    r"\bApache\s+2(?:\.0)?\b",                                             # Apache 2.0
]]


def load_licences() -> dict:
    return json.loads((common.ROOT / "data" / "licences.json").read_text(encoding="utf-8"))


def prose_errors(text: str, licences: dict) -> list:
    """The fact-shaped pieces in text (empty when the text is allowed)."""
    found = [m.group(0) for pattern in FACT_SHAPES for m in pattern.finditer(text)]
    for lid in licences["ids"]:
        # whole token: not inside "commit"; a full stop or "-licensed" after it still counts ("MIT.", "MIT-licensed")
        m = re.search(rf"(?<![\w.-]){re.escape(lid)}(?!\w|\.\w|-(?!licen[cs]ed\b))", text, re.IGNORECASE)
        if m:
            found.append(m.group(0))
    low = text.lower()
    found += [phrase for phrase in licences["phrases"] if phrase.lower() in low]
    return list(dict.fromkeys(found))


def _strings(node, path="$"):
    """Every (path, string) in a JSON value."""
    if isinstance(node, str):
        yield path, node
    elif isinstance(node, dict):
        for key, value in node.items():
            yield from _strings(value, f"{path}.{key}")
    elif isinstance(node, list):
        for i, value in enumerate(node):
            yield from _strings(value, f"{path}[{i}]")


def _prose(stack):
    """(path, text) for every prose field the rules apply to."""
    for i, layer in enumerate(stack["layers"]):
        base = f"$.layers[{i}]"
        yield f"{base}.choice", layer["choice"]
        yield f"{base}.reason", layer["reason"]
        yield f"{base}.alternative.name", layer["alternative"]["name"]
        yield f"{base}.alternative.why_not", layer["alternative"]["why_not"]
        for j, risk in enumerate(layer["risks"]):
            yield f"{base}.risks[{j}]", risk
    for i, cap in enumerate(stack["capabilities"]):
        yield f"$.capabilities[{i}].name", cap["name"]
    for i, item in enumerate(stack["accepted"]):
        yield f"$.accepted[{i}].what", item["what"]


def _terms():
    """(private, extracted) from terms.json. A damaged file fails closed: names could slip through otherwise."""
    path = common.state_dir() / "terms.json"
    if not path.exists():
        return set(), set()
    damaged = common.CoreError("terms.json is damaged: run guard.py terms again")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise damaged from None
    if not isinstance(data, dict):
        raise damaged
    out = []
    for key in ("private", "extracted"):
        items = data.get(key) or []
        if not isinstance(items, list) or not all(isinstance(t, str) for t in items):
            raise damaged
        out.append({t for t in items if t.strip()})
    return out[0], out[1]


def _blocked(stack, private, extracted) -> list:
    """Paths of strings the search guard would block, using the guard's own matching (parts, variants)."""
    if not private and not extracted:
        return []
    tech = guard.load_words("tech-terms.txt")
    return [path for path, text in _strings(stack) if guard.check(text, private, extracted, tech)]


def warnings(stack: dict) -> list:
    """Strings that contain a term extracted from the SOW: maybe a client name, maybe a false positive."""
    _, extracted = _terms()
    return [f"{path}: may name the client (extracted term)" for path in _blocked(stack, set(), extracted)]


def validate(stack: dict, facts: list, rules: dict, licences: dict) -> list:
    """Every error in stack, in the card's order; [] when it may be rendered."""
    errors = schema.validate(stack, schema.load("stack"))
    if errors:
        return errors
    if not isinstance(facts, list) or not all(
            isinstance(f, dict) and isinstance(f.get("subject"), str) and isinstance(f.get("field"), str) for f in facts):
        raise common.CoreError("the facts file is damaged: each fact needs a subject and a field")
    have = {(f["subject"], f["field"]) for f in facts}
    subjects = {f["subject"] for f in facts}
    used = []
    for i, layer in enumerate(stack["layers"]):
        used += [(f"$.layers[{i}].projects[{j}]", p["subject"]) for j, p in enumerate(layer["projects"])]
        used += [(f"$.layers[{i}].services[{j}]", s["subject"]) for j, s in enumerate(layer["services"])]
    used += [(f"$.accepted[{i}]", a["subject"]) for i, a in enumerate(stack["accepted"])]
    used += [(f"$.cost.parts[{i}]", p["subject"]) for i, p in enumerate(stack["cost"]["parts"])]
    for path, subject in used:
        if subject not in subjects:
            errors.append(f"{path}.subject: no facts for {subject}")
    for path, subject in used:
        if subject.startswith("github:") and subject in subjects and ".projects[" in path:
            for field in rules["required_fields"]:
                if (subject, field) not in have:
                    errors.append(f"{path}.subject: {subject} has no {field} fact")
    for path, text in _prose(stack):
        for piece in prose_errors(text, licences):
            errors.append(f'{path}: fact-shaped text "{piece}"')
    private, _ = _terms()
    errors += [f"{path}: private term" for path in _blocked(stack, private, set())]
    layers = {layer["layer"]: layer for layer in stack["layers"]}
    for i, cap in enumerate(stack["capabilities"]):
        layer = layers.get(cap["layer"])
        if layer is None:
            errors.append(f"$.capabilities[{i}].layer: no layer named {cap['layer']!r}")
        elif cap["outcome"] == "project" and not layer["projects"]:
            errors.append(f"$.capabilities[{i}]: outcome project, but layer {cap['layer']!r} has no projects")
        elif cap["outcome"] == "service" and not layer["services"]:
            errors.append(f"$.capabilities[{i}]: outcome service, but layer {cap['layer']!r} has no services")
    return errors


def _load_json(path, what):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise common.CoreError(f"{what} not found: {path}") from None
    except (OSError, ValueError) as exc:
        raise common.CoreError(f"{what} unreadable: {path} ({type(exc).__name__})") from None


def main(argv) -> int:
    common.utf8_stdout()
    try:
        common.meter(script_calls=1)
        if len(argv) not in (1, 3) or (len(argv) == 3 and argv[1] != "--facts"):
            raise common.CoreError("usage: validate.py STACK_JSON [--facts FILE]")
        stack = _load_json(argv[0], "stack")
        if not isinstance(stack, dict):
            raise common.CoreError("stack.json must be a JSON object")
        as_of = stack.get("facts_as_of")
        if len(argv) == 3:
            facts_file = argv[2]
        elif isinstance(as_of, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", as_of):
            facts_file = common.facts_path(as_of)
        else:
            raise common.CoreError("no --facts and no valid facts_as_of in the stack")
        facts = _load_json(facts_file, "facts file")
        facts = facts.get("facts") if isinstance(facts, dict) else None
        errors = validate(stack, facts, common.load_rules(), load_licences())
    except (common.CoreError, OSError) as exc:
        errors = [str(exc)]
    if errors:
        common.emit({"ok": False, "errors": errors})
        return common.EXIT_BLOCKED
    out = {"ok": True}
    found = warnings(stack)
    if found:
        out["warnings"] = found
    common.emit(out)
    return common.EXIT_OK


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
