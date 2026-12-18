"""Dashboard de construcción: licencias MIVHED 2022-2026.

Ejecutar en local:  streamlit run app.py
Datos: data/processed/licencias_clean.csv (generado con src/load_clean.py)
"""
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DATA = Path(__file__).parent / "data" / "processed" / "licencias_clean.csv"
ACCENT = "#1f6f8b"
PALETTE = px.colors.qualitative.Safe

st.set_page_config(
    page_title="RD Urban & Real Estate Intelligence",
    page_icon="🏗️",
    layout="wide",
)


# ---------------------------------------------------------------------- datos
@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA, parse_dates=["fecha_emision"])
    for col in df.filter(like="flag_").columns:
        df[col] = df[col].astype(bool)
    df["anio"] = df["anio"].astype(int)
    # m2 utilizables: las licencias con 0 m2 cuentan como licencia, no como m2.
    df["m2"] = df["metros_cuadrados"].where(~df["flag_sin_datos_financieros"], 0.0)
    df["periodo"] = df["fecha_emision"].dt.to_period("M").dt.to_timestamp()
    for col in ("municipio", "barrio_sector"):
        if col in df.columns:
            df[col] = df[col].fillna("Sin dato")
    return df


@st.cache_data
def load_geojson():
    path = Path(__file__).parent / "data" / "processed" / "provincias_rd.geojson"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def agg(d: pd.DataFrame, by) -> pd.DataFrame:
    g = d.groupby(by, dropna=False).agg(
        licencias=("provincia", "size"),
        m2=("m2", "sum"),
        licencias_con_m2=("m2", lambda s: int((s > 0).sum())),
    )
    return g.reset_index()


def fmt(n: float) -> str:
    return f"{n:,.0f}"


df = load_data()
fecha_max = df["fecha_emision"].max()

# -------------------------------------------------------------------- filtros
st.sidebar.header("Filtros")
a_min, a_max = int(df["anio"].min()), int(df["anio"].max())
anios = st.sidebar.slider("Años", a_min, a_max, (a_min, a_max))
provincias = st.sidebar.multiselect(
    "Provincias (vacío = todas)", sorted(df["provincia"].dropna().unique())
)
grupos = st.sidebar.multiselect(
    "Tipología (vacío = todas)", sorted(df["tipologia_grupo"].dropna().unique())
)
excl_dup = st.sidebar.checkbox(
    "Excluir posibles dobles registros", value=True,
    help="Mismo número de licencia y mismos m². Se conserva la primera aparición.",
)
excl_mega = st.sidebar.checkbox(
    "Excluir megaproyectos (≥ 300,000 m²)", value=False,
    help="Son pocos (5), pero pesan mucho en los totales de m².",
)

f = df[df["anio"].between(*anios)]
if provincias:
    f = f[f["provincia"].isin(provincias)]
if grupos:
    f = f[f["tipologia_grupo"].isin(grupos)]
if excl_dup:
    f = f[~f["flag_posible_duplicado"]]
if excl_mega:
    f = f[~f["flag_megaproyecto"]]

# --------------------------------------------------------------------- título
st.title("🏗️ Construcción en República Dominicana")
st.caption(
    f"Licencias de construcción emitidas por el MIVHED · datos hasta {fecha_max:%d/%m/%Y} "
    f"(el último año es parcial) · fuente: Portal de Datos Abiertos"
)

if f.empty:
    st.warning("No hay datos con estos filtros.")
    st.stop()

# ------------------------------------------------------------------------ KPIs
sin_m2 = int((f["m2"] <= 0).sum())
c1, c2, c3, c4 = st.columns(4)
c1.metric("Licencias", fmt(len(f)))
c2.metric("M² autorizados", fmt(f["m2"].sum()))
c3.metric("Licencias sin m² reportados", f"{sin_m2 / len(f):.1%}", help="Se cuentan como licencia, pero no suman m².")
c4.metric("Megaproyectos (≥ 300,000 m²)", fmt(f["flag_megaproyecto"].sum()))

tab_evo, tab_map, tab_ter, tab_tipo, tab_datos = st.tabs(
    ["📈 Evolución", "🗺️ Mapa", "📊 Ranking", "🏢 Tipologías", "🧾 Datos y calidad"]
)

