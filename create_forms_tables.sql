-- Tablas para el sistema de formularios
-- Base de datos: fit_app (ajustar según tu base de datos)

-- Tabla principal de formularios
CREATE TABLE IF NOT EXISTS forms (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    color VARCHAR(7) DEFAULT '#ff5a5f',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    responses INT DEFAULT 0,
    completions INT DEFAULT 0,
    user_id BIGINT,
    is_public BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    INDEX idx_user_id (user_id),
    INDEX idx_created_at (created_at),
    INDEX idx_updated_at (updated_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de etiquetas de formularios
CREATE TABLE IF NOT EXISTS form_tags (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    form_id BIGINT NOT NULL,
    tag_name VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (form_id) REFERENCES forms(id) ON DELETE CASCADE,
    INDEX idx_form_id (form_id),
    INDEX idx_tag_name (tag_name),
    UNIQUE KEY unique_form_tag (form_id, tag_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de preguntas del formulario
CREATE TABLE IF NOT EXISTS form_questions (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    form_id BIGINT NOT NULL,
    type VARCHAR(50) NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    required BOOLEAN DEFAULT FALSE,
    rating_scale INT,
    media_type VARCHAR(20) DEFAULT 'text',
    video_url TEXT,
    video_file VARCHAR(500),
    video_file_name VARCHAR(255),
    video_source VARCHAR(20),
    `order` INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (form_id) REFERENCES forms(id) ON DELETE CASCADE,
    INDEX idx_form_id (form_id),
    INDEX idx_order (form_id, `order`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de opciones para preguntas de opción múltiple, desplegable, etc.
CREATE TABLE IF NOT EXISTS question_options (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    question_id BIGINT NOT NULL,
    option_text VARCHAR(500) NOT NULL,
    option_order INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (question_id) REFERENCES form_questions(id) ON DELETE CASCADE,
    INDEX idx_question_id (question_id),
    INDEX idx_option_order (question_id, option_order)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de imágenes para preguntas de tipo imagen
CREATE TABLE IF NOT EXISTS question_images (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    question_id BIGINT NOT NULL,
    image_url VARCHAR(500) NOT NULL,
    image_order INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (question_id) REFERENCES form_questions(id) ON DELETE CASCADE,
    INDEX idx_question_id (question_id),
    INDEX idx_image_order (question_id, image_order)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de lógica condicional (ramas)
CREATE TABLE IF NOT EXISTS question_conditional_logic (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    question_id BIGINT NOT NULL,
    condition_type VARCHAR(50) NOT NULL, -- 'equals', 'contains', 'not-equals', 'greater', 'less'
    condition_value VARCHAR(500),
    condition_option VARCHAR(500),
    target_question_id BIGINT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (question_id) REFERENCES form_questions(id) ON DELETE CASCADE,
    FOREIGN KEY (target_question_id) REFERENCES form_questions(id) ON DELETE CASCADE,
    INDEX idx_question_id (question_id),
    INDEX idx_target_question_id (target_question_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de respuestas de formularios
CREATE TABLE IF NOT EXISTS form_responses (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    form_id BIGINT NOT NULL,
    user_id BIGINT,
    session_id VARCHAR(255),
    ip_address VARCHAR(45),
    user_agent TEXT,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP NULL,
    is_completed BOOLEAN DEFAULT FALSE,
    FOREIGN KEY (form_id) REFERENCES forms(id) ON DELETE CASCADE,
    INDEX idx_form_id (form_id),
    INDEX idx_user_id (user_id),
    INDEX idx_session_id (session_id),
    INDEX idx_completed_at (completed_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de respuestas individuales a preguntas
CREATE TABLE IF NOT EXISTS question_responses (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    response_id BIGINT NOT NULL,
    question_id BIGINT NOT NULL,
    answer_text TEXT,
    answer_number DECIMAL(10, 2),
    answer_date DATE,
    answer_rating INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (response_id) REFERENCES form_responses(id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES form_questions(id) ON DELETE CASCADE,
    INDEX idx_response_id (response_id),
    INDEX idx_question_id (question_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de respuestas de opciones seleccionadas
CREATE TABLE IF NOT EXISTS response_selected_options (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    question_response_id BIGINT NOT NULL,
    option_id BIGINT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (question_response_id) REFERENCES question_responses(id) ON DELETE CASCADE,
    FOREIGN KEY (option_id) REFERENCES question_options(id) ON DELETE CASCADE,
    INDEX idx_question_response_id (question_response_id),
    INDEX idx_option_id (option_id),
    UNIQUE KEY unique_response_option (question_response_id, option_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de respuestas de imágenes seleccionadas
CREATE TABLE IF NOT EXISTS response_selected_images (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    question_response_id BIGINT NOT NULL,
    image_id BIGINT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (question_response_id) REFERENCES question_responses(id) ON DELETE CASCADE,
    FOREIGN KEY (image_id) REFERENCES question_images(id) ON DELETE CASCADE,
    INDEX idx_question_response_id (question_response_id),
    INDEX idx_image_id (image_id),
    UNIQUE KEY unique_response_image (question_response_id, image_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Trigger para actualizar contador de respuestas en forms
DELIMITER //
CREATE TRIGGER IF NOT EXISTS update_form_responses_count
AFTER INSERT ON form_responses
FOR EACH ROW
BEGIN
    UPDATE forms 
    SET responses = responses + 1 
    WHERE id = NEW.form_id;
END//
DELIMITER ;

-- Trigger para actualizar contador de completados en forms
DELIMITER //
CREATE TRIGGER IF NOT EXISTS update_form_completions_count
AFTER UPDATE ON form_responses
FOR EACH ROW
BEGIN
    IF NEW.is_completed = TRUE AND OLD.is_completed = FALSE THEN
        UPDATE forms 
        SET completions = completions + 1 
        WHERE id = NEW.form_id;
    END IF;
END//
DELIMITER ;




