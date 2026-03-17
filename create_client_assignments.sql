-- Tabla para asignar recursos (dietas, rutinas, tratamientos, etc.) a clientes
CREATE TABLE IF NOT EXISTS client_assignments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    client_id INT NOT NULL,
    professional_id INT NOT NULL,
    resource_type VARCHAR(50) NOT NULL COMMENT 'diet, routine, treatment, agent, content, product, form',
    resource_id INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_assignment (client_id, professional_id, resource_type, resource_id),
    INDEX idx_client_professional (client_id, professional_id),
    INDEX idx_professional (professional_id),
    INDEX idx_resource (resource_type, resource_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
