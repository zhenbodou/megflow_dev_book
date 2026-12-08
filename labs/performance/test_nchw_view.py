#!/usr/bin/env python3
"""Tests for the teaching NCHW -> NMC view mapping."""

import unittest

from nchw_view import materialize_copy_count, materialize_nhwc, nchw_to_nmc_view


class NchwViewTest(unittest.TestCase):
    def test_row_order_for_1x3x2x2(self):
        data = list(range(12))
        view = nchw_to_nmc_view(data, [1, 3, 2, 2])
        self.assertEqual(view.rows().__iter__().__next__(), [0, 4, 8])
        self.assertEqual([view.row(0, i) for i in range(4)], [
            [0, 4, 8],
            [1, 5, 9],
            [2, 6, 10],
            [3, 7, 11],
        ])

    def test_materialized_order_matches(self):
        data = list(range(12))
        self.assertEqual(materialize_nhwc(data, [1, 3, 2, 2]), [
            0, 4, 8,
            1, 5, 9,
            2, 6, 10,
            3, 7, 11,
        ])

    def test_3d_ncm(self):
        data = list(range(12))
        view = nchw_to_nmc_view(data, [2, 3, 2])
        self.assertEqual([view.row(0, i) for i in range(2)], [[0, 2, 4], [1, 3, 5]])
        self.assertEqual([view.row(1, i) for i in range(2)], [[6, 8, 10], [7, 9, 11]])

    def test_bad_shape_rejected(self):
        with self.assertRaises(ValueError):
            nchw_to_nmc_view([1, 2, 3], [1, 2])
        with self.assertRaises(ValueError):
            nchw_to_nmc_view([1, 2, 3], [1, 3, 2, 2])

    def test_copy_count_is_nchw_elements(self):
        self.assertEqual(materialize_copy_count([2, 3, 4, 5]), 120)

    def test_view_keeps_source_and_materialization_is_independent(self):
        data = list(range(12))
        view = nchw_to_nmc_view(data, [1, 3, 2, 2])
        copied = materialize_nhwc(data, [1, 3, 2, 2])
        self.assertIs(view.data, data)
        data[0] = 99
        self.assertEqual(view.row(0, 0)[0], 99)
        self.assertEqual(copied[0], 0)


if __name__ == "__main__":
    unittest.main()
