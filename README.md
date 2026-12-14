# PhotoSign 0.2

Explorador de metadatos de imágenes y editor limitado de información descriptiva.

## Funciones de 0.2

- Lectura de imágenes JPEG, WebP, PNG y TIFF.
- Exploración agrupada de datos de archivo, dimensiones, EXIF, GPS, IPTC IIM, XMP e ICC cuando los bloques pueden reconocerse.
- Huella SHA-256 del archivo para identificar exactamente el fichero inspeccionado.
- Panel de indicadores de IA y procedencia: busca menciones textuales conocidas y referencias C2PA/Content Credentials. No es un detector visual de IA ni valida criptográficamente credenciales.
- Edición de descripción, autor y copyright EXIF para JPEG y WebP.
- Importación limitada a esos tres campos descriptivos desde otra imagen JPEG/WebP.
- Guardado como copia; nunca sobrescribe el original.

## Límites deliberados

Los metadatos son declaraciones del propio archivo y pueden faltar, alterarse o eliminarse. La ausencia de etiquetas, C2PA o nombres de generadores no demuestra que una imagen sea una fotografía auténtica. La mención textual de SynthID no equivale a detectar la marca de agua. La lectura C2PA de esta versión solo localiza marcadores; no verifica firmas, certificados ni cadena de confianza.

No se copian ni falsifican datos de captura, GPS, modelo de cámara, identificadores de origen, marcas de agua ni credenciales criptográficas. La edición queda limitada a campos descriptivos.

## Formatos

| Formato | Lectura | Edición descriptiva |
|---|---:|---:|
| JPEG | Sí | Sí |
| WebP | Sí | Sí |
| PNG | Sí | No |
| TIFF | Sí | No |

## Ejecutar

Python 3.10+:

```bash
python -m pip install -r requirements.txt
python main.py
```

En Windows, ejecutar `build.bat`. Las pruebas se ejecutan antes de generar `dist\\PhotoSign.exe`.
