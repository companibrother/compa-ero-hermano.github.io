
CREATE DATABASE IF NOT EXISTS gustloans_db;
USE gustloans_db;

SELECT * FROM usuarios;
CREATE TABLE usuarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(50) NOT NULL,
    apellido VARCHAR(50) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    cedula VARCHAR(15) NOT NULL UNIQUE,
    telefono VARCHAR(15) NOT NULL,
    fecha_nacimiento DATE NOT NULL,
    direccion VARCHAR(200) NOT NULL,
    ciudad VARCHAR(50) NOT NULL,
    ocupacion VARCHAR(100) NOT NULL,
    empresa VARCHAR(100) NOT NULL,
    ingresos_mensuales DECIMAL(10,2) NOT NULL,
    codigo_referido VARCHAR(20) UNIQUE,
    referido_por INT NULL,
    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP,
    estado ENUM('activo','inactivo','bloqueado') DEFAULT 'activo',
    FOREIGN KEY (referido_por) REFERENCES usuarios(id)
);

-- =====================================================
-- 2. TABLA DE CUENTAS BANCARIAS
-- =====================================================
CREATE TABLE cuentas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario_id INT NOT NULL UNIQUE,
    numero_cuenta VARCHAR(20) NOT NULL UNIQUE,
    tipo_cuenta ENUM('basica','premium','empresarial') DEFAULT 'basica',
    saldo DECIMAL(10,2) DEFAULT 0,
    limite_diario DECIMAL(10,2) NOT NULL,
    interes_anual DECIMAL(4,2) NOT NULL,
    costo_mensual DECIMAL(8,2) DEFAULT 0,
    pin_seguridad VARCHAR(100) NULL,
    fecha_apertura DATETIME DEFAULT CURRENT_TIMESTAMP,
    estado ENUM('activa','suspendida','cerrada') DEFAULT 'activa',
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
);

-- =====================================================
-- 3. TABLA DE TRANSACCIONES (movimientos)
-- =====================================================
CREATE TABLE transacciones (
    id INT AUTO_INCREMENT PRIMARY KEY,
    cuenta_id INT NOT NULL,
    tipo ENUM('deposito','retiro','transferencia','pago','interes','comision') NOT NULL,
    monto DECIMAL(10,2) NOT NULL,
    descripcion VARCHAR(255),
    referencia VARCHAR(50) UNIQUE,
    fecha DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (cuenta_id) REFERENCES cuentas(id) ON DELETE CASCADE
);

-- =====================================================
-- 4. TABLA DE PRÉSTAMOS
-- =====================================================
CREATE TABLE prestamos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    cuenta_id INT NOT NULL,
    numero_prestamo VARCHAR(20) NOT NULL UNIQUE,
    tipo ENUM('personal','negocio','empresa') NOT NULL,
    monto DECIMAL(10,2) NOT NULL,
    plazo_meses INT NOT NULL,
    interes_anual DECIMAL(4,2) NOT NULL,
    cuota_mensual DECIMAL(10,2) NOT NULL,
    saldo_pendiente DECIMAL(10,2) NOT NULL,
    proposito VARCHAR(255),
    fecha_solicitud DATETIME DEFAULT CURRENT_TIMESTAMP,
    fecha_aprobacion DATETIME NULL,
    estado ENUM('solicitado','aprobado','activo','pagado','cancelado') DEFAULT 'solicitado',
    FOREIGN KEY (cuenta_id) REFERENCES cuentas(id) ON DELETE CASCADE
);

-- =====================================================
-- 5. TABLA DE INVERSIONES
-- =====================================================
CREATE TABLE inversiones (
    id INT AUTO_INCREMENT PRIMARY KEY,
    cuenta_id INT NOT NULL,
    numero_inversion VARCHAR(20) NOT NULL UNIQUE,
    monto DECIMAL(10,2) NOT NULL,
    plazo_dias INT NOT NULL,
    interes_anual DECIMAL(4,2) NOT NULL,
    ganancia DECIMAL(10,2) NOT NULL,
    fecha_inicio DATETIME DEFAULT CURRENT_TIMESTAMP,
    fecha_vencimiento DATE NOT NULL,
    estado ENUM('activa','vencida','cancelada') DEFAULT 'activa',
    FOREIGN KEY (cuenta_id) REFERENCES cuentas(id) ON DELETE CASCADE
);

