"""Núcleo do gerador automático de relatórios de chamados de suporte.

O módulo lê CSV ou Excel, normaliza nomes de colunas comuns em português,
calcula indicadores operacionais e exporta um relatório Excel formatado.
Nenhum dado é enviado para serviços externos.
"""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
import re
import unicodedata
from typing import BinaryIO

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


ALIASES = {
    "id": {"id", "chamado", "numero", "numero do chamado", "ticket", "codigo"},
    "abertura": {
        "abertura",
        "data abertura",
        "data de abertura",
        "aberto em",
        "criado em",
        "data criacao",
        "data de criacao",
        "opened at",
        "created at",
    },
    "fechamento": {
        "fechamento",
        "data fechamento",
        "data de fechamento",
        "fechado em",
        "resolvido em",
        "data resolucao",
        "data de resolucao",
        "concluido em",
        "resolved at",
        "closed at",
    },
    "categoria": {"categoria", "tipo", "assunto", "grupo", "classificacao", "category"},
    "prioridade": {"prioridade", "urgencia", "criticidade", "priority"},
    "status": {"status", "situacao", "estado", "incident state", "state"},
    "sla_horas": {"sla horas", "sla (h)", "meta sla", "prazo sla", "sla"},
    "tempo_resolucao_horas": {
        "tempo resolucao horas",
        "tempo de resolucao horas",
        "tempo resolucao (h)",
        "tempo de resolucao (h)",
        "horas resolucao",
        "tempo atendimento horas",
    },
    "reaberto": {"reaberto", "reabertura", "foi reaberto"},
    # Resultado de SLA já registrado pelo sistema de origem (ex.: made_sla
    # do ServiceNow). Quando presente, tem preferência sobre sla_horas.
    "dentro_sla": {
        "dentro sla",
        "dentro do sla",
        "made sla",
        "sla cumprido",
        "cumpriu sla",
    },
    "equipe": {"equipe", "grupo responsavel", "time", "analista", "responsavel"},
    # Metadados opcionais do contrato de integração com a triagem por IA.
    "confianca_categoria": {
        "confianca categoria",
        "confianca da categoria",
        "confianca",
    },
    "origem_triagem": {"origem triagem", "origem da triagem", "origem"},
    "descricao": {"descricao", "texto do chamado", "texto chamado"},
}

REQUIRED_COLUMNS = {"abertura", "categoria", "prioridade", "status"}
RESOLVED_STATUSES = {
    "resolvido",
    "resolvida",
    "fechado",
    "fechada",
    "concluido",
    "concluida",
    "encerrado",
    "encerrada",
    "solucionado",
    "solucionada",
    "closed",
    "resolved",
}
TRUE_VALUES = {"sim", "s", "true", "1", "yes", "y", "reaberto"}
FALSE_VALUES = {"nao", "n", "false", "0", "no"}


def _normalize_text(value: object) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(char for char in text if not unicodedata.combining(char))
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _canonical_columns(columns: list[object]) -> dict[object, str]:
    reverse_aliases = {
        _normalize_text(alias): canonical
        for canonical, aliases in ALIASES.items()
        for alias in aliases
    }
    mapping: dict[object, str] = {}
    used: set[str] = set()
    for column in columns:
        canonical = reverse_aliases.get(_normalize_text(column))
        if canonical and canonical not in used:
            mapping[column] = canonical
            used.add(canonical)
    return mapping


def _read_csv(source: BinaryIO | BytesIO) -> pd.DataFrame:
    raw = source.read()
    if isinstance(raw, str):
        raw = raw.encode("utf-8")
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:  # pragma: no cover - latin-1 aceita qualquer byte
        text = raw.decode("utf-8", errors="replace")

    first_line = text.splitlines()[0] if text.splitlines() else ""
    separator = ";" if first_line.count(";") > first_line.count(",") else ","
    return pd.read_csv(BytesIO(text.encode("utf-8")), sep=separator)


def read_tickets(source: BinaryIO | BytesIO, filename: str = "") -> pd.DataFrame:
    """Lê um arquivo CSV/XLSX e devolve os dados já normalizados."""
    lower_name = filename.lower()
    if lower_name.endswith((".xlsx", ".xls")):
        frame = pd.read_excel(source)
    else:
        frame = _read_csv(source)
    return normalize_tickets(frame)


