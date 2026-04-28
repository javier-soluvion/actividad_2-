from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
import bcrypt
from models import db, Usuario, Producto, Categoria
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'tu_clave_secreta_aqui_cambiala'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///usuarios.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Por favor inicia sesión para acceder a esta página'

@login_manager.user_loader
def load_user(user_id):
    return Usuario.query.get(int(user_id))

# Función para hashear contraseña
def hash_password(password):
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

# Función para verificar contraseña
def verify_password(password, password_hash):
    return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))

# Función para crear categorías por defecto
def crear_categorias_default():
    categorias_default = [
        {'nombre': 'Relojes', 'descripcion': 'Relojes de lujo y alta gama'},
        {'nombre': 'Bolsos', 'descripcion': 'Bolsos y carteras de diseñador'},
        {'nombre': 'Accesorios', 'descripcion': 'Accesorios de moda premium'},
        {'nombre': 'Joyería', 'descripcion': 'Joyas finas y exclusivas'},
        {'nombre': 'Perfumes', 'descripcion': 'Fragancias de lujo'},
        {'nombre': 'Ropa', 'descripcion': 'Prendas de diseñador'},
        {'nombre': 'Calzado', 'descripcion': 'Zapatos de lujo'},
        {'nombre': 'Tecnología', 'descripcion': 'Gadgets premium'}
    ]
    
    for cat_data in categorias_default:
        if not Categoria.query.filter_by(nombre=cat_data['nombre']).first():
            categoria = Categoria(
                nombre=cat_data['nombre'],
                descripcion=cat_data['descripcion']
            )
            db.session.add(categoria)
    db.session.commit()

# Función para crear productos de ejemplo
def crear_productos_ejemplo():
    if Producto.query.count() == 0:
        categorias = Categoria.query.all()
        if categorias:
            productos_ejemplo = [
                {
                    'nombre': 'Rolex Submariner',
                    'sku': 'RLX-001',
                    'precio': 12500,
                    'stock': 15,
                    'categoria': 'Relojes',
                    'descripcion': 'Reloj de lujo automático resistente al agua',
                    'stock_minimo': 3
                },
                {
                    'nombre': 'Bolso Gucci Marmont',
                    'sku': 'GCC-002',
                    'precio': 2800,
                    'stock': 8,
                    'categoria': 'Bolsos',
                    'descripcion': 'Bolso de piel italiana con doble G',
                    'stock_minimo': 2
                },
                {
                    'nombre': 'Gafas Tom Ford',
                    'sku': 'TF-003',
                    'precio': 450,
                    'stock': 3,
                    'categoria': 'Accesorios',
                    'descripcion': 'Gafas de sol premium con protección UV',
                    'stock_minimo': 5
                },
                {
                    'nombre': 'Collar Tiffany & Co.',
                    'sku': 'TFC-004',
                    'precio': 8900,
                    'stock': 25,
                    'categoria': 'Joyería',
                    'descripcion': 'Collar de plata esterlina con diamantes',
                    'stock_minimo': 3
                },
                {
                    'nombre': 'Perfume Chanel No. 5',
                    'sku': 'CH-005',
                    'precio': 350,
                    'stock': 50,
                    'categoria': 'Perfumes',
                    'descripcion': 'Fragancia icónica para mujer',
                    'stock_minimo': 10
                },
                {
                    'nombre': 'Reloj Cartier Tank',
                    'sku': 'CRT-006',
                    'precio': 15000,
                    'stock': 7,
                    'categoria': 'Relojes',
                    'descripcion': 'Reloj rectangular de oro 18k',
                    'stock_minimo': 2
                }
            ]
            
            for prod_data in productos_ejemplo:
                categoria = Categoria.query.filter_by(nombre=prod_data['categoria']).first()
                if categoria:
                    producto = Producto(
                        nombre=prod_data['nombre'],
                        sku=prod_data['sku'],
                        precio=prod_data['precio'],
                        stock=prod_data['stock'],
                        categoria_id=categoria.id,
                        descripcion=prod_data.get('descripcion', ''),
                        stock_minimo=prod_data.get('stock_minimo', 5)
                    )
                    db.session.add(producto)
            db.session.commit()

# Crear tablas y datos iniciales
with app.app_context():
    db.create_all()
    
    # Crear usuario admin si no existe
    admin = Usuario.query.filter_by(usuario='admin').first()
    if not admin:
        admin_password = hash_password('admin123')
        admin = Usuario(
            nombre='Administrador',
            usuario='admin',
            celular='0000000000',
            email='admin@ejemplo.com',
            password_hash=admin_password,
            es_admin=True
        )
        db.session.add(admin)
        db.session.commit()
        print("Usuario admin creado: usuario='admin', contraseña='admin123'")
    
    # Crear categorías por defecto
    crear_categorias_default()
    
    # Crear productos de ejemplo
    crear_productos_ejemplo()

