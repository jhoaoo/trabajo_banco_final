import sqlite3
import datetime
import os
from models.usuario import Usuario
from models.cuenta import Cuenta
from models.transaccion import Transaccion
from models.servicio import Servicio
from models.deuda import Deuda

class Database:
    """Base de datos SQLite optimizada con 5 tablas"""
    
    def __init__(self, config):
        self.config = config
        self.conn = None
        
    def conectar(self):
        """Establece conexión con la base de datos"""
        self.conn = sqlite3.connect(self.config.db_path)
        self.conn.row_factory = sqlite3.Row
        return self.conn
    
    def cerrar(self):
        """Cierra la conexión con la base de datos"""
        if self.conn:
            self.conn.close()
    
    def inicializar_db(self):
        """Inicializa las tablas de la base de datos"""
        try:
            # Verificar si la base de datos ya existe
            db_existe = os.path.exists(self.config.db_path)
            
            conn = self.conectar()
            cursor = conn.cursor()
            
            # Tabla de usuarios - CORREGIDA (sin indentación extra)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS usuarios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    dni TEXT UNIQUE NOT NULL,
                    username TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    nombre TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    telefono TEXT,
                    fecha_nacimiento DATE,
                    fecha_creacion DATETIME DEFAULT CURRENT_TIMESTAMP,
                    activo BOOLEAN DEFAULT 1,
                    intentos_login INTEGER DEFAULT 0,
                    bloqueado_hasta DATETIME NULL,
                    clave_unica TEXT NULL,
                    clave_unica_temporal TEXT NULL,
                    clave_unica_expiracion DATETIME NULL
                )
            ''')
            
            # Tabla de cuentas
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS cuentas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    usuario_id INTEGER NOT NULL,
                    numero_cuenta TEXT UNIQUE NOT NULL,
                    tipo_cuenta TEXT DEFAULT 'ahorros',
                    saldo REAL DEFAULT 0.0,
                    saldo_disponible REAL DEFAULT 0.0,
                    fecha_creacion DATETIME DEFAULT CURRENT_TIMESTAMP,
                    activa BOOLEAN DEFAULT 1,
                    limite_transferencia_diario REAL DEFAULT 5000.0,
                    FOREIGN KEY (usuario_id) REFERENCES usuarios (id)
                )
            ''')
            
            # Tabla de transacciones
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS transacciones (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    cuenta_id INTEGER NOT NULL,
                    tipo TEXT NOT NULL,
                    monto REAL NOT NULL,
                    descripcion TEXT,
                    fecha DATETIME DEFAULT CURRENT_TIMESTAMP,
                    saldo_resultante REAL NOT NULL,
                    estado TEXT DEFAULT 'completado',
                    referencia TEXT UNIQUE,
                    FOREIGN KEY (cuenta_id) REFERENCES cuentas (id)
                )
            ''')
            
            # Tabla de servicios
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS servicios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    codigo TEXT UNIQUE NOT NULL,
                    nombre TEXT NOT NULL,
                    tipo TEXT NOT NULL,
                    costo REAL NOT NULL,
                    activo BOOLEAN DEFAULT 1
                )
            ''')
            
            # Tabla de deudas
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS deudas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    usuario_id INTEGER NOT NULL,
                    servicio_id INTEGER NOT NULL,
                    monto REAL NOT NULL,
                    descripcion TEXT NOT NULL,
                    fecha_vencimiento DATE,
                    fecha_generacion DATE DEFAULT CURRENT_DATE,
                    pagada BOOLEAN DEFAULT 0,
                    fecha_pago DATETIME NULL,
                    referencia_pago TEXT UNIQUE,
                    FOREIGN KEY (usuario_id) REFERENCES usuarios (id),
                    FOREIGN KEY (servicio_id) REFERENCES servicios (id)
                )
            ''')
            
            # Insertar servicios arequipeños solo si la tabla estaba vacía
            cursor.execute("SELECT COUNT(*) as count FROM servicios")
            count_servicios = cursor.fetchone()['count']
            
            if count_servicios == 0:
                servicios = self.config.servicios_arequipa
                for codigo, datos in servicios.items():
                    cursor.execute('''
                        INSERT OR IGNORE INTO servicios (codigo, nombre, tipo, costo)
                        VALUES (?, ?, ?, ?)
                    ''', (codigo, datos['nombre'], 'fijo' if 'costo_fijo' in datos else 'variable', 
                          datos.get('costo_fijo', datos.get('costo_mensual', datos.get('costo_semestre', 0.0))))
                    )
                print("✅ Servicios arequipeños insertados")
            
            conn.commit()
            self.cerrar()
            
            if db_existe:
                print("✅ Base de datos existente verificada")
            else:
                print("✅ Nueva base de datos creada e inicializada")
                
            return True
            
        except Exception as e:
            print(f"❌ Error inicializando base de datos: {e}")
            return False
    
    def crear_usuario(self, dni, username, password, nombre, email, telefono, fecha_nacimiento):
        """Crea un nuevo usuario en la base de datos"""
        conn = self.conectar()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO usuarios (dni, username, password, nombre, email, telefono, fecha_nacimiento)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (dni, username, password, nombre, email, telefono, fecha_nacimiento))
            
            usuario_id = cursor.lastrowid
            
            # Crear cuenta de ahorros
            numero_cuenta = f"001-{usuario_id:08d}"
            cursor.execute('''
                INSERT INTO cuentas (usuario_id, numero_cuenta, saldo, saldo_disponible)
                VALUES (?, ?, ?, ?)
            ''', (usuario_id, numero_cuenta, self.config.saldo_inicial, self.config.saldo_inicial))
            
            conn.commit()
            return usuario_id
            
        except sqlite3.IntegrityError as e:
            conn.rollback()
            raise e
        except Exception as e:
            conn.rollback()
            print(f"❌ Error creando usuario: {e}")
            return None
        finally:
            self.cerrar()
    
    def obtener_usuario_por_username(self, username):
        """Obtiene un usuario por su nombre de usuario"""
        if not username:
            return None
            
        conn = self.conectar()
        cursor = conn.cursor()
        
        try:
            cursor.execute("SELECT * FROM usuarios WHERE username = ? AND activo = 1", (username,))
            row = cursor.fetchone()
            
            if row:
                usuario = Usuario(
                    id=row['id'],
                    dni=row['dni'],
                    username=row['username'],
                    password=row['password'],
                    nombre=row['nombre'],
                    email=row['email'],
                    telefono=row['telefono'],
                    fecha_nacimiento=row['fecha_nacimiento'],
                    intentos_login=row['intentos_login'],
                    bloqueado_hasta=row['bloqueado_hasta']
                )
                return usuario
            return None
        except Exception as e:
            print(f"❌ Error obteniendo usuario: {e}")
            return None
        finally:
            self.cerrar()
    
    def obtener_usuario_por_dni(self, dni):
        """Obtiene un usuario por su DNI"""
        if not dni:
            return None
            
        conn = self.conectar()
        cursor = conn.cursor()
        
        try:
            cursor.execute("SELECT * FROM usuarios WHERE dni = ? AND activo = 1", (dni,))
            row = cursor.fetchone()
            
            if row:
                return Usuario(
                    id=row['id'],
                    dni=row['dni'],
                    username=row['username'],
                    password=row['password'],
                    nombre=row['nombre'],
                    email=row['email'],
                    telefono=row['telefono'],
                    fecha_nacimiento=row['fecha_nacimiento']
                )
            return None
        except Exception as e:
            print(f"❌ Error obteniendo usuario por DNI: {e}")
            return None
        finally:
            self.cerrar()
    
    def obtener_cuenta_por_usuario_id(self, usuario_id):
        """Obtiene la cuenta de un usuario por su ID"""
        if not usuario_id:
            return None
            
        conn = self.conectar()
        cursor = conn.cursor()
        
        try:
            cursor.execute("SELECT * FROM cuentas WHERE usuario_id = ? AND activa = 1", (usuario_id,))
            row = cursor.fetchone()
            
            if row:
                return Cuenta(
                    id=row['id'],
                    usuario_id=row['usuario_id'],
                    numero_cuenta=row['numero_cuenta'],
                    tipo_cuenta=row['tipo_cuenta'],
                    saldo=row['saldo'],
                    saldo_disponible=row['saldo_disponible']
                )
            return None
        except Exception as e:
            print(f"❌ Error obteniendo cuenta: {e}")
            return None
        finally:
            self.cerrar()
    
    def actualizar_saldo_cuenta(self, cuenta_id, nuevo_saldo, nuevo_saldo_disponible):
        """Actualiza el saldo de una cuenta"""
        conn = self.conectar()
        cursor = conn.cursor()
        
        try:
            cursor.execute(
                "UPDATE cuentas SET saldo = ?, saldo_disponible = ? WHERE id = ?",
                (nuevo_saldo, nuevo_saldo_disponible, cuenta_id)
            )
            conn.commit()
        except Exception as e:
            print(f"❌ Error actualizando saldo: {e}")
            conn.rollback()
        finally:
            self.cerrar()
    
    def registrar_transaccion(self, cuenta_id, tipo, monto, descripcion, saldo_resultante, referencia=None):
        """Registra una transacción en la base de datos"""
        conn = self.conectar()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO transacciones 
                (cuenta_id, tipo, monto, descripcion, saldo_resultante, referencia)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (cuenta_id, tipo, monto, descripcion, saldo_resultante, referencia))
            
            conn.commit()
        except Exception as e:
            print(f"❌ Error registrando transacción: {e}")
            conn.rollback()
        finally:
            self.cerrar()
    
    def obtener_transacciones_por_cuenta(self, cuenta_id, limite=10):
        """Obtiene las transacciones de una cuenta"""
        conn = self.conectar()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT * FROM transacciones 
                WHERE cuenta_id = ? 
                ORDER BY fecha DESC 
                LIMIT ?
            ''', (cuenta_id, limite))
            
            rows = cursor.fetchall()
            
            transacciones = []
            for row in rows:
                transacciones.append(Transaccion(
                    id=row['id'],
                    cuenta_id=row['cuenta_id'],
                    tipo=row['tipo'],
                    monto=row['monto'],
                    descripcion=row['descripcion'],
                    fecha=row['fecha'],
                    saldo_resultante=row['saldo_resultante'],
                    referencia=row['referencia']
                ))
            return transacciones
        except Exception as e:
            print(f"❌ Error obteniendo transacciones: {e}")
            return []
        finally:
            self.cerrar()
    
    def generar_deuda_ucsm(self, usuario_id):
        """Genera deuda automática UCSM para un usuario"""
        conn = self.conectar()
        cursor = conn.cursor()
        
        try:
            # Obtener servicio UCSM
            cursor.execute("SELECT id FROM servicios WHERE codigo = 'UCSM'")
            servicio = cursor.fetchone()
            
            if not servicio:
                return False
            
            servicio_id = servicio['id']
            mes_actual = datetime.datetime.now().strftime("%Y-%m")
            
            # Verificar si ya existe deuda para este mes
            cursor.execute('''
                SELECT id FROM deudas 
                WHERE usuario_id = ? AND servicio_id = ? AND strftime('%Y-%m', fecha_generacion) = ?
            ''', (usuario_id, servicio_id, mes_actual))
            
            if cursor.fetchone():
                return False  # Ya existe deuda para este mes
            
            # Generar nueva deuda
            fecha_vencimiento = (datetime.datetime.now() + datetime.timedelta(days=30)).strftime("%Y-%m-%d")
            referencia = f"UCSM-{usuario_id}-{datetime.datetime.now().strftime('%Y%m')}"
            
            cursor.execute('''
                INSERT INTO deudas (usuario_id, servicio_id, monto, descripcion, fecha_vencimiento, referencia_pago)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (usuario_id, servicio_id, self.config.ucsm_monto_mensual, 
                  f"Pensión UCSM {datetime.datetime.now().strftime('%B %Y')}", 
                  fecha_vencimiento, referencia))
            
            conn.commit()
            return True
            
        except Exception as e:
            print(f"❌ Error generando deuda UCSM: {e}")
            conn.rollback()
            return False
        finally:
            self.cerrar()
    
    def obtener_deudas_usuario(self, usuario_id):
        """Obtiene las deudas pendientes de un usuario"""
        conn = self.conectar()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT d.*, s.nombre as servicio_nombre, s.codigo as servicio_codigo
                FROM deudas d
                JOIN servicios s ON d.servicio_id = s.id
                WHERE d.usuario_id = ? AND d.pagada = 0
                ORDER BY d.fecha_vencimiento
            ''', (usuario_id,))
            
            rows = cursor.fetchall()
            
            deudas = []
            for row in rows:
                deudas.append(Deuda(
                    id=row['id'],
                    usuario_id=row['usuario_id'],
                    servicio_id=row['servicio_id'],
                    servicio_nombre=row['servicio_nombre'],
                    servicio_codigo=row['servicio_codigo'],
                    monto=row['monto'],
                    descripcion=row['descripcion'],
                    fecha_vencimiento=row['fecha_vencimiento'],
                    fecha_generacion=row['fecha_generacion'],
                    pagada=row['pagada'],
                    referencia_pago=row['referencia_pago']
                ))
            return deudas
        except Exception as e:
            print(f"❌ Error obteniendo deudas: {e}")
            return []
        finally:
            self.cerrar()
    
    def marcar_deuda_pagada(self, deuda_id, referencia_pago):
        """Marca una deuda como pagada"""
        conn = self.conectar()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                UPDATE deudas 
                SET pagada = 1, fecha_pago = CURRENT_TIMESTAMP, referencia_pago = ?
                WHERE id = ?
            ''', (referencia_pago, deuda_id))
            
            conn.commit()
        except Exception as e:
            print(f"❌ Error marcando deuda como pagada: {e}")
            conn.rollback()
        finally:
            self.cerrar()