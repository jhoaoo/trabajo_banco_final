class Usuario:
    """Modelo que representa un usuario del sistema"""
    
    def __init__(self, id=None, dni=None, username=None, password=None, nombre=None, 
                 email=None, telefono=None, fecha_nacimiento=None, intentos_login=0, 
                 bloqueado_hasta=None):
        self.id = id
        self.dni = dni
        self.username = username
        self.password = password
        self.nombre = nombre
        self.email = email
        self.telefono = telefono
        self.fecha_nacimiento = fecha_nacimiento
        self.intentos_login = intentos_login
        self.bloqueado_hasta = bloqueado_hasta
    
    def __str__(self):
        return f"Usuario: {self.nombre} ({self.username})"
    
    def to_dict(self):
        return {
            'id': self.id,
            'dni': self.dni,
            'username': self.username,
            'nombre': self.nombre,
            'email': self.email,
            'telefono': self.telefono
        }