# Relatório automático de chamados de suporte

Projeto de automação em Python que transforma uma exportação de chamados em indicadores operacionais e em um relatório Excel formatado, sem montar tabelas e gráficos manualmente.

**Demo:** https://math4ez.github.io/Portfolio-PRINCIPAL/relatorio-chamados/

![Demo do relatório automático de chamados](docs/screenshots/demo-desktop.png)

## O problema

Equipes de suporte exportam chamados de sistemas diferentes e gastam tempo repetindo o mesmo trabalho: limpar colunas, calcular volume, taxa de resolução, tempo médio e SLA, montar gráficos e escrever um resumo. Este projeto automatiza esse fluxo.

## O que ele faz

- Lê arquivos **CSV e Excel**;
- reconhece nomes comuns de colunas em português, com ou sem acento;
- aceita CSV separado por vírgula ou ponto e vírgula;
- valida as colunas obrigatórias e mostra erro claro quando algo falta;
- calcula total, resolvidos, taxa de resolução, tempo médio/mediano, SLA e reabertura;
- agrupa chamados por categoria, prioridade e status;
- gera um resumo automático em português;
- exporta um **relatório Excel formatado** com resumo, gráficos e dados tratados;
- inclui uma demo web que processa CSV somente no navegador;
- inclui 240 chamados sintéticos para teste, sem dados reais.

## Resultado com os dados de exemplo

Na base fictícia de novembro de 2026:

- **240** chamados analisados;
- **209** resolvidos (**87,1%**);
- tempo médio de resolução de **19,5 horas**;
- **86,6%** dos resolvidos com meta informada dentro do SLA;
- categoria mais frequente: **Acesso e contas**, com 65 chamados.

Esses números descrevem somente a base sintética do projeto. Eles não representam o TRT1-RJ nem qualquer operação real.

## Formato esperado

Colunas obrigatórias:

| Coluna | Exemplos aceitos |
|---|---|
| abertura | `abertura`, `data de abertura`, `criado em` |
| categoria | `categoria`, `tipo`, `assunto` |
| prioridade | `prioridade`, `urgência`, `criticidade` |
| status | `status`, `situação`, `estado` |

Colunas opcionais:

| Coluna | Uso |
|---|---|
| `id` | identificação do chamado |
| `fechamento` | cálculo do tempo de resolução |
| `tempo_resolucao_horas` | tempo já calculado pelo sistema de origem |
| `sla_horas` | meta de SLA para comparação |
| `reaberto` | cálculo da taxa de reabertura |
| `equipe` ou `responsavel` | contexto operacional |

Exemplo mínimo:

```csv
abertura;fechamento;categoria;prioridade;status;sla_horas
01/11/2026 08:00;01/11/2026 10:30;Rede;Alta;Resolvido;8
01/11/2026 09:15;;Acesso e contas;Média;Aberto;24
```

## Como executar

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

No Windows, ative o ambiente com `.venv\Scripts\activate`.

Para regenerar a base sintética:

```bash
python dados/gerar_exemplo.py
```

Para rodar os testes:

```bash
python -m unittest discover -s tests -v
```

## Estrutura

```text
.
├── app.py                         # interface Streamlit
├── relatorio.py                   # leitura, métricas e exportação Excel
├── dados/
│   ├── chamados_exemplo.csv       # 240 chamados sintéticos
│   └── gerar_exemplo.py           # gerador reproduzível da base
├── docs/
│   ├── index.html                 # demo estática no navegador
│   └── screenshots/
└── tests/
    └── test_relatorio.py
```

## Tecnologias

- Python
- pandas
- openpyxl
- Streamlit
- HTML, CSS e JavaScript na demo estática

## Privacidade e limitações

- A demo web processa o CSV localmente no navegador.
- A versão Streamlit deve ser executada em ambiente controlado ao usar dados internos.
- O cálculo de SLA usa horas corridas, não horário comercial ou calendário de feriados.
- Sistemas de chamados com nomes de colunas muito diferentes podem exigir novos aliases em `relatorio.py`.
- O projeto não se conecta diretamente a uma ferramenta de ITSM; ele trabalha com arquivos exportados.

## Autor

[Matheus Brasil](https://math4ez.github.io/Portfolio-PRINCIPAL/) — Analista de Suporte N2, com foco em IA, dados, automação e governança de TI.
