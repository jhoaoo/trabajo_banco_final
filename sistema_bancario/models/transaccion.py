class Transaccion:
    """Modelo que representa una transacción bancaria"""
    
    def __init__(self, id=None, cuenta_id=None, tipo=None, monto=0.0, 
                 descripcion=None, fecha=None, saldo_resultante=0.0, referencia=None):
        self.id = id
        self.cuenta_id = cuenta_id
        self.tipo = tipo
        self.monto = monto
        self.descripcion = descripcion
        self.fecha = fecha
        self.saldo_resultante = saldo_resultante
        self.referencia = referencia
    
    def __str__(self):
        return f"{self.tipo.upper()}: ${self.monto:.2f} - {self.descripcion}"
    
    def to_dict(self):
        return {
            'id': self.id,
            'cuenta_id': self.cuenta_id,
            'tipo': self.tipo,
            'monto': self.monto,
            'descripcion': self.descripcion,
            'fecha': self.fecha,
            'saldo_resultante': self.saldo_resultante,
            'referencia': self.referencia
        }