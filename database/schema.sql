CREATE DATABASE IF NOT EXISTS sistema_alimentacao_minasfalto
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE sistema_alimentacao_minasfalto;

CREATE TABLE IF NOT EXISTS funcionarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(120) NOT NULL,
    setor VARCHAR(100) NOT NULL,
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS fornecedores (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(150) NOT NULL,
    valor_refeicao DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS refeicoes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    funcionario_id INT NOT NULL,
    fornecedor_id INT,
    numero_nota VARCHAR(80),
    tipo ENUM('cafe', 'almoco', 'jantar', 'lanche') NOT NULL,
    data_refeicao DATE NOT NULL,
    quantidade INT NOT NULL DEFAULT 1,
    valor_unitario DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    valor_extra DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    valor_total DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    valor DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    observacao VARCHAR(255),
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_refeicoes_funcionario
        FOREIGN KEY (funcionario_id)
        REFERENCES funcionarios(id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_refeicoes_fornecedor
        FOREIGN KEY (fornecedor_id)
        REFERENCES fornecedores(id)
        ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS custos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    descricao VARCHAR(150) NOT NULL,
    categoria VARCHAR(80) NOT NULL,
    valor DECIMAL(10, 2) NOT NULL,
    data_custo DATE NOT NULL,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_refeicoes_data ON refeicoes(data_refeicao);
CREATE INDEX idx_refeicoes_nota ON refeicoes(numero_nota);
CREATE INDEX idx_custos_data ON custos(data_custo);
