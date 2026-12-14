"""Evaluación prudente de indicadores de IA y procedencia.

No es un detector de IA ni valida criptográficamente Content Credentials.
"""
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


def inspect_provenance(path: str | Path, metadata: dict) -> list[tuple[str, str, str]]:
    """Devuelve (indicador, estado, explicación), sin inferir autenticidad visual."""
    try: raw = Path(path).read_bytes()
    except OSError as exc: return [("Lectura", "Error", str(exc))]
    haystack = raw[: min(len(raw), 20_000_000)].lower()
    text = " ".join(str(v) for group in metadata.values() for v in group.values()).lower()
    combined = haystack + text.encode("utf-8", errors="ignore")
    findings = []
    if b"c2pa" in combined or b"content credentials" in combined:
        findings.append(("C2PA / Content Credentials", "Indicador localizado", "Hay una referencia o bloque asociado. PhotoSign no valida aquí la firma ni la cadena de confianza."))
    else:
        findings.append(("C2PA / Content Credentials", "No localizado", "No se encontró un marcador reconocible. Puede haber credenciales no detectadas; su ausencia no acredita autenticidad."))
    matched = []
    for label, terms in AI_TERMS.items():
        if any(term.encode() in combined for term in terms): matched.append(label)
    if matched:
        findings.append(("Software / etiquetas de IA", "Mención encontrada", "Coincidencias textuales: " + ", ".join(matched) + ". Son metadatos declarativos, no una prueba concluyente."))
    else:
        findings.append(("Software / etiquetas de IA", "Sin mención reconocida", "No se encontraron nombres o etiquetas de generadores conocidos en los datos inspeccionados."))
    if re.search(rb"synthid", combined):
        findings.append(("SynthID", "Texto identificador localizado", "Se encontró la cadena SynthID; esto no equivale a detectar ni verificar una marca de agua SynthID."))
    else:
        findings.append(("SynthID", "No evaluable por esta lectura", "SynthID puede estar codificado en señales que no son texto ni metadatos convencionales."))
    findings.append(("Conclusión", "No concluyente", "Los metadatos pueden faltar, modificarse o eliminarse. Para evaluar autenticidad hacen falta fuentes y verificaciones independientes."))
    return findings
