"""Evaluación prudente y combinada de indicadores de IA y procedencia."""
from pathlib import Path
import re

AI_TERMS = {
    "Adobe Firefly": ("adobe firefly", "firefly"),
    "Midjourney": ("midjourney",),
    "DALL·E / OpenAI": ("dall-e", "openai"),
    "Stable Diffusion": ("stable diffusion", "stablediffusion", "automatic1111", "comfyui"),
    "Google Gemini / Imagen": ("google gemini", "imagen 3", "imagen 4", "gemini"),
    "Otros generadores": ("generative fill", "generative ai", "ai generated", "made with ai"),
}

def _metadata_hits(metadata: dict, terms: tuple[str, ...]) -> list[str]:
    hits = []
    for group, values in metadata.items():
        if not isinstance(values, dict):
            continue
        for key, value in values.items():
            raw = str(value).strip()
            if raw and any(term in f"{key} {raw}".lower() for term in terms):
                line = f"{group} · {key}: {raw}"
                if line not in hits:
                    hits.append(line)
    return hits[:8]

def _raw_text_hits(raw: bytes, terms: tuple[bytes, ...]) -> list[str]:
    """Recupera fragmentos ASCII legibles próximos a marcadores, sin exponer bloques binarios."""
    hits = []
    for term in terms:
        for match in re.finditer(re.escape(term), raw, re.IGNORECASE):
            start, end = max(0, match.start() - 90), min(len(raw), match.end() + 180)
            fragment = raw[start:end]
            fragment = re.sub(rb"[^\\x20-\\x7e\\t]", b" ", fragment)
            text = re.sub(r"\\s+", " ", fragment.decode("ascii", errors="ignore")).strip()
            if text and text not in hits:
                hits.append(text[:260])
            if len(hits) >= 4:
                return hits
    return hits

def inspect_provenance(path: str | Path, metadata: dict) -> list[tuple[str, str, str]]:
    """Devuelve tres indicadores con datos localizados y una explicación prudente."""
    try:
        raw = Path(path).read_bytes()
    except OSError as exc:
        return [
            ("Software / etiqueta IA", "No evaluable", f"No se pudo leer el archivo: {exc}"),
            ("SynthID", "No evaluable", "No se pudo examinar esta fuente."),
            ("C2PA / Content Credentials", "No evaluable", "No se pudo examinar esta fuente."),
        ]
    haystack = raw[: min(len(raw), 20_000_000)].lower()
    text = " ".join(str(v) for group in metadata.values() for v in group.values()).lower()
    combined = haystack + text.encode("utf-8", errors="ignore")

    matched = [label for label, terms in AI_TERMS.items() if any(term.encode() in combined for term in terms)]
    if matched:
        software_terms = tuple(term for label in matched for term in AI_TERMS[label])
        hits = _metadata_hits(metadata, software_terms)
        if not hits:
            hits = _raw_text_hits(raw, tuple(term.encode() for term in software_terms))
        evidence = " | ".join(hits) if hits else ", ".join(matched)
        software_detail = f"Texto/dato localizado: {evidence}. Coincidencia textual; no acredita por sí sola el origen."
        software_status = "Indicador localizado"
    else:
        software_status = "Sin mención reconocida"
        software_detail = "No se encontraron etiquetas reconocibles de generadores en los campos y bloques examinados."

    synth_terms = (b"synthid",)
    synth_hits = _metadata_hits(metadata, ("synthid",))
    if not synth_hits:
        synth_hits = _raw_text_hits(raw, synth_terms)
    if synth_hits or re.search(rb"synthid", combined):
        synth_status = "Indicador localizado"
        evidence = " | ".join(synth_hits) if synth_hits else "SynthID"
        synth_detail = f"Texto localizado: {evidence}. Es una mención textual; PhotoSign no detecta ni verifica la marca de agua SynthID."
    else:
        synth_status = "No evaluable"
        synth_detail = "No se encontró una mención textual. Una marca de agua SynthID puede no aparecer en metadatos ni texto."

    c2pa_terms = ("c2pa", "content credentials")
    c2pa_hits = _metadata_hits(metadata, c2pa_terms)
    if not c2pa_hits:
        c2pa_hits = _raw_text_hits(raw, tuple(term.encode() for term in c2pa_terms))
    if b"c2pa" in combined or b"content credentials" in combined:
        c2pa_status = "Indicador localizado"
        evidence = " | ".join(c2pa_hits) if c2pa_hits else "Marcador C2PA / Content Credentials"
        c2pa_detail = f"Texto/marcador localizado: {evidence}. No se validan firma, certificado ni cadena de confianza."
    else:
        c2pa_status = "Sin mención reconocida"
        c2pa_detail = "No se encontró un marcador C2PA reconocible en los bloques examinados; esto no demuestra autenticidad."
    return [
        ("Software / etiqueta IA", software_status, software_detail),
        ("SynthID", synth_status, synth_detail),
        ("C2PA / Content Credentials", c2pa_status, c2pa_detail),
    ]

def evaluate_provenance(findings: list[tuple[str, str, str]]) -> tuple[str, str]:
    """Combina los tres estados sin tratar un indicador no evaluable como negativo."""
    by_name = {name: status for name, status, _ in findings}
    software = by_name.get("Software / etiqueta IA", "No evaluable")
    synth = by_name.get("SynthID", "No evaluable")
    c2pa = by_name.get("C2PA / Content Credentials", "No evaluable")
    positives = sum(status == "Indicador localizado" for status in (software, synth, c2pa))
    unknowns = sum(status == "No evaluable" for status in (software, synth, c2pa))
    if software == "Indicador localizado" and synth == "Indicador localizado":
        return ("ES IA · INDICIOS COINCIDENTES",
                "Se han localizado una etiqueta de software/generador y una mención textual de SynthID. Son declaraciones coincidentes, no una verificación criptográfica ni una detección de la marca de agua.")
    if positives:
        return ("HAY INDICIOS DE IA",
                f"Se han localizado {positives} de 3 indicadores. Consulta el texto concreto de cada línea; los marcadores no equivalen automáticamente a una credencial autenticada.")
    if unknowns == 0:
        return ("NO SE HAN DETECTADO INDICIOS DE IA",
                "Las tres fuentes se han podido examinar sin localizar señales reconocidas. Esto no demuestra que la imagen sea auténtica ni que no haya sido generada por IA.")
    return ("RESULTADO INSUFICIENTE",
            f"No se han localizado indicadores positivos y {unknowns} de las 3 fuentes no han podido evaluarse completamente. No es correcto interpretarlo como «no es IA».")
