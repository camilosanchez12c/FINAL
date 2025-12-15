-- Crear tabla de operaciones
CREATE TABLE IF NOT EXISTS operaciones (
    id_operacion INT AUTO_INCREMENT PRIMARY KEY,
    id_solicitud INT NOT NULL UNIQUE,
    id_empresa INT NULL,
    id_operador INT NULL,
    id_vehiculo INT NULL,
    estado ENUM('asignada', 'en_ruta_origen', 'en_carga', 'en_ruta_destino', 'en_descarga', 'completada', 'cancelada') DEFAULT 'asignada',
    fecha_asignacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    fecha_inicio DATETIME NULL,
    fecha_finalizacion DATETIME NULL,
    observaciones TEXT NULL,
    calificacion_cliente INT NULL,
    comentario_cliente TEXT NULL,
    FOREIGN KEY (id_solicitud) REFERENCES solicitudes(id_solicitud),
    FOREIGN KEY (id_empresa) REFERENCES empresas(id_empresa),
    FOREIGN KEY (id_operador) REFERENCES operadores(id_operador),
    FOREIGN KEY (id_vehiculo) REFERENCES vehiculos(id_vehiculo)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
