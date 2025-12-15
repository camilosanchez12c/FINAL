-- Script de creación de base de datos TEN Transportes
-- MySQL Database

DROP DATABASE IF EXISTS ten_transportes;
CREATE DATABASE ten_transportes CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE ten_transportes;

-- ====================
-- TABLAS PRINCIPALES
-- ====================

-- Tabla de Roles
CREATE TABLE roles (
    id_rol INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(50) NOT NULL UNIQUE,
    descripcion TEXT,
    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- Tabla de Usuarios
CREATE TABLE usuarios (
    id_usuario INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    telefono VARCHAR(20),
    cedula VARCHAR(20), -- NUEVO CAMPO para clientes
    direccion VARCHAR(255), -- NUEVO CAMPO para clientes
    recorrido_frecuente VARCHAR(255), -- NUEVO CAMPO para clientes (opcional)
    rol INT NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    email_verificado BOOLEAN DEFAULT FALSE,
    token_recuperacion VARCHAR(255),
    fecha_token DATETIME,
    recibir_emails BOOLEAN DEFAULT TRUE,
    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (rol) REFERENCES roles(id_rol) ON DELETE RESTRICT
) ENGINE=InnoDB;

-- Tabla de Regiones
CREATE TABLE regiones (
    id_region INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL UNIQUE,
    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- Tabla de Empresas (ACTUALIZADA)
CREATE TABLE empresas (
    id_empresa INT AUTO_INCREMENT PRIMARY KEY,
    usuario INT NOT NULL UNIQUE,
    nit VARCHAR(50) NOT NULL UNIQUE,
    razon_social VARCHAR(200) NOT NULL,
    nombre_comercial VARCHAR(200),
    direccion VARCHAR(255),
    ciudad VARCHAR(100),
    region INT,
    representante_legal VARCHAR(100) NOT NULL,
    telefono_empresa VARCHAR(20),
    email_empresa VARCHAR(100),
    
    -- Campos de documentos y sus fechas de vencimiento
    doc_camara_comercio VARCHAR(255),
    doc_camara_comercio_vencimiento DATE,
    doc_rut VARCHAR(255),
    doc_certificado_habilitacion VARCHAR(255),
    doc_certificado_habilitacion_vencimiento DATE,
    doc_polizas VARCHAR(255),
    doc_polizas_vencimiento DATE,
    doc_plan_seguridad_vial VARCHAR(255),
    doc_plan_seguridad_vial_vencimiento DATE,
    
    estado ENUM('pendiente', 'validada', 'rechazada') DEFAULT 'pendiente',
    validado_por INT,
    fecha_validacion DATETIME,
    motivo_rechazo TEXT,
    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    FOREIGN KEY (usuario) REFERENCES usuarios(id_usuario) ON DELETE CASCADE,
    FOREIGN KEY (region) REFERENCES regiones(id_region) ON DELETE SET NULL,
    FOREIGN KEY (validado_por) REFERENCES usuarios(id_usuario) ON DELETE SET NULL
) ENGINE=InnoDB;

-- Tabla de Categorías de Licencia
CREATE TABLE categorias_licencia (
    id_categoria INT AUTO_INCREMENT PRIMARY KEY,
    codigo VARCHAR(5) NOT NULL UNIQUE,
    descripcion TEXT,
    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- Tabla de Operadores (ACTUALIZADA)
CREATE TABLE operadores (
    id_operador INT AUTO_INCREMENT PRIMARY KEY,
    usuario INT NOT NULL UNIQUE,
    empresa INT,
    licencia VARCHAR(50) NOT NULL,
    categoria_licencia INT NOT NULL,
    fecha_vencimiento_licencia DATE,
    
    -- Campos del vehículo
    placa_vehiculo VARCHAR(10),
    vehiculo_foto_frontal VARCHAR(255),
    vehiculo_foto_trasera VARCHAR(255),
    vehiculo_foto_lateral_izq VARCHAR(255),
    vehiculo_foto_lateral_der VARCHAR(255),
    
    -- Documentos del operador y sus fechas
    doc_soat VARCHAR(255),
    doc_soat_vencimiento DATE,
    doc_tecnomecanica VARCHAR(255),
    doc_tecnomecanica_vencimiento DATE,
    doc_polizas VARCHAR(255),
    doc_polizas_vencimiento DATE,
    doc_arl VARCHAR(255),
    doc_arl_vencimiento DATE,
    
    autorizado BOOLEAN DEFAULT FALSE,
    autorizado_por INT,
    fecha_autorizacion DATETIME,
    motivo_rechazo TEXT,
    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    FOREIGN KEY (usuario) REFERENCES usuarios(id_usuario) ON DELETE CASCADE,
    FOREIGN KEY (empresa) REFERENCES empresas(id_empresa) ON DELETE SET NULL,
    FOREIGN KEY (categoria_licencia) REFERENCES categorias_licencia(id_categoria) ON DELETE RESTRICT,
    FOREIGN KEY (autorizado_por) REFERENCES usuarios(id_usuario) ON DELETE SET NULL
) ENGINE=InnoDB;

-- Tabla de Tipos de Vehículo
CREATE TABLE tipos_vehiculo (
    id_tipo INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(50) NOT NULL UNIQUE,
    capacidad_pasajeros INT,
    descripcion TEXT,
    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- Tabla de Vehículos
CREATE TABLE vehiculos (
    id_vehiculo INT AUTO_INCREMENT PRIMARY KEY,
    empresa INT NOT NULL,
    placa VARCHAR(10) NOT NULL UNIQUE,
    tipo_vehiculo INT NOT NULL,
    marca VARCHAR(50),
    modelo VARCHAR(50),
    anio INT,
    color VARCHAR(30),
    capacidad INT,
    
    soat VARCHAR(255),
    fecha_vencimiento_soat DATE,
    tecnomecanica VARCHAR(255),
    fecha_vencimiento_tecnomecanica DATE,
    tarjeta_operacion VARCHAR(255),
    fecha_vencimiento_tarjeta_operacion DATE,
    poliza VARCHAR(255),
    fecha_vencimiento_poliza DATE,
    
    operador_asignado INT,
    estado ENUM('disponible', 'en_servicio', 'mantenimiento', 'inactivo') DEFAULT 'disponible',
    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    FOREIGN KEY (empresa) REFERENCES empresas(id_empresa) ON DELETE CASCADE,
    FOREIGN KEY (tipo_vehiculo) REFERENCES tipos_vehiculo(id_tipo) ON DELETE RESTRICT,
    FOREIGN KEY (operador_asignado) REFERENCES operadores(id_operador) ON DELETE SET NULL
) ENGINE=InnoDB;

-- Tabla de Tipos de Documento
CREATE TABLE tipos_documento (
    id_tipo INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL UNIQUE,
    descripcion TEXT,
    obligatorio BOOLEAN DEFAULT TRUE,
    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- Tabla de Documentos
CREATE TABLE documentos (
    id_documento INT AUTO_INCREMENT PRIMARY KEY,
    tipo_documento INT NOT NULL,
    empresa INT,
    operador INT,
    vehiculo INT,
    nombre_archivo VARCHAR(255) NOT NULL,
    ruta_archivo VARCHAR(500) NOT NULL,
    fecha_vencimiento DATE,
    estado ENUM('vigente', 'por_vencer', 'vencido', 'rechazado') DEFAULT 'vigente',
    validado_por INT,
    fecha_validacion DATETIME,
    observaciones TEXT,
    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    FOREIGN KEY (tipo_documento) REFERENCES tipos_documento(id_tipo) ON DELETE RESTRICT,
    FOREIGN KEY (empresa) REFERENCES empresas(id_empresa) ON DELETE CASCADE,
    FOREIGN KEY (operador) REFERENCES operadores(id_operador) ON DELETE CASCADE,
    FOREIGN KEY (vehiculo) REFERENCES vehiculos(id_vehiculo) ON DELETE CASCADE,
    FOREIGN KEY (validado_por) REFERENCES usuarios(id_usuario) ON DELETE SET NULL
) ENGINE=InnoDB;

-- Tabla de Solicitudes
CREATE TABLE solicitudes (
    id_solicitud INT AUTO_INCREMENT PRIMARY KEY,
    cliente INT NOT NULL,
    tipo_servicio ENUM('urbano', 'intermunicipal', 'especial') NOT NULL,
    origen VARCHAR(255) NOT NULL,
    destino VARCHAR(255) NOT NULL,
    fecha_servicio DATE NOT NULL,
    hora_servicio TIME NOT NULL,
    num_pasajeros INT NOT NULL,
    tipo_vehiculo INT,
    observaciones TEXT,
    
    estado ENUM('pendiente', 'cotizada', 'aceptada', 'rechazada', 'cancelada', 'completada') DEFAULT 'pendiente',
    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    FOREIGN KEY (cliente) REFERENCES usuarios(id_usuario) ON DELETE CASCADE,
    FOREIGN KEY (tipo_vehiculo) REFERENCES tipos_vehiculo(id_tipo) ON DELETE SET NULL
) ENGINE=InnoDB;

-- Tabla de Contratos
CREATE TABLE contratos (
    id_contrato INT AUTO_INCREMENT PRIMARY KEY,
    solicitud INT NOT NULL UNIQUE,
    empresa INT NOT NULL,
    cliente INT NOT NULL,
    vehiculo INT,
    operador INT,
    
    valor_total DECIMAL(12,2) NOT NULL,
    metodo_pago ENUM('efectivo', 'transferencia', 'tarjeta') NOT NULL,
    estado_pago ENUM('pendiente', 'pagado', 'reembolsado') DEFAULT 'pendiente',
    
    estado ENUM('activo', 'completado', 'cancelado') DEFAULT 'activo',
    fecha_inicio DATETIME,
    fecha_fin DATETIME,
    calificacion INT CHECK (calificacion BETWEEN 1 AND 5),
    comentario TEXT,
    
    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    FOREIGN KEY (solicitud) REFERENCES solicitudes(id_solicitud) ON DELETE CASCADE,
    FOREIGN KEY (empresa) REFERENCES empresas(id_empresa) ON DELETE RESTRICT,
    FOREIGN KEY (cliente) REFERENCES usuarios(id_usuario) ON DELETE RESTRICT,
    FOREIGN KEY (vehiculo) REFERENCES vehiculos(id_vehiculo) ON DELETE SET NULL,
    FOREIGN KEY (operador) REFERENCES operadores(id_operador) ON DELETE SET NULL
) ENGINE=InnoDB;

-- Tabla de Notificaciones
CREATE TABLE notificaciones (
    id_notificacion INT AUTO_INCREMENT PRIMARY KEY,
    usuario INT NOT NULL,
    tipo ENUM('info', 'aviso', 'alerta', 'recordatorio') DEFAULT 'info',
    titulo VARCHAR(255) NOT NULL,
    mensaje TEXT NOT NULL,
    leida BOOLEAN DEFAULT FALSE,
    fecha_leida DATETIME,
    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (usuario) REFERENCES usuarios(id_usuario) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ====================
-- DATOS INICIALES
-- ====================

-- Insertar Roles
INSERT INTO roles (nombre, descripcion) VALUES
('cliente', 'Usuario que solicita servicios de transporte'),
('empresa', 'Empresa de transporte que ofrece servicios'),
('operador', 'Conductor/operador de vehículos'),
('administrador', 'Administrador del sistema');

-- Insertar Regiones
INSERT INTO regiones (nombre) VALUES
('Andina'),
('Caribe'),
('Pacífica'),
('Orinoquía'),
('Amazonía'),
('Insular');

-- Insertar Categorías de Licencia
INSERT INTO categorias_licencia (codigo, descripcion) VALUES
('A1', 'Motocicletas hasta 125 cc'),
('A2', 'Motocicletas, motociclos y mototriciclos'),
('B1', 'Automóviles, camperos, camionetas y microbuses'),
('B2', 'Camiones rígidos, busetas y buses'),
('B3', 'Vehículos articulados'),
('C1', 'Automóviles, camperos, camionetas (Servicio público)'),
('C2', 'Camiones, busetas, buses, tracto-camiones (Servicio público)'),
('C3', 'Vehículos de transporte masivo de pasajeros');

-- Insertar Tipos de Vehículo
INSERT INTO tipos_vehiculo (nombre, capacidad_pasajeros, descripcion) VALUES
('Automóvil', 4, 'Vehículo de pasajeros estándar'),
('Van', 8, 'Camioneta de pasajeros'),
('Buseta', 19, 'Vehículo de transporte de pasajeros mediano'),
('Bus', 45, 'Vehículo de transporte de pasajeros grande'),
('Microbus', 12, 'Vehículo de transporte de pasajeros pequeño');

-- Insertar Tipos de Documento
INSERT INTO tipos_documento (nombre, descripcion, obligatorio) VALUES
('Cámara de Comercio', 'Certificado de existencia y representación legal', TRUE),
('RUT', 'Registro Único Tributario', TRUE),
('Certificado de Habilitación', 'Certificado de habilitación de transporte', TRUE),
('Pólizas', 'Pólizas de seguro vigentes', TRUE),
('Plan de Seguridad Vial', 'Plan Estratégico de Seguridad Vial', TRUE),
('SOAT', 'Seguro Obligatorio de Accidentes de Tránsito', TRUE),
('Tecnomecánica', 'Revisión técnico-mecánica', TRUE),
('ARL', 'Afiliación a Riesgos Laborales', TRUE),
('Tarjeta de Operación', 'Tarjeta de operación del vehículo', TRUE),
('Licencia de Conducción', 'Licencia de conducción vigente', TRUE);

-- Crear usuario Administrador
-- Contraseña: Admin123* (hash bcrypt)
INSERT INTO usuarios (nombre, email, password, telefono, rol, is_active, email_verificado) VALUES
('Administrador', 'admin@ten.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYKq3KvJ9BS', '3000000000', 4, TRUE, TRUE);

COMMIT;
