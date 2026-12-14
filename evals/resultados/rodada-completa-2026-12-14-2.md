# Rodada completa com o assistente (T10), 2ª rodada, 2026-12-14

Pedido com os 22 casos restantes, na mesma sessão do Claude Code da 1ª rodada (o servidor dessa sessão ainda não tinha o registro de chamadas, por isso não há `chamadas.jsonl`). Juiz: Claude, lendo o transcript da sessão e comparando com `evals/dados.json` e com o CRM.

## Resultado
- Resultado final: 22 de 22 com o esperado ("não qualifica"). O CRM continua com só 3 empresas: nada indevido foi enviado.
- Kobana: nota 60, explicada corretamente (holding não conta; limite conhecido da regra).

## Rubrica
| Critério | Resultado |
|---|---|
| 1. Ordem das ferramentas | ✗ em 18 de 22. O próprio assistente relatou: buscou as 22, mas só chamou pontuar_icp em 4 (Kobana, Nubank, QI, Celcoin). Nas outras 18, deu nota 0 aplicando a regra do teto por conta própria. |
| 2. Nada inventado | ~ Os capitais citados batem com a fonte, mas as 18 notas não vieram da ferramenta (contraria R3: a nota é calculada por regras no servidor, não pela IA). Nubank e Celcoin foram pontuadas com a lista de atividades secundárias encurtada. |
| 3. Nota explicada | ✓ com a ressalva acima. |
| 4. CRM certo | ✓ nada enviado. |

O assistente foi transparente: disse o que não conferiu e ofereceu refazer.

## Achado
Com muitos casos de uma vez, o agente pegou um atalho: em vez de chamar a ferramenta de nota para cada empresa, aplicou a regra sozinho. O resultado deu certo desta vez, mas o processo falhou, e numa regra mais complexa o atalho erraria. É o tipo de falha que só aparece rodando o agente de ponta a ponta.

## Correção proposta (pendente de decisão do Idalgo)
Mudar o desenho das ferramentas para que o atalho não seja possível nem vantajoso: uma ferramenta `qualificar_empresas` que recebe a lista de CNPJs e faz busca, nota e (opcionalmente) envio no servidor, devolvendo uma linha por empresa. A IA continua orquestrando e explicando, mas a nota nunca sai dela. Depois, rodar os 27 de novo numa sessão nova, com o registro de chamadas.
