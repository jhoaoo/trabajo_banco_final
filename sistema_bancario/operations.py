from services.operaciones_service import OperacionesService
from services.transferencia_service import TransferenciaService
from services.servicios_service import ServiciosService

class Operations:
    """Clase principal para operaciones bancarias"""
    
    def __init__(self, database, config):
        self.database = database
        self.config = config
        self.operaciones_service = OperacionesService(database, config)
        self.transferencia_service = TransferenciaService(database, config)
        self.servicios_service = ServiciosService(database, config)
    
    def consultar_saldo(self, cuenta):
        return self.operaciones_service.consultar_saldo(cuenta)
    
    def depositar(self, cuenta, monto, descripcion=""):
        return self.operaciones_service.depositar(cuenta, monto, descripcion)
    
    def retirar(self, cuenta, monto, descripcion=""):
        return self.operaciones_service.retirar(cuenta, monto, descripcion)
    
    def transferir(self, cuenta_origen, cuenta_destino, monto, descripcion=""):
        return self.transferencia_service.transferir(cuenta_origen, cuenta_destino, monto, descripcion)
    
    def obtener_historial(self, cuenta, limite=10):
        return self.operaciones_service.obtener_historial(cuenta, limite)
    
    def pagar_servicio(self, cuenta, codigo_servicio, monto=None):
        return self.servicios_service.pagar_servicio(cuenta, codigo_servicio, monto)
    
    def obtener_servicios(self):
        return self.servicios_service.obtener_servicios()
    
    def obtener_deudas(self, usuario_id):
        return self.servicios_service.obtener_deudas(usuario_id)