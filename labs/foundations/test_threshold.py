import unittest
from threshold import select


class ThresholdTests(unittest.TestCase):
    def test_strict(self):
        self.assertEqual(select([0.4, 0.5, 0.8], 0.5), [0.8])

    def test_empty(self):
        self.assertEqual(select([], 0.5), [])

    def test_invalid_inputs(self):
        for scores, threshold in [(None, 0.5), ([True], 0.5), ([float("nan")], 0.5), ([], float("inf"))]:
            with self.assertRaises(ValueError):
                select(scores, threshold)


if __name__ == "__main__":
    unittest.main()
