CREATE TABLE produtos (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    descricao TEXT NOT NULL,
    preco NUMERIC(10,2) NOT NULL CHECK (preco > 0)
);

CREATE TABLE pedidos (
    id BIGSERIAL PRIMARY KEY,
    produto_id INTEGER NOT NULL REFERENCES produtos(id),
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    valor_total NUMERIC(12,2) NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO produtos (nome, descricao, preco) VALUES
    ('Cafe Planalto Classico', 'Torra media - 250g', 29.90),
    ('Cafe Especial da Bahia', 'Notas de chocolate - 250g', 39.90),
    ('Cafe Reserva da Serra', 'Torra artesanal - 250g', 49.90),
    ('Cafe Expresso Intenso', 'Torra escura - 250g', 34.90),
    ('Cafe Gourmet Frutado', 'Notas frutadas - 250g', 44.90);

CREATE ROLE loja_app LOGIN PASSWORD 'lab-app-only';

GRANT CONNECT ON DATABASE cafeplanalto TO loja_app;
GRANT USAGE ON SCHEMA public TO loja_app;
GRANT SELECT ON produtos TO loja_app;
GRANT SELECT, INSERT ON pedidos TO loja_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO loja_app;

CREATE ROLE prom_monitor LOGIN PASSWORD 'lab-prom-only';
GRANT CONNECT ON DATABASE cafeplanalto TO prom_monitor;
GRANT pg_monitor TO prom_monitor;
