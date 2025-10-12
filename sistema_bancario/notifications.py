import smtplib
import datetime
import json
import sys
import locale
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header
from config import Config

# FORZAR UTF-8 EN TODO EL SISTEMA
def configurar_utf8():
    """Configura el sistema para usar UTF-8 globalmente"""
    try:
        if sys.platform.startswith('win'):
            # Windows
            import os
            os.system('chcp 65001 > nul')  # Cambiar a UTF-8 en consola
        # Configurar locale para UTF-8
        locale.setlocale(locale.LC_ALL, 'en_US.UTF-8')
        sys.stdout.reconfigure(encoding='utf-8') if hasattr(sys.stdout, 'reconfigure') else None
    except:
        pass

configurar_utf8()

def registrar_auditoria(mensaje):
    """Registra un mensaje en el archivo de auditoría"""
    config = Config()
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    try:
        with open(config.archivo_auditoria, 'a', encoding='utf-8') as f:
            f.write(f"[{timestamp}] {mensaje}\n")
    except Exception as e:
        print(f"Error escribiendo en auditoría: {e}")

def notificar_usuario(mensaje):
    """Muestra una notificación al usuario"""
    print(f"NOTIFICACION: {mensaje}")

def mostrar_alerta(mensaje, tipo="info"):
    """Muestra una alerta al usuario"""
    tipos = {
        "info": "INFORMACION",
        "exito": "EXITO",
        "error": "ERROR", 
        "advertencia": "ADVERTENCIA"
    }
    prefijo = tipos.get(tipo, "INFORMACION")
    print(f"{prefijo}: {mensaje}")

