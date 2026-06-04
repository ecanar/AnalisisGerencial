import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os

# Configuración de página de Streamlit
st.set_page_config(
    page_title="Análisis Gerencial de Ventas - 2023",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilo CSS personalizado para mejorar el diseño
st.markdown("""
    <style>
    .main {
        background-color: #0b0f19;
    }
    .metric-card {
        background-color: #151c28;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 4px 10px rgba(0,0,0,0.3);
        border-left: 5px solid #1f77b4;
        margin-bottom: 20px;
    }
    .metric-title {
        font-size: 14px;
        color: #94a3b8;
        font-weight: bold;
        text-transform: uppercase;
    }
    .metric-value {
        font-size: 28px;
        color: #f8fafc;
        font-weight: bold;
        margin-top: 5px;
    }
    /* Ocultar por completo la barra superior de Streamlit para evitar que cubra el calendario y ganar espacio */
    header[data-testid="stHeader"], [data-testid="stHeader"] {
        display: none !important;
        height: 0px !important;
        visibility: hidden !important;
    }
    /* Asegurar que el contenedor del calendario y cualquier popover floten en la capa superior absoluta */
    div[data-baseweb="popover"], 
    div[role="dialog"],
    .stDatePicker {
        z-index: 999999999 !important;
    }
    /* Evitar que la barra lateral recorte los elementos flotantes como calendarios o desplegables */
    [data-testid="stSidebar"], 
    [data-testid="stSidebarUserContent"], 
    .st-emotion-cache-1cypcdb, 
    .st-emotion-cache-16txtl3 {
        overflow: visible !important;
    }
    </style>
""", unsafe_allow_html=True)

# Ruta del archivo Parquet generado
parquet_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Ventas_Consolidadas_2022_2026.parquet')

@st.cache_data
def load_data(file_mtime):
    if not os.path.exists(parquet_path):
        st.error(f"No se encontró el archivo Parquet en {parquet_path}. Por favor, ejecute el script de consolidación 'consolidar.py' primero.")
        return None
    
    df = pd.read_parquet(parquet_path)
    
    # Agregar variables de tiempo en español
    spanish_months = {
        1: '01 - Enero', 2: '02 - Febrero', 3: '03 - Marzo', 4: '04 - Abril',
        5: '05 - Mayo', 6: '06 - Junio', 7: '07 - Julio', 8: '08 - Agosto',
        9: '09 - Septiembre', 10: '10 - Octubre', 11: '11 - Noviembre', 12: '12 - Diciembre'
    }
    spanish_weekdays = {
        0: '1 - Lunes', 1: '2 - Martes', 2: '3 - Miércoles', 3: '4 - Jueves',
        4: '5 - Viernes', 5: '6 - Sábado', 6: '7 - Domingo'
    }
    
    df['Mes'] = df['Fecha_dt'].dt.month.map(spanish_months)
    df['Dia_Semana'] = df['Fecha_dt'].dt.dayofweek.map(spanish_weekdays)
    df['Semana'] = df['Fecha_dt'].dt.isocalendar().week
    
    return df

parquet_mtime = os.path.getmtime(parquet_path) if os.path.exists(parquet_path) else 0
df = load_data(parquet_mtime)

if df is not None:
    # --- BARRA LATERAL (FILTROS) ---
    st.sidebar.image("https://cdn-icons-png.flaticon.com/512/3405/3405756.png", width=80)
    st.sidebar.title("Filtros Gerenciales")
    st.sidebar.markdown("Use estos filtros para ajustar las vistas del dashboard en tiempo real.")
    st.sidebar.markdown("---")
    
    # 1. Selección de Métrica de Análisis (USD vs Unidades)
    metrica_seleccionada = st.sidebar.radio(
        "Métrica de Análisis",
        ["Unidades", "Ventas_USD"],
        format_func=lambda x: "Operacional (Unidades)" if x == "Unidades" else "Financiero ($ USD)",
        index=1,  # Predeterminado: Financiero ($ USD)
        help="Permite conmutar todo el dashboard entre volumen físico y facturación en USD"
    )
    
    # Ajuste dinámico para compatibilidad de variables
    df['Unidades_Original'] = df['Unidades']
    df['Unidades'] = df[metrica_seleccionada]
    
    # 2. Selección de Sucursal (Multiselección)
    all_sucursales = sorted(df['Sucursal'].unique().tolist())
    default_suc = [s for s in all_sucursales if s == "S7"]
    selected_sucursales = st.sidebar.multiselect(
        "Sucursales",
        options=all_sucursales,
        default=default_suc if default_suc else all_sucursales,  # Predeterminado: S7
        help="Consolida múltiples sucursales o analiza una de forma exclusiva"
    )
    
    # 3. Filtro de SuperCategoría (Nuevo Agrupador Gerencial)
    all_super_categories = sorted(df['SuperCat'].dropna().unique().tolist())
    default_super = [s for s in all_super_categories if "salchicha" in s.lower()]
    selected_super_categories = st.sidebar.multiselect(
        "SuperCategorías",
        options=all_super_categories,
        default=default_super if default_super else all_super_categories,
        help="Agrupador gerencial de categorías de primer nivel"
    )
    
    # Filtrar las subcategorías según las SuperCategorías seleccionadas de forma dinámica
    df_super_filtered = df[df['SuperCat'].isin(selected_super_categories)] if selected_super_categories else df
    all_categories = sorted(df_super_filtered['Categoria'].dropna().unique().tolist())
    default_cat = [c for c in all_categories if "salchicha" in c.lower()]
    
    selected_categories = st.sidebar.multiselect(
        "Categorías de Menú",
        options=all_categories,
        default=default_cat if default_cat else all_categories,
        help="Categorías de menú específicas dentro de las SuperCategorías seleccionadas"
    )
    
    # 4. Filtro de Canal (Movido arriba)
    all_canals = sorted(df['Canal'].unique().tolist())
    default_can = [c for c in all_canals if "presencial" in c.lower()]
    selected_canals = st.sidebar.multiselect(
        "Canal de Venta",
        options=all_canals,
        default=default_can if default_can else all_canals  # Predeterminado: Presencial
    )
    
    st.sidebar.markdown("<br>", unsafe_allow_html=True)
    
    # 5. Selección de Año (Filtro por año entero)
    all_years = sorted(df['Anio'].dropna().unique().astype(int).tolist())
    default_yr = [y for y in all_years if y == 2026]
    selected_years = st.sidebar.multiselect(
        "Años de Análisis",
        options=all_years,
        default=default_yr if default_yr else [all_years[-1]] if all_years else [],  # Predeterminado: 2026 (último año)
        help="Selecciona uno o varios años para el reporte"
    )
    
    # 6. Filtro de Rango de Fechas
    min_date = df['Fecha_dt'].min().to_pydatetime()
    max_date = df['Fecha_dt'].max().to_pydatetime()
    date_range = st.sidebar.date_input(
        "Rango de Fecha",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )
    
    # Aplicar filtros al DataFrame
    filtered_df = df.copy()
    
    if selected_sucursales:
        filtered_df = filtered_df[filtered_df['Sucursal'].isin(selected_sucursales)]
        
    if selected_years:
        filtered_df = filtered_df[filtered_df['Anio'].isin(selected_years)]
        
    if len(date_range) == 2:
        start_date, end_date = date_range
        filtered_df = filtered_df[
            (filtered_df['Fecha_dt'] >= pd.to_datetime(start_date)) & 
            (filtered_df['Fecha_dt'] <= pd.to_datetime(end_date))
        ]
    
    if selected_categories:
        filtered_df = filtered_df[filtered_df['Categoria'].isin(selected_categories)]
        
    if selected_canals:
        filtered_df = filtered_df[filtered_df['Canal'].isin(selected_canals)]

    # Helper para dar formato a las etiquetas sobre las barras (Operacional vs Financiero)
    def aplicar_formato_barras(fig, es_horizontal=False, formato_decimal='.0f'):
        if metrica_seleccionada == "Ventas_USD":
            if es_horizontal:
                fig.update_traces(texttemplate=f'$%{{x:,{formato_decimal}}}', textposition='outside', cliponaxis=False)
            else:
                fig.update_traces(texttemplate=f'$%{{y:,{formato_decimal}}}', textposition='outside', cliponaxis=False)
        else:
            if es_horizontal:
                fig.update_traces(texttemplate=f'%{{x:,{formato_decimal}}}', textposition='inside')
            else:
                fig.update_traces(texttemplate=f'%{{y:,{formato_decimal}}}', textposition='inside')

    # --- TÍTULO PRINCIPAL ---
    st.title("📊 Control y Análisis Gerencial de Ventas")
    
    # Determinar rango de años seleccionados para el título
    if len(filtered_df) > 0:
        anios_activos = sorted(filtered_df['Anio'].dropna().unique().tolist())
        if len(anios_activos) == 1:
            anios_str = f"Año {anios_activos[0]}"
        elif len(anios_activos) > 1:
            anios_str = f"Período {anios_activos[0]} - {anios_activos[-1]}"
        else:
            anios_str = "Consolidado"
    else:
        anios_str = "Sin Datos"
        
    st.subheader(f"Planificación de Operaciones, Cocina y Portafolio — {anios_str}")
    st.markdown("---")

    # --- TABS PRINCIPALES ---
    tab1, tab2, tab3, tab4 = st.tabs([
        "📈 Resumen de Demanda", 
        "🗓️ Estacionalidad y Feriados", 
        "🍲 Mix de Menú (Productos)", 
        "🛵 Análisis de Canales"
    ])

    # ==========================================
    # TAB 1: RESUMEN DE DEMANDA
    # ==========================================
    with tab1:
        st.header("Vistazo General del Negocio")
        
        # Tarjetas de KPIs principales
        kpi1, kpi2, kpi3, kpi4 = st.columns(4)
        
        total_unidades = filtered_df['Unidades'].sum()
        num_productos = filtered_df['Producto_Limpio'].nunique()
        
        # Calcular porcentaje de ventas No Presenciales (Domicilio + Plataforma)
        no_presencial_df = filtered_df[filtered_df['Canal'].isin(['Domicilio', 'Plataforma'])]
        pct_no_presencial = (no_presencial_df['Unidades'].sum() / total_unidades * 100) if total_unidades > 0 else 0
        
        # Calcular volumen de Feriados
        feriado_df = filtered_df[filtered_df['Dia_Especial'] == 'Feriado']
        pct_feriados = (feriado_df['Unidades'].sum() / total_unidades * 100) if total_unidades > 0 else 0
        
        # Formatear el KPI principal de ventas dinámicamente según la métrica
        if metrica_seleccionada == "Ventas_USD":
            kpi_titulo = "Ventas Totales"
            kpi_valor = f"${total_unidades:,.2f}"
        else:
            kpi_titulo = "Volumen Total Vendido"
            kpi_valor = f"{total_unidades:,.0f} <span style='font-size:16px; font-weight:normal; color:#6c757d;'>uds</span>"
            
        with kpi1:
            st.markdown(f"""
                <div class="metric-card" style="border-left-color: #2CA02C;">
                    <div class="metric-title">{kpi_titulo}</div>
                    <div class="metric-value">{kpi_valor}</div>
                </div>
            """, unsafe_allow_html=True)
            
        with kpi2:
            st.markdown(f"""
                <div class="metric-card" style="border-left-color: #FF7F0E;">
                    <div class="metric-title">Productos Activos</div>
                    <div class="metric-value">{num_productos} <span style="font-size:16px; font-weight:normal; color:#6c757d;">platos</span></div>
                </div>
            """, unsafe_allow_html=True)
            
        with kpi3:
            st.markdown(f"""
                <div class="metric-card" style="border-left-color: #1F77B4;">
                    <div class="metric-title">Venta No Presencial</div>
                    <div class="metric-value">{pct_no_presencial:.1f}%</div>
                </div>
            """, unsafe_allow_html=True)
            
        with kpi4:
            st.markdown(f"""
                <div class="metric-card" style="border-left-color: #D62728;">
                    <div class="metric-title">Volumen en Feriados</div>
                    <div class="metric-value">{pct_feriados:.1f}%</div>
                </div>
            """, unsafe_allow_html=True)
            
        chart_title = "Evolución Mensual de Facturación ($ USD)" if metrica_seleccionada == "Ventas_USD" else "Tendencia Mensual de Ventas Físicas"
        st.markdown(f"### {chart_title}")
        
        # Agrupar ventas mensuales
        monthly_sales = filtered_df.groupby('Mes')['Unidades'].sum().reset_index()
        
        metric_label = "Monto ($)" if metrica_seleccionada == "Ventas_USD" else "Unidades"
        yaxis_title_str = "Ventas ($ USD)" if metrica_seleccionada == "Ventas_USD" else "Unidades de Platos/Bebidas"
        
        fig_monthly = px.bar(
            monthly_sales, 
            x='Mes', 
            y='Unidades',
            labels={'Unidades': metric_label, 'Mes': 'Mes del Año'},
            color='Unidades',
            color_continuous_scale=['#FFF176', '#FF7F0E', '#FF3D00'],
            text_auto=True
        )
        aplicar_formato_barras(fig_monthly)
        fig_monthly.update_layout(
            plot_bgcolor='#151c28',
            paper_bgcolor='#151c28',
            xaxis_title="",
            yaxis_title=yaxis_title_str,
            showlegend=False,
            height=400,
            font=dict(color='#f8fafc')
        )
        fig_monthly.update_yaxes(showgrid=True, gridcolor='rgba(255, 255, 255, 0.08)')
        st.plotly_chart(fig_monthly, use_container_width=True)
        
        # Gráfico de distribución por categoría
        col_left, col_right = st.columns(2)
        
        with col_left:
            st.markdown("### Participación por Categoría del Menú")
            category_sales = filtered_df.groupby('Categoria')['Unidades'].sum().reset_index()
            category_sales = category_sales.sort_values(by='Unidades', ascending=False)
            
            fig_category = px.pie(
                category_sales, 
                values='Unidades', 
                names='Categoria',
                hole=0.4,
                color_discrete_sequence=px.colors.qualitative.Pastel
            )
            fig_category.update_layout(
                paper_bgcolor='#151c28',
                plot_bgcolor='#151c28',
                font=dict(color='#f8fafc'),
                height=350, 
                margin=dict(l=20, r=20, t=20, b=20)
            )
            st.plotly_chart(fig_category, use_container_width=True)
            
        with col_right:
            st.markdown("### Resumen Operativo")
            st.write(
                "Este dashboard gerencial permite entender las dinámicas de consumo del negocio. "
                "Al centrar el análisis exclusivamente en el **volumen físico**, se eliminan sesgos de inflación de precios, "
                "permitiendo planificar compras exactas de materia prima e ingredientes para cocina."
            )
            st.markdown("""
                * **Sopas/Caldos (Salchicha):** Categoría líder que demanda la mayor preparación en cocina y stock diario de ingredientes base.
                * **Típicos:** Platos de alta complejidad operativa pero de altísimo volumen.
                * **Bebidas/Jugos:** Indispensables para complementar las ventas; su volumen debe coordinarse con el stock de botellas y frutas frescas.
            """)

    # ==========================================
    # TAB 2: ESTACIONALIDAD Y FERIADOS
    # ==========================================
    with tab2:
        st.header("Análisis de Tiempos, Días Pico y Feriados")
        
        col_day, col_holiday = st.columns(2)
        
        with col_day:
            st.markdown("### Comportamiento por Día de la Semana")
            st.markdown("*¿Qué días se requiere más personal en cocina y servicio?*")
            
            # Ventas por día de la semana
            weekday_sales = filtered_df.groupby('Dia_Semana')['Unidades'].sum().reset_index()
            
            fig_weekday = px.bar(
                weekday_sales,
                x='Dia_Semana',
                y='Unidades',
                labels={'Unidades': 'Unidades Vendidas', 'Dia_Semana': 'Día de la Semana'},
                color='Unidades',
                color_continuous_scale=['#FFF176', '#FF7F0E', '#FF3D00'],
                text_auto=True
            )
            aplicar_formato_barras(fig_weekday)
            fig_weekday.update_layout(
                plot_bgcolor='#151c28',
                paper_bgcolor='#151c28',
                showlegend=False,
                xaxis_title="",
                height=350,
                font=dict(color='#f8fafc')
            )
            fig_weekday.update_yaxes(showgrid=True, gridcolor='rgba(255, 255, 255, 0.08)')
            st.plotly_chart(fig_weekday, use_container_width=True)
            
        with col_holiday:
            st.markdown("### Impacto de Feriados en Ecuador")
            st.markdown("*¿Cómo influyen los días festivos nacionales en la demanda?*")
            
            # Comparación promedio diario: Feriado vs Regular
            # Primero calculemos las unidades por fecha
            daily_totals = filtered_df.groupby(['Fecha', 'Dia_Especial'])['Unidades'].sum().reset_index()
            # Promedio de ventas diarias por tipo de día
            holiday_comparison = daily_totals.groupby('Dia_Especial')['Unidades'].mean().reset_index()
            
            fig_holiday = px.bar(
                holiday_comparison,
                x='Dia_Especial',
                y='Unidades',
                labels={'Unidades': 'Promedio Diario Vendido', 'Dia_Especial': 'Tipo de Día'},
                color='Dia_Especial',
                color_discrete_map={'Feriado': '#FF3D00', 'Regular': '#00E5FF'},
                text_auto=True
            )
            aplicar_formato_barras(fig_holiday, formato_decimal='.1f')
            fig_holiday.update_layout(
                plot_bgcolor='#151c28',
                paper_bgcolor='#151c28',
                showlegend=False,
                xaxis_title="",
                height=350,
                font=dict(color='#f8fafc')
            )
            fig_holiday.update_yaxes(showgrid=True, gridcolor='rgba(255, 255, 255, 0.08)')
            st.plotly_chart(fig_holiday, use_container_width=True)
            
        st.markdown("### Ventas a lo Largo del Año (Semana a Semana)")
        weekly_sales = filtered_df.groupby('Semana')['Unidades'].sum().reset_index()
        fig_weekly_trend = px.line(
            weekly_sales,
            x='Semana',
            y='Unidades',
            labels={'Unidades': 'Total Unidades Semanales', 'Semana': 'Semana del Año'},
            markers=True
        )
        fig_weekly_trend.update_traces(line_color='#FF7F0E', line_width=3)
        fig_weekly_trend.update_layout(
            plot_bgcolor='#151c28',
            paper_bgcolor='#151c28',
            height=300,
            font=dict(color='#f8fafc')
        )
        fig_weekly_trend.update_xaxes(showgrid=True, gridcolor='rgba(255, 255, 255, 0.08)')
        fig_weekly_trend.update_yaxes(showgrid=True, gridcolor='rgba(255, 255, 255, 0.08)')
        st.plotly_chart(fig_weekly_trend, use_container_width=True)

    # ==========================================
    # TAB 3: MIX DE MENÚ (PRODUCTOS)
    # ==========================================
    with tab3:
        st.header("Análisis de Portafolio de Productos")
        
        col_top, col_bottom = st.columns(2)
        
        with col_top:
            st.markdown("### Top 15 Productos Más Vendidos")
            product_sales = filtered_df.groupby('Producto_Limpio')['Unidades'].sum().reset_index()
            product_sales = product_sales.sort_values(by='Unidades', ascending=True).tail(15)
            
            fig_top = px.bar(
                product_sales,
                y='Producto_Limpio',
                x='Unidades',
                orientation='h',
                labels={'Unidades': 'Unidades Vendidas', 'Producto_Limpio': 'Producto'},
                color='Unidades',
                color_continuous_scale=['#00E5FF', '#2979FF'],
                text_auto=True
            )
            aplicar_formato_barras(fig_top, es_horizontal=True)
            fig_top.update_layout(
                plot_bgcolor='#151c28',
                paper_bgcolor='#151c28',
                showlegend=False,
                yaxis_title="",
                height=450,
                font=dict(color='#f8fafc')
            )
            fig_top.update_xaxes(showgrid=True, gridcolor='rgba(255, 255, 255, 0.08)')
            st.plotly_chart(fig_top, use_container_width=True)
            
        with col_bottom:
            st.markdown("### Análisis de Rotación / Productos Menos Vendidos")
            st.markdown("*Platos críticos con baja rotación. Útil para optimizar y reducir el menú.*")
            
            bottom_sales = filtered_df.groupby(['Producto_Limpio', 'Categoria'])['Unidades'].sum().reset_index()
            bottom_sales = bottom_sales.sort_values(by='Unidades', ascending=True).head(15)
            
            st.dataframe(
                bottom_sales.rename(columns={
                    'Producto_Limpio': 'Nombre del Plato',
                    'Categoria': 'Categoría',
                    'Unidades': 'Total Unidades Vendidas (Año)'
                }),
                hide_index=True,
                use_container_width=True,
                height=380
            )
            
        # Explorador detallado por categoría
        st.markdown("---")
        st.markdown("### Explorador Detallado de Productos por Categoría")
        cat_selected = st.selectbox("Seleccione una Categoría para ver sus productos:", options=['Todas'] + all_categories)
        
        explorer_df = filtered_df.copy()
        if cat_selected != 'Todas':
            explorer_df = explorer_df[explorer_df['Categoria'] == cat_selected]
            
        explorer_table = explorer_df.groupby(['Producto_Limpio', 'Codigo', 'Canal'])['Unidades'].sum().reset_index()
        explorer_table = explorer_table.sort_values(by='Unidades', ascending=False)
        
        st.dataframe(
            explorer_table.rename(columns={
                'Producto_Limpio': 'Producto',
                'Codigo': 'Código del Ítem',
                'Canal': 'Canal de Venta',
                'Unidades': 'Unidades Totales'
            }),
            hide_index=True,
            use_container_width=True
        )

    # ==========================================
    # TAB 4: ANÁLISIS DE CANALES
    # ==========================================
    with tab4:
        st.header("Análisis de Canales de Venta")
        
        col_c1, col_c2 = st.columns(2)
        
        with col_c1:
            st.markdown("### Participación de Canales en Volumen Físico")
            channel_totals = filtered_df.groupby('Canal')['Unidades'].sum().reset_index()
            
            fig_chan_pie = px.pie(
                channel_totals,
                values='Unidades',
                names='Canal',
                color='Canal',
                color_discrete_map={'Presencial': '#2979FF', 'Domicilio': '#FF9100', 'Plataforma': '#00E676'},
                hole=0.4
            )
            fig_chan_pie.update_layout(height=350)
            st.plotly_chart(fig_chan_pie, use_container_width=True)
            
        with col_c2:
            st.markdown("### Dinámica Mensual por Canal")
            st.markdown("*¿Cómo varía el comportamiento de ventas presenciales, a domicilio y de plataformas a lo largo del año?*")
            
            channel_monthly = filtered_df.groupby(['Mes', 'Canal'])['Unidades'].sum().reset_index()
            
            fig_chan_bar = px.bar(
                channel_monthly,
                x='Mes',
                y='Unidades',
                color='Canal',
                barmode='group',
                labels={'Unidades': 'Unidades Vendidas', 'Mes': 'Mes'},
                color_discrete_map={'Presencial': '#2979FF', 'Domicilio': '#FF9100', 'Plataforma': '#00E676'},
                text_auto=True
            )
            aplicar_formato_barras(fig_chan_bar)
            fig_chan_bar.update_layout(
                plot_bgcolor='#151c28',
                paper_bgcolor='#151c28',
                xaxis_title="",
                height=350,
                font=dict(color='#f8fafc')
            )
            fig_chan_bar.update_yaxes(showgrid=True, gridcolor='rgba(255, 255, 255, 0.08)')
            st.plotly_chart(fig_chan_bar, use_container_width=True)
            
        st.markdown("### Top 10 Platos más pedidos No Presenciales (Domicilio / Plataformas)")
        non_presencial_only = filtered_df[filtered_df['Canal'].isin(['Domicilio', 'Plataforma'])]
        top_delivery = non_presencial_only.groupby('Producto_Limpio')['Unidades'].sum().reset_index()
        top_delivery = top_delivery.sort_values(by='Unidades', ascending=False).head(10)
        
        fig_top_delivery = px.bar(
            top_delivery,
            x='Unidades',
            y='Producto_Limpio',
            orientation='h',
            color='Unidades',
            color_continuous_scale=['#B9F6CA', '#00C853'],
            text_auto=True,
            labels={'Producto_Limpio': 'Plato / Ítem', 'Unidades': 'Unidades No Presenciales'}
        )
        aplicar_formato_barras(fig_top_delivery, es_horizontal=True)
        fig_top_delivery.update_layout(
            plot_bgcolor='#151c28',
            paper_bgcolor='#151c28',
            showlegend=False,
            yaxis_title="",
            height=300,
            font=dict(color='#f8fafc')
        )
        fig_top_delivery.update_xaxes(showgrid=True, gridcolor='rgba(255, 255, 255, 0.08)')
        st.plotly_chart(fig_top_delivery, use_container_width=True)
