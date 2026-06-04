import xlrd
import csv
import shutil
import os

xls_path = '/home/will/Documentos/Ventas x Productos - Unidades 2023.xls'
csv_path = '/home/will/Documentos/Ventas_Formateado_2023.csv'
backup_path = '/home/will/Documentos/Ventas_Formateado_2023_BACKUP.csv'

# Step 1: Backup the existing CSV if it exists and backup doesn't already exist
if os.path.exists(csv_path) and not os.path.exists(backup_path):
    print(f"Creando copia de seguridad de {csv_path} en {backup_path}...")
    shutil.copyfile(csv_path, backup_path)

# Step 2: Open the Excel workbook
print(f"Abriendo {xls_path}...")
workbook = xlrd.open_workbook(xls_path)
sheets = [s for s in workbook.sheet_names() if s != 'Totalizado']

# Feriados oficiales en Ecuador 2023 (Formato DD/MM/YYYY)
ecuador_holidays = {
    '01/01/2023', '02/01/2023',  # Año Nuevo y feriado trasladado
    '20/02/2023', '21/02/2023',  # Carnaval
    '07/04/2023',                # Viernes Santo
    '01/05/2023',                # Día del Trabajo
    '24/05/2023', '26/05/2023',  # Batalla de Pichincha
    '24/07/2023', '25/07/2023',  # Fundación de Guayaquil (Feriado Local)
    '10/08/2023', '11/08/2023',  # Primer Grito de Independencia
    '09/10/2023',                # Independencia de Guayaquil
    '02/11/2023',                # Día de los Difuntos
    '03/11/2023',                # Independencia de Cuenca
    '25/12/2023'                 # Navidad
}

reconstructed_rows = []

# Step 3: Process each monthly sheet
for name in sheets:
    sheet = workbook.sheet_by_name(name)
    header_idx = -1
    for r in range(sheet.nrows):
        row_vals = sheet.row_values(r)
        if 'Codigo' in row_vals and 'Producto' in row_vals:
            header_idx = r
            break
            
    if header_idx == -1:
        print(f"ADVERTENCIA: No se encontró cabecera en la hoja {name}. Omitiendo.")
        continue
        
    header = sheet.row_values(header_idx)
    codigo_idx = header.index('Codigo')
    producto_idx = header.index('Producto')
    categoria_idx = header.index('Categoria') if 'Categoria' in header else -1
    
    # Identify date columns (columns containing '/' or '-')
    date_cols = []
    for idx, val in enumerate(header):
        val_str = str(val).strip()
        if '/' in val_str or '-' in val_str:
            date_cols.append((idx, val_str))
            
    print(f"Procesando hoja {name}: Fila cabecera={header_idx}, Columnas de fecha={len(date_cols)}, Columna Categoría={categoria_idx}")
    
    # Process rows below header
    for r in range(header_idx + 1, sheet.nrows):
        row = sheet.row_values(r)
        if len(row) <= max(codigo_idx, producto_idx):
            continue
            
        code = str(row[codigo_idx]).strip()
        prod = str(row[producto_idx]).strip()
        
        # Skip empty rows, summary rows, or ledger account rows
        if not code or code.lower() in ('codigo', 'total', 'cuenta'):
            continue
        if '.' in code and code.replace('.', '').isdigit():
            # Skip ledger accounts like '4.1.1.1'
            continue
            
        # Get category if column exists
        cat_val = ""
        if categoria_idx != -1 and categoria_idx < len(row):
            cat_val = str(row[categoria_idx]).strip()
            
        # EXCLUDE specific categories (Asados, Inactivos, Otros Productos Gto)
        cat_lower = cat_val.lower()
        if 'asado' in cat_lower or 'inactivo' in cat_lower or 'gto' in cat_lower:
            continue
            
        # EXCLUDE specific products (moros, vino, menestra)
        prod_lower = prod.lower()
        if 'moro' in prod_lower or 'vino' in prod_lower or 'menestra' in prod_lower:
            continue
            
        for col_idx, date_str in date_cols:
            val = row[col_idx]
            try:
                units = int(float(val))
            except (ValueError, TypeError):
                units = 0
                
            if units > 0:
                dia_tipo = 'Feriado' if date_str in ecuador_holidays else 'Regular'
                reconstructed_rows.append({
                    'Fecha': date_str,
                    'Codigo': code,
                    'Producto': prod,
                    'Unidades': units,
                    'Categoria': cat_val,
                    'Dia_Especial': dia_tipo
                })

print(f"\nTotal de registros reconstruidos en memoria (excluyendo asados): {len(reconstructed_rows)}")

# Step 4: Write the reconstructed rows to the CSV file
print(f"Escribiendo registros en {csv_path}...")
with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=['Fecha', 'Codigo', 'Producto', 'Unidades', 'Categoria', 'Dia_Especial'])
    writer.writeheader()
    for row in reconstructed_rows:
        writer.writerow(row)

print("¡Reconstrucción completada con éxito!")