# Ruta principal
@app.route('/')
def index():
    return redirect(url_for('login'))

# Endpoint de registro
@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if request.method == 'POST':
        nombre = request.form.get('nombre')
        usuario = request.form.get('usuario')
        celular = request.form.get('celular')
        email = request.form.get('email')
        password = request.form.get('password')
        
        # Verificar si el usuario o email ya existe
        usuario_existente = Usuario.query.filter_by(usuario=usuario).first()
        email_existente = Usuario.query.filter_by(email=email).first()
        
        if usuario_existente:
            flash('El nombre de usuario ya está en uso', 'error')
            return redirect(url_for('registro'))
        
        if email_existente:
            flash('El correo electrónico ya está registrado', 'error')
            return redirect(url_for('registro'))
        
        # Hashear contraseña
        password_hash = hash_password(password)
        
        # Crear nuevo usuario (por defecto no es admin)
        nuevo_usuario = Usuario(
            nombre=nombre,
            usuario=usuario,
            celular=celular,
            email=email,
            password_hash=password_hash,
            es_admin=False
        )
        
        db.session.add(nuevo_usuario)
        db.session.commit()
        
        flash('Registro exitoso. Por favor inicia sesión', 'success')
        return redirect(url_for('login'))
    
    return render_template('registro.html')

# Endpoint de login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        usuario = request.form.get('usuario')
        password = request.form.get('password')
        
        user = Usuario.query.filter_by(usuario=usuario).first()
        
        if user and verify_password(password, user.password_hash):
            login_user(user)
            flash(f'Bienvenido {user.nombre}!', 'success')
            
            # Redirigir según rol
            if user.es_admin:
                return redirect(url_for('dashboard'))
            else:
                return redirect(url_for('perfil'))
        else:
            flash('Usuario o contraseña incorrectos', 'error')
    
    return render_template('login.html')

# Perfil de usuario normal
@app.route('/perfil')
@login_required
def perfil():
    return render_template('perfil.html', usuario=current_user)

# Dashboard de admin (CRUD de usuarios)
@app.route('/dashboard')
@login_required
def dashboard():
    if not current_user.es_admin:
        flash('Acceso denegado. Se requieren permisos de administrador', 'error')
        return redirect(url_for('perfil'))
    
    usuarios = Usuario.query.all()
    return render_template('dashboard.html', usuarios=usuarios)

# ==================== RUTAS DEL INVENTARIO ====================

# Página principal del inventario
@app.route('/inventario')
@login_required
def inventario():
    if not current_user.es_admin:
        flash('Acceso denegado. Se requieren permisos de administrador', 'error')
        return redirect(url_for('perfil'))
    
    productos = Producto.query.all()
    categorias = Categoria.query.all()
    
    # Estadísticas
    total_productos = len(productos)
    valor_inventario = sum(p.precio * p.stock for p in productos)
    stock_bajo = len([p for p in productos if p.stock <= p.stock_minimo])
    total_categorias = len(categorias)
    
    stats = {
        'total_productos': total_productos,
        'valor_inventario': valor_inventario,
        'stock_bajo': stock_bajo,
        'total_categorias': total_categorias
    }
    
    return render_template('inventario.html', productos=productos, categorias=categorias, stats=stats)

# API: Obtener todos los productos
@app.route('/api/productos', methods=['GET'])
@login_required
def obtener_productos():
    if not current_user.es_admin:
        return jsonify({'error': 'Acceso denegado'}), 403
    
    productos = Producto.query.all()
    return jsonify([producto.to_dict() for producto in productos])

# API: Obtener un producto por ID
@app.route('/api/productos/<int:producto_id>', methods=['GET'])
@login_required
def obtener_producto(producto_id):
    if not current_user.es_admin:
        return jsonify({'error': 'Acceso denegado'}), 403
    
    producto = Producto.query.get_or_404(producto_id)
    return jsonify(producto.to_dict())

