"""Every LibRPA key OML writes must be one the target driver still reads.

The vocabulary comes from ``oml_mcp/librpa_keys/`` (regenerate with
``scripts/extract_librpa_keys.py`` after moving to a newer LibRPA). The driver
reads only the keys it asks for: an unknown key is silently ignored and a
removed one aborts the run. On 2026-12-01 four such keys were found in the OML
templates, cards and checker (``use_scalapack_gw_wc``, ``use_scalapack_ecrpa``,
``use_elpa_sqrt_coulomb`` removed on 2026-11-25, ``use_cholesky_gw_wc`` never
parsed). This test makes that class of drift fail the suite instead.
"""

from __future__ import annotations

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
KEYS_DIR = ROOT / "oml_mcp" / "librpa_keys"

# Keys OML may still name, with the reason each is legitimate.
ALLOWED_RETIRED = {
    "use_pyatb": "the strict-2D SOS-RPA replay profiles are pinned to revisions before the key was retired",
}
ALLOWED_UNKNOWN = {
    "use_cholesky_gw_wc": "read only to advise binaries older than master_ghj; never written into a template",
}
# ABACUS INPUT keys share the rule cards with LibRPA keys; they are not this test's subject.
ABACUS_KEY = re.compile(
    r"^(?:exx_|rpa_ccp|rpa_out|out_|out$|scf_|kspacing|ecut|nbands|basis_type|calculation|symmetry$|"
    r"gamma_only|smearing_|nelec|fermi|latname|lattice|pseudo|orbital|abfs|kpt|nkst|ntype|nspin|lspinorb|"
    r"noncolin|soc|dft_functional|ks_solver|esolver_type|init_chg|occupations|smearing|mixing_|scf$|"
    r"bands_to_print|stru_file|read_wf|out_wf|write_wf)"
)


def load_vocabulary() -> tuple[set[str], set[str], set[str], dict[str, str]]:
    current = (KEYS_DIR / "CURRENT").read_text(encoding="utf-8").strip()
    text = (KEYS_DIR / current).read_text(encoding="utf-8")
    meta: dict[str, str] = {}
    sections: dict[str, list[str]] = {}
    name = None
    for line in text.splitlines():
        m = re.match(r"^\[(\w+)\] \d+$", line)
        if m:
            name = m.group(1)
            sections[name] = []
        elif line and not line.startswith("#") and name is None and ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
        elif line and name is not None:
            sections[name].append(line)
    return set(sections["known"]), set(sections["retired"]), set(sections["aliases"]) | set(sections["documented_not_parsed"]), meta


KNOWN, RETIRED, DOCUMENTED, META = load_vocabulary()
RECOGNIZED = KNOWN | DOCUMENTED
LIBRPA_TOKENS = {k.split("_")[0] for k in RECOGNIZED} - {"rpa", "input", "h"}


def classify(key: str) -> str:
    if key in RETIRED:
        return "retired"
    if key in RECOGNIZED:
        return "known"
    if key.split("_")[0] in LIBRPA_TOKENS and not ABACUS_KEY.match(key):
        return "unknown"
    return "not-librpa"


