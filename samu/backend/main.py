from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from database import get_connection
import uuid

app = FastAPI(title="SAMU - API de Plantões", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================
# MODELS
# ============================================================

class FuncionarioCreate(BaseModel):
    nome: str
    cargo_padrao: str

class FuncionarioUpdate(BaseModel):
    nome: Optional[str] = None
    cargo_padrao: Optional[str] = None
    ativo: Optional[bool] = None

class PlantaoCreate(BaseModel):
    data: str
    turno: str
    observacoes: Optional[str] = None
    id_usuario: Optional[str] = None

class EscalaCreate(BaseModel):
    id_plantao: str
    id_funcionario: str
    funcao: str
    viatura: Optional[str] = None
    turno_parcial: Optional[str] = None

# ============================================================
# RAIZ
# ============================================================

@app.get("/")
def raiz():
    return {"status": "API SAMU rodando", "versao": "1.0.0"}

# ============================================================
# FUNCIONÁRIOS
# ============================================================

@app.get("/funcionarios")
def listar_funcionarios(ativo: Optional[bool] = None):
    conn = get_connection()
    cur = conn.cursor()
    if ativo is not None:
        cur.execute(
            "SELECT id, nome, cargo_padrao, ativo, criado_em FROM funcionarios WHERE ativo = %s ORDER BY nome",
            (ativo,)
        )
    else:
        cur.execute(
            "SELECT id, nome, cargo_padrao, ativo, criado_em FROM funcionarios ORDER BY nome"
        )
    rows = cur.fetchall()
    cur.close(); conn.close()
    return [
        {"id": str(r[0]), "nome": r[1], "cargo_padrao": r[2], "ativo": r[3], "criado_em": str(r[4])}
        for r in rows
    ]

@app.get("/funcionarios/{id}")
def buscar_funcionario(id: str):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, nome, cargo_padrao, ativo FROM funcionarios WHERE id = %s", (id,))
    row = cur.fetchone()
    cur.close(); conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Funcionário não encontrado")
    return {"id": str(row[0]), "nome": row[1], "cargo_padrao": row[2], "ativo": row[3]}

@app.post("/funcionarios", status_code=201)
def criar_funcionario(f: FuncionarioCreate):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO funcionarios (nome, cargo_padrao) VALUES (%s, %s) RETURNING id",
        (f.nome, f.cargo_padrao)
    )
    novo_id = cur.fetchone()[0]
    conn.commit(); cur.close(); conn.close()
    return {"id": str(novo_id), "nome": f.nome, "cargo_padrao": f.cargo_padrao}

@app.put("/funcionarios/{id}")
def atualizar_funcionario(id: str, f: FuncionarioUpdate):
    conn = get_connection()
    cur = conn.cursor()
    campos = []
    valores = []
    if f.nome is not None:
        campos.append("nome = %s"); valores.append(f.nome)
    if f.cargo_padrao is not None:
        campos.append("cargo_padrao = %s"); valores.append(f.cargo_padrao)
    if f.ativo is not None:
        campos.append("ativo = %s"); valores.append(f.ativo)
    if not campos:
        raise HTTPException(status_code=400, detail="Nenhum campo para atualizar")
    valores.append(id)
    cur.execute(f"UPDATE funcionarios SET {', '.join(campos)} WHERE id = %s", valores)
    conn.commit(); cur.close(); conn.close()
    return {"mensagem": "Funcionário atualizado"}

@app.delete("/funcionarios/{id}")
def desativar_funcionario(id: str):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE funcionarios SET ativo = FALSE WHERE id = %s", (id,))
    conn.commit(); cur.close(); conn.close()
    return {"mensagem": "Funcionário desativado"}

# ============================================================
# PLANTÕES
# ============================================================

