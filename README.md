# RD Urban & Real Estate Intelligence

Pregunta guía: **¿dónde está creciendo la construcción en República Dominicana y qué riesgos tienen esas zonas?**

Fase actual: **dashboard de construcción** con las licencias emitidas por el MIVHED (2022-2026), hecho con Streamlit.

## Estructura

```
app.py           dashboard de Streamlit
data/raw/        archivo original del Portal de Datos Abiertos (NO se edita)
data/processed/  datos limpios (los que lee la app)
data/external/   límites ONE/IDE-RD, capas de inundación, GHSL, OSM (fases siguientes)
output/          Excel de resumen, mapas, figuras
src/             config.py y load_clean.py (limpieza)
qgis/            proyectos .qgz / .aprx
notebooks/       exploración
```

## Publicar la app (GitHub + Streamlit Community Cloud)

1. Crea un repositorio en GitHub y sube todo el contenido de esta carpeta
   (debe incluir `data/processed/licencias_clean.csv`, que la app necesita).
2. Entra a https://share.streamlit.io, inicia sesión con GitHub y elige **Create app**.
3. Selecciona el repositorio, la rama `main` y el archivo principal `app.py`.
4. Despliega. Streamlit instala lo que dice `requirements.txt`.

## Mapa por provincia

La pestaña **Mapa** usa `data/processed/provincias_rd.geojson`, una versión liviana
(≈190 KB) de la capa de provincias. Para regenerarla desde el shapefile original:

```bash
pip install geopandas shapely pyogrio
python src/prepare_geo.py --shp ruta/Provincias.shp
```

El script repara geometrías inválidas, calcula el área en km² (UTM 19N), simplifica los bordes
(200 m) y alinea los nombres con los del MIVHED (por ejemplo "Baoruco" → "Bahoruco").
El shapefile original no se sube a GitHub (pesa ≈9 MB y no hace falta para la app).

## Actualizar los datos

1. Descarga el CSV nuevo de "Licencias emitidas" en
   https://datos.gob.do/dataset/licencias-emitidas y colócalo en `data/raw/`.
2. Ejecuta `python src/load_clean.py` (en Colab o local).
3. Sube a GitHub el nuevo `data/processed/licencias_clean.csv`; la app se actualiza sola.

Si el script dice que faltan columnas, edita `COLUMN_ALIASES` en `src/config.py`.

## Qué hace la limpieza

- Lee fechas ISO (`2022-01-12`) sin invertir día y mes.
- Unifica tipologías escritas de varias formas y las agrupa en `tipologia_grupo`.
- Marca (sin borrar): licencias sin m² ni inversión, números de licencia repetidos,
  posibles dobles registros (mismo número y mismos m²) y megaproyectos (≥ 300,000 m²).

## Advertencias metodológicas

- `INVERSIÓN TOTAL` del archivo oficial es **m² × una tarifa fija** (57,200 o 61,600 RD$/m²).
  No es inversión declarada ni precio de mercado; la app no la usa como indicador.
- Las licencias son permisos emitidos, no obras terminadas ni ventas.
- El nuevo Código de Construcción rige desde el 10 de abril de 2026; puede afectar la comparabilidad.
- Mostrar los resultados al nivel geográfico que soportan los datos.

## Hoja de ruta

1. Dashboard de construcción (Streamlit) ✔
2. Capa geográfica: mapa por provincia ✔ · mapa por municipio (pendiente: capa de municipios)
3. Riesgo de inundación: intersección con capas oficiales de amenaza
4. Índice de oportunidad con pesos ajustables (población, construcción, accesibilidad, servicios, riesgo)

## Ejecutar en local (opcional)

```bash
pip install -r requirements.txt
streamlit run app.py
```
