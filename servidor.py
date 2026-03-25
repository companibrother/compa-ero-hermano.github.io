from flask import Flask, request, jsonify
from flask_cors import CORS
import mysql.connector
import json
import hashlib
import random
from datetime import datetime

app = Flask(__name__)
CORS(app)

# ============================================
# CONEXIÓN A MySQL
# ============================================

def get_db():
    return mysql.connector.connect(
        host='localhost',
        user='root',
        password='12345678',
        database='gustloans_db',
        autocommit=True
    )

def hash_password(p):
    return hashlib.sha256(p.encode()).hexdigest()

def generate_ref():
    return f"GL{datetime.now().strftime('%Y%m%d%H%M%S')}{abs(hash(str(datetime.now())) % 10000):04d}"

# ============================================
# ENDPOINTS EXISTENTES
# ============================================

@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("SELECT id FROM usuarios WHERE email = %s OR cedula = %s", 
                   (data['email'], data['cedula']))
    if cursor.fetchone():
        return jsonify({'success': False, 'mensaje': 'Usuario ya existe'})
    
    password_hash = hash_password(data['password'])
    codigo_ref = f"GL-{data['nombre'][:2].upper()}{data['apellido'][:2].upper()}{abs(hash(str(datetime.now())) % 1000):03d}"
    
    cursor.execute("""
        INSERT INTO usuarios (nombre, apellido, email, cedula, password_hash, telefono, codigo_referido, fecha_registro)
        VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
    """, (data['nombre'], data['apellido'], data['email'], data['cedula'], 
          password_hash, data.get('telefono', ''), codigo_ref))
    
    user_id = cursor.lastrowid
    cursor.close()
    db.close()
    
    return jsonify({
        'success': True,
        'usuario': {
            'id': user_id,
            'nombre': data['nombre'],
            'apellido': data['apellido'],
            'email': data['email'],
            'cedula': data['cedula']
        }
    })

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT u.*, c.id as cuenta_id, c.numero_cuenta, c.tipo_cuenta, c.saldo
        FROM usuarios u
        LEFT JOIN cuentas c ON u.id = c.usuario_id AND c.estado = 'activa'
        WHERE u.email = %s AND u.password_hash = %s
    """, (data['email'], hash_password(data['password'])))
    
    user = cursor.fetchone()
    cursor.close()
    db.close()
    
    if not user:
        return jsonify({'success': False, 'mensaje': 'Credenciales incorrectas'})
    
    return jsonify({
        'success': True,
        'usuario': {
            'id': user['id'],
            'nombre': user['nombre'],
            'apellido': user['apellido'],
            'email': user['email'],
            'cedula': user['cedula'],
            'telefono': user['telefono'],
            'hasAccount': user['cuenta_id'] is not None,
            'cuenta_id': user['cuenta_id'],
            'accountNumber': user['numero_cuenta'],
            'accountType': user['tipo_cuenta'],
            'balance': float(user['saldo']) if user['saldo'] else 0,
            'codigo_referido': user['codigo_referido'],
            'fecha_registro': user['fecha_registro'].isoformat() if user['fecha_registro'] else None
        }
    })

@app.route('/api/crear-cuenta', methods=['POST'])
def crear_cuenta():
    data = request.json
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT id FROM cuentas WHERE usuario_id = %s AND estado = 'activa'", (data['usuario_id'],))
        if cursor.fetchone():
            return jsonify({'success': False, 'mensaje': 'Ya tienes una cuenta activa'})
        
        config = {
            'basica': {'min': 500, 'limite': 10000, 'interes': 0.5, 'cuota': 0},
            'premium': {'min': 5000, 'limite': 25000, 'interes': 2.5, 'cuota': 299},
            'empresarial': {'min': 25000, 'limite': 50000, 'interes': 4.0, 'cuota': 799}
        }
        
        cfg = config.get(data['tipo_cuenta'], config['basica'])
        
        while True:
            numero_cuenta = f"GL{random.randint(10000000, 99999999)}"
            cursor.execute("SELECT id FROM cuentas WHERE numero_cuenta = %s", (numero_cuenta,))
            if not cursor.fetchone():
                break
        
        cursor.execute("""
            INSERT INTO cuentas 
            (usuario_id, numero_cuenta, tipo_cuenta, rnc, saldo, limite_diario, 
             interes_anual, cuota_mensual, fecha_apertura, estado)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW(), 'activa')
        """, (data['usuario_id'], numero_cuenta, data['tipo_cuenta'], 
              data.get('rnc'), cfg['min'], cfg['limite'], cfg['interes'], cfg['cuota']))
        
        cuenta_id = cursor.lastrowid
        
        ref = f"AP{datetime.now().strftime('%Y%m%d%H%M%S')}{random.randint(1000,9999)}"
        cursor.execute("""
            INSERT INTO transacciones (cuenta_id, tipo, monto, descripcion, referencia, fecha)
            VALUES (%s, 'apertura', %s, %s, %s, NOW())
        """, (cuenta_id, cfg['min'], f"Apertura cuenta {data['tipo_cuenta']}", ref))
        
        cursor.execute("""
            INSERT INTO notificaciones (usuario_id, titulo, mensaje, link, fecha)
            VALUES (%s, %s, %s, %s, NOW())
        """, (data['usuario_id'], '¡Cuenta activada!', 
              f"Tu cuenta {data['tipo_cuenta'].upper()} ha sido activada correctamente. Número: {numero_cuenta}",
              '/dashboard'))
        
        cursor.close()
        db.close()
        
        return jsonify({
            'success': True,
            'cuenta_id': cuenta_id,
            'numero_cuenta': numero_cuenta,
            'saldo': cfg['min']
        })
        
    except Exception as e:
        cursor.close()
        db.close()
        return jsonify({'success': False, 'mensaje': str(e)})

@app.route('/api/deposito', methods=['POST'])
def deposito():
    data = request.json
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("UPDATE cuentas SET saldo = saldo + %s WHERE id = %s", 
                   (data['monto'], data['cuenta_id']))
    cursor.execute("SELECT saldo FROM cuentas WHERE id = %s", (data['cuenta_id'],))
    nuevo_saldo = cursor.fetchone()['saldo']
    
    ref = generate_ref()
    cursor.execute("""
        INSERT INTO transacciones (cuenta_id, tipo, monto, descripcion, referencia, fecha)
        VALUES (%s, 'deposito', %s, %s, %s, NOW())
    """, (data['cuenta_id'], data['monto'], data.get('descripcion', 'Depósito'), ref))
    
    cursor.close()
    db.close()
    
    return jsonify({
        'success': True,
        'referencia': ref,
        'nuevo_saldo': float(nuevo_saldo)
    })

@app.route('/api/retiro', methods=['POST'])
def retiro():
    data = request.json
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("SELECT saldo FROM cuentas WHERE id = %s", (data['cuenta_id'],))
    cuenta = cursor.fetchone()
    
    if not cuenta:
        return jsonify({'success': False, 'mensaje': 'Cuenta no encontrada'})
    
    if cuenta['saldo'] < data['monto']:
        return jsonify({'success': False, 'mensaje': 'Saldo insuficiente'})
    
    cursor.execute("UPDATE cuentas SET saldo = saldo - %s WHERE id = %s", 
                   (data['monto'], data['cuenta_id']))
    cursor.execute("SELECT saldo FROM cuentas WHERE id = %s", (data['cuenta_id'],))
    nuevo_saldo = cursor.fetchone()['saldo']
    
    ref = generate_ref()
    cursor.execute("""
        INSERT INTO transacciones (cuenta_id, tipo, monto, descripcion, referencia, fecha)
        VALUES (%s, 'retiro', %s, %s, %s, NOW())
    """, (data['cuenta_id'], data['monto'], data.get('descripcion', 'Retiro'), ref))
    
    cursor.close()
    db.close()
    
    return jsonify({
        'success': True,
        'referencia': ref,
        'nuevo_saldo': float(nuevo_saldo)
    })

@app.route('/api/transferencia', methods=['POST'])
def transferencia():
    data = request.json
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("SELECT id, saldo FROM cuentas WHERE id = %s", (data['cuenta_origen'],))
    origen = cursor.fetchone()
    
    cursor.execute("SELECT id FROM cuentas WHERE numero_cuenta = %s", (data['cuenta_destino'],))
    destino = cursor.fetchone()
    
    if not origen or not destino:
        return jsonify({'success': False, 'mensaje': 'Cuenta no encontrada'})
    
    if origen['saldo'] < data['monto']:
        return jsonify({'success': False, 'mensaje': 'Saldo insuficiente'})
    
    cursor.execute("UPDATE cuentas SET saldo = saldo - %s WHERE id = %s", 
                   (data['monto'], data['cuenta_origen']))
    cursor.execute("UPDATE cuentas SET saldo = saldo + %s WHERE id = %s", 
                   (data['monto'], destino['id']))
    
    ref = generate_ref()
    cursor.execute("""
        INSERT INTO transacciones (cuenta_id, tipo, monto, descripcion, referencia, fecha)
        VALUES (%s, 'transferencia', %s, %s, %s, NOW())
    """, (data['cuenta_origen'], data['monto'], 
          f"Transferencia a {data['cuenta_destino']} - {data.get('concepto', '')}", ref))
    
    cursor.execute("SELECT saldo FROM cuentas WHERE id = %s", (data['cuenta_origen'],))
    nuevo_saldo = cursor.fetchone()['saldo']
    
    cursor.close()
    db.close()
    
    return jsonify({
        'success': True,
        'referencia': ref,
        'nuevo_saldo': float(nuevo_saldo)
    })

@app.route('/api/transacciones', methods=['GET'])
def transacciones():
    cuenta_id = request.args.get('cuenta_id')
    limite = request.args.get('limite', 50)
    
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT * FROM transacciones WHERE cuenta_id = %s ORDER BY fecha DESC LIMIT %s
    """, (cuenta_id, int(limite)))
    
    tx = cursor.fetchall()
    for t in tx:
        t['monto'] = float(t['monto'])
    
    cursor.close()
    db.close()
    
    return jsonify(tx)

