from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.utils import secure_filename
from db import get_connection
import psycopg2.extras
import os
from uuid import UUID # <--- ¡Esta es la importación que resuelve el error!

# =========================================
# CONFIGURACIÓN
# =========================================
app = Flask(__name__)
app.secret_key = "super_secret_key"

UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def allowed_file(filename):
    """Verifica si la extensión del archivo está permitida."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# =========================================
# 🏠 PÁGINA DE INICIO
# =========================================
@app.route('/')
def home():
    """Muestra la página de inicio."""
    return render_template("home.html")

# =========================================
# VISUALIZAR GESTIONAR RESERVAS HTML
# =========================================
@app.route('/gestionar_reservas_html')
def gestionar_reservas_html():
    reservas = [
        {
            'id_reserva': 1,
            'nombre_actividad': 'Misa Dominical',
            'id_actividad': 101,
            'nombre_feligres': 'Juan Pérez',
            'id_feligres': 201,
            'fecha_actividad': '2025-10-25T09:00:00',
            'cupos_reservados': 4,
            'fecha_reserva': '2025-10-20T08:00:00',
            'estado': 'confirmada'
        },
        {
            'id_reserva': 2,
            'nombre_actividad': 'Bautismo Comunitario',
            'id_actividad': 102,
            'nombre_feligres': 'Ana López',
            'id_feligres': 202,
            'fecha_actividad': '2025-11-01T11:00:00',
            'cupos_reservados': 2,
            'fecha_reserva': '2025-10-19T10:00:00',
            'estado': 'pendiente'
        }
    ]
    actividades = [
        {'id_actividad': 101, 'nombre': 'Misa Dominical', 'fecha': '2025-10-25T09:00:00'},
        {'id_actividad': 102, 'nombre': 'Bautismo Comunitario', 'fecha': '2025-11-01T11:00:00'}
    ]
    feligreses = [
        {'id_feligres': 201, 'nombre': 'Juan', 'apellido': 'Pérez'},
        {'id_feligres': 202, 'nombre': 'Ana', 'apellido': 'López'}
    ]
    return render_template(
        'gestionar_reservas.html',
        reservas=reservas,
        actividades=actividades,
        feligreses=feligreses,
        termino=""
    )

# =========================================
# 🔐 LOGIN
# =========================================
@app.route('/login', methods=['GET', 'POST'])
def login():
    """Maneja el inicio de sesión de usuarios."""
    if request.method == 'POST':
        usuario = request.form['usuario']
        password = request.form['password']

        try:
            conn = get_connection()
            with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
                cur.execute(
                    "SELECT * FROM usuarios WHERE nombre_usuario = %s OR correo = %s",
                    (usuario, usuario)
                )
                user = cur.fetchone()

            if user:
                if user['clave_hash'] == password:
                    session['usuario_id'] = str(user['id_usuario'])
                    session['usuario_nombre'] = user['nombre_usuario']
                    session['nombres'] = user['nombres']
                    flash(f"¡Bienvenido {user['nombres']}!", "success")
                    return redirect(url_for("dashboard"))
                else:
                    flash('Contraseña incorrecta', 'danger')
            else:
                flash('Usuario no encontrado', 'danger')

        except Exception as e:
            flash(f"Error al conectar con la base de datos: {e}", 'danger')

    return render_template('login.html', hide_navbar=True, hide_footer=True)

# =========================================
# 🧍 REGISTRO DE USUARIOS
# =========================================
@app.route('/register', methods=['GET', 'POST'])
def register():
    """Maneja el registro de nuevos usuarios."""
    if request.method == 'POST':
        nombres = request.form['nombres']
        apellidos = request.form['apellidos']
        correo = request.form['correo']
        nombre_usuario = request.form['usuario']
        password = request.form['password']
        telefono = request.form['telefono']

        try:
            conn = get_connection()
            with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
                cur.execute(
                    "SELECT * FROM usuarios WHERE correo = %s OR nombre_usuario = %s",
                    (correo, nombre_usuario)
                )
                existente = cur.fetchone()

                if existente:
                    flash("El usuario o correo ya están registrados.", "warning")
                else:
                    cur.execute("""
                        INSERT INTO usuarios (nombre_usuario, correo, clave_hash, nombres, apellidos, telefono)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        RETURNING id_usuario
                    """, (nombre_usuario, correo, password, nombres, apellidos, telefono))
                    nuevo_id = cur.fetchone()[0]

                    # Crear registro en perfiles_usuarios
                    cur.execute("""
                        INSERT INTO perfiles_usuarios (usuario_id) VALUES (%s)
                    """, (nuevo_id,))
                    conn.commit()

                    flash("Usuario registrado correctamente. Ahora puedes iniciar sesión.", "success")
                    return redirect(url_for('login'))
        except Exception as e:
            flash(f"Error al registrar usuario: {e}", "danger")

    return render_template('register.html', hide_navbar=True, hide_footer=True)

# =========================================
# 🟣 DASHBOARD
# =========================================
@app.route("/dashboard")
def dashboard():
    """Muestra el panel principal del usuario logueado."""
    if "usuario_nombre" not in session:
        flash("Por favor, inicia sesión primero.", "warning")
        return redirect(url_for("login"))

    return render_template("dashboard.html")

# =========================================
# 🔴 CERRAR SESIÓN
# =========================================
@app.route('/logout')
def logout():
    """Cierra la sesión del usuario."""
    session.clear()
    flash('Sesión cerrada correctamente', 'info')
    return redirect(url_for('home'))

# =========================================
# ✳️ RUTAS ADICIONALES
# =========================================
@app.route('/reservar')
def reservar():
    return "<h2>Página de reservas (próximamente)</h2>"

@app.route('/mis_reservas')
def mis_reservas():
    return "<h2>Mis reservas (próximamente)</h2>"

@app.route("/contacto")
def contacto():
    return "Página de contacto en construcción"

@app.route("/mapareserva")
def mapa():
    """Muestra el mapa con la ubicación de las iglesias."""
    iglesias = []
    try:
        conn = get_connection()
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute("""
                SELECT id_iglesia, nombre, direccion, latitud, longitud, tipo
                FROM iglesias;
            """)
            iglesias = cur.fetchall()
    except Exception as e:
        flash(f"Error al cargar iglesias para el mapa: {e}", "danger")
    finally:
        # Se asume que get_connection() se conecta y debe cerrarse si se maneja manualmente
        pass

    return render_template("mapareserva.html", iglesias=iglesias)


# =========================================
# 👤 PERFIL DE USUARIO
# =========================================
@app.route("/perfil", methods=['GET', 'POST'])
def perfil():
    """Maneja la visualización y actualización del perfil del usuario logueado."""
    if "usuario_id" not in session:
        flash("Por favor, inicia sesión primero.", "warning")
        return redirect(url_for("login"))

    usuario_id = session['usuario_id']
    usuario = None

    # Lógica para actualizar foto (POST)
    if request.method == 'POST':
        if 'foto' in request.files:
            file = request.files['foto']
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                try:
                    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                    conn = get_connection()
                    with conn.cursor() as cur:
                        cur.execute("""
                            UPDATE perfiles_usuarios SET foto_url = %s WHERE usuario_id = %s
                        """, (filename, usuario_id))
                        conn.commit()
                    flash("Foto de perfil actualizada correctamente", "success")
                except Exception as e:
                    flash(f"Error al guardar el archivo o actualizar DB: {e}", "danger")
                return redirect(url_for('perfil'))
            else:
                flash("Archivo no permitido", "danger")

    # Lógica para obtener datos del perfil (GET o después del POST de la foto)
    try:
        conn = get_connection()
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute("""
                SELECT u.nombre_usuario, u.nombres, u.apellidos, u.correo, u.telefono,
                        p.fecha_nacimiento, p.genero, p.direccion, p.codigo_miembro, p.foto_url
                FROM usuarios u
                LEFT JOIN perfiles_usuarios p ON u.id_usuario = p.usuario_id
                WHERE u.id_usuario = %s
            """, (usuario_id,))
            usuario = cur.fetchone()
    except Exception as e:
        flash(f"Error al cargar los datos del perfil: {e}", "danger")

    if not usuario:
        flash("Error: No se pudieron cargar los datos del usuario.", "danger")
        return redirect(url_for("dashboard"))

    return render_template("perfil.html", usuario=usuario)

@app.route("/reservar_iglesia", methods=['POST'])
def reservar_iglesia():
    """Procesa la reserva de una iglesia por parte del usuario."""
    if "usuario_id" not in session:
        flash("Por favor, inicia sesión primero.", "warning")
        return redirect(url_for("login"))

    id_iglesia = request.form['id_iglesia']
    fecha = request.form['fecha']
    hora = request.form['hora']
    usuario_id = session['usuario_id']

    try:
        conn = get_connection()
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO reservas (usuario_id, iglesia_id, fecha, hora)
                VALUES (%s, %s, %s, %s)
            """, (usuario_id, id_iglesia, fecha, hora))
            conn.commit()
        flash("Reserva realizada correctamente", "success")
    except Exception as e:
        flash(f"Error al reservar: {e}", "danger")
    finally:
        pass # La conexión se cerrará automáticamente si se usa 'with', si no, es necesaria una llamada explícita.

    return redirect(url_for('mapa'))


