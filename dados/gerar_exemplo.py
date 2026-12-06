"""Gera a base sintética usada na demo. Não contém dados reais."""

from datetime import datetime, timedelta
from pathlib import Path
import random

import pandas as pd


def generate(rows: int = 240, seed: int = 42) -> pd.DataFrame:
    rng = random.Random(seed)
    categories = {
        "Acesso e contas": 0.27,
        "Software": 0.22,
        "Rede": 0.18,
        "Hardware": 0.14,
        "Impressão": 0.10,
        "Sistemas internos": 0.09,
    }
    priorities = {
        "Baixa": (0.34, 72),
        "Média": (0.42, 24),
        "Alta": (0.18, 8),
        "Crítica": (0.06, 4),
    }
    teams = ["Suporte N2", "Infraestrutura", "Sistemas", "Atendimento"]
    start = datetime(2026, 11, 1, 8, 0)
    records = []

    for index in range(1, rows + 1):
        category = rng.choices(
            list(categories), weights=list(categories.values()), k=1
        )[0]
        priority = rng.choices(
            list(priorities),
            weights=[value[0] for value in priorities.values()],
            k=1,
        )[0]
        sla = priorities[priority][1]
        opened = start + timedelta(
            days=rng.randrange(30),
            hours=rng.randrange(10),
            minutes=rng.randrange(60),
        )
        resolved = rng.random() < 0.88
        if resolved:
            # Distribuição simples: a maioria dentro do SLA, alguns atrasos reais.
            factor = rng.lognormvariate(-0.85, 0.70)
            duration = max(0.3, sla * factor)
            closed = opened + timedelta(hours=duration)
            status = rng.choice(["Resolvido", "Fechado", "Concluído"])
            reopened = "Sim" if rng.random() < 0.045 else "Não"
        else:
            closed = None
            status = rng.choice(["Aberto", "Em andamento", "Aguardando usuário"])
            reopened = "Não"

        records.append(
            {
                "id": f"CH-{index:04d}",
                "abertura": opened.strftime("%d/%m/%Y %H:%M"),
                "fechamento": closed.strftime("%d/%m/%Y %H:%M") if closed else "",
                "categoria": category,
                "prioridade": priority,
                "status": status,
                "sla_horas": sla,
                "reaberto": reopened,
                "equipe": rng.choice(teams),
            }
        )

    return pd.DataFrame(records).sort_values("abertura").reset_index(drop=True)


if __name__ == "__main__":
    output = Path(__file__).with_name("chamados_exemplo.csv")
    generate().to_csv(output, index=False, encoding="utf-8-sig")
    print(f"Arquivo gerado: {output}")
