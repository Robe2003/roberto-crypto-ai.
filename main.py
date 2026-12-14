import requests
import streamlit as st
from datetime import datetime, timezone

st.set_page_config(page_title="ROBERTO CRYPTO AI", page_icon="₿", layout="centered")

st.title("₿ ROBERTO CRYPTO AI")
st.caption("BTC · DraftKings 5 Min · alertas Telegram · sin apuestas automáticas")

st.warning(
    "La conexión automática con DraftKings aún no está disponible. Esta versión no usa Binance "
    "como sustituto ni inventa señales. DraftKings indica que la liquidación se basa en el promedio "
    "del precio durante los últimos 60 segundos del contrato."
)

def secret(name):
    try:
        return st.secrets.get(name, "")
    except Exception:
        return ""

bot_token = secret("TELEGRAM_BOT_TOKEN")
chat_id = secret("TELEGRAM_CHAT_ID")

def send_telegram(message):
    if not bot_token or not chat_id:
        raise RuntimeError("Configura TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID en los secretos privados del hosting.")
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    response = requests.post(url, json={"chat_id": chat_id, "text": message}, timeout=15)
    response.raise_for_status()
    result = response.json()
    if not result.get("ok"):
        raise RuntimeError("Telegram no confirmó el envío.")

st.subheader("Conexión de Telegram")
if bot_token and chat_id:
    st.success("Los dos secretos de Telegram están configurados.")
else:
    st.info(
        "Telegram aún no está configurado. Añade TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID "
        "en la sección privada de secretos de tu servicio de hosting. No los pongas en GitHub."
    )

if st.button("Enviar mensaje de prueba a Telegram", disabled=not (bot_token and chat_id), use_container_width=True):
    try:
        send_telegram("₿ ROBERTO CRYPTO AI: conexión de Telegram comprobada. BTC 5 Min.")
        st.success("Mensaje enviado.")
    except Exception as exc:
        st.error(f"No se pudo enviar: {exc}")

st.divider()
st.subheader("Registro manual del contrato BTC")
st.caption("Estos datos se registran para consulta. No producen una señal predictiva ni representan una conexión automática.")
with st.form("contract_form"):
    target = st.number_input("Objetivo mostrado por DraftKings (USD)", min_value=0.0, value=0.0, format="%.2f")
    live = st.number_input("Precio en vivo mostrado por DraftKings (USD)", min_value=0.0, value=0.0, format="%.2f")
    seconds_left = st.number_input("Segundos restantes", min_value=0, max_value=300, value=300)
    saved = st.form_submit_button("Registrar datos")

if saved:
    st.session_state["contract"] = {
        "target": target,
        "live": live,
        "seconds": int(seconds_left),
        "time": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    }

contract = st.session_state.get("contract")
if contract:
    a, b = st.columns(2)
    a.metric("Objetivo", f"${contract['target']:,.2f}")
    b.metric("Precio en vivo", f"${contract['live']:,.2f}")
    st.metric("Tiempo restante", f"{contract['seconds']} s")
    st.caption(f"Registro: {contract['time']}")
    st.warning("🟡 WAIT — sin feed autorizado y sin cálculo verificable del promedio de liquidación.")
else:
    st.warning("🟡 WAIT — todavía no hay datos registrados.")

st.divider()
st.subheader("Qué falta para activar señales reales")
st.markdown(
    "1. Acceso autorizado a datos de DraftKings para el contrato BTC: objetivo, precio, tiempo y pagos.\\n"
    "2. Una serie de precios suficiente para estimar el promedio de los últimos 60 segundos.\\n"
    "3. Pruebas históricas y validación antes de usar dinero real."
)
st.caption(
    "La app no lee automáticamente DraftKings ni realiza apuestas. No muestra UP/DOWN ni probabilidades "
    "hasta disponer de datos verificables. El botón de Telegram solo comprueba el envío."
)
