import hashlib
import secrets
import string
import datetime
import time
import os
from services.auth_service import AuthService
from services.seguridad_service import SeguridadService

class Auth:
    """Sistema de autenticación y seguridad completo"""
    
    def __init__(self, database, config):
        self.database = database
        self.config = config
        self.auth_service = AuthService(database, config)
        self.seguridad_service = SeguridadService(database, config)
        self.usuario_actual = None
        self.cuenta_actual = None
    
    def login(self, username, password):
        """Inicia sesión con validación de seguridad"""
        if self.seguridad_service.esta_bloqueado(username):
            return False, "Cuenta temporalmente bloqueada por seguridad. Intente más tarde."
        
        usuario = self.auth_service.autenticar_usuario(username, password)
        
        if usuario:
            self.seguridad_service.reiniciar_intentos_login(username)
            self.usuario_actual = usuario
            self.cuenta_actual = self.database.obtener_cuenta_por_usuario_id(usuario.id)
            
            if self.config.ucsm_deuda_automatica:
                self.database.generar_deuda_ucsm(usuario.id)
            
            return True, "Inicio de sesión exitoso"
        else:
            intentos = self.seguridad_service.incrementar_intentos_login(username)
            intentos_restantes = self.config.max_intentos_login - intentos
            
            if intentos_restantes <= 0:
                self.seguridad_service.bloquear_usuario(username)
                return False, "Cuenta bloqueada por múltiples intentos fallidos. Espere 30 minutos."
            else:
                return False, f"Credenciales incorrectas. Intentos restantes: {intentos_restantes}"
    
    def logout(self):
        """Cierra la sesión actual"""
        self.usuario_actual = None
        self.cuenta_actual = None
    
    def registrar_usuario(self, dni, username, password, confirm_password, nombre, email, telefono, fecha_nacimiento):
        """Registra un nuevo usuario con validación rigurosa"""
        exito, mensaje = self.auth_service.registrar_usuario(
            dni, username, password, confirm_password, nombre, email, telefono, fecha_nacimiento
        )
        
        if exito:
            usuario = self.database.obtener_usuario_por_username(username)
            if usuario:
                clave_unica = self._generar_y_mostrar_clave_unica(usuario.id)
                mensaje += f"\nSu clave única de seguridad es: {clave_unica}"
                mensaje += "\n⚠️  DEBE MEMORIZARLA - Solo se mostrará por 10 segundos"
                return True, mensaje
        
        return exito, mensaje
    
    def _generar_y_mostrar_clave_unica(self, usuario_id):
        """Genera y muestra una clave única temporal"""
        clave_unica = self.seguridad_service.generar_clave_unica_personal(usuario_id)
        
        print(f"\n🔐 CLAVE ÚNICA DE SEGURIDAD: {clave_unica}")
        print("⏰ La clave desaparecerá en 10 segundos...")
        
        for i in range(10, 0, -1):
            print(f"⏳ {i}...", end='\r')
            time.sleep(1)
        
        print(" " * 50, end='\r')
        print("✅ Clave única guardada. ¡Memorícela!")
        
        return clave_unica
    
    def generar_clave_unica_operacion(self):
        """Genera una clave única temporal para operaciones"""
        if not self.usuario_actual:
            return None
        
        clave = self.seguridad_service.generar_clave_unica(self.usuario_actual.id)
        
        print(f"\n🔐 CLAVE ÚNICA PARA OPERACIÓN: {clave}")
        print("⏰ Tiene 10 segundos para memorizarla...")
        
        for i in range(10, 0, -1):
            print(f"⏳ {i}...", end='\r')
            time.sleep(1)
        
        print(" " * 50, end='\r')
        print("✅ Puede continuar con la operación")
        
        return clave
    
    def validar_clave_unica(self, clave):
        """Valida una clave única"""
        if not self.usuario_actual:
            return False
        return self.seguridad_service.validar_clave_unica(self.usuario_actual.id, clave)
    
    def esta_autenticado(self):
        return self.usuario_actual is not None
    
    def get_usuario_actual(self):
        return self.usuario_actual
    
    def get_cuenta_actual(self):
        return self.cuenta_actual