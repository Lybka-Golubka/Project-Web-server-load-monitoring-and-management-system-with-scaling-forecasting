import unittest
from core.monitor import Monitor


class MonitorTests(unittest.TestCase):
    def test_forecast_and_apply(self):
        m = Monitor()
        for value in (100, 120, 140, 160, 180):
            m.step(value)
        self.assertEqual(m.forecast(), (240, 2))
        m.threshold = 50
        self.assertEqual(m.apply_recommendation(), 3)
        self.assertEqual(m.step(180).replicas, 3)

    def test_empty_and_bounds(self):
        m = Monitor()
        self.assertIsNone(m.forecast())
        m.step(10000)
        self.assertEqual(m.forecast()[1], 10)
        self.assertEqual(m.samples[-1].cpu, 100)

    def test_deterministic(self):
        a, b = Monitor(seed=10), Monitor(seed=10)
        self.assertEqual([a.step() for _ in range(10)], [b.step() for _ in range(10)])


if __name__ == '__main__':
    unittest.main()