-- =====================================================
-- 6. TABLA DE BENEFICIARIOS
-- =====================================================
CREATE TABLE beneficiarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    cuenta_id INT NOT NULL,
    nombre VARCHAR(200) NOT NULL,
    alias VARCHAR(50),
    tipo ENUM('gustloans','otro_banco') NOT NULL,
    numero_cuenta VARCHAR(50),
    banco VARCHAR(100),
    favorito BOOLEAN DEFAULT FALSE,
    veces_usado INT DEFAULT 0,
    fecha_creacion DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (cuenta_id) REFERENCES cuentas(id) ON DELETE CASCADE
);

-- =====================================================
-- 7. TABLA DE NOTIFICACIONES
-- =====================================================
CREATE TABLE notificaciones (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario_id INT NOT NULL,
    titulo VARCHAR(200) NOT NULL,
    mensaje TEXT NOT NULL,
    tipo ENUM('info','exito','alerta','error') DEFAULT 'info',
    leida BOOLEAN DEFAULT FALSE,
    fecha DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
);

-- =====================================================
-- 8. TABLA DE CONFIGURACIÓN (valores del sistema)
-- =====================================================
CREATE TABLE configuracion (
    id INT AUTO_INCREMENT PRIMARY KEY,
    clave VARCHAR(50) NOT NULL UNIQUE,
    valor VARCHAR(255) NOT NULL,
    descripcion VARCHAR(255)
);

-- =====================================================
-- DATOS INICIALES (para pruebas)
-- =====================================================

-- Configuración del sistema
INSERT INTO configuracion (clave, valor, descripcion) VALUES
('interes_basica', '0.5', 'Interés anual cuentas básicas (%)'),
('interes_premium', '2.5', 'Interés anual cuentas premium (%)'),
('interes_empresarial', '4.0', 'Interés anual cuentas empresariales (%)'),
('limite_basica', '10000', 'Límite diario cuenta básica (RD$)'),
('limite_premium', '25000', 'Límite diario cuenta premium (RD$)'),
('limite_empresarial', '50000', 'Límite diario cuenta empresarial (RD$)'),
('costo_premium', '299', 'Costo mensual cuenta premium (RD$)'),
('costo_empresarial', '799', 'Costo mensual cuenta empresarial (RD$)'),
('comision_transferencia', '35', 'Comisión transferencia externa (RD$)'),
('bono_referido', '150', 'Bono por referido (RD$)');

-- Usuario de prueba
INSERT INTO usuarios (nombre, apellido, email, password, cedula, telefono, 
                     fecha_nacimiento, direccion, ciudad, ocupacion, empresa, 
                     ingresos_mensuales, codigo_referido) VALUES
('Juan', 'Pérez', 'test@email.com', 
 SHA2('123456', 256), 
 '001-1234567-8', '809-555-1234', '1990-01-01', 
 'Calle Principal 123', 'Santo Domingo', 'Profesional', 'Empresa SA', 
 50000.00, 'GL-JUAN123');

-- Cuenta para el usuario de prueba
INSERT INTO cuentas (usuario_id, numero_cuenta, tipo_cuenta, saldo, 
                    limite_diario, interes_anual, costo_mensual) VALUES
(1, CONCAT('GL', FLOOR(10000000 + RAND() * 90000000)), 
 'basica', 5000.00, 10000.00, 0.5, 0);

-- Transacciones de ejemplo
INSERT INTO transacciones (cuenta_id, tipo, monto, descripcion, referencia) VALUES
(1, 'deposito', 5000.00, 'Apertura de cuenta', CONCAT('DEP-', UNIX_TIMESTAMP(), '001')),
(1, 'deposito', 1000.00, 'Depósito inicial', CONCAT('DEP-', UNIX_TIMESTAMP(), '002')),
(1, 'retiro', 500.00, 'Retiro cajero', CONCAT('RET-', UNIX_TIMESTAMP(), '001'));