def _parse_dates(values: pd.Series) -> pd.Series:
    """Aceita ISO (AAAA-MM-DD) e datas brasileiras (DD/MM/AAAA) sem trocar mês/dia."""
    text = values.astype("string").str.strip()
    parsed = pd.Series(pd.NaT, index=values.index, dtype="datetime64[ns]")
    iso_mask = text.str.match(r"^\d{4}-\d{2}-\d{2}", na=False).fillna(False).astype(bool)
    if iso_mask.any():
        parsed.loc[iso_mask] = pd.to_datetime(
            text.loc[iso_mask], errors="coerce", format="mixed"
        )
    other_mask = ~iso_mask & text.notna() & text.ne("").fillna(False).astype(bool)
    if other_mask.any():
        parsed.loc[other_mask] = pd.to_datetime(
            text.loc[other_mask],
            errors="coerce",
            dayfirst=True,
            format="mixed",
        )
    return parsed


def normalize_tickets(frame: pd.DataFrame) -> pd.DataFrame:
    """Normaliza colunas e tipos, levantando erro claro se faltar algo essencial."""
    if frame.empty:
        raise ValueError("O arquivo não contém linhas de chamados.")

    renamed = frame.rename(columns=_canonical_columns(list(frame.columns))).copy()
    missing = sorted(REQUIRED_COLUMNS - set(renamed.columns))
    if missing:
        labels = {
            "abertura": "data de abertura",
            "categoria": "categoria",
            "prioridade": "prioridade",
            "status": "status",
        }
        raise ValueError(
            "Colunas obrigatórias ausentes: "
            + ", ".join(labels[column] for column in missing)
            + "."
        )

    keep = [column for column in ALIASES if column in renamed.columns]
    data = renamed[keep].copy()
    data["abertura"] = _parse_dates(data["abertura"])
    if "fechamento" in data:
        data["fechamento"] = _parse_dates(data["fechamento"])

    for column in (
        "categoria",
        "prioridade",
        "status",
        "equipe",
        "origem_triagem",
        "descricao",
    ):
        if column in data:
            data[column] = (
                data[column].fillna("Não informado").astype(str).str.strip()
            )
            data.loc[data[column] == "", column] = "Não informado"

    for column in ("sla_horas", "tempo_resolucao_horas", "confianca_categoria"):
        if column in data:
            values = data[column].astype(str).str.replace(",", ".", regex=False)
            data[column] = pd.to_numeric(values, errors="coerce")

    if "tempo_resolucao_horas" not in data:
        data["tempo_resolucao_horas"] = pd.NA
    if "fechamento" in data:
        calculated = (
            data["fechamento"] - data["abertura"]
        ).dt.total_seconds() / 3600
        data["tempo_resolucao_horas"] = data["tempo_resolucao_horas"].fillna(
            calculated
        )
    data["tempo_resolucao_horas"] = pd.to_numeric(
        data["tempo_resolucao_horas"], errors="coerce"
    )
    data.loc[data["tempo_resolucao_horas"] < 0, "tempo_resolucao_horas"] = pd.NA

    if "reaberto" in data:
        data["reaberto"] = data["reaberto"].map(
            lambda value: _normalize_text(value) in TRUE_VALUES
            or value is True
            or value == 1
        )

    if "dentro_sla" in data:
        def _parse_sla(value: object) -> object:
            if isinstance(value, bool):
                return value
            text = _normalize_text(value)
            if text in TRUE_VALUES:
                return True
            if text in FALSE_VALUES:
                return False
            return pd.NA

        data["dentro_sla"] = data["dentro_sla"].map(_parse_sla).astype("boolean")

    data = data.dropna(subset=["abertura"]).reset_index(drop=True)
    if data.empty:
        raise ValueError("Nenhuma data de abertura válida foi encontrada.")
    return data


