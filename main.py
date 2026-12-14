import time
from datetime import datetime, timezone
import requests
import streamlit as st

st.set_page_config(page_title="ROBERTO CRYPTO AI", page_icon="₿", layout="centered")
st.title("₿ ROBERTO CRYPTO AI")
st.caption("BTC · DraftKings 5 Min · alertas Telegram · sin apuestas automáticas")

st.warning(
    "La conexión automática con DraftKings aún no está disponible. Introduce únicamente precios "
    "que veas en el contrato de DraftKings. El promedio mostrado es el de tus observaciones manuales "
    "de los últimos 60 segundos; no es una predicción ni garantiza el precio final de liquidación."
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
        raise RuntimeError("Telegram no está configurado en los secretos privados.")
    response = requests.post(
        f"https://api.telegram.org/bot{bot_token}/sendMessage",
        json={"chat_id": chat_id, "text": message},
        timeout=15,
    )
    response.raise_for_status()
    if not response.json().get("ok"):
        raise RuntimeError("Telegram no confirmó el envío.")

if "active" not in st.session_state:
    st.session_state.active = False
if "observations" not in st.session_state:
    st.session_state.observations = []
if "last_alert" not in st.session_state:
    st.session_state.last_alert = None

st.subheader("Conexión de Telegram")
if bot_token and chat_id:
    st.success("Telegram está configurado.")
else:
    st.info("Añade TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID en los secretos privados del hosting.")

if st.button("Enviar mensaje de prueba a Telegram", disabled=not (bot_token and chat_id), use_container_width=True):
    try:
        send_telegram("₿ ROBERTO CRYPTO AI: conexión de Telegram comprobada.")
        st.success("Mensaje enviado a Telegram.")
    except Exception as exc:
        st.error(f"No se pudo enviar: {exc}")

st.divider()
st.subheader("Monitor manual BTC · contrato de 5 minutos")
st.caption("La aplicación no lee DraftKings automáticamente. Debes introducir las cifras que aparecen en tu pantalla.")

target = st.number_input("Precio objetivo del contrato (USD)", min_value=0.0, value=0.0, step=0.01, format="%.2f")
seconds_left = st.number_input("Segundos restantes del contrato", min_value=0, max_value=300, value=300)

left, right = st.columns(2)
with left:
    if st.button("▶ ACTIVAR", use_container_width=True, disabled=st.session_state.active):
        st.session_state.active = True
        st.session_state.observations = []
        st.session_state.last_alert = None
        st.success("Monitor activado. Solo enviará avisos mientras esté activo.")
with right:
    if st.button("■ DETENER", use_container_width=True, disabled=not st.session_state.active):
        st.session_state.active = False
        st.session_state.last_alert = None
        st.info("Monitor detenido. No se enviarán más alertas.")

if st.session_state.active:
    st.success("MONITOR ACTIVO · introduce cada precio que veas en DraftKings.")
else:
    st.info("MONITOR DETENIDO")

with st.form("price_observation"):
    live_price = st.number_input("Precio BTC en vivo mostrado por DraftKings (USD)", min_value=0.0, value=0.0, step=0.01, format="%.2f")
    add_observation = st.form_submit_button("Guardar observación", use_container_width=True)

if add_observation:
    if not st.session_state.active:
        st.error("Primero pulsa ACTIVAR.")
    elif target <= 0 or live_price <= 0:
        st.error("Introduce un precio objetivo y un precio en vivo válidos.")
    else:
        now = time.time()
        st.session_state.observations.append({"time": now, "price": float(live_price)})
        st.session_state.observations = [x for x in st.session_state.observations if now - x["time"] <= 60]
        recent = st.session_state.observations
        if len(recent) >= 3:
            avg = sum(x["price"] for x in recent) / len(recent)
            relation = "SOBRE" if avg > target else "BAJO" if avg < target else "IGUAL AL"
            alert_key = f"{relation}:{round(avg, 2)}:{round(target, 2)}"
            if bot_token and chat_id and alert_key != st.session_state.last_alert:
                try:
                    send_telegram(
                        f"₿ ROBERTO CRYPTO AI · BTC 5 MIN\n"
                        f"Promedio de tus {len(recent)} observaciones en los últimos 60 s: ${avg:,.2f}\n"
                        f"Objetivo: ${target:,.2f}\n"
                        f"El promedio está {relation} objetivo. Esto no es una predicción."
                    )
                    st.session_state.last_alert = alert_key
                    st.success("Aviso enviado a Telegram.")
                except Exception as exc:
                    st.error(f"No se pudo enviar el aviso: {exc}")
        st.rerun()

recent = [x for x in st.session_state.observations if time.time() - x["time"] <= 60]
st.divider()
st.subheader("Lectura del promedio de 60 segundos")
if len(recent) < 3:
    st.warning(f"WAIT · hacen falta al menos 3 observaciones dentro de los últimos 60 segundos. Hay {len(recent)}.")
else:
    avg = sum(x["price"] for x in recent) / len(recent)
    c1, c2 = st.columns(2)
    c1.metric("Promedio observado (60 s)", f"${avg:,.2f}")
    c2.metric("Precio objetivo", f"${target:,.2f}")
    difference = avg - target
    st.metric("Diferencia promedio − objetivo", f"${difference:,.2f}")
    if difference > 0:
        st.info("El promedio de tus observaciones está SOBRE el objetivo.")
    elif difference < 0:
        st.info("El promedio de tus observaciones está BAJO el objetivo.")
    else:
        st.warning("El promedio de tus observaciones coincide con el objetivo.")

st.caption(f"Observaciones válidas en la ventana de 60 s: {len(recent)} · Tiempo restante introducido: {int(seconds_left)} s.")
st.caption(
    "IMPORTANTE: el promedio se calcula solo con los precios que introduces manualmente. "
    "No es el promedio oficial de DraftKings, no produce una predicción UP/DOWN y no realiza apuestas. "
    "Al detener el monitor se bloquean los avisos."
)
