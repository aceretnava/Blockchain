import streamlit as st
import pandas as pd
import graphviz
import matplotlib.pyplot as plt
import time
import pickle
import os

from wallet import Wallet
from transaction import Transaction, update_utxos
from blockchain import Block, Blockchain

# ==========================================
# 1. CONFIGURACIÓN E INICIALIZACIÓN
# ==========================================
st.set_page_config(page_title="LabuCoin", layout="wide", page_icon="🔷")

# ── Tema azul oscuro ──────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ---- Fondo general ---- */
html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"] {
    background-color: #0a1628 !important;
    color: #c8ddf5 !important;
}

/* ---- Sidebar ---- */
[data-testid="stSidebar"] {
    background-color: #0d1f3c !important;
    border-right: 1px solid #1e3a5f !important;
}
[data-testid="stSidebar"] * {
    color: #a8c8e8 !important;
}
[data-testid="stSidebar"] .stRadio label {
    color: #c8ddf5 !important;
}
[data-testid="stSidebar"] .stButton > button {
    background-color: #1e3a5f !important;
    color: #7ab8e8 !important;
    border: 1px solid #2d5a8e !important;
    border-radius: 8px !important;
    width: 100%;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background-color: #2d5a8e !important;
    color: #c8ddf5 !important;
}

/* ---- Encabezados ---- */
h1, h2, h3, h4 {
    color: #7ab8e8 !important;
    font-weight: 600 !important;
}
h1 { border-bottom: 2px solid #1e3a5f; padding-bottom: 0.4rem; }

/* ---- Métricas ---- */
[data-testid="stMetric"] {
    background-color: #0d1f3c !important;
    border: 1px solid #1e3a5f !important;
    border-radius: 12px !important;
    padding: 1rem 1.25rem !important;
}
[data-testid="stMetricLabel"] { color: #7ab8e8 !important; font-size: 0.85rem !important; }
[data-testid="stMetricValue"] { color: #c8ddf5 !important; font-size: 1.8rem !important; }

/* ---- Inputs, Selectbox, Number input ---- */
input, textarea, select,
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-baseweb="select"] {
    background-color: #0d1f3c !important;
    color: #c8ddf5 !important;
    border: 1px solid #2d5a8e !important;
    border-radius: 8px !important;
}
[data-baseweb="select"] * { color: #c8ddf5 !important; background-color: #0d1f3c !important; }

/* ---- Botones principales ---- */
.stButton > button {
    background-color: #185fa5 !important;
    color: #e6f1fb !important;
    border: 1px solid #2d7dd2 !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    transition: background 0.2s ease;
}
.stButton > button:hover {
    background-color: #2d7dd2 !important;
    color: #ffffff !important;
}

/* ---- Formularios ---- */
[data-testid="stForm"] {
    background-color: #0d1f3c !important;
    border: 1px solid #1e3a5f !important;
    border-radius: 12px !important;
    padding: 1.25rem !important;
}

/* ---- Tablas Markdown ---- */
table {
    background-color: #0d1f3c !important;
    border-collapse: collapse !important;
    width: 100% !important;
    border-radius: 10px !important;
    overflow: hidden !important;
}
thead tr {
    background-color: #1e3a5f !important;
}
th {
    color: #7ab8e8 !important;
    padding: 10px 14px !important;
    font-size: 0.85rem !important;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}
td {
    color: #c8ddf5 !important;
    padding: 9px 14px !important;
    border-bottom: 1px solid #1e3a5f !important;
}
tbody tr:hover { background-color: #122840 !important; }

/* ---- st.code / st.info / st.success / st.error ---- */
[data-testid="stCodeBlock"] {
    background-color: #0d1f3c !important;
    border: 1px solid #1e3a5f !important;
    border-radius: 8px !important;
}
.stAlert {
    background-color: #0d1f3c !important;
    border-radius: 8px !important;
}

/* ---- Spinner ---- */
.stSpinner > div { border-top-color: #7ab8e8 !important; }

/* ---- Horizontal rule ---- */
hr { border-color: #1e3a5f !important; }

/* ---- Texto general ---- */
p, li, label, span { color: #c8ddf5 !important; }

/* ---- Graphviz iframe ---- */
iframe { background: transparent !important; }
</style>
""", unsafe_allow_html=True)

# ── Paleta para matplotlib ────────────────────────────────────────────────────
PLOT_BG    = "#0a1628"
PLOT_FG    = "#0d1f3c"
BAR_COLOR  = "#378add"
TEXT_COLOR = "#c8ddf5"
GRID_COLOR = "#1e3a5f"

def apply_dark_style(ax, fig):
    fig.patch.set_facecolor(PLOT_BG)
    ax.set_facecolor(PLOT_FG)
    ax.tick_params(colors=TEXT_COLOR)
    ax.xaxis.label.set_color(TEXT_COLOR)
    ax.yaxis.label.set_color(TEXT_COLOR)
    ax.spines["bottom"].set_color(GRID_COLOR)
    ax.spines["left"].set_color(GRID_COLOR)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.grid(True, color=GRID_COLOR, linewidth=0.5)
    ax.set_axisbelow(True)

# ==========================================
# PERSISTENCIA
# ==========================================
STATE_FILE = "blockchain_state.pkl"

def save_state():
    with open(STATE_FILE, "wb") as f:
        pickle.dump({
            "blockchain": st.session_state.blockchain,
            "utxo_pool":  st.session_state.utxo_pool,
            "wallets":    st.session_state.wallets,
            "mempool":    st.session_state.mempool
        }, f)
    st.sidebar.success("Estado guardado ✓")

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "rb") as f:
            data = pickle.load(f)
            st.session_state.blockchain = data["blockchain"]
            st.session_state.utxo_pool  = data["utxo_pool"]
            st.session_state.wallets    = data["wallets"]
            st.session_state.mempool    = data["mempool"]
        st.sidebar.success("Estado cargado ✓")
    else:
        st.sidebar.error("No hay archivo de guardado.")

# ── Sesión inicial ────────────────────────────────────────────────────────────
if "blockchain" not in st.session_state:
    st.session_state.blockchain = Blockchain(difficulty=3)
    st.session_state.utxo_pool  = {}
    st.session_state.mempool    = []
    st.session_state.wallets    = {}

    alice = Wallet()
    st.session_state.wallets["Alice (Génesis)"] = alice

    genesis_tx = Transaction(
        inputs=[{"txid": "coinbase", "index": 0}],
        outputs=[{"cantidad": 1000.0, "direccion": alice.address}],
        fee=0.0
    )
    update_utxos(genesis_tx, st.session_state.utxo_pool)
    bloque_genesis = Block(index=0, transactions=[genesis_tx], prev_hash="0" * 64)
    st.session_state.blockchain.add_block(bloque_genesis)

# ==========================================
# SIDEBAR
# ==========================================
st.sidebar.markdown("LabuCoin")
st.sidebar.markdown("---")
menu = st.sidebar.radio("Navegación", [
    "Inicio",
    "Usuarios",
    "Transacciones",
    "Minería",
    "Blockchain y Saldos"
])
st.sidebar.markdown("---")
if st.sidebar.button("Guardar Estado"):
    save_state()
if st.sidebar.button("Cargar Estado"):
    load_state()

# ── Helper saldo ──────────────────────────────────────────────────────────────
def calcular_saldo(direccion):
    return sum(u["cantidad"] for u in st.session_state.utxo_pool.values() if u["direccion"] == direccion)

# ==========================================
# VISTAS
# ==========================================

# ── INICIO ────────────────────────────────────────────────────────────────────
if menu == "Inicio":
    st.title("Resumen general del sistema")
    st.write("Bienvenido al explorador de tu red blockchain descentralizada.")

    col1, col2, col3 = st.columns(3)
    col1.metric("Bloques minados",      len(st.session_state.blockchain.chain))
    col2.metric("Usuarios registrados", len(st.session_state.wallets))
    col3.metric("Txs en mempool",       len(st.session_state.mempool))

    st.markdown("---")
    st.subheader("Actividad de transacciones por bloque")

    fig, ax = plt.subplots(figsize=(10, 4))
    indices = [b.index for b in st.session_state.blockchain.chain]
    num_txs = [len(b.transactions) for b in st.session_state.blockchain.chain]

    ax.bar(indices, num_txs, color=BAR_COLOR, zorder=3, width=0.6, edgecolor="#2d7dd2")
    ax.set_xlabel("Índice del bloque")
    ax.set_ylabel("Número de transacciones")
    ax.set_xticks(indices)
    apply_dark_style(ax, fig)
    st.pyplot(fig)

# ── USUARIOS ──────────────────────────────────────────────────────────────────
elif menu == "Usuarios":
    st.title("Gestión de usuarios (Wallets)")

    with st.form("new_user_form"):
        new_name = st.text_input("Nombre del nuevo usuario:")
        submit   = st.form_submit_button("Crear wallet")
        if submit and new_name:
            if new_name in st.session_state.wallets:
                st.error("Ese nombre ya existe. Elige otro.")
            else:
                st.session_state.wallets[new_name] = Wallet()
                st.success(f"Wallet para '{new_name}' creada con éxito.")

    st.subheader("Directorio de usuarios")
    if st.session_state.wallets:
        md_table = "| Nombre | Dirección pública | Saldo disponible |\n|---|---|---|\n"
        for name, wallet in st.session_state.wallets.items():
            saldo = calcular_saldo(wallet.address)
            md_table += f"| **{name}** | `{wallet.address[:20]}...` | **{saldo} LBC** |\n"
        st.markdown(md_table)

# ── TRANSACCIONES ─────────────────────────────────────────────────────────────
elif menu == "Transacciones":
    st.title("Emitir transacción")

    nombres_usuarios = list(st.session_state.wallets.keys())

    with st.form("tx_form"):
        remitente    = st.selectbox("Remitente",  options=nombres_usuarios)
        destinatario = st.selectbox("Destinatario", options=nombres_usuarios)
        monto        = st.number_input("Monto a enviar",                  min_value=0.1,  step=0.1)
        comision     = st.number_input("Comisión para el minero (Fee)",   min_value=0.0,  step=0.1)
        submit_tx    = st.form_submit_button("Firmar y enviar a mempool")

        if submit_tx:
            if remitente == destinatario:
                st.error("El remitente y destinatario no pueden ser el mismo.")
            else:
                wallet_remitente  = st.session_state.wallets[remitente]
                addr_remitente    = wallet_remitente.address
                addr_destinatario = st.session_state.wallets[destinatario].address
                total_necesario   = monto + comision

                inputs      = []
                recolectado = 0.0
                for utxo_id, utxo_data in st.session_state.utxo_pool.items():
                    if utxo_data["direccion"] == addr_remitente:
                        partes = utxo_id.split(":")
                        inputs.append({"txid": partes[0], "index": int(partes[1])})
                        recolectado += utxo_data["cantidad"]
                        if recolectado >= total_necesario:
                            break

                if recolectado < total_necesario:
                    st.error(f"Fondos insuficientes. {remitente} tiene {calcular_saldo(addr_remitente)} y necesita {total_necesario}.")
                else:
                    outputs = [{"cantidad": monto, "direccion": addr_destinatario}]
                    cambio  = recolectado - total_necesario
                    if cambio > 0:
                        outputs.append({"cantidad": cambio, "direccion": addr_remitente})

                    nueva_tx = Transaction(inputs, outputs, fee=comision)
                    nueva_tx.sign(wallet_remitente.private_key, wallet_remitente.public_key_hex)

                    if nueva_tx.verify(st.session_state.utxo_pool):
                        st.session_state.mempool.append(nueva_tx)
                        st.success("Transacción verificada y añadida al Mempool ✓")
                    else:
                        st.error("Error en la verificación criptográfica de la transacción.")

# ── MINERÍA ───────────────────────────────────────────────────────────────────
elif menu == "Minería":
    st.title("Centro de minería (PoW)")

    st.subheader("Transacciones en espera (Mempool)")
    if not st.session_state.mempool:
        st.info("No hay transacciones pendientes. Puedes minar un bloque vacío para obtener la recompensa base.")
    else:
        for i, tx in enumerate(st.session_state.mempool):
            st.code(f"TX {i+1} | Hash: {tx.txid[:20]}... | Fee: {tx.fee}")

    st.markdown("---")
    minero_seleccionado = st.selectbox(
        "Selecciona la wallet que minará el bloque:",
        options=list(st.session_state.wallets.keys())
    )

    if st.button("Iniciar minado (Proof of Work)"):
        with st.spinner("Buscando el Nonce correcto…"):
            addr_minero     = st.session_state.wallets[minero_seleccionado].address
            total_fees      = sum(tx.fee for tx in st.session_state.mempool)
            recompensa_fija = 3.0
            recompensa_total = recompensa_fija + total_fees

            coinbase_tx = Transaction(
                inputs=[{"txid": "coinbase", "index": len(st.session_state.blockchain.chain)}],
                outputs=[{"cantidad": recompensa_total, "direccion": addr_minero}],
                fee=0.0
            )

            txs_a_minar  = [coinbase_tx] + st.session_state.mempool
            nuevo_bloque = Block(
                index=len(st.session_state.blockchain.chain),
                transactions=txs_a_minar,
                prev_hash=st.session_state.blockchain.get_latest_block().hash
            )

            inicio_tiempo = time.time()
            st.session_state.blockchain.add_block(nuevo_bloque)
            tiempo_total  = time.time() - inicio_tiempo

            for tx in txs_a_minar:
                update_utxos(tx, st.session_state.utxo_pool)

            st.session_state.mempool = []

            st.success(f"Bloque #{nuevo_bloque.index} minado en {tiempo_total:.2f}s ✓")
            st.markdown(f"**Nonce encontrado:** `{nuevo_bloque.nonce}`")
            st.markdown(f"**Recompensa cobrada por {minero_seleccionado}:** `{recompensa_total}` LBC")

# ── BLOCKCHAIN Y SALDOS ───────────────────────────────────────────────────────
elif menu == "Blockchain y Saldos":
    st.title("Estado de la red")

    st.subheader("Libro mayor (UTXO Pool)")
    if st.session_state.utxo_pool:
        md_utxo = "| ID Salida (Tx:Index) | Propietario | Cantidad | Dirección |\n|---|---|---|---|\n"
        for utxo_id, data in st.session_state.utxo_pool.items():
            propietario = "Desconocido"
            for nombre, wallet in st.session_state.wallets.items():
                if wallet.address == data["direccion"]:
                    propietario = nombre
                    break
            md_utxo += f"| `{utxo_id}` | **{propietario}** | {data['cantidad']} | `{data['direccion'][:15]}...` |\n"
        st.markdown(md_utxo)
    else:
        st.info("El Pool de UTXOs está vacío.")

    st.markdown("---")

    st.subheader("Grafo de la cadena de bloques")
    if len(st.session_state.blockchain.chain) > 0:
        dot = graphviz.Digraph(comment="Blockchain")
        dot.attr(
            rankdir="LR",
            bgcolor="#0a1628",
            fontcolor="#c8ddf5",
            fontname="Helvetica"
        )
        dot.attr("node",
            style="filled",
            fillcolor="#0d1f3c",
            color="#2d7dd2",
            fontcolor="#c8ddf5",
            fontname="Helvetica",
            shape="box"
        )
        dot.attr("edge",
            color="#378add",
            fontcolor="#7ab8e8",
            fontname="Helvetica"
        )

        for bloque in st.session_state.blockchain.chain:
            etiqueta = f"Bloque #{bloque.index}\nTx: {len(bloque.transactions)}\nNonce: {bloque.nonce}"
            dot.node(str(bloque.index), label=etiqueta)
            if bloque.index > 0:
                dot.edge(str(bloque.index - 1), str(bloque.index), label=" prev_hash")

        st.graphviz_chart(dot)