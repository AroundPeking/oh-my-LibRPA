"""Input helpers shared by the validators.

The controlled-execution materializer (``prepare_run``) that used to live here was
retired on 2026-12-01 with the rest of the closed-loop program. Case directories are
built from the templates by ``skills/oh-my-librpa/scripts/materialize_gw_template.sh``.
"""

from __future__ import annotations


def _control_in_requests_librpa(text: str) -> bool:
    """True when control.in carries an ``output librpa`` directive.

    FHI-aims parses ``output librpa <subtags>``; the subtag list is free-form
    (binary, mommat, df_only, noC, ...), so only the leading pair matters here.
    """
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        fields = line.split()
        if len(fields) >= 2 and fields[0] == "output" and fields[1].lower() == "librpa":
            return True
    return False
