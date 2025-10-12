import datetime
from notifications import registrar_auditoria, notificar_usuario, NotificadorEmail

class ServiciosService:
    """Servicio para manejar pagos de servicios arequipeños"""
    
    def __init__(self, database, config):
        self.database = database
        self.config = config
        self.notificador = NotificadorEmail()
    
    def obtener_servicios(self):
        """Obtiene la lista de servicios disponibles"""
        conn = self.database.conectar()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM servicios WHERE activo = 1 ORDER BY nombre")
        rows = cursor.fetchall()
        self.database.cerrar()
        
        servicios = []
        for row in rows:
            servicios.append({
                'id': row['id'],
                'codigo': row['codigo'],
                'nombre': row['nombre'],
                'tipo': row['tipo'],
                'costo': row['costo']
            })
        return servicios
    
    def obtener_deudas(self, usuario_id):
        """Obtiene las deudas pendientes del usuario"""
        return self.database.obtener_deudas_usuario(usuario_id)
    
    def pagar_servicio(self, cuenta, codigo_servicio, monto=None):
        """Realiza el pago de un servicio"""
        # Obtener información del servicio
        servicio = self._obtener_servicio_por_codigo(codigo_servicio)
        if not servicio:
            return False, "Servicio no encontrado"
        
        # Determinar monto a pagar
        if monto is None:
            if servicio['tipo'] == 'variable':
                return False, "Este servicio requiere especificar el monto a pagar"
            monto = servicio['costo']
        
        if monto <= 0:
            return False, "El monto debe ser mayor a cero"
        
        # Verificar saldo suficiente
        if cuenta.saldo_disponible < monto:
            return False, "Saldo insuficiente para realizar el pago"
        
        # Procesar pago
        nuevo_saldo = cuenta.saldo - monto
        nuevo_saldo_disponible = cuenta.saldo_disponible - monto
        
        self.database.actualizar_saldo_cuenta(cuenta.id, nuevo_saldo, nuevo_saldo_disponible)
        
        # Registrar transacción
        referencia = f"PAG-{codigo_servicio}-{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"
        descripcion = f"Pago de servicio {servicio['nombre']}"
        
        self.database.registrar_transaccion(
            cuenta.id, 'pago_servicio', monto, descripcion, nuevo_saldo, referencia
        )
        
        # Si es UCSM, marcar deuda como pagada si existe
        if codigo_servicio == 'UCSM':
            self._marcar_deuda_ucsm_pagada(cuenta.usuario_id, referencia)
        
        # Actualizar objeto cuenta
        cuenta.saldo = nuevo_saldo
        cuenta.saldo_disponible = nuevo_saldo_disponible
        
        registrar_auditoria(f"Pago servicio - Cuenta: {cuenta.numero_cuenta} - Servicio: {codigo_servicio} - Monto: ${monto:.2f}")
        notificar_usuario(f"Pago de {servicio['nombre']} exitoso. Nuevo saldo: ${nuevo_saldo:.2f}")
        
        # Enviar notificación por correo
        usuario = self._obtener_usuario_por_cuenta(cuenta.id)
        if usuario and usuario.email:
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
                
                transaccion = TransaccionTemp(
                    tipo='pago_servicio',
                    monto=monto,
                    descripcion=descripcion,
                    fecha=datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    saldo_resultante=nuevo_saldo,
                    referencia=referencia
                )
                
                self.notificador.enviar_notificacion_transaccion(usuario, usuario.email, transaccion)
                print("✅ Correo de notificación de pago enviado")
            except Exception as e:
                print(f"⚠️  No se pudo enviar el correo de notificación: {e}")
        
        return True, f"Pago de {servicio['nombre']} exitoso. Referencia: {referencia}"
    
    def _obtener_servicio_por_codigo(self, codigo):
        """Obtiene un servicio por su código"""
        conn = self.database.conectar()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM servicios WHERE codigo = ? AND activo = 1", (codigo,))
        row = cursor.fetchone()
        self.database.cerrar()
        
        if row:
            return {
                'id': row['id'],
                'codigo': row['codigo'],
                'nombre': row['nombre'],
                'tipo': row['tipo'],
                'costo': row['costo']
            }
        return None
    
    def _marcar_deuda_ucsm_pagada(self, usuario_id, referencia_pago):
        """Marca la deuda UCSM más reciente como pagada"""
        deudas = self.database.obtener_deudas_usuario(usuario_id)
        deudas_ucsm = [d for d in deudas if d.servicio_codigo == 'UCSM']
        
        if deudas_ucsm:
            deuda_mas_reciente = max(deudas_ucsm, key=lambda x: x.fecha_generacion)
            self.database.marcar_deuda_pagada(deuda_mas_reciente.id, referencia_pago)
    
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