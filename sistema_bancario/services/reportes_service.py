import pandas as pd
import matplotlib.pyplot as plt
import os
import datetime
from database import Database
import csv
class ReportesService:
    """Servicio para generar reportes y gráficos de gastos"""
    
    def __init__(self, database, config):
        self.database = database
        self.config = config
        self.reportes_dir = "reportes"
        
        # Crear directorio de reportes si no existe
        if not os.path.exists(self.reportes_dir):
            os.makedirs(self.reportes_dir)
    
    def generar_reporte_completo(self, usuario_id):
        """Genera un reporte completo CSV y gráfico de gastos"""
        try:
            # Obtener transacciones del usuario
            cuenta = self.database.obtener_cuenta_por_usuario_id(usuario_id)
            if not cuenta:
                return False, "No se encontró la cuenta del usuario"
            
            transacciones = self.database.obtener_transacciones_por_cuenta(cuenta.id, 100)  # Últimas 100 transacciones
            
            if not transacciones:
                return False, "No hay transacciones para generar reporte"
            
            # Crear DataFrame
            datos = []
            for trans in transacciones:
                datos.append({
                    'fecha': trans.fecha,
                    'tipo': trans.tipo,
                    'monto': trans.monto,
                    'descripcion': trans.descripcion,
                    'saldo_resultante': trans.saldo_resultante,
                    'referencia': trans.referencia
                })
            
            df = pd.DataFrame(datos)
            
            # Convertir fecha a datetime
            df['fecha'] = pd.to_datetime(df['fecha'])
            
            # Generar nombre de archivo
            usuario = self._obtener_usuario(usuario_id)
            fecha_actual = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            nombre_base = f"reporte_{usuario.username}_{fecha_actual}"
            
            # 1. Generar Excel ordenado
            self._generar_excel_ordenado(df, usuario, nombre_base)
            
            # 2. Generar CSV simple
            self._generar_csv_simple(df, usuario, nombre_base)
            
            # 3. Generar gráficos
            self._generar_graficos(df, usuario, nombre_base)
            
            return True, f"Reporte generado exitosamente: {nombre_base}"
            
        except Exception as e:
            return False, f"Error generando reporte: {str(e)}"
    
    def _generar_excel_ordenado(self, df, usuario, nombre_base):
        """Genera archivo Excel ordenado y bien formateado"""
        try:
            # Clasificar transacciones
            df['categoria'] = df['tipo'].apply(self._clasificar_transaccion)
            
            # Ordenar por fecha (más reciente primero) y luego por tipo
            df = df.sort_values(['fecha', 'tipo'], ascending=[False, True])
            
            # Crear un DataFrame ordenado y estructurado
            df_ordenado = pd.DataFrame()
            
            # Ordenar columnas y formatear datos
            df_ordenado['Fecha'] = df['fecha'].dt.strftime('%d/%m/%Y %H:%M')
            df_ordenado['Tipo Transacción'] = df['tipo'].str.replace('_', ' ').str.title()
            df_ordenado['Categoría'] = df['categoria']
            df_ordenado['Descripción'] = df['descripcion'].fillna('Sin descripción')
            df_ordenado['Monto'] = df['monto']
            df_ordenado['Saldo Resultante'] = df['saldo_resultante']
            df_ordenado['Referencia'] = df['referencia'].fillna('N/A')
            
            # Calcular métricas para el resumen
            total_ingresos = df[df['monto'] > 0]['monto'].sum()
            total_gastos = abs(df[df['monto'] < 0]['monto'].sum())
            saldo_actual = df['saldo_resultante'].iloc[0] if not df.empty else 0
            total_transacciones = len(df)
            
            # Crear DataFrames para cada sección
            # Sección 1: Resumen Ejecutivo
            resumen_data = {
                'Métrica': ['Saldo Actual', 'Total Ingresos', 'Total Gastos', 
                           'Balance Neto', 'Total Transacciones', 'Fecha Reporte'],
                'Valor': [f"${saldo_actual:,.2f}", f"${total_ingresos:,.2f}", 
                         f"${total_gastos:,.2f}", f"${(total_ingresos - total_gastos):,.2f}",
                         total_transacciones, datetime.datetime.now().strftime('%d/%m/%Y %H:%M')]
            }
            df_resumen = pd.DataFrame(resumen_data)
            
            # Sección 2: Análisis por Categoría
            gastos_por_categoria = df[df['monto'] < 0].groupby('categoria')['monto'].sum().abs()
            ingresos_por_categoria = df[df['monto'] > 0].groupby('categoria')['monto'].sum()
            
            categorias_data = []
            for cat in df['categoria'].unique():
                gasto_cat = gastos_por_categoria.get(cat, 0)
                ingreso_cat = ingresos_por_categoria.get(cat, 0)
                categorias_data.append({
                    'Categoría': cat,
                    'Total Gastos': f"${gasto_cat:,.2f}",
                    'Total Ingresos': f"${ingreso_cat:,.2f}",
                    'Balance': f"${(ingreso_cat - gasto_cat):,.2f}"
                })
            df_categorias = pd.DataFrame(categorias_data)
            
            # Sección 3: Transacciones Recientes (últimos 7 días)
            fecha_limite = datetime.datetime.now() - datetime.timedelta(days=7)
            df_reciente = df_ordenado[df['fecha'] >= fecha_limite].copy()
            
            # Guardar en Excel con múltiples hojas
            ruta_excel = os.path.join(self.reportes_dir, f"{nombre_base}.xlsx")
            
            with pd.ExcelWriter(ruta_excel, engine='openpyxl') as writer:
                # Hoja 1: Resumen Ejecutivo
                df_resumen.to_excel(writer, sheet_name='Resumen', index=False)
                
                # Hoja 2: Transacciones Completas
                df_ordenado.to_excel(writer, sheet_name='Transacciones', index=False)
                
                # Hoja 3: Análisis por Categoría
                if not df_categorias.empty:
                    df_categorias.to_excel(writer, sheet_name='Análisis Categorías', index=False)
                
                # Hoja 4: Transacciones Recientes
                if not df_reciente.empty:
                    df_reciente.to_excel(writer, sheet_name='Últimos 7 Días', index=False)
                
                # Obtener el libro de trabajo para formatear
                workbook = writer.book
                
                # Formatear hoja de Resumen
                worksheet_resumen = writer.sheets['Resumen']
                worksheet_resumen.column_dimensions['A'].width = 20
                worksheet_resumen.column_dimensions['B'].width = 25
                
                # Formatear hoja de Transacciones
                worksheet_trans = writer.sheets['Transacciones']
                worksheet_trans.column_dimensions['A'].width = 18  # Fecha
                worksheet_trans.column_dimensions['B'].width = 15  # Tipo
                worksheet_trans.column_dimensions['C'].width = 20  # Categoría
                worksheet_trans.column_dimensions['D'].width = 30  # Descripción
                worksheet_trans.column_dimensions['E'].width = 12  # Monto
                worksheet_trans.column_dimensions['F'].width = 15  # Saldo
                worksheet_trans.column_dimensions['G'].width = 20  # Referencia
            
            print(f"✅ Excel ordenado guardado: {ruta_excel}")
            
        except Exception as e:
            print(f"⚠️ Error generando Excel ordenado: {e}")
    
    def _generar_csv_simple(self, df, usuario, nombre_base):
        """Genera un CSV simple para compatibilidad"""
        try:
            # Preparar datos básicos ordenados
            df = df.sort_values('fecha', ascending=False)
            df['categoria'] = df['tipo'].apply(self._clasificar_transaccion)
            
            # Crear DataFrame simple
            df_simple = pd.DataFrame()
            df_simple['Fecha'] = df['fecha'].dt.strftime('%d/%m/%Y %H:%M')
            df_simple['Tipo'] = df['tipo']
            df_simple['Categoria'] = df['categoria']
            df_simple['Descripcion'] = df['descripcion'].fillna('Sin descripcion')
            df_simple['Monto'] = df['monto']
            df_simple['Saldo'] = df['saldo_resultante']
            df_simple['Referencia'] = df['referencia'].fillna('N/A')
            
            # Guardar CSV
            ruta_csv = os.path.join(self.reportes_dir, f"{nombre_base}.csv")
            ruta_csv = os.path.join(self.reportes_dir, f"{nombre_base}.csv")

            # Guardar CSV con delimitador ';' y formato decimal ',' (para compatibilidad total con Excel en español)
            df_simple.to_csv(
                ruta_csv,
                index=False,
                sep=';',
                encoding='utf-8-sig',
                decimal=','
            )
            
            print(f"✅ CSV simple guardado: {ruta_csv}")
            
        except Exception as e:
            print(f"⚠️ Error generando CSV simple: {e}")
    
    def _clasificar_transaccion(self, tipo):
        """Clasifica las transacciones en categorías"""
        categorias = {
            'retiro': 'Retiros',
            'transferencia': 'Transferencias', 
            'pago_servicio': 'Pagos de Servicios',
            'deposito': 'Ingresos'
        }
        return categorias.get(tipo, 'Otros')
    
    def _generar_graficos(self, df, usuario, nombre_archivo):
        """Genera gráficos de análisis financiero"""
        try:
            # Configurar estilo de gráficos
            plt.style.use('seaborn-v0_8')
            
            # 1. Gráfico de gastos por categoría
            self._grafico_gastos_categoria(df, usuario, nombre_archivo)
            
            # 2. Gráfico de evolución de saldo
            self._grafico_evolucion_saldo(df, usuario, nombre_archivo)
            
            # 3. Gráfico de distribución de transacciones
            self._grafico_distribucion_transacciones(df, usuario, nombre_archivo)
            
            plt.close('all')  # Cerrar todas las figuras
            
        except Exception as e:
            print(f"⚠️  Error generando gráficos: {e}")
    
    def _grafico_gastos_categoria(self, df, usuario, nombre_archivo):
        """Gráfico de gastos por categoría"""
        # Filtrar solo gastos (montos negativos)
        gastos = df[df['monto'] < 0].copy()
        
        if not gastos.empty:
            gastos_por_categoria = gastos.groupby('categoria')['monto'].sum().abs()
            
            fig, ax = plt.subplots(figsize=(10, 6))
            gastos_por_categoria.plot(kind='pie', autopct='%1.1f%%', ax=ax)
            ax.set_title(f'Distribución de Gastos - {usuario.nombre}', fontsize=14, fontweight='bold')
            ax.set_ylabel('')
            
            # Guardar gráfico
            ruta_grafico = os.path.join(self.reportes_dir, f"{nombre_archivo}_gastos.png")
            plt.savefig(ruta_grafico, dpi=300, bbox_inches='tight')
            print(f"✅ Gráfico de gastos guardado: {ruta_grafico}")
    
    def _grafico_evolucion_saldo(self, df, usuario, nombre_archivo):
        """Gráfico de evolución del saldo"""
        # Ordenar por fecha ascendente para la evolución
        df_evolucion = df.sort_values('fecha')
        
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.plot(df_evolucion['fecha'], df_evolucion['saldo_resultante'], marker='o', linewidth=2)
        ax.set_title(f'Evolución del Saldo - {usuario.nombre}', fontsize=14, fontweight='bold')
        ax.set_xlabel('Fecha')
        ax.set_ylabel('Saldo ($)')
        ax.grid(True, alpha=0.3)
        plt.xticks(rotation=45)
        
        # Guardar gráfico
        ruta_grafico = os.path.join(self.reportes_dir, f"{nombre_archivo}_evolucion.png")
        plt.savefig(ruta_grafico, dpi=300, bbox_inches='tight')
        print(f"✅ Gráfico de evolución guardado: {ruta_grafico}")
    
    def _grafico_distribucion_transacciones(self, df, usuario, nombre_archivo):
        """Gráfico de distribución de tipos de transacción"""
        transacciones_por_tipo = df['tipo'].value_counts()
        
        fig, ax = plt.subplots(figsize=(10, 6))
        transacciones_por_tipo.plot(kind='bar', ax=ax, color=['green', 'red', 'blue', 'orange'])
        ax.set_title(f'Distribución de Transacciones - {usuario.nombre}', fontsize=14, fontweight='bold')
        ax.set_xlabel('Tipo de Transacción')
        ax.set_ylabel('Cantidad')
        ax.tick_params(axis='x', rotation=45)
        
        # Guardar gráfico
        ruta_grafico = os.path.join(self.reportes_dir, f"{nombre_archivo}_transacciones.png")
        plt.savefig(ruta_grafico, dpi=300, bbox_inches='tight')
        print(f"✅ Gráfico de transacciones guardado: {ruta_grafico}")
    
    def _clasificar_transaccion(self, tipo):
        """Clasifica las transacciones en categorías"""
        categorias = {
            'retiro': 'Retiros',
            'transferencia': 'Transferencias', 
            'pago_servicio': 'Pagos de Servicios',
            'deposito': 'Ingresos'
        }
        return categorias.get(tipo, 'Otros')
    
    def _obtener_usuario(self, usuario_id):
        """Obtiene información del usuario"""
        conn = self.database.conectar()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,))
        row = cursor.fetchone()
        self.database.cerrar()
        
        if row:
            from models.usuario import Usuario
            return Usuario(
                id=row['id'],
                username=row['username'],
                nombre=row['nombre'],
                email=row['email']
            )
        return None
    
    def mostrar_metas_ahorro(self, usuario_id):
        """Muestra análisis de metas de ahorro"""
        try:
            cuenta = self.database.obtener_cuenta_por_usuario_id(usuario_id)
            if not cuenta:
                return "No se encontró información de la cuenta"
            
            transacciones = self.database.obtener_transacciones_por_cuenta(cuenta.id, 30)  # Últimos 30 días
            
            # Calcular métricas
            total_ingresos = sum(t.monto for t in transacciones if t.monto > 0)
            total_gastos = abs(sum(t.monto for t in transacciones if t.monto < 0))
            ahorro_actual = cuenta.saldo
            
            # Análisis de metas
            analisis = f"""
=== METAS DE AHORRO ===
Saldo actual: ${ahorro_actual:.2f}
Ingresos últimos 30 días: ${total_ingresos:.2f}
Gastos últimos 30 días: ${total_gastos:.2f}
Ahorro neto: ${(total_ingresos - total_gastos):.2f}

💡 RECOMENDACIONES:
"""
            
            if total_gastos > total_ingresos * 0.7:
                analisis += "- Tus gastos son altos (>70% de ingresos)\n"
                analisis += "- Considera reducir gastos no esenciales\n"
            else:
                analisis += "- Buen control de gastos\n"
                analisis += "- Puedes aumentar tu ahorro\n"
            
            if ahorro_actual < total_gastos:
                analisis += "- Fondo de emergencia bajo\n"
                analisis += "- Aimpara tener 3-6 meses de gastos ahorrados\n"
            else:
                analisis += "- uen fondo de emergencia\n"
                analisis += "- Considera inversiones a largo plazo\n"
            
            return analisis
            
        except Exception as e:
            return f"Error en análisis de metas: {str(e)}"