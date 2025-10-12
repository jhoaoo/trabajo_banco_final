import secrets
import string
import datetime
import hashlib

class SeguridadService:
    """Servicio de seguridad y claves únicas completo"""
    
    def __init__(self, database, config):
        self.database = database
        self.config = config
    
    def generar_clave_unica_personal(self, usuario_id):
        """Genera una clave única personal permanente"""
        clave = ''.join(secrets.choice(string.digits) for _ in range(self.config.longitud_clave_unica))
        clave_hash = hashlib.sha256(clave.encode()).hexdigest()
        
        conn = self.database.conectar()
        cursor = conn.cursor()
        
        cursor.execute(
            "UPDATE usuarios SET clave_unica = ? WHERE id = ?",
            (clave_hash, usuario_id)
        )
        
        conn.commit()
        self.database.cerrar()
        
        return clave
    
    def generar_clave_unica(self, usuario_id):
        """Genera una clave única temporal"""
        clave = ''.join(secrets.choice(string.digits) for _ in range(self.config.longitud_clave_unica))
        expiracion = datetime.datetime.now() + datetime.timedelta(minutes=self.config.vigencia_clave_minutos)
        
        conn = self.database.conectar()
        cursor = conn.cursor()
        
        cursor.execute(
            "UPDATE usuarios SET clave_unica_temporal = ?, clave_unica_expiracion = ? WHERE id = ?",
            (clave, expiracion, usuario_id)
        )
        
        conn.commit()
        self.database.cerrar()
        
        return clave
    
    def validar_clave_unica(self, usuario_id, clave):
        """Valida una clave única (temporal o permanente)"""
        conn = self.database.conectar()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT clave_unica, clave_unica_temporal, clave_unica_expiracion FROM usuarios WHERE id = ?",
            (usuario_id,)
        )
        
        resultado = cursor.fetchone()
        
        if not resultado:
            self.database.cerrar()
            return False
        
        # Verificar clave temporal
        if resultado['clave_unica_temporal']:
            clave_temporal = resultado['clave_unica_temporal']
            expiracion = datetime.datetime.fromisoformat(resultado['clave_unica_expiracion'])
            
            cursor.execute(
                "UPDATE usuarios SET clave_unica_temporal = NULL, clave_unica_expiracion = NULL WHERE id = ?",
                (usuario_id,)
            )
            conn.commit()
            
            if clave == clave_temporal and datetime.datetime.now() < expiracion:
                self.database.cerrar()
                return True
        
        # Verificar clave permanente
        if resultado['clave_unica']:
            clave_hash_guardada = resultado['clave_unica']
            clave_hash_ingresada = hashlib.sha256(clave.encode()).hexdigest()
            
            self.database.cerrar()
            return clave_hash_ingresada == clave_hash_guardada
        
        self.database.cerrar()
        return False
    
    def incrementar_intentos_login(self, username):
        """Incrementa los intentos fallidos de login"""
        conn = self.database.conectar()
        cursor = conn.cursor()
        
        cursor.execute(
            "UPDATE usuarios SET intentos_login = intentos_login + 1 WHERE username = ?",
            (username,)
        )
        
        cursor.execute("SELECT intentos_login FROM usuarios WHERE username = ?", (username,))
        intentos = cursor.fetchone()['intentos_login']
        
        conn.commit()
        self.database.cerrar()
        
        return intentos
    
    def reiniciar_intentos_login(self, username):
        """Reinicia los intentos fallidos de login"""
        conn = self.database.conectar()
        cursor = conn.cursor()
        
        cursor.execute(
            "UPDATE usuarios SET intentos_login = 0, bloqueado_hasta = NULL WHERE username = ?",
            (username,)
        )
        
        conn.commit()
        self.database.cerrar()
    
    def bloquear_usuario(self, username):
        """Bloquea un usuario por tiempo determinado"""
        bloqueado_hasta = datetime.datetime.now() + datetime.timedelta(minutes=self.config.tiempo_bloqueo_minutos)
        
        conn = self.database.conectar()
        cursor = conn.cursor()
        
        cursor.execute(
            "UPDATE usuarios SET bloqueado_hasta = ? WHERE username = ?",
            (bloqueado_hasta, username)
        )
        
        conn.commit()
        self.database.cerrar()
    
    def esta_bloqueado(self, username):
        """Verifica si un usuario está bloqueado"""
        conn = self.database.conectar()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT bloqueado_hasta FROM usuarios WHERE username = ?",
            (username,)
        )
        
        resultado = cursor.fetchone()
        self.database.cerrar()
        
        if not resultado or not resultado['bloqueado_hasta']:
            return False
        
        bloqueado_hasta = datetime.datetime.fromisoformat(resultado['bloqueado_hasta'])
        return datetime.datetime.now() < bloqueado_hasta