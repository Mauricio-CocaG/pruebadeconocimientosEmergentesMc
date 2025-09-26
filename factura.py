import cv2
import pytesseract
import re
import os
import glob

#  Ruta a Tesseract (solo Windows)
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# ====== FUNCIÓN AUXILIAR ======
def to_float(num_str: str) -> float:
    """Convierte un string numérico a float (acepta , o . como decimal)."""
    return float(num_str.replace(",", ".").replace("$", "").strip())

# ====== CARPETA DE FACTURAS ======
carpeta = r"D:\Descargas\Emergentes12692025\factura"

# Extensiones válidas
extensiones = ["*.jpg", "*.jpeg", "*.png", "*.tif", "*.tiff"]

# Buscar todos los archivos de imágenes
imagenes = []
for ext in extensiones:
    imagenes.extend(glob.glob(os.path.join(carpeta, ext)))

if not imagenes:
    print(" No se encontraron facturas en la carpeta.")
    exit()

print(f"📂 Facturas encontradas: {len(imagenes)}")

# ====== RECORRER FACTURAS ======
for image_path in imagenes:
    print("\n" + "="*50)
    print(f"📄 Procesando factura: {image_path}")

    img = cv2.imread(image_path)
    if img is None:
        print(f"⚠️ No se pudo abrir la imagen: {image_path}")
        continue

    # ====== PREPROCESAMIENTO ======
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.medianBlur(gray, 3)  # elimina ruido
    thresh = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 2
    )

    # ====== OCR ======
    custom_config = r'--oem 3 --psm 6'
    text = pytesseract.image_to_string(thresh, lang="eng", config=custom_config)

    print("\n=== TEXTO DETECTADO ===")
    print(text)

    # ====== PROCESAR LÍNEAS ======
    lineas = [re.sub(r"\s+", " ", l.strip()) for l in text.splitlines() if l.strip()]
    detalles = []

    # Regex: cantidad, descripción, precio unitario, importe
    patron = re.compile(
        r"(\d+)\s+([A-Za-z0-9ÁÉÍÓÚáéíóúñÑ\-\.,\s]+?)\s+\$?(\d+(?:[.,]\d{1,2})?)\s+\$?(\d+(?:[.,]\d{1,2})?)"
    )

    for linea in lineas:
        match = patron.search(linea)
        if match:
            cantidad = int(match.group(1))
            descripcion = match.group(2).strip()
            precio_unit = to_float(match.group(3))
            importe = to_float(match.group(4))

            # Validación extra
            if abs((cantidad * precio_unit) - importe) > 0.05:
                print(f"Posible error en línea: {linea}")

            detalles.append((cantidad, descripcion, precio_unit, importe))

    print("\n=== DETALLES EXTRAÍDOS ===")
    if detalles:
        for d in detalles:
            print(d)
    else:
        print(" No se detectaron importes en la factura")

    # ====== VERIFICAR TOTALES ======
    total_match = re.search(
        r"(TOTAL|TOTAL A PAGAR|IMPORTE FINAL)\s+\$?(\d+(?:[.,]\d{1,2})?)",
        text, re.IGNORECASE
    )

    total_factura = None
    if total_match:
        total_factura = to_float(total_match.group(2))

    suma = sum(importe for _, _, _, importe in detalles)

    print("\n=== VERIFICACIÓN ===")
    print(f"Suma calculada: {suma:.2f}")
    if total_factura is not None:
        print(f"Total en factura: {total_factura:.2f}")
        if abs(suma - total_factura) < 0.01:
            print("La suma coincide con el total")
        else:
            print("La suma NO coincide con el total")
    else:
        print(" No se encontró el campo TOTAL en la factura")
