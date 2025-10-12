import os
import sys
from auth import Auth
from menus import MenuPrincipal
from config import Config
from database import Database
from operations import Operations

def main():
    """Función principal que inicia el sistema bancario Perú"""
    print("=== SISTEMA BANCARIO PERU ===")
    
    try:
        # Inicializar configuración
        config = Config()
        print("✅ Configuración cargada")
        
        # Inicializar base de datos
        database = Database(config)
        print("🔄 Inicializando base de datos...")
        
        if not database.inicializar_db():
            print("❌ Error: No se pudo inicializar la base de datos")
            input("Presione Enter para salir...")
            return
            
        print("✅ Base de datos inicializada correctamente")
        
        # Inicializar autenticación y operaciones
        auth = Auth(database, config)
        operations = Operations(database, config)
        print("✅ Módulos principales inicializados")
        
        # Mostrar menú principal
        menu_principal = MenuPrincipal(auth, database, config)
        menu_principal.mostrar()
        
    except Exception as e:
        print(f"❌ Error inicializando el sistema: {e}")
        print("💡 Posibles soluciones:")
        print("1. Verificar que todos los archivos estén presentes")
        print("2. Eliminar el archivo 'banco_peru.db' y reiniciar")
        print("3. Verificar permisos de escritura")
        input("Presione Enter para salir...")

if __name__ == "__main__":
    main()