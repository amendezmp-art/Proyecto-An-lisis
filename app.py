import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from scipy.stats import ttest_ind

st.set_page_config(page_title="Global Power Plant Database", layout="wide")
st.title('Análisis de la generación de energía en las plantas eléctricas del mundo')

ARCHIVO_DATOS = "global_power_plant_database.csv"

df = pd.read_csv('C:/Users/Alexa/Documents/UNIVERSIDAD/PROGRAMACIÓN ANALISIS DE DATOS/TAREA 3/global_power_plant_database.csv')

# 1. SIDEBAR: FILTROS

# Sidebar - Filtros
st.sidebar.header("Filtros")

combustibles = sorted(df["fuel1"].dropna().astype(str).unique().tolist())
combustibles_elegidos = st.sidebar.multiselect(
    "Fuente de energía (fuel1)",
    options=combustibles,
    default=combustibles,
)

capacidad_valida = df["capacity_mw"].dropna()
if capacidad_valida.empty:
    st.error("La columna capacity_mw no contiene valores numéricos.")
    st.stop()

min_cap = float(capacidad_valida.min())
max_cap = float(capacidad_valida.max())

if min_cap == max_cap:
    rango_capacidad = (min_cap, max_cap)
    st.sidebar.info(f"Capacidad disponible: {min_cap:.2f} MW")
else:
    rango_capacidad = st.sidebar.slider(
        "Capacidad instalada (MW)",
        min_value=min_cap,
        max_value=max_cap,
        value=(min_cap, max_cap),
        help="Ajusta el rango para filtrar las centrales por capacidad."
    )

st.sidebar.caption("Los indicadores y gráficos se actualizan con estos filtros.")


# 2. APLICAR FILTROS

df_filtrado = df[
    df["fuel1"].astype(str).isin(combustibles_elegidos)
    & df["capacity_mw"].between(rango_capacidad[0], rango_capacidad[1])
].copy()

st.info(f"Registros incluidos con los filtros actuales: **{len(df_filtrado):,}**")


# 3. EXPLORACIÓN DE DATOS

st.header("1. Exploración de datos")

if df_filtrado.empty:
    st.warning("No hay registros que coincidan con los filtros seleccionados.")
else:
    media = df_filtrado["capacity_mw"].mean()
    desviacion = df_filtrado["capacity_mw"].std()
    cantidad = len(df_filtrado)

    m1, m2, m3 = st.columns(3)
    m1.metric(
        "Capacidad media (MW)",
        f"{media:,.2f}" if pd.notna(media) else "No disponible"
    )
    m2.metric(
        "Desviación estándar (MW)",
        f"{desviacion:,.2f}" if pd.notna(desviacion) else "No disponible"
    )
    m3.metric("Cantidad de registros", f"{cantidad:,}")

    st.subheader("Tabla de datos filtrados")
    columnas_tabla = [
        c for c in [
            "country", "name", "fuel1", "capacity_mw",
            "latitude", "longitude", "commissioning_year"
        ] if c in df_filtrado.columns
    ]
    st.dataframe(
        df_filtrado[columnas_tabla],
        use_container_width=True,
        hide_index=True
    )

    with st.expander("Ver estadísticas descriptivas de la capacidad"):
        st.dataframe(
            df_filtrado[["capacity_mw"]].describe().T,
            use_container_width=True
        )


# 4. VISUALIZACIONES: ADAPTACIÓN DE LOS GRÁFICOS DE TAREA 3

st.header("2. Visualizaciones")

if not df_filtrado.empty:
    # Gráfico 1: barras de frecuencias por fuel1 (Tarea 3)
    st.subheader("Gráfico 1. Frecuencia de plantas por fuente de energía")
    frecuencias = (
        df_filtrado["fuel1"].value_counts()
        .rename_axis("Fuente de energía")
        .reset_index(name="Cantidad de plantas")
    )
    fig1 = px.bar(
        frecuencias,
        x="Fuente de energía",
        y="Cantidad de plantas",
        color="Fuente de energía",
        title="Frecuencia de plantas eléctricas por fuente de energía"
    )
    fig1.update_layout(showlegend=False, xaxis_tickangle=-35)
    st.plotly_chart(fig1, use_container_width=True)

    # Gráfico 2: boxplot de capacity_mw (Tarea 3)
    st.subheader("Gráfico 2. Distribución y valores atípicos de la capacidad")
    fig2 = px.box(
        df_filtrado.dropna(subset=["capacity_mw"]),
        y="capacity_mw",
        points="outliers",
        title="Distribución de la capacidad instalada",
        labels={"capacity_mw": "Capacidad instalada (MW)"}
    )
    st.plotly_chart(fig2, use_container_width=True)

    # Gráfico 3: torta de fuel1 (Tarea 3)
    st.subheader("Gráfico 3. Proporción de plantas por fuente de energía")
    st.caption(
        "Nota crítica: el gráfico de torta pierde legibilidad cuando existen "
        "muchas categorías o proporciones parecidas. Para comparar muchas "
        "fuentes de energía, el gráfico de barras suele ser más claro."
    )
    if not frecuencias.empty:
        fig3 = px.pie(
            frecuencias,
            names="Fuente de energía",
            values="Cantidad de plantas",
            title="Distribución porcentual por fuente de energía"
        )
        st.plotly_chart(fig3, use_container_width=True)

else:
    st.info("Selecciona filtros que incluyan registros para visualizar los gráficos.")