def scan_targets() -> list[tuple[str, str, str]]:
    """(file, key, where) for every LibRPA key OML writes or requires."""
    found: list[tuple[str, str, str]] = []
    for path in sorted((ROOT / "templates" / "abacus-librpa-gw").rglob("librpa.in*")):
        text = path.read_text(encoding="utf-8")
        for m in re.finditer(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=", text, re.M):
            found.append((str(path.relative_to(ROOT)), m.group(1), "template"))
    for path in sorted((ROOT / "skills" / "oh-my-librpa" / "presets").glob("*.yml")):
        section = None
        for line in path.read_text(encoding="utf-8").splitlines():
            if re.match(r"^\w[\w-]*:\s*(\{.*\})?\s*$", line):
                section = line.split(":", 1)[0]
                continue
            m = re.match(r"^\s{2,}([a-z][a-z0-9_]*):\s*\S", line)
            if m and section == "librpa_in":
                found.append((str(path.relative_to(ROOT)), m.group(1), "preset"))
    for path in sorted((ROOT / "skills" / "oh-my-librpa" / "rules" / "cards").glob("*.yml")):
        for m in re.finditer(r"`([a-z][a-z0-9_]*)\s*=\s*[^`]+`", path.read_text(encoding="utf-8")):
            found.append((str(path.relative_to(ROOT)), m.group(1), "card"))
    for rel in ("skills/oh-my-librpa/scripts/check_consistency.sh", "scripts/check_consistency.sh",
                "skills/oh-my-librpa/scripts/materialize_gw_template.sh", "scripts/materialize_gw_template.sh"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        for m in re.finditer(r'(?:has_(?:symmetry_)?key_value|set_librpa_bool|has_key_value)\s+"[^"]*librpa\.in"?\s*"([a-z0-9_]+)"', text):
            found.append((rel, m.group(1), "checker"))
        for m in re.finditer(r'has_key_value "\$(?:librpa|librpa_in)" "([a-z0-9_]+)"', text):
            found.append((rel, m.group(1), "checker"))
        for m in re.finditer(r"for retired_key in ([^;]+);", text):
            found.extend((rel, k, "checker-retired-list") for k in re.findall(r"[a-z0-9_]+", m.group(1)))
    for rel in ("oml_mcp/validators.py", "oml_mcp/librpa_input.py", "oml_mcp/coulomb_diagnostics.py", "oml_mcp/stage_inspection.py"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        for m in re.finditer(r"""\(\s*(?:librpa|document|doc)\w*\s*,\s*["']([a-z][a-z0-9_]+)["']""", text):
            found.append((rel, m.group(1), "validator"))
        for m in re.finditer(r"""\.value\(\s*["']([a-z][a-z0-9_]+)["']\s*\)""", text):
            found.append((rel, m.group(1), "validator"))
    return found


class LibrpaKeyVocabularyTest(unittest.TestCase):
    def test_snapshot_is_present_and_recent(self):
        self.assertTrue(META.get("commit", "").startswith("1aee6b6e"), META)
        self.assertGreater(len(KNOWN), 150)
        self.assertTrue({"use_scalapack_gw_wc", "use_scalapack_ecrpa", "use_elpa_sqrt_coulomb"} <= RETIRED, RETIRED)

    def test_oml_keys_are_read_by_the_target_driver(self):
        problems = []
        checked = 0
        for file, key, where in scan_targets():
            if where == "checker-retired-list":
                continue  # the list of keys the checker itself rejects
            kind = classify(key)
            if kind == "not-librpa":
                continue
            checked += 1
            if kind == "retired" and key not in ALLOWED_RETIRED:
                problems.append(f"{file}: `{key}` ({where}) was removed from LibRPA {META.get('ref', '')}: the driver aborts on it")
            elif kind == "unknown" and key not in ALLOWED_UNKNOWN:
                problems.append(f"{file}: `{key}` ({where}) is not read by LibRPA {META.get('ref', '')} {META.get('commit', '')[:12]}; it would be silently ignored")
        self.assertEqual(problems, [], "\n" + "\n".join(problems))
        self.assertGreater(checked, 60, "the scan should cover templates, presets, cards, checkers and validators")

    def test_retired_list_in_the_checker_matches_the_driver(self):
        for file, key, where in scan_targets():
            if where == "checker-retired-list":
                self.assertIn(key, RETIRED | set(ALLOWED_UNKNOWN), f"{file}: {key} is not a retired key")

    def test_reported_unknown_keys_in_reference_pages(self):
        """Informational: keys in reference code blocks that the driver ignores."""
        unknown = set()
        for path in (ROOT / "skills").rglob("*.md"):
            text = path.read_text(encoding="utf-8")
            for block in re.findall(r"```(?:text|ini|yaml)\n(.*?)```", text, re.S):
                for m in re.finditer(r"^\s*([a-z][a-z0-9_]*)\s*=\s", block, re.M):
                    if classify(m.group(1)) in {"unknown", "retired"}:
                        unknown.add((str(path.relative_to(ROOT)), m.group(1)))
        self.assertEqual(
            {(f, k) for f, k in unknown if k in RETIRED and k not in ALLOWED_RETIRED}, set(),
            "reference code blocks still set keys the driver rejects",
        )


if __name__ == "__main__":
    unittest.main()