# =========================================
# ⚙️ GESTIÓN DE USUARIOS (Rutas de administrador)
# =========================================

# -------------------------------
# LISTAR USUARIOS (Ruta para GestionarUsuario.html)
# -------------------------------
@app.route("/usuarios")
def lista_usuarios():
    """Ruta principal para listar y gestionar usuarios (renderiza GestionarUsuario.html)."""
    # NOTA: En una app real, esta ruta debería estar protegida con un rol de 'admin'
    try:
        conn = get_connection()
        with conn, conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute("""
                SELECT id_usuario, nombres, apellidos, correo, nombre_usuario, telefono, estado, creado_en
                FROM usuarios
                ORDER BY creado_en DESC;
            """)
            usuarios = cur.fetchall()
        return render_template("GestionarUsuario.html", usuarios=usuarios)
    except Exception as e:
        flash(f"Error al cargar usuarios: {e}", "danger")
        return render_template("GestionarUsuario.html", usuarios=[])

# -------------------------------
# BUSCAR USUARIO
# -------------------------------
@app.route("/usuarios/buscar")
def buscar_usuario():
    """Busca usuarios por término."""
    termino = request.args.get("q", "").strip()
    try:
        conn = get_connection()
        with conn, conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            if termino:
                cur.execute("""
                    SELECT id_usuario, nombres, apellidos, correo, nombre_usuario, telefono, estado, creado_en
                    FROM usuarios
                    WHERE nombres ILIKE %s OR apellidos ILIKE %s
                        OR nombre_usuario ILIKE %s OR correo ILIKE %s
                    ORDER BY creado_en DESC;
                """, (f"%{termino}%", f"%{termino}%", f"%{termino}%", f"%{termino}%"))
            else:
                cur.execute("""
                    SELECT id_usuario, nombres, apellidos, correo, nombre_usuario, telefono, estado, creado_en
                    FROM usuarios
                    ORDER BY creado_en DESC;
                """)
            usuarios = cur.fetchall()
        return render_template("GestionarUsuario.html", usuarios=usuarios, termino=termino)
    except Exception as e:
        flash(f"Error en la búsqueda: {e}", "danger")
        return render_template("GestionarUsuario.html", usuarios=[], termino=termino)

