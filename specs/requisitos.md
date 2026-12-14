# Requisitos: idalgo-qualifier

Status: **aprovado em 2026-12-14**. Decidido: corte 70, calibrado pelo eval; link no portfólio só depois do eval.

## Para que serve

Um servidor MCP que ajuda um time comercial B2B a qualificar contas. Conectado a um assistente de IA (como o Claude Code), ele permite pedir: "qualifica estas empresas e manda as boas para o CRM". O servidor busca os dados públicos de cada empresa pelo CNPJ, dá uma nota de aderência ao ICP com o motivo de cada ponto e registra as contas qualificadas no CRM.

É um projeto de estudo: mostra na prática servidor MCP, modelo de dados, integração com CRM, pontuação por ICP e avaliação de agentes.

## Regras gerais

- R1. Só dados de empresa, que são públicos. Nenhum dado pessoal (nome, e-mail ou telefone de pessoas) é buscado ou guardado.
- R2. Nada inventado: todo dado na resposta vem de uma ferramenta. Se a fonte não tem o dado, a resposta diz que não tem.
- R3. A nota é calculada por regras, não pela IA, para que cada resultado possa ser testado e explicado.
- R4. Chaves de acesso (como o token do CRM) ficam fora do repositório.
- R7. Resiliência (adicionado em 2026-12-14, depois do quiz): quando uma API responde com limite de uso (429), erro de servidor (5xx) ou demora, o projeto tenta de novo algumas vezes, esperando mais a cada vez. Dados da fonte já buscados ficam guardados por um tempo, para não consultar o mesmo CNPJ de novo.

## ICP de exemplo

Empresas de serviços financeiros e fintechs B2B, de porte médio, no Sudeste, ativas na Receita. Os critérios e os pesos ficam num arquivo de configuração, para que outro ICP possa ser usado sem mudar código.

## Corte da nota

- R5. A v1 começa com corte 70: nota igual ou acima de 70 é "qualificada". O corte fica no arquivo de configuração.
- R6. O corte é calibrado pelo eval (A2): testar 60, 70 e 80 e ficar com o que mais acerta o resultado esperado. A escolha e o motivo ficam registrados.

## Ferramentas

### F1. buscar_empresa
Recebe um CNPJ e devolve os dados públicos da empresa: razão social, atividade principal (CNAE), porte, capital social, cidade, estado, data de abertura e situação cadastral.

```gherkin
Cenário: CNPJ válido de empresa existente
  Dado um CNPJ válido de uma empresa ativa
  Quando o assistente chama buscar_empresa
  Então recebe razão social, CNAE, porte, capital social, cidade, estado, data de abertura e situação

Cenário: CNPJ com formato inválido
  Dado um CNPJ com dígitos a menos ou dígito verificador errado
  Quando o assistente chama buscar_empresa
  Então recebe um erro dizendo que o CNPJ é inválido, sem consultar a fonte

Cenário: CNPJ não encontrado ou fonte fora do ar
  Dado um CNPJ que a fonte não encontra, ou a fonte não responde
  Quando o assistente chama buscar_empresa
  Então recebe um erro claro que diferencia "não encontrado" de "fonte indisponível"
```

### F2. pontuar_icp
Recebe os dados de uma empresa (vindos de F1) e devolve uma nota de 0 a 100, a classificação (qualificada ou não) e o motivo de cada ponto somado ou não somado.

```gherkin
Cenário: empresa dentro do ICP
  Dado uma empresa ativa, de atividade financeira, porte médio, em SP
  Quando o assistente chama pontuar_icp
  Então recebe uma nota igual ou acima do corte, a classificação "qualificada" e um motivo por critério

Cenário: empresa fora do ICP
  Dado uma empresa de outra atividade e fora do Sudeste
  Quando o assistente chama pontuar_icp
  Então recebe uma nota abaixo do corte, a classificação "não qualificada" e os critérios que não bateram

Cenário: empresa inativa
  Dado uma empresa com situação cadastral diferente de ativa
  Quando o assistente chama pontuar_icp
  Então recebe "não qualificada", com o motivo "empresa não está ativa", independentemente dos outros critérios

Cenário: dado faltando
  Dado uma empresa sem algum campo usado nos critérios
  Quando o assistente chama pontuar_icp
  Então o critério desse campo soma zero e o motivo diz que o dado não estava disponível
```