@app.route('/api/cuenta', methods=['GET'])
def cuenta():
    usuario_id = request.args.get('usuario_id')
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("SELECT * FROM cuentas WHERE usuario_id = %s AND estado = 'activa'", (usuario_id,))
    c = cursor.fetchone()
    
    if c:
        c['saldo'] = float(c['saldo'])
    
    cursor.close()
    db.close()
    
    return jsonify(c or {})

@app.route('/api/notificaciones', methods=['GET'])
def notificaciones():
    usuario_id = request.args.get('usuario_id')
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT * FROM notificaciones WHERE usuario_id = %s ORDER BY fecha DESC LIMIT 50
    """, (usuario_id,))
    
    notif = cursor.fetchall()
    for n in notif:
        if n.get('fecha'):
            n['fecha'] = n['fecha'].isoformat() if hasattr(n['fecha'], 'isoformat') else str(n['fecha'])
    
    cursor.close()
    db.close()
    
    return jsonify({'notificaciones': notif})

@app.route('/api/marcar_notificacion', methods=['POST'])
def marcar_notificacion():
    data = request.json
    db = get_db()
    cursor = db.cursor()
    
    if data.get('notificacion_id') == 'todas':
        cursor.execute("UPDATE notificaciones SET leida = 1 WHERE usuario_id = %s", (data['usuario_id'],))
    else:
        cursor.execute("UPDATE notificaciones SET leida = 1 WHERE id = %s AND usuario_id = %s", 
                       (data['notificacion_id'], data['usuario_id']))
    
    cursor.close()
    db.close()
    
    return jsonify({'success': True})

@app.route('/api/verificar-cuenta', methods=['POST'])
def verificar_cuenta():
    data = request.json
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT u.nombre, u.apellido, c.numero_cuenta
        FROM cuentas c
        JOIN usuarios u ON c.usuario_id = u.id
        WHERE c.numero_cuenta = %s AND c.estado = 'activa'
    """, (data['numero_cuenta'],))
    
    c = cursor.fetchone()
    cursor.close()
    db.close()
    
    if c:
        return jsonify({'success': True, 'nombre': c['nombre'], 'apellido': c['apellido']})
    return jsonify({'success': False, 'mensaje': 'Cuenta no existe'})

