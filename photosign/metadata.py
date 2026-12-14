"""Lectura estructurada de metadatos de imagen para PhotoSign 0.2.

La inspección es de solo lectura para los bloques técnicos y de procedencia.
La edición se limita deliberadamente a descripción, autor y copyright.
"""
from __future__ import annotations

from datetime import datetime
from hashlib import sha256
from pathlib import Path
from typing import Any
import io

from PIL import Image, ExifTags, ImageCms

READABLE_EXTENSIONS = {".jpg", ".jpeg", ".webp", ".png", ".tif", ".tiff"}
EDITABLE_EXTENSIONS = {".jpg", ".jpeg", ".webp"}
EDITABLE_TAGS = {"Descripción": 270, "Autor": 315, "Copyright": 33432}
TAG_NAMES = {value: key for key, value in ExifTags.TAGS.items()}
GPS_NAMES = {value: key for key, value in ExifTags.GPSTAGS.items()}


def validate_image_path(path: str | Path, *, for_edit: bool = False) -> Path:
    p = Path(path)
    allowed = EDITABLE_EXTENSIONS if for_edit else READABLE_EXTENSIONS
    if p.suffix.lower() not in allowed:
        formats = "JPEG y WebP para edición" if for_edit else "JPEG, WebP, PNG y TIFF para lectura"
        raise ValueError(f"PhotoSign admite {formats}.")
    if not p.is_file():
        raise FileNotFoundError(p)
    with Image.open(p) as im:
        expected = {"JPEG", "WEBP"} if for_edit else {"JPEG", "WEBP", "PNG", "TIFF"}
        if im.format not in expected:
            raise ValueError("La extensión no coincide con un formato admitido.")
        im.verify()
    return p


def _decode(value: Any) -> str:
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace").rstrip("\x00")
    if isinstance(value, (tuple, list)):
        return ", ".join(_decode(x) for x in value)
    if isinstance(value, dict):
        return "; ".join(f"{k}: {_decode(v)}" for k, v in value.items())
    return str(value)


def _gps_text(gps: dict) -> str:
    def dms_to_float(dms):
        vals = [float(x) for x in dms]
        return vals[0] + vals[1] / 60 + vals[2] / 3600
    try:
        lat = dms_to_float(gps.get(2, gps.get("GPSLatitude")))
        lon = dms_to_float(gps.get(4, gps.get("GPSLongitude")))
        if gps.get(1, gps.get("GPSLatitudeRef")) == "S": lat = -lat
        if gps.get(3, gps.get("GPSLongitudeRef")) == "W": lon = -lon
        return f"{lat:.6f}, {lon:.6f}"
    except Exception:
        return "Coordenadas GPS presentes (no interpretadas)"


def _iptc_records(data: bytes) -> list[tuple[int, int, bytes]]:
    """Extrae registros IIM de un bloque Photoshop APP13."""
    out = []; i = 0
    while i + 5 <= len(data):
        if data[i] != 0x1C:
            i += 1; continue
        record, dataset = data[i + 1], data[i + 2]
        length = int.from_bytes(data[i + 3:i + 5], "big"); header = 5
        if length & 0x8000:
            n = length & 0x7FFF
            if n == 0 or i + 5 + n > len(data): break
            length = int.from_bytes(data[i + 5:i + 5 + n], "big"); header += n
        start = i + header; end = start + length
        if end > len(data): break
        out.append((record, dataset, data[start:end])); i = end
    return out


def _jpeg_segments(path: Path) -> dict[str, Any]:
    result: dict[str, Any] = {"XMP": [], "IPTC": [], "ICC": [], "C2PA": False}
    try:
        raw = path.read_bytes()
        if not raw.startswith(b"\xff\xd8"): return result
        pos = 2
        while pos + 4 <= len(raw):
            if raw[pos] != 0xFF:
                pos += 1; continue
            while pos < len(raw) and raw[pos] == 0xFF: pos += 1
            if pos >= len(raw): break
            marker = raw[pos]; pos += 1
            if marker in (0xD9, 0xDA): break
            if marker in (0x01,) or 0xD0 <= marker <= 0xD7: continue
            if pos + 2 > len(raw): break
            length = int.from_bytes(raw[pos:pos + 2], "big")
            if length < 2 or pos + length > len(raw): break
            payload = raw[pos + 2:pos + length]; pos += length
            if marker == 0xE1 and payload.startswith(b"http://ns.adobe.com/xap/1.0/\x00"):
                result["XMP"].append(payload.split(b"\x00", 1)[1])
            elif marker == 0xED and payload.startswith(b"Photoshop 3.0\x00"):
                result["IPTC"].extend(_iptc_records(payload))
            elif marker == 0xE2 and payload.startswith(b"ICC_PROFILE\x00"):
                result["ICC"].append(payload[14:])
            if b"c2pa" in payload.lower() or b"content credentials" in payload.lower():
                result["C2PA"] = True
    except OSError:
        pass
    return result


