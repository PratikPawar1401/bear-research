import unittest

from scripts.extended_eda import depth_profile, scorecard_matrix
from scripts.compare_graph_sources import comparison_key, identity


class ExtendedEdaTest(unittest.TestCase):
    def test_scorecard_absent_and_unavailable_are_distinct(self):
        samples = [{"id": "a", "ecosystem": "npm"}, {"id": "b", "ecosystem": "PyPI"}]
        checks = [
            {"project": "a", "check": "A", "score": "0", "status": "scored", "scan_date": "date"},
            {"project": "a", "check": "B", "score": "-1", "status": "unavailable", "scan_date": "date"},
            {"project": "b", "check": "A", "score": "7", "status": "scored", "scan_date": "date"},
        ]
        rows = {(r["project"], r["check"]): r for r in scorecard_matrix(samples, checks)}
        self.assertEqual((rows[("a", "A")]["state"], rows[("a", "A")]["score"]), ("scored", "0"))
        self.assertEqual((rows[("a", "B")]["state"], rows[("a", "B")]["score"]), ("unavailable", ""))
        self.assertEqual((rows[("b", "B")]["state"], rows[("b", "B")]["score"]), ("absent", ""))

    def test_missing_scorecard_response_is_not_reported_as_absent_checks(self):
        samples = [{"id": "a", "ecosystem": "npm"}, {"id": "b", "ecosystem": "npm"}]
        checks = [{"project": "a", "check": "A", "score": "8", "status": "scored", "scan_date": "date"}]
        with self.assertRaisesRegex(ValueError, "missing Scorecard response for b"):
            scorecard_matrix(samples, checks)

    def test_depth_profile_uses_shortest_path(self):
        root = identity("NPM", "root", "1")
        a = identity("NPM", "a", "1")
        b = identity("NPM", "b", "1")
        nodes = {comparison_key(n): n for n in (root, a, b)}
        edges = {(comparison_key(root), comparison_key(a)): (root, a),
                 (comparison_key(a), comparison_key(b)): (a, b),
                 (comparison_key(root), comparison_key(b)): (root, b)}
        rows = depth_profile("sample", "lock", root, nodes, edges)
        self.assertEqual([(r["at_depth"], r["cumulative"]) for r in rows], [(2, 2)])


if __name__ == "__main__":
    unittest.main()
