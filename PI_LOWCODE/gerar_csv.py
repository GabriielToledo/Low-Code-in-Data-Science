import pandas as pd
import numpy as np
from datetime import datetime, timedelta

np.random.seed(42)

n_rows = 1000
start_date = datetime(2026, 11, 1, 0, 0, 0)

departamentos = ["RH", "Financeiro", "Comercial", "TI", "Atendimento"]
dept_weights = [0.18, 0.22, 0.25, 0.15, 0.20]

bases_info = {
    "tb_clientes": {"sensivel": "Sim", "anonimizada": "Sim", "depts": ["Comercial", "Atendimento"]},
    "tb_clientes_raw_pii": {"sensivel": "Sim", "anonimizada": "Não", "depts": ["Comercial", "Atendimento", "TI"]},
    "tb_folha_pagamento": {"sensivel": "Sim", "anonimizada": "Não", "depts": ["RH", "Financeiro"]},
    "tb_colaboradores_saude": {"sensivel": "Sim", "anonimizada": "Não", "depts": ["RH"]},
    "tb_transacoes_financeiras": {"sensivel": "Sim", "anonimizada": "Sim", "depts": ["Financeiro", "TI"]},
    "tb_chamados_suporte": {"sensivel": "Não", "anonimizada": "Sim", "depts": ["Atendimento", "TI"]},
    "tb_catalogo_produtos": {"sensivel": "Não", "anonimizada": "Sim", "depts": ["Comercial"]},
    "tb_logs_sistema": {"sensivel": "Não", "anonimizada": "Sim", "depts": ["TI"]}
}

usuarios_por_dept = {
    "RH": ["usr_rh_01", "usr_rh_02", "usr_rh_03"],
    "Financeiro": ["usr_fin_01", "usr_fin_02", "usr_fin_03", "usr_fin_04"],
    "Comercial": ["usr_com_01", "usr_com_02", "usr_com_03", "usr_com_04"],
    "TI": ["usr_ti_01", "usr_ti_02", "usr_ti_03"],
    "Atendimento": ["usr_atd_01", "usr_atd_02", "usr_atd_03", "usr_atd_04"]
}

acoes = ["Consulta", "Exportação", "Alteração"]
acao_weights = [0.68, 0.22, 0.10]

records = []

for i in range(1, n_rows + 1):
    day_offset = int(np.random.randint(0, 30))
    if np.random.rand() < 0.85:
        hour = int(np.random.randint(8, 19))
    else:
        hour = int(np.random.choice([0, 1, 2, 3, 4, 5, 6, 7, 19, 20, 21, 22, 23]))
    minute = int(np.random.randint(0, 60))
    second = int(np.random.randint(0, 60))
    dt = start_date + timedelta(days=day_offset, hours=hour, minutes=minute, seconds=second)

    dept = np.random.choice(departamentos, p=dept_weights)
    usuario = np.random.choice(usuarios_por_dept[dept])

    valid_bases = [b for b, info in bases_info.items() if dept in info["depts"]]
    base_acessada = np.random.choice(valid_bases)
    dado_sensivel = bases_info[base_acessada]["sensivel"]
    base_anonimizada = bases_info[base_acessada]["anonimizada"]

    acao = np.random.choice(acoes, p=acao_weights)

    if acao == "Alteração":
        registros = int(np.random.randint(1, 50))
    elif acao == "Consulta":
        registros = int(np.random.randint(400, 2500)) if np.random.rand() < 0.12 else int(np.random.randint(5, 350))
    else:
        registros = int(np.random.randint(501, 5000)) if np.random.rand() < 0.25 else int(np.random.randint(20, 480))

    ip_origem = f"10.{np.random.randint(10, 50)}.{np.random.randint(1, 255)}.{np.random.randint(2, 254)}"

    records.append({
        "id_evento": f"EVT-{i:04d}",
        "data_hora": dt.strftime("%Y-%m-%d %H:%M:%S"),
        "usuario": usuario,
        "departamento": dept,
        "base_acessada": base_acessada,
        "dado_sensivel": dado_sensivel,
        "acao": acao,
        "registros_acessados": registros,
        "ip_origem": ip_origem,
        "base_anonimizada": base_anonimizada
    })

df = pd.DataFrame(records).sort_values("data_hora").reset_index(drop=True)
df["id_evento"] = [f"EVT-{i:04d}" for i in range(1, len(df) + 1)]
df.to_csv("dados_auditoria_lgpd.csv", index=False, encoding="utf-8")
print("Arquivo dados_auditoria_lgpd.csv gerado com", len(df), "linhas.")