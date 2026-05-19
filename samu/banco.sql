-- ============================================================
-- BANCO DE DADOS: samu_plantao
-- Execute cada bloco separadamente no pgAdmin (F5)
-- ============================================================

-- BLOCO 1: TABELAS
CREATE TABLE usuarios (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email         TEXT UNIQUE NOT NULL,
  nome          TEXT NOT NULL,
  perfil        TEXT NOT NULL CHECK (perfil IN ('admin', 'operador')),
  criado_em     TIMESTAMP DEFAULT NOW(),
  atualizado_em TIMESTAMP
);

CREATE TABLE funcionarios (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  nome          TEXT NOT NULL,
  cargo_padrao  TEXT NOT NULL CHECK (cargo_padrao IN (
                  'TARM','RO','MR','Condutor','Tecnico de Enfermagem','Zelador'
                )),
  ativo         BOOLEAN DEFAULT TRUE,
  criado_em     TIMESTAMP DEFAULT NOW(),
  atualizado_em TIMESTAMP
);

CREATE TABLE plantoes (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  data          DATE NOT NULL,
  turno         TEXT NOT NULL CHECK (turno IN ('07-19','07-13','13-19')),
  observacoes   TEXT,
  id_usuario    UUID REFERENCES usuarios(id),
  criado_em     TIMESTAMP DEFAULT NOW(),
  atualizado_em TIMESTAMP,
  UNIQUE (data, turno)
);

CREATE TABLE escala_plantao (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  id_plantao      UUID NOT NULL REFERENCES plantoes(id) ON DELETE RESTRICT,
  id_funcionario  UUID NOT NULL REFERENCES funcionarios(id) ON DELETE RESTRICT,
  funcao          TEXT NOT NULL,
  viatura         TEXT CHECK (viatura IN ('VTR01','VTR02','VTR03','SOCIAL','SOCIAL03')),
  turno_parcial   TEXT CHECK (turno_parcial IN ('07-13','13-19')),
  criado_em       TIMESTAMP DEFAULT NOW(),
  atualizado_em   TIMESTAMP,
  UNIQUE (id_plantao, id_funcionario)
);

CREATE TABLE log_alteracoes (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  tabela        TEXT NOT NULL,
  id_registro   UUID NOT NULL,
  acao          TEXT NOT NULL CHECK (acao IN ('INSERT','UPDATE','DELETE')),
  id_usuario    UUID REFERENCES usuarios(id),
  detalhes      TEXT,
  criado_em     TIMESTAMP DEFAULT NOW()
);

-- ============================================================
-- BLOCO 2: TRIGGERS (execute separado)
-- ============================================================

CREATE OR REPLACE FUNCTION atualizar_timestamp()
RETURNS TRIGGER AS $$
BEGIN
  NEW.atualizado_em = NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_usuarios
  BEFORE UPDATE ON usuarios
  FOR EACH ROW EXECUTE FUNCTION atualizar_timestamp();

CREATE TRIGGER trg_funcionarios
  BEFORE UPDATE ON funcionarios
  FOR EACH ROW EXECUTE FUNCTION atualizar_timestamp();

CREATE TRIGGER trg_plantoes
  BEFORE UPDATE ON plantoes
  FOR EACH ROW EXECUTE FUNCTION atualizar_timestamp();

CREATE TRIGGER trg_escala
  BEFORE UPDATE ON escala_plantao
  FOR EACH ROW EXECUTE FUNCTION atualizar_timestamp();

-- ============================================================
-- BLOCO 3: DADOS INICIAIS (execute separado)
-- ============================================================

INSERT INTO usuarios (email, nome, perfil)
VALUES ('davi@samu.com', 'Davi Silva Nascimento', 'admin');

INSERT INTO funcionarios (nome, cargo_padrao) VALUES
  ('Wagner Santos',    'Condutor'),
  ('Lucas Oliveira',   'Condutor'),
  ('Francisco Lima',   'Condutor'),
  ('Brendel Costa',    'Tecnico de Enfermagem'),
  ('Francisca Souza',  'Tecnico de Enfermagem'),
  ('Claitosson Melo',  'Tecnico de Enfermagem'),
  ('Wemerson Silva',   'Tecnico de Enfermagem'),
  ('Neusa Ferreira',   'TARM'),
  ('Joas Pereira',     'TARM'),
  ('Patricia Alves',   'TARM'),
  ('Liliane Rocha',    'MR'),
  ('Rafael Mendes',    'RO'),
  ('Silvia Castro',    'Zelador'),
  ('Francirley Dias',  'Zelador');
