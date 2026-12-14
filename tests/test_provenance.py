import tempfile
import unittest
from pathlib import Path
from photosign.provenance import inspect_provenance, evaluate_provenance


class ProvenanceTests(unittest.TestCase):
    def make_file(self, data):
        temp = tempfile.TemporaryDirectory()
        path = Path(temp.name) / "sample.jpg"
        path.write_bytes(data)
        self.addCleanup(temp.cleanup)
        return path

    def test_returns_exactly_three_indicators(self):
        rows = inspect_provenance(self.make_file(b"plain image"), {})
        self.assertEqual(len(rows), 3)

    def test_software_and_synthid_combined_result(self):
        rows = inspect_provenance(self.make_file(b"Adobe Firefly SynthID"), {})
        result, explanation = evaluate_provenance(rows)
        self.assertIn("ES IA", result)
        self.assertIn("mención textual", explanation)

    def test_exact_metadata_value_is_shown(self):
        rows = inspect_provenance(self.make_file(b"plain image"), {
            "EXIF": {"Software": "Adobe Firefly 4.2"}
        })
        software = rows[0]
        self.assertIn("EXIF · Software: Adobe Firefly 4.2", software[2])

    def test_single_positive_is_indications(self):
        rows = inspect_provenance(self.make_file(b"Adobe Firefly"), {})
        result, _ = evaluate_provenance(rows)
        self.assertEqual(result, "HAY INDICIOS DE IA")

    def test_no_positive_but_unknown_is_not_negative(self):
        rows = inspect_provenance(self.make_file(b"ordinary pixels"), {})
        result, _ = evaluate_provenance(rows)
        self.assertNotEqual(result, "NO SE HAN DETECTADO INDICIOS DE IA")
        self.assertEqual(result, "RESULTADO INSUFICIENTE")


if __name__ == "__main__":
    unittest.main()