# API: Crear un nuevo producto
@app.route('/api/productos', methods=['POST'])
@login_required
def crear_producto():
    if not current_user.es_admin:
        return jsonify({'error': 'Acceso denegado'}), 403
    
    data = request.json
    
    # Validar campos requeridos
    required_fields = ['nombre', 'sku', 'precio', 'stock', 'categoria_id']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'Campo {field} requerido'}), 400
    
    # Verificar SKU único
    if Producto.query.filter_by(sku=data['sku']).first():
        return jsonify({'error': 'El SKU ya existe'}), 400
    
    # Verificar categoría
    categoria = Categoria.query.get(data['categoria_id'])
    if not categoria:
        return jsonify({'error': 'Categoría no válida'}), 400
    
    producto = Producto(
        nombre=data['nombre'],
        sku=data['sku'],
        precio=float(data['precio']),
        stock=int(data['stock']),
        categoria_id=int(data['categoria_id']),
        descripcion=data.get('descripcion', ''),
        stock_minimo=int(data.get('stock_minimo', 5))
    )
    
    db.session.add(producto)
    db.session.commit()
    
    return jsonify({
        'mensaje': 'Producto creado exitosamente',
        'producto': producto.to_dict()
    }), 201

# API: Actualizar un producto
@app.route('/api/productos/<int:producto_id>', methods=['PUT'])
@login_required
def actualizar_producto(producto_id):
    if not current_user.es_admin:
        return jsonify({'error': 'Acceso denegado'}), 403
    
    producto = Producto.query.get_or_404(producto_id)
    data = request.json
    
    # Actualizar campos
    if 'nombre' in data:
        producto.nombre = data['nombre']
    if 'sku' in data:
        # Verificar que el nuevo SKU no exista
        existente = Producto.query.filter_by(sku=data['sku']).first()
        if existente and existente.id != producto.id:
            return jsonify({'error': 'El SKU ya existe'}), 400
        producto.sku = data['sku']
    if 'precio' in data:
        producto.precio = float(data['precio'])
    if 'stock' in data:
        producto.stock = int(data['stock'])
    if 'categoria_id' in data:
        if not Categoria.query.get(data['categoria_id']):
            return jsonify({'error': 'Categoría no válida'}), 400
        producto.categoria_id = int(data['categoria_id'])
    if 'descripcion' in data:
        producto.descripcion = data['descripcion']
    if 'stock_minimo' in data:
        producto.stock_minimo = int(data['stock_minimo'])
    
    producto.fecha_actualizacion = datetime.utcnow()
    db.session.commit()
    
    return jsonify({
        'mensaje': 'Producto actualizado exitosamente',
        'producto': producto.to_dict()
    })

# API: Eliminar un producto
@app.route('/api/productos/<int:producto_id>', methods=['DELETE'])
@login_required
def eliminar_producto(producto_id):
    if not current_user.es_admin:
        return jsonify({'error': 'Acceso denegado'}), 403
    
    producto = Producto.query.get_or_404(producto_id)
    
    db.session.delete(producto)
    db.session.commit()
    
    return jsonify({'mensaje': 'Producto eliminado exitosamente'})

# API: Obtener todas las categorías
@app.route('/api/categorias', methods=['GET'])
@login_required
def obtener_categorias():
    if not current_user.es_admin:
        return jsonify({'error': 'Acceso denegado'}), 403
    
    categorias = Categoria.query.all()
    return jsonify([{
        'id': c.id,
        'nombre': c.nombre,
        'descripcion': c.descripcion,
        'total_productos': len(c.productos)
    } for c in categorias])

# API: Crear categoría
@app.route('/api/categorias', methods=['POST'])
@login_required
def crear_categoria():
    if not current_user.es_admin:
        return jsonify({'error': 'Acceso denegado'}), 403
    
    data = request.json
    
    if 'nombre' not in data:
        return jsonify({'error': 'Nombre de categoría requerido'}), 400
    
    if Categoria.query.filter_by(nombre=data['nombre']).first():
        return jsonify({'error': 'La categoría ya existe'}), 400
    
    categoria = Categoria(
        nombre=data['nombre'],
        descripcion=data.get('descripcion', '')
    )
    
    db.session.add(categoria)
    db.session.commit()
    
    return jsonify({
        'mensaje': 'Categoría creada exitosamente',
        'categoria': {
            'id': categoria.id,
            'nombre': categoria.nombre,
            'descripcion': categoria.descripcion
        }
    }), 201

# API: Estadísticas del inventario
@app.route('/api/inventario/stats', methods=['GET'])
@login_required
def stats_inventario():
    if not current_user.es_admin:
        return jsonify({'error': 'Acceso denegado'}), 403
    
    productos = Producto.query.all()
    categorias = Categoria.query.all()
    
    stats = {
        'total_productos': len(productos),
        'valor_inventario': sum(p.precio * p.stock for p in productos),
        'stock_bajo': len([p for p in productos if p.stock <= p.stock_minimo]),
        'total_categorias': len(categorias),
        'productos_agotados': len([p for p in productos if p.stock == 0])
    }
    
    return jsonify(stats)

