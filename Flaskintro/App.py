#Importamos elementos de flask
from flask import Flask,render_template, redirect, request, url_for,session, flash
#Importamos MySQL para usar en flask
from flask_mysqldb import MySQL
#Importamos librerias que nos permiten hacer un hash y comprobar que el hash coincida con una contraseña
from werkzeug.security import generate_password_hash, check_password_hash
print(generate_password_hash("12345"))
#Creamos la instancia para el proyecto
app= Flask(__name__)

#Permite cargar las vistas cuando se modifican
app.config["TEMPLATES_AUTO_RELOAD"]=True

#Configuración de la conexión
app.config['MYSQL_HOST']= 'localhost'
app.config['MYSQL_USER']= 'root'
app.config['MYSQL_PASSWORD']= ''
app.config['MYSQL_DB']= 'dbflask'
app.secret_key='mysecretkey'
mysql=MySQL(app)
#Creación de rutas
@app.route("/")
#nombramos la función como home
def home():
    #retornamos un mensaje
    return render_template("login.html")

#Ruta para el registro
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        #--------------- metodos solo user ---------------
        nombre = request.form["nombre"]
        apellido_p = request.form["apellido_p"]
        apellido_m = request.form["apellido_m"]
        correo = request.form["correo"]
        password = request.form["password"]
        #--------------- conexion con bd ---------------
        con = mysql.connection.cursor()

        # Comprobar si el correo ya existe
        #generamos una consulta para buscar el mismo correo
        con.execute(
            "SELECT id FROM usuarios WHERE correo = %s",
            (correo,)
        )

        #enganchamos la info que recolectó(si es que recolectó algo)
        if con.fetchone():
            con.close()
            flash("El correo ya está registrado")
            #redirigimos a la página de admin
            if session.get("rol") == "administrador":
                return redirect(url_for("admin"))
            #nos quedamos en registrar
            return redirect(url_for("register"))

        # Determinar de la sesión (ya inició sesión un admin)
        print(session.get("rol"))
        if session.get("rol") == "administrador":
            id_rol = request.form["id_rol"]
        # en caso de que no exista sesión te auto calsifica como user
        else:
            #busca el rol "usuario"
            con.execute(
                "SELECT id_rol FROM roles WHERE nombre = %s",
                ("usuario",)
            )
            #captura la info de la tupla
            rol = con.fetchone()
            #bloque por si no está el rol (tabla)
            if not rol:
                con.close()
                flash("No se encontró el rol usuario")
                return redirect(url_for("register"))
            #el id_rol en el orden de la tupla es la posición 0
            id_rol = rol[0]
            #Comentar en caso de cambiar si se prefiere que no se elija un admin
            id_rol=request.form["id_rol"]
        # Generar hash de contraseña
        password_hash = generate_password_hash(password)

        # Insertar usuario
        con.execute("""
            INSERT INTO usuarios
            (nombre, apellido_p, apellido_m, correo, password_hash, id_rol)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            nombre,
            apellido_p,
            apellido_m,
            correo,
            password_hash,
            id_rol
        ))

        mysql.connection.commit()
        con.close()

        flash("El usuario fue agregado correctamente")

        if session.get("rol") == "administrador":
            return redirect(url_for("admin"))

        return redirect(url_for("login"))

    return render_template("register.html")

#Ruta para el login (inicio de sesión)
@app.route("/login", methods=["GET", "POST"])
def login():
    #revisamos si es que se enviaron los datos del formulario
    if request.method =="POST":
        correo= request.form["correo"]
        password= request.form["password_hash"]
        #Creamos un cursor para poder hacer las consultas SQL
        cursor=mysql.connection.cursor()
        #Consultamos la BD
        sql="""
            SELECT usuarios.id, usuarios.nombre, usuarios.apellido_p, usuarios.apellido_m,
                usuarios.correo, usuarios.password_hash, roles.nombre from usuarios 
                inner join roles on usuarios.id_rol=roles.id_rol 
                where usuarios.correo =%s 
            """
        #hacemos una consulta cambiando el parámetro del correo
        cursor.execute(sql, (correo,))
        #Obtenemos lo primero que se encuentra
        usuario=cursor.fetchone()
        #se cierra el cursor
        cursor.close()
        #comparamos la contraseña con el hash generado anteriormente al regitro en el BD
        if usuario and check_password_hash(usuario[5], password):
            session["id_usuario"]=usuario[0]
            session["nombre"]= usuario[1]
            session["rol"]= usuario[6]
            if session["rol"]=="administrador":
                return redirect(url_for("admin"))
            return redirect(url_for("usuario"))
        else:
            flash("Correo o contraseña incorrectos")
        return render_template("login.html", error="Correo o contraseña incorrectos")
    return render_template("login.html")
    
#Ruta para el administrador
# PANEL DE ADMINISTRADOR
@app.route("/admin")
def admin():

    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "administrador":
        return "Acceso denegado", 403

    # CONSULTAR TODOS LOS USUARIOS
    con = mysql.connection.cursor()

    con.execute("""
        SELECT usuarios.id,
               usuarios.nombre,
               usuarios.apellido_p,
               usuarios.apellido_m,
               usuarios.correo,
               roles.nombre
        FROM usuarios
        INNER JOIN roles
        ON usuarios.id_rol = roles.id_rol
    """)

    conUsuarios = con.fetchall()
    con.close()

    return render_template(
        "administrador.html",
        nombre=session["nombre"],
        listUsers=conUsuarios
    )

#Logout
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

#Ruta para el usuario
@app.route("/usuario")
def usuario():
    if "id_usuario" not in session:
        return redirect(url_for("login"))
    if session.get("rol") != "usuario":
        return "Acceso denegado"
    cursor=mysql.connection.cursor()
    #Consultamos la BD
    sql="SELECT * from usuarios where usuarios.id =%s"
    #hacemos una consulta cambiando el parámetro del correo
    cursor.execute(sql, (session["id_usuario"],))
    usuario=cursor.fetchone()
    #se cierra el cursor

    cursor.execute('SELECT * from tb_calificaciones')
    conCalificaciones=cursor.fetchall()
    print(conCalificaciones)
    cursor.close()
    return render_template("usuarios.html", usuario=usuario, listCalificaciones=conCalificaciones)

@app.route('/editar/<int:matricula>')
def editar(matricula):
    con=mysql.connection.cursor()
    con.execute('SELECT * from tb_calificaciones where matricula=%s', (matricula,))
    consultarMatricula=con.fetchone()
    con.close()
    return render_template('editar.html', Calificacion=consultarMatricula)

@app.route('/borrar/<int:matricula>')
def borrar(matricula):
    con=mysql.connection.cursor()
    con.execute('SELECT * from tb_calificaciones where matricula=%s', (matricula,))
    consultarMatricula=con.fetchone()
    con.close()
    return render_template('eliminar.html', Calificacion=consultarMatricula)


@app.route('/eliminar/<int:id>')
def eliminar(id):
    con=mysql.connection.cursor()
    con.execute('delete from usuarios where id=%s', (id,))
    mysql.connection.commit()
    con.close()
    return redirect(url_for('admin'))
@app.route('/changePassword/<int:id>', methods=['POST'])
def changePassword(id):
    password=request.form["password"]
    password_confirm=request.form["password_confirm"]
    if password!=password_confirm:
        flash("Las contraseñas no coinciden")
        return redirect(url_for('admin'))
    password_hash=generate_password_hash(password)
    con=mysql.connection.cursor()
    con.execute('update usuarios set password_hash=%s where id=%s', (password_hash, id))
    mysql.connection.commit()
    con.close()
    flash("La contraseña fue actualizada correctamente")
    return redirect(url_for('admin'))

@app.route('/actualizar/<int:id>', methods=['POST'])
def actualizar(id):
    nombre = request.form["nombre"]
    apellido_p = request.form["apellido_p"]
    apellido_m = request.form["apellido_m"]

    con=mysql.connection.cursor()
    con.execute('update usuarios set nombre=%s, apellido_p=%s, apellido_m=%s where id=%s', (nombre, apellido_p,apellido_m, id))
    mysql.connection.commit()
    con.close()

    return redirect(url_for('usuario'))

@app.route('/actualizarCalificacion/<int:matricula>', methods=['POST'])
def actualizarCalificacion(matricula):
    if request.method=='POST':
        nombreAlumno=request.form['nombreAlumno']
        nombreMateria=request.form['nombreMateria']
        calificacion=request.form['calificacion']
        
        con=mysql.connection.cursor()
        con.execute('update tb_calificaciones set nombreAlumno=%s, nombreMateria=%s, calificacion=%s where matricula=%s', (nombreAlumno, nombreMateria,calificacion, matricula))
        mysql.connection.commit()

    flash('Se actualizaron los datos de '+nombreAlumno)
    return redirect(url_for('usuario'))

@app.route('/eliminarCalificacion/<int:matricula>', methods=['POST'])
def eliminarCalificacion(matricula):
    if request.method=='POST':
     
        con=mysql.connection.cursor()
        con.execute('delete from tb_calificaciones where matricula=%s', (matricula,))
        mysql.connection.commit()

    flash('Se eliminaron los datos')
    return redirect(url_for('usuario'))

@app.route('/guardar', methods=['POST'])
def guardar():
    if request.method=='POST':
        nombreAlumno=request.form['nombreAlumno']
        matricula=request.form['matricula']
        nombreMateria=request.form['nombreMateria']
        calificacion=request.form['calificacion']
        print(nombreAlumno, matricula, nombreMateria)
        con = mysql.connection.cursor()
        con.execute('INSERT INTO tb_calificaciones(nombreAlumno, matricula, nombreMateria, calificacion) VALUES (%s,%s,%s,%s)', (nombreAlumno, matricula, nombreMateria,calificacion))
        mysql.connection.commit()

    flash('La calificacion fue agregada correctamente!')
    return redirect(url_for('usuario'))




#Ejecutamos el proyecto en el puerto 5000
if __name__ == "__main__":
    app.run(port=5000, debug=True)