@app.get("/plantoes")
def listar_plantoes():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT p.id, p.data, p.turno, p.observacoes, p.criado_em,
               u.nome as usuario_nome
        FROM plantoes p
        LEFT JOIN usuarios u ON p.id_usuario = u.id
        ORDER BY p.data DESC
    """)
    rows = cur.fetchall()
    cur.close(); conn.close()
    return [
        {
            "id": str(r[0]), "data": str(r[1]), "turno": r[2],
            "observacoes": r[3], "criado_em": str(r[4]), "usuario": r[5]
        }
        for r in rows
    ]

@app.get("/plantoes/{id}")
def buscar_plantao(id: str):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, data, turno, observacoes FROM plantoes WHERE id = %s", (id,))
    row = cur.fetchone()
    if not row:
        cur.close(); conn.close()
        raise HTTPException(status_code=404, detail="Plantão não encontrado")
    cur.execute("""
        SELECT e.id, f.nome, f.cargo_padrao, e.funcao, e.viatura, e.turno_parcial
        FROM escala_plantao e
        JOIN funcionarios f ON e.id_funcionario = f.id
        WHERE e.id_plantao = %s
        ORDER BY e.funcao
    """, (id,))
    escala = cur.fetchall()
    cur.close(); conn.close()
    return {
        "id": str(row[0]), "data": str(row[1]), "turno": row[2], "observacoes": row[3],
        "escala": [
            {"id": str(e[0]), "nome": e[1], "cargo_padrao": e[2],
             "funcao": e[3], "viatura": e[4], "turno_parcial": e[5]}
            for e in escala
        ]
    }

@app.get("/plantoes/data/{data}")
def buscar_plantao_por_data(data: str):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, data, turno FROM plantoes WHERE data = %s", (data,))
    rows = cur.fetchall()
    cur.close(); conn.close()
    return [{"id": str(r[0]), "data": str(r[1]), "turno": r[2]} for r in rows]

@app.post("/plantoes", status_code=201)
def criar_plantao(p: PlantaoCreate):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO plantoes (data, turno, observacoes, id_usuario) VALUES (%s, %s, %s, %s) RETURNING id",
            (p.data, p.turno, p.observacoes, p.id_usuario)
        )
        novo_id = cur.fetchone()[0]
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=f"Erro ao criar plantão: {str(e)}")
    finally:
        cur.close(); conn.close()
    return {"id": str(novo_id), "data": p.data, "turno": p.turno}

@app.delete("/plantoes/{id}")
def deletar_plantao(id: str):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM escala_plantao WHERE id_plantao = %s", (id,))
    cur.execute("DELETE FROM plantoes WHERE id = %s", (id,))
    conn.commit(); cur.close(); conn.close()
    return {"mensagem": "Plantão removido"}

# ============================================================
# ESCALA
# ============================================================

@app.post("/escala", status_code=201)
def adicionar_escala(e: EscalaCreate):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO escala_plantao (id_plantao, id_funcionario, funcao, viatura, turno_parcial)
            VALUES (%s, %s, %s, %s, %s) RETURNING id
        """, (e.id_plantao, e.id_funcionario, e.funcao, e.viatura, e.turno_parcial))
        novo_id = cur.fetchone()[0]
        conn.commit()
    except Exception as ex:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(ex))
    finally:
        cur.close(); conn.close()
    return {"id": str(novo_id)}

@app.delete("/escala/{id}")
def remover_escala(id: str):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM escala_plantao WHERE id = %s", (id,))
    conn.commit(); cur.close(); conn.close()
    return {"mensagem": "Removido da escala"}

# ============================================================
# INFORMATIVO
# ============================================================

