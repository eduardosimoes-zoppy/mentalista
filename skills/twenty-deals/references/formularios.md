# Envios de formulário

## Métrica disponível

O Twenty registra os leads novos da Zoppy em Medium Touch e No Touch. Um registro de lead pode representar uma pessoa que enviou o formulário mais de uma vez, uma entrada via integração ou um registro atualizado. `createdAt` é a criação do registro no CRM. `aqFormMessage` é conteúdo associado ao registro. Nenhum desses campos é um identificador ou uma data de envio.

No esquema validado, os campos de marketing e formulário estavam disponíveis no lead e no negócio. A fonte dos eventos individuais de envio continua pendente de homologação.

Enquanto a fonte de eventos estiver pendente, apresente o indicador como **leads registrados no Twenty**, com a cobertura do período. Histórico de submissões pode ser exibido quando houver uma fonte independente identificada e autorizada. Identifique a fonte, a janela e a unidade de cada número.

## Contrato proposto para a integração

Registre um evento no ponto da captação que conhece o envio original. Pode ser a origem do formulário ou a integração que encaminha o evento ao CRM, conforme o fluxo homologado. O armazenamento pode ser um objeto dedicado ou a base de eventos aprovada para a operação.

| Campo proposto | Propósito |
|---|---|
| `submissionId` | Identificador estável do evento, qualificado pela origem quando preciso. Uma nova submissão legítima recebe outro ID. Retentativas do mesmo evento conservam o mesmo ID. |
| `submittedAt` | Data e hora originais do envio em UTC. `receivedAt` pode medir atraso da integração sem mudar a data da captação. |
| `formId`, `sourceSystem` | Identificação do formulário e da origem que produziu o evento. |
| `utmSource`, `utmMedium`, `utmCampaign`, `utmContent`, `utmTerm`, `utmTarget` | UTMs originais em texto, preservando todos os dígitos de IDs longos. |
| `leadId` | Vínculo opcional com o lead do Twenty. Pode chegar depois do envio e permite conferir encaminhamento a Medium Touch e No Touch. |
| `isTest`, `sourceChannel` | Sinais explícitos para a operação identificar testes, ChatIA e WPP/WhatsApp, inclusive quando esses registros tiverem origem de tráfego pago. |

O Twenty oferece workflows com gatilhos e webhooks. Antes de escolher a integração, verifique se o sistema de captação entrega um ID e um timestamp que sobrevivem a reenvios e se o evento de teste chega até o lead. [Automações do Twenty](https://docs.twenty.com/getting-started/core-concepts/workflows) · [Webhooks do Twenty](https://docs.twenty.com/developers/extend/webhooks)

## Critérios para liberar a métrica

1. Um envio elegível aparece uma vez. Uma retentativa com o mesmo ID mantém uma ocorrência. Dois envios reais da mesma pessoa geram dois eventos e podem apontar para um único lead.
2. O horário original é preservado perto da meia-noite em Brasília. O evento atrasado entra no dia do envio. Uma carga histórica conserva o horário original e informa a janela coberta.
3. IDs de campanha chegam intactos. Campanha ausente ou pendente de atribuição aparece na reconciliação. Teste, ChatIA e WPP/WhatsApp seguem as exclusões do relatório.
4. Concilie o total da fonte com a contagem de eventos únicos, a cobertura por formulário e os eventos com e sem `leadId`. Valide Medium Touch e No Touch com exemplos. Quando a mídia e a fonte de eventos cobrirem o mesmo recorte, calcule separadamente CPL por envio e CPL por lead do CRM.
