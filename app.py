import streamlit as st
import pandas as pd
import requests
import csv
import io
import time
from bs4 import BeautifulSoup

# ── Configuración ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="OSIPTEL — Consulta Masiva",
    page_icon="📡",
    layout="centered",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;700;800&family=DM+Sans:wght@400;500&display=swap');

html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
h1, h2, h3 { font-family: 'Syne', sans-serif !important; }

.stApp { background: #0d1117; color: #e6edf3; }

.header-box {
    background: linear-gradient(135deg, #1a2332 0%, #0d1117 100%);
    border: 1px solid #21384a;
    border-radius: 16px;
    padding: 2rem 2.5rem;
    margin-bottom: 2rem;
    position: relative;
    overflow: hidden;
}
.header-box::before {
    content: '';
    position: absolute;
    top: -50%; right: -10%;
    width: 300px; height: 300px;
    background: radial-gradient(circle, rgba(0,180,255,0.08) 0%, transparent 70%);
    border-radius: 50%;
}
.header-box h1 {
    font-size: 2rem; font-weight: 800;
    color: #ffffff; margin: 0 0 0.3rem 0;
}
.header-box p { color: #7d8590; font-size: 0.95rem; margin: 0; }

.badge {
    display: inline-block;
    background: rgba(0,180,255,0.12);
    color: #00b4ff;
    border: 1px solid rgba(0,180,255,0.25);
    padding: 2px 10px; border-radius: 20px;
    font-size: 0.75rem; font-weight: 600;
    margin-bottom: 0.8rem;
    font-family: 'Syne', sans-serif;
}

.stat-row { display: flex; gap: 1rem; margin: 1rem 0; }
.stat {
    flex: 1; background: #161b22;
    border: 1px solid #21384a;
    border-radius: 10px; padding: 1rem; text-align: center;
}
.stat .num {
    font-family: 'Syne', sans-serif;
    font-size: 1.8rem; font-weight: 800;
    color: #00b4ff; line-height: 1;
}
.stat .label { font-size: 0.75rem; color: #7d8590; margin-top: 4px; }
.stat.ok .num  { color: #3fb950; }
.stat.err .num { color: #f85149; }
.stat.sin .num { color: #d29922; }

.warning-box {
    background: rgba(210,153,34,0.08);
    border: 1px solid rgba(210,153,34,0.25);
    border-radius: 10px; padding: 0.9rem 1.2rem;
    color: #d29922; font-size: 0.85rem; margin-top: 1rem;
}

.stButton > button {
    background: linear-gradient(135deg, #0078d4, #00b4ff) !important;
    color: white !important; border: none !important;
    border-radius: 10px !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important; font-size: 1rem !important;
    padding: 0.7rem 2rem !important; width: 100% !important;
}
.stProgress > div > div {
    background: linear-gradient(90deg, #0078d4, #00b4ff) !important;
}
</style>
""", unsafe_allow_html=True)

# ── HEADER ─────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="header-box">
    <div class="badge">📡 OSIPTEL · Consulta Masiva</div>
    <h1>Checa Tus Líneas</h1>
    <p>Sube tu archivo Excel o CSV con DNIs y obtén las líneas telefónicas registradas en OSIPTEL.</p>
</div>
""", unsafe_allow_html=True)

# ── INSTRUCCIONES ──────────────────────────────────────────────────────────────
with st.expander("📋 ¿Cómo funciona?"):
    st.markdown("""
    1. Prepara un **Excel (.xlsx)** o **CSV** con una columna llamada **DNI**
    2. Sube el archivo abajo
    3. Clic en **"Iniciar Consulta"**
    4. Descarga el **CSV con los resultados**
    """)
    st.markdown("""
    <div class="warning-box">
    ⚠️ Aproximadamente <strong>3–5 segundos por DNI</strong>. Para 100 DNIs espera ~6 minutos.
    </div>
    """, unsafe_allow_html=True)

# ── SUBIR ARCHIVO ──────────────────────────────────────────────────────────────
archivo = st.file_uploader("Sube tu archivo de DNIs", type=["xlsx", "csv"])

dnis = []
if archivo:
    try:
        if archivo.name.endswith(".csv"):
            df = pd.read_csv(archivo, dtype=str)
        else:
            df = pd.read_excel(archivo, dtype=str)
        col  = df.columns[0]
        dnis = df[col].dropna().str.strip().tolist()
        st.success(f"✅ {len(dnis)} DNIs cargados")
        with st.expander("Ver DNIs"):
            st.dataframe(pd.DataFrame(dnis, columns=["DNI"]), use_container_width=True)
    except Exception as e:
        st.error(f"Error al leer archivo: {e}")


# ── FUNCIÓN DE CONSULTA VIA HTTP (sin navegador) ───────────────────────────────
def obtener_token(session):
    """
    Hace GET a la página principal y extrae el token CSRF
    que el formulario necesita para aceptar la consulta.
    """
    url = "https://checatuslineas.osiptel.gob.pe"
    resp = session.get(url, timeout=15)
    soup = BeautifulSoup(resp.text, "html.parser")

    # Buscar token en meta tag o input hidden
    token = None
    meta  = soup.find("meta", {"name": "csrf-token"})
    if meta:
        token = meta.get("content")
    if not token:
        inp = soup.find("input", {"name": "_token"})
        if inp:
            token = inp.get("value")
    if not token:
        inp = soup.find("input", {"name": "__RequestVerificationToken"})
        if inp:
            token = inp.get("value")

    return token, resp.url


def consultar_dni_http(session, dni):
    """
    Consulta un DNI usando requests HTTP directamente.
    Más rápido que Selenium/Playwright porque no abre navegador.
    """
    BASE = "https://checatuslineas.osiptel.gob.pe"

    headers = {
        "User-Agent"      : "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept"          : "application/json, text/html, */*",
        "Accept-Language" : "es-PE,es;q=0.9",
        "Referer"         : BASE,
        "X-Requested-With": "XMLHttpRequest",
    }

    try:
        # Obtener token CSRF de la página
        token, _ = obtener_token(session)

        # Intentar endpoint JSON (API interna)
        endpoints = [
            f"{BASE}/api/consulta",
            f"{BASE}/consulta",
            f"{BASE}/Home/Consultar",
            f"{BASE}/Consultar",
        ]

        payload = {
            "TipoDocumento" : "1",   # 1 = DNI
            "NumeroDocumento": dni,
        }
        if token:
            payload["_token"] = token
            headers["X-CSRF-TOKEN"] = token

        for endpoint in endpoints:
            try:
                resp = session.post(endpoint, data=payload, headers=headers, timeout=15)
                if resp.status_code == 200 and len(resp.text) > 50:
                    # Intentar parsear como JSON
                    try:
                        data = resp.json()
                        resultados = []
                        # El JSON puede venir en distintos formatos
                        items = data if isinstance(data, list) else data.get("data", data.get("result", []))
                        if isinstance(items, list):
                            for item in items:
                                resultados.append({
                                    "DNI"               : dni,
                                    "Modalidad"         : item.get("modalidad", item.get("Modalidad", "")),
                                    "Numero_Telefonico" : item.get("numero", item.get("NumeroTelefonico", item.get("numero_telefonico", ""))),
                                    "Empresa_Operadora" : item.get("empresa", item.get("EmpresaOperadora", item.get("empresa_operadora", ""))),
                                })
                        if resultados:
                            return resultados
                    except Exception:
                        pass

                    # Intentar parsear como HTML
                    soup = BeautifulSoup(resp.text, "html.parser")
                    filas = soup.select("tbody tr")
                    resultados = []
                    for fila in filas:
                        celdas = fila.find_all("td")
                        if len(celdas) >= 3:
                            modalidad = celdas[0].get_text(strip=True)
                            numero    = celdas[1].get_text(strip=True)
                            empresa   = celdas[2].get_text(strip=True)
                            if modalidad and numero:
                                resultados.append({
                                    "DNI"               : dni,
                                    "Modalidad"         : modalidad,
                                    "Numero_Telefonico" : numero,
                                    "Empresa_Operadora" : empresa,
                                })
                    if resultados:
                        return resultados

            except Exception:
                continue

        # Si ningún endpoint funcionó
        return [{"DNI": dni, "Modalidad": "ERROR-API",
                 "Numero_Telefonico": "", "Empresa_Operadora": "No se pudo conectar al servidor"}]

    except Exception as e:
        return [{"DNI": dni, "Modalidad": "ERROR",
                 "Numero_Telefonico": "", "Empresa_Operadora": str(e)[:80]}]


def csv_bytes(resultados):
    output = io.StringIO()
    campos = ["DNI", "Modalidad", "Numero_Telefonico", "Empresa_Operadora"]
    writer = csv.DictWriter(output, fieldnames=campos)
    writer.writeheader()
    writer.writerows(resultados)
    return output.getvalue().encode("utf-8-sig")


# ── BOTÓN INICIAR ──────────────────────────────────────────────────────────────
if dnis:
    if st.button("🚀 Iniciar Consulta"):
        st.markdown("---")
        st.markdown("### Progreso")

        progress_bar      = st.progress(0)
        status_text       = st.empty()
        tabla_placeholder = st.empty()

        todos  = []
        inicio = time.time()

        # Reutilizar la misma sesión HTTP para todas las consultas (más rápido)
        session = requests.Session()
        session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })

        for i, dni in enumerate(dnis):
            status_text.markdown(f"🔍 Consultando DNI **{dni}** ({i+1}/{len(dnis)})")
            resultado = consultar_dni_http(session, dni)
            todos.extend(resultado)

            progress_bar.progress((i + 1) / len(dnis))

            df_parcial = pd.DataFrame(todos)
            tabla_placeholder.dataframe(df_parcial, use_container_width=True)

            time.sleep(1)  # Pausa mínima entre consultas

        duracion = time.time() - inicio

        # Estadísticas
        ok      = [r for r in todos if r["Modalidad"] not in ("ERROR", "ERROR-API", "SIN RESULTADOS")]
        sin_res = [r for r in todos if r["Modalidad"] == "SIN RESULTADOS"]
        errores = [r for r in todos if "ERROR" in r["Modalidad"]]

        status_text.markdown("✅ **Consulta completada**")

        st.markdown(f"""
        <div class="stat-row">
            <div class="stat ok"><div class="num">{len(ok)}</div><div class="label">Líneas encontradas</div></div>
            <div class="stat sin"><div class="num">{len(sin_res)}</div><div class="label">Sin resultados</div></div>
            <div class="stat err"><div class="num">{len(errores)}</div><div class="label">Errores</div></div>
        </div>
        """, unsafe_allow_html=True)

        st.info(f"⏱️ Tiempo: **{duracion/60:.1f} min** · Velocidad: **{len(dnis)/(max(duracion,1)/60):.0f} DNIs/min**")

        st.dataframe(pd.DataFrame(todos), use_container_width=True)

        st.download_button(
            label="⬇️ Descargar resultados CSV",
            data=csv_bytes(todos),
            file_name="resultados_osiptel.csv",
            mime="text/csv",
        )

        # Advertencia si todo salió ERROR-API (el sitio puede requerir navegador)
        if all("ERROR" in r["Modalidad"] for r in todos):
            st.error("""
            ❌ El sitio de OSIPTEL requiere un navegador real para funcionar (protección anti-bot).
            
            **Solución:** Usa el notebook local (.ipynb) que sí funciona con Selenium.
            Para la versión web necesitarías un servidor de pago (~$5/mes) con Chrome instalado.
            """)
