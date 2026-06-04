import pandas as pd
import xlrd
import os
import glob
import re

# ==========================================
# CONFIGURACIÓN
# ==========================================
# Directorio del proyecto actual
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
# Ruta de la carpeta donde están los 30 archivos de Excel crudos (dentro del proyecto!)
INPUT_DIR = os.path.join(PROJECT_DIR, "Reportes de Ventas")
# Ruta donde se guardará el Parquet consolidado definitivo
OUTPUT_PARQUET = os.path.join(PROJECT_DIR, "Ventas_Consolidadas_2022_2026.parquet")

def identificar_metadatos(filename):
    """
    Intenta extraer la Sucursal, el Año y el Tipo de Métrica (Unidades o Dólares)
    a partir del nombre del archivo Excel.
    Formato real: ReporteVentas [Año] [Sucursal] [Rubro].xls
    Ejemplos: ReporteVentas 2022 PF ##.xls (Unidades) | ReporteVentas 2022 S7 $$.xls (USD)
    """
    clean_name = filename.replace(".xlsx", "").replace(".xls", "").strip()
    parts = clean_name.split()
    
    metrica = "Unidades"
    sucursal = "SUCURSAL"
    anio = 2023
    
    # 1. Intentar por despiece exacto (split por espacios)
    if len(parts) >= 4 and parts[0].startswith("ReporteVentas"):
        try:
            anio = int(parts[1])
            sucursal = parts[2].upper()
            rubro = parts[3]
            if "$$" in rubro:
                metrica = "USD"
            else:
                metrica = "Unidades"
            return metrica, sucursal, anio
        except Exception:
            pass
            
    # 2. Fallback de emergencia usando expresiones regulares
    anio_match = re.search(r"(202[2-6])", filename)
    if anio_match:
        anio = int(anio_match.group(1))
        
    suc_match = re.search(r"202[2-6]\s+([A-Za-z0-9]{2})", filename)
    if suc_match:
        sucursal = suc_match.group(1).upper()
        
    if "$$" in filename:
        metrica = "USD"
    else:
        metrica = "Unidades"
        
    return metrica, sucursal, anio

