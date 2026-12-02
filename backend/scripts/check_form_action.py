"""Fails when a form in the templates could be sent natively by the browser.

Each `<form>` must carry `action="javascript:void(0)"`, so that a send before Datastar starts,
or with scripts off, goes nowhere and puts no field in the URL; no button may override it with
`formaction`.
"""

import re
import sys
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parent.parent / "src" / "gilda"
FORM = re.compile(r"""<form\b(?:[^>"']|"[^"]*"|'[^']*')*>""", re.IGNORECASE)
INERT = re.compile(r"""\saction=(["'])javascript:void\(0\)\1""")
OVERRIDE = re.compile(r"\bformaction\b", re.IGNORECASE)


def main() -> int:
    failures = []
    for path in sorted(TEMPLATES.glob("**/templates/**/*.html")):
        text = path.read_text(encoding="utf-8")
        for match in FORM.finditer(text):
            if not INERT.search(match.group()):
                line = text.count("\n", 0, match.start()) + 1
                where = f"{path.relative_to(TEMPLATES)}:{line}"
                failures.append(f'{where}: <form> without action="javascript:void(0)"')
        for match in OVERRIDE.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            where = f"{path.relative_to(TEMPLATES)}:{line}"
            failures.append(f"{where}: formaction overrides the action")
    for failure in failures:
        print(failure)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