# ==================== FIN RUTAS DEL INVENTARIO ====================

# API Endpoint para crear usuario (desde dashboard)
@app.route('/api/usuarios', methods=['POST'])
@login_required
def crear_usuario_api():
    if not current_user.es_admin:
        return jsonify({'error': 'Acceso denegado'}), 403
    
    data = request.json
    
    # Validar campos
    required_fields = ['nombre', 'usuario', 'celular', 'email', 'password']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'Campo {field} requerido'}), 400
    
    # Verificar si existe
    if Usuario.query.filter_by(usuario=data['usuario']).first():
        return jsonify({'error': 'Usuario ya existe'}), 400
    
    if Usuario.query.filter_by(email=data['email']).first():
        return jsonify({'error': 'Email ya existe'}), 400
    
    # Hashear contraseña
    password_hash = hash_password(data['password'])
    
    nuevo_usuario = Usuario(
        nombre=data['nombre'],
        usuario=data['usuario'],
        celular=data['celular'],
        email=data['email'],
        password_hash=password_hash,
        es_admin=data.get('es_admin', False)
    )
    
    db.session.add(nuevo_usuario)
    db.session.commit()
    
    return jsonify({
        'mensaje': 'Usuario creado exitosamente',
        'usuario': {
            'id': nuevo_usuario.id,
            'nombre': nuevo_usuario.nombre,
            'usuario': nuevo_usuario.usuario,
            'email': nuevo_usuario.email
        }
    }), 201

# Endpoint para actualizar usuario
@app.route('/api/usuarios/<int:usuario_id>', methods=['PUT'])
@login_required
def actualizar_usuario_api(usuario_id):
    if not current_user.es_admin:
        return jsonify({'error': 'Acceso denegado'}), 403
    
    usuario = Usuario.query.get_or_404(usuario_id)
    data = request.json
    
    # Actualizar campos
    if 'nombre' in data:
        usuario.nombre = data['nombre']
    if 'usuario' in data:
        # Verificar que el nuevo usuario no exista
        if Usuario.query.filter_by(usuario=data['usuario']).first() and usuario.usuario != data['usuario']:
            return jsonify({'error': 'Nombre de usuario ya existe'}), 400
        usuario.usuario = data['usuario']
    if 'celular' in data:
        usuario.celular = data['celular']
    if 'email' in data:
        if Usuario.query.filter_by(email=data['email']).first() and usuario.email != data['email']:
            return jsonify({'error': 'Email ya existe'}), 400
        usuario.email = data['email']
    if 'password' in data and data['password']:
        usuario.password_hash = hash_password(data['password'])
    if 'es_admin' in data:
        # No permitir que se quite el admin al último administrador
        admin_count = Usuario.query.filter_by(es_admin=True).count()
        if not data['es_admin'] and admin_count == 1 and usuario.es_admin:
            return jsonify({'error': 'No puedes quitar permisos de admin al único administrador'}), 400
        usuario.es_admin = data['es_admin']
    
    db.session.commit()
    
    return jsonify({
        'mensaje': 'Usuario actualizado exitosamente',
        'usuario': {
            'id': usuario.id,
            'nombre': usuario.nombre,
            'usuario': usuario.usuario,
            'email': usuario.email,
            'es_admin': usuario.es_admin
        }
    })

# Endpoint para eliminar usuario
@app.route('/api/usuarios/<int:usuario_id>', methods=['DELETE'])
@login_required
def eliminar_usuario_api(usuario_id):
    if not current_user.es_admin:
        return jsonify({'error': 'Acceso denegado'}), 403
    
    usuario = Usuario.query.get_or_404(usuario_id)
    
    # No permitir eliminar al propio admin
    if usuario.id == current_user.id:
        return jsonify({'error': 'No puedes eliminar tu propio usuario'}), 400
    
    # No permitir eliminar al último administrador
    if usuario.es_admin:
        admin_count = Usuario.query.filter_by(es_admin=True).count()
        if admin_count == 1:
            return jsonify({'error': 'No puedes eliminar al único administrador'}), 400
    
    db.session.delete(usuario)
    db.session.commit()
    
    return jsonify({'mensaje': 'Usuario eliminado exitosamente'})

# Logout
@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Sesión cerrada exitosamente', 'success')
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)