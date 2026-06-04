import pandas as pd
import os

# Directorio del proyecto actual
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
parquet_path = os.path.join(PROJECT_DIR, "Ventas_Consolidadas_2022_2026.parquet")

def exportar_por_anio():
    print("====================================================")
    print("📊 EXPORTADOR DE BASE DE DATOS A EXCEL POR AÑO")
    print("====================================================")
    
    if not os.path.exists(parquet_path):
        print(f"❌ ERROR: No se encontró el archivo Parquet consolidado en: {parquet_path}")
        print("Por favor, ejecuta primero consolidar.py para generar la base.")
        return
        
    print("-> Cargando base de datos consolidada...")
    df = pd.read_parquet(parquet_path)
    
    # Encontrar años únicos
    anios = sorted(df['Anio'].dropna().unique().tolist())
    print(f"Se encontraron datos para los años: {[int(a) for a in anios]}")
    
    # Crear un subdirectorio "Excel por Año" para mantener todo ordenado
    output_dir = os.path.join(PROJECT_DIR, "Excel_Por_Anio")
    os.makedirs(output_dir, exist_ok=True)
    
    for anio in anios:
        anio_int = int(anio)
        print(f"\nProcesando año {anio_int}...")
        
        # Filtrar registros del año actual
        df_year = df[df['Anio'] == anio].copy()
        
        # Dar formato final y ordenar columnas para que el Excel sea súper gerencial
        columnas_ordenadas = [
            'Fecha', 'Sucursal', 'Codigo', 'Producto_Limpio', 'SuperCat', 'Categoria', 
            'Canal', 'Unidades', 'Ventas_USD', 'Nombre_Feriado', 'Dia_Especial'
        ]
        
        # Ordenar cronológicamente por la fecha real datetime64 y por sucursal
        df_year_sorted = df_year.sort_values(by=['Fecha_dt', 'Sucursal'])
        
        # Validar columnas presentes
        columnas_presentes = [c for c in columnas_ordenadas if c in df_year_sorted.columns]
        df_year_export = df_year_sorted[columnas_presentes].copy()
        
        output_file = os.path.join(output_dir, f"Ventas_Consolidadas_{anio_int}.xlsx")
        
        print(f"-> Escribiendo {len(df_year_export):,} registros en {os.path.basename(output_file)}...")
        
        # Escribir con formato nativo de Excel
        df_year_export.to_excel(output_file, index=False)
        print(f"✔ ¡Archivo guardado con éxito!")
        
    print("\n====================================================")
    print(f"🎉 ¡PROCESO COMPLETADO!")
    print(f"Todos los archivos de Excel fueron guardados en:")
    print(f"📁 {output_dir}")
    print("====================================================")

if __name__ == "__main__":
    exportar_por_anio()
