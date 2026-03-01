import streamlit as st
import pandas as pd
from datetime import datetime

# -------------------------------
# Cargar CSV con números CD
# -------------------------------
try:
    vs30_data = pd.read_csv("vs30_reducido.csv")
except Exception as e:
    st.error(f"No se pudo cargar CSV: {e}")
    st.stop()

clasificacion_suelo = {
    0: "D", 1: "E", 2: "C", 3: "C",
    4: "D", 5: "D", 6: "A", 7: "C",
    8: "D", 9: "D", 10: "C", 11: "D",
    12: "D", 13: "D"
}

def obtener_suelo(lat, lon):
    vs30_data["dist"] = (vs30_data["lat"] - lat)**2 + (vs30_data["lon"] - lon)**2
    punto = vs30_data.loc[vs30_data["dist"].idxmin()]
    numero_cd = int(punto["valor"])
    return clasificacion_suelo.get(numero_cd, None)

# -------------------------------
# Tablas de puntajes por nivel y tipología
# -------------------------------
tablas = {
    "DES": {
        "Concreto reforzado": {
            "So": 3,
            "Suelo": {"A": 0.3, "B": 0.1, "C": -0.1, "D": -0.3, "E": -0.5},
            "Pisos": {"1-3": 0.2, "+4": -0.3},
            "Smin": 2.0
        },
        "Acero": {
            "So": 2.5,
            "Suelo": {"A": 0.25, "B": 0.1, "C": 0, "D": -0.2, "E": -0.4},
            "Pisos": {"1-3": 0.1, "+4": -0.2},
            "Smin": 1.8
        }
    },
    "DMO": {
        "Concreto reforzado": {
            "So": 2.5,
            "Suelo": {"A": 0.25, "B": 0.1, "C": 0, "D": -0.2, "E": -0.4},
            "Pisos": {"1-3": 0.2, "+4": -0.2},
            "Smin": 1.8
        },
        "Acero": {
            "So": 2,
            "Suelo": {"A": 0.2, "B": 0.1, "C": 0, "D": -0.1, "E": -0.3},
            "Pisos": {"1-3": 0.1, "+4": -0.2},
            "Smin": 1.5
        }
    },
    "DMI": {
        "Concreto reforzado": {
            "So": 2,
            "Suelo": {"A": 0.2, "B": 0.1, "C": 0, "D": -0.1, "E": -0.3},
            "Pisos": {"1-3": 0.1, "+4": -0.2},
            "Smin": 1.5
        },
        "Acero": {
            "So": 1.8,
            "Suelo": {"A": 0.15, "B": 0.1, "C": 0, "D": -0.1, "E": -0.2},
            "Pisos": {"1-3": 0.1, "+4": -0.1},
            "Smin": 1.3
        }
    }
}

# -------------------------------
# Inicializar sesión
# -------------------------------
if "evaluaciones" not in st.session_state:
    st.session_state.evaluaciones = []

if "suelo_detectado" not in st.session_state:
    st.session_state.suelo_detectado = None

# -------------------------------
# App Streamlit
# -------------------------------
st.title("Evaluación Rápida de Vulnerabilidad Sísmica")

# Inputs manuales
col1, col2 = st.columns(2)
with col1:
    lat = st.number_input("Latitud", format="%.6f")
with col2:
    lon = st.number_input("Longitud", format="%.6f")

nivel = st.selectbox("Nivel de disipación", ["DES", "DMO", "DMI"])
tipologia = st.selectbox("Tipología estructural", ["Concreto reforzado", "Acero"])
pisos = st.number_input("Número de pisos", min_value=1, step=1)

# Detectar suelo
if st.button("Detectar tipo de suelo"):
    suelo = obtener_suelo(lat, lon)
    st.session_state.suelo_detectado = suelo
    if suelo:
        st.success(f"Suelo detectado: {suelo}")
    else:
        st.warning("Suelo no disponible")

# Calcular evaluación
if st.button("Calcular Evaluación"):
    if st.session_state.suelo_detectado is None:
        st.error("Primero detecta el tipo de suelo")
    else:
        suelo = st.session_state.suelo_detectado
        datos = tablas[nivel][tipologia]
        So = datos["So"]
        Ms = datos["Suelo"].get(suelo, 0)
        Mp = datos["Pisos"]["1-3"] if pisos <= 3 else datos["Pisos"]["+4"]
        rango = "1-3 pisos" if pisos <= 3 else "4 o más pisos"
        Smin = datos["Smin"]
        Score = So + Ms + Mp
        estado = "No requiere evaluación detallada" if Score >= Smin else "Requiere evaluación detallada"

        st.write(f"**Nivel:** {nivel}")
        st.write(f"**Tipología:** {tipologia}")
        st.write(f"So = {So}")
        st.write(f"Ms (Suelo {suelo}) = {Ms}")
        st.write(f"Mp ({rango}) = {Mp}")
        st.write(f"**Puntaje final:** {round(Score,2)}")
        st.write(f"**Resultado:** {estado}")

        # Guardar evaluación
        st.session_state.evaluaciones.append({
            "Fecha": datetime.now(),
            "Lat": lat,
            "Lon": lon,
            "Suelo": suelo,
            "Nivel": nivel,
            "Tipología": tipologia,
            "Pisos": pisos,
            "Score": Score,
            "Resultado": estado
        })

# Mostrar evaluaciones acumuladas
if st.session_state.evaluaciones:
    st.subheader("Evaluaciones acumuladas")
    df = pd.DataFrame(st.session_state.evaluaciones)
    st.dataframe(df)

    # Exportar a Excel
    if st.button("Exportar a Excel"):
        archivo = "evaluaciones.xlsx"
        df.to_excel(archivo, index=False)
        st.success(f"Se exportaron {len(st.session_state.evaluaciones)} evaluaciones a {archivo}")
        st.download_button("Descargar Excel", archivo, file_name="evaluaciones.xlsx")