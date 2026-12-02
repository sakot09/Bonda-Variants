import itertools
import math
import unittest
from fractions import Fraction

import numpy as np

from game_outcome_search import (GAME_TYPES, RELABELINGS, TEAMS, analyze,
                                 canonical_games, enumerate_cases, ranking)


class GameOutcomeTests(unittest.TestCase):
    def test_notes_example(self):
        result = analyze([('A', 'B'), ('A', 'C')])
        self.assertEqual(result['matrix'], [[4, -1, -1, 0], [-1, 3, 0, 0],
                                             [-1, 0, 3, 0], [0, 0, 0, 2]])
        self.assertEqual(result['rhs'], (2, Fraction(1, 2), Fraction(1, 2), 1))
        self.assertEqual(result['scores'], (Fraction(7, 10), Fraction(2, 5),
                                           Fraction(2, 5), Fraction(1, 2)))

    def test_all_labeled_schedules_against_incidence_matrix_solver(self):
        for g in (2, 3, 4):
            count = 0
            for games in itertools.combinations_with_replacement(GAME_TYPES, g):
                count += 1
                incidence = np.zeros((g, 4), dtype=int)
                for row, (winner, loser) in enumerate(games):
                    incidence[row, TEAMS.index(winner)] = 1
                    incidence[row, TEAMS.index(loser)] = -1
                expected_c = 2 * np.eye(4) + incidence.T @ incidence
                expected_v = 1 + incidence.sum(axis=0) / 2
                result = analyze(games)
                np.testing.assert_array_equal(result['matrix'], expected_c)
                np.testing.assert_allclose([float(s) for s in result['scores']],
                                           np.linalg.solve(expected_c, expected_v), atol=1e-14)
                for row, rhs in zip(result['matrix'], result['rhs']):
                    self.assertEqual(sum(c * r for c, r in zip(row, result['scores'])), rhs)
                self.assertEqual(sum(result['scores']), 2)
                for team in range(4):
                    if not np.any(incidence[:, team]):
                        self.assertEqual(result['scores'][team], Fraction(1, 2))
            self.assertEqual(count, math.comb(11 + g, g))

    def test_coverage_independent_ordered_enumeration(self):
        for g, expected_classes in ((2, 6), (3, 20), (4, 69)):
            schedules = {tuple(sorted(games)) for games in itertools.product(GAME_TYPES, repeat=g)}
            self.assertEqual(len(schedules), math.comb(11 + g, g))
            cases = enumerate_cases(g)
            self.assertEqual(len(cases), expected_classes)
            self.assertEqual({canonical_games(games) for games in schedules},
                             {games for games, _, _ in cases})
            for games, multiplicity, _ in cases:
                orbit = {tuple(sorted((p[w], p[l]) for w, l in games)) for p in RELABELINGS}
                self.assertEqual(len(orbit), multiplicity)

    def test_ties_and_strict_reversal_are_distinct(self):
        three = analyze([('A', 'B'), ('A', 'B'), ('C', 'A')])
        self.assertEqual(three['net_rank'][0], ('A', 'C'))
        self.assertEqual(three['colley_rank'][0], ('C',))
        self.assertFalse(three['reversals'])
        four = analyze([('A', 'B')] * 3 + [('C', 'A')])
        self.assertEqual(four['net_rank'][0], ('A',))
        self.assertEqual(four['colley_rank'][0], ('C',))
        self.assertIn('AC', four['reversals'])
        self.assertEqual(ranking([0, 0, 0, 0]), (tuple(TEAMS),))


if __name__ == '__main__':
    unittest.main()