# -------------------------------
# NUEVO USUARIO
# -------------------------------
@app.route("/usuarios/nuevo", methods=["GET", "POST"])
def nuevo_usuario():
    """Muestra el formulario y crea un nuevo usuario (admin)."""
    if request.method == "POST":
        nombre_usuario = request.form["nombre_usuario"]
        correo = request.form["correo"]
        clave_hash = request.form["clave_hash"]
        nombres = request.form["nombres"]
        apellidos = request.form["apellidos"]
        telefono = request.form.get("telefono", "")

        try:
            conn = get_connection()
            with conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO usuarios (nombre_usuario, correo, clave_hash, nombres, apellidos, telefono)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        RETURNING id_usuario
                    """, (nombre_usuario, correo, clave_hash, nombres, apellidos, telefono))
                    nuevo_id = cur.fetchone()[0]
                    # Crear registro en perfiles_usuarios
                    cur.execute("""
                        INSERT INTO perfiles_usuarios (usuario_id) VALUES (%s)
                    """, (nuevo_id,))
                    conn.commit()

            flash("Usuario creado correctamente ✅", "success")
            return redirect(url_for("lista_usuarios"))
        except Exception as e:
            flash(f"Error al crear usuario: {e}", "danger")

    return render_template("usuario_form.html")


# -------------------------------
# VER USUARIO
# -------------------------------
@app.route("/usuarios/<uuid:id_usuario>")
def ver_usuario(id_usuario: UUID):
    """Muestra detalles de un usuario específico (renderiza usuario_ver.html)."""
    try:
        conn = get_connection()
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute("SELECT * FROM usuarios WHERE id_usuario = %s;", (str(id_usuario),))
            usuario = cur.fetchone()
    except Exception as e:
        flash(f"Error de base de datos al buscar usuario: {e}", "danger")
        return redirect(url_for("lista_usuarios"))

    if not usuario:
        flash("Usuario no encontrado ❌", "danger")
        return redirect(url_for("lista_usuarios"))

    return render_template("usuario_ver.html", usuario=usuario)


# -------------------------------
# DAR DE BAJA/ELIMINAR/MODIFICAR (Implementadas como POST)
# -------------------------------
@app.route("/usuarios/<uuid:id_usuario>/baja", methods=["POST"])
def baja_usuario(id_usuario: UUID):
    """Cambia el estado de un usuario a 'inactivo'."""
    try:
        conn = get_connection()
        with conn:
            with conn.cursor() as cur:
                cur.execute("UPDATE usuarios SET estado = 'inactivo' WHERE id_usuario = %s;", (str(id_usuario),))
            conn.commit()
        flash("Usuario dado de baja correctamente ⛔", "warning")
    except Exception as e:
        flash(f"Error al dar de baja al usuario: {e}", "danger")

    return redirect(url_for("lista_usuarios"))

@app.route("/usuarios/<uuid:id_usuario>/eliminar", methods=["POST"])
def eliminar_usuario(id_usuario: UUID):
    """Elimina permanentemente un usuario."""
    try:
        conn = get_connection()
        with conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM usuarios WHERE id_usuario = %s;", (str(id_usuario),))
            conn.commit()
        flash("Usuario eliminado correctamente 🗑️", "info")
    except Exception as e:
        flash(f"Error al eliminar al usuario: {e}", "danger")

    return redirect(url_for("lista_usuarios"))

@app.route("/usuarios/modificar", methods=["POST"])
def modificar_usuario():
    """Modifica los datos de un usuario existente."""
    id_usuario = request.form.get("id_usuario")
    nombre_usuario = request.form.get("nombre_usuario")
    correo = request.form.get("correo")
    nombres = request.form.get("nombres")
    apellidos = request.form.get("apellidos")
    telefono = request.form.get("telefono", "")
    estado = request.form.get("estado", "activo")

    if not id_usuario or not nombre_usuario or not correo or not nombres or not apellidos:
        flash("Faltan datos obligatorios para modificar el usuario.", "warning")
        return redirect(url_for("lista_usuarios"))

    try:
        conn = get_connection()
        with conn:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE usuarios
                    SET nombre_usuario = %s,
                        correo = %s,
                        nombres = %s,
                        apellidos = %s,
                        telefono = %s,
                        estado = %s,
                        actualizado_en = now()
                    WHERE id_usuario = %s
                """, (
                    nombre_usuario,
                    correo,
                    nombres,
                    apellidos,
                    telefono,
                    estado,
                    id_usuario
                ))
            conn.commit()

        flash("Usuario modificado correctamente 📝", "success")

    except Exception as e:
        flash("Error al modificar el usuario ❌", "danger")

    return redirect(url_for("lista_usuarios"))