@app.get("/plantoes/{id}/informativo")
def gerar_informativo(id: str):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT data, turno FROM plantoes WHERE id = %s", (id,))
    plantao = cur.fetchone()
    if not plantao:
        cur.close(); conn.close()
        raise HTTPException(status_code=404, detail="Plantão não encontrado")

    cur.execute("""
        SELECT f.nome, e.funcao, e.viatura, e.turno_parcial
        FROM escala_plantao e
        JOIN funcionarios f ON e.id_funcionario = f.id
        WHERE e.id_plantao = %s
    """, (id,))
    escala = cur.fetchall()
    cur.close(); conn.close()

    data = str(plantao[0])
    turno = plantao[1]
    hora_ini = turno.split("-")[0] + "h"
    hora_fim = turno.split("-")[1] + "h"

    def get(funcao, viatura=None):
        for e in escala:
            if e[1] == funcao and (viatura is None or e[2] == viatura):
                nome = e[0]
                if e[3]:
                    return f"{nome} (das {e[3].replace('-',':')}:00 às {e[3].split('-')[1]}:00)"
                return nome
        return "🚫"

    def get_zeladores():
        z = [e[0] for e in escala if e[1] == "Zelador"]
        return " & ".join(z) if z else "🚫"

    data_fmt = "/".join(reversed(data.split("-")))

    texto = f"""*Informativo do Plantão*

*Data :* {data_fmt}
*Horário :* {hora_ini} às {hora_fim}

*RO :* {get('RO')}
*TARM 1 :* {get('TARM1')}
*TARM 2 :* {get('TARM2')}
*TARM 3 :* {get('TARM3')}

*M.R. :* {get('MR')}

*Condutores :*
*VTR 01 :* {get('Condutor', 'VTR01')}
*VTR 02 :* {get('Condutor', 'VTR02')}
*VTR 03 :* {get('Condutor', 'VTR03')}
*SOCIAL :* {get('Condutor', 'SOCIAL')}
*SOCIAL 03 :* {get('Condutor', 'SOCIAL03')}

*Téc Enf / Enfermeiros :*
*VTR 01 :* {get('Tecnico de Enfermagem', 'VTR01')}
*VTR 02 :* {get('Tecnico de Enfermagem', 'VTR02')}
*VTR 03 :* {get('Tecnico de Enfermagem', 'VTR03')}
*SOCIAL :* {get('Tecnico de Enfermagem', 'SOCIAL')}
*SOCIAL 03 :* {get('Tecnico de Enfermagem', 'SOCIAL03')}

Zeladores: {get_zeladores()}

_*Bom dia e bom plantão!*_"""

    return {"informativo": texto}

# ============================================================
# RELATÓRIOS
# ============================================================

@app.get("/relatorios/funcionario/{id}")
def relatorio_funcionario(id: str, inicio: str = None, fim: str = None):
    conn = get_connection()
    cur = conn.cursor()
    query = """
        SELECT p.data, p.turno, e.funcao, e.viatura
        FROM escala_plantao e
        JOIN plantoes p ON e.id_plantao = p.id
        WHERE e.id_funcionario = %s
    """
    params = [id]
    if inicio:
        query += " AND p.data >= %s"; params.append(inicio)
    if fim:
        query += " AND p.data <= %s"; params.append(fim)
    query += " ORDER BY p.data DESC"
    cur.execute(query, params)
    rows = cur.fetchall()
    cur.close(); conn.close()
    return {
        "total": len(rows),
        "plantoes": [{"data": str(r[0]), "turno": r[1], "funcao": r[2], "viatura": r[3]} for r in rows]
    }

@app.get("/relatorios/vtrs-sem-tripulacao")
def vtrs_sem_tripulacao():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT p.id, p.data, p.turno, e.viatura
        FROM escala_plantao e
        JOIN plantoes p ON e.id_plantao = p.id
        WHERE e.viatura IS NOT NULL
        GROUP BY p.id, p.data, p.turno, e.viatura
        HAVING COUNT(DISTINCT e.funcao) < 2
        ORDER BY p.data DESC
    """)
    rows = cur.fetchall()
    cur.close(); conn.close()
    return [{"plantao_id": str(r[0]), "data": str(r[1]), "turno": r[2], "viatura": r[3]} for r in rows]
