# ROBERTO CRYPTO AI — V1

Panel de señales técnicas para BTC y XRP en contratos de 5 minutos de DraftKings.

## Qué hace
- Consulta velas públicas de 1 minuto de Binance Spot.
- Calcula EMA 9/21, RSI 14, momentum de 1 y 3 minutos y volumen relativo.
- Compara el precio de referencia con el objetivo que el usuario introduce manualmente.
- Muestra UP, DOWN o WAIT.
- Actualiza automáticamente.

## Qué NO hace
- No se conecta a DraftKings ni lee sus pantallas.
- No realiza apuestas ni envía órdenes.
- No conoce el índice oficial de liquidación de DraftKings.
- La fuerza del filtro no es una probabilidad de ganar ni una rentabilidad esperada.

## Ejecutar en Replit
1. Crea un Repl de Python.
2. Sube estos archivos al proyecto.
3. Replit instalará las dependencias de `requirements.txt`.
4. Ejecuta `streamlit run main.py --server.address 0.0.0.0 --server.port 3000`.
5. En la barra lateral selecciona BTC o XRP e introduce el objetivo y el tiempo restante que aparecen en DraftKings.

## Validación antes de apostar
Registra las señales y resultados reales durante al menos 200–500 rondas. Compara el precio de Binance con la referencia y el promedio de liquidación de DraftKings. Ajusta o descarta el modelo si no muestra ventaja neta después de considerar el payout, el spread y cualquier coste.

La señal WAIT es deliberada: evita operar cuando los indicadores no concuerdan o cuando quedan 60 segundos o menos.
