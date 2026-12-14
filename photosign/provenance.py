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


def inspect_provenance(path: str | Path, metadata: dict) -> list[tuple[str, str, str]]:
    """Devuelve exactamente tres indicadores con estado y texto explicativo."""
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
        software_status = "Indicador localizado"
        software_detail = "Etiquetas o nombres localizados: " + ", ".join(matched) + ". Coincidencia textual; no acredita por sí sola el origen."
    else:
        software_status = "Sin mención reconocida"
        software_detail = "Se examinó el contenido accesible y no se reconocieron etiquetas de generadores conocidos."

    if re.search(rb"synthid", combined):
        synth_status = "Indicador localizado"
        synth_detail = "Se localizó el texto «SynthID». Es una mención textual; esta versión no detecta ni verifica la marca de agua SynthID."
    else:
        synth_status = "No evaluable"
        synth_detail = "No se encontró una mención textual. Una marca de agua SynthID puede no ser visible en metadatos ni en texto."

    if b"c2pa" in combined or b"content credentials" in combined:
        c2pa_status = "Indicador localizado"
        c2pa_detail = "Se localizó un marcador o referencia C2PA / Content Credentials. La firma y la cadena de confianza no se validan en esta versión."
    else:
        c2pa_status = "Sin mención reconocida"
        c2pa_detail = "Se examinaron los bloques accesibles y no se reconoció un marcador C2PA. No demuestra autenticidad."
    return [
        ("Software / etiqueta IA", software_status, software_detail),
        ("SynthID", synth_status, synth_detail),
        ("C2PA / Content Credentials", c2pa_status, c2pa_detail),
    ]


def evaluate_provenance(findings: list[tuple[str, str, str]]) -> tuple[str, str]:
    """Combina los tres estados sin tratar un indicador no evaluable como negativo."""
    by_name = {name: (status, detail) for name, status, detail in findings}
    software = by_name.get("Software / etiqueta IA", ("No evaluable", ""))[0]
    synth = by_name.get("SynthID", ("No evaluable", ""))[0]
    c2pa = by_name.get("C2PA / Content Credentials", ("No evaluable", ""))[0]
    positives = sum(status == "Indicador localizado" for status in (software, synth, c2pa))
    unknowns = sum(status == "No evaluable" for status in (software, synth, c2pa))

    if software == "Indicador localizado" and synth == "Indicador localizado":
        return ("ES IA · INDICIOS COINCIDENTES",
                "Se han localizado una etiqueta de software/generador y una mención textual de SynthID. Son declaraciones coincidentes, pero no se ha verificado criptográficamente su origen ni la marca de agua.")
    if positives:
        return ("HAY INDICIOS DE IA",
                f"Se han localizado {positives} de 3 indicadores. Revisa los detalles de cada línea; los marcadores encontrados no equivalen automáticamente a una credencial autenticada.")
    if unknowns == 0:
        return ("NO SE HAN DETECTADO INDICIOS DE IA",
                "Las tres fuentes se han podido examinar sin localizar señales reconocidas. Esto no demuestra que la imagen sea auténtica ni que no haya sido generada por IA.")
    return ("RESULTADO INSUFICIENTE",
            f"No se han localizado indicadores positivos y {unknowns} de las 3 fuentes no han podido evaluarse completamente. No es correcto interpretarlo como «no es IA».")
