import time
from datetime import datetime, timezone
import requests
import streamlit as st
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="ROBERTO CRYPTO AI", page_icon="₿", layout="centered")
st.title("₿ ROBERTO CRYPTO AI")
st.caption("BTC · señales de tendencia · alertas Telegram · sin apuestas automáticas")

# Fuente externa de referencia: Coinbase BTC-USD. No es el precio oficial de DraftKings.
BASE = "https://api.coinbase.com/api/v3/brokerage/market"

def get_secret(name):
    try:
        return st.secrets.get(name, "")
    except Exception:
        return ""

BOT_TOKEN = get_secret("TELEGRAM_BOT_TOKEN")
CHAT_ID = get_secret("TELEGRAM_CHAT_ID")

def send_telegram(message):
    if not BOT_TOKEN or not CHAT_ID:
        raise RuntimeError("Telegram no está configurado en Secrets.")
    r = requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
        json={"chat_id": CHAT_ID, "text": message},
        timeout=12,
    )
    r.raise_for_status()
    if not r.json().get("ok"):
        raise RuntimeError("Telegram no confirmó el envío.")

@st.cache_data(ttl=8)
def get_market_data():
    now = int(time.time())
    url = f"{BASE}/products/BTC-USD/candles"
    r = requests.get(
        url,
        params={"start": str(now - 3600), "end": str(now),
                "granularity": "ONE_MINUTE", "limit": 60},
        timeout=12,
    )
    r.raise_for_status()
    raw = r.json().get("candles", [])
    candles = sorted(raw, key=lambda c: int(c["start"]))
    closed = [c for c in candles if int(c["start"]) + 60 <= now]
    if len(closed) < 30:
        raise RuntimeError("No hay suficientes velas cerradas.")
    ticker = requests.get(
        f"{BASE}/products/BTC-USD/ticker", params={"limit": 1}, timeout=12
    )
    ticker.raise_for_status()
    trades = ticker.json().get("trades", [])
    price = float(trades[0]["price"]) if trades else float(closed[-1]["close"])
    closes = [float(c["close"]) for c in closed]
    return price, closes

def ema(values, period):
    alpha = 2 / (period + 1)
    value = values[0]
    for x in values[1:]:
        value = alpha * x + (1 - alpha) * value
    return value

def calc_rsi(values, period=14):
    changes = [values[i] - values[i-1] for i in range(1, len(values))]
    recent = changes[-period:]
    gains = sum(max(x, 0) for x in recent) / period
    losses = sum(max(-x, 0) for x in recent) / period
    if losses == 0:
        return 100.0
    return 100 - 100 / (1 + gains / losses)

def analyze(closes):
    fast = ema(closes[-30:], 9)
    slow = ema(closes[-30:], 21)
    m1 = (closes[-1] / closes[-2] - 1) * 100
    m5 = (closes[-1] / closes[-6] - 1) * 100
    strength = calc_rsi(closes)
    if fast > slow and m1 > 0.015 and m5 > 0.025 and 52 <= strength <= 68:
        signal = "SUBE"
    elif fast < slow and m1 < -0.015 and m5 < -0.025 and 32 <= strength <= 48:
        signal = "BAJA"
    else:
        signal = "ESPERAR"
    return signal, strength, m1, m5, fast, slow

if "active" not in st.session_state:
    st.session_state.active = False
if "sent_rounds" not in st.session_state:
    st.session_state.sent_rounds = []

st.info(
    "Datos de referencia: Coinbase BTC-USD. Pueden diferir de DraftKings. "
    "No tenemos una conexión automática autorizada con el precio ni con la liquidación de DraftKings."
)
if BOT_TOKEN and CHAT_ID:
    st.success("Telegram configurado.")
else:
    st.error("Faltan TELEGRAM_BOT_TOKEN o TELEGRAM_CHAT_ID en Secrets.")

a, b = st.columns(2)
with a:
    if st.button("▶ ACTIVAR", use_container_width=True, disabled=st.session_state.active):
        st.session_state.active = True
        st.session_state.sent_rounds = []
with b:
    if st.button("■ DETENER", use_container_width=True, disabled=not st.session_state.active):
        st.session_state.active = False

if st.session_state.active:
    st.success("MONITOR ACTIVO · comprobando BTC cada 15 segundos.")
    st_autorefresh(interval=15000, key="btc_refresh")
else:
    st.warning("MONITOR DETENIDO · no se generan ni envían señales.")

if st.session_state.active:
    now = int(time.time())
    round_id = now // 300
    elapsed = now % 300
    st.caption(
        "Ronda UTC: " +
        datetime.fromtimestamp(round_id * 300, timezone.utc).strftime("%H:%M:%S")
    )
    if elapsed < 35:
        st.warning(f"ESPERAR · reuniendo datos ({35-elapsed} segundos).")
    else:
        try:
            price, closes = get_market_data()
            signal, strength, m1, m5, fast, slow = analyze(closes)
            if signal == "SUBE":
                st.success("🟢 SUBE")
            elif signal == "BAJA":
                st.error("🔴 BAJA")
            else:
                st.warning("🟡 ESPERAR")
            st.metric("BTC-USD de Coinbase", f"${price:,.2f}")
            st.caption(
                f"RSI {strength:.1f} · impulso 1m {m1:+.3f}% · "
                f"impulso 5m {m5:+.3f}% · EMA9 {fast:,.2f} · EMA21 {slow:,.2f}"
            )
            if round_id not in st.session_state.sent_rounds:
                msg = (
                    f"₿ ROBERTO CRYPTO AI · BTC 5 MIN\nSEÑAL: {signal}\n"
                    f"Referencia Coinbase: ${price:,.2f}\n"
                    f"RSI: {strength:.1f} · impulso 1m: {m1:+.3f}% · "
                    f"impulso 5m: {m5:+.3f}%\n"
                    "Fuente externa Coinbase, NO DraftKings. Puede diferir del precio de liquidación. "
                    "No garantiza resultados."
                )
                if BOT_TOKEN and CHAT_ID:
                    send_telegram(msg)
                st.session_state.sent_rounds.append(round_id)
                st.session_state.sent_rounds = st.session_state.sent_rounds[-24:]
                if BOT_TOKEN and CHAT_ID:
                    st.success("Señal de esta ronda enviada a Telegram.")
        except Exception as exc:
            st.warning(f"ESPERAR · no se pudo verificar el mercado: {exc}")
            if round_id not in st.session_state.sent_rounds:
                if BOT_TOKEN and CHAT_ID:
                    try:
                        send_telegram(
                            "₿ ROBERTO CRYPTO AI · BTC 5 MIN\n"
                            "SEÑAL: ESPERAR\nNo se pudo verificar el mercado. No operar."
                        )
                    except Exception:
                        pass
                st.session_state.sent_rounds.append(round_id)

st.divider()
st.caption(
    "Filtro conservador con EMA 9/21, RSI y momentum de velas de 1 minuto. "
    "SUBE/BAJA solo cuando coinciden varias condiciones; en otro caso, ESPERAR. "
    "No predice la liquidación de DraftKings, no garantiza rentabilidad y no realiza apuestas. "
    "Pulsa DETENER para cortar las revisiones."
)