-- Notificaciones de ejemplo
INSERT INTO notificaciones (usuario_id, titulo, mensaje, tipo) VALUES
(1, '¡Bienvenido!', 'Gracias por unirte a GustLoans', 'exito'),
(1, 'Depósito recibido', 'Se acreditaron RD$5,000 a tu cuenta', 'info');

-- =====================================================
-- VISTAS ÚTILES (para consultas fáciles)
-- =====================================================

-- Vista: resumen de usuarios con sus cuentas
CREATE VIEW resumen_usuarios AS
SELECT 
    u.id,
    u.nombre,
    u.apellido,
    u.email,
    u.cedula,
    u.estado,
    c.numero_cuenta,
    c.tipo_cuenta,
    c.saldo,
    c.estado as estado_cuenta
FROM usuarios u
LEFT JOIN cuentas c ON u.id = c.usuario_id;

-- Vista: estado financiero del día
CREATE VIEW estado_financiero AS
SELECT 
    c.id as cuenta_id,
    c.numero_cuenta,
    c.tipo_cuenta,
    c.saldo,
    c.limite_diario,
    COALESCE((
        SELECT SUM(monto) 
        FROM transacciones 
        WHERE cuenta_id = c.id 
        AND DATE(fecha) = CURDATE()
        AND tipo IN ('retiro', 'transferencia')
    ), 0) as usado_hoy,
    COALESCE((
        SELECT COUNT(*) 
        FROM prestamos 
        WHERE cuenta_id = c.id 
        AND estado IN ('activo')
    ), 0) as prestamos_activos,
    COALESCE((
        SELECT SUM(saldo_pendiente) 
        FROM prestamos 
        WHERE cuenta_id = c.id 
        AND estado = 'activo'
    ), 0) as deuda_total
FROM cuentas c;

-- =====================================================
-- PROCEDIMIENTOS SIMPLES
-- =====================================================

-- Procedimiento: actualizar saldo después de transacción
DELIMITER //
CREATE PROCEDURE actualizar_saldo(
    IN p_cuenta_id INT,
    IN p_monto DECIMAL(10,2),
    IN p_tipo VARCHAR(20)
)
BEGIN
    DECLARE saldo_actual DECIMAL(10,2);
    
    SELECT saldo INTO saldo_actual FROM cuentas WHERE id = p_cuenta_id;
    
    IF p_tipo IN ('deposito', 'transferencia_recibo') THEN
        UPDATE cuentas SET saldo = saldo + p_monto WHERE id = p_cuenta_id;
    ELSE
        UPDATE cuentas SET saldo = saldo - p_monto WHERE id = p_cuenta_id;
    END IF;
    
    INSERT INTO transacciones (cuenta_id, tipo, monto, descripcion, referencia)
    VALUES (p_cuenta_id, p_tipo, p_monto, 
            CONCAT('Transacción ', p_tipo),
            CONCAT(UPPER(LEFT(p_tipo,3)), '-', UNIX_TIMESTAMP()));
END//
DELIMITER ;

-- =====================================================
-- ÍNDICES PARA BÚSQUEDAS RÁPIDAS
-- =====================================================
CREATE INDEX idx_usuarios_email ON usuarios(email);
CREATE INDEX idx_usuarios_cedula ON usuarios(cedula);
CREATE INDEX idx_cuentas_numero ON cuentas(numero_cuenta);
CREATE INDEX idx_transacciones_cuenta ON transacciones(cuenta_id);
CREATE INDEX idx_transacciones_fecha ON transacciones(fecha);
CREATE INDEX idx_prestamos_estado ON prestamos(estado);
CREATE INDEX idx_notificaciones_usuario ON notificaciones(usuario_id, leida);

-- =====================================================
-- FIN DEL SCRIPT
-- =====================================================