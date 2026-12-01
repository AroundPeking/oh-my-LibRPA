import pathlib
import unittest

BENCHMARK_ID = "strict2d-sos-rpa-mos2-qavg-v1"


class SosRpaGuidanceTest(unittest.TestCase):
    def test_user_guidance_promotes_only_the_reference_bounded_sos_rpa_route(self):
        root = pathlib.Path(__file__).resolve().parents[1]
        paths = (
            root / "README.md",
            root / "docs" / "guide" / "installation.md",
            root / "docs" / "live-benchmarks" / "2026-09-02-df-dcu-strict2d-sos-rpa.md",
            root / "skills" / "abacus-librpa-rpa" / "SKILL.md",
            root / "skills" / "abacus-librpa-version-guard" / "SKILL.md",
            root / "skills" / "oh-my-librpa" / "references" / "rpa-route.md",
        )
        for path in paths:
            text = path.read_text(encoding="utf-8")
            normalized = " ".join(text.split())
            self.assertIn("abacus-librpa-2026-09-03-strict2d-sos-rpa-v2", normalized)
            self.assertIn(BENCHMARK_ID, normalized)
            self.assertIn("ENABLED", normalized)
            self.assertIn("reference-bounded", normalized)
            self.assertIn("not strict-2D GW", normalized)
            self.assertIn("no asymptotic exponent", normalized)


if __name__ == "__main__":
    unittest.main()
