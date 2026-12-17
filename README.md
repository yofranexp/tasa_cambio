# 💸 Plataforma de Arbitraje de Divisas: USD Físico ➡️ Bolívares ➡️ USDT (Venezuela)

Esta aplicación en **Streamlit** permite simular, monitorear y calcular la rentabilidad exacta de vender dólares en efectivo (USD Físico) en Venezuela para luego comprar USDT en **Binance P2P** pagando con Bolívares vía **Pago Móvil** o **Transferencia Bancaria** (Banesco, Mercantil, BDV, Provincial).

---

## 📌 ¿Cómo funciona el Arbitraje?

1. **Entrada en Físico:** Tienes dólares en efectivo ($ USD) en Venezuela.
2. **Venta de Físico por Bolívares:** Vendes tus billetes a una tasa convenida $T_{físico}$ (ej. 695 Bs/USD) recibiendo los fondos en tu cuenta bancaria o Pago Móvil.
3. **Compra P2P en Binance:** Con esos Bolívares compras USDT en Binance P2P a la tasa de compra $T_{P2P}$ (ej. 545 Bs/USDT).
4. **Captura del Margen:** Al vender el físico a una tasa significativamente más alta que la de compra de USDT (diferencial de **+150 Bs**), obtienes una ganancia neta en dólares digitales (USDT) superior a tu capital inicial.

### 📐 Fórmulas Matemáticas

$$\text{Bs Brutos} = \text{Monto USD} \times T_{\text{físico}}$$

$$\text{Bs Netos} = \text{Bs Brutos} \times (1 - \text{Comisión Bancaria \%})$$

$$\text{USDT Obtenidos} = \frac{\text{Bs Netos}}{T_{\text{P2P}}}$$

$$\text{Ganancia Neta USDT} = \text{USDT Obtenidos} - \text{Monto USD Inicial}$$

$$\text{Punto de Equilibrio (Breakeven)}: \quad T_{\text{físico}}^{\text{mínimo}} = \frac{T_{\text{P2P}}}{1 - \text{Comisión Bancaria \%}}$$

---

## 🚀 Cómo Iniciar la Aplicación

### Opción 1: Con el archivo ejecutable por lotes
Haz doble clic sobre el archivo:
```bash
run_app.bat
```

### Opción 2: Desde la terminal de comandos / PowerShell
```bash
python -m streamlit run app.py
```

La aplicación abrirá automáticamente tu navegador en `http://localhost:8501`.

---

## 📂 Estructura del Proyecto

```
tasa_cambio/
│
├── app.py                         # Interfaz gráfica principal en Streamlit
├── run_app.bat                    # Acceso directo para ejecutar la app
├── README.md                      # Documentación completa
│
├── core/
│   ├── p2p_service.py             # Consulta API Binance P2P con fallback de contingencia
│   ├── arbitrage_engine.py        # Motor financiero de cálculo, breakeven y matrices
│   └── data_manager.py            # Persistencia en data/divisas.csv y cálculo de balances
│
├── data/
│   ├── divisas.csv                # Registro de operaciones y balances guardados
│   └── simulacion_agentes_resultado.json  # Resultados de la auditoría de los 4 agentes + Pro
│
├── scripts/
│   └── multi_agent_simulation.py  # Script de simulación de estrés multi-agente
│
└── tests/
    ├── test_engine.py             # Pruebas unitarias de cálculos y API
    ├── test_app_compilation.py    # Verificación de sintaxis y módulos
    └── test_streamlit_syntax.py   # AppTest de Streamlit
```

---

## 🧪 Pruebas Automatizadas

Para validar que todo el código y las fórmulas funcionen con 100% de precisión:
```bash
python -m unittest discover tests
```
