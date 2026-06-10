import ecdsa
import hashlib

class Wallet:
    def __init__(self):
        # Generación de clave privada usando curva elíptica secp256k1
        self._private_key = ecdsa.SigningKey.generate(curve=ecdsa.SECP256k1)
        
        # Clave pública a partir de la privada
        self._public_key = self._private_key.get_verifying_key()
        
    @property
    def private_key(self):
        # Retorna objeto de clave privada para futuras firmas 
        return self._private_key
        
    @property
    def public_key(self):
        # Retorna objeto de clave pública para verificaciones 
        return self._public_key

    @property
    def private_key_hex(self) -> str:
        # Devuelve clave privada en hexadecimal
        return self._private_key.to_string().hex()

    @property
    def public_key_bytes(self) -> bytes:
        # Devuelve clave pública en bytes
        return self._public_key.to_string()

    @property
    def public_key_hex(self) -> str:
        # Devuelve clave pública en hexadecimal
        return self._public_key.to_string().hex()

    @property
    def address(self) -> str:
        # Se genera la dirección del usuario y se define como el hash SHA-256 de la clave pública.
        public_key_bytes = self.public_key_bytes
        # Aplicar SHA-256 a los bytes de la clave pública
        address_hash = hashlib.sha256(public_key_bytes).hexdigest()
        return address_hash