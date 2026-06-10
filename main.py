from wallet import Wallet
from transaction import Transaction, update_utxos
from blockchain import Block, Blockchain
import json

def main():
    # Asignar dificultad de 4 ceros
    blockchain = Blockchain(difficulty=4)
    utxo_pool = {}

    print("1. CREACIÓN DE USUARIOS")
    alice = Wallet()
    bob = Wallet()
    print(f"Dirección Alice: {alice.address[:15]}...")
    print(f"Dirección Bob  : {bob.address[:15]}...\n")

    # Bloque geneisis
    print("2. LANZAMIENTO DE BLOQUE GÉNESIS (PREMINE)")
    # Generar la transacción coinbase especial con 1000 monedas iniciales
    genesis_coinbase = Transaction(
        inputs=[{"txid": "coinbase", "index": 0}],
        outputs=[{"cantidad": 1000.0, "direccion": alice.address}],
        fee=0.0
    )
    
    # Registrar la transacción en el pool e iniciar el bloque
    update_utxos(genesis_coinbase, utxo_pool)
    bloque_genesis = Block(index=0, transactions=[genesis_coinbase], prev_hash="0"*64)
    
    # Esto activará automáticamente el proceso de minado PoW
    blockchain.add_block(bloque_genesis)

    # Transaccion entre usuarios
    print("3. CREANDO TRANSACCIÓN DE USUARIO")
    print("Alice envía 50 monedas a Bob (Mining Fee: 2.5 monedas)")
    
    # Alice localiza su UTXO disponible (el del bloque génesis)
    utxo_genesis_id = f"{genesis_coinbase.txid}:0"
    
    inputs = [{"txid": genesis_coinbase.txid, "index": 0}]
    outputs = [
        {"cantidad": 50.0, "direccion": bob.address}, # Envío a Bob
        {"cantidad": 947.5, "direccion": alice.address} # Cambio para Alice (1000 - 50 - 2.5)
    ]
    
    tx_comercial = Transaction(inputs, outputs, fee=2.5)
    tx_comercial.sign(alice.private_key, alice.public_key_hex)

    # Mempool temporal de transacciones validadas listas para minar
    mempool = []
    if tx_comercial.verify(utxo_pool):
        print("Transacción de Alice verificada estructuralmente.")
        mempool.append(tx_comercial)

    # MINERÍA DEL BLOQUE 1
    print("\n4. MINADO DEL BLOQUE #1 (RECOMPENSAS + FEES)")
    # Bob es el minero de este bloque. Calcula su incentivo financiero.
    total_fees = sum(tx.fee for tx in mempool)
    recompensa_bloque = 3.0 + total_fees
    print(f"Incentivo para Bob (minero): 3.0 (fijo) + {total_fees} (fees) = {recompensa_bloque} monedas")

    # Bob genera su propia transacción Coinbase
    coinbase_bloque1 = Transaction(
        inputs=[{"txid": "coinbase", "index": 1}],
        outputs=[{"cantidad": recompensa_bloque, "direccion": bob.address}],
        fee=0.0
    )

    # Compilar todas las transacciones del bloque (coinbase siempre va primero)
    transacciones_del_bloque = [coinbase_bloque1] + mempool

    # Crear el bloque apuntando al hash del génesis
    bloque_1 = Block(
        index=1, 
        transactions=transacciones_del_bloque, 
        prev_hash=blockchain.get_latest_block().hash
    )
    
    # Minamos y adjuntamos a la cadena
    blockchain.add_block(bloque_1)

    # Si el bloque entra a la cadena de forma segura, actualizamos de forma definitiva los UTXOs globales
    for tx in transacciones_del_bloque:
        update_utxos(tx, utxo_pool)

    # RESULTADOS Y RECONCILIACIÓN DE BALANCES
    print("5. ANÁLISIS FINAL DE LA RED")
    print(f"¿Es legítima la blockchain completa? {blockchain.is_chain_valid()}\n")
    
    # Calcular saldos escaneando el pool UTXO actual
    balance_alice = sum(u["cantidad"] for u in utxo_pool.values() if u["direccion"] == alice.address)
    balance_bob = sum(u["cantidad"] for u in utxo_pool.values() if u["direccion"] == bob.address)
    
    print(f"Balance final Alice : {balance_alice} monedas")
    print(f"Balance final Bob   : {balance_bob} monedas")
    print(f"Total circulante en la red: {balance_alice + balance_bob} monedas (1000 premine + 3 recompensa)")

if __name__ == "__main__":
    main()