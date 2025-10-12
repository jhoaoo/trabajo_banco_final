from services.operaciones_service import OperacionesService
from services.transferencia_service import TransferenciaService
from services.servicios_service import ServiciosService
from notifications import mostrar_alerta, registrar_auditoria
import datetime

class MenuPrincipal:
    """Menú principal del sistema bancario Perú"""
    
    def __init__(self, auth, database, config):
        self.auth = auth
        self.database = database
        self.config = config
        self.operaciones_service = OperacionesService(database, config)
        self.transferencia_service = TransferenciaService(database, config)
        self.servicios_service = ServiciosService(database, config)
    
    def mostrar(self):
        """Muestra el menú principal"""
        while True:
            if not self.auth.esta_autenticado():
                self._mostrar_menu_no_autenticado()
            else:
                self._mostrar_menu_autenticado()
    
    def _mostrar_menu_no_autenticado(self):
        """Muestra el menú cuando no hay usuario autenticado"""
        print("\n" + "="*50)
        print("           SISTEMA BANCARIO PERU")
        print("="*50)
        print("1. Iniciar Sesion")
        print("2. Registrarse")
        print("3. Salir")
        print("-"*50)
        
        opcion = self._solicitar_opcion("Seleccione una opcion: ", ["1", "2", "3"])
        
        if opcion == "1":
            self._iniciar_sesion()
        elif opcion == "2":
            self._registrarse()
        elif opcion == "3":
            print("Gracias por usar nuestro sistema bancario.")
            exit()
    
    def _mostrar_menu_autenticado(self):
        """Muestra el menú cuando hay usuario autenticado"""
        usuario = self.auth.get_usuario_actual()
        cuenta = self.auth.get_cuenta_actual()
        
        print(f"\n" + "="*60)
        print(f"    BIENVENIDO/A, {usuario.nombre.upper()}")
        print("="*60)
        print(f"Cuenta: {cuenta.numero_cuenta}")
        print(f"Saldo disponible: ${cuenta.saldo_disponible:.2f}")
        print("-"*60)
        print("1. Consultar Saldo")
        print("2. Realizar Deposito")
        print("3. Realizar Retiro") 
        print("4. Realizar Transferencia")
        print("5. Pagar Servicios")
        print("6. Ver Historial de Transacciones")
        print("7. Ver Deudas Pendientes")
        print("8. Reportes y Metas de Ahorro")  # NUEVA OPCIÓN
        print("9. Cerrar Sesion")
        print("-"*60)
        
        opcion = self._solicitar_opcion("Seleccione una opcion: ", 
                                    ["1", "2", "3", "4", "5", "6", "7", "8", "9"])
        
        if opcion == "1":
            self._consultar_saldo()
        elif opcion == "2":
            self._realizar_deposito()
        elif opcion == "3":
            self._realizar_retiro()
        elif opcion == "4":
            self._realizar_transferencia()
        elif opcion == "5":
            self._pagar_servicios()
        elif opcion == "6":
            self._ver_historial()
        elif opcion == "7":
            self._ver_deudas()
        elif opcion == "8":  
            self._mostrar_reportes_ahorro()
        elif opcion == "9":
            self._cerrar_sesion()

    def _mostrar_reportes_ahorro(self):
        """Muestra reportes y metas de ahorro"""
        from services.reportes_service import ReportesService
        
        print("\n=== REPORTES Y METAS DE AHORRO ===")
        print("1. Generar Reporte Completo (CSV + Gráficos)")
        print("2. Ver Análisis de Metas de Ahorro")
        print("3. Volver al Menú Principal")
        
        opcion = self._solicitar_opcion("Seleccione una opción: ", ["1", "2", "3"])
        
        reportes_service = ReportesService(self.database, self.config)
        usuario = self.auth.get_usuario_actual()
        
        if opcion == "1":
            print("\nGenerando reporte completo...")
            exito, mensaje = reportes_service.generar_reporte_completo(usuario.id)
            if exito:
                mostrar_alerta(mensaje, "exito")
            else:
                mostrar_alerta(mensaje, "error")
        
        elif opcion == "2":
            print("\nAnalizando metas de ahorro...")
            analisis = reportes_service.mostrar_metas_ahorro(usuario.id)
            print(analisis)
        
        input("\nPresione Enter para continuar...")
        
    def _solicitar_opcion(self, mensaje, opciones_validas):
            """Solicita una opción con manejo de errores"""
            while True:
                try:
                    opcion = input(mensaje).strip()
                    if opcion in opciones_validas:
                        return opcion
                    else:
                        mostrar_alerta("Opcion invalida. Intente nuevamente.", "error")
                except KeyboardInterrupt:
                    print("\n\nOperacion cancelada por el usuario.")
                    exit()
                except Exception as e:
                    mostrar_alerta(f"Error: {str(e)}", "error")
    
    def _solicitar_dato(self, mensaje, tipo="texto", validar_func=None):
        """Solicita un dato con manejo de errores"""
        while True:
            try:
                dato = input(mensaje).strip()
                
                if not dato:
                    mostrar_alerta("Este campo es obligatorio.", "error")
                    continue
                
                # Validaciones de tipo
                if tipo == "numero":
                    try:
                        dato = float(dato)
                        if dato <= 0:
                            mostrar_alerta("El valor debe ser mayor a cero.", "error")
                            continue
                    except ValueError:
                        mostrar_alerta("Debe ingresar un numero valido.", "error")
                        continue
                
                # Validación personalizada
                if validar_func and not validar_func(dato):
                    continue
                
                return dato
                
            except KeyboardInterrupt:
                print("\n\nOperacion cancelada por el usuario.")
                return None
            except Exception as e:
                mostrar_alerta(f"Error: {str(e)}", "error")
    
    def _iniciar_sesion(self):
        """Maneja el proceso de inicio de sesión con reintentos"""
        print("\n--- INICIAR SESION ---")
        
        intentos = 0
        while intentos < self.config.max_intentos_login:
            username = self._solicitar_dato("Usuario: ")
            if username is None: return
            
            password = self._solicitar_dato("Contraseña: ")
            if password is None: return
            
            exito, mensaje = self.auth.login(username, password)
            
            if exito:
                usuario = self.auth.get_usuario_actual()
                mostrar_alerta(mensaje, "exito")
                registrar_auditoria(f"Inicio de sesion exitoso - Usuario: {username}")
                return
            else:
                mostrar_alerta(mensaje, "error")
                intentos += 1
                
                if intentos < self.config.max_intentos_login:
                    print(f"Intento {intentos} de {self.config.max_intentos_login}")
        
        mostrar_alerta("Demasiados intentos fallidos. Regresando al menu principal.", "error")
    
    def _registrarse(self):
        """Maneja el proceso de registro de usuario"""
        print("\n--- REGISTRARSE ---")
        print("Complete la siguiente informacion:")
        
        dni = self._solicitar_dato("DNI (8 digitos): ", validar_func=lambda x: len(x) == 8 and x.isdigit())
        if dni is None: return
        
        username = self._solicitar_dato("Usuario: ")
        if username is None: return
        
        password = self._solicitar_dato("Contraseña (min. 12 caracteres): ")
        if password is None: return
        
        confirm_password = self._solicitar_dato("Confirmar contraseña: ")
        if confirm_password is None: return
        
        nombre = self._solicitar_dato("Nombre completo: ")
        if nombre is None: return
        
        email = self._solicitar_dato("Email: ")
        if email is None: return
        
        telefono = self._solicitar_dato("Telefono (9 digitos): ", validar_func=lambda x: len(x) == 9 and x.isdigit() and x.startswith('9'))
        if telefono is None: return
        
        fecha_nacimiento = self._solicitar_dato("Fecha de nacimiento (YYYY-MM-DD): ")
        if fecha_nacimiento is None: return
        
        exito, mensaje = self.auth.registrar_usuario(
            dni, username, password, confirm_password, nombre, email, telefono, fecha_nacimiento
        )
        
        if exito:
            mostrar_alerta(mensaje, "exito")
            registrar_auditoria(f"Registro exitoso - Usuario: {username}")
            
            # Pausa para que el usuario pueda memorizar la clave
            input("\nPresione Enter cuando haya memorizado la clave única...")
        else:
            mostrar_alerta(mensaje, "error")
            registrar_auditoria(f"Registro fallido - Usuario: {username}")
    def _consultar_saldo(self):
        """Consulta el saldo actual"""
        cuenta = self.auth.get_cuenta_actual()
        saldo = self.operaciones_service.consultar_saldo(cuenta)
        print(f"\n--- SALDO ACTUAL ---")
        print(f"Cuenta: {cuenta.numero_cuenta}")
        print(f"Saldo disponible: ${saldo:.2f}")
        input("\nPresione Enter para continuar...")
    
    def _realizar_deposito(self):
        """Realiza un depósito"""
        print("\n--- REALIZAR DEPOSITO ---")
        try:
            monto = float(input("Monto a depositar: $"))
            descripcion = input("Descripcion (opcional): ").strip()
            
            cuenta = self.auth.get_cuenta_actual()
            exito, mensaje = self.operaciones_service.depositar(cuenta, monto, descripcion)
            
            if exito:
                mostrar_alerta(mensaje, "exito")
            else:
                mostrar_alerta(mensaje, "error")
        except ValueError:
            mostrar_alerta("El monto debe ser un numero valido", "error")
        
        input("\nPresione Enter para continuar...")
    
    def _realizar_retiro(self):
        """Realiza un retiro"""
        print("\n--- REALIZAR RETIRO ---")
        try:
            monto = float(input("Monto a retirar: $"))
            descripcion = input("Descripcion (opcional): ").strip()
            
            cuenta = self.auth.get_cuenta_actual()
            exito, mensaje = self.operaciones_service.retirar(cuenta, monto, descripcion)
            
            if exito:
                mostrar_alerta(mensaje, "exito")
            else:
                mostrar_alerta(mensaje, "error")
        except ValueError:
            mostrar_alerta("El monto debe ser un numero valido", "error")
        
        input("\nPresione Enter para continuar...")
    
    def _realizar_transferencia(self):
        """Realiza una transferencia"""
        print("\n--- REALIZAR TRANSFERENCIA ---")
        try:
            cuenta_destino = input("Numero de cuenta destino: ").strip()
            monto = float(input("Monto a transferir: $"))
            descripcion = input("Descripcion (opcional): ").strip()
            
            cuenta_origen = self.auth.get_cuenta_actual()
            exito, mensaje = self.transferencia_service.transferir(
                cuenta_origen, cuenta_destino, monto, descripcion
            )
            
            if exito:
                mostrar_alerta(mensaje, "exito")
            else:
                mostrar_alerta(mensaje, "error")
        except ValueError:
            mostrar_alerta("El monto debe ser un numero valido", "error")
        
        input("\nPresione Enter para continuar...")
    
    def _pagar_servicios(self):
        """Menú para pagar servicios"""
        print("\n--- PAGAR SERVICIOS ---")
        
        servicios = self.servicios_service.obtener_servicios()
        print("\nServicios disponibles:")
        for i, servicio in enumerate(servicios, 1):
            costo = f"${servicio['costo']:.2f}" if servicio['tipo'] == 'fijo' else "Variable"
            print(f"{i}. {servicio['nombre']} ({servicio['codigo']}) - {costo}")
        
        try:
            opcion = int(input("\nSeleccione el servicio a pagar: ").strip())
            if 1 <= opcion <= len(servicios):
                servicio = servicios[opcion - 1]
                
                monto = None
                if servicio['tipo'] == 'variable':
                    monto = float(input(f"Monto a pagar para {servicio['nombre']}: $"))
                
                # Generar y validar clave única para operaciones sensibles
                if servicio['costo'] > 100:  # Operaciones mayores a $100 requieren clave única
                    print("\nSe requiere validacion con clave unica para esta operacion.")
                    clave_generada = self.auth.generar_clave_unica_operacion()
                    print(f"Clave unica enviada: {clave_generada}")
                    
                    clave_ingresada = input("Ingrese la clave unica: ").strip()
                    if not self.auth.validar_clave_unica(clave_ingresada):
                        mostrar_alerta("Clave unica invalida o expirada", "error")
                        return
                
                cuenta = self.auth.get_cuenta_actual()
                exito, mensaje = self.servicios_service.pagar_servicio(cuenta, servicio['codigo'], monto)
                
                if exito:
                    mostrar_alerta(mensaje, "exito")
                else:
                    mostrar_alerta(mensaje, "error")
            else:
                mostrar_alerta("Opcion invalida", "error")
        except ValueError:
            mostrar_alerta("Opcion invalida", "error")
        
        input("\nPresione Enter para continuar...")
    
    def _ver_historial(self):
        """Muestra el historial de transacciones"""
        print("\n--- HISTORIAL DE TRANSACCIONES ---")
        cuenta = self.auth.get_cuenta_actual()
        transacciones = self.operaciones_service.obtener_historial(cuenta, 10)
        
        if not transacciones:
            print("No hay transacciones registradas.")
        else:
            print(f"Ultimas {len(transacciones)} transacciones:")
            print("-" * 100)
            for trans in transacciones:
                signo = "+" if trans.monto > 0 else ""
                print(f"{trans.fecha} | {trans.tipo.upper():15} | {signo}${trans.monto:10.2f} | "
                      f"Saldo: ${trans.saldo_resultante:10.2f} | {trans.descripcion}")
        
        input("\nPresione Enter para continuar...")
    
    def _ver_deudas(self):
        """Muestra las deudas pendientes"""
        print("\n--- DEUDAS PENDIENTES ---")
        usuario = self.auth.get_usuario_actual()
        deudas = self.servicios_service.obtener_deudas(usuario.id)
        
        if not deudas:
            print("No tiene deudas pendientes.")
        else:
            total_deuda = sum(deuda.monto for deuda in deudas)
            print(f"Total de deudas pendientes: ${total_deuda:.2f}")
            print("-" * 80)
            
            for deuda in deudas:
                estado = "VENCIDA" if datetime.datetime.now().date() > datetime.datetime.strptime(deuda.fecha_vencimiento, '%Y-%m-%d').date() else "PENDIENTE"
                print(f"{deuda.servicio_nombre} | ${deuda.monto:8.2f} | Vence: {deuda.fecha_vencimiento} | {estado}")
        
        input("\nPresione Enter para continuar...")
    
    def _cerrar_sesion(self):
        """Cierra la sesión actual"""
        usuario = self.auth.get_usuario_actual()
        self.auth.logout()
        mostrar_alerta(f"Hasta pronto, {usuario.nombre}!", "info")
        registrar_auditoria(f"Cierre de sesion - Usuario: {usuario.username}")