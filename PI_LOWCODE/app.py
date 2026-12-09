from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.express as px
from etl_seguranca import executar_pipeline

BASE_DIR = Path(__file__).resolve().parent

st.set_page_config(
    page_title="Monitor de Privacidade e Riscos LGPD",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

@st.cache_data
def carregar_dados() -> pd.DataFrame:
    caminho_csv = BASE_DIR / "dados_auditoria_lgpd.csv"
    return executar_pipeline(str(caminho_csv))
df = carregar_dados()

# --- SIDEBAR: FILTROS ---
st.sidebar.header("Filtros de Auditoria")

min_data = df["data"].min()
max_data = df["data"].max()
periodo = st.sidebar.date_input(
    "Período de Análise",
    value=(min_data, max_data),
    min_value=min_data,
    max_value=max_data
)

departamentos = sorted(df["departamento"].unique())
dept_sel = st.sidebar.multiselect("Departamento", departamentos, default=departamentos)

sensiveis = sorted(df["dado_sensivel"].unique())
sensivel_sel = st.sidebar.multiselect("Dado Sensível", sensiveis, default=sensiveis)

acoes = sorted(df["acao"].unique())
acao_sel = st.sidebar.multiselect("Tipo de Ação", acoes, default=acoes)

riscos = ["Alto Risco", "Médio Risco", "Baixo Risco"]
risco_sel = st.sidebar.multiselect("Nível de Criticidade", riscos, default=riscos)

if isinstance(periodo, tuple) and len(periodo) == 2:
    data_ini, data_fim = periodo
else:
    data_ini, data_fim = min_data, max_data

df_filtrado = df[
    (df["data"] >= data_ini) &
    (df["data"] <= data_fim) &
    (df["departamento"].isin(dept_sel)) &
    (df["dado_sensivel"].isin(sensivel_sel)) &
    (df["acao"].isin(acao_sel)) &
    (df["nivel_risco"].isin(risco_sel))
]

# --- CABEÇALHO ---
st.title("🛡️ Monitoramento de Riscos de Privacidade e Vazamento de Dados (LGPD)")
st.markdown(
    "Painel gerencial para rastreabilidade de acessos, identificação de anomalias e suporte à governança de dados."
)

# --- LINHA 1: KPIs ---
col1, col2, col3, col4 = st.columns(4)

total_eventos = len(df_filtrado)
alertas_alto = len(df_filtrado[df_filtrado["nivel_risco"] == "Alto Risco"])
vol_sensivel_exp = df_filtrado[
    (df_filtrado["dado_sensivel"] == "Sim") & (df_filtrado["acao"] == "Exportação")
]["registros_acessados"].sum()

bases_unicas = df_filtrado[["base_acessada", "base_anonimizada"]].drop_duplicates()
taxa_anon = (
    (bases_unicas["base_anonimizada"] == "Sim").mean() * 100
    if len(bases_unicas) > 0 else 0.0
)

col1.metric("Eventos Monitorados", f"{total_eventos:,}".replace(",", "."))
col2.metric("Alertas de Alto Risco", f"{alertas_alto:,}".replace(",", "."))
col3.metric("Registros Sensíveis Exportados", f"{vol_sensivel_exp:,}".replace(",", "."))
col4.metric("Bases Anonimizadas", f"{taxa_anon:.1f}%")

st.divider()

# --- LINHA 2: GRÁFICOS ANALÍTICOS ---
g1, g2 = st.columns(2)

with g1:
    st.subheader("Distribuição Horária de Eventos por Criticidade")
    eventos_hora = (
        df_filtrado.groupby(["hora", "nivel_risco"])
        .size()
        .reset_index(name="quantidade")
    )
    fig_hora = px.area(
        eventos_hora,
        x="hora",
        y="quantidade",
        color="nivel_risco",
        color_discrete_map={
            "Alto Risco": "#D9534F",
            "Médio Risco": "#F0AD4E",
            "Baixo Risco": "#2B6CB0"
        },
        labels={"hora": "Hora do Dia (0h - 23h)", "quantidade": "Qtd. de Eventos", "nivel_risco": "Criticidade"}
    )
    fig_hora.update_layout(xaxis=dict(dtick=2), margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig_hora, use_container_width=True)

with g2:
    st.subheader("Ocorrências por Departamento e Nível de Risco")
    eventos_dept = (
        df_filtrado.groupby(["departamento", "nivel_risco"])
        .size()
        .reset_index(name="quantidade")
    )
    fig_dept = px.bar(
        eventos_dept,
        x="departamento",
        y="quantidade",
        color="nivel_risco",
        barmode="stack",
        color_discrete_map={
            "Alto Risco": "#D9534F",
            "Médio Risco": "#F0AD4E",
            "Baixo Risco": "#2B6CB0"
        },
        labels={"departamento": "Departamento", "quantidade": "Qtd. de Eventos", "nivel_risco": "Criticidade"}
    )
    fig_dept.update_layout(margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig_dept, use_container_width=True)

st.divider()

# --- LINHA 3: TABELA DE AUDITORIA E EXPORTAÇÃO ---
st.subheader("Detalhamento de Eventos de Auditoria")

colunas_exibicao = [
    "id_evento", "data_hora", "usuario", "departamento",
    "base_acessada", "dado_sensivel", "base_anonimizada",
    "acao", "registros_acessados", "ip_origem", "fora_expediente", "nivel_risco"
]
colunas_presentes = [c for c in colunas_exibicao if c in df_filtrado.columns]

df_exibicao = df_filtrado[colunas_presentes].sort_values(
    by=["nivel_risco", "registros_acessados"], ascending=[True, False]
)

st.dataframe(df_exibicao, use_container_width=True, hide_index=True)

csv_export = df_exibicao.to_csv(index=False).encode("utf-8")
st.download_button(
    label="📥 Exportar Eventos Filtrados (CSV)",
    data=csv_export,
    file_name="relatorio_auditoria_lgpd.csv",
    mime="text/csv"
)
