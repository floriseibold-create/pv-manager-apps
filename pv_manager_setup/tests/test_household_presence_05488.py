from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'custom_components/pv_manager'))
from household_presence import HouseholdPresence


class HouseholdTest(unittest.TestCase):
    def setUp(self):
        self.status = HouseholdPresence()
        self.start = datetime.now(timezone.utc)
        self.sources = ['device_tracker.p1','device_tracker.p2','device_tracker.p3','person.p4','person.p5']
        self.values = dict.fromkeys(self.sources, 'not_home')

    def update(self, minutes):
        return self.status.update(self.sources, lambda k: SimpleNamespace(state=self.values[k]) if k in self.values else None,
                                  self.start + timedelta(minutes=minutes), 30)

    def test_one_of_five_and_return(self):
        self.values[self.sources[2]] = 'home'
        self.assertEqual(self.update(0), 'home')
        self.values[self.sources[2]] = 'not_home'
        self.assertEqual(self.update(1), 'pending')
        self.assertEqual(self.update(30), 'pending')
        self.assertEqual(self.update(31), 'away')
        self.values[self.sources[-1]] = 'home'
        self.assertEqual(self.update(32), 'home')

    def test_missing_unknown_or_outage_breaks_delay(self):
        self.update(0)
        del self.values[self.sources[0]]
        self.assertEqual(self.update(30), 'unknown')
        self.values[self.sources[0]] = 'unavailable'
        self.assertEqual(self.update(31), 'unknown')
        self.values[self.sources[0]] = 'work'
        self.assertEqual(self.update(32), 'pending')
        self.assertEqual(self.update(62), 'away')

    def test_binary_and_empty(self):
        self.sources = []
        self.assertEqual(self.update(0), 'unknown')
        self.sources.append('binary_sensor.house_occupied')
        self.values[self.sources[0]] = 'on'
        self.assertEqual(self.update(0), 'home')
        self.values[self.sources[0]] = 'off'
        self.assertEqual(self.update(1), 'pending')
        self.assertEqual(self.update(31), 'away')
