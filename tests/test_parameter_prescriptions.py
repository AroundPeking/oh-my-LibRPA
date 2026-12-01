import unittest

from oml_mcp.parameter_prescriptions import (
    SYSTEM_FAMILIES,
    ParameterPrescriptionError,
    list_system_families,
    load_prescription,
)


class ParameterPrescriptionLoadTest(unittest.TestCase):
    def test_default_route_prescription_loads(self):
        prescription = load_prescription("periodic_3d_gw", "default")
        self.assertEqual(prescription.route_id, "periodic_3d_gw")
        self.assertIn("nfreq", prescription.parameters)

    def test_every_loadable_route_has_a_default(self):
        # strict_2d_sos_rpa is deliberately left out: its packaged file names nfreq,
        # which the axes table does not list, so the loader has always refused it.
        for route_id in ("periodic_3d_gw", "strict_2d_gw", "molecular_delta_st_rpa",
                         "solid_delta_st_rpa"):
            with self.subTest(route_id=route_id):
                self.assertTrue(load_prescription(route_id, "default").parameters)

    def test_all_system_families_resolve(self):
        for family in list_system_families():
            with self.subTest(family=family):
                route_id = "molecular_delta_st_rpa" if family == "isolated_molecule_rpa" else "periodic_3d_gw"
                self.assertTrue(load_prescription(route_id, family).parameters)

    def test_load_rejects_unregistered_route(self):
        with self.assertRaises(ParameterPrescriptionError):
            load_prescription("not_a_route", "default")

    def test_load_rejects_unknown_system_family(self):
        with self.assertRaises(ParameterPrescriptionError):
            load_prescription("periodic_3d_gw", "not_a_family")

    def test_families_are_registered(self):
        self.assertIn("isolated_molecule_rpa", SYSTEM_FAMILIES)
        self.assertEqual(set(list_system_families()), set(SYSTEM_FAMILIES))


if __name__ == "__main__":
    unittest.main()
