---
name: twenty-deals
description: Consulte e analise leads e negócios do Twenty CRM da Zoppy, incluindo os pipelines No Touch, Medium Touch e Sales, funil em cascata, reuniões, vendas, perdas, qualificação e atribuição de tráfego pago.
---

# Twenty Deals

Use a API do workspace da Zoppy ou um conector Twenty autorizado. Refaça a consulta para o período pedido. Para consultar campos, filtros e credenciais, use [Mapa e consultas do CRM](references/crm-zoppy.md). Para captação, contagem de envios ou integração de formulários, use [Envios de formulário](references/formularios.md).

| Pedido | Como consultar |
|---|---|
| Negócios abertos, em Yes to Zoppy, fechando no período ou com uma pessoa | Filtre `opportunities` por `SALES`, etapa atual, `closeDate` ou `ownerId`, conforme a pergunta. Para fotografia de abertos, conte os negócios com etapa aberta confirmada. Mostre separadamente os registros sem etapa. |
| Negócios ganhos e valor | Para vendas realizadas, filtre a data de entrada em `CLOSED_WON`. Mostre quantidade, valor por moeda e número de ganhos com valor ausente. |
| Motivos de perda | Para leads, agrupe `lostReason`. Para Sales, agrupe `closedLostReason` e use `lossReasonDetails` para contextualizar. Conte registros distintos e avise que motivos múltiplos podem somar mais que o total perdido. |
| Qualificação por segmento ou faixa de faturamento | Use `aqRetailSegment` e `aqMonthlyRevenue` em Leads. Cruze com as datas de MQL e SQL do Medium Touch. Para RA ou venda dessa mesma população, confirme `leadId` em Sales. Separe campos sem resposta. |
| Funil, campanha e criativo | Agrupe por canal e `utmCampaign`. Para anúncio Meta, prefira `utmTerm` se for ID validado ou o código do criativo em `utmTarget`. Preserve o grupo sem atribuição na auditoria. |

Na listagem, mostre apenas os campos pedidos, como nome, etapa, responsável, valor, datas e link confirmado do registro. No resumo, informe eixo de tempo, filtros, cobertura, quantidade e subtotal por etapa, canal ou campanha conforme o pedido.

## Escolha a data que responde à pergunta

- **Cascata por criação**, padrão do painel. Em Leads, selecione `createdAt` dos leads. Em Negócios, selecione `createdAt` dos negócios. Para cada etapa, conte registros do recorte com data de entrada até o fechamento escolhido. Use Brasília e intervalo com início incluso e fim exclusivo. Sem período explícito, use o recorte já em discussão ou o último período fechado adequado e informe a escolha.
- **Conversão da mesma coorte de leads.** Se a pergunta for quantos leads do período chegaram a RA ou venda, consulte os negócios vinculados por `opportunity.leadId` e atribua o resultado à coorte desses leads. Restrinja as etapas ao fechamento escolhido. Ao calcular proporções de leads, conte cada `leadId` uma vez por etapa. Informe quantos negócios ficaram sem vínculo.
- **Movimentação.** Para saber quantas reuniões foram agendadas ou realizadas no período, filtre pela data de entrada na etapa de Sales. Para vendas realizadas no período, use a entrada em `CLOSED_WON`. Use `closeDate` quando a pergunta for sobre a data de fechamento registrada no CRM e esclareça o campo usado. Para o pipeline atual, agrupe pela etapa atual.

## Cascata da Zoppy

| Métrica | Objeto e pipeline | Evidência |
|---|---|---|
| Lead | Leads · `MEDIUM_TOUCH` ou `NO_TOUCH` | Um registro por `lead.id`. No Touch inclui os leads desqualificados que compõem o volume captado. Some os dois pipelines e deduplique o ID. |
| MQL | Leads · `MEDIUM_TOUCH` | `mediumTouchPipelineMqlEntrada` |
| SQL | Leads · `MEDIUM_TOUCH` | `mediumTouchPipelineSqlEntrada` |
| Reunião agendada (RA) | Negócios · `SALES` | `salesPipelineReuniaoAgendadaEntrada` |
| Reunião realizada (RR) | Negócios · `SALES` | `salesPipelineReuniaoRealizadaEntrada` |
| Venda | Negócios · `SALES` | `salesPipelineClosedWonEntrada` |
| Valor de vendas | Negócios · `SALES` | `amount.amountMicros / 1_000_000` por moeda, somando negócios ganhos com valor informado. |

- Para RA, use exclusivamente a data do negócio de Sales. A etapa de RA em Leads pode existir para o repasse comercial e fica fora dessa métrica. Deduplique por `opportunity.id` ao contar negócios.
- Campos de entrada vazios ficam fora da etapa confirmada. Se a etapa atual ou um avanço posterior sugerir uma passagem sem data, informe a irregularidade sem preencher etapas por inferência. Lost é uma saída lateral. Negócios perdidos preservam as etapas que já atingiram quando as datas estão preenchidas.
- Nos recortes após a migração, separe registros novos dos importados pelo `hubspotId`. O `createdAt` do Twenty pode refletir a importação. Configure o primeiro dia de cobertura comprovada. Para histórico, use uma data original verificada ou a fonte histórica identificada. Mostre a cobertura quando o período atravessar a transição.
- Para tráfego pago, use `origin = PAID_TRAFFIC`, valide canal e atribua por `utmCampaign` em texto, cruzado com as campanhas no escopo. Exclua ChatIA, WPP/WhatsApp, testes e campanhas fora do recorte de aquisição. Confira estes critérios separadamente em Leads e Negócios. Preserve os registros com atribuição incompleta na seção **Irregularidades**.
- Mostre volume, conversão e, quando houver mídia do mesmo recorte, investimento e custo por etapa. Para denominador zero, mostre `—`. Se a cascata usa a criação de cada objeto, as taxas entre eles são razões agregadas. Apresente uma conversão individual de SQL para RA apenas quando houver coorte vinculada. Indique o impacto de janelas recentes e do atraso até o agendamento quando comparar semanas.
- Valide o fim da paginação, os IDs distintos, a soma das campanhas e a cobertura das datas antes de interpretar os números. Para diagnósticos de perdas, consulte os motivos no objeto onde a perda ocorreu.

Para alimentar as skills do Mentalista, rode [`collect-funnel.ps1`](scripts/collect-funnel.ps1) com o intervalo e o escopo validados. Ele cria os TSVs da cascata e registra a cobertura em `crm-fonte.json`. A referência do CRM descreve a execução e os formatos.

## Envios de formulário

O indicador atual é **leads registrados no Twenty**. O volume bruto, os reenvios e os horários de envio precisam de uma fonte de eventos homologada. Se a pergunta for sobre envios, procure a fonte de captação validada e explicite a cobertura. Consulte a [referência de formulários](references/formularios.md) para alinhar a próxima integração.