def _webp_chunks(path: Path) -> dict[str, Any]:
    result: dict[str, Any] = {"XMP": [], "IPTC": [], "ICC": [], "C2PA": False}
    try:
        data = path.read_bytes()
        if data[:4] != b"RIFF" or data[8:12] != b"WEBP": return result
        pos = 12
        while pos + 8 <= len(data):
            kind = data[pos:pos + 4]; size = int.from_bytes(data[pos + 4:pos + 8], "little")
            chunk = data[pos + 8:pos + 8 + size]; pos += 8 + size + (size & 1)
            if kind == b"XMP ": result["XMP"].append(chunk)
            elif kind == b"ICCP": result["ICC"].append(chunk)
            if b"c2pa" in chunk.lower() or b"content credentials" in chunk.lower(): result["C2PA"] = True
    except OSError:
        pass
    return result


def _png_chunks(path: Path) -> dict[str, Any]:
    result: dict[str, Any] = {"XMP": [], "IPTC": [], "ICC": [], "C2PA": False}
    try:
        data = path.read_bytes(); pos = 8
        if data[:8] != b"\x89PNG\r\n\x1a\n": return result
        while pos + 12 <= len(data):
            size = int.from_bytes(data[pos:pos + 4], "big"); kind = data[pos + 4:pos + 8]
            chunk = data[pos + 8:pos + 8 + size]; pos += 12 + size
            if kind == b"iTXt" and b"XML:com.adobe.xmp" in chunk:
                result["XMP"].append(chunk)
            elif kind == b"iCCP": result["ICC"].append(chunk)
            if b"c2pa" in chunk.lower() or b"content credentials" in chunk.lower(): result["C2PA"] = True
            if kind == b"IEND": break
    except OSError:
        pass
    return result


def _xmp_properties(blobs: list[bytes]) -> list[str]:
    import re
    found = []
    patterns = [
        ("CreatorTool", "Software declarado"), ("CreateDate", "Fecha XMP"),
        ("ModifyDate", "Modificación XMP"), ("MetadataDate", "Fecha de metadatos"),
        ("Creator", "Creador declarado"), ("Rights", "Derechos XMP"),
        ("Description", "Descripción XMP"), ("Label", "Etiqueta XMP"),
    ]
    for blob in blobs:
        text = blob.decode("utf-8", errors="replace")
        for key, label in patterns:
            match = re.search(rf"(?:\w+:)?{key}\s*=\s*[\"']([^\"']+)", text)
            if not match:
                match = re.search(rf"<(?:\w+:)?{key}[^>]*>(.*?)</", text, re.S)
            if match:
                value = re.sub(r"\s+", " ", match.group(1)).strip()
                if value and f"{label}: {value}" not in found: found.append(f"{label}: {value}")
    return found


def _icc_info(profiles: list[bytes], pillow_profile: bytes | None) -> list[str]:
    data = b"".join(profiles) if profiles else pillow_profile
    if not data: return ["No se ha encontrado un perfil ICC incrustado."]
    info = [f"Perfil ICC incrustado ({len(data):,} bytes)"]
    try:
        profile = ImageCms.ImageCmsProfile(io.BytesIO(data))
        info.append(f"Nombre: {ImageCms.getProfileName(profile).strip()}")
        info.append(f"Descripción: {ImageCms.getProfileDescription(profile).strip()}")
    except Exception:
        info.append("El perfil está presente, pero Pillow no pudo interpretar su descripción.")
    return info


