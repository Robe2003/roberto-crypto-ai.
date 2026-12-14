import time
from datetime import datetime, timezone
import requests
import pandas as pd
import streamlit as st
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="ROBERTO CRYPTO AI", page_icon="📈", layout="wide")

BINANCE_KLINES = "https://api.binance.com/api/v3/klines"
SYMBOLS = {"BTC": "BTCUSDT", "XRP": "XRPUSDT"}

@st.cache_data(ttl=8, show_spinner=False)
def get_klines(symbol: str, interval: str = "1m", limit: int = 120):
    r = requests.get(BINANCE_KLINES, params={"symbol": symbol, "interval": interval, "limit": limit}, timeout=10)
    r.raise_for_status()
    raw = r.json()
    cols = ["open_time","open","high","low","close","volume","close_time","quote_volume",
            "trades","taker_buy_base","taker_buy_quote","ignore"]
    df = pd.DataFrame(raw, columns=cols)
    for c in ["open","high","low","close","volume"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["open_time"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    return df

def indicators(df):
    c = df["close"]
    ema9 = c.ewm(span=9, adjust=False).mean()
    ema21 = c.ewm(span=21, adjust=False).mean()
    delta = c.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    rs = gain / loss.replace(0, float("nan"))
    rsi = 100 - (100 / (1 + rs))
    vol_avg = df["volume"].rolling(20).mean()
    return ema9, ema21, rsi, vol_avg

def analyze(df, target, seconds_left):
    ema9, ema21, rsi, vol_avg = indicators(df)
    last = df.iloc[-1]
    price = float(last.close)
    e9, e21 = float(ema9.iloc[-1]), float(ema21.iloc[-1])
    rv = float(rsi.iloc[-1]) if pd.notna(rsi.iloc[-1]) else 50.0
    vratio = float(last.volume / vol_avg.iloc[-1]) if pd.notna(vol_avg.iloc[-1]) and vol_avg.iloc[-1] else 1.0
    ret1 = float((df.close.iloc[-1] / df.close.iloc[-2] - 1) * 100)
    ret3 = float((df.close.iloc[-1] / df.close.iloc[-4] - 1) * 100) if len(df) >= 4 else 0.0
    gap_pct = (price / target - 1) * 100 if target else 0.0

    score = 0
    score += 1 if e9 > e21 else -1
    score += 1 if ret1 > 0 else (-1 if ret1 < 0 else 0)
    score += 1 if ret3 > 0 else (-1 if ret3 < 0 else 0)
    score += 1 if 52 <= rv <= 68 else (-1 if 32 <= rv <= 48 else 0)
    score += 1 if vratio > 1.15 and ret1 > 0 else (-1 if vratio > 1.15 and ret1 < 0 else 0)

    # Conservative guardrails: this is a directional filter, not a calibrated probability.
    direction = "WAIT"
    reasons = []
    if e9 > e21: reasons.append("EMA 9 por encima de EMA 21")
    else: reasons.append("EMA 9 por debajo de EMA 21")
    reasons.append(f"RSI(14): {rv:.1f}")
    reasons.append(f"Volumen relativo: {vratio:.2f}x")
    reasons.append(f"Retorno 1m: {ret1:+.3f}%")
    reasons.append(f"Retorno 3m: {ret3:+.3f}%")

    # Avoid late entries: DraftKings settlement uses a final 60-second average.
    if seconds_left <= 60:
        reasons.append("No abrir: quedan 60 segundos o menos y comienza/continúa la ventana de liquidación.")
    elif abs(score) >= 3 and abs(gap_pct) <= 0.35:
        direction = "UP" if score > 0 else "DOWN"
    else:
        reasons.append("Confluencia insuficiente o precio demasiado separado del objetivo.")

    strength = min(95, 50 + abs(score) * 8)
    return {"price": price, "ema9": e9, "ema21": e21, "rsi": rv, "vratio": vratio,
            "ret1": ret1, "ret3": ret3, "gap_pct": gap_pct, "score": score,
            "direction": direction, "strength": strength, "reasons": reasons}

st.title("📈 ROBERTO CRYPTO AI")
st.caption("BTC + XRP · contratos de 5 minutos · señales solamente · sin conexión ni ejecución de apuestas")

with st.sidebar:
    st.header("Configuración del contrato")
    asset = st.selectbox("Moneda", ["BTC", "XRP"])
    target = st.number_input("Precio objetivo de DraftKings", min_value=0.00000001,
                             value=46000.0 if asset == "BTC" else 0.7760, format="%.8f")
    minutes = st.number_input("Minutos restantes", min_value=0, max_value=5, value=3)
    seconds = st.number_input("Segundos adicionales", min_value=0, max_value=59, value=0)
    seconds_left = int(minutes * 60 + seconds)
    st.info("Introduce manualmente el objetivo y el tiempo que muestra DraftKings. La app no lee la pantalla de DraftKings.")
    refresh = st.selectbox("Actualizar cada", [5, 10, 15, 30], index=1)
    st.caption("Fuente de referencia: velas públicas de Binance Spot. Puede diferir del precio/índice de liquidación de DraftKings.")

st_autorefresh(interval=refresh * 1000, key="refresh")
symbol = SYMBOLS[asset]

try:
    df = get_klines(symbol)
    a = analyze(df, float(target), seconds_left)
    left, right = st.columns([1, 1])
    with left:
        st.subheader(f"{asset} / USDT")
        st.metric("Precio de referencia", f"${a['price']:,.8f}" if asset == "XRP" else f"${a['price']:,.2f}")
        st.metric("Distancia al objetivo", f"{a['gap_pct']:+.4f}%")
        st.line_chart(df.set_index("open_time")["close"].tail(60), height=220)
    with right:
        st.subheader("Señal actual")
        if a["direction"] == "UP":
            st.success("🟢 UP — sesgo alcista")
        elif a["direction"] == "DOWN":
            st.error("🔴 DOWN — sesgo bajista")
        else:
            st.warning("🟡 WAIT — no operar")
        st.metric("Fuerza del filtro (NO es probabilidad)", f"{a['strength']} / 100")
        st.metric("Puntuación técnica", f"{a['score']} / 5")
        st.write("**Factores:**")
        for reason in a["reasons"]:
            st.write("• " + reason)

    st.subheader("Indicadores")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("RSI 14", f"{a['rsi']:.1f}")
    c2.metric("EMA 9", f"{a['ema9']:,.8f}")
    c3.metric("EMA 21", f"{a['ema21']:,.8f}")
    c4.metric("Volumen relativo", f"{a['vratio']:.2f}x")
    st.caption(f"Última vela recibida: {df.open_time.iloc[-1].strftime('%Y-%m-%d %H:%M UTC')}")
except Exception as e:
    st.error("No se pudieron obtener datos de mercado. Comprueba la conexión y vuelve a intentar.")
    st.caption(f"Detalle técnico: {e}")

st.divider()
st.warning(
    "Aviso: esta versión es experimental. No predice con certeza el resultado ni calcula una probabilidad real de ganar. "
    "No uses la fuerza del filtro como porcentaje de éxito. Prueba primero en papel, registra al menos cientos de señales "
    "y compara la fuente de Binance con el índice de liquidación real antes de considerar dinero real."
)
