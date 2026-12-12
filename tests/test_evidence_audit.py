import unittest

from scripts.audit_evidence import classify


class EvidenceAuditTest(unittest.TestCase):
    def test_all_categories(self):
        self.assertEqual(classify("NPM", {"1.0"}, {"1.0"}), "exact_agreement")
        self.assertEqual(classify("NPM", {"1.0"}, {"1.1"}), "version_disagreement")
        self.assertEqual(classify("NPM", {"1.0"}, set()), "graph_only_name")
        self.assertEqual(classify("NPM", set(), {"1.0"}), "sbom_only_name")
        self.assertEqual(classify("PYPI", {"3.22.0"}, {"3.22"}), "equivalent_pypi_versions")


if __name__ == "__main__":
    unittest.main()
