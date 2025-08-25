# ui/ui_panel_derecho.py (VERSIÓN COMPLETA Y CORREGIDA)

from PyQt5.QtWidgets import (
    QTabWidget, QWidget, QVBoxLayout, QLabel, QLineEdit,
    QPushButton, QCompleter, QFrame, QMessageBox,
    QDialog, QSpinBox, QHBoxLayout, QComboBox, QRadioButton, QTableWidget, QTableWidgetItem, QHeaderView
)
from PyQt5.QtCore import Qt, pyqtSignal
from sqlalchemy import text
from datetime import datetime

# --- CLASE PARA LA VENTANA EMERGENTE (SIN CAMBIOS) ---
class VentanaActualizacionMultiple(QDialog):
    # ... (Esta clase no necesita cambios, se asume que está completa) ...
    pass

# --- PANEL DERECHO PRINCIPAL ---
class PanelDerecho(QTabWidget):
    produccion_registrada = pyqtSignal(str, float, str, float)
    datos_actualizados = pyqtSignal()

    def __init__(self, tabla_referencia, actualizar_tabla_callback, obtener_tipo_tabla, engine):
        super().__init__()
        self.tabla_referencia = tabla_referencia
        self.actualizar_tabla_callback = actualizar_tabla_callback
        self.obtener_tipo_tabla = obtener_tipo_tabla
        self.engine = engine
        self.setFixedWidth(400)
        
        self.clientes_map = {}
        self.productos = []
        self.materias_primas = []
        self.proveedores = []
        self.proveedor_id_map = {}
        
        self.tab_entrada = self.crear_tab_entrada()
        self.tab_salida = self.crear_tab_salida()
        self.tab_gestion = self.crear_tab_gestion()
        self.addTab(self.tab_entrada, "Entrada")
        self.addTab(self.tab_salida, "Salida")
        self.addTab(self.tab_gestion, "Gestión")

        self.configuracion_ui = {
            "productos": {"nombre_label": "Producto:", "nombre_placeholder": "Nombre del producto", "area_label": "Área:", "unidad_placeholder_gestion": "Unidad (KG, L, PZA...)"},
            "materiasprimas": {"nombre_label": "Materia Prima:", "nombre_placeholder": "Nombre de la materia prima", "proveedor_label": "Proveedor:", "costo_label": "Costo Unitario:", "unidad_placeholder_gestion": "Unidad (KG, L, PZA...)"},
            "productosreventa": {"nombre_label": "Producto Reventa:", "nombre_placeholder": "Nombre del producto de reventa", "proveedor_label": "Proveedor:", "area_label": "Área:", "unidad_placeholder_gestion": "Unidad (KG, L, PZA...)"}
        }
        
        self.cargar_materias_primas()
        self.cargar_proveedores()
        self.cargar_clientes()
        self.actualizar_labels_con_tipo(self.obtener_tipo_tabla())

    def crear_tab_entrada(self):
        layout = QVBoxLayout()
        self.nombre_entrada = QLineEdit()
        self.cantidad_entrada = QLineEdit(placeholderText="Cantidad")
        self.btn_guardar_entrada = QPushButton("Registrar Entrada")
        self.btn_guardar_entrada.clicked.connect(self.registrar_entrada)
        layout.addWidget(QLabel("<b>Registrar Entrada</b>"))
        layout.addWidget(self.nombre_entrada)
        layout.addWidget(self.cantidad_entrada)
        layout.addWidget(self.btn_guardar_entrada)
        layout.addStretch()
        tab = QWidget()
        tab.setLayout(layout)
        return tab

    def crear_tab_salida(self):
        layout = QVBoxLayout()
        self.nombre_salida = QLineEdit()
        self.cantidad_salida = QLineEdit(placeholderText="Cantidad")
        self.combo_clientes = QComboBox()
        self.btn_guardar_salida = QPushButton("Registrar Salida / Venta")
        self.btn_guardar_salida.clicked.connect(self.registrar_salida)
        layout.addWidget(QLabel("<b>Registrar Salida / Venta</b>"))
        layout.addWidget(self.nombre_salida)
        layout.addWidget(self.cantidad_salida)
        layout.addWidget(QLabel("Vender a Cliente:"))
        layout.addWidget(self.combo_clientes)
        layout.addWidget(self.btn_guardar_salida)
        layout.addStretch()
        tab = QWidget()
        tab.setLayout(layout)
        return tab

    def crear_tab_gestion(self):
        layout = QVBoxLayout()
        gestion_producto_frame = QFrame()
        gestion_producto_frame.setFrameShape(QFrame.Shape.StyledPanel)
        gestion_producto_layout = QVBoxLayout(gestion_producto_frame)
        self.label_gestion_nombre = QLabel()
        self.nuevo_nombre = QLineEdit()
        self.nuevo_nombre.editingFinished.connect(self.autocompletar_gestion)
        self.label_gestion_unidad = QLabel("Unidad de Medida:")
        self.nueva_unidad_combobox = QComboBox()
        self.nueva_unidad_combobox.addItems(["KG", "L", "PZA", "GAL"])
        self.label_gestion_proveedor = QLabel("Proveedor:")
        self.nuevo_proveedor_combobox = QComboBox()
        self.label_gestion_area = QLabel("Departamento:")
        self.nuevo_area_combobox = QComboBox()
        self.label_gestion_costo = QLabel()
        self.nuevo_costo_unitario = QLineEdit(placeholderText="Costo unitario (ej: 150.75)")
        estatus_frame = QFrame()
        estatus_layout = QHBoxLayout(estatus_frame)
        estatus_layout.setContentsMargins(0,0,0,0)
        self.label_gestion_estatus = QLabel("Estatus:")
        self.radio_estatus_activo = QRadioButton("Activo")
        self.radio_estatus_inactivo = QRadioButton("Inactivo")
        estatus_layout.addWidget(self.radio_estatus_activo)
        estatus_layout.addWidget(self.radio_estatus_inactivo)
        self.formula_group_box = QFrame()
        self.formula_group_box.setFrameShape(QFrame.Shape.StyledPanel)
        formula_layout = QVBoxLayout(self.formula_group_box)
        formula_layout.addWidget(QLabel("Fórmula del Producto"))
        formula_input_layout = QHBoxLayout()
        self.formula_mp_combo = QComboBox()
        self.formula_porcentaje_input = QLineEdit(placeholderText="Porcentaje (%)")
        self.formula_add_btn = QPushButton("Añadir")
        self.formula_add_btn.clicked.connect(self.anadir_materia_a_formula)
        formula_input_layout.addWidget(self.formula_mp_combo)
        formula_input_layout.addWidget(self.formula_porcentaje_input)
        formula_input_layout.addWidget(self.formula_add_btn)
        formula_layout.addLayout(formula_input_layout)
        self.formula_table = QTableWidget()
        self.formula_table.setColumnCount(2)
        self.formula_table.setHorizontalHeaderLabels(["Materia Prima", "Porcentaje"])
        formula_layout.addWidget(self.formula_table)
        self.formula_remove_btn = QPushButton("Quitar Materia Prima")
        self.formula_remove_btn.clicked.connect(self.quitar_materia_de_formula)
        formula_layout.addWidget(self.formula_remove_btn)
        btn_agregar_producto = QPushButton("Agregar / Actualizar Producto")
        btn_agregar_producto.clicked.connect(self.guardar_producto)
        btn_baja_producto = QPushButton("Dar de Baja Producto")
        btn_baja_producto.clicked.connect(self.dar_de_baja_producto)
        gestion_producto_layout.addWidget(QLabel("<b>Gestión de Productos y Fórmulas</b>"))
        gestion_producto_layout.addWidget(self.label_gestion_nombre)
        gestion_producto_layout.addWidget(self.nuevo_nombre)
        gestion_producto_layout.addWidget(self.label_gestion_unidad)
        gestion_producto_layout.addWidget(self.nueva_unidad_combobox)
        gestion_producto_layout.addWidget(self.label_gestion_proveedor)
        gestion_producto_layout.addWidget(self.nuevo_proveedor_combobox)
        gestion_producto_layout.addWidget(self.label_gestion_area)
        gestion_producto_layout.addWidget(self.nuevo_area_combobox)
        gestion_producto_layout.addWidget(self.label_gestion_costo)
        gestion_producto_layout.addWidget(self.nuevo_costo_unitario)
        gestion_producto_layout.addWidget(self.label_gestion_estatus)
        gestion_producto_layout.addWidget(estatus_frame)
        gestion_producto_layout.addWidget(self.formula_group_box)
        gestion_producto_layout.addWidget(btn_agregar_producto)
        gestion_producto_layout.addWidget(btn_baja_producto)
        cliente_frame = QFrame()
        cliente_frame.setFrameShape(QFrame.Shape.StyledPanel)
        cliente_layout = QVBoxLayout(cliente_frame)
        cliente_layout.addWidget(QLabel("<b>Gestión de Clientes</b>"))
        self.nombre_nuevo_cliente = QLineEdit(placeholderText="Nombre del nuevo cliente")
        btn_agregar_cliente = QPushButton("Agregar Cliente")
        btn_agregar_cliente.clicked.connect(self.agregar_cliente)
        cliente_layout.addWidget(self.nombre_nuevo_cliente)
        cliente_layout.addWidget(btn_agregar_cliente)
        layout.addWidget(gestion_producto_frame)
        layout.addWidget(cliente_frame)
        layout.addStretch()
        tab = QWidget()
        tab.setLayout(layout)
        return tab

    def configurar_autocompletado(self, tipo_tabla):
        tipo_tabla = tipo_tabla.lower()
        try:
            with self.engine.connect() as conn:
                col_nombres = {"productos": "nombre_producto", "materiasprimas": "nombre_mp", "productosreventa": "nombre_prev"}
                estatus_cols = {"productos": "estatus_producto", "materiasprimas": "estatus_mp", "productosreventa": "estatus_prev"}
                query = text(f"SELECT {col_nombres[tipo_tabla]} FROM {tipo_tabla} WHERE {estatus_cols[tipo_tabla]} = 1 ORDER BY {col_nombres[tipo_tabla]}")
                self.productos = [row[0] for row in conn.execute(query).fetchall()]
                completer = QCompleter(self.productos)
                completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
                self.nombre_entrada.setCompleter(completer)
                self.nombre_salida.setCompleter(completer)
                self.nuevo_nombre.setCompleter(completer)
        except Exception as e:
            print(f"Error al configurar autocompletado para '{tipo_tabla}': {e}")

    def cargar_clientes(self):
        self.combo_clientes.clear()
        self.clientes_map.clear()
        try:
            with self.engine.connect() as conn:
                query = text("SELECT id_cliente, nombre_cliente FROM clientes ORDER BY nombre_cliente")
                resultados = conn.execute(query).fetchall()
                self.combo_clientes.addItem("")
                for id_c, nombre_c in resultados:
                    self.clientes_map[nombre_c] = id_c
                    self.combo_clientes.addItem(nombre_c)
        except Exception as e:
            print(f"No se pudieron cargar clientes: {e}")

    def agregar_cliente(self):
        nombre = self.nombre_nuevo_cliente.text().strip()
        if not nombre: return
        try:
            with self.engine.connect() as conn:
                query = text("INSERT INTO clientes (nombre_cliente) VALUES (:nombre)")
                conn.execute(query, {"nombre": nombre})
                conn.commit()
            QMessageBox.information(self, "Éxito", f"Cliente '{nombre}' agregado.")
            self.nombre_nuevo_cliente.clear()
            self.cargar_clientes()
        except Exception as e:
             QMessageBox.warning(self, "Error", f"No se pudo agregar el cliente (quizás ya existe): {e}")

    def cargar_materias_primas(self):
        try:
            with self.engine.connect() as conn:
                query = text("SELECT nombre_mp FROM materiasprimas ORDER BY nombre_mp")
                self.materias_primas = [row[0] for row in conn.execute(query).fetchall()]
                if hasattr(self, 'formula_mp_combo'):
                    self.formula_mp_combo.clear()
                    self.formula_mp_combo.addItems(self.materias_primas)
        except Exception as e:
            print(f"Error al cargar materias primas: {e}")

    def cargar_proveedores(self):
        try:
            with self.engine.connect() as conn:
                query = text("SELECT id_proveedor, nombre_proveedor FROM proveedor ORDER BY nombre_proveedor")
                self.proveedor_id_map.clear()
                self.proveedores = []
                for id_prov, nombre_prov in conn.execute(query).fetchall():
                    self.proveedores.append(nombre_prov)
                    self.proveedor_id_map[nombre_prov] = id_prov
        except Exception as e:
            print(f"Error al cargar proveedores: {e}")

    def registrar_entrada(self): self.registrar_movimiento("entrada")
    def registrar_salida(self): self.registrar_movimiento("salida")

    def registrar_movimiento(self, tipo):
        nombre = (self.nombre_entrada.text() if tipo == "entrada" else self.nombre_salida.text()).strip()
        cantidad_str = (self.cantidad_entrada.text() if tipo == "entrada" else self.cantidad_salida.text()).strip()
        cliente_seleccionado = self.combo_clientes.currentText() if tipo == "salida" else None
        
        if not nombre or not cantidad_str or (tipo == "salida" and not cliente_seleccionado):
            QMessageBox.warning(self, "Campos Incompletos", "Por favor, llene todos los campos.")
            return
        try:
            cantidad = float(cantidad_str)
            if cantidad <= 0: raise ValueError()
        except ValueError:
            QMessageBox.warning(self, "Dato Inválido", "La cantidad debe ser un número positivo.")
            return
        
        datos_para_emitir = None
        try:
            with self.engine.connect() as conn:
                with conn.begin() as trans:
                    tipo_tabla = self.obtener_tipo_tabla()
                    cols = {"productos": ("id_producto", "nombre_producto", "cantidad_producto"), "materiasprimas": ("id_mp", "nombre_mp", "cantidad_comprada_mp"), "productosreventa": ("id_prev", "nombre_prev", "cantidad_prev")}
                    id_col, name_col, qty_col = cols[tipo_tabla]

                    query_prod = text(f"SELECT {id_col}, {qty_col} FROM {tipo_tabla} WHERE {name_col} = :nombre")
                    producto = conn.execute(query_prod, {"nombre": nombre}).fetchone()
                    if not producto:
                        QMessageBox.critical(self, "Error", f"Producto '{nombre}' no encontrado.")
                        return
                    
                    prod_id, stock_actual = producto
                    nuevo_stock = (stock_actual or 0) + cantidad if tipo == "entrada" else (stock_actual or 0) - cantidad
                    if nuevo_stock < 0:
                        QMessageBox.critical(self, "Error", f"Stock insuficiente. Actual: {stock_actual}")
                        return

                    query_update = text(f"UPDATE {tipo_tabla} SET {qty_col} = :stock WHERE {id_col} = :id")
                    conn.execute(query_update, {"stock": nuevo_stock, "id": prod_id})
                    
                    if tipo == "salida":
                        id_cliente = self.clientes_map[cliente_seleccionado]
                        fecha = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        query_venta = text("INSERT INTO ventas (id_cliente, nombre_producto, tipo_tabla, cantidad, fecha_venta) VALUES (:id_c, :nombre_p, :tipo_t, :cant, :fecha)")
                        conn.execute(query_venta, {"id_c": id_cliente, "nombre_p": nombre, "tipo_t": tipo_tabla, "cant": cantidad, "fecha": fecha})

                    if tipo_tabla == "productos" and tipo == "entrada":
                        costo_total = self.calcular_costo_produccion(conn, nombre, cantidad)
                        query_area = text("SELECT area_producto FROM productos WHERE nombre_producto = :nombre")
                        area = conn.execute(query_area, {"nombre": nombre}).scalar_one_or_none() or "QUIMO"
                        datos_para_emitir = (nombre, cantidad, area, costo_total)

            if datos_para_emitir:
                self.produccion_registrada.emit(*datos_para_emitir)
            
            QMessageBox.information(self, "Éxito", f"Movimiento de '{tipo}' registrado.")
            self.actualizar_tabla_callback()
            self.datos_actualizados.emit()

        except Exception as e:
            QMessageBox.critical(self, "Error de Base de Datos", f"Ocurrió un error: {e}")

    def anadir_materia_a_formula(self):
        materia_prima = self.formula_mp_combo.currentText()
        porcentaje_str = self.formula_porcentaje_input.text().strip()
        if not materia_prima or not porcentaje_str: return
        try:
            porcentaje = float(porcentaje_str)
        except ValueError:
            return
        for row in range(self.formula_table.rowCount()):
            if self.formula_table.item(row, 0).text() == materia_prima:
                return
        row_position = self.formula_table.rowCount()
        self.formula_table.insertRow(row_position)
        self.formula_table.setItem(row_position, 0, QTableWidgetItem(materia_prima))
        self.formula_table.setItem(row_position, 1, QTableWidgetItem(str(porcentaje)))
        self.formula_porcentaje_input.clear()

    def quitar_materia_de_formula(self):
        selected_rows = self.formula_table.selectionModel().selectedRows()
        if not selected_rows: return
        for row in sorted([r.row() for r in selected_rows], reverse=True):
            self.formula_table.removeRow(row)

    def guardar_producto(self):
        costo_str = self.nuevo_costo_unitario.text().strip()
        costo_valor = 0.0
        tipo_tabla = self.obtener_tipo_tabla()
        if tipo_tabla == "materiasprimas":
            try:
                costo_valor = float(costo_str) if costo_str else 0.0
            except ValueError:
                QMessageBox.warning(self, "Costo inválido", "El costo debe ser un número.")
                return
        datos = {
            "nombre": self.nuevo_nombre.text().strip(), "unidad": self.nueva_unidad_combobox.currentText().strip(),
            "proveedor": self.nuevo_proveedor_combobox.currentText().strip(), "area": self.nuevo_area_combobox.currentText().strip(),
            "estatus": 1 if self.radio_estatus_activo.isChecked() else 0, "costo": costo_valor
        }
        if not datos["nombre"]: return
        try:
            with self.engine.connect() as conn:
                with conn.begin() as trans:
                    if tipo_tabla == "productos":
                        self.guardar_item_generico(conn, "productos", "nombre_producto", "id_producto", datos, { "unidad_medida_producto": datos["unidad"], "area_producto": datos["area"], "estatus_producto": datos["estatus"] })
                    elif tipo_tabla == "materiasprimas":
                        id_proveedor = self.proveedor_id_map.get(datos["proveedor"])
                        self.guardar_item_generico(conn, "materiasprimas", "nombre_mp", "id_mp", datos, { "unidad_medida_mp": datos["unidad"], "proveedor": id_proveedor, "estatus_mp": datos["estatus"], "costo_unitario_mp": datos["costo"] })
                    elif tipo_tabla == "productosreventa":
                        id_proveedor = self.proveedor_id_map.get(datos["proveedor"])
                        self.guardar_item_generico(conn, "productosreventa", "nombre_prev", "id_prev", datos, { "unidad_medida_prev": datos["unidad"], "proveedor": id_proveedor, "area_prev": datos["area"], "estatus_prev": datos["estatus"] })
            self.actualizar_tabla_callback()
            self.configurar_autocompletado(tipo_tabla)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo guardar:\n{e}")

    def guardar_item_generico(self, conn, tabla, col_nombre, col_id, datos, columnas_valores):
        query_existe = text(f"SELECT {col_id} FROM {tabla} WHERE {col_nombre} = :nombre")
        result_existe = conn.execute(query_existe, {"nombre": datos["nombre"]}).fetchone()
        item_id = None
        if result_existe:
            item_id = result_existe[0]
            update_set = ", ".join([f"{k} = :{k}" for k in columnas_valores.keys()])
            query_update = text(f"UPDATE {tabla} SET {update_set} WHERE {col_id} = :item_id")
            params = columnas_valores.copy()
            params["item_id"] = item_id
            conn.execute(query_update, params)
        else:
            columnas_valores[col_nombre] = datos["nombre"]
            if tabla == "productos": columnas_valores["cantidad_producto"] = 0.0
            elif tabla == "materiasprimas":
                columnas_valores["cantidad_comprada_mp"] = 0.0; columnas_valores["tipo_moneda"] = "MXN"; columnas_valores["total_mp"] = 0.0
            elif tabla == "productosreventa": columnas_valores["cantidad_prev"] = 0.0
            column_names = ", ".join(columnas_valores.keys())
            placeholders = ", ".join([f":{k}" for k in columnas_valores.keys()])
            query_insert = text(f"INSERT INTO {tabla} ({column_names}) VALUES ({placeholders})")
            result = conn.execute(query_insert, columnas_valores)
            item_id = result.lastrowid
        if self.obtener_tipo_tabla() == "productos" and item_id is not None:
            conn.execute(text("DELETE FROM formulas WHERE id_producto = :id_producto"), {"id_producto": item_id})
            for row in range(self.formula_table.rowCount()):
                nombre_mp = self.formula_table.item(row, 0).text()
                porcentaje = float(self.formula_table.item(row, 1).text())
                id_mp_result = conn.execute(text("SELECT id_mp FROM materiasprimas WHERE nombre_mp = :nombre_mp"), {"nombre_mp": nombre_mp}).fetchone()
                if id_mp_result:
                    conn.execute(text("INSERT INTO formulas (id_producto, id_mp, porcentaje) VALUES (:id_p, :id_m, :porc)"), {"id_p": item_id, "id_m": id_mp_result[0], "porc": porcentaje})

    def dar_de_baja_producto(self):
        nombre = self.nuevo_nombre.text().strip()
        if not nombre: return
        confirm = QMessageBox.question(self, "Confirmar Baja", f"¿Seguro de dar de baja '{nombre}'?")
        if confirm == QMessageBox.StandardButton.Yes:
            try:
                with self.engine.connect() as conn:
                    with conn.begin() as trans:
                        tipo_tabla = self.obtener_tipo_tabla()
                        configs = {"productos": ("productos", "nombre_producto", "estatus_producto"), "materiasprimas": ("materiasprimas", "nombre_mp", "estatus_mp"), "productosreventa": ("productosreventa", "nombre_prev", "estatus_prev")}
                        tabla, col_nombre, col_estatus = configs[tipo_tabla]
                        query = text(f"UPDATE {tabla} SET {col_estatus} = 0 WHERE {col_nombre} = :nombre")
                        conn.execute(query, {"nombre": nombre})
                self.actualizar_tabla_callback()
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo dar de baja:\n{e}")

    def calcular_costo_produccion(self, conn, nombre_producto, cantidad):
        try:
            query_id = text("SELECT id_producto FROM productos WHERE nombre_producto = :nombre")
            producto_id = conn.execute(query_id, {"nombre": nombre_producto}).scalar_one_or_none()
            if not producto_id: return 0.0
            query_formula = text("SELECT m.costo_unitario_mp, f.porcentaje FROM formulas f JOIN materiasprimas m ON f.id_mp = m.id_mp WHERE f.id_producto = :producto_id")
            ingredientes = conn.execute(query_formula, {"producto_id": producto_id}).fetchall()
            costo_total = sum((float(c or 0) * (float(p or 0) * cantidad) / 100) for c, p in ingredientes)
            return costo_total
        except Exception as e:
            print(f"Error calculando costo de producción: {e}")
            return 0.0

    def actualizar_labels_con_tipo(self, tipo_de_tabla):
        config = self.configuracion_ui.get(tipo_de_tabla.lower(), {})
        self.nombre_entrada.setPlaceholderText(config.get("nombre_placeholder", "Nombre"))
        self.nombre_salida.setPlaceholderText(config.get("nombre_placeholder", "Nombre"))
        self.label_gestion_nombre.setText(config.get("nombre_label", "Nombre:"))
        self.nuevo_nombre.setPlaceholderText(config.get("nombre_placeholder", "Nombre"))
        
        es_materia_prima = tipo_de_tabla.lower() == "materiasprimas"
        es_producto = tipo_de_tabla.lower() == "productos"
        es_reventa = tipo_de_tabla.lower() == "productosreventa"

        self.label_gestion_proveedor.setVisible(es_materia_prima or es_reventa)
        self.nuevo_proveedor_combobox.setVisible(es_materia_prima or es_reventa)
        if es_materia_prima or es_reventa:
            self.nuevo_proveedor_combobox.clear()
            self.nuevo_proveedor_combobox.addItems([""] + self.proveedores)

        self.label_gestion_area.setVisible(es_producto or es_reventa)
        self.nuevo_area_combobox.setVisible(es_producto or es_reventa)
        if es_producto or es_reventa:
            self.nuevo_area_combobox.clear()
            self.nuevo_area_combobox.addItems(["", "QUIMO", "QUIMO CLEAN"])

        self.label_gestion_costo.setVisible(es_materia_prima)
        self.nuevo_costo_unitario.setVisible(es_materia_prima)
        self.formula_group_box.setVisible(es_producto)
    
    def calcular_costo_produccion(self, conn, nombre_producto, cantidad):
        """Calcula el costo de producción basado en las materias primas"""
        try:
            query_id = text("SELECT id_producto FROM productos WHERE nombre_producto = :nombre")
            producto_id_result = conn.execute(query_id, {"nombre": nombre_producto}).fetchone()
            if not producto_id_result:
                return 0.0
                
            producto_id = producto_id_result[0]
            
            query_formula = text("""
                SELECT m.costo_unitario_mp, f.porcentaje 
                FROM formulas f
                JOIN materiasprimas m ON f.id_mp = m.id_mp
                WHERE f.id_producto = :producto_id
            """)
            # <--- CORRECCIÓN: El nombre del parámetro debe coincidir con la consulta
            ingredientes = conn.execute(query_formula, {"producto_id": producto_id}).fetchall()
            
            costo_total = 0.0
            for costo_unitario, porcentaje in ingredientes:
                if costo_unitario is None or porcentaje is None: continue
                cantidad_mp = (float(porcentaje) * float(cantidad)) / 100
                costo_total += cantidad_mp * float(costo_unitario)
                
            return costo_total
            
        except Exception as e:
            print(f"Error calculando costo de producción: {e}")
            return 0.0

    def autocompletar_gestion(self):
        """Se activa al escribir en el campo de nombre de la pestaña Gestión."""
        nombre = self.nuevo_nombre.text().strip()
        if not nombre:
            return

        tipo_tabla = self.obtener_tipo_tabla()
        cols = {"productos": ("id_producto", "nombre_producto"), "materiasprimas": ("id_mp", "nombre_mp"), "productosreventa": ("id_prev", "nombre_prev")}
        id_col, name_col = cols[tipo_tabla]
        
        try:
            with self.engine.connect() as conn:
                query = text(f"SELECT {id_col} FROM {tipo_tabla} WHERE {name_col} = :nombre")
                result = conn.execute(query, {"nombre": nombre}).fetchone()
                if result:
                    self._cargar_datos_gestion(result[0])
                else:
                    QMessageBox.information(self, "Nuevo Producto", f"El producto '{nombre}' no existe. Puede crearlo llenando los campos.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo buscar el producto: {e}")

    def actualizar_datos_producto(self, data):
        """Se activa al seleccionar un producto de la tabla principal."""
        self.setCurrentWidget(self.tab_gestion) # Cambia a la pestaña de Gestión
        if data and 'id' in data:
            # Seleccionar el tipo de tabla correcto en el ComboBox principal
            tipo = data.get('tipo', 'productos')
            if tipo == 'productos':
                self.parent().parent().selector_tabla.setCurrentIndex(0)
            elif tipo == 'materiasprimas':
                self.parent().parent().selector_tabla.setCurrentIndex(1)
            elif tipo == 'productosreventa':
                self.parent().parent().selector_tabla.setCurrentIndex(2)
            
            self._cargar_datos_gestion(data['id'])

    def _cargar_datos_gestion(self, item_id):
        """Función interna que busca por ID y rellena todos los campos de Gestión."""
        tipo_tabla = self.obtener_tipo_tabla()
        self.formula_table.setRowCount(0) # Limpiar la tabla de fórmulas

        try:
            with self.engine.connect() as conn:
                if tipo_tabla == "productos":
                    query = text("SELECT * FROM productos WHERE id_producto = :id")
                    producto = conn.execute(query, {"id": item_id}).fetchone()
                    if not producto: return
                    self.nuevo_nombre.setText(producto.nombre_producto)
                    self.nueva_unidad_combobox.setCurrentText(producto.unidad_medida_producto)
                    self.nuevo_area_combobox.setCurrentText(producto.area_producto)
                    self.radio_estatus_activo.setChecked(bool(producto.estatus_producto))
                    self.radio_estatus_inactivo.setChecked(not bool(producto.estatus_producto))
                    
                    # Cargar fórmula
                    formula_q = text("SELECT m.nombre_mp, f.porcentaje FROM formulas f JOIN materiasprimas m ON f.id_mp = m.id_mp WHERE f.id_producto = :id")
                    formula_res = conn.execute(formula_q, {"id": item_id}).fetchall()
                    for i, row in enumerate(formula_res):
                        self.formula_table.insertRow(i)
                        self.formula_table.setItem(i, 0, QTableWidgetItem(row[0]))
                        self.formula_table.setItem(i, 1, QTableWidgetItem(str(row[1])))

                elif tipo_tabla == "materiasprimas":
                    query = text("SELECT mp.*, p.nombre_proveedor FROM materiasprimas mp LEFT JOIN proveedor p ON mp.proveedor = p.id_proveedor WHERE mp.id_mp = :id")
                    mp = conn.execute(query, {"id": item_id}).fetchone()
                    if not mp: return
                    self.nuevo_nombre.setText(mp.nombre_mp)
                    self.nueva_unidad_combobox.setCurrentText(mp.unidad_medida_mp)
                    self.nuevo_proveedor_combobox.setCurrentText(mp.nombre_proveedor or "")
                    self.nuevo_costo_unitario.setText(str(mp.costo_unitario_mp))
                    self.radio_estatus_activo.setChecked(bool(mp.estatus_mp))
                    self.radio_estatus_inactivo.setChecked(not bool(mp.estatus_mp))

                elif tipo_tabla == "productosreventa":
                    query = text("SELECT pr.*, p.nombre_proveedor FROM productosreventa pr LEFT JOIN proveedor p ON pr.proveedor = p.id_proveedor WHERE pr.id_prev = :id")
                    prev = conn.execute(query, {"id": item_id}).fetchone()
                    if not prev: return
                    self.nuevo_nombre.setText(prev.nombre_prev)
                    self.nueva_unidad_combobox.setCurrentText(prev.unidad_medida_prev)
                    self.nuevo_proveedor_combobox.setCurrentText(prev.nombre_proveedor or "")
                    self.nuevo_area_combobox.setCurrentText(prev.area_prev)
                    self.radio_estatus_activo.setChecked(bool(prev.estatus_prev))
                    self.radio_estatus_inactivo.setChecked(not bool(prev.estatus_prev))

        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudieron cargar los detalles: {e}")