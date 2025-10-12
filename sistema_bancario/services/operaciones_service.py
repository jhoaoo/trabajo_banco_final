import datetime
from notifications import registrar_auditoria, notificar_usuario, NotificadorEmail

class OperacionesService:
    """Servicio para operaciones bancarias básicas"""
    
    def __init__(self, database, config):
        self.database = database
        self.config = config
        self.notificador = NotificadorEmail()
    
    def consultar_saldo(self, cuenta):
        """Consulta el saldo de una cuenta"""
        registrar_auditoria(f"Consulta de saldo - Cuenta: {cuenta.numero_cuenta}")
        return cuenta.saldo_disponible
    
    def depositar(self, cuenta, monto, descripcion=""):
        """Realiza un depósito en la cuenta"""
        if monto <= 0:
            return False, "El monto debe ser mayor a cero"
        
        nuevo_saldo = cuenta.saldo + monto
        nuevo_saldo_disponible = cuenta.saldo_disponible + monto
        
        self.database.actualizar_saldo_cuenta(cuenta.id, nuevo_saldo, nuevo_saldo_disponible)
        
        referencia = f"DEP-{cuenta.id}-{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"
        self.database.registrar_transaccion(
            cuenta.id, 'deposito', monto, descripcion, nuevo_saldo, referencia
        )
        
        cuenta.saldo = nuevo_saldo
        cuenta.saldo_disponible = nuevo_saldo_disponible
        
        registrar_auditoria(f"Depósito - Cuenta: {cuenta.numero_cuenta} - Monto: ${monto:.2f}")
        notificar_usuario(f"Depósito exitoso. Nuevo saldo: ${nuevo_saldo:.2f}")
        
        # Enviar notificación por correo
        usuario = self._obtener_usuario_por_cuenta(cuenta.id)
        if usuario and usuario.email:
            try:
                class TransaccionTemp:
                    def __init__(self, tipo, monto, descripcion, fecha, saldo_resultante, referencia):
                        self.tipo = tipo
                        self.monto = monto
                        self.descripcion = descripcion
                        self.fecha = fecha
                        self.saldo_resultante = saldo_resultante
                        self.referencia = referencia
                
                transaccion = TransaccionTemp(
                    tipo='deposito',
                    monto=monto,
                    descripcion=descripcion,
                    fecha=datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    saldo_resultante=nuevo_saldo,
                    referencia=referencia
                )
                
                self.notificador.enviar_notificacion_transaccion(usuario, usuario.email, transaccion)
                print("✅ Correo de notificación de depósito enviado")
            except Exception as e:
                print(f"⚠️  No se pudo enviar el correo de notificación: {e}")
        
        return True, f"Depósito exitoso. Nuevo saldo: ${nuevo_saldo:.2f}"
    
    def retirar(self, cuenta, monto, descripcion=""):
        """Realiza un retiro de la cuenta"""
        if monto <= 0:
            return False, "El monto debe ser mayor a cero"
        
        if monto > self.config.limite_retiro_diario:
            return False, f"El monto excede el límite de retiro diario de ${self.config.limite_retiro_diario:.2f}"
        
        if cuenta.saldo_disponible < monto:
            return False, "Saldo insuficiente"
        
        nuevo_saldo = cuenta.saldo - monto
        nuevo_saldo_disponible = cuenta.saldo_disponible - monto
        
        self.database.actualizar_saldo_cuenta(cuenta.id, nuevo_saldo, nuevo_saldo_disponible)
        
        referencia = f"RET-{cuenta.id}-{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"
        self.database.registrar_transaccion(
            cuenta.id, 'retiro', monto, descripcion, nuevo_saldo, referencia
        )
        
        cuenta.saldo = nuevo_saldo
        cuenta.saldo_disponible = nuevo_saldo_disponible
        
        registrar_auditoria(f"Retiro - Cuenta: {cuenta.numero_cuenta} - Monto: ${monto:.2f}")
        notificar_usuario(f"Retiro exitoso. Nuevo saldo: ${nuevo_saldo:.2f}")
        
        # Enviar notificación por correo
        usuario = self._obtener_usuario_por_cuenta(cuenta.id)
        if usuario and usuario.email:
            try:
                class TransaccionTemp:
                    def __init__(self, tipo, monto, descripcion, fecha, saldo_resultante, referencia):
                        self.tipo = tipo
                        self.monto = monto
                        self.descripcion = descripcion
                        self.fecha = fecha
                        self.saldo_resultante = saldo_resultante
                        self.referencia = referencia
                
                transaccion = TransaccionTemp(
                    tipo='retiro',
                    monto=monto,
                    descripcion=descripcion,
                    fecha=datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    saldo_resultante=nuevo_saldo,
                    referencia=referencia
                )
                
                self.notificador.enviar_notificacion_transaccion(usuario, usuario.email, transaccion)
                print("✅ Correo de notificación de retiro enviado")
            except Exception as e:
                print(f"⚠️  No se pudo enviar el correo de notificación: {e}")
        
        return True, f"Retiro exitoso. Nuevo saldo: ${nuevo_saldo:.2f}"
    
    def obtener_historial(self, cuenta, limite=10):
        """Obtiene el historial de transacciones de una cuenta"""
        registrar_auditoria(f"Consulta de historial - Cuenta: {cuenta.numero_cuenta}")
        return self.database.obtener_transacciones_por_cuenta(cuenta.id, limite)
    
    def _obtener_usuario_por_cuenta(self, cuenta_id):
        """Obtiene el usuario por ID de cuenta"""
        conn = self.database.conectar()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT u.* FROM usuarios u
            JOIN cuentas c ON u.id = c.usuario_id
            WHERE c.id = ?
        ''', (cuenta_id,))
        
        row = cursor.fetchone()
        self.database.cerrar()
        
        if row:
            from models.usuario import Usuario
            return Usuario(
                id=row['id'],
                dni=row['dni'],
                username=row['username'],
                nombre=row['nombre'],
                email=row['email'],
                telefono=row['telefono']
            )
        return None