class NotificadorEmail:
    """Sistema de notificaciones por email - VERSION UTF-8"""
    
    def __init__(self):
        self.config = Config()
        self.config_email = self.config.cargar_config_email()
        self.enviar_correos = self.config_email.get('enviar_correos', True)
    
    def _crear_conexion_utf8(self):
        """Crea conexión SMTP con soporte UTF-8 completo"""
        try:
            if not self.enviar_correos:
                return None
                
            print("🔗 CONECTANDO A SMTP...")
            
            # Crear conexión con timeout
            server = smtplib.SMTP(self.config_email['smtp_server'], self.config_email['smtp_port'], timeout=30)
            
            # Forzar comandos en inglés para evitar problemas de encoding
            server.ehlo()
            
            if self.config_email.get('use_tls', True):
                print("🔒 INICIANDO TLS...")
                server.starttls()
                server.ehlo()
            
            print("🔑 AUTENTICANDO...")
            
            # Login con manejo explícito de encoding
            sender_email = self.config_email['sender_email']
            sender_password = self.config_email['sender_password']
            
            # Verificar credenciales antes del login
            if not sender_email or not sender_password:
                print("❌ CREDENCIALES FALTANTES")
                return None
                
            server.login(sender_email, sender_password)
            print("✅ CONEXIÓN SMTP ESTABLECIDA EXITOSAMENTE")
            return server
            
        except smtplib.SMTPAuthenticationError as e:
            print(f"❌ ERROR DE AUTENTICACIÓN: {e}")
            return None
        except smtplib.SMTPException as e:
            print(f"❌ ERROR SMTP: {e}")
            return None
        except Exception as e:
            # Manejar error de encoding específicamente
            error_msg = str(e)
            if 'ascii' in error_msg and 'codec' in error_msg:
                print("❌ ERROR DE CODIFICACIÓN: El sistema está usando ASCII instead de UTF-8")
                print("💡 SOLUCIÓN: Ejecutar con variable de entorno PYTHONUTF8=1")
            else:
                print(f"❌ ERROR CONEXIÓN: {error_msg}")
            return None
    
    def _crear_mensaje_utf8(self, destinatario, asunto, cuerpo_html, cuerpo_texto=""):
        """Crea un mensaje email con soporte UTF-8 completo"""
        try:
            # Usar Header para manejar correctamente caracteres especiales
            mensaje = MIMEMultipart('alternative')
            mensaje['Subject'] = Header(asunto, 'utf-8')
            mensaje['From'] = self.config_email['sender_email']
            mensaje['To'] = destinatario
            mensaje['Content-Type'] = 'text/html; charset=UTF-8'
            mensaje['Content-Transfer-Encoding'] = '8bit'
            
            # Parte de texto plano
            if cuerpo_texto:
                parte_texto = MIMEText(cuerpo_texto, 'plain', 'utf-8')
                parte_texto.set_charset('utf-8')
                mensaje.attach(parte_texto)
            
            # Parte HTML
            parte_html = MIMEText(cuerpo_html, 'html', 'utf-8')
            parte_html.set_charset('utf-8')
            mensaje.attach(parte_html)
            
            return mensaje
            
        except Exception as e:
            print(f"❌ ERROR CREANDO MENSAJE: {e}")
            return None
    
    def enviar_correo(self, destinatario, asunto, cuerpo_html, cuerpo_texto=""):
        """Envía un correo electrónico con soporte UTF-8 completo"""
        if not self.enviar_correos:
            print(f"📧 [SIMULADO] Correo para {destinatario}: {asunto}")
            return True
            
        try:
            # Crear mensaje UTF-8
            mensaje = self._crear_mensaje_utf8(destinatario, asunto, cuerpo_html, cuerpo_texto)
            if not mensaje:
                return False
            
            # Enviar correo
            server = self._crear_conexion_utf8()
            if server:
                # Convertir mensaje a string con encoding correcto
                mensaje_str = mensaje.as_string()
                server.sendmail(
                    self.config_email['sender_email'],
                    destinatario,
                    mensaje_str
                )
                server.quit()
                registrar_auditoria(f"Correo enviado a {destinatario} - Asunto: {asunto}")
                print(f"✅ CORREO ENVIADO EXITOSAMENTE A {destinatario}")
                return True
            else:
                print("❌ NO SE PUDO ESTABLECER CONEXIÓN SMTP")
                return False
                
        except Exception as e:
            print(f"❌ ERROR ENVIANDO CORREO: {e}")
            registrar_auditoria(f"Error enviando correo a {destinatario}: {str(e)}")
            return False
    
    def enviar_notificacion_registro(self, usuario, cuenta):
        """Envía notificación de registro exitoso"""
        if not usuario.email:
            print("❌ USUARIO NO TIENE EMAIL CONFIGURADO")
            return False
            
        asunto = "¡Bienvenido al Sistema Bancario Perú! - Registro Exitoso"
        
        cuerpo_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: linear-gradient(135deg, #2c3e50, #3498db); color: white; padding: 20px; text-align: center; border-radius: 10px 10px 0 0; }}
                .content {{ background: #f8f9fa; padding: 20px; border-radius: 0 0 10px 10px; }}
                .info-box {{ background: white; padding: 15px; border-left: 4px solid #3498db; margin: 15px 0; }}
                .footer {{ text-align: center; color: #7f8c8d; font-size: 0.9em; margin-top: 20px; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>¡Bienvenido al Sistema Bancario Perú!</h1>
            </div>
            <div class="content">
                <p>Estimado/a <strong>{usuario.nombre}</strong>,</p>
                <p>Su registro en nuestro sistema bancario ha sido exitoso.</p>
                
                <div class="info-box">
                    <p><strong>Usuario:</strong> {usuario.username}</p>
                    <p><strong>Cuenta:</strong> {cuenta.numero_cuenta}</p>
                    <p><strong>Saldo inicial:</strong> ${cuenta.saldo:.2f}</p>
                    <p><strong>Fecha de registro:</strong> {datetime.datetime.now().strftime('%d/%m/%Y %H:%M')}</p>
                </div>
                
                <p>Para su seguridad, le recomendamos:</p>
                <ul>
                    <li>No compartir sus credenciales de acceso</li>
                    <li>Utilizar contraseñas seguras y cambiarlas periódicamente</li>
                    <li>Verificar siempre que se encuentra en nuestro sitio oficial</li>
                    <li>Memorizar su clave única de seguridad</li>
                </ul>
                
                <p>Si tiene alguna pregunta, no dude en contactarnos.</p>
            </div>
            <div class="footer">
                <p>Sistema Bancario Perú<br>
                Este es un mensaje automático, por favor no responda a este correo.</p>
            </div>
        </body>
        </html>
        """
        
        cuerpo_texto = f"""
        Bienvenido al Sistema Bancario Perú
        
        Estimado/a {usuario.nombre},
        
        Su registro en nuestro sistema bancario ha sido exitoso.
        
        Usuario: {usuario.username}
        Cuenta: {cuenta.numero_cuenta}
        Saldo inicial: ${cuenta.saldo:.2f}
        Fecha de registro: {datetime.datetime.now().strftime('%d/%m/%Y %H:%M')}
        
        Para su seguridad, le recomendamos:
        - No compartir sus credenciales de acceso
        - Utilizar contraseñas seguras y cambiarlas periódicamente
        - Verificar siempre que se encuentra en nuestro sitio oficial
        - Memorizar su clave única de seguridad
        
        Si tiene alguna pregunta, no dude en contactarnos.
        
        --
        Sistema Bancario Perú
        Este es un mensaje automático, por favor no responda a este correo.
        """
        
        success = self.enviar_correo(usuario.email, asunto, cuerpo_html, cuerpo_texto)
        if success:
            print("✅ CORREO DE BIENVENIDA ENVIADO EXITOSAMENTE")
        else:
            print("❌ NO SE PUDO ENVIAR EL CORREO DE BIENVENIDA")
        return success
    
    def enviar_notificacion_transaccion(self, usuario, email, transaccion):
        """Envía notificación de transacción"""
        asunto = f"Notificación de {transaccion.tipo} - Sistema Bancario Perú"
        
        # Determinar el tipo de transacción
        tipo_texto = {
            'deposito': 'DEPÓSITO',
            'retiro': 'RETIRO', 
            'transferencia': 'TRANSFERENCIA',
            'pago_servicio': 'PAGO DE SERVICIO'
        }.get(transaccion.tipo, transaccion.tipo.upper())
        
        # Signo para el monto
        signo = "+" if transaccion.monto > 0 else ""
        
        cuerpo_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: linear-gradient(135deg, #2c3e50, #3498db); color: white; padding: 20px; text-align: center; border-radius: 10px 10px 0 0; }}
                .content {{ background: #f8f9fa; padding: 20px; border-radius: 0 0 10px 10px; }}
                .info-box {{ background: white; padding: 15px; border-left: 4px solid #3498db; margin: 15px 0; }}
                .footer {{ text-align: center; color: #7f8c8d; font-size: 0.9em; margin-top: 20px; }}
                .monto-positivo {{ color: #27ae60; font-weight: bold; }}
                .monto-negativo {{ color: #e74c3c; font-weight: bold; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>Notificación de Transacción</h1>
            </div>
            <div class="content">
                <p>Estimado/a <strong>{usuario.nombre}</strong>,</p>
                <p>Se ha realizado una transacción en su cuenta:</p>
                
                <div class="info-box">
                    <p><strong>Tipo:</strong> {tipo_texto}</p>
                    <p><strong>Monto:</strong> <span class="{{ 'monto-positivo' if transaccion.monto > 0 else 'monto-negativo' }}">{signo}${abs(transaccion.monto):.2f}</span></p>
                    <p><strong>Descripción:</strong> {transaccion.descripcion}</p>
                    <p><strong>Fecha:</strong> {transaccion.fecha}</p>
                    <p><strong>Saldo resultante:</strong> ${transaccion.saldo_resultante:.2f}</p>
                    <p><strong>Referencia:</strong> {transaccion.referencia}</p>
                </div>
                
                <p>Si no reconoce esta transacción, por favor contacte inmediatamente a nuestro servicio al cliente.</p>
            </div>
            <div class="footer">
                <p>Sistema Bancario Perú<br>
                Este es un mensaje automático, por favor no responda a este correo.</p>
            </div>
        </body>
        </html>
        """
        
        return self.enviar_correo(email, asunto, cuerpo_html)