### F3. enviar_para_crm
Cria ou atualiza a empresa no CRM (conta de teste do HubSpot), com a nota e os motivos.

```gherkin
Cenário: empresa qualificada nova
  Dado uma empresa classificada como qualificada que ainda não está no CRM
  Quando o assistente chama enviar_para_crm
  Então a empresa é criada no CRM com CNPJ, nota e motivos, e a ferramenta devolve o link do registro

Cenário: empresa que já está no CRM
  Dado uma empresa qualificada cujo CNPJ já existe no CRM
  Quando o assistente chama enviar_para_crm
  Então o registro existente é atualizado, sem criar duplicado

Cenário: empresa não qualificada
  Dado uma empresa classificada como não qualificada
  Quando o assistente chama enviar_para_crm
  Então nada é enviado e a ferramenta explica o motivo

Cenário: possível duplicado criado à mão (adicionado em 2026-12-14)
  Dado uma empresa qualificada cujo CNPJ não está no CRM
  E um registro sem CNPJ com o mesmo nome já existe no CRM
  Quando o assistente chama enviar_para_crm
  Então nada é criado nem alterado
  E a ferramenta devolve "possível duplicado" com o link do registro existente, para revisão humana

Cenário: CRM sem acesso
  Dado que o token do CRM está ausente ou inválido
  Quando o assistente chama enviar_para_crm
  Então recebe um erro claro, sem expor o token
```

### F4. qualificar_empresas (adicionada em 2026-12-14, depois do eval)
Recebe uma lista de CNPJs e, para cada um, faz no servidor a busca (F1), a nota (F2) e, se pedido, o envio das qualificadas (F3). Devolve uma linha por empresa. Motivo: na 2ª rodada do eval, com 22 empresas, o assistente pulou a ferramenta de nota em 18 e aplicou a regra sozinho, o que contraria R3.

```gherkin
Cenário: lista de empresas sem envio
  Dado uma lista de CNPJs
  Quando o assistente chama qualificar_empresas sem pedir envio
  Então recebe, para cada CNPJ, razão social, nota, qualificada ou não e os motivos, e nada vai para o CRM

Cenário: lista com envio
  Dado uma lista de CNPJs
  Quando o assistente chama qualificar_empresas pedindo envio
  Então só as qualificadas vão para o CRM, e a linha de cada uma traz a ação e o link

Cenário: erro em uma empresa
  Dado uma lista com um CNPJ inválido ou não encontrado
  Quando o assistente chama qualificar_empresas
  Então a linha desse CNPJ traz o erro e as outras empresas são processadas normalmente
```

## Avaliação (evals)

- A1. Testes automáticos de F2: cada cenário acima vira um teste com resposta exata.
- A2. Eval do agente: cerca de 20 CNPJs reais, cada um com o resultado esperado (qualifica ou não, e por quê). O pedido completo é rodado no assistente e comparado.
- A3. Juiz com rubrica: um modelo confere a resposta final em quatro critérios: chamou as ferramentas na ordem certa; não inventou dado; explicou a nota com os motivos; só enviou ao CRM o que qualificou. Uma amostra é revisada à mão.

```gherkin
Cenário: rodada completa do eval
  Dado os 20 casos do eval
  Quando o pedido completo é rodado no assistente
  Então o relatório mostra, por caso, o resultado esperado, o obtido e a nota da rubrica, e o total de acertos
```

## Fora da v1

- Busca de contatos (pessoas) e enriquecimento de e-mail ou telefone (contraria R1).
- Pesquisa de sinais de compra com IA na web.
- Outros CRMs além do HubSpot.
- Interface própria: o uso é só pelo assistente.

## Perguntas em aberto

- Quais CNAEs contam como "serviços financeiros e fintechs B2B"? (levantar no design)