from datetime import datetime

def format_datetime(value, format="%d/%m/%Y %H:%M"):
    """Filtro para formatear objetos TIMESTAMPTZ de PostgreSQL en la plantilla HTML."""
    if value is None:
        return ""
    if isinstance(value, str):
        # Intenta parsear si ya es un string (aunque no debería serlo si viene directo de psycopg2)
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            return value # Retorna el valor original si no puede parsear
            
    # Asume que 'value' es un objeto datetime/timestamptz
    return value.strftime(format)

# Registra el filtro en el entorno de Jinja2 (DEBE ir ANTES de cualquier ruta)
app.jinja_env.filters['datetime'] = format_datetime

# =========================================
# � DOCUMENTOS REQUERIDOS
# =========================================
REQUIRED_DOCUMENTS = [
    {
        'id': '1',
        'nombre': 'Documento de Identidad',
        'descripcion': 'Documento nacional de identidad vigente.'
    },
    {
        'id': '2',
        'nombre': 'Certificado de Bautismo',
        'descripcion': 'Certificado de bautismo emitido por la parroquia correspondiente.'
    },
    {
        'id': '3',
        'nombre': 'Comprobante de Domicilio',
        'descripcion': 'Documento que acredite su residencia actual.'
    }
]

# =========================================
# �🔍 CONSULTAR DISPONIBILIDAD (RCUA)
# =========================================
@app.route('/consultar_disponibilidad', methods=['GET'])
def consultar_disponibilidad():
    """Muestra el formulario de filtros y la lista de actividades litúrgicas disponibles."""
    
    # Obtener parámetros de la URL (filtros)
    sacramento_id_filtro = request.args.get('sacramento_id', '')
    iglesia_id_filtro = request.args.get('iglesia_id', '')
    fecha_min_filtro = request.args.get('fecha_min', '')
    
    actividades = []
    iglesias = []
    sacramentos = []
    
    try:
        conn = get_connection()
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            
            # 1. Obtener la lista de sacramentos para el filtro
            cur.execute("SELECT id_sacramento, nombre FROM sacramentos ORDER BY nombre;")
            sacramentos = cur.fetchall()
            
            # 2. Obtener la lista de iglesias para el filtro
            cur.execute("SELECT id_iglesia, nombre FROM iglesias ORDER BY nombre;")
            iglesias = cur.fetchall()
            
            # 3. Construir la consulta de actividades
            base_query = """
                SELECT 
                    al.id_actividad, al.titulo, al.fecha, al.capacidad, 
                    i.nombre AS iglesia_nombre, 
                    s.nombre AS sacramento_nombre,
                    -- Calcular reservas hechas (solo pendiente y confirmada)
                    COALESCE(SUM(r.cantidad), 0) AS reservas_hechas 
                FROM actividades_liturgicas al
                JOIN iglesias i ON al.iglesia_id = i.id_iglesia
                JOIN sacramentos s ON al.sacramento_id = s.id_sacramento
                LEFT JOIN reservas r 
                    ON al.id_actividad = r.actividad_id 
                    AND r.estado IN ('pendiente', 'confirmada') -- Considera cupos ocupados
                WHERE 1=1
            """
            params = {}
            conditions = []
            
            # Aplicar filtros
            if sacramento_id_filtro:
                conditions.append("al.sacramento_id = %(sacramento_id)s")
                params['sacramento_id'] = int(sacramento_id_filtro)
                
            if iglesia_id_filtro:
                conditions.append("al.iglesia_id = %(iglesia_id)s")
                params['iglesia_id'] = int(iglesia_id_filtro)
                
            if fecha_min_filtro:
                conditions.append("al.fecha >= %(fecha_min)s")
                params['fecha_min'] = fecha_min_filtro
            else:
                # Por defecto, solo muestra actividades futuras (desde hoy)
                conditions.append("al.fecha >= NOW()")
            
            # Armar la consulta final
            if conditions:
                base_query += " AND " + " AND ".join(conditions)
                
            base_query += """
                GROUP BY al.id_actividad, al.titulo, al.fecha, al.capacidad, i.nombre, s.nombre
                HAVING al.capacidad > COALESCE(SUM(r.cantidad), 0) -- Solo muestra si hay cupos disponibles
                ORDER BY al.fecha ASC;
            """
            
            cur.execute(base_query, params)
            actividades = cur.fetchall()

            # DEBUG: Opcional, puedes imprimir la consulta y los parámetros para verificar
            # print(f"Query: {cur.query}")
            
    except Exception as e:
        flash(f"Error al consultar la disponibilidad: {e}", "danger")
        # En caso de error, las listas estarán vacías y se mostrará un mensaje.
        
    # Renderiza la plantilla con todos los datos
    return render_template(
        "consultarDisponibilidadActividad.html", 
        actividades=actividades, 
        iglesias=iglesias, 
        sacramentos=sacramentos,
        # Variables para mantener el estado de los filtros
        seleccion_sacramento=sacramento_id_filtro,
        seleccion_iglesia=iglesia_id_filtro,
        fecha_min=fecha_min_filtro
    )



