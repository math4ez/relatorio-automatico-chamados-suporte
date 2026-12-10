from io import BytesIO
from pathlib import Path

import streamlit as st

from relatorio import build_report, export_excel, read_tickets


st.set_page_config(
    page_title="Relatório automático de chamados",
    page_icon="📊",
    layout="wide",
)

st.title("📊 Relatório automático de chamados de suporte")
st.write(
    "Envie um CSV ou Excel exportado do sistema de chamados e gere indicadores "
    "de volume, resolução e SLA sem montar o relatório manualmente."
)
st.caption(
    "Base de exemplo: 24.918 incidentes reais anonimizados do dataset "
    "público do UCI Machine Learning Repository (CC BY 4.0). "
    "Não envie dados sigilosos para demonstrações públicas."
)
st.info(
    "Integração leve: este relatório aceita diretamente o CSV exportado pela "
    "Triagem inteligente de chamados, preservando categoria, prioridade, "
    "SLA, confiança e descrição."
)

sample_path = Path(__file__).parent / "dados" / "chamados_publicos.csv"
use_sample = st.toggle("Usar a base pública de exemplo (24.918 incidentes, UCI)", value=True)
uploaded = st.file_uploader(
    "Ou envie seu arquivo CSV/XLSX",
    type=["csv", "xlsx", "xls"],
    disabled=use_sample,
)

source = None
filename = ""
if use_sample:
    source = BytesIO(sample_path.read_bytes())
    filename = sample_path.name
elif uploaded is not None:
    source = BytesIO(uploaded.getvalue())
    filename = uploaded.name

if source is None:
    st.info("Selecione um arquivo ou ative os dados de exemplo para começar.")
    st.stop()

try:
    data = read_tickets(source, filename)
    report = build_report(data)
except Exception as error:
    st.error(f"Não consegui processar o arquivo: {error}")
    st.stop()

columns = st.columns(5)
columns[0].metric("Chamados", report.total)
columns[1].metric("Resolvidos", report.resolved)
columns[2].metric("Taxa de resolução", f"{report.resolution_rate:.1%}")
columns[3].metric(
    "Tempo médio",
    f"{report.average_resolution_hours:.1f} h"
    if report.average_resolution_hours is not None
    else "—",
)
columns[4].metric(
    "Dentro do SLA",
    f"{report.sla_rate:.1%}" if report.sla_rate is not None else "—",
)

st.subheader("Resumo automático")
st.write(report.summary)

left, right = st.columns(2)
with left:
    st.subheader("Chamados por categoria")
    st.bar_chart(report.by_category)
with right:
    st.subheader("Chamados por prioridade")
    st.bar_chart(report.by_priority)

st.subheader("Dados tratados")
st.dataframe(data, width="stretch", hide_index=True)

st.download_button(
    "Baixar relatório Excel formatado",
    data=export_excel(data, report),
    file_name="relatorio-chamados-suporte.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    type="primary",
)