@dataclass(frozen=True)
class Report:
    total: int
    resolved: int
    open_tickets: int
    resolution_rate: float
    average_resolution_hours: float | None
    median_resolution_hours: float | None
    sla_rate: float | None
    reopened_rate: float | None
    period_start: pd.Timestamp
    period_end: pd.Timestamp
    by_category: pd.Series
    by_priority: pd.Series
    by_status: pd.Series

    @property
    def summary(self) -> str:
        parts = [
            f"Foram analisados {self.total} chamados entre "
            f"{self.period_start:%d/%m/%Y} e {self.period_end:%d/%m/%Y}.",
            f"{self.resolved} foram resolvidos "
            f"({self.resolution_rate:.1%} do total) e {self.open_tickets} "
            "permanecem em aberto ou em andamento.",
        ]
        if self.average_resolution_hours is not None:
            parts.append(
                "O tempo médio de resolução foi de "
                f"{self.average_resolution_hours:.1f} horas."
            )
        if self.sla_rate is not None:
            parts.append(
                f"{self.sla_rate:.1%} dos chamados resolvidos com SLA "
                "registrado ficaram dentro do SLA."
            )
        if not self.by_category.empty:
            category = str(self.by_category.index[0])
            count = int(self.by_category.iloc[0])
            parts.append(
                f"A categoria mais frequente foi {category}, com {count} chamados."
            )
        return " ".join(parts)


def build_report(data: pd.DataFrame) -> Report:
    normalized_status = data["status"].map(_normalize_text)
    resolved_mask = normalized_status.isin(RESOLVED_STATUSES)
    resolved = int(resolved_mask.sum())
    total = len(data)

    resolution_times = data.loc[resolved_mask, "tempo_resolucao_horas"].dropna()
    average = (
        float(resolution_times.mean()) if not resolution_times.empty else None
    )
    median = float(resolution_times.median()) if not resolution_times.empty else None

    sla_rate = None
    if "dentro_sla" in data:
        # Resultado registrado na origem (ex.: made_sla): denominador são os
        # resolvidos com esse campo preenchido.
        sla_registrado = data.loc[resolved_mask, "dentro_sla"].dropna()
        if not sla_registrado.empty:
            sla_rate = float(sla_registrado.mean())
    if sla_rate is None and "sla_horas" in data:
        sla_data = data.loc[
            resolved_mask
            & data["sla_horas"].notna()
            & data["tempo_resolucao_horas"].notna()
        ]
        if not sla_data.empty:
            sla_rate = float(
                (sla_data["tempo_resolucao_horas"] <= sla_data["sla_horas"]).mean()
            )

    reopened_rate = None
    if "reaberto" in data and resolved:
        reopened_rate = float(data.loc[resolved_mask, "reaberto"].mean())

    return Report(
        total=total,
        resolved=resolved,
        open_tickets=total - resolved,
        resolution_rate=resolved / total if total else 0,
        average_resolution_hours=average,
        median_resolution_hours=median,
        sla_rate=sla_rate,
        reopened_rate=reopened_rate,
        period_start=data["abertura"].min(),
        period_end=data["abertura"].max(),
        by_category=data["categoria"].value_counts(),
        by_priority=data["prioridade"].value_counts(),
        by_status=data["status"].value_counts(),
    )


def _style_header(sheet, row: int, columns: int) -> None:
    fill = PatternFill("solid", fgColor="12352A")
    font = Font(color="FFFFFF", bold=True)
    for column in range(1, columns + 1):
        cell = sheet.cell(row=row, column=column)
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center")


def _write_series(sheet, title: str, series: pd.Series) -> None:
    sheet.title = title
    sheet.append([title, "Chamados", "Participação"])
    total = int(series.sum()) or 1
    for label, count in series.items():
        sheet.append([str(label), int(count), int(count) / total])
    _style_header(sheet, 1, 3)
    sheet.column_dimensions["A"].width = 34
    sheet.column_dimensions["B"].width = 16
    sheet.column_dimensions["C"].width = 18
    for row in range(2, sheet.max_row + 1):
        sheet.cell(row=row, column=3).number_format = "0.0%"
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = f"A1:C{sheet.max_row}"

    if len(series) > 1:
        chart = BarChart()
        chart.type = "col"
        chart.title = f"Chamados por {title.lower()}"
        chart.y_axis.title = "Chamados"
        chart.legend = None
        values = Reference(sheet, min_col=2, min_row=1, max_row=sheet.max_row)
        categories = Reference(sheet, min_col=1, min_row=2, max_row=sheet.max_row)
        chart.add_data(values, titles_from_data=True)
        chart.set_categories(categories)
        chart.height = 7
        chart.width = 13
        sheet.add_chart(chart, "E2")