@app.route('/confirmar-documentos', methods=['GET', 'POST'])
def confirmar_documentos():
    """
    Maneja la visualización (GET) y el procesamiento (POST)
    de la confirmación de documentos.
    """
    # Si el usuario envía el formulario (POST)
    if request.method == 'POST':
        # 1. Obtener las IDs de los documentos que fueron marcados
        confirmaciones = request.form.getlist('documento_aceptado')
        
        # 2. Obtener las IDs que *deben* estar presentes
        documentos_esperados = {doc['id'] for doc in REQUIRED_DOCUMENTS}
        
        # 3. Validación crucial en el servidor
        if documentos_esperados != set(confirmaciones):
            # Si la validación falla (faltan documentos)
            flash('ERROR: Debes aceptar todos los documentos para continuar.', 'error')
            # Renderiza la misma página con el error
            return render_template('confirmar_documentos.html', documentos=REQUIRED_DOCUMENTS)
        
        # 4. Lógica de éxito: Si todos los documentos fueron confirmados
        
        # *** Aquí va tu lógica para guardar en la base de datos ***
        print(f"✅ Documentos confirmados y registrados: {confirmaciones}")
        
        # 5. Feedback y Redirección
        flash('¡Documentos confirmados con éxito! Puedes continuar.', 'success')
        return redirect(url_for('home')) # Redirige a la página de inicio

    # Si el usuario simplemente visita la página (GET)
    return render_template('confirmar_documentos.html', documentos=REQUIRED_DOCUMENTS)
