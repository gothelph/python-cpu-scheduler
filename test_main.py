import unittest
from main import Job, read_jobs, schedule


class SchedulerTests(unittest.TestCase):
    def test_round_robin(self):
        report = schedule([Job("A", 0, 5), Job("B", 1, 2)], "rr", 2)
        self.assertEqual([x["job"] for x in report["timeline"]], ["A", "B", "A", "A"])
        self.assertEqual([x["waiting"] for x in report["jobs"]], [2, 1])
        self.assertEqual([x["finish"] for x in report["jobs"]], [7, 4])

    def test_fcfs_and_idle(self):
        report = schedule([Job("A", 3, 5), Job("B", 4, 2)], "fcfs")
        self.assertIsNone(report["timeline"][0]["job"])
        self.assertEqual(report["jobs"][1]["waiting"], 4)

    def test_sjf_and_ties(self):
        report = schedule([Job("A", 0, 5), Job("B", 0, 2), Job("C", 0, 2)], "sjf")
        self.assertEqual([x["job"] for x in report["timeline"]], ["B", "C", "A"])

    def test_bad_data(self):
        for data in ["", "id,arrival,burst\nA,0,0\n", "id,arrival,burst\nA,0,1\nA,1,2\n"]:
            with self.assertRaises(ValueError):
                read_jobs(data)
        with self.assertRaises(ValueError):
            schedule([Job("A", 0, 1)], quantum=0)


if __name__ == "__main__":
    unittest.main()