def read_metadata(path: str | Path) -> dict[str, dict[str, str]]:
    p = validate_image_path(path)
    stat = p.stat(); hasher = sha256()
    with p.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(block)
    groups: dict[str, dict[str, str]] = {
        "Archivo": {}, "Imagen": {}, "EXIF": {}, "GPS": {},
        "IPTC": {}, "XMP": {}, "Color": {}, "Procedencia": {},
    }
    groups["Archivo"].update({
        "Nombre": p.name, "Ruta": str(p.resolve()), "Formato": p.suffix.lower().lstrip(".").upper(),
        "Tamaño": f"{stat.st_size:,} bytes", "Última modificación": datetime.fromtimestamp(stat.st_mtime).astimezone().isoformat(timespec="seconds"),
        "SHA-256": hasher.hexdigest(),
    })
    with Image.open(p) as im:
        groups["Imagen"].update({"Dimensiones": f"{im.width} × {im.height} px", "Ancho": str(im.width),
            "Alto": str(im.height), "Modo de color": im.mode, "Fotogramas": str(getattr(im, "n_frames", 1)),
            "DPI": _decode(im.info.get("dpi", "No declarado")), "Formato interno": str(im.format)})
        if im.info.get("transparency") is not None: groups["Imagen"]["Transparencia"] = "Sí"
        exif = im.getexif()
        for tag_id, value in exif.items():
            name = TAG_NAMES.get(tag_id, f"EXIF {tag_id}")
            if tag_id == 34853 and isinstance(value, dict):
                gps = {GPS_NAMES.get(k, str(k)): v for k, v in value.items()}
                groups["GPS"]["Coordenadas"] = _gps_text(gps)
                for k, v in gps.items(): groups["GPS"][k] = _decode(v)
            else:
                groups["EXIF"][name] = _decode(value)
        for label, tag_id in EDITABLE_TAGS.items():
            groups["EXIF"].setdefault(label, "No declarado")
        for key, value in im.info.items():
            if key not in {"exif", "icc_profile", "dpi", "transparency", "duration", "loop", "background"}:
                groups["Imagen"][f"Info: {key}"] = _decode(value)[:1000]
        pillow_icc = im.info.get("icc_profile")
    if p.suffix.lower() in {".jpg", ".jpeg"}: raw = _jpeg_segments(p)
    elif p.suffix.lower() == ".webp": raw = _webp_chunks(p)
    elif p.suffix.lower() == ".png": raw = _png_chunks(p)
    else: raw = {"XMP": [], "IPTC": [], "ICC": [], "C2PA": False}
    iptc_names = {(2, 5): "Objeto", (2, 25): "Palabras clave", (2, 80): "Autor", (2, 105): "Titular", (2, 120): "Descripción", (2, 116): "Copyright"}
    for record, dataset, value in raw["IPTC"]:
        name = iptc_names.get((record, dataset), f"IIM {record}:{dataset}")
        groups["IPTC"].setdefault(name, value.decode("utf-8", errors="replace"))
    if not groups["IPTC"]: groups["IPTC"]["Estado"] = "No se han encontrado registros IPTC IIM reconocidos."
    xmp = _xmp_properties(raw["XMP"])
    for i, line in enumerate(xmp, 1): groups["XMP"][f"Propiedad {i}"] = line
    if not xmp: groups["XMP"]["Estado"] = "No se han extraído propiedades XMP reconocibles."
    for i, line in enumerate(_icc_info(raw["ICC"], pillow_icc), 1): groups["Color"][f"ICC {i}"] = line
    groups["Procedencia"]["Credenciales C2PA"] = "Se han detectado datos o referencias C2PA; no se ha validado su firma." if raw["C2PA"] else "No se ha detectado un bloque C2PA reconocible. Esto no demuestra autenticidad ni ausencia de edición."
    groups["Procedencia"]["Interpretación"] = "Los metadatos describen lo declarado por el archivo; por sí solos no prueban quién creó la imagen ni cómo se capturó."
    return {k: v for k, v in groups.items() if v}


def editable_values(path: str | Path) -> dict[str, str]:
    p = validate_image_path(path, for_edit=True)
    with Image.open(p) as im:
        exif = im.getexif()
        return {label: _decode(exif.get(tag_id, "")) if tag_id in exif else "" for label, tag_id in EDITABLE_TAGS.items()}


def import_descriptive_metadata(reference_path: str | Path) -> dict[str, str]:
    """Importa solo descripción, autor y copyright declarados en EXIF."""
    return editable_values(reference_path)


def save_image(source_path: str | Path, destination_path: str | Path, values: dict[str, str]) -> Path:
    source = validate_image_path(source_path, for_edit=True); destination = Path(destination_path)
    if destination.suffix.lower() not in EDITABLE_EXTENSIONS:
        raise ValueError("El destino debe ser JPEG o WebP.")
    if source.resolve() == destination.resolve():
        raise ValueError("Elige otro destino para conservar intacto el original.")
    output_format = "JPEG" if destination.suffix.lower() in {".jpg", ".jpeg"} else "WEBP"
    with Image.open(source) as original:
        image = original.copy(); exif = original.getexif()
        for label, tag_id in EDITABLE_TAGS.items():
            value = str(values.get(label, "")).strip()
            if value: exif[tag_id] = value
            elif tag_id in exif: del exif[tag_id]
        options: dict[str, Any] = {}
        exif_bytes = exif.tobytes()
        if exif_bytes: options["exif"] = exif_bytes
        icc = original.info.get("icc_profile")
        if icc: options["icc_profile"] = icc
        if output_format == "JPEG":
            if image.mode not in {"RGB", "L"}: image = image.convert("RGB")
            options.update(quality=95, optimize=True)
        else: options.update(quality=95)
        image.save(destination, format=output_format, **options)
    return destination