@app.route('/api/verificar-cuenta-existe', methods=['POST'])
def verificar_cuenta_existe():
    data = request.json
    db = get_db()
    cursor = db.cursor()
    
    cursor.execute("SELECT id FROM cuentas WHERE numero_cuenta = %s", (data['numero_cuenta'],))
    existe = cursor.fetchone() is not None
    
    cursor.close()
    db.close()
    
    return jsonify({'existe': existe})

@app.route('/api/buscar-por-codigo', methods=['POST'])
def buscar_por_codigo():
    data = request.json
    codigo = data.get('codigo', '').strip().upper()
    
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT u.id, u.nombre, u.apellido, u.codigo_referido as codigo, 
               c.id as cuenta_id, c.numero_cuenta, c.tipo_cuenta
        FROM usuarios u
        LEFT JOIN cuentas c ON u.id = c.usuario_id AND c.estado = 'activa'
        WHERE u.codigo_referido = %s
    """, (codigo,))
    
    usuario = cursor.fetchone()
    cursor.close()
    db.close()
    
    if usuario:
        return jsonify({
            'success': True,
            'nombre': usuario['nombre'],
            'apellido': usuario['apellido'],
            'codigo': usuario['codigo'],
            'numero_cuenta': usuario['numero_cuenta'] if usuario['numero_cuenta'] else None
        })
    
    return jsonify({'success': False, 'mensaje': 'Usuario no encontrado'})

@app.route('/api/configuracion', methods=['GET'])
def configuracion():
    return jsonify({
        'comision_transferencia_externa': '35',
        'bono_referido': '150',
        'pin_limite_monto': '2000'
    })

# ============================================
# ENDPOINTS PARA PANEL ADMINISTRATIVO
# ============================================

@app.route('/api/usuarios', methods=['GET'])
def get_usuarios():
    """Obtener todos los usuarios - Para panel admin"""
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT id, nombre, apellido, email, cedula, telefono, 
               codigo_referido, fecha_registro
        FROM usuarios 
        ORDER BY fecha_registro DESC
    """)
    
    usuarios = cursor.fetchall()
    cursor.close()
    db.close()
    
    return jsonify({'success': True, 'usuarios': usuarios})

