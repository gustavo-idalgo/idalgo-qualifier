# Design: idalgo-qualifier

Status: **aprovado em 2026-12-14**; pendentes só os itens "a confirmar", que se resolvem na construção. Atende `requisitos.md`.

## 1. Tecnologia

- Python 3.11 ou mais novo (exigência do SDK de MCP).
- SDK oficial de MCP para Python, pacote `mcp` (instalação: `uv add "mcp[cli]"`). Confirmado na T1 (mcp 2.3.0): a classe é `MCPServer` (`from mcp.server import MCPServer`), com o decorador `@mcp.tool()`. `FastMCP` era o nome na versão 1.
- `uv` para ambiente e dependências; `httpx` para chamadas HTTP; `pytest` para testes.
- Transporte: stdio (o assistente roda o servidor na própria máquina). Confirmado na T2: `mcp.run()` usa stdio por padrão; a conexão com o Claude Code fica em `.mcp.json` na raiz, apontando para `.venv/Scripts/python.exe -m idalgo_qualifier.server` (caminho do Windows).

## 2. Estrutura

```
idalgo-qualifier/
  specs/                requisitos, design, tarefas
  src/idalgo_qualifier/
    server.py           cria o servidor MCP e registra as 3 ferramentas
    receita.py          busca na fonte pública (F1)
    icp.py              pontuação por regras (F2)
    crm.py              integração com o CRM (F3)
    modelo.py           modelo de dados (Empresa, Criterio, Resultado)
  config/icp.toml       critérios, pesos e corte
  tests/                testes de F1, F2 e F3
  evals/
    casos.toml          ~20 CNPJs com o resultado esperado
    rubrica.md          os 4 critérios do juiz
    rodar_eval.py       roda os casos e gera o relatório
  .env.example          nome das variáveis, sem valores
```

## 3. Modelo de dados (a "ontologia" do projeto)

- **Empresa**: cnpj, razao_social, cnae_principal (código e descrição), cnaes_secundarios (lista), porte, capital_social, municipio, uf, data_abertura, situacao.
- **Criterio**: nome, pontos possíveis, regra.
- **ResultadoCriterio**: criterio, pontos obtidos, motivo (texto).
- **Resultado**: cnpj, nota (0 a 100), qualificada (sim ou não), lista de ResultadoCriterio, corte usado.

Campos ausentes na fonte ficam vazios e nunca são preenchidos com chute (R2).

## 4. F1. buscar_empresa

- Fonte: BrasilAPI, `GET https://brasilapi.com.br/api/cnpj/v1/{cnpj}` (só dígitos). Conferido com uma resposta real em 2026-12-14.
- Mapeamento dos campos da resposta:

| Empresa | Campo da fonte | Exemplo real |
|---|---|---|
| razao_social | `razao_social` | "BANCO DO BRASIL SA" |
| cnae_principal | `cnae_fiscal` + `cnae_fiscal_descricao` | 6422100, "Bancos múltiplos, com carteira comercial" |
| cnaes_secundarios | `cnaes_secundarios` (lista de `codigo`, `descricao`) | 6499999 |
| porte | `porte` / `codigo_porte` | "DEMAIS" / 5 |
| capital_social | `capital_social` | 120000000000 |
| municipio, uf | `municipio`, `uf` | "BRASILIA", "DF" |
| data_abertura | `data_inicio_atividade` | "1966-08-01" |
| situacao | `descricao_situacao_cadastral` | "ATIVA" |

- Antes de consultar, valida o CNPJ (14 dígitos e dígitos verificadores).
- Erros: CNPJ inválido (sem consulta); não encontrado (resposta 404); fonte indisponível (erro de rede, tempo esgotado ou 5xx). Confirmado na T4: CNPJ não encontrado volta 404 com `type: "not_found"`. Limite de uso da BrasilAPI: ainda não documentado aqui. Respostas gravadas em `tests/respostas/` guardam só os campos do modelo, sem sócios, e-mail ou telefone (R1).

## 5. F2. pontuar_icp

### Ponto de atenção: a Receita não tem "porte médio"
O campo de porte da Receita só traz micro empresa, empresa de pequeno porte ou "DEMAIS". Não existe "médio". Proposta: o critério de tamanho vira **porte "DEMAIS" com capital social numa faixa** configurável. **Decisão do Idalgo.**

### Critérios propostos (em `config/icp.toml`)

| Critério | Pontos | Regra |
|---|---|---|
| Situação | trava | Se não estiver "ATIVA": nota 0 e "não qualificada" (requisito) |
| Atividade | 40 | CNAE principal nas divisões 64 ou 66 (serviços financeiros e auxiliares): 40. CNAE principal de software ou dados (62 ou 63) com algum CNAE secundário nas divisões 64 ou 66: 30 (muitas fintechs se registram como empresa de software). Outros: 0 |
| Tamanho | 30 | Porte "DEMAIS" e capital social dentro da faixa: 30. Abaixo da faixa: 0. **Acima da faixa: trava, não qualifica** ("grande demais para o ICP"), decidido em 2026-12-14 depois de ver Itaú e Bradesco qualificando. Outros portes: 0 |
| Região | 30 | UF em SP, RJ, MG ou ES: 30. Outras: 0 |

Corte: 70 (R5), calibrado pelo eval (R6). Com esses pesos, para chegar a 70 a empresa precisa da atividade (40) e de região ou tamanho completos.

