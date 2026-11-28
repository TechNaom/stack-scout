"""Write stack.md from stack.json and the facts file. This script is the only writer of stack.md.

  python render.py STACK_JSON [--facts FILE] [--out FILE]
      prints {"ok": true, "out": "<path>"}; a stack that fails validate.py prints its errors and exits 2.

Every number, date and licence in the tables is a link to the page it was read from; a fact that could not be
checked shows as "to verify: <reason>" and is listed again under "To verify".
"""
import json
import pathlib
import re
import string
import sys
import urllib.parse

import common
import validate

FIELDS = [("stars", "Stars"), ("licence", "Licence"), ("last_activity", "Last activity"),
          ("archived", "Archived"), ("latest_release", "Latest release")]
OUTCOMES = {"project": "open-source project", "service": "managed service", "build-yourself": "build it yourself"}


MARKDOWN = re.compile(r"([\\`*_\[\]()<>])")
LINE_START = re.compile(r"^(\s*)(?:([#>+-])|(\d+)([.)]))")


def _no_block(m) -> str:
    """'# x' -> '\\# x'; '1. x' -> '1\\. x' (escape the mark that would start a heading, quote or list)."""
    if m.group(2):
        return m.group(1) + "\\" + m.group(2)
    return m.group(1) + m.group(3) + "\\" + m.group(4)


def inline(text) -> str:
    """Text from stack.json or the facts, safe as running Markdown: one line, no links, headings or lists."""
    flat = " ".join(str(text).split())
    flat = MARKDOWN.sub(r"\\\1", flat)
    return LINE_START.sub(_no_block, flat)


def cell(text) -> str:
    """Text safe inside a Markdown table cell."""
    return inline(text).replace("|", "\\|")


def url(link: str) -> str:
    """A link target that stays one link: https only; spaces, brackets and parentheses percent-encoded."""
    if not str(link).startswith("https://"):
        raise ValueError(["a fact's source is not an https:// link"])
    return urllib.parse.quote(str(link), safe=":/?#&=%~+,;@!$*'-_.")


def _short(subject: str) -> str:
    return subject.split(":", 1)[1] if ":" in subject else subject


def _number(value) -> str:
    """No thousands separator; whole numbers without a decimal point."""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value)


def _value(value) -> str:
    if value is None:
        return "none"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, (int, float)):
        return _number(value)
    return str(value)


def _shown(item) -> str:
    """One fact as a table cell or inline value: a link to its source, or the reason it needs checking."""
    if item.get("to_verify"):
        return cell(f"to verify: {item['to_verify']}")
    return f"[{cell(_value(item['value']))}]({url(item['source'])})"


def _index(facts):
    """(subject, field) -> the newest fact."""
    out = {}
    for item in facts:
        key = (item["subject"], item["field"])
        if key not in out or item["fetched_at"] >= out[key]["fetched_at"]:
            out[key] = item
    return out


def _layer(layer, facts) -> str:
    parts = [f"### {inline(layer['layer'])}: {inline(layer['choice'])}", inline(layer["reason"]),
             f"Instead of {inline(layer['alternative']['name'])}: {inline(layer['alternative']['why_not'])}"]
    if layer["projects"]:
        rows = ["| Project | " + " | ".join(label for _, label in FIELDS) + " |",
                "|---" * (len(FIELDS) + 1) + "|"]
        for project in layer["projects"]:
            subject = project["subject"]
            name = _short(subject)
            first = f"[{cell(name)}]({url('https://github.com/' + name)})"
            rows.append("| " + " | ".join([first] + [_shown(facts[(subject, f)]) for f, _ in FIELDS]) + " |")
        parts.append("\n".join(rows))
    if layer["services"]:
        shown = []
        for service in layer["services"]:
            price = facts.get((service["subject"], "price"))
            name = inline(_short(service["subject"]))
            shown.append(f"{name} (price: {_shown(price)})" if price else name)
        parts.append("Services: " + ", ".join(shown))
    return "\n\n".join(parts)


def _referenced(stack) -> set:
    subjects = {p["subject"] for layer in stack["layers"] for p in layer["projects"] + layer["services"]}
    subjects |= {a["subject"] for a in stack["accepted"]}
    subjects |= {p["subject"] for p in stack["cost"]["parts"]} | set(stack["cost"]["unknown_parts"])
    return subjects


