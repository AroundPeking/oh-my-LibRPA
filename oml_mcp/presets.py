"""Per-leaf minimal ``librpa.in`` presets.

Each route leaf of the GW / RPA tree has one YAML file under
``skills/oh-my-librpa/presets/`` that states only what differs from the base
template: ``librpa_in`` (set or replace), ``remove`` (keys the leaf must not
carry) and ``abacus_input`` (ABACUS INPUT keys). Every entry carries a reason,
and the LibRPA parameter blocks it touches are named in ``blocks``.

``scripts/materialize_gw_template.sh --leaf <name>`` applies a preset in pure
shell; this module renders the same result in Python so tests can compare the
two and so the presets can be used without the shell script::

    python -m oml_mcp.presets apply <case_dir> <leaf>
    python -m oml_mcp.presets show <leaf>
"""

from __future__ import annotations

import os
import pathlib
import re
import sys
from typing import Any

import yaml

REPOSITORY = pathlib.Path(__file__).resolve().parents[1]
PRESET_ROOT = pathlib.Path(os.environ.get("OML_PRESET_ROOT", REPOSITORY / "skills" / "oh-my-librpa" / "presets"))
TEMPLATES = REPOSITORY / "templates" / "abacus-librpa-gw"
BASE_TEMPLATE = {
    "solid": TEMPLATES / "template" / "librpa.in",
    "molecule": TEMPLATES / "routes" / "molecule-gw-no-nscf-no-pyatb-no-shrink" / "librpa.in.template",
}


class PresetError(ValueError):
    pass


def list_presets() -> tuple[str, ...]:
    return tuple(sorted(p.stem for p in PRESET_ROOT.glob("*.yml")))


def load_preset(leaf: str) -> dict[str, Any]:
    path = PRESET_ROOT / f"{leaf}.yml"
    if not path.is_file():
        raise PresetError(f"no preset for leaf {leaf!r}; available: {', '.join(list_presets())}")
    # BaseLoader keeps every scalar as text, so `t` and `f` stay letters.
    data = yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
    if not isinstance(data, dict) or data.get("leaf") != leaf:
        raise PresetError(f"preset {path} does not describe leaf {leaf!r}")
    for key in ("base", "librpa_in", "remove", "abacus_input"):
        if key not in data:
            raise PresetError(f"preset {path} lacks {key!r}")
    return data


def _strip(value: str) -> str:
    value = value.strip()
    if " #" in value:
        value = value.split(" #", 1)[0].rstrip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    return value


def set_key(text: str, key: str, value: str, *, separator: str = " = ") -> str:
    """Replace ``key ... value`` or append it; keeps every other line as is."""
    line = f"{key}{separator}{value}"
    pattern = re.compile(rf"^\s*{re.escape(key)}\s*[=\s]")
    out, replaced = [], False
    for raw in text.splitlines():
        if not replaced and pattern.match(raw):
            out.append(line)
            replaced = True
        else:
            out.append(raw)
    if not replaced:
        if out and out[-1].strip():
            out.append(line)
        else:
            out.append(line)
    return "\n".join(out) + "\n"


def remove_key(text: str, key: str) -> str:
    pattern = re.compile(rf"^\s*{re.escape(key)}\s*[=\s]")
    return "\n".join(raw for raw in text.splitlines() if not pattern.match(raw)) + "\n"


def render_librpa_in(base_text: str, preset: dict[str, Any]) -> str:
    text = base_text
    for key in preset.get("remove") or []:
        text = remove_key(text, str(key))
    for key, value in (preset.get("librpa_in") or {}).items():
        text = set_key(text, str(key), _strip(str(value)))
    return text


def render_abacus_input(base_text: str, preset: dict[str, Any]) -> str:
    text = base_text
    for key, value in (preset.get("abacus_input") or {}).items():
        text = set_key(text, str(key), _strip(str(value)), separator=" ")
    return text


def apply_to_case(case_dir: pathlib.Path, leaf: str) -> list[str]:
    """Apply the preset to an already materialized case directory."""
    preset = load_preset(leaf)
    if preset["base"] == "none":
        raise PresetError(f"leaf {leaf!r} has no librpa.in preset; follow skills/{leaf}/SKILL.md")
    touched = []
    librpa = case_dir / "librpa.in"
    if librpa.is_file():
        librpa.write_text(render_librpa_in(librpa.read_text(encoding="utf-8"), preset), encoding="utf-8")
        touched.append("librpa.in")
    for name in ("INPUT_scf", "INPUT_nscf", "INPUT"):
        path = case_dir / name
        if path.is_file() and preset.get("abacus_input"):
            path.write_text(render_abacus_input(path.read_text(encoding="utf-8"), preset), encoding="utf-8")
            touched.append(name)
    return touched


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    usage = "usage: python -m oml_mcp.presets apply <case_dir> <leaf> | show <leaf> | list"
    try:
        if argv[:1] == ["list"] and len(argv) == 1:
            print("\n".join(list_presets()))
        elif argv[:1] == ["show"] and len(argv) == 2:
            preset = load_preset(argv[1])
            base = BASE_TEMPLATE.get(preset["base"])
            print(render_librpa_in(base.read_text(encoding="utf-8"), preset) if base else "(no librpa.in preset for this leaf)")
        elif argv[:1] == ["apply"] and len(argv) == 3:
            for touched in apply_to_case(pathlib.Path(argv[1]).expanduser().resolve(), argv[2]):
                print(f"applied {argv[2]} to {touched}")
        else:
            print(usage)
            return 2
    except PresetError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