### CNAEs de referência (conferidos na API de dados do IBGE em 2026-12-14)
- Divisão 64: Atividades de serviços financeiros. Seção K: atividades financeiras, de seguros e serviços relacionados.
- 6499-9/99: Outras atividades de serviços financeiros não especificadas anteriormente.
- 6619-3/99: Outras atividades auxiliares dos serviços financeiros não especificadas anteriormente.
- 6613-4/00: Administração de cartões de crédito.
- 6436-1/00: Sociedades de crédito, financiamento e investimento (financeiras).
- 6201-5/01: Desenvolvimento de programas de computador sob encomenda.
- 6311-9/00: Tratamento de dados, provedores de serviços de aplicação e hospedagem na internet.
- A divisão 65 (seguros e previdência) fica fora do ICP. **Decisão do Idalgo.**

Cada critério devolve o motivo em texto. Exemplo: "+40: atividade principal 6499-9/99, serviços financeiros".

## 6. F3. enviar_para_crm

- CRM: HubSpot, conta gratuita. Conferido na documentação em 2026-12-14: apps privados legados não podem mais ser criados (desde 26/10/2026); o caminho atual é uma **service key** (Development > Keys > Service keys), enviada no cabeçalho `Authorization: Bearer <token>`.
- Escopos: `crm.objects.companies.read`, `crm.objects.companies.write` e `crm.schemas.companies.write` (para criar as propriedades).
- A documentação atual usa rotas com versão (ex.: `/crm/objects/2026-09/companies`). Confirmado na T6 e T7: as rotas `/crm/v3/...` funcionam com a service key (busca, criação, atualização e propriedades). O link do registro usa o `portalId` de `/account-info/v3/details`. As propriedades são criadas com `python -m idalgo_qualifier.crm`, que pode rodar mais de uma vez.
- Propriedade própria `cnpj` na empresa, criada uma vez com `POST /crm/v3/properties/companies` e `hasUniqueValue: true`, para servir de chave contra duplicados. Mais duas propriedades: `icp_nota` (número) e `icp_motivos` (texto).
- Fluxo: se não estiver qualificada, não envia (requisito). Se estiver: procura pelo `cnpj`; se achar, atualiza com `PATCH /crm/v3/objects/companies/{id}`; se não, cria com `POST /crm/v3/objects/companies` (`name` = razão social). Devolve o link do registro.
- Token em variável de ambiente (`HUBSPOT_TOKEN`), lido de um `.env` fora do Git (R4). Mensagens de erro nunca mostram o token.

## 6a. Duplicados e resiliência (2026-12-14, achados do quiz)

- Antes de criar, além da busca por CNPJ, o envio procura empresa sem CNPJ com o mesmo nome (`name` igual à razão social). Se achar, não cria nem altera: devolve `acao: "possivel_duplicado"` com o link do registro existente. Juntar registros fica com uma pessoa, porque um registro feito à mão pode ter dados que o time digitou.
- Novas tentativas: até 3 tentativas para 429, 5xx e erro de rede, com espera de 1, 2 e 4 segundos (ou o `Retry-After` da resposta, quando vier). Vale para BrasilAPI e HubSpot.
- Cache: respostas da BrasilAPI ficam em memória por 24 horas dentro do servidor. O `portalId` do HubSpot é buscado uma vez por cliente.
- Fora desta versão: fila que retoma de onde parou e painel de monitoramento.

## 6b. F4. qualificar_empresas

- Entrada: `cnpjs` (lista) e `enviar` (padrão: falso).
- Para cada CNPJ, chama as mesmas funções de F1, F2 e F3 dentro do servidor e registra cada passo em `evals/chamadas.jsonl`.
- Saída: uma lista com `cnpj`, `razao_social`, `nota`, `qualificada`, `motivos` e, quando houver, `crm` (ação e link) ou `erro` (tipo e mensagem).
- As instruções do servidor dizem para usar F4 quando houver mais de uma empresa. F1, F2 e F3 continuam para uso caso a caso.

## 7. Testes e evals

- `tests/`: um teste por cenário Gherkin de F1, F2 e F3. F1 e F3 usam respostas gravadas da fonte e do CRM, sem rede.
- `evals/casos.toml`: cerca de 20 CNPJs reais, cada um com "qualifica ou não" e o motivo esperado, escolhidos por ele (mistura de fintechs, bancos, empresas de outros setores e inativas).
- `evals/rodar_eval.py`: roda os casos pela pontuação e testa os cortes 60, 70 e 80 (R6). A rodada completa pelo assistente, com o juiz e a rubrica, é feita no Claude e registrada em `evals/resultados/`.

## 8. Decisões do Idalgo (2026-12-14)

1. Tamanho = porte "DEMAIS" + faixa de capital social: aceito. Faixa inicial: R$ 500 mil a R$ 50 milhões, calibrada pelo eval como o corte. Motivo: "DEMAIS" já indica faturamento acima de R$ 4,8 milhões/ano (LC 123/2006, art. 3º, II); o piso tira estruturas mínimas e o teto tira bancos e grandes instituições. Atualização de 2026-12-14: os 15 pontos para quem ficava fora da faixa deixavam bancos grandes passarem; o teto virou trava e o piso vale 0. O eval testa tetos de R$ 50 milhões, R$ 200 milhões e R$ 1 bilhão.
2. Regra de software com CNAE financeiro secundário (30 pontos): aceita. Seguros (divisão 65) fora.
3. Pesos 40, 30 e 30: aceitos.