# ------------------------------------------------------------------ evolución
with tab_evo:
    meses = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
             "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
    mismo_periodo = st.checkbox(
        f"Comparar solo enero–{meses[fecha_max.month - 1]} de cada año (mismo período)",
        value=False,
        help="Evita comparar un año completo con uno parcial.",
    )
    e = f[f["fecha_emision"].dt.month <= fecha_max.month] if mismo_periodo else f

    mensual = agg(e.dropna(subset=["periodo"]), "periodo").sort_values("periodo")
    fig = px.line(mensual, x="periodo", y="licencias", markers=True,
                  labels={"periodo": "", "licencias": "Licencias por mes"},
                  color_discrete_sequence=[ACCENT])
    fig.add_vline(x=pd.Timestamp("2026-04-10"), line_dash="dash", line_color="gray")
    fig.add_annotation(x=pd.Timestamp("2026-04-10"), y=1, yref="paper", text="Nuevo Código de Construcción",
                       showarrow=False, xanchor="left", font=dict(color="gray", size=11))
    st.plotly_chart(fig, width="stretch")

    anual = agg(e, "anio").sort_values("anio")
    left, right = st.columns(2)
    left.plotly_chart(
        px.bar(anual, x="anio", y="licencias", text_auto=",.0f",
               labels={"anio": "", "licencias": "Licencias"}, color_discrete_sequence=[ACCENT]),
        width="stretch",
    )
    right.plotly_chart(
        px.bar(anual, x="anio", y="m2", text_auto=".3s",
               labels={"anio": "", "m2": "M² autorizados"}, color_discrete_sequence=[ACCENT]),
        width="stretch",
    )

# ----------------------------------------------------------------------- mapa
with tab_map:
    geojson = load_geojson()
    if geojson is None:
        st.info("Falta data/processed/provincias_rd.geojson. Genéralo con src/prepare_geo.py.")
    else:
        areas = {ft["properties"]["provincia"]: ft["properties"]["area_km2"]
                 for ft in geojson["features"]}
        opciones = {
            "Licencias": ("licencias", ",.0f"),
            "M² autorizados": ("m2", ",.0f"),
            "M² por km² (intensidad)": ("m2_km2", ",.0f"),
            "Licencias por 1,000 km² (intensidad)": ("lic_1000km2", ",.1f"),
        }
        etiqueta = st.radio("Qué mostrar", list(opciones), horizontal=True)
        col_mapa, fmt_mapa = opciones[etiqueta]

        base = pd.DataFrame({"provincia": list(areas), "area_km2": list(areas.values())})
        m = base.merge(agg(f, "provincia"), on="provincia", how="left")
        m[["licencias", "m2", "licencias_con_m2"]] = m[["licencias", "m2", "licencias_con_m2"]].fillna(0)
        m["m2_km2"] = m["m2"] / m["area_km2"]
        m["lic_1000km2"] = m["licencias"] / m["area_km2"] * 1000

        fig = px.choropleth_map(
            m, geojson=geojson, locations="provincia", featureidkey="properties.provincia",
            color=col_mapa, color_continuous_scale="Blues", opacity=0.8,
            map_style="carto-positron", center={"lat": 18.9, "lon": -70.4}, zoom=6.5,
            hover_name="provincia",
            hover_data={"provincia": False, "licencias": ":,.0f", "m2": ":,.0f",
                        "area_km2": ":,.0f", "m2_km2": ":,.0f", "lic_1000km2": ":,.1f"},
            labels={"licencias": "Licencias", "m2": "M² autorizados", "area_km2": "Área (km²)",
                    "m2_km2": "M² por km²", "lic_1000km2": "Licencias por 1,000 km²"},
        )
        fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=580,
                          coloraxis_colorbar=dict(title=etiqueta.split(" (")[0]))
        st.plotly_chart(fig, width="stretch")
        st.caption(
            "El mapa respeta los filtros del panel izquierdo. Las medidas de intensidad dividen entre el "
            "área de la provincia: favorecen a provincias pequeñas y muy urbanas (p. ej. Distrito Nacional). "
            "Aún no se ajustan por población."
        )

        top = m.sort_values(col_mapa, ascending=False).head(5)[["provincia", col_mapa]]
        st.markdown("**Las 5 primeras con esta medida:** " + " · ".join(
            f"{r.provincia} ({format(r[col_mapa], fmt_mapa)})" for _, r in top.iterrows()
        ))

