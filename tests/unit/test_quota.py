import time
import unittest
from unittest import mock

from bench import quota

HOUR = 3600


class Wait(unittest.TestCase):
    def slept(self, *states):
        now = time.time()
        states = iter([{k: (share, now + hours * HOUR) for k, (share, hours) in s.items()} for s in states])
        with mock.patch.object(quota, 'used', lambda _: next(states)), mock.patch.object(quota.time, 'time', lambda: now), \
                mock.patch.object(quota.time, 'sleep') as sleep, mock.patch('builtins.print'):
            quota.wait('any')
        return [round(c.args[0] / HOUR) for c in sleep.call_args_list]

    def test_it_waits_only_when_a_limit_is_reached(self):
        self.assertEqual(self.slept(dict(five_hour=(.69, 3), seven_day=(.39, 100))), [])
        self.assertEqual(self.slept(dict(five_hour=(.7, 3)), {}), [3])

    def test_the_last_36_hours_of_a_week_allow_more(self):
        self.assertEqual(self.slept(dict(seven_day=(.45, 100)), dict(seven_day=(.45, 36 - .1))), [64])
        self.assertEqual(self.slept(dict(seven_day=(.8, 10)), {}), [10])


if __name__ == '__main__':
    unittest.main()
