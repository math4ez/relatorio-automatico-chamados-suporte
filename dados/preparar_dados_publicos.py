"""Baixa e prepara a base pública de incidentes usada neste projeto.

Fonte: "Incident management process enriched event log" (UCI Machine
Learning Repository, dataset 498), log de eventos anonimizado de uma
instância real do ServiceNow usada por uma empresa de TI.

Licença: Creative Commons Attribution 4.0 International (CC BY 4.0).
Citação: Amaral, C., Fantinato, M., & Peres, S. (2018). Incident
management process enriched event log [Dataset]. UCI Machine Learning
Repository. https://doi.org/10.24432/C57S4H

O arquivo original tem 141.712 eventos de 24.918 incidentes (várias linhas
por incidente). Este script reduz o log a uma linha por incidente, usando
o último evento registrado de cada um, e traduz os campos para o formato
aceito pelo relatório. Nenhum campo de identificação de pessoas
(caller_id, opened_by, assigned_to etc.) é mantido.

Uso:
    python dados/preparar_dados_publicos.py

Gera ``dados/chamados_publicos.csv`` ao lado deste script.
"""

from __future__ import annotations

import io
from pathlib import Path
import urllib.request
import zipfile

import pandas as pd

URL = (
    "https://archive.ics.uci.edu/static/public/498/"
    "incident+management+process+enriched+event+log.zip"
)

PRIORIDADES = {
    "1 - Critical": "1 - Crítica",
    "2 - High": "2 - Alta",
    "3 - Moderate": "3 - Moderada",
    "4 - Low": "4 - Baixa",
}

STATUS = {
    "New": "Novo",
    "Active": "Em andamento",
    "Awaiting User Info": "Aguardando usuário",
    "Awaiting Vendor": "Aguardando fornecedor",
    "Awaiting Problem": "Aguardando problema",
    "Awaiting Evidence": "Aguardando evidência",
    "Resolved": "Resolvido",
    "Closed": "Fechado",
}


def baixar_eventos(url: str = URL) -> pd.DataFrame:
    """Baixa o ZIP do UCI e lê o CSV de eventos sem salvar o arquivo bruto."""
    with urllib.request.urlopen(url, timeout=120) as resposta:
        conteudo = resposta.read()
    with zipfile.ZipFile(io.BytesIO(conteudo)) as arquivo:
        nome_csv = next(
            nome for nome in arquivo.namelist() if nome.endswith(".csv")
        )
        with arquivo.open(nome_csv) as csv_bruto:
            return pd.read_csv(csv_bruto, low_memory=False)


def preparar(eventos: pd.DataFrame) -> pd.DataFrame:
    """Reduz o log de eventos a uma linha por incidente (último evento)."""
    dados = eventos.copy()
    for coluna in ("opened_at", "resolved_at", "sys_updated_at"):
        dados[coluna] = pd.to_datetime(
            dados[coluna], format="%d/%m/%Y %H:%M", errors="coerce"
        )

    dados = dados.sort_values(["number", "sys_updated_at", "sys_mod_count"])
    ultimo = dados.groupby("number", as_index=False).tail(1).copy()

    def categoria(valor: object) -> str:
        texto = str(valor).strip()
        return texto.replace("Category", "Categoria") if texto != "?" else "Não informado"

    def equipe(valor: object) -> str:
        texto = str(valor).strip()
        return texto.replace("Group", "Grupo") if texto != "?" else "Não informado"

    preparado = pd.DataFrame(
        {
            "id": ultimo["number"],
            "abertura": ultimo["opened_at"].dt.strftime("%Y-%m-%d %H:%M"),
            # fechamento = resolved_at (momento da resolução), não closed_at
            # (encerramento administrativo, dias depois). Pode vir vazio.
            "fechamento": ultimo["resolved_at"].dt.strftime("%Y-%m-%d %H:%M"),
            "categoria": ultimo["category"].map(categoria),
            "prioridade": ultimo["priority"].map(PRIORIDADES).fillna("Não informado"),
            "status": ultimo["incident_state"].map(STATUS).fillna("Não informado"),
            # made_sla do último evento: True = SLA cumprido na origem.
            "dentro_sla": ultimo["made_sla"].map({True: "Sim", False: "Não"}),
            "reaberto": (ultimo["reopen_count"] > 0).map({True: "Sim", False: "Não"}),
            "equipe": ultimo["assignment_group"].map(equipe),
        }
    )
    return preparado.sort_values("abertura").reset_index(drop=True)


if __name__ == "__main__":
    eventos = baixar_eventos()
    preparado = preparar(eventos)
    saida = Path(__file__).with_name("chamados_publicos.csv")
    preparado.to_csv(saida, index=False, encoding="utf-8")
    print(
        f"{len(eventos)} eventos -> {len(preparado)} incidentes em {saida}"
    )
