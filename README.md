# Relatório automático de chamados de suporte

Projeto de automação em Python que transforma uma exportação de chamados em indicadores operacionais e em um relatório Excel formatado, sem montar tabelas e gráficos manualmente.

**Demo:** https://math4ez.github.io/Portfolio-PRINCIPAL/relatorio-chamados/

![Demo do relatório automático de chamados](docs/screenshots/demo-desktop.png)

## O problema

Equipes de suporte exportam chamados de sistemas diferentes e gastam tempo repetindo o mesmo trabalho: limpar colunas, calcular volume, taxa de resolução, tempo médio e SLA, montar gráficos e escrever um resumo. Este projeto automatiza esse fluxo.

## O que ele faz

- Lê arquivos **CSV e Excel**;
- reconhece nomes comuns de colunas em português (com ou sem acento) e colunas em inglês do ServiceNow (`opened_at`, `resolved_at`, `category`, `priority`, `incident_state`, `made_sla`);
- aceita CSV separado por vírgula ou ponto e vírgula;
- valida as colunas obrigatórias e mostra erro claro quando algo falta;
- calcula total, resolvidos, taxa de resolução, tempo médio/mediano, SLA e reabertura;
- usa o resultado de SLA já registrado na origem (`dentro_sla`/`made_sla`) quando ele existe, em vez de derivar de uma meta em horas;
- agrupa chamados por categoria, prioridade e status;
- gera um resumo automático em português;
- exporta um **relatório Excel formatado** com resumo, gráficos e dados tratados;
- inclui uma demo web que processa CSV somente no navegador;
- aceita diretamente o CSV exportado pela Triagem inteligente de chamados;
- inclui uma base pública real de **24.918 incidentes anonimizados** (UCI, CC BY 4.0) para teste e demonstração.

## Base pública de exemplo (dados reais anonimizados)

A base de exemplo não é sintética. Ela vem do dataset público
[Incident management process enriched event log](https://archive.ics.uci.edu/dataset/498/incident+management+process+enriched+event+log)
(UCI Machine Learning Repository, dataset 498): o log de eventos anonimizado
de uma instância real do ServiceNow usada por uma empresa de TI, com
141.712 eventos de 24.918 incidentes abertos entre 29/02/2016 e 16/02/2017.

- **Licença:** Creative Commons Attribution 4.0 International (CC BY 4.0).
- **Citação:** Amaral, C., Fantinato, M., & Peres, S. (2018). *Incident
  management process enriched event log* [Dataset]. UCI Machine Learning
  Repository. https://doi.org/10.24432/C57S4H
- **Preparação reproduzível:** `dados/preparar_dados_publicos.py` baixa o ZIP
  oficial do UCI, reduz o log a uma linha por incidente (último evento de
  cada um), traduz os campos para o formato deste relatório e descarta todos
  os campos de identificação de pessoas. O resultado versionado é
  `dados/chamados_publicos.csv` (24.918 linhas, ~2,3 MB); o arquivo bruto de
  44 MB não é versionado.

### Definições dos indicadores nesta base

| Indicador | Definição aplicada |
|---|---|
| Total | incidentes distintos no log (uma linha por incidente) |
| Resolvidos | estado final `Fechado`/`Resolvido` no último evento |
| Tempo de resolução | `resolved_at - opened_at`, em horas corridas; 1.556 incidentes fechados sem `resolved_at` ficam fora da média/mediana (n = 23.362) |
| Dentro do SLA | campo `made_sla` do último evento, registrado pelo sistema de origem (`Sim` = SLA cumprido); denominador = resolvidos com o campo preenchido (24.918). Não é derivado de uma meta em horas |
| Reabertos | `reopen_count > 0` no último evento |
| Categoria/equipe | códigos anonimizados da origem (`Categoria 42`, `Grupo 70`); o significado real não é público |

### Resultado com a base pública

Calculado pelo próprio código do projeto (`relatorio.py`) sobre
`dados/chamados_publicos.csv`:

- **24.918** incidentes analisados (abertos entre 29/02/2016 e 16/02/2017);
- **24.918** fechados (**100,0%**) — o log público só contém incidentes já
  encerrados, então isso **não** é uma taxa operacional de resolução;
- tempo médio de resolução de **178,2 horas** e mediano de **22,1 horas**
  (n = 23.362; a média é puxada por incidentes muito longos);
- **63,4%** dentro do SLA (15.803 de 24.918, pelo `made_sla` da origem);
- **1,1%** reabertos (275 incidentes);
- categoria mais frequente: **Categoria 42** (código anonimizado), com
  3.558 incidentes; prioridade predominante: **3 - Moderada** (23.466).

Esses números descrevem somente essa base pública anonimizada. Eles não
representam o TRT1-RJ nem qualquer operação atual.

## Formato esperado

Colunas obrigatórias:

| Coluna | Exemplos aceitos |
|---|---|
| abertura | `abertura`, `data de abertura`, `criado em`, `opened_at` |
| categoria | `categoria`, `tipo`, `assunto`, `category` |
| prioridade | `prioridade`, `urgência`, `criticidade`, `priority` |
| status | `status`, `situação`, `estado`, `incident_state` |

Colunas opcionais:

| Coluna | Uso |
|---|---|
| `id` | identificação do chamado |
| `fechamento` | cálculo do tempo de resolução |
| `tempo_resolucao_horas` | tempo já calculado pelo sistema de origem |
| `sla_horas` | meta de SLA para comparação |
| `dentro_sla` | resultado de SLA já registrado na origem (`Sim`/`Não`, ex.: `made_sla` do ServiceNow); tem preferência sobre `sla_horas` |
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

Para regenerar a base pública a partir da fonte oficial do UCI:

```bash
python dados/preparar_dados_publicos.py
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
│   ├── chamados_publicos.csv      # 24.918 incidentes públicos (UCI, CC BY 4.0)
│   └── preparar_dados_publicos.py # download e preparação reproduzível da base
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
identificação, fechamento, SLA em horas, resultado de SLA registrado na
origem (`dentro_sla`), tempo de resolução, reabertura, equipe, confiança da
categoria, origem da triagem e descrição. Nomes comuns em português e colunas
em inglês do ServiceNow são normalizados por aliases, datas brasileiras e ISO
são interpretadas, números com vírgula decimal são convertidos e o tempo de
resolução é calculado quando há abertura e fechamento. A base de exemplo tem
24.918 incidentes públicos anonimizados do UCI (CC BY 4.0), reduzidos de
141.712 eventos a uma linha por incidente por
`dados/preparar_dados_publicos.py`, sem campos de identificação de pessoas.
Nenhum arquivo enviado é persistido pelo projeto.

### 2. Como foi resolvida a parte de autenticação?

Não há autenticação, porque a demo processa o arquivo no navegador e a versão
Streamlit foi pensada para execução local ou em ambiente controlado, sem contas
e sem armazenamento dos dados. Se fosse hospedada para uma equipe, precisaria
de SSO/OAuth2, permissões por perfil, auditoria de acesso e regras de retenção,
principalmente porque exportações de chamados podem conter dados internos.

### 3. Como foram integrados os serviços externos, se houver?

Não há integração direta com ITSM. A única fonte externa é o download
público do dataset do UCI feito, sob demanda, pelo script de preparação da
base de exemplo; a demo web busca o CSV já preparado no repositório do
projeto. A integração com a Triagem inteligente de chamados acontece por um
contrato CSV padronizado ou, entre as demos, por `sessionStorage` no
navegador. O relatório preserva categoria, prioridade, SLA, confiança, origem
e descrição recebidos da triagem. A saída é um arquivo Excel formatado, gerado
localmente com openpyxl. Nenhum dado do usuário é enviado a serviços externos.

### 4. Como foram tratados os erros?

O leitor aceita CSV com vírgula ou ponto e vírgula e codificações UTF-8 ou
Latin-1. Arquivo sem linhas, ausência de coluna obrigatória e ausência de data
de abertura válida geram mensagens claras. Datas e números inválidos são
convertidos para valores ausentes; tempos de resolução negativos são
descartados; textos vazios viram “Não informado”; valores de `dentro_sla`
fora de Sim/Não (e equivalentes) viram ausentes e saem do denominador do SLA.
Indicadores sem dados suficientes são mostrados como indisponíveis em vez de
receberem um valor inventado. Na interface, falhas de processamento são
exibidas ao usuário sem gerar um relatório parcial; na demo web, se a base
pública não carregar, a página avisa e mantém o envio manual de CSV.

### 5. Como foi estruturado o projeto e por quê?

`relatorio.py` concentra leitura, normalização, cálculo dos indicadores e
exportação para Excel. `app.py` é a interface Streamlit, `docs/index.html` é a
demo estática, `dados/preparar_dados_publicos.py` reproduz a base pública a
partir da fonte oficial e `tests/test_relatorio.py` cobre aliases (incluindo
colunas em inglês do ServiceNow), CSV da triagem, SLA registrado na origem,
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

- A demo web processa o CSV localmente no navegador; a base pública de exemplo é buscada no repositório do projeto.
- A versão Streamlit deve ser executada em ambiente controlado ao usar dados internos.
- O cálculo de SLA por meta (`sla_horas`) usa horas corridas, não horário comercial ou calendário de feriados. Quando a origem já registra o resultado (`dentro_sla`/`made_sla`), esse valor é usado como está, sem recalcular a regra da empresa de origem.
- A base pública só contém incidentes já fechados (taxa de resolução de 100% por construção do log) e categorias/equipes são códigos anonimizados sem significado público.
- Na base pública, 1.556 incidentes não têm `resolved_at` e ficam fora do tempo médio/mediano; a média (178,2 h) é muito maior que a mediana (22,1 h) por causa de incidentes excepcionalmente longos.
- Sistemas de chamados com nomes de colunas muito diferentes podem exigir novos aliases em `relatorio.py`.
- O projeto não se conecta diretamente a uma ferramenta de ITSM; ele trabalha com arquivos exportados.

## Autor

[Matheus Brasil](https://math4ez.github.io/Portfolio-PRINCIPAL/) — Analista de Suporte N2, com foco em IA, dados, automação e governança de TI.

## Licença

© 2026 Matheus Brasil. Todos os direitos reservados. Este código é disponibilizado apenas para visualização no portfólio; não é permitido copiar, usar, modificar ou redistribuir sem autorização prévia.
