import unittest

from scripts.analyze_graphs import rows_for_project, shortest_distances


class GraphAnalysisTest(unittest.TestCase):
    def test_shortest_depth_with_multiple_paths_and_cycle(self):
        edges = [
            {"fromNode": 0, "toNode": 1},
            {"fromNode": 1, "toNode": 2},
            {"fromNode": 0, "toNode": 2},
            {"fromNode": 2, "toNode": 1},
        ]
        self.assertEqual(shortest_distances(4, edges), {0: 0, 1: 1, 2: 1})

    def test_duplicate_identity_uses_shortest_path(self):
        def node(name):
            return {"versionKey": {"system": "NPM", "name": name, "version": "1.0.0"}}

        graph = {
            "nodes": [node("root"), node("a"), node("same"), node("same")],
            "edges": [
                {"fromNode": 0, "toNode": 1},
                {"fromNode": 1, "toNode": 2},
                {"fromNode": 0, "toNode": 3},
            ],
        }
        rows = rows_for_project("pilot", graph)
        self.assertEqual({row["package"]: row["min_depth"] for row in rows}, {"a": 1, "same": 1})


if __name__ == "__main__":
    unittest.main()