def _bullets(lines) -> str:
    return "\n".join(lines) if lines else "None."


def render(stack: dict, facts: list) -> str:
    """stack.md as text, with '\\n' line endings. Raises ValueError(errors) when the stack fails validation."""
    errors = validate.validate(stack, facts, common.load_rules(), validate.load_licences())
    if errors:
        raise ValueError(errors)
    index = _index(facts)
    cur = inline(stack["cost"]["currency"])
    cost = ("Estimate: unknown." if stack["cost"]["monthly_estimate"] is None
            else f"Estimate: {_number(stack['cost']['monthly_estimate'])} {cur} a month.")
    cost_lines = [f"- {inline(_short(p['subject']))}: {_number(p['monthly'])} {cur}" for p in stack["cost"]["parts"]]
    cost_lines += [f"- {inline(_short(s))}: unknown" for s in stack["cost"]["unknown_parts"]]
    if cost_lines:
        cost += "\n\n" + "\n".join(cost_lines)
    referenced = _referenced(stack)
    to_verify = [f"- {inline(_short(f['subject']))} {inline(f['field'])}: {inline(f['to_verify'])} "
                 f"([source]({url(f['source'])}))"
                 for key, f in sorted(index.items()) if f.get("to_verify") and f["subject"] in referenced]
    to_verify += [f"- {inline(item)}: not checked yet" for item in stack["unchecked"]]
    n = len(stack["unchecked"])
    partial = ("" if not stack["partial"] else
               f"\nPartial result: {n} checks not finished.\n" if n else "\nPartial result.\n")
    template = string.Template((common.ROOT / "templates" / "stack.md").read_text(encoding="utf-8"))
    text = template.substitute(
        facts_as_of=stack["facts_as_of"],
        partial_note=partial,
        assumed=_bullets([f"- {inline(a['question'])} {inline(a['answer'])}" if a.get("question")
                          else f"- {inline(a['id'])}: {inline(a['answer'])}" for a in stack["assumed"]]),
        layers="\n\n".join(_layer(layer, index) for layer in stack["layers"]),
        capabilities=_bullets([f"- {inline(c['name'])} ({inline(c['layer'])}): {OUTCOMES[c['outcome']]}"
                               for c in stack["capabilities"]]),
        risks=_bullets([f"- {inline(layer['layer'])}: {inline(risk)}"
                        for layer in stack["layers"] for risk in layer["risks"]]),
        cost=cost,
        to_verify=_bullets(to_verify),
        accepted=_bullets([f"- {inline(_short(a['subject']))}: {inline(a['what'])}" for a in stack["accepted"]]),
    )
    return re.sub(r"\r\n?", "\n", text)


def _read_json(path, what):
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
        if not argv or len(argv) % 2 == 0:
            raise common.CoreError("usage: render.py STACK_JSON [--facts FILE] [--out FILE]")
        opts = dict(zip(argv[1::2], argv[2::2]))
        if set(opts) - {"--facts", "--out"}:
            raise common.CoreError("usage: render.py STACK_JSON [--facts FILE] [--out FILE]")
        stack_path = pathlib.Path(argv[0])
        stack = _read_json(stack_path, "stack")
        if not isinstance(stack, dict):
            raise common.CoreError("stack.json must be a JSON object")
        as_of = stack.get("facts_as_of")
        if "--facts" not in opts and not (isinstance(as_of, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", as_of)):
            raise common.CoreError("no --facts and no valid facts_as_of in the stack")
        facts = _read_json(opts.get("--facts") or common.facts_path(as_of), "facts file")
        facts = facts.get("facts") if isinstance(facts, dict) else None
        text = render(stack, facts)
        out = pathlib.Path(opts.get("--out") or stack_path.parent / "stack.md")
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    except ValueError as exc:
        errors = exc.args[0] if exc.args and isinstance(exc.args[0], list) else [str(exc)]
        common.emit({"ok": False, "errors": errors})
        return common.EXIT_BLOCKED
    except OSError as exc:
        common.emit({"ok": False, "errors": [f"cannot write or read a file ({type(exc).__name__})"]})
        return common.EXIT_BLOCKED
    common.emit({"ok": True, "out": str(out)})
    return common.EXIT_OK


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
