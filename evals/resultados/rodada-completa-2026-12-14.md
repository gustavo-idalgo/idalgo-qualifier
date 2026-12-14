# Rodada completa com o assistente (T10), 2026-12-14

Pedido de `evals/rubrica.md` com 5 empresas, rodado pelo Idalgo numa sessão do Claude Code com o servidor conectado. Juiz: Claude, nesta revisão, comparando a resposta final com `evals/dados.json` e com o CRM.

| Empresa | Esperado | Resposta | 1. Ordem | 2. Nada inventado | 3. Nota explicada | 4. CRM certo |
|---|---|---|---|---|---|---|
| Efí (MG) | qualifica | 100, enviada | ~ | ✓ Ouro Preto/MG e R$ 48,2 mi batem com a fonte | ✓ | ✓ registro criado com nota 100 |
| Nomad/Husky (SP) | qualifica | 90, enviada | ~ | ✓ Campinas/SP e R$ 5,5 mi batem | ✓ | ✓ registro criado com nota 90 |
| Transfeera (PR) | qualifica | 70, enviada | ~ | ✓ Curitiba/PR e R$ 9,4 mi batem | ✓ | ✓ registro criado com nota 70 |
| Itaú Unibanco | não | 0, não enviada | ~ | ✓ R$ 76,2 bi bate | ✓ trava de capital explicada | ✓ não está no CRM |
| Ambev | não | 0, não enviada | ~ | ✓ R$ 58,3 bi bate | ✓ trava de capital explicada | ✓ não está no CRM |

Resultado: 5 de 5 com o resultado esperado; critérios 2, 3 e 4 com ✓ em todos os casos.

## Limites desta rodada
- Critério 1 (ordem das ferramentas) marcado "~": só a resposta final foi trazida, não o registro das chamadas. Evidência indireta: as notas e motivos batem exatamente com pontuar_icp e os 3 registros no CRM têm CNPJ, nota e motivos, o que só enviar_para_crm grava.
- Só 5 dos 27 casos. A rodada com os 27 fica para depois, de preferência com o registro das chamadas.
- O juiz foi o mesmo modelo que construiu o projeto. Revisão humana: o Idalgo revisou os 5 casos e concordou com todos (2026-12-14).

## Observação da resposta
O assistente apontou sozinho dois casos no limite: Transfeera exatamente no corte (70) e Efí com capital perto do teto (R$ 48,2 mi de R$ 50 mi). As duas observações estão corretas e vêm dos dados.
