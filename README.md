# PhotoSign 0.1

Aplicación de escritorio para Windows destinada a leer, interpretar y editar metadatos descriptivos de imágenes JPEG y WebP.

## Alcance de PhotoSign 0.1

Flujo básico:
1. Cargar una imagen JPEG o WebP.
2. Visualizar sus metadatos disponibles.
3. Editar los campos descriptivos admitidos.
4. Usar **Importar de…** para cargar una imagen de referencia y copiar automáticamente los campos descriptivos compatibles.
5. Usar **Guardar como…** para elegir carpeta y nombre de salida.

### Límites de seguridad e integridad

PhotoSign no falsifica ni trasplanta firmas, certificados, credenciales de autenticidad, marcas de agua de procedencia ni datos de captura de cámara para presentar una imagen como si tuviera otro origen. La importación desde una referencia se limita a campos descriptivos editables (por ejemplo, descripción, autoría declarada y copyright); no copia fabricante/modelo de cámara, fecha de captura, software generador ni credenciales criptográficas.

La ausencia de un indicador no demuestra que una imagen sea una fotografía auténtica.

## Formatos admitidos

- JPEG (.jpg, .jpeg)
- WebP (.webp)

No se admiten otros formatos en esta versión.

## Arquitectura

- `main.py`: punto de entrada.
- `photosign/app.py`: interfaz de escritorio.
- `photosign/metadata.py`: lectura, edición y guardado de metadatos.
- `tests/`: pruebas del motor de metadatos.

La interfaz y el motor de metadatos se mantienen separados para facilitar pruebas y futuras ampliaciones.

## Requisitos

- Python 3.10 o posterior.
- Dependencias indicadas en `requirements.txt`.

## Ejecutar desde código

```bash
python -m pip install -r requirements.txt
python main.py
```

## Crear el ejecutable en Windows

En Windows, instala Python 3.10 o posterior y ejecuta `build.bat`. El script crea un entorno virtual, instala las dependencias, ejecuta las pruebas automatizadas y, si todo termina correctamente, genera `dist\\PhotoSign.exe`.

## Criterios de desarrollo

- Una función cada vez; probar antes de ampliar.
- No romper funciones ya verificadas.
- Registrar por separado incidencias de interfaz y de procesamiento.
- Mantener el original intacto: guardar siempre mediante **Guardar como…**.
- No añadir funciones fuera del alcance de 0.1.
