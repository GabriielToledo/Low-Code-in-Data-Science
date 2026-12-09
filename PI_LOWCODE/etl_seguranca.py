import pandas as pd
import sqlite3
from pathlib import Path


def carregar_e_limpar_dados(caminho_csv: str) -> pd.DataFrame:
    """Lê o CSV bruto, valida tipos e remove duplicidades."""
    df = pd.read_csv(caminho_csv, encoding="utf-8")
    df = df.drop_duplicates(subset=["id_evento"]).copy()
    df["data_hora"] = pd.to_datetime(df["data_hora"], errors="coerce")
    df = df.dropna(subset=["data_hora", "usuario", "registros_acessados"])
    df["registros_acessados"] = pd.to_numeric(df["registros_acessados"], errors="coerce").fillna(0).astype(int)
    return df


def enriquecer_e_classificar(df: pd.DataFrame) -> pd.DataFrame:
    """Aplica engenharia de atributos temporais e regras de risco LGPD."""
    df["hora"] = df["data_hora"].dt.hour
    df["data"] = df["data_hora"].dt.date
    df["fora_expediente"] = df["hora"].apply(lambda h: "Sim" if (h < 8 or h >= 19) else "Não")

    def definir_risco(row) -> str:
        sensivel = row["dado_sensivel"] == "Sim"
        sem_anon = row["base_anonimizada"] == "Não"
        fora_hora = row["fora_expediente"] == "Sim"
        acao = row["acao"]
        volume = row["registros_acessados"]

        if acao == "Exportação" and sensivel and (sem_anon or volume > 500 or fora_hora):
            return "Alto Risco"
        if sensivel and (volume > 400 or fora_hora or acao == "Alteração"):
            return "Médio Risco"
        return "Baixo Risco"

    df["nivel_risco"] = df.apply(definir_risco, axis=1)
    return df


def salvar_sqlite(df: pd.DataFrame, caminho_db: str = "auditoria_lgpd.db") -> None:
    """Persiste os dados tratados em banco SQLite para integração relacional."""
    df_export = df.copy()
    df_export["data_hora"] = df_export["data_hora"].dt.strftime("%Y-%m-%d %H:%M:%S")
    df_export["data"] = df_export["data"].astype(str)
    with sqlite3.connect(caminho_db) as conn:
        df_export.to_sql("eventos_auditoria", conn, if_exists="replace", index=False)


def executar_pipeline(caminho_csv: str = "dados_auditoria_lgpd.csv") -> pd.DataFrame:
    df_limpo = carregar_e_limpar_dados(caminho_csv)
    df_tratado = enriquecer_e_classificar(df_limpo)
    salvar_sqlite(df_tratado)
    return df_tratado


if __name__ == "__main__":
    if Path("dados_auditoria_lgpd.csv").exists():
        resultado = executar_pipeline()
        print("Pipeline concluído com sucesso! Total de registros:", len(resultado))
        print(resultado["nivel_risco"].value_counts())
    else:
        print("Arquivo dados_auditoria_lgpd.csv não encontrado.")