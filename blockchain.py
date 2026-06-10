import hashlib
import json
import time

class Block:
    def __init__(self, index, transactions, prev_hash, nonce=0):
        self.index = index
        self.timestamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        self.transactions = transactions  # Lista de objetos Transaction
        self.prev_hash = prev_hash
        self.nonce = nonce
        self.hash = self.calculate_hash()

    def to_dict(self) -> dict:
        # Convierte el bloque en un diccionario estructurado para JSON
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            # Convertircada objeto transacción a su formato nativo de diccionario
            "transactions": [
                {
                    "inputs": tx.inputs,
                    "outputs": tx.outputs,
                    "fee": tx.fee,
                    "txid": tx.txid
                } for tx in self.transactions
            ],
            "prev_hash": self.prev_hash,
            "nonce": self.nonce
        }

    def calculate_hash(self) -> str:
        # Genera el hash SHA-256 único del contenido del bloque
        block_data = self.to_dict()
        # Ordenar las llaves para que el string JSON sea siempre idéntico
        block_string = json.dumps(block_data, sort_keys=True)
        return hashlib.sha256(block_string.encode()).hexdigest()

    def mine_block(self, difficulty):
        #Implementación de Prueba de Trabajo (PoW).
        #Modifica el nonce hasta conseguir que el hash empiece con 'difficulty' ceros.
        
        target = "0" * difficulty
        print(f"⛏️  Minando Bloque #{self.index}... (Buscando dificultad: {difficulty} ceros)")
        start_time = time.time()
        
        while self.hash[:difficulty] != target:
            self.nonce += 1
            self.hash = self.calculate_hash()
            
        end_time = time.time()
        print(f"Bloque #{self.index} minado con éxito!")
        print(f"   Nonce encontrado : {self.nonce}")
        print(f"   Tiempo requerido : {end_time - start_time:.4f} segundos")
        print(f"   Hash resultante  : {self.hash}\n")        

class Blockchain:
    def __init__(self, difficulty=4):
        self.chain = []
        self.difficulty = difficulty # Ceros al inicio del hash

    def get_latest_block(self) -> Block:
        # Devuelve el último bloque de la cadena
        return self.chain[-1] if self.chain else None

    def add_block(self, new_block):
        # Une un nuevo bloque a la cadena asegurando el enlace de hashes
        if len(self.chain) > 0:
            new_block.prev_hash = self.get_latest_block().hash
        else:
            # Si es el bloque génesis y no se especificó hash anterior
            if not new_block.prev_hash:
                new_block.prev_hash = "0" * 64
                
        # Si el bloque no está debidamente minado, ejecutamos la Prueba de Trabajo
        if new_block.hash[:self.difficulty] != "0" * self.difficulty:
            new_block.mine_block(self.difficulty)
            
        self.chain.append(new_block)        

    def is_chain_valid(self) -> bool:
        # Verificar la integridad de toda la blockchain.
        # Cualquier intento de alteración romperá los hashes en cadena.
        
        for i in range(1, len(self.chain)):
            current_block = self.chain[i]
            prev_block = self.chain[i-1]

            # 1) Verificar que el contenido del bloque actual no haya cambiado
            if current_block.hash != current_block.calculate_hash():
                print(f"Integridad rota: El contenido del Bloque #{current_block.index} fue modificado.")
                return False

            # 2) Verificar el enlace cronológico (este es el consejo)
            if current_block.prev_hash != prev_block.hash:
                print(f"Enlace roto: El Bloque #{current_block.index} apunta a un hash anterior incorrecto.")
                return False

        return True