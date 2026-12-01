"""Fails when a template value inside a Datastar expression does not go through `js`.

The browser decodes the HTML entities of an attribute before Datastar evaluates it, so HTML
escaping alone does not keep a value inside its JavaScript string. The whole of each `{{ ... }}`
within the value of a Datastar attribute must go through the `js` filter, which writes it as a
JavaScript literal: a name, attribute or subscript, or one parenthesized group, then `|js`.
"""

import re
import sys
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parent.parent / "src" / "gilda"
DATASTAR = {
    "attr",
    "bind",
    "class",
    "computed",
    "effect",
    "ignore",
    "ignore-morph",
    "indicator",
    "init",
    "json-signals",
    "on",
    "on-intersect",
    "on-interval",
    "on-signal-patch",
    "on-signal-patch-filter",
    "preserve-attr",
    "ref",
    "show",
    "signals",
    "style",
    "text",
}
ATTRIBUTE = re.compile(
    r"""\sdata-([\w:.-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|((?:\{\{ *\}\}|\{% *%\}|[^\s"'>])+))"""
)
JINJA = re.compile(r"\{\{.*?\}\}|\{%.*?%\}|\{#.*?#\}", re.DOTALL)
VALUE = re.compile(r"\{\{-?(.*?)-?\}\}", re.DOTALL)
OPERAND = re.compile(r"[\w.]+(?:\[\s*(?:'[^']*'|\"[^\"]*\"|\w+)\s*\])*")


def plugin_of(name: str) -> str:
    """The Datastar plugin of an attribute name, e.g. `on` for `on:click__once`."""
    return name.split("__")[0].split(":")[0]


def masked(text: str) -> str:
    """The text with each Jinja block's inside blanked, at the same length, so that its quotes
    do not end an attribute."""
    return JINJA.sub(
        lambda block: block.group()[:2] + " " * (len(block.group()) - 4) + block.group()[-2:], text
    )


def parenthesized(expression: str) -> bool:
    """Whether the expression is one parenthesized group, e.g. `(a if b else c)`."""
    if not expression.startswith("("):
        return False
    depth = 0
    for at, char in enumerate(expression):
        depth += {"(": 1, ")": -1}.get(char, 0)
        if depth == 0:
            return at == len(expression) - 1
    return False


def through_js(expression: str) -> bool:
    """Whether the whole expression goes through `js`, which binds tighter than `~` or `if`."""
    operand, bar, last = expression.strip().rpartition("|")
    operand = operand.strip()
    return (
        bool(bar)
        and last.strip() == "js"
        and (OPERAND.fullmatch(operand) is not None or parenthesized(operand))
    )


def main() -> int:
    failures = []
    for path in sorted(TEMPLATES.glob("**/templates/**/*.html")):
        text = path.read_text(encoding="utf-8")
        for attribute in ATTRIBUTE.finditer(masked(text)):
            if plugin_of(attribute.group(1)) not in DATASTAR:
                continue
            group = next(g for g in (2, 3, 4) if attribute.group(g) is not None)
            start, end = attribute.span(group)
            for value in VALUE.finditer(text[start:end]):
                if not through_js(value.group(1)):
                    line = text.count("\n", 0, start + value.start()) + 1
                    where = f"{path.relative_to(TEMPLATES)}:{line}"
                    failures.append(f"{where}: {value.group().strip()} without |js")
    for failure in failures:
        print(failure)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