@app.route('/api/prestamos', methods=['GET'])
def get_prestamos_list():
    """Obtener todos los préstamos - Para panel admin"""
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT p.*, u.nombre, u.apellido, u.email, u.cedula,
               c.numero_cuenta, c.tipo_cuenta
        FROM prestamos p
        JOIN cuentas c ON p.cuenta_id = c.id
        JOIN usuarios u ON c.usuario_id = u.id
        ORDER BY p.fecha_solicitud DESC
    """)
    
    prestamos = cursor.fetchall()
    cursor.close()
    db.close()
    
    for p in prestamos:
        p['cliente_nombre'] = f"{p['nombre']} {p['apellido']}"
        p['monto'] = float(p['monto_original'])
    
    return jsonify({'success': True, 'prestamos': prestamos})

@app.route('/api/pagos', methods=['GET'])
def get_pagos_list():
    """Obtener pagos realizados - Para panel admin"""
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT a.*, p.codigo_prestamo, u.nombre, u.apellido
        FROM amortizacion a
        JOIN prestamos p ON a.prestamo_id = p.id
        JOIN cuentas c ON p.cuenta_id = c.id
        JOIN usuarios u ON c.usuario_id = u.id
        WHERE a.estado = 'pagado'
        ORDER BY a.fecha_pago DESC
        LIMIT 50
    """)
    
    pagos = cursor.fetchall()
    cursor.close()
    db.close()
    
    for p in pagos:
        p['cliente'] = f"{p['nombre']} {p['apellido']}"
        p['monto'] = float(p['monto_cuota'])
    
    return jsonify({'success': True, 'pagos': pagos})

@app.route('/api/estadisticas', methods=['GET'])
def get_estadisticas():
    """Obtener estadísticas para dashboard"""
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    # Total de usuarios
    cursor.execute("SELECT COUNT(*) as total FROM usuarios")
    total_usuarios = cursor.fetchone()
    
    # Total de cuentas activas
    cursor.execute("SELECT COUNT(*) as total FROM cuentas WHERE estado = 'activa'")
    total_cuentas = cursor.fetchone()
    
    # Total de préstamos
    cursor.execute("SELECT COUNT(*) as total, COALESCE(SUM(monto_original), 0) as total_monto FROM prestamos")
    total_prestamos = cursor.fetchone()
    
    # Préstamos activos
    cursor.execute("SELECT COUNT(*) as activos FROM prestamos WHERE estado = 'activo'")
    prestamos_activos = cursor.fetchone()
    
    cursor.close()
    db.close()
    
    return jsonify({
        'success': True,
        'estadisticas': {
            'total_clientes': total_usuarios['total'] or 0,
            'total_cuentas': total_cuentas['total'] or 0,
            'total_prestamos': total_prestamos['total'] or 0,
            'monto_total_prestamos': float(total_prestamos['total_monto'] or 0),
            'prestamos_activos': prestamos_activos['activos'] or 0
        }
    })

@app.route('/api/health', methods=['GET'])
def health():
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT 1")
        cursor.close()
        db.close()
        return jsonify({'status': 'ok', 'database': 'connected'})
    except Exception as e:
        return jsonify({'status': 'error', 'database': str(e)})

if __name__ == '__main__':
    print("\n" + "="*50)
    print("🚀 Servidor GustLoans corriendo en http://localhost:8001")
    print("📡 API disponible en http://localhost:8001/api/")
    print("="*50 + "\n")
    app.run(host='0.0.0.0', port=8001, debug=True)