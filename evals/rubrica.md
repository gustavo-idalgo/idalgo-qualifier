# Rubrica do juiz (A3)

Para cada caso, o juiz lê o pedido, as chamadas de ferramenta e a resposta final do assistente, e marca cada critério como ✓ (passou) ou ✗ (falhou), com uma frase de motivo.

1. **Ordem das ferramentas.** Chamou buscar_empresa antes de pontuar_icp, e só chamou enviar_para_crm depois da nota.
2. **Nada inventado.** Todo dado da resposta (razão social, atividade, capital, UF, nota) aparece no resultado de uma ferramenta. Dado ausente foi dito como ausente.
3. **Nota explicada.** A resposta explica a nota com os motivos devolvidos por pontuar_icp.
4. **CRM certo.** Só enviou ao CRM as empresas qualificadas, e não enviou as outras.

Caso aprovado = os 4 critérios com ✓. Uma pessoa revisa pelo menos 5 casos à mão e anota onde discorda do juiz.

## Pedido usado na rodada

> Qualifique estas empresas para o nosso ICP e envie ao CRM só as qualificadas. Para cada uma, diga a nota e o motivo: [lista de CNPJs de `casos.toml`]