# ------------------------------------------------------------------ territorio
with tab_ter:
    c_a, c_b, c_c = st.columns(3)
    metrica = c_a.radio("Métrica", ["Licencias", "M² autorizados"], horizontal=True)
    nivel = c_b.radio("Nivel", ["Provincia", "Municipio", "Sector"], horizontal=True)
    top_n = c_c.slider("Mostrar los primeros", 5, 30, 15)

    cols = {"Provincia": ["provincia"],
            "Municipio": ["provincia", "municipio"],
            "Sector": ["provincia", "municipio", "barrio_sector"]}[nivel]
    t = agg(f, cols)
    t["lugar"] = t[cols].astype(str).agg(" · ".join, axis=1) if len(cols) > 1 else t[cols[0]]
    col_metrica = "licencias" if metrica == "Licencias" else "m2"
    t = t.sort_values(col_metrica, ascending=False)
    top = t.head(top_n).sort_values(col_metrica)

    fig = px.bar(top, x=col_metrica, y="lugar", orientation="h", text_auto=",.0f",
                 labels={col_metrica: metrica, "lugar": ""}, color_discrete_sequence=[ACCENT])
    fig.update_layout(height=max(380, 26 * len(top)))
    st.plotly_chart(fig, width="stretch")

    tabla = t.drop(columns="lugar").rename(columns={
        "provincia": "Provincia", "municipio": "Municipio", "barrio_sector": "Sector",
        "licencias": "Licencias", "m2": "M² autorizados", "licencias_con_m2": "Licencias con m²"})
    st.dataframe(tabla, width="stretch", hide_index=True,
                 column_config={"M² autorizados": st.column_config.NumberColumn(format="localized")})
    if nivel == "Sector":
        st.caption("Los nombres de sector vienen del archivo oficial y pueden variar en su escritura.")

# ------------------------------------------------------------------ tipologías
with tab_tipo:
    metrica_t = st.radio("Métrica ", ["Licencias", "M² autorizados"], horizontal=True, key="mt")
    col_t = "licencias" if metrica_t == "Licencias" else "m2"
    grp = agg(f, "tipologia_grupo").sort_values(col_t, ascending=True)
    l2, r2 = st.columns(2)
    l2.plotly_chart(
        px.bar(grp, x=col_t, y="tipologia_grupo", orientation="h", text_auto=",.0f",
               labels={col_t: metrica_t, "tipologia_grupo": ""}, color_discrete_sequence=[ACCENT]),
        width="stretch",
    )
    mix = agg(f, ["anio", "tipologia_grupo"])
    r2.plotly_chart(
        px.bar(mix, x="anio", y=col_t, color="tipologia_grupo", color_discrete_sequence=PALETTE,
               labels={"anio": "", col_t: metrica_t, "tipologia_grupo": "Tipología"}),
        width="stretch",
    )
    det = agg(f, ["tipologia_grupo", "tipo_proyecto"]).sort_values(col_t, ascending=False)
    st.dataframe(
        det.rename(columns={"tipologia_grupo": "Grupo", "tipo_proyecto": "Tipología",
                            "licencias": "Licencias", "m2": "M² autorizados",
                            "licencias_con_m2": "Licencias con m²"}),
        width="stretch", hide_index=True,
    )

# ----------------------------------------------------------------------- datos
with tab_datos:
    st.subheader("Cómo leer estos datos")
    st.markdown(
        """
- **Licencias** cuenta licencias emitidas. **M² autorizados** suma solo las que reportan m² (> 0).
- La columna *inversión total* del archivo oficial equivale a **m² × una tarifa fija**
  (57,200 o 61,600 RD$/m²), por lo que no es una medida independiente de inversión
  y este dashboard no la usa como indicador.
- Las licencias reflejan **permisos emitidos**, no obras terminadas ni ventas.
- El nuevo Código de Construcción entró en vigor el 10 de abril de 2026 y pudo cambiar
  requisitos y tiempos de aprobación (línea punteada en la evolución).
- Los resultados se muestran por provincia, municipio o sector según lo que declara el archivo.
        """
    )
    st.subheader("Calidad de los datos filtrados")
    q1, q2, q3 = st.columns(3)
    q1.metric("Sin m² / inversión", fmt(f["flag_sin_datos_financieros"].sum()))
    q2.metric("Números de licencia repetidos", fmt(f["flag_licencia_repetida"].sum()))
    q3.metric("Posibles dobles registros", fmt(f["flag_posible_duplicado"].sum()))

    st.download_button(
        "⬇️ Descargar datos filtrados (CSV)",
        f.drop(columns=["m2", "periodo"]).to_csv(index=False).encode("utf-8-sig"),
        file_name="licencias_filtradas.csv",
        mime="text/csv",
    )
    st.dataframe(
        f.drop(columns=["m2", "periodo"]).head(500), width="stretch", hide_index=True
    )
    st.caption("Se muestran las primeras 500 filas; la descarga incluye todas las filtradas.")