# 5. VALIDACIÓN ESTADÍSTICA

st.header("3. Validación estadística")
st.markdown(
    """
    Se aplicó una **prueba t para muestras independientes
    (t de Welch)** para comparar la capacidad instalada (`capacity_mw`)
    entre los dos países con mayor número de registros (`country`).
    """
)

paises_comparacion = df["country"].value_counts().head(3).index.tolist()

if len(paises_comparacion) == 3:
    pais_a, pais_b, pais_c = paises_comparacion
    muestra_a = df_filtrado.loc[
        df_filtrado["country"] == pais_a, "capacity_mw"
    ].dropna()
    muestra_b = df_filtrado.loc[
        df_filtrado["country"] == pais_b, "capacity_mw"
    ].dropna()
    muestra_c = df_filtrado.loc[
        df_filtrado["country"] == pais_c, "capacity_mw"
    ].dropna()

    ca, cb = st.columns(2)
    ca.write(f"**Grupo 1: {pais_a}**")
    ca.write(f"Registros: {len(muestra_a):,}")
    ca.write(
        f"Capacidad media: {muestra_a.mean():,.2f} MW"
        if len(muestra_a) else "Capacidad media: no disponible"
    )
    cb.write(f"**Grupo 2: {pais_b}**")
    cb.write(f"Registros: {len(muestra_b):,}")
    cb.write(
        f"Capacidad media: {muestra_b.mean():,.2f} MW"
        if len(muestra_b) else "Capacidad media: no disponible"
    )
    cb.write(f"**Grupo 3: {pais_c}**")
    cb.write(f"Registros: {len(muestra_c):,}")
    cb.write(
        f"Capacidad media: {muestra_c.mean():,.2f} MW"
        if len(muestra_b) else "Capacidad media: no disponible"
    )

    if len(muestra_a) >= 3 and len(muestra_b) >= 3 and len(muestra_c) >= 3:
        estadistico_t, p_value = ttest_ind(
            muestra_a, muestra_b, equal_var=False, nan_policy="omit"
        )
        r1, r2, r = st.columns(3)
        r1.metric("Estadístico t", f"{estadistico_t:.4f}")
        r2.metric("Valor p", f"{p_value:.6g}")

        st.write("**Hipótesis nula (H0):** no existe diferencia estadísticamente "
                 "significativa entre las capacidades medias de los dos países.")
        st.write("**Hipótesis alternativa (H1):** existe una diferencia "
                 "estadísticamente significativa entre las capacidades medias.")

        if p_value < 0.05:
            st.success(
                "Resultado: se rechaza H0. Con estos datos y filtros, hay "
                "evidencia estadística de una diferencia entre las capacidades "
                "medias de los dos países."
            )
        else:
            st.info(
                "Resultado: no se rechaza H0. Con estos datos y filtros, no hay "
                "evidencia suficiente para afirmar que las capacidades medias "
                "de los dos países sean diferentes."
            )
        st.caption(
            "Nivel de significancia: 0,05. La prueba de Welch no supone que "
            "ambos grupos tengan la misma variabilidad."
        )
    else:
        st.warning(
            "No hay al menos dos observaciones por país después de aplicar "
            "los filtros. Amplía el rango de capacidad o selecciona más fuentes."
        )
else:
    st.warning("No hay dos países disponibles para realizar la comparación.")


# 6. HALLAZGOS EN LENGUAJE CLARO

st.header("4. Hallazgos y conclusiones")

st.markdown(
            f"""
            **¿Qué analicé?** \n
            Se analizan las fuentes de energía descritas en el dataset con el atributo de fuel1 que tienen como dominio las siguientes fuentes generadoras de energía: Biomass, Coal, Cogeneration, Gas, Geothermal, Hydro, Nuclear, Oil, Other, Petcoke, Solar, Storage, Waste, Wave and Tidal y Wind. Y por capacidad de mw que tienen cada planta de energía en los filtros para generar el análisis dinámico, ver estadísticas descriptivas de la capacidad (capacity_mw) que es una variable numérica, realizando la descripción de la cantidad de registros, la media, la desviación estándar, el valor mínimo, lo percentiles del 25%, 50% y 70% y el valor máximo que se ajusta según el filtro aplicado. \n
            **¿Qué encontré?** \n
            El que presenta menor registros es la fuente de energía denominada petcoke (o coque de petróleo) es un subproducto sólido y rico en carbono que se obtiene al refinar petróleos pesados mediante procesos térmicos como la coquización, con solo 8 registro \n

            """
        )
st.image(r"C:\Users\Alexa\Documents\UNIVERSIDAD\PROGRAMACIÓN ANALISIS DE DATOS\TAREA 4\hydro.png", caption="Hidroituango Colombia", width="stretch")
 
st.markdown(
            f"""
            y el que presenta mayores registros en el hydro energía hidráulica con 7033 registros \n
           
            **¿Qué significa?** \n
            La fuente de energía que predomina a nivel mundial es la hidroeléctrica aprovechando los caudales de los ríos para generarla.\n
            **¿Qué se recomendaría?** \n
            Para un mejor futuro todas las fuentes de energía deben ser renovables y amigables con el medio ambiente.
              """
        )

st.image(r"C:\Users\Alexa\Documents\UNIVERSIDAD\PROGRAMACIÓN ANALISIS DE DATOS\TAREA 4\energy.png", caption="Energías amigables con el medio Ambiente", width="stretch")