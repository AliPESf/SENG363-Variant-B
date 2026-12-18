import unittest
from simulation import run


class ModelTests(unittest.TestCase):
    def test_reproducibility(self):
        self.assertEqual(run(5, 'flash', 363000, True), run(5, 'flash', 363000, True))

    def test_capacity_monotonic(self):
        rows = [run(c, 'flash', 363001)[0] for c in range(3,9)]
        self.assertEqual(len({r['arrivals'] for r in rows}), 1)
        self.assertEqual([r['mean_wait_s'] for r in rows],
                         sorted([r['mean_wait_s'] for r in rows], reverse=True))

    def test_trace_peak(self):
        row, trace = run(4, 'flash', 363002, True)
        self.assertEqual(row['max_queue'], max(q for _,q in trace))
        self.assertEqual(trace[-1][0], 60)
        self.assertEqual(row['arrivals']-row['completed_by_60'], row['backlog_at_60'])

    def test_baseline_utilization(self):
        values = [run(5, 'baseline', 9000+i)[0]['utilization_pct'] for i in range(20)]
        self.assertLess(abs(sum(values)/len(values) - 100*20/(5*6)), 3)

    def test_flash_arrivals(self):
        normal = [run(5, 'baseline', 100+i)[0]['arrivals'] for i in range(10)]
        flash = [run(5, 'flash', 100+i)[0]['arrivals'] for i in range(10)]
        self.assertGreater(sum(flash)/sum(normal), 1.15)
        self.assertLess(sum(flash)/sum(normal), 1.35)


if __name__ == '__main__':
    unittest.main()
