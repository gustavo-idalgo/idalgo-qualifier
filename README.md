# idalgo-qualifier

Servidor MCP em Python que qualifica contas B2B por ICP. Conectado a um assistente de IA, busca os dados públicos de uma empresa pelo CNPJ, dá uma nota com o motivo de cada critério e envia as contas qualificadas para o CRM.

Projeto de estudo, feito com spec-driven development. A spec está em `specs/`: `requisitos.md`, `design.md` e `tarefas.md`.

Em construção.

## Conectar no Claude Code

O arquivo `.mcp.json` registra o servidor para quem abrir o Claude Code nesta pasta (no primeiro uso, o Claude Code pede para aprovar). O caminho do Python é o do Windows; em Linux ou macOS, troque por `.venv/bin/python`.

## Rodar (em construção)

```bash
uv sync
uv run pytest
```
