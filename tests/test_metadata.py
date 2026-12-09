"""Pruebas automatizadas del motor de metadatos de PhotoSign 0.1."""
import tempfile
import unittest
from pathlib import Path
from PIL import Image

from photosign.metadata import (
    editable_values, import_descriptive_metadata, read_metadata,
    save_image, validate_image_path,
)

class MetadataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def make_image(self, name, fmt, description="", artist="", copyright=""):
        path = self.root / name
        image = Image.new("RGB", (24, 16), "navy")
        exif = Image.Exif()
        if description: exif[270] = description
        if artist: exif[315] = artist
        if copyright: exif[33432] = copyright
        image.save(path, format=fmt, exif=exif)
        return path

    def test_reads_jpeg_and_webp(self):
        for name, fmt in (("one.jpg", "JPEG"), ("two.webp", "WEBP")):
            path = self.make_image(name, fmt, description="Prueba")
            data = read_metadata(path)
            self.assertIn("Dimensiones", data)
            self.assertEqual(editable_values(path)["Descripción"], "Prueba")

    def test_imports_only_descriptive_fields(self):
        reference = self.make_image(
            "reference.jpg", "JPEG", "Texto", "Autora", "Copyright de prueba"
        )
        self.assertEqual(
            import_descriptive_metadata(reference),
            {"Descripción": "Texto", "Autor": "Autora", "Copyright": "Copyright de prueba"},
        )

    def test_save_creates_copy_and_keeps_source(self):
        source = self.make_image("source.jpg", "JPEG", "Original")
        destination = self.root / "output.jpg"
        save_image(source, destination, {"Descripción": "Editada", "Autor": "Vic", "Copyright": ""})
        self.assertTrue(destination.exists())
        self.assertEqual(editable_values(source)["Descripción"], "Original")
        self.assertEqual(editable_values(destination)["Descripción"], "Editada")

    def test_rejects_other_formats(self):
        png = self.root / "not_allowed.png"
        Image.new("RGB", (4, 4)).save(png)
        with self.assertRaises(ValueError):
            validate_image_path(png)

if __name__ == "__main__":
    unittest.main()
