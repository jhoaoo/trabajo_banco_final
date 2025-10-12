import hashlib
import re
import datetime
from notifications import NotificadorEmail

class AuthService:
    """Servicio de autenticación con validación rigurosa"""
    
    def __init__(self, database, config):
        self.database = database
        self.config = config
        self.notificador = NotificadorEmail()
    
    def _hash_password(self, password):
        """Hashea una contraseña usando SHA-256"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def _validar_password(self, password):
        """Valida que la contraseña cumpla con los requisitos de seguridad"""
        if len(password) < 12:
            return False, "La contraseña debe tener al menos 12 caracteres"
        
        if not re.search(r"[A-Z]", password):
            return False, "La contraseña debe contener al menos una mayúscula"
        
        if not re.search(r"[a-z]", password):
            return False, "La contraseña debe contener al menos una minúscula"
        
        if not re.search(r"\d", password):
            return False, "La contraseña debe contener al menos un número"
        
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
            return False, "La contraseña debe contener al menos un carácter especial"
        
        return True, "Contraseña válida"
    
    def _validar_dni(self, dni):
        """Valida que el DNI sea peruano válido (8 dígitos)"""
        return len(dni) == 8 and dni.isdigit()
    
    def _validar_email(self, email):
        """Valida formato de email"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    def _validar_telefono(self, telefono):
        """Valida número de teléfono peruano (9 dígitos)"""
        return len(telefono) == 9 and telefono.isdigit() and telefono.startswith('9')
    
    def _calcular_edad(self, fecha_nacimiento):
        """Calcula la edad a partir de la fecha de nacimiento"""
        try:
            hoy = datetime.datetime.now().date()
            nacimiento = datetime.datetime.strptime(fecha_nacimiento, '%Y-%m-%d').date()
            edad = hoy.year - nacimiento.year - ((hoy.month, hoy.day) < (nacimiento.month, nacimiento.day))
            return edad
        except ValueError:
            return 0
    
    def autenticar_usuario(self, username, password):
        """Autentica un usuario con username y password"""
        if not username or not password:
            return None
            
        usuario = self.database.obtener_usuario_por_username(username)
        
        if usuario and usuario.password == self._hash_password(password):
            return usuario
        return None
    
    def registrar_usuario(self, dni, username, password, confirm_password, nombre, email, telefono, fecha_nacimiento):
        """Registra un nuevo usuario con validaciones completas y envía correo"""
        # Validaciones básicas
        if not all([dni, username, password, confirm_password, nombre, email, telefono, fecha_nacimiento]):
            return False, "Todos los campos son obligatorios"
        
        # Validar DNI
        if not self._validar_dni(dni):
            return False, "DNI debe tener 8 dígitos numéricos"
        
        # Validar contraseña
        valido, mensaje = self._validar_password(password)
        if not valido:
            return False, mensaje
        
        if password != confirm_password:
            return False, "Las contraseñas no coinciden"
        
        # Validar email
        if not self._validar_email(email):
            return False, "Formato de email inválido"
        
        # Validar teléfono
        if not self._validar_telefono(telefono):
            return False, "Teléfono debe tener 9 dígitos y comenzar con 9"
        
        # Validar edad (mayor de 18 años)
        try:
            edad = self._calcular_edad(fecha_nacimiento)
            if edad < 18:
                return False, "Debes ser mayor de 18 años para registrarte"
        except ValueError:
            return False, "Formato de fecha inválido (YYYY-MM-DD)"
        
        # Verificar si el DNI ya existe
        if self.database.obtener_usuario_por_dni(dni):
            return False, "El DNI ya está registrado"
        
        # Verificar si el username ya existe
        if self.database.obtener_usuario_por_username(username):
            return False, "El nombre de usuario ya existe"
        
        # Hash de la contraseña
        password_hash = self._hash_password(password)
        
        # Crear usuario
        try:
            usuario_id = self.database.crear_usuario(
                dni, username, password_hash, nombre, email, telefono, fecha_nacimiento
            )
            
            if usuario_id:
                # Obtener el usuario y cuenta creados para enviar correo
                usuario = self.database.obtener_usuario_por_username(username)
                cuenta = self.database.obtener_cuenta_por_usuario_id(usuario_id)
                
                # Enviar correo de bienvenida
                if usuario and cuenta:
                    try:
                        self.notificador.enviar_notificacion_registro(usuario, cuenta)
                        print("✅ Correo de bienvenida enviado exitosamente")
                    except Exception as e:
                        print(f"⚠️  No se pudo enviar el correo de bienvenida: {e}")
                
                return True, "Usuario registrado exitosamente. Ya puede iniciar sesión."
            else:
                return False, "Error al registrar el usuario"
        except Exception as e:
            return False, f"Error en el registro: {str(e)}"