def crear_plantilla_feriados(path):
    """
    Crea un archivo Excel de feriados oficiales para Ecuador (incluyendo Guayaquil local)
    del período 2022-2026 pre-poblado, para ahorrarle tiempo al usuario.
    Tiene un fallback a CSV en caso de que falte openpyxl en el entorno.
    """
    print(f"-> Creando plantilla de feriados pre-poblada en {path}...")
    feriados_data = [
        # 2022
        {"Fecha": "01/01/2022", "Nombre_Feriado": "Año Nuevo", "Tipo": "Nacional"},
        {"Fecha": "03/01/2022", "Nombre_Feriado": "Feriado Año Nuevo (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "28/02/2022", "Nombre_Feriado": "Carnaval", "Tipo": "Nacional"},
        {"Fecha": "01/03/2022", "Nombre_Feriado": "Carnaval", "Tipo": "Nacional"},
        {"Fecha": "15/04/2022", "Nombre_Feriado": "Viernes Santo", "Tipo": "Nacional"},
        {"Fecha": "02/05/2022", "Nombre_Feriado": "Día del Trabajo (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "08/05/2022", "Nombre_Feriado": "Día de la Madre", "Tipo": "Comercial"},
        {"Fecha": "23/05/2022", "Nombre_Feriado": "Batalla de Pichincha (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "19/06/2022", "Nombre_Feriado": "Día del Padre", "Tipo": "Comercial"},
        {"Fecha": "25/07/2022", "Nombre_Feriado": "Fundación de Guayaquil", "Tipo": "Local"},
        {"Fecha": "12/08/2022", "Nombre_Feriado": "Primer Grito de Independencia (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "10/10/2022", "Nombre_Feriado": "Independencia de Guayaquil (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "02/11/2022", "Nombre_Feriado": "Día de los Difuntos", "Tipo": "Nacional"},
        {"Fecha": "03/11/2022", "Nombre_Feriado": "Independencia de Cuenca", "Tipo": "Nacional"},
        {"Fecha": "04/11/2022", "Nombre_Feriado": "Feriado Difuntos (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "26/12/2022", "Nombre_Feriado": "Navidad (Traslado)", "Tipo": "Nacional"},

        # 2023
        {"Fecha": "01/01/2023", "Nombre_Feriado": "Año Nuevo", "Tipo": "Nacional"},
        {"Fecha": "02/01/2023", "Nombre_Feriado": "Feriado Año Nuevo (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "20/02/2023", "Nombre_Feriado": "Carnaval", "Tipo": "Nacional"},
        {"Fecha": "21/02/2023", "Nombre_Feriado": "Carnaval", "Tipo": "Nacional"},
        {"Fecha": "07/04/2023", "Nombre_Feriado": "Viernes Santo", "Tipo": "Nacional"},
        {"Fecha": "01/05/2023", "Nombre_Feriado": "Día del Trabajo", "Tipo": "Nacional"},
        {"Fecha": "14/05/2023", "Nombre_Feriado": "Día de la Madre", "Tipo": "Comercial"},
        {"Fecha": "26/05/2023", "Nombre_Feriado": "Batalla de Pichincha (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "18/06/2023", "Nombre_Feriado": "Día del Padre", "Tipo": "Comercial"},
        {"Fecha": "24/07/2023", "Nombre_Feriado": "Fundación de Guayaquil", "Tipo": "Local"},
        {"Fecha": "25/07/2023", "Nombre_Feriado": "Fundación de Guayaquil", "Tipo": "Local"},
        {"Fecha": "11/08/2023", "Nombre_Feriado": "Primer Grito de Independencia (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "09/10/2023", "Nombre_Feriado": "Independencia de Guayaquil", "Tipo": "Nacional"},
        {"Fecha": "02/11/2023", "Nombre_Feriado": "Día de los Difuntos", "Tipo": "Nacional"},
        {"Fecha": "03/11/2023", "Nombre_Feriado": "Independencia de Cuenca", "Tipo": "Nacional"},
        {"Fecha": "25/12/2023", "Nombre_Feriado": "Navidad", "Tipo": "Nacional"},

        # 2024
        {"Fecha": "01/01/2024", "Nombre_Feriado": "Año Nuevo", "Tipo": "Nacional"},
        {"Fecha": "12/02/2024", "Nombre_Feriado": "Carnaval", "Tipo": "Nacional"},
        {"Fecha": "13/02/2024", "Nombre_Feriado": "Carnaval", "Tipo": "Nacional"},
        {"Fecha": "29/03/2024", "Nombre_Feriado": "Viernes Santo", "Tipo": "Nacional"},
        {"Fecha": "03/05/2024", "Nombre_Feriado": "Día del Trabajo (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "12/05/2024", "Nombre_Feriado": "Día de la Madre", "Tipo": "Comercial"},
        {"Fecha": "24/05/2024", "Nombre_Feriado": "Batalla de Pichincha", "Tipo": "Nacional"},
        {"Fecha": "16/06/2024", "Nombre_Feriado": "Día del Padre", "Tipo": "Comercial"},
        {"Fecha": "26/07/2024", "Nombre_Feriado": "Fundación de Guayaquil (Traslado)", "Tipo": "Local"},
        {"Fecha": "09/08/2024", "Nombre_Feriado": "Primer Grito de Independencia (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "11/10/2024", "Nombre_Feriado": "Independencia de Guayaquil (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "01/11/2024", "Nombre_Feriado": "Día de los Difuntos (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "04/11/2024", "Nombre_Feriado": "Independencia de Cuenca (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "25/12/2024", "Nombre_Feriado": "Navidad", "Tipo": "Nacional"},

        # 2025
        {"Fecha": "01/01/2025", "Nombre_Feriado": "Año Nuevo", "Tipo": "Nacional"},
        {"Fecha": "03/03/2025", "Nombre_Feriado": "Carnaval", "Tipo": "Nacional"},
        {"Fecha": "04/03/2025", "Nombre_Feriado": "Carnaval", "Tipo": "Nacional"},
        {"Fecha": "18/04/2025", "Nombre_Feriado": "Viernes Santo", "Tipo": "Nacional"},
        {"Fecha": "02/05/2025", "Nombre_Feriado": "Día del Trabajo (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "11/05/2025", "Nombre_Feriado": "Día de la Madre", "Tipo": "Comercial"},
        {"Fecha": "23/05/2025", "Nombre_Feriado": "Batalla de Pichincha (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "15/06/2025", "Nombre_Feriado": "Día del Padre", "Tipo": "Comercial"},
        {"Fecha": "25/07/2025", "Nombre_Feriado": "Fundación de Guayaquil", "Tipo": "Local"},
        {"Fecha": "08/08/2025", "Nombre_Feriado": "Primer Grito de Independencia (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "10/10/2025", "Nombre_Feriado": "Independencia de Guayaquil (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "03/11/2025", "Nombre_Feriado": "Día de los Difuntos", "Tipo": "Nacional"},
        {"Fecha": "04/11/2025", "Nombre_Feriado": "Independencia de Cuenca (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "25/12/2025", "Nombre_Feriado": "Navidad", "Tipo": "Nacional"},

        # 2026
        {"Fecha": "01/01/2026", "Nombre_Feriado": "Año Nuevo", "Tipo": "Nacional"},
        {"Fecha": "02/01/2026", "Nombre_Feriado": "Feriado Año Nuevo (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "16/02/2026", "Nombre_Feriado": "Carnaval", "Tipo": "Nacional"},
        {"Fecha": "17/02/2026", "Nombre_Feriado": "Carnaval", "Tipo": "Nacional"},
        {"Fecha": "03/04/2026", "Nombre_Feriado": "Viernes Santo", "Tipo": "Nacional"},
        {"Fecha": "01/05/2026", "Nombre_Feriado": "Día del Trabajo", "Tipo": "Nacional"},
        {"Fecha": "10/05/2026", "Nombre_Feriado": "Día de la Madre", "Tipo": "Comercial"},
        {"Fecha": "25/05/2026", "Nombre_Feriado": "Batalla de Pichincha (Traslado)", "Tipo": "Nacional"},
        {"Fecha": "21/06/2026", "Nombre_Feriado": "Día del Padre", "Tipo": "Comercial"},
        {"Fecha": "24/07/2026", "Nombre_Feriado": "Fundación de Guayaquil (Traslado)", "Tipo": "Local"},
        {"Fecha": "10/08/2026", "Nombre_Feriado": "Primer Grito de Independencia", "Tipo": "Nacional"},
        {"Fecha": "09/10/2026", "Nombre_Feriado": "Independencia de Guayaquil", "Tipo": "Nacional"},
        {"Fecha": "02/11/2026", "Nombre_Feriado": "Día de los Difuntos", "Tipo": "Nacional"},
        {"Fecha": "03/11/2026", "Nombre_Feriado": "Independencia de Cuenca", "Tipo": "Nacional"},
        {"Fecha": "25/12/2026", "Nombre_Feriado": "Navidad", "Tipo": "Nacional"}
    ]
    df_temp = pd.DataFrame(feriados_data)
    try:
        df_temp.to_excel(path, index=False)
        print("✔ Plantilla de feriados .xlsx creada con éxito.")
    except Exception as e:
        print(f"⚠️ Alerta: no se pudo escribir el archivo Excel de feriados ({str(e)}).")
        csv_path = path.replace(".xlsx", ".csv")
        df_temp.to_csv(csv_path, index=False, encoding='utf-8-sig')
        print(f"✔ Se creó un archivo de respaldo de feriados CSV en: {csv_path}")

def procesar_excel_ventas(file_path, metrica, sucursal, anio):
    """
    Abre un archivo de Excel, procesa todas sus hojas de meses,
    e unifica la información en formato plano (Fecha, Codigo, Producto, Categoria, Métrica, Sucursal).
    """
    print(f"-> Cargando {os.path.basename(file_path)} ({metrica} | {sucursal} | {anio})...")
    workbook = xlrd.open_workbook(file_path)
    
    # Filtrar solo hojas de meses (evitar hojas de totales si existen)
    sheet_names = [s for s in workbook.sheet_names() if s != 'Totalizado']
    
    registros_archivo = []
    
    for sheet_name in sheet_names:
        sheet = workbook.sheet_by_name(sheet_name)
        
        # Buscar fila de cabecera y columnas clave
        header_row_idx = -1
        codigo_idx = -1
        producto_idx = -1
        categoria_idx = -1
        
        # Escanear las primeras 15 filas para hallar la cabecera
        for r in range(min(15, sheet.nrows)):
            row_vals = [str(x).strip() for x in sheet.row_values(r)]
            if 'Codigo' in row_vals and 'Producto' in row_vals:
                header_row_idx = r
                codigo_idx = row_vals.index('Codigo')
                producto_idx = row_vals.index('Producto')
                if 'Categoria' in row_vals:
                    categoria_idx = row_vals.index('Categoria')
                break
                
        if header_row_idx == -1:
            # No se encontró cabecera válida en esta hoja
            continue
            
        header = sheet.row_values(header_row_idx)
        
        # Detectar columnas de fecha (días del mes)
        date_cols = []
        for col_idx, col_val in enumerate(header):
            col_str = str(col_val).strip()
            # Validar si tiene formato de fecha de Excel o dd/mm/yyyy
            if col_idx not in (codigo_idx, producto_idx, categoria_idx) and col_str:
                if '/' in col_str or '-' in col_str or col_str.replace('.', '').isdigit():
                    date_cols.append((col_idx, col_str))
                    
        # Procesar los datos de cada fila
        for r in range(header_row_idx + 1, sheet.nrows):
            row = sheet.row_values(r)
            if len(row) <= max(codigo_idx, producto_idx):
                continue
                
            code = str(row[codigo_idx]).strip()
            prod = str(row[producto_idx]).strip()
            
            # Limpieza de registros inválidos o vacíos
            if not code or code == 'None' or code == 'nan' or not prod or prod == 'None' or prod == 'nan':
                continue
            if 'total' in prod.lower() or 'total' in code.lower():
                continue
            if '.' in code and code.replace('.', '').isdigit():
                # Saltar cuentas contables
                continue
                
            cat_val = ""
            if categoria_idx != -1 and categoria_idx < len(row):
                cat_val = str(row[categoria_idx]).strip()
                
            # Exclusiones de depuración solicitadas por gerencia
            cat_lower = cat_val.lower()
            if 'asado' in cat_lower or 'inactivo' in cat_lower or 'gto' in cat_lower or 'rq' in cat_lower or 'requerimiento' in cat_lower:
                continue
                
            prod_lower = prod.lower()
            if 'moro' in prod_lower or 'vino' in prod_lower or 'menestra' in prod_lower:
                continue
                
            # Limpieza de nombre de producto (quitar '>>')
            prod_limpio = prod.replace('>>', '').strip()
            
            # Determinar Canal (Negocio de Restaurante)
            prod_upper = prod.upper()
            if '>>' in prod:
                canal = 'Domicilio'
            elif 'TX' in prod_upper:
                canal = 'Plataforma'
            else:
                canal = 'Presencial'
            
            # Procesar cada día de venta
            for col_idx, date_str in date_cols:
                val = row[col_idx]
                try:
                    valor_numerico = float(val)
                except (ValueError, TypeError):
                    valor_numerico = 0.0
                    
                if valor_numerico > 0:
                    registros_archivo.append({
                        'Fecha_Str': date_str,
                        'Codigo': code,
                        'Producto': prod,
                        'Producto_Limpio': prod_limpio,
                        'Categoria': cat_val if cat_val else "Otros Platos",
                        'Canal': canal,
                        'Sucursal': sucursal,
                        'Anio': anio,
                        'Valor': valor_numerico
                    })
                    
    df_result = pd.DataFrame(registros_archivo)
    return df_result

def principal():
    print("====================================================")
    print("🚀 INICIANDO CONSOLIDACIÓN MASIVA MULTIANUAL (2022-2026)")
    print("====================================================")
    
    # 1. Gestión Automática de Feriados (Opción A)
    feriados_path = os.path.join(PROJECT_DIR, "feriados.xlsx")
    feriados_csv_path = os.path.join(PROJECT_DIR, "feriados.csv")
    
    if not os.path.exists(feriados_path) and not os.path.exists(feriados_csv_path):
        crear_plantilla_feriados(feriados_path)
        
    df_feriados = pd.DataFrame()
    if os.path.exists(feriados_path):
        try:
            print(f"-> Cargando base de feriados desde {feriados_path}...")
            df_feriados = pd.read_excel(feriados_path)
        except Exception as e:
            print(f"⚠️ Nota: No se pudo leer {feriados_path} con Excel ({str(e)}). Se intentará cargar la versión CSV si existe.")
            
    if len(df_feriados) == 0 and os.path.exists(feriados_csv_path):
        try:
            print(f"-> Cargando base de feriados desde {feriados_csv_path}...")
            df_feriados = pd.read_csv(feriados_csv_path)
        except Exception as e:
            print(f"❌ Error al cargar {feriados_csv_path}: {str(e)}")
            
    if len(df_feriados) > 0:
        # Asegurar formato fecha para el cruzamiento
        df_feriados['Fecha_dt'] = pd.to_datetime(df_feriados['Fecha'], format='%d/%m/%Y', errors='coerce')
        df_feriados = df_feriados.dropna(subset=['Fecha_dt'])
        df_feriados = df_feriados[['Fecha_dt', 'Nombre_Feriado', 'Tipo']].rename(columns={'Tipo': 'Tipo_Feriado'})
        print(f"✔ Base de feriados cargada correctamente con {len(df_feriados)} fechas festivas.")
    else:
        print("⚠️ Advertencia: No se cargaron feriados. Todos los días se clasificarán como 'Regular'.")
        df_feriados = pd.DataFrame(columns=['Fecha_dt', 'Nombre_Feriado', 'Tipo_Feriado'])
        
    # 2. Escaneo de Archivos de Ventas
    if not os.path.exists(INPUT_DIR):
        print(f"❌ ERROR: No se encontró la carpeta de entrada: {INPUT_DIR}")
        print("Por favor, cree la carpeta y mueva allí sus 30 archivos Excel.")
        return
        
    excel_files = glob.glob(os.path.join(INPUT_DIR, "*.xls*"))
    if not excel_files:
        print(f"⚠️ Alerta: No se encontraron archivos de Excel (.xls o .xlsx) en {INPUT_DIR}")
        print(f"Por favor, guarde sus 30 archivos en la carpeta: {INPUT_DIR}")
        return
        
    print(f"Se encontraron {len(excel_files)} archivos para procesar.")
    
    unidades_dfs = []
    usd_dfs = []
    
    for file_path in excel_files:
        filename = os.path.basename(file_path)
        metrica, sucursal, anio = identificar_metadatos(filename)
        
        try:
            df_file = procesar_excel_ventas(file_path, metrica, sucursal, anio)
            if df_file is not None and len(df_file) > 0:
                if metrica == "Unidades":
                    unidades_dfs.append(df_file)
                else:
                    usd_dfs.append(df_file)
        except Exception as e:
            print(f"❌ Error al procesar el archivo {filename}: {str(e)}")
            
    # Concatenar todos los dataframes
    print("\nCombinando y estructurando en tablas consolidadas...")
    
    df_unidades_all = pd.concat(unidades_dfs, ignore_index=True) if unidades_dfs else pd.DataFrame()
    df_usd_all = pd.concat(usd_dfs, ignore_index=True) if usd_dfs else pd.DataFrame()
    
    if len(df_unidades_all) == 0 and len(df_usd_all) == 0:
        print("❌ No se pudieron extraer registros de los archivos Excel.")
        return
        
    # Estandarizar Fechas en Unidades
    if len(df_unidades_all) > 0:
        print(f"Total unidades leídas: {len(df_unidades_all):,}")
        df_unidades_all['Fecha_Str'] = df_unidades_all['Fecha_Str'].astype(str).str.replace('-', '/')
        df_unidades_all['Fecha_dt'] = pd.to_datetime(df_unidades_all['Fecha_Str'], format='%d/%m/%Y', errors='coerce')
        # Agrupar duplicados lógicos para consolidar
        df_unidades_grouped = df_unidades_all.groupby(
            ['Fecha_dt', 'Codigo', 'Producto_Limpio', 'Producto', 'Categoria', 'Canal', 'Sucursal', 'Anio']
        )['Valor'].sum().reset_index().rename(columns={'Valor': 'Unidades'})
    else:
        df_unidades_grouped = pd.DataFrame(columns=['Fecha_dt', 'Codigo', 'Producto_Limpio', 'Producto', 'Categoria', 'Canal', 'Sucursal', 'Anio', 'Unidades'])
        
    # Estandarizar Fechas en USD
    if len(df_usd_all) > 0:
        print(f"Total ventas USD leídas: {len(df_usd_all):,}")
        df_usd_all['Fecha_Str'] = df_usd_all['Fecha_Str'].astype(str).str.replace('-', '/')
        df_usd_all['Fecha_dt'] = pd.to_datetime(df_usd_all['Fecha_Str'], format='%d/%m/%Y', errors='coerce')
        # Agrupar duplicados lógicos para consolidar
        df_usd_grouped = df_usd_all.groupby(
            ['Fecha_dt', 'Codigo', 'Producto_Limpio', 'Producto', 'Categoria', 'Canal', 'Sucursal', 'Anio']
        )['Valor'].sum().reset_index().rename(columns={'Valor': 'Ventas_USD'})
    else:
        df_usd_grouped = pd.DataFrame(columns=['Fecha_dt', 'Codigo', 'Producto_Limpio', 'Producto', 'Categoria', 'Canal', 'Sucursal', 'Anio', 'Ventas_USD'])
        
    # MERGE EXTERNO: Alinear unidades y dólares perfectamente
    print("\nRealizando cruzamiento (Outer Join) de Unidades y Ventas USD...")
    df_final = pd.merge(
        df_unidades_grouped,
        df_usd_grouped,
        on=['Fecha_dt', 'Codigo', 'Producto_Limpio', 'Producto', 'Categoria', 'Canal', 'Sucursal', 'Anio'],
        how='outer'
    ).fillna(0.0)
    
    # Limpiar registros sin fecha válida
    df_final = df_final.dropna(subset=['Fecha_dt'])
    
    # Cruzar con la tabla de feriados de manera inteligente
    print("Cruzando ventas consolidadas con base de feriados...")
    df_final = pd.merge(df_final, df_feriados, on='Fecha_dt', how='left')
    
    # Crear la columna Dia_Especial: si se cruzó con feriado, es 'Feriado', de lo contrario es 'Regular'
    df_final['Dia_Especial'] = df_final['Nombre_Feriado'].apply(
        lambda x: 'Feriado' if pd.notna(x) and str(x).strip() != "" else 'Regular'
    )
    df_final['Nombre_Feriado'] = df_final['Nombre_Feriado'].fillna("Día Regular")
    df_final['Tipo_Feriado'] = df_final['Tipo_Feriado'].fillna("Regular")
    
    # Mapeo de Categorías a SuperCategorías (SuperCat)
    MAP_SUPERCAT = {
        'VT Desayunos S': 'Desayunos',
        'VT Bollos': 'Tipico',
        'VT Desayunos F': 'Desayunos',
        'VT Salchicha': 'Salchicha',
        'VT CP Bebidas': 'Bebidas',
        'VT Otros Productos': 'Otros',
        'VT Encebollado': 'Tipico',
        'VT Fritada': 'Tipico',
        'VT Guatita': 'Tipico',
        'VT Jugos': 'Bebidas',
        'VT Guarniciones': 'Otros',
        'VT Seco Chancho': 'Tipico',
        'VT Seco Ch': 'Tipico',
        'VT Seco P': 'Tipico',
        'VT Serv Domicilio': 'Transporte',
        'VT Yapingacho': 'Tipico',
        'VT Bandera': 'Tipico'
    }
    df_final['SuperCat'] = df_final['Categoria'].map(MAP_SUPERCAT).fillna('Otros')
    
    # Ordenar registros cronológicamente por fecha, sucursal y producto
    df_final = df_final.sort_values(by=['Fecha_dt', 'Sucursal', 'Producto_Limpio'])
    
    # Crear columna con formato de texto para fecha (por si se necesita)
    df_final['Fecha'] = df_final['Fecha_dt'].dt.strftime('%d/%m/%Y')
    
    # Guardar en formato Parquet comprimido con PyArrow
    print(f"\nGuardando dataset definitivo en Parquet: {OUTPUT_PARQUET}")
    df_final.to_parquet(OUTPUT_PARQUET, index=False, compression='snappy')
    
    print("====================================================")
    print("🎉 ¡CONSOLIDACIÓN EXITOSA COMPLETA!")
    print(f"Dataset final consolidado: {len(df_final):,} registros")
    print(f"Tamaño aproximado del archivo en disco: {os.path.getsize(OUTPUT_PARQUET)/(1024*1024):.2f} MB")
    print("====================================================")

if __name__ == "__main__":
    principal()
