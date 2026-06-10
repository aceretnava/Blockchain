import hashlib
import json
import ecdsa

class Transaction:
    def __init__(self, inputs, outputs, fee=0.0):
        # inputs: lista de diccionarios [{'txid': str, 'index': int}]
        # outputs: lista de diccionarios [{'cantidad': float, 'direccion': str}]
        # fee: float, comisión para el minero
        self.inputs = inputs
        self.outputs = outputs
        self.fee = fee

        # Generar el ID de la transacción (hash) antes de firmar
        self.txid = self.calculate_hash()

    def get_dict_for_hashing(self):
        # Preparar los datos de la transacción para ser hasheados.
        # Se excluyen las firmas y claves públicas para que el hash sea consistente.
        clean_inputs = [{"txid": inp["txid"], "index": inp["index"]} for inp in self.inputs]
        return {
            "inputs": clean_inputs,
            "outputs": self.outputs,
            "fee": self.fee
        }

    def calculate_hash(self) -> str:
        # Generar el hash SHA-256 de la transacción (txid)
        tx_data = self.get_dict_for_hashing()
        # sort_keys=True asegura que el JSON siempre tenga el mismo orden
        tx_string = json.dumps(tx_data, sort_keys=True)
        return hashlib.sha256(tx_string.encode()).hexdigest()

    @property
    def is_coinbase(self) -> bool:
        # Verifica si es una transacción de recompensa de minería (sin inputs reales)
        return len(self.inputs) == 1 and self.inputs[0].get("txid") == "coinbase"

    def sign(self, private_key, public_key_hex):
        if self.is_coinbase:
            return  # Las transacciones coinbase no requieren firmas de la red
            
        message = self.txid.encode()
        signature = private_key.sign(message, hashfunc=hashlib.sha256).hex()
        for inp in self.inputs:
            inp["signature"] = signature
            inp["public_key"] = public_key_hex

#######################
    def verify(self, utxos) -> bool:
        # Una transaccion coinbase estructuralmente siempre es valida para el pool de UTXOs
        if self.is_coinbase:
            return True
        # Verificar que la transacción sea válida según el estado actual de UTXOs
        input_sum = 0
        
        for inp in self.inputs:
            utxo_key = f"{inp['txid']}:{inp['index']}"
            
            # Verificar que el UTXO exista (no ha sido gastado)
            if utxo_key not in utxos:
                print(f"Error: UTXO {utxo_key} no encontrado o gastado.")
                return False
                
            utxo = utxos[utxo_key]
            
            # Verificar propiedad y firma digital
            try:
                pubkey_bytes = bytes.fromhex(inp["public_key"])
                # Recrear la dirección a partir de la clave pública proporcionada
                address_from_pubkey = hashlib.sha256(pubkey_bytes).hexdigest()
                
                # Comprobamr si quien firma es el dueño del UTXO
                if address_from_pubkey != utxo["direccion"]:
                    print("Error: La clave pública no coincide con el dueño del UTXO.")
                    return False
                    
                # Verificar la firma criptográfica
                vk = ecdsa.VerifyingKey.from_string(pubkey_bytes, curve=ecdsa.SECP256k1)
                
                vk.verify(
                    bytes.fromhex(inp["signature"]),
                    self.txid.encode(),
                    hashfunc=hashlib.sha256
                )
            except ecdsa.BadSignatureError:
                print("Error crítico: La firma criptográfica es matemáticamente inválida.")
                return False
            except KeyError as e:
                print(f"Error de datos: Falta el campo {e} en la entrada de la transacción.")
                return False
            except Exception as e:
                print(f"Error inesperado en la verificación: {e}")
                return False
                
            input_sum += utxo["cantidad"]
            
        output_sum = sum(out["cantidad"] for out in self.outputs)
        
        # Verificar que los fondos de entrada sean suficientes
        if input_sum < output_sum + self.fee:
            print(f"Error: Fondos insuficientes. Entradas: {input_sum}, Salidas+Fee: {output_sum + self.fee}")
            return False
            
        return True

def update_utxos(tx, utxos):
    # Actualizar el diccionario global de UTXOs: elimina los gastados y añade los nuevos.
    
    # Eliminar los UTXOs que acabamos de gastar
    for inp in tx.inputs:
        utxo_key = f"{inp['txid']}:{inp['index']}"
        if utxo_key in utxos:
            del utxos[utxo_key]
            
    # Registrar las nuevas salidas como UTXOs disponibles
    for i, out in enumerate(tx.outputs):
        new_utxo_key = f"{tx.txid}:{i}"
        utxos[new_utxo_key] = {
            "direccion": out["direccion"],
            "cantidad": out["cantidad"]
        }