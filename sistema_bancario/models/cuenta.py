class Cuenta:
    """Modelo que representa una cuenta bancaria"""
    
    def __init__(self, id=None, usuario_id=None, numero_cuenta=None, tipo_cuenta='ahorros', 
                 saldo=0.0, saldo_disponible=0.0):
        self.id = id
        self.usuario_id = usuario_id
        self.numero_cuenta = numero_cuenta
        self.tipo_cuenta = tipo_cuenta
        self.saldo = saldo
        self.saldo_disponible = saldo_disponible
    
    def __str__(self):
        return f"Cuenta: {self.numero_cuenta} - Saldo: ${self.saldo:.2f}"
    
    def to_dict(self):
        return {
            'id': self.id,
            'usuario_id': self.usuario_id,
            'numero_cuenta': self.numero_cuenta,
            'tipo_cuenta': self.tipo_cuenta,
            'saldo': self.saldo,
            'saldo_disponible': self.saldo_disponible
        }