from io import BytesIO
import unittest

from openpyxl import load_workbook
import pandas as pd

from relatorio import build_report, export_excel, normalize_tickets, read_tickets


class ReportTests(unittest.TestCase):
    def test_normalizes_portuguese_aliases_and_metrics(self):
        frame = pd.DataFrame(
            {
                "Data de abertura": ["01/11/2026 08:00", "01/11/2026 09:00"],
                "Data de fechamento": ["01/11/2026 10:00", ""],
                "Categoria": ["Rede", "Acesso"],
                "Prioridade": ["Alta", "Média"],
                "Situação": ["Resolvido", "Aberto"],
                "Meta SLA": [8, 24],
                "Reaberto": ["Não", "Não"],
            }
        )
        data = normalize_tickets(frame)
        report = build_report(data)
        self.assertEqual(report.total, 2)
        self.assertEqual(report.resolved, 1)
        self.assertEqual(report.average_resolution_hours, 2)
        self.assertEqual(report.sla_rate, 1)

    def test_reads_semicolon_csv_with_decimal_comma(self):
        csv = (
            "abertura;categoria;prioridade;status;tempo_resolucao_horas;sla_horas\n"
            "01/11/2026;Acesso;Alta;Resolvido;1,5;8\n"
        ).encode("utf-8")
        data = read_tickets(BytesIO(csv), "chamados.csv")
        self.assertEqual(float(data.loc[0, "tempo_resolucao_horas"]), 1.5)

    def test_missing_required_column_has_clear_error(self):
        frame = pd.DataFrame({"abertura": ["01/11/2026"], "status": ["Aberto"]})
        with self.assertRaisesRegex(ValueError, "categoria"):
            normalize_tickets(frame)

    def test_reads_csv_exported_by_ai_triage(self):
        csv = (
            "id;abertura;fechamento;categoria;prioridade;status;sla_horas;"
            "confianca_categoria;origem_triagem;descricao\n"
            "CH-1;2026-12-06 16:45:00;;Rede;Alta;Aberto;4;0.87;triagem-ia;"
            "\"A internet do setor caiu; ninguém consegue trabalhar.\"\n"
        ).encode("utf-8-sig")
        data = read_tickets(BytesIO(csv), "chamado-triado.csv")
        report = build_report(data)

        self.assertEqual(report.total, 1)
        self.assertEqual(data.loc[0, "abertura"].month, 12)
        self.assertEqual(data.loc[0, "abertura"].day, 6)
        self.assertEqual(data.loc[0, "categoria"], "Rede")
        self.assertEqual(float(data.loc[0, "sla_horas"]), 4)
        self.assertEqual(float(data.loc[0, "confianca_categoria"]), 0.87)
        self.assertEqual(data.loc[0, "origem_triagem"], "triagem-ia")
        self.assertIn("internet do setor", data.loc[0, "descricao"])

    def test_uses_recorded_sla_result_when_available(self):
        # dentro_sla (ex.: made_sla do ServiceNow) tem preferência sobre a
        # comparação tempo x sla_horas e aceita Sim/Não e True/False.
        frame = pd.DataFrame(
            {
                "abertura": ["01/11/2026", "01/11/2026", "01/11/2026"],
                "categoria": ["Rede", "Rede", "Acesso"],
                "prioridade": ["Alta", "Alta", "Baixa"],
                "status": ["Fechado", "Fechado", "Fechado"],
                "tempo_resolucao_horas": [100, 1, 1],
                "sla_horas": [8, 8, 8],
                "dentro_sla": ["Sim", "Não", ""],
            }
        )
        report = build_report(normalize_tickets(frame))
        self.assertEqual(report.sla_rate, 0.5)

    def test_reads_english_servicenow_columns(self):
        frame = pd.DataFrame(
            {
                "opened_at": ["2016-02-29 01:16"],
                "resolved_at": ["2016-02-29 11:29"],
                "category": ["Category 55"],
                "priority": ["3 - Moderate"],
                "incident_state": ["Closed"],
                "made_sla": [True],
            }
        )
        data = normalize_tickets(frame)
        report = build_report(data)
        self.assertEqual(report.total, 1)
        self.assertEqual(report.sla_rate, 1)
        self.assertAlmostEqual(report.average_resolution_hours, 10 + 13 / 60)

    def test_excel_export_has_expected_sheets(self):
        frame = pd.DataFrame(
            {
                "abertura": ["01/11/2026", "02/11/2026"],
                "categoria": ["Rede", "Acesso"],
                "prioridade": ["Alta", "Baixa"],
                "status": ["Resolvido", "Aberto"],
                "tempo_resolucao_horas": [2, None],
                "sla_horas": [8, 72],
            }
        )
        data = normalize_tickets(frame)
        content = export_excel(data, build_report(data))
        workbook = load_workbook(BytesIO(content), read_only=True)
        self.assertEqual(
            workbook.sheetnames,
            ["Resumo", "Categorias", "Prioridades", "Status", "Dados tratados"],
        )


if __name__ == "__main__":
    unittest.main()
