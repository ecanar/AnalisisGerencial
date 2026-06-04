# 📊 Progreso del Proyecto: Análisis Gerencial de Ventas (2022-2026)

Este archivo sirve como el **punto de guardado y memoria de contexto (checkpoint)** del proyecto. Al cambiar de computadora, pídele a **Cascade** que lea este archivo para restaurar instantáneamente el contexto mental del desarrollo y evitar desperdiciar tokens de análisis.

---

## 📌 Estado de la Base de Datos Consolidadas
* **Ruta de la Base de Datos:** `/home/will/CascadeProjects/Analisis Gerencial/Ventas_Consolidadas_2022_2026.parquet`
* **Registros Totales Procesados:** **215,320 transacciones** (Totalizado histórico real de tus 3 sucursales unificado).
* **Archivos Origen:** 30 archivos originales de Excel (.xls) leídos y unificados sin pérdida de información.
* **Archivos Exportados por Año:** Guardados en la carpeta `/home/will/CascadeProjects/Analisis Gerencial/Excel_Por_Anio/` ordenados de forma **cronológica lineal perfecta** (de enero a diciembre).

---

## 🛠️ Correcciones Críticas de Negocio Aplicadas (El Checkpoint de Cambios)

### 1. 🗓️ Corrección del Bug de Parseo de Fechas (La Gran Recuperación)
* **Problema anterior:** Al procesar las fechas en formato latino (`dd/mm/aaaa`), Pandas las leía por defecto con formato de EE.UU. (`mm/dd/aaaa`). Esto invertía el día y el mes de los primeros 12 días del mes (ej. el 7 de enero `07/01` pasaba a ser 1 de julio `01/07`) y **descartaba como inválidos todos los días del 13 al 31** (perdiendo más del 60% de tus ventas).
* **Solución aplicada:** En `consolidar.py`, se implementó un reemplazo de guiones por barras y un formato de parseo estricto que elimina cualquier ambigüedad:
  ```python
  df_unidades_all['Fecha_Str'] = df_unidades_all['Fecha_Str'].astype(str).str.replace('-', '/')
  df_unidades_all['Fecha_dt'] = pd.to_datetime(df_unidades_all['Fecha_Str'], format='%d/%m/%Y', errors='coerce')
  ```
* **Impacto:** Resucitamos **más de 130,000 registros** perdidos de tu historia de ventas. El año 2026 ahora está limpio de julio a diciembre (0 registros, lo cual es correcto) y tus meses del 1 al 6 están perfectamente equilibrados.

### 2. 🔀 Clasificación y Limpieza Estricta de Canales (`Canal`)
Implementamos tus reglas exactas de negocio en el script de consolidación:
* **`Domicilio`:** Cualquier plato/producto que contenga el sufijo **`>>`** al final o en cualquier parte del nombre (ej: `"Bandera >>"`). El script detecta el canal, asigna `'Domicilio'` y limpia el nombre del plato a `"Bandera"` para los gráficos.
* **`Plataforma`:** Cualquier producto que contenga las letras **`TX`** (compras por Uber, Rappi, PedidosYa).
* **`Presencial`:** El resto de ítems de salón, incluyendo los cobros de flete y transporte como `"Servicio domicilio"` (que no tienen `>>` ni `TX`).
* **Conteo Real Resultante:**
  - **Presencial:** 144,613 registros.
  - **Domicilio:** 47,196 registros.
  - **Plataforma:** 23,511 registros.

### 3. 🍲 Creación del Agrupador Gerencial (`SuperCat`)
Creamos el campo agrupador **`SuperCat`** para unificar tus 17 categorías de origen en 6 grandes líneas de negocio:
```python
MAP_SUPERCAT = {
    'VT Desayunos S': 'Desayunos', 'VT Desayunos F': 'Desayunos',
    'VT Bollos': 'Tipico', 'VT Encebollado': 'Tipico', 'VT Fritada': 'Tipico', 'VT Guatita': 'Tipico', 
    'VT Seco Chancho': 'Tipico', 'VT Seco Ch': 'Tipico', 'VT Seco P': 'Tipico', 'VT Yapingacho': 'Tipico', 'VT Bandera': 'Tipico',
    'VT Salchicha': 'Salchicha',
    'VT CP Bebidas': 'Bebidas', 'VT Jugos': 'Bebidas',
    'VT Serv Domicilio': 'Transporte',
    'VT Otros Productos': 'Otros', 'VT Guarniciones': 'Otros'
}
```
* **Integrado en Excel:** Ahora es la 5ta columna en tus reportes anuales de Excel para facilitar tablas dinámicas inmediatas.

### 4. 🎨 Rediseño del Dashboard (`app.py`)
* **Reducción de Tabs:** Eliminamos la pestaña redundante de "Top 10" para simplificar la interfaz a **4 pestañas esenciales** (*Demanda, Estacionalidad, Mix de Menú, Canales*).
* **Filtro Jerárquico:** Añadimos un selector de **`SuperCategorías`** en la barra lateral. Al seleccionar una (ej: *Salchicha*), el menú inferior de *Categorías de Menú* se actualiza dinámicamente mostrando solo sus subcategorías (*VT Salchicha*).
* **KPI No Presencial:** Reemplazamos el "porcentaje de delivery" por **`Venta No Presencial`** que agrupa automáticamente `Domicilio` + `Plataforma`.
* **Gráficos de Canales:** Actualizados a 3 colores clave: Azul (Salón), Naranja (Tus motorizados), Verde (Apps de Delivery).

---

## 📅 Próximos Pasos (Pendientes para ti)

1. **Subir cambios a GitHub (Desde la computadora actual):**
   ```bash
   git add .
   git commit -m "feat: Corrección de fechas dd/mm/aaaa, agrupador SuperCat, y canales de venta"
   git push origin main
   ```
2. **Descargar cambios (En la otra computadora):**
   ```bash
   git pull origin main
   ```
3. **Instrucción para Cascade en la otra computadora:**
   *"Lee el archivo progress.md para enterarte de los cambios y el estado del proyecto."*

---
*Última actualización: 3 de Junio, 2026 por Cascade.*