def obtener_historial_reservas(user_id):
    """Simula una consulta a la base de datos para obtener las reservas del usuario."""
    # En un entorno real, usarías user_id para filtrar las reservas de la DB
    if user_id == 5:
        return [
            {
                "id": "R001",
                "actividad": "Misa Dominical Principal",
                "sacramento": "Eucaristía",
                "fecha": "25/10/2025",
                "hora": "09:00 AM",
                "iglesia": "Catedral de Chiclayo",
                "estado": "Confirmada",
                "documentos_estado": "Verificados"
            },
            {
                "id": "R002",
                "actividad": "Bautismo Comunitario",
                "sacramento": "Bautismo",
                "fecha": "01/11/2025",
                "hora": "11:00 AM",
                "iglesia": "Parroquia San Antonio",
                "estado": "Pendiente de Pago",
                "documentos_estado": "Pendiente"
            },
            {
                "id": "R003",
                "actividad": "Misa Diaria",
                "sacramento": "Eucaristía",
                "fecha": "05/10/2025",
                "hora": "07:00 PM",
                "iglesia": "Iglesia San José",
                "estado": "Completada",
                "documentos_estado": "No Requeridos"
            },
        ]
    return [] # Retorna lista vacía si no hay reservas

# 🔑 RUTA PRINCIPAL: Consultar Historial de Reservas
@app.route('/historial-reservas', methods=['GET'])
def consultar_historial_reservas_usuario():
    # Simulamos obtener el ID del usuario logeado
    user_id = 5 
    
    # Obtener los datos del historial simulado
    historial = obtener_historial_reservas(user_id)
    
    return render_template(
        'consultarHistorialReservas.html',
        historial=historial
    )



# =========================================
# INICIAR APP
# =========================================
if __name__ == "__main__":
    app.run(debug=True)
