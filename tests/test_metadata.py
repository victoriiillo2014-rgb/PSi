import tempfile
import unittest
from pathlib import Path
from PIL import Image
from photosign.metadata import (editable_values, import_descriptive_metadata,
    read_metadata, save_image, validate_image_path)
from photosign.provenance import inspect_provenance, evaluate_provenance

class MetadataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.root = Path(self.temp.name)
    def tearDown(self): self.temp.cleanup()
    def make_image(self, name, fmt, description="", artist="", copyright=""):
        path = self.root / name; image = Image.new("RGB", (24, 16), "navy")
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
            self.assertIn("Dimensiones", data["Imagen"])
            self.assertEqual(editable_values(path)["Descripción"], "Prueba")
            self.assertEqual(len(data["Archivo"]["SHA-256"]), 64)
    def test_reads_png_and_tiff_without_enabling_edit(self):
        for name, fmt in (("x.png", "PNG"), ("x.tiff", "TIFF")):
            path = self.make_image(name, fmt, description="Solo lectura")
            self.assertIn("Imagen", read_metadata(path))
            with self.assertRaises(ValueError): editable_values(path)
    def test_imports_only_descriptive_fields(self):
        ref = self.make_image("reference.jpg", "JPEG", "Texto", "Autora", "Copyright")
        self.assertEqual(import_descriptive_metadata(ref), {"Descripción":"Texto", "Autor":"Autora", "Copyright":"Copyright"})
    def test_save_creates_copy_and_keeps_source(self):
        source = self.make_image("source.jpg", "JPEG", "Original"); dest = self.root / "output.jpg"
        save_image(source, dest, {"Descripción":"Editada", "Autor":"Vic", "Copyright":""})
        self.assertTrue(dest.exists()); self.assertEqual(editable_values(source)["Descripción"], "Original")
        self.assertEqual(editable_values(dest)["Descripción"], "Editada")
    def test_rejects_other_formats_and_mismatched_extension(self):
        png = self.root / "not_allowed.png"; Image.new("RGB", (4,4)).save(png)
        with self.assertRaises(ValueError): validate_image_path(png, for_edit=True)
        fake = self.root / "fake.jpg"; fake.write_text("not an image")
        with self.assertRaises(Exception): validate_image_path(fake)
    def test_refuses_overwrite(self):
        source = self.make_image("same.jpg", "JPEG")
        with self.assertRaises(ValueError): save_image(source, source, {})
    def test_provenance_is_cautious(self):
        p = self.root / "ai.jpg"; p.write_bytes(b"not image but marker Adobe Firefly")
        rows = inspect_provenance(p, {})
        self.assertEqual(evaluate_provenance(rows)[0], "HAY INDICIOS DE IA")

if __name__ == "__main__": unittest.main()
