import datetime
from notifications import registrar_auditoria, notificar_usuario, NotificadorEmail

class TransferenciaService:
    """Servicio para manejar transferencias entre cuentas"""
    
    def __init__(self, database, config):
        self.database = database
        self.config = config
        self.notificador = NotificadorEmail()
    
    def transferir(self, cuenta_origen, numero_cuenta_destino, monto, descripcion=""):
        """Realiza una transferencia a otra cuenta"""
        if monto <= 0:
            return False, "El monto debe ser mayor a cero"
        
        if monto > self.config.limite_transferencia_diario:
            return False, f"El monto excede el límite de transferencia diario de ${self.config.limite_transferencia_diario:.2f}"
        
        if cuenta_origen.saldo_disponible < monto:
            return False, "Saldo insuficiente para realizar la transferencia"
        
        # Buscar cuenta destino
        cuenta_destino = self._buscar_cuenta_por_numero(numero_cuenta_destino)
        if not cuenta_destino:
            return False, "Cuenta destino no encontrada"
        
        if cuenta_origen.id == cuenta_destino.id:
            return False, "No puedes transferir a tu misma cuenta"
        
        # Realizar transferencia
        nuevo_saldo_origen = cuenta_origen.saldo - monto
        nuevo_saldo_disponible_origen = cuenta_origen.saldo_disponible - monto
        nuevo_saldo_destino = cuenta_destino.saldo + monto
        nuevo_saldo_disponible_destino = cuenta_destino.saldo_disponible + monto
        
        # Actualizar saldos
        self.database.actualizar_saldo_cuenta(cuenta_origen.id, nuevo_saldo_origen, nuevo_saldo_disponible_origen)
        self.database.actualizar_saldo_cuenta(cuenta_destino.id, nuevo_saldo_destino, nuevo_saldo_disponible_destino)
        
        # Registrar transacciones
        referencia = f"TRA-{cuenta_origen.id}-{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        descripcion_origen = f"Transferencia a {numero_cuenta_destino} - {descripcion}"
        descripcion_destino = f"Transferencia de {cuenta_origen.numero_cuenta} - {descripcion}"
        
        self.database.registrar_transaccion(
            cuenta_origen.id, 'transferencia', -monto, descripcion_origen, nuevo_saldo_origen, referencia
        )
        self.database.registrar_transaccion(
            cuenta_destino.id, 'transferencia', monto, descripcion_destino, nuevo_saldo_destino, referencia
        )
        
        # Actualizar objetos
        cuenta_origen.saldo = nuevo_saldo_origen
        cuenta_origen.saldo_disponible = nuevo_saldo_disponible_origen
        
        registrar_auditoria(
            f"Transferencia - Desde: {cuenta_origen.numero_cuenta} - " +
            f"Hacia: {numero_cuenta_destino} - Monto: ${monto:.2f}"
        )
        
        notificar_usuario(f"Transferencia exitosa. Nuevo saldo: ${nuevo_saldo_origen:.2f}")
        
        # Enviar notificación por correo al usuario origen
        usuario_origen = self._obtener_usuario_por_cuenta(cuenta_origen.id)
        if usuario_origen and usuario_origen.email:
            try:
                # Crear objeto transacción para el correo
                class TransaccionTemp:
                    def __init__(self, tipo, monto, descripcion, fecha, saldo_resultante, referencia):
                        self.tipo = tipo
                        self.monto = monto
                        self.descripcion = descripcion
                        self.fecha = fecha
                        self.saldo_resultante = saldo_resultante
                        self.referencia = referencia
                
                transaccion_origen = TransaccionTemp(
                    tipo='transferencia',
                    monto=-monto,  # Monto negativo para salida
                    descripcion=descripcion_origen,
                    fecha=datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    saldo_resultante=nuevo_saldo_origen,
                    referencia=referencia
                )
                
                self.notificador.enviar_notificacion_transaccion(usuario_origen, usuario_origen.email, transaccion_origen)
                print("✅ Correo de notificación de transferencia enviado al remitente")
            except Exception as e:
                print(f"⚠️  No se pudo enviar el correo de notificación al remitente: {e}")
        
        # Enviar notificación por correo al usuario destino
        usuario_destino = self._obtener_usuario_por_cuenta(cuenta_destino.id)
        if usuario_destino and usuario_destino.email:
            try:
                class TransaccionTemp:
                    def __init__(self, tipo, monto, descripcion, fecha, saldo_resultante, referencia):
                        self.tipo = tipo
                        self.monto = monto
                        self.descripcion = descripcion
                        self.fecha = fecha
                        self.saldo_resultante = saldo_resultante
                        self.referencia = referencia
                
                transaccion_destino = TransaccionTemp(
                    tipo='transferencia',
                    monto=monto,  # Monto positivo para entrada
                    descripcion=descripcion_destino,
                    fecha=datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    saldo_resultante=nuevo_saldo_destino,
                    referencia=referencia
                )
                
                self.notificador.enviar_notificacion_transaccion(usuario_destino, usuario_destino.email, transaccion_destino)
                print("✅ Correo de notificación de transferencia enviado al destinatario")
            except Exception as e:
                print(f"⚠️  No se pudo enviar el correo de notificación al destinatario: {e}")
        
        return True, f"Transferencia exitosa. Nuevo saldo: ${nuevo_saldo_origen:.2f}"
    
    def _buscar_cuenta_por_numero(self, numero_cuenta):
        """Busca una cuenta por su número"""
        conn = self.database.conectar()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM cuentas WHERE numero_cuenta = ? AND activa = 1", (numero_cuenta,))
        row = cursor.fetchone()
        self.database.cerrar()
        
        if row:
            from models.cuenta import Cuenta
            return Cuenta(
                id=row['id'],
                usuario_id=row['usuario_id'],
                numero_cuenta=row['numero_cuenta'],
                tipo_cuenta=row['tipo_cuenta'],
                saldo=row['saldo'],
                saldo_disponible=row['saldo_disponible']
            )
        return None
    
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