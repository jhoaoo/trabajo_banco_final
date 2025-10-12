import os
import json
from datetime import datetime

class Config:
    """Configuración centralizada del sistema bancario Perú"""
    
    def __init__(self):
        self.db_path = "banco_peru.db"
        self.saldo_inicial = 100.0
        self.limite_retiro_diario = 2000.0
        self.limite_transferencia_diario = 5000.0
        self.max_intentos_login = 3
        self.archivo_auditoria = "auditoria.log"
        self.tiempo_bloqueo_minutos = 30
        
        # Configuración de servicios arequipeños
        self.servicios_arequipa = {
            'SEAL': {'nombre': 'Servicio de Agua Potable de Arequipa', 'costo_fijo': 45.50},
            'SEDAPAR': {'nombre': 'Servicio de Alcantarillado', 'costo_fijo': 35.00},
            'UCSM': {'nombre': 'Universidad Católica de Santa María', 'costo_mensual': 975.00},
            'UNSA': {'nombre': 'Universidad Nacional de San Agustín', 'costo_semestre': 2500.00},
            'LUZ_DEL_SUR': {'nombre': 'Empresa Eléctrica', 'costo_variable': True},
            'AUTODEMA': {'nombre': 'Autoridad Autónoma de Majes', 'costo_fijo': 80.00}
        }
        
        # Configuración UCSM
        self.ucsm_deuda_automatica = True
        self.ucsm_monto_mensual = 975.00
        self.dia_generacion_deuda = 5  # Día del mes para generar deuda
        
        # Configuración seguridad
        self.longitud_clave_unica = 6
        self.vigencia_clave_minutos = 10
        
    def get_db_connection_string(self):
        return f"sqlite:///{self.db_path}"
    
    def cargar_config_email(self):
        """Carga la configuración de email desde archivo JSON"""
        try:
            with open('config_email.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            # Configuración por defecto
            return {
                "smtp_server": "smtp.gmail.com",
                "smtp_port": 587,
                "sender_email": "tu_email@gmail.com",
                "sender_password": "tu_contraseña_de_aplicacion",
                "use_tls": True
            }