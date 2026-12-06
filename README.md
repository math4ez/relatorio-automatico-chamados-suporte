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
- aceita diretamente o CSV exportado pela Triagem inteligente de chamados;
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
| `confianca_categoria` | confiança da classificação feita pela triagem por IA |
| `origem_triagem` | origem do registro, por exemplo `triagem-ia` |
| `descricao` | texto original do chamado |

Exemplo mínimo:

```csv
abertura;fechamento;categoria;prioridade;status;sla_horas
01/11/2026 08:00;01/11/2026 10:30;Rede;Alta;Resolvido;8
01/11/2026 09:15;;Acesso e contas;Média;Aberto;24
```

## Integração com a triagem por IA

Este projeto forma um fluxo leve com a
[Triagem inteligente de chamados de suporte](https://github.com/math4ez/triagem-ia-chamados-suporte).
A triagem classifica o texto do chamado e exporta um CSV padronizado com
categoria, prioridade, status inicial, meta de SLA, confiança e descrição.
Este relatório lê esse arquivo sem conversão manual e preserva os metadados
nos dados tratados.

Na demo do portfólio, o botão **Enviar para o relatório** da triagem transfere
o chamado no próprio navegador. Também é possível baixar o CSV em uma demo e
enviá-lo manualmente aqui. Os repositórios continuam separados; o contrato
CSV é a integração entre eles.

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

## Decisões de arquitetura

### 1. Como foi moldado o banco de dados?

Não há banco de dados relacional. O projeto trabalha com uma tabela de
chamados em CSV ou Excel, carregada em um `DataFrame` do pandas. As colunas
obrigatórias são abertura, categoria, prioridade e status. Também são aceitos
identificação, fechamento, SLA em horas, tempo de resolução, reabertura,
equipe, confiança da categoria, origem da triagem e descrição. Nomes comuns em
português são normalizados por aliases, datas brasileiras e ISO são
interpretadas, números com vírgula decimal são convertidos e o tempo de
resolução é calculado quando há abertura e fechamento. A base de exemplo tem
240 chamados sintéticos. Nenhum arquivo enviado é persistido pelo projeto.

### 2. Como foi resolvida a parte de autenticação?

Não há autenticação, porque a demo processa o arquivo no navegador e a versão
Streamlit foi pensada para execução local ou em ambiente controlado, sem contas
e sem armazenamento dos dados. Se fosse hospedada para uma equipe, precisaria
de SSO/OAuth2, permissões por perfil, auditoria de acesso e regras de retenção,
principalmente porque exportações de chamados podem conter dados internos.

### 3. Como foram integrados os serviços externos, se houver?

Não há integração direta com ITSM nem chamada a API externa. A integração com a
Triagem inteligente de chamados acontece por um contrato CSV padronizado ou,
entre as demos, por `sessionStorage` no navegador. O relatório preserva
categoria, prioridade, SLA, confiança, origem e descrição recebidos da
triagem. A saída é um arquivo Excel formatado, gerado localmente com openpyxl.

### 4. Como foram tratados os erros?

O leitor aceita CSV com vírgula ou ponto e vírgula e codificações UTF-8 ou
Latin-1. Arquivo sem linhas, ausência de coluna obrigatória e ausência de data
de abertura válida geram mensagens claras. Datas e números inválidos são
convertidos para valores ausentes; tempos de resolução negativos são
descartados; textos vazios viram “Não informado”. Indicadores sem dados
suficientes são mostrados como indisponíveis em vez de receberem um valor
inventado. Na interface, falhas de processamento são exibidas ao usuário sem
gerar um relatório parcial.

### 5. Como foi estruturado o projeto e por quê?

`relatorio.py` concentra leitura, normalização, cálculo dos indicadores e
exportação para Excel. `app.py` é a interface Streamlit, `docs/index.html` é a
demo estática e `tests/test_relatorio.py` cobre aliases, CSV da triagem,
erros de coluna e as abas do Excel. Separar o núcleo da interface permite
testar as regras de negócio sem navegador e reutilizar o mesmo processamento em
outra interface ou automação.

### 6. Como foi utilizada a IA dentro desse software?

Este projeto, isoladamente, **não usa IA**: não treina modelo, não chama LLM e
não faz inferência. Ele é a etapa de automação e análise de dados do fluxo. A
IA está na triagem anterior, que classifica categoria e prioridade e pode
enviar ao relatório a confiança e a origem dessa classificação. Aqui, os
indicadores e o resumo são calculados por regras determinísticas a partir dos
dados recebidos.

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