def export_excel(data: pd.DataFrame, report: Report) -> bytes:
    """Gera um relatório Excel formatado e devolve os bytes do arquivo."""
    workbook = Workbook()
    summary_sheet = workbook.active
    summary_sheet.title = "Resumo"
    summary_sheet.sheet_properties.pageSetUpPr.fitToPage = True
    summary_sheet.page_setup.orientation = "portrait"
    summary_sheet.page_setup.fitToWidth = 1
    summary_sheet.column_dimensions["A"].width = 38
    summary_sheet.column_dimensions["B"].width = 24

    summary_sheet.merge_cells("A1:B1")
    title = summary_sheet["A1"]
    title.value = "Relatório automático de chamados de suporte"
    title.font = Font(size=16, bold=True, color="12352A")
    title.alignment = Alignment(vertical="center")
    summary_sheet.row_dimensions[1].height = 30

    rows = [
        ("Período analisado", f"{report.period_start:%d/%m/%Y} a {report.period_end:%d/%m/%Y}"),
        ("Total de chamados", report.total),
        ("Resolvidos", report.resolved),
        ("Em aberto ou andamento", report.open_tickets),
        ("Taxa de resolução", report.resolution_rate),
        ("Tempo médio de resolução (horas)", report.average_resolution_hours),
        ("Tempo mediano de resolução (horas)", report.median_resolution_hours),
        ("Dentro do SLA", report.sla_rate),
        ("Reabertos", report.reopened_rate),
    ]
    summary_sheet.append(["Indicador", "Valor"])
    _style_header(summary_sheet, 2, 2)
    for label, value in rows:
        summary_sheet.append([label, value if value is not None else "Não disponível"])

    percent_rows = {7, 10, 11}
    for row in percent_rows:
        if isinstance(summary_sheet.cell(row=row, column=2).value, float):
            summary_sheet.cell(row=row, column=2).number_format = "0.0%"
    for row in (8, 9):
        if isinstance(summary_sheet.cell(row=row, column=2).value, float):
            summary_sheet.cell(row=row, column=2).number_format = "0.0"

    summary_row = summary_sheet.max_row + 2
    summary_sheet.merge_cells(start_row=summary_row, start_column=1, end_row=summary_row, end_column=2)
    summary_sheet.cell(row=summary_row, column=1).value = "Resumo automático"
    summary_sheet.cell(row=summary_row, column=1).font = Font(bold=True, color="12352A")
    summary_sheet.merge_cells(
        start_row=summary_row + 1,
        start_column=1,
        end_row=summary_row + 4,
        end_column=2,
    )
    text_cell = summary_sheet.cell(row=summary_row + 1, column=1)
    text_cell.value = report.summary
    text_cell.alignment = Alignment(wrap_text=True, vertical="top")

    _write_series(workbook.create_sheet(), "Categorias", report.by_category)
    _write_series(workbook.create_sheet(), "Prioridades", report.by_priority)
    _write_series(workbook.create_sheet(), "Status", report.by_status)

    data_sheet = workbook.create_sheet("Dados tratados")
    headers = list(data.columns)
    data_sheet.append(headers)
    for row in data.itertuples(index=False, name=None):
        data_sheet.append([None if pd.isna(value) else value for value in row])
    _style_header(data_sheet, 1, len(headers))
    data_sheet.freeze_panes = "A2"
    data_sheet.auto_filter.ref = (
        f"A1:{get_column_letter(len(headers))}{data_sheet.max_row}"
    )
    for index, header in enumerate(headers, start=1):
        data_sheet.column_dimensions[get_column_letter(index)].width = min(
            max(len(str(header)) + 4, 16), 28
        )

    output = BytesIO()
    workbook.save(output)
    return output.getvalue()
