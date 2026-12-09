"""Motor de metadatos de PhotoSign 0.1.

Solo JPEG y WebP. La importación desde una referencia se limita a campos
descriptivos editables; no traslada datos de captura ni credenciales.
"""
from pathlib import Path
from typing import Any
from PIL import Image, ExifTags

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".webp"}
EDITABLE_TAGS = {"Descripción": 270, "Autor": 315, "Copyright": 33432}
TAG_NAMES = {value: key for key, value in ExifTags.TAGS.items()}

def validate_image_path(path: str | Path) -> Path:
    p = Path(path)
    if p.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError("PhotoSign 0.1 solo admite JPEG y WebP.")
    if not p.is_file():
        raise FileNotFoundError(p)
    with Image.open(p) as im:
        if im.format not in {"JPEG", "WEBP"}:
            raise ValueError("El contenido no es JPEG ni WebP.")
        im.verify()
    return p

def _decode(value: Any) -> str:
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace").rstrip("\\x00")
    return str(value)

def read_metadata(path: str | Path) -> dict[str, str]:
    p = validate_image_path(path)
    result = {
        "Archivo": p.name,
        "Formato": p.suffix.lower().lstrip(".").upper(),
        "Tamaño": f"{p.stat().st_size:,} bytes",
    }
    with Image.open(p) as im:
        result["Dimensiones"] = f"{im.width} × {im.height}"
        result["Modo"] = im.mode
        exif = im.getexif()
        for tag_id, value in exif.items():
            result[TAG_NAMES.get(tag_id, f"EXIF {tag_id}")] = _decode(value)
        for label, tag_id in EDITABLE_TAGS.items():
            result.setdefault(label, "")
    return result

def editable_values(path: str | Path) -> dict[str, str]:
    p = validate_image_path(path)
    with Image.open(p) as im:
        exif = im.getexif()
        return {label: _decode(exif.get(tag_id, "")) if tag_id in exif else ""
                for label, tag_id in EDITABLE_TAGS.items()}

def import_descriptive_metadata(reference_path: str | Path) -> dict[str, str]:
    """Lee únicamente descripción, autor y copyright de la referencia."""
    return editable_values(reference_path)

def save_image(source_path: str | Path, destination_path: str | Path,
               values: dict[str, str]) -> Path:
    source = validate_image_path(source_path)
    destination = Path(destination_path)
    if destination.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError("El destino debe ser JPEG o WebP.")
    if source.resolve() == destination.resolve():
        raise ValueError("Elige otro destino para conservar intacto el original.")
    output_format = "JPEG" if destination.suffix.lower() in {".jpg", ".jpeg"} else "WEBP"
    with Image.open(source) as original:
        image = original.copy()
        exif = original.getexif()
        for label, tag_id in EDITABLE_TAGS.items():
            value = str(values.get(label, "")).strip()
            if value:
                exif[tag_id] = value
            elif tag_id in exif:
                del exif[tag_id]
        options: dict[str, Any] = {}
        exif_bytes = exif.tobytes()
        if exif_bytes:
            options["exif"] = exif_bytes
        if output_format == "JPEG":
            if image.mode not in {"RGB", "L"}:
                image = image.convert("RGB")
            options.update(quality=95, optimize=True)
        else:
            options.update(quality=95)
        image.save(destination, format=output_format, **options)
    return destination
