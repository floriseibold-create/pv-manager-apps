import unittest

import test_catalog_05484 as catalog


class ThermalProfiles(unittest.TestCase):
    def test_heating_and_tank_are_separate_devices(self):
        catalog.CatalogIdentityTests.setUpClass()
        scan = catalog.CatalogIdentityTests().candidates
        found = scan([("tank", "Viessmann", "Vitocal 262-A", "mqtt", "tank_temperature"),
                      ("hp", "Viessmann", "Vitocal 250-A", "vicare", "flow_temperature"),
                      ("other", "Other", "Vitocal 262-A", "mqtt", "tank_temperature")])
        self.assertEqual({item for item in found if item[0].startswith("heima_")},
                         {("heima_viessmann_ww", "tank"), ("heima_viessmann", "hp")})
