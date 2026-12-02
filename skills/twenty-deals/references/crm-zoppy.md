# Mapa e consultas do CRM

Este mapa usa os campos da operação da Zoppy. Em caso de divergência, consulte os metadados atuais da instância autorizada. [API do Twenty](https://docs.twenty.com/developers/extend/api)

## Acesso de leitura

Defina a origem HTTPS da instância em `TWENTY_BASE_URL`. A Core API expõe `/rest/leads`, `/rest/opportunities`, `/rest/people` e `/rest/companies`. A Metadata API lista os objetos em `/rest/metadata/objects`. O catálogo e as permissões dependem do workspace e da credencial. Pode-se consultar os metadados no playground do Twenty com uma sessão autorizada.

[`scripts/read-twenty.ps1`](../scripts/read-twenty.ps1) usa PowerShell 7.5+ e lê `TWENTY_API_KEY` e `TWENTY_BASE_URL` do ambiente. No Windows também consulta as variáveis do perfil do usuário. Faz GET na instância HTTPS configurada e retorna somente os campos solicitados. Use credencial autorizada de leitura, sem exibi-la em mensagens ou arquivos. Se a conexão falhar, informe o status e o objeto afetado.

O campo `pipeline` é `MULTI_SELECT`, inclusive em Leads e Negócios. Use `containsAny`, por exemplo `pipeline[containsAny]:["MEDIUM_TOUCH","NO_TOUCH"]` ou `pipeline[containsAny]:["SALES"]`. Para `origin` e a etapa específica do pipeline, use `eq`. Combine condições com `and(...)`. Para paginar, use `pageInfo.endCursor` em `starting_after` até `hasNextPage` ser falso. Valide IDs distintos e, quando retornado, `totalCount`.

```powershell
# Execute na pasta desta skill e ajuste as datas para o recorte solicitado.
pwsh -NoProfile -File ./scripts/read-twenty.ps1 -Object leads -Schema

$range = 'createdAt[gte]:2026-12-01T03:00:00Z,createdAt[lt]:2026-12-02T03:00:00Z'
$newOnly = 'or(hubspotId[is]:NULL,hubspotId[eq]:"")'
$leadFilter = 'and(pipeline[containsAny]:["MEDIUM_TOUCH","NO_TOUCH"],origin[eq]:"PAID_TRAFFIC",' + $range + ',' + $newOnly + ')'
$dealFilter = 'and(pipeline[containsAny]:["SALES"],origin[eq]:"PAID_TRAFFIC",' + $range + ',' + $newOnly + ')'

& ./scripts/read-twenty.ps1 -Object leads -Filter $leadFilter -All -Fields id,createdAt,hubspotId,pipeline,origin,originDetail,utmSource,utmMedium,utmCampaign,mediumTouchPipeline,mediumTouchPipelineMqlEntrada,mediumTouchPipelineSqlEntrada
& ./scripts/read-twenty.ps1 -Object opportunities -Filter $dealFilter -All -Fields id,leadId,createdAt,hubspotId,pipeline,origin,utmSource,utmMedium,utmCampaign,salesPipeline,salesPipelineReuniaoAgendadaEntrada,salesPipelineReuniaoRealizadaEntrada,salesPipelineClosedWonEntrada,amount
```

Os filtros acima montam a coorte pela criação de cada objeto. Para coorte vinculada, consulte negócios com `leadId[in]:["<uuid-do-lead>"]` em lotes, valide os vínculos e aplique o fechamento. Para investigar exclusões, acrescente somente os campos necessários, como `name` ou metadados de aquisição. Para listas de responsáveis, resolva a relação `owner` pelo modelo do workspace quando houver permissão e filtre pelo ID. Use links individuais quando houver uma URL ou um padrão de URL confirmado na interface.

### Consultas comerciais frequentes

| Pergunta | Filtro adicional em `opportunities` de Sales | Campos para conferir |
|---|---|---|
| Em Yes to Zoppy agora | `salesPipeline[eq]:"YES_TO_ZOPPY"` | `salesPipeline`, `salesPipelineYesToZoppyEntrada`, `ownerId`, `amount` |
| Em aberto | `salesPipeline[in]:["REUNIAO_AGENDADA","REUNIAO_REALIZADA","QUALIFICADO_PARA_COMPRAR","YES_TO_ZOPPY","CONFERIR_PAGAMENTO"]` | `salesPipeline`, `ownerId`, `amount`, `closeDate` |
| Vendas ocorridas | Intervalo semiaberto em `salesPipelineClosedWonEntrada` | `amount`, `salesPipelineClosedWonEntrada`, `leadId` |
| Perdas do período | Intervalo semiaberto em `salesPipelineClosedLostEntrada` | `closedLostReason`, `lossReasonDetails`, `leadId` |
| Negócios de um responsável | Identificador confirmado na relação `ownerId` | `ownerId`, `salesPipeline`, `amount` |

### Coleta compartilhada do Mentalista

Execute o coletor em PowerShell com uma pasta de dados existente. Defina `TWENTY_FIRST_REPORT_DATE` com o primeiro dia de cobertura validada e `TWENTY_EXCLUDED_CAMPAIGNS` com os IDs locais excluídos, separados por vírgula. Para um diagnóstico, passe todas as campanhas do funil em `-Campanha`. Para reconciliar IDs arredondados, passe em `-CampanhaConhecida` um catálogo mais amplo de campanhas Meta verificado no período ou na conta. Sem catálogo, mantenha o ID recebido para auditoria.

```powershell
& ./scripts/collect-funnel.ps1 -Inicio $inicio -Ate $ate -Dados $pasta -Canal meta -Campanha $idsDoFunil
```

A saída traz `leads.tsv`, `mql.tsv`, `sql.tsv`, `ra.tsv`, `rr.tsv`, `venda.tsv`, `receita.tsv`. Cada linha agrega campanha, `utmTarget` e data em Brasília. `crm-fonte.json` identifica a fonte, o início, o fechamento, o canal e as irregularidades. Use uma pasta separada por fonte e recorte. Os calculadores que precisam de janelas maiores verificam a cobertura do manifesto antes de comparar.

## Objetos, etapas e qualificação

| Objeto | Pipeline | Campo da etapa atual | Etapas relevantes |
|---|---|---|---|
| `leads` | `MEDIUM_TOUCH` | `mediumTouchPipeline` | `LEAD`, `MQL`, `SQL`, `REUNIAO_AGENDADA`, `LOST` |
| `leads` | `NO_TOUCH` | `noTouchPipeline` | `OPORTUNIDADE`, `LEAD`, `MQL`, `CHECKOUT_INICIADO`, `LOST`. Para a cascata comercial combinada, entra no total de leads. |
| `opportunities` | `SALES` | `salesPipeline` | `REUNIAO_AGENDADA`, `REUNIAO_REALIZADA`, `QUALIFICADO_PARA_COMPRAR`, `YES_TO_ZOPPY`, `CONFERIR_PAGAMENTO`, `CLOSED_WON`, `CLOSED_LOST` |

O campo genérico `stage` pertence ao modelo padrão do Twenty. Para Sales, use `salesPipeline`. Outros pipelines como Outbound, Selfservice, Farmer e Retomada têm etapas próprias e entram quando o escopo os inclui.

| Campo | Uso |
|---|---|
| `id`, `hubspotId` | UUID do Twenty e identificador legado. O UUID distingue registros no mesmo objeto. O identificador legado indica importação ou associação a um registro anterior. |
| `leadId` | Relação do negócio com o lead de origem. Use-a para auditar o repasse e calcular conversão da mesma coorte. |
| `mediumTouchPipelineLeadEntrada`, `mediumTouchPipelineMqlEntrada`, `mediumTouchPipelineSqlEntrada` | Datas de entrada em Leads. `createdAt` ancora o volume de leads registrados quando a métrica for por criação. |
| `salesPipelineReuniaoAgendadaEntrada`, `salesPipelineReuniaoRealizadaEntrada`, `salesPipelineClosedWonEntrada` | Datas de RA, RR e venda em Negócios. Para etapas intermediárias há também `salesPipelineQualificadoParaComprarEntrada`, `salesPipelineYesToZoppyEntrada` e `salesPipelineConferirPagamentoEntrada`. |
| `lostReason` | Motivo de perda em Leads. |
| `closedLostReason`, `lossReasonDetails` | Motivo e explicação da perda em Negócios · Sales. |
| `aqRetailSegment`, `aqOtherRetailSegment`, `aqMonthlyRevenue` | Segmento de varejo, segmento aberto e faixa de faturamento mensal. Leia os valores das opções nos metadados. |

Ao analisar perfil, a referência comercial é segmento de varejo elegível e faturamento mensal acima de R$ 10 mil. Moda, beleza, wellness, eletrônicos, pet, papelaria, joalheria e casa são os segmentos elegíveis do modelo comercial. Trate campos ausentes como perfil desconhecido. Para volume de MQL e SQL, a fonte continua sendo a data de entrada no estágio do CRM.

## Atribuição e conferência

- `utmSource` identifica o canal e `utmCampaign` é a chave de campanha. Trate os IDs como texto desde a leitura. Descreva `utmContent` e `utmTerm` como conjunto/anúncio no Meta somente quando forem IDs reconhecidos. No Google, valide o significado com a marcação da campanha antes de interpretar a granularidade. `utmTarget` pode trazer contexto adicional.
- Use `utmMedium` para diagnóstico e atribuição de exceções documentadas. Se um ID chegar arredondado ou com placeholder, só atribua quando houver uma correspondência única confirmada no cadastro de campanhas. Registre a correção e o número de casos em **Irregularidades**.
- Em consultas detalhadas, compare a atribuição no negócio com a do lead vinculado. Use a atribuição do lead para a conversão daquela coorte. Declare divergências e registros sem vínculo em vez de fazer uma associação por nome, telefone ou aproximação.
- Para a cascata de mídia, use investimento, impressões e cliques do Meta Ads e Google Ads para as mesmas datas e campanhas. No padrão do painel, use as visualizações reais de página do Meta e identifique como estimativa os 90% de cliques do Google. Calcule CPM por mil impressões, CPL por lead e CPRA por RA.
