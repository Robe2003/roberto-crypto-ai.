import json
from datetime import datetime, timezone

import streamlit as st

st.set_page_config(page_title="ROBERTO CRYPTO AI", page_icon="₿", layout="centered")
st.title("₿ ROBERTO CRYPTO AI")
st.caption("Polymarket US · BTC 5 Min · solo lectura · alertas Telegram")

st.info(
    "Primero verificamos que la API oficial de Polymarket US publique el contrato BTC Up/Down "
    "de 5 minutos. Esta prueba consulta mercados públicos: no conecta una wallet, no usa claves "
    "de trading y no realiza apuestas."
)


def secret(name):
    try:
        return st.secrets.get(name, "")
    except Exception:
        return ""


bot_token = secret("TELEGRAM_BOT_TOKEN")
chat_id = secret("TELEGRAM_CHAT_ID")


def send_telegram(message):
    import requests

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


def walk_objects(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk_objects(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk_objects(child)


def looks_like_btc_5m(item):
    text = " ".join(
        str(item.get(k, ""))
        for k in (
            "title", "question", "name", "slug", "ticker", "description",
            "marketTitle", "eventTitle", "seriesSlug", "series",
        )
    ).lower()
    btc = "bitcoin" in text or "btc" in text
    five_min = any(
        term in text
        for term in ("5m", "5 min", "5-minute", "5 minute", "five minute")
    )
    return btc and five_min


def get_candidates(payload):
    found = []
    seen = set()
    for item in walk_objects(payload):
        if looks_like_btc_5m(item):
            key = str(item.get("slug") or item.get("id") or item.get("ticker") or repr(item)[:160])
            if key not in seen:
                seen.add(key)
                found.append(item)
    return found


st.subheader("1. Comprobar mercado BTC 5 minutos")
if st.button("🔎 BUSCAR CONTRATO BTC 5M EN POLYMARKET US", use_container_width=True):
    try:
        from polymarket_us import PolymarketUS

        client = PolymarketUS()
        with st.spinner("Consultando el catálogo público de Polymarket US..."):
            search_data = client.search.query({"query": "Bitcoin"})
            try:
                event_data = client.events.list({"limit": 100, "offset": 0, "active": True})
            except Exception:
                event_data = {}

        candidates = get_candidates(search_data) + get_candidates(event_data)
        unique = {}
        for item in candidates:
            key = str(item.get("slug") or item.get("id") or repr(item)[:160])
            unique[key] = item
        candidates = list(unique.values())

        st.session_state["last_checked"] = datetime.now(timezone.utc).isoformat()
        if candidates:
            st.success(
                f"Encontré {len(candidates)} resultado(s) que parecen BTC de 5 minutos. "
                "Hay que validar el contrato exacto y sus campos de precio."
            )
            for i, item in enumerate(candidates[:10], 1):
                st.markdown(f"**Resultado {i}**")
                st.json(item)
        else:
            st.warning(
                "La búsqueda pública no devolvió un mercado identificable como BTC de 5 minutos. "
                "No se generará ninguna señal."
            )
            with st.expander("Ver respuesta de búsqueda para diagnóstico"):
                st.json(search_data)
    except Exception as exc:
        st.error(f"No se pudo consultar la API oficial: {type(exc).__name__}: {exc}")
        st.caption("No se ha enviado ninguna señal ni realizado ninguna operación.")


st.subheader("2. Telegram")
if bot_token and chat_id:
    st.success("Telegram está configurado.")
else:
    st.warning("Faltan los secretos privados TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID.")

if st.button(
    "Enviar mensaje de prueba a Telegram",
    disabled=not (bot_token and chat_id),
    use_container_width=True,
):
    try:
        send_telegram(
            "₿ ROBERTO CRYPTO AI: Telegram conectado. "
            "Monitor Polymarket US en modo de verificación, solo lectura."
        )
        st.success("Mensaje de prueba enviado.")
    except Exception as exc:
        st.error(f"No se pudo enviar: {exc}")


st.subheader("3. Estado")
checked = st.session_state.get("last_checked")
if checked:
    st.caption(f"Última consulta: {checked}")
else:
    st.info("Todavía no se ha consultado el catálogo. Pulsa el botón de búsqueda.")

st.warning(
    "No hay señales SUBE/BAJA activadas todavía. Primero confirmaremos que el mercado exacto "
    "existe en la API de Polymarket US y que los precios que devuelve corresponden a ese contrato. "
    "La aplicación no coloca apuestas."
)
