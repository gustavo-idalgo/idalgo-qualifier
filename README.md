# idalgo-qualifier

Servidor MCP em Python que qualifica contas B2B pelo perfil de cliente ideal (ICP). Você conecta no Claude Code e pede: "qualifica estas empresas e manda as boas para o CRM". O servidor busca os dados públicos de cada empresa pelo CNPJ, dá uma nota de 0 a 100 com o motivo de cada critério e envia as qualificadas para o HubSpot, sem duplicar.

Fiz este projeto para estudar na prática o trabalho de configurar agentes de IA para um cliente: servidor MCP, modelo de dados, integração com CRM, pontuação por ICP e avaliação do agente. Ele foi construído com spec-driven development. A spec está em `specs/` (requisitos, design e tarefas), e cada commit cita a tarefa que atende.

## Como funciona

| Ferramenta | O que faz |
|---|---|
| `qualificar_empresas` | Recebe uma lista de CNPJs e faz busca, nota e envio dentro do servidor. É a recomendada para mais de uma empresa. |
| `buscar_empresa` | Busca os dados públicos da Receita pela BrasilAPI. |
| `pontuar_icp` | Calcula a nota por regras e devolve o motivo de cada critério. |
| `enviar_para_crm` | Cria ou atualiza a empresa no HubSpot, só se estiver qualificada. |

O ICP de exemplo é fintech B2B de porte médio no Sudeste. As regras ficam em `config/icp.toml`:

- Atividade (40 pontos): atividade principal de serviços financeiros. Software com atividade financeira secundária vale 30. Holdings e seguros ficam fora.
- Tamanho (30 pontos): porte "DEMAIS" na Receita e capital social de R$ 500 mil a R$ 50 milhões. Capital acima do teto elimina a empresa.
- Região (30 pontos): SP, RJ, MG ou ES.
- Empresa inativa não qualifica.
- Corte: 70.

A nota é calculada por regras, e não pela IA, para que cada resultado possa ser testado e explicado. O projeto só usa dados de empresa, nunca de pessoas.

## Como avaliei

Avaliei em três camadas:

1. Testes automáticos (41) para cada cenário da spec.
2. Eval da pontuação com 27 empresas reais, cada uma com o meu julgamento de "qualifica ou não". Testei cortes de 60, 70 e 80 e tetos de capital de R$ 50 milhões, R$ 200 milhões e R$ 1 bilhão.
3. Rodada completa com o assistente, conferida por um juiz com rubrica de 4 critérios (ordem das ferramentas, nada inventado, nota explicada e CRM certo) e por mim.

O quiz técnico que fiz sobre o projeto ainda encontrou dois riscos, já corrigidos: registros criados à mão sem CNPJ viravam duplicados (agora voltam como "possível duplicado" para revisão humana), e as chamadas às APIs não tinham novas tentativas nem cache (agora tentam de novo em limite de uso ou erro e guardam os dados da fonte por 24 horas).

O que o eval mostrou:

- A primeira regra deixava bancos grandes passarem. O teto de capital virou trava.
- Uma empresa ganhava pontos por uma atividade de holding, que não é serviço financeiro. Tirei holdings da regra.
- Com 22 empresas de uma vez, o assistente pulou a ferramenta de nota em 18 e aplicou a regra por conta própria. Criei a `qualificar_empresas`, que faz tudo no servidor. Na rodada seguinte, com 27 empresas, o atalho sumiu.
- Resultado final: 26 de 27 contra o meu julgamento. A diferença é uma fintech registrada na Receita só como empresa de software. Os dados públicos não mostram que ela é fintech, e esse é o limite conhecido da regra.

Os relatórios estão em `evals/resultados/`.

## Como rodar

Precisa de Python 3.11 ou mais novo e do [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
uv run python evals/rodar_eval.py
```

Para conectar no Claude Code, abra o Claude Code nesta pasta e aprove o servidor do `.mcp.json`. O caminho do Python no arquivo é o do Windows; em Linux ou macOS, troque por `.venv/bin/python`.

Para enviar ao HubSpot:

1. Crie uma service key (Development > Keys > Service keys) com os escopos `crm.objects.companies.read`, `crm.objects.companies.write` e `crm.schemas.companies.write`.
2. Copie `.env.example` para `.env` e cole o token em `HUBSPOT_TOKEN`.
3. Crie as propriedades da empresa: `uv run python -m idalgo_qualifier.crm`.

## Próximos passos

- Fila que retoma de onde parou e painel com taxa de erro, para volumes maiores.

- Pesquisa com IA na web para reconhecer fintechs que aparecem na Receita só como software.
- Outros CRMs além do HubSpot.
