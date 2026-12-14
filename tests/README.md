# Pruebas PhotoSign 0.2

Las pruebas automatizadas verifican:

1. Lectura de imágenes JPEG, WebP, PNG y TIFF.
2. Extracción de dimensiones y huella SHA-256.
3. Lectura y edición descriptiva EXIF en JPEG/WebP.
4. Restricción de edición a JPEG/WebP, aunque PNG/TIFF se puedan inspeccionar.
5. Importación limitada a descripción, autor y copyright.
6. Guardado como copia y conservación del original.
7. Rechazo de extensiones/formato falsos y prevención de sobrescritura.
8. Mensajes de procedencia prudentes: ninguna ausencia de marcador se interpreta como prueba de autenticidad.

Ejecutar con `python -m unittest discover -s tests -v`.
