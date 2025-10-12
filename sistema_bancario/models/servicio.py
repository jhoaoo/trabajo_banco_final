class Servicio:
    """Modelo que representa un servicio disponible"""
    
    def __init__(self, id=None, codigo=None, nombre=None, tipo=None, costo=0.0, activo=True):
        self.id = id
        self.codigo = codigo
        self.nombre = nombre
        self.tipo = tipo
        self.costo = costo
        self.activo = activo
    
    def __str__(self):
        return f"{self.nombre} ({self.codigo}) - ${self.costo:.2f}"
    
    def to_dict(self):
        return {
            'id': self.id,
            'codigo': self.codigo,
            'nombre': self.nombre,
            'tipo': self.tipo,
            'costo': self.costo
        }