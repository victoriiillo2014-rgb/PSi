# PhotoSign 0.2b

Explorador de metadatos de imágenes, indicadores de IA/procedencia y editor limitado de información descriptiva.

## Funciones de 0.2b

- Lectura de imágenes JPEG, WebP, PNG y TIFF.
- Exploración agrupada de archivo, dimensiones, EXIF, GPS, IPTC IIM, XMP e ICC cuando los bloques pueden reconocerse.
- Huella SHA-256.
- Panel de IA y procedencia con exactamente tres indicadores: Software/etiqueta IA, SynthID y C2PA/Content Credentials.
- Diagnóstico combinado: sin indicios detectados, hay indicios, declaraciones coincidentes de IA o resultado insuficiente.
- Cada indicador muestra el texto/dato localizado cuando está disponible, junto con su interpretación y límites. No se valida la firma C2PA ni se detecta técnicamente la marca de agua SynthID.
- Edición de descripción, autor y copyright EXIF para JPEG y WebP.
- Guardar sobrescribe el archivo cargado tras confirmación; Guardar como crea una copia. Si se localizan referencias C2PA, el guardado se bloquea para no eliminar o invalidar credenciales de procedencia.
- La importación de metadatos descriptivos se ha retirado temporalmente.
- Ventana maximizada al arrancar.

## Estructura portable de Windows

El paquete distribuido contiene únicamente estos dos elementos en la raíz:

```text
PhotoSign/
├── PhotoSign.exe
└── Internal/
    ├── assets/
    │   └── PhotoSign.ico
    └── (bibliotecas y componentes internos de ejecución)
```

No es una compilación de un solo archivo: `Internal` contiene las bibliotecas y recursos que necesita el ejecutable. Para mover o copiar PhotoSign, conserva siempre la carpeta `Internal` junto a `PhotoSign.exe`. No requiere instalar Python.

## Límites

Los metadatos son declaraciones del propio archivo y pueden faltar, alterarse o eliminarse. «No se han detectado indicios» no demuestra autenticidad. La coincidencia de software y mención textual SynthID se muestra como declaraciones coincidentes, no como prueba criptográfica. La lectura C2PA solo localiza marcadores; no verifica firmas, certificados ni cadena de confianza.

No se copian ni falsifican datos de captura, GPS, cámara, marcas de agua ni credenciales criptográficas.

## Formatos

| Formato | Lectura | Edición |
|---|---:|---:|
| JPEG | Sí | Sí |
| WebP | Sí | Sí |
| PNG | Sí | No |
| TIFF | Sí | No |

## Ejecutar desde código

Python 3.10+:

```bash
python -m pip install -r requirements.txt
python main.py
```

En Windows, ejecutar `build.bat`. El resultado se genera en `dist/PhotoSign/`, con `PhotoSign.exe` y `Internal/`.
