# Tarefas: idalgo-qualifier

Status: **aprovado em 2026-12-14**. Design aprovado em 2026-12-14.

Cada tarefa vira um commit (ou PR) e cita o que atende. Uma tarefa só começa quando a anterior estiver pronta. "Pronto" = os cenários Gherkin citados passam.

## Etapa 1: base

- [x] **T1. Esqueleto do projeto.** Ambiente com `uv`, pacote `mcp[cli]`, `httpx` e `pytest`; estrutura de pastas do design 2; `.gitignore` com `.env`; `.env.example`; README curto. Confirmar qual classe o SDK instalado usa (`MCPServer` ou `FastMCP`). Atende: design 1 e 2, R4.
- [x] **T2. Servidor mínimo conectado ao Claude Code.** Uma ferramenta de teste (`ping`) rodando por stdio, conectada com `claude mcp add` e chamada pelo assistente. Confirmar os comandos exatos. Atende: design 1. Feito: a conexão fica em `.mcp.json` (escopo do projeto), porque o comando `claude` não está no terminal; testado por stdio com um cliente MCP. Falta o Idalgo aprovar o servidor ao abrir o Claude Code nesta pasta.

## Etapa 2: as três ferramentas

- [x] **T3. Modelo de dados.** Empresa, Criterio, ResultadoCriterio e Resultado. Atende: design 3, R2.
- [x] **T4. buscar_empresa.** Validação de CNPJ, chamada à BrasilAPI, mapeamento dos campos e os três tipos de erro, com testes usando respostas gravadas. Confirmar códigos de erro da fonte. Atende: F1 (3 cenários), design 4.
- [x] **T5. pontuar_icp.** Leitura de `config/icp.toml` (critérios, pesos, faixa de capital e corte 70) e cálculo da nota com motivo por critério. Atende: F2 (4 cenários), R3, R5, design 5.
- [x] **T6. Conta de teste e token do HubSpot.** O Idalgo cria a conta gratuita e a service key com os 3 escopos, e cola o token no `.env` (passo dele, fora do código); o projeto cria as propriedades `cnpj`, `icp_nota` e `icp_motivos`. Atende: design 6, R4.
- [x] **T7. enviar_para_crm.** Não envia não qualificadas; busca por CNPJ; cria ou atualiza; devolve o link; erro de acesso sem expor o token. Testes com respostas gravadas. Atende: F3 (4 cenários), design 6.

## Etapa 3: avaliação

- [x] **T8. Casos do eval.** O Idalgo escolhe cerca de 20 CNPJs reais (fintechs, bancos, outros setores, inativas) e diz para cada um se qualifica e por quê. Atende: A2.
- [x] **T9. Eval da pontuação e calibração.** `rodar_eval.py` compara o esperado com o obtido e testa cortes 60, 70 e 80 e a faixa de capital. Registrar a escolha e o motivo. Atende: A1, A2, R6. Feito: 27 casos; corte 70 e teto R$ 50 mi mantidos, com 26/27 depois de tirar holdings (a Kobana é o limite conhecido da regra); leitura e cuidados em `evals/resultados/pontuacao-2026-12-14.md`.
- [x] **T10. Rodada completa com juiz.** Três rodadas em 2026-12-14. A 2ª mostrou o assistente pulando a nota em 18 de 22; a correção foi a F4 (qualificar_empresas). Na 3ª, com 27 casos: rubrica 4/4 em todos, 26/27 contra o esperado (Kobana é o limite conhecido). Resultados em `evals/resultados/`. Atende: A3 e o cenário "rodada completa do eval".

## Etapa 4: publicação

- [x] **T11. Repositório público.** Revisar que não há token, dado pessoal nem nome de empresa onde trabalhou; README com como rodar e o resultado do eval; publicar no GitHub dele. Libera a tarefa T31 do portfólio. Publicado em 2026-12-14: https://github.com/gustavo-idalgo/idalgo-qualifier

## Depois da v1
- Pesquisa de sinais de compra com IA na web, inclusive para reconhecer fintechs registradas só como software (limite visto no eval).
- Outros CRMs.
