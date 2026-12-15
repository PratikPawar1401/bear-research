import unittest

from scripts.compare_graph_sources import (
    compare,
    graph_from_npm_lock,
    graph_from_uv_lock,
    identity,
    resolve_npm_dependency,
)


class GraphSourceComparisonTest(unittest.TestCase):
    def test_npm_nearest_package_resolution(self):
        packages = {
            "node_modules/root": {"version": "1", "dependencies": {"child": "1"}},
            "node_modules/child": {"version": "1", "dependencies": {"shared": "1"}},
            "node_modules/shared": {"version": "1"},
            "node_modules/child/node_modules/shared": {"version": "2"},
        }
        self.assertEqual(resolve_npm_dependency(packages, "node_modules/child", "shared"),
                         "node_modules/child/node_modules/shared")
        nodes, edges = graph_from_npm_lock({"lockfileVersion": 3, "packages": packages},
                                           identity("NPM", "root", "1"))
        self.assertEqual(len(nodes), 3)
        self.assertIn((identity("NPM", "child", "1"), identity("NPM", "shared", "2")), edges)

    def test_pypi_equivalent_spelling_preserves_matching_edge(self):
        graph = {"nodes": [{"versionKey": {"system": "PYPI", "name": "root", "version": "1"}},
                           {"versionKey": {"system": "PYPI", "name": "idna", "version": "3.22.0"}}],
                 "edges": [{"fromNode": 0, "toNode": 1}]}
        lock = {"package": [{"name": "root", "version": "1", "dependencies": [{"name": "idna"}]},
                            {"name": "idna", "version": "3.22"}]}
        summary, rows = compare("sample", identity("PYPI", "root", "1"), graph, lock)
        self.assertEqual(summary["shared_edges"], 1)
        self.assertEqual(summary["equivalent_spelling_nodes"], 1)
        self.assertEqual(rows[0]["depsdev_to_version"], "3.22.0")
        self.assertEqual(rows[0]["lock_to_version"], "3.22")

    def test_version_difference_keeps_security_identities_distinct(self):
        graph = {"nodes": [{"versionKey": {"system": "NPM", "name": "root", "version": "1"}},
                           {"versionKey": {"system": "NPM", "name": "dep", "version": "2"}}],
                 "edges": [{"fromNode": 0, "toNode": 1}]}
        lock = {"lockfileVersion": 3, "packages": {
            "node_modules/root": {"version": "1", "dependencies": {"dep": "^1"}},
            "node_modules/dep": {"version": "1"},
        }}
        summary, rows = compare("sample", identity("NPM", "root", "1"), graph, lock)
        self.assertEqual(summary["shared_edges"], 0)
        self.assertEqual(summary["shared_name_edges"], 1)
        self.assertEqual({row["status"] for row in rows}, {"depsdev_only", "lock_only"})

    def test_ambiguous_uv_dependency_is_not_guessed(self):
        lock = {"package": [
            {"name": "root", "version": "1", "dependencies": [{"name": "dep"}]},
            {"name": "dep", "version": "1"},
            {"name": "dep", "version": "2"},
        ]}
        with self.assertRaisesRegex(ValueError, "ambiguous uv dependency"):
            graph_from_uv_lock(lock, identity("PYPI", "root", "1"))


if __name__ == "__main__":
    unittest.main()
