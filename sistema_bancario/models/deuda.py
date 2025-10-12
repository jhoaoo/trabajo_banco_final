class Deuda:
    """Modelo que representa una deuda pendiente"""
    
    def __init__(self, id=None, usuario_id=None, servicio_id=None, servicio_nombre=None,
                 servicio_codigo=None, monto=0.0, descripcion=None, fecha_vencimiento=None,
                 fecha_generacion=None, pagada=False, referencia_pago=None):
        self.id = id
        self.usuario_id = usuario_id
        self.servicio_id = servicio_id
        self.servicio_nombre = servicio_nombre
        self.servicio_codigo = servicio_codigo
        self.monto = monto
        self.descripcion = descripcion
        self.fecha_vencimiento = fecha_vencimiento
        self.fecha_generacion = fecha_generacion
        self.pagada = pagada
        self.referencia_pago = referencia_pago
    
    def __str__(self):
        return f"{self.servicio_nombre}: ${self.monto:.2f} - Vence: {self.fecha_vencimiento}"
    
    def to_dict(self):
        return {
            'id': self.id,
            'usuario_id': self.usuario_id,
            'servicio_nombre': self.servicio_nombre,
            'servicio_codigo': self.servicio_codigo,
            'monto': self.monto,
            'descripcion': self.descripcion,
            'fecha_vencimiento': self.fecha_vencimiento,
            'pagada': self.pagada,
            'referencia_pago': self.referencia_pago
        }