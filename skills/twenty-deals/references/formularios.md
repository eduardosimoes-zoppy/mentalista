# Captação de formulários no Twenty

Para os relatórios da Zoppy, a métrica de captação dos formulários é **Leads registrados no Twenty**. O mesmo total alimenta Leads e CPL na cascata. Use a [coleta do Twenty](crm-zoppy.md#coleta-compartilhada-do-mentalista) para consultar o período.

1. Leia o objeto `leads` e inclua `MEDIUM_TOUCH` e `NO_TOUCH`. Conte cada `lead.id` uma vez, mesmo se o registro estiver nos dois pipelines.
2. Use `createdAt` no fuso de Brasília. Para captação nova depois da migração, separe os importados pelo `hubspotId`. Informe a cobertura para períodos históricos.
3. Em tráfego pago, confirme `origin = PAID_TRAFFIC`, canal e a campanha em `utmCampaign`. Exclua ChatIA, WPP/WhatsApp, testes e campanhas fora do escopo. Trate UTMs como texto. Informe as lacunas de atribuição em Irregularidades.
4. Para uma abertura por formulário específico, filtre apenas se houver um identificador ou vínculo de origem verificável no lead. `aqFormMessage` é o conteúdo da mensagem. Use a campanha para abrir a cascata quando o identificador do formulário estiver ausente.

A unidade é o registro de lead. Se a mesma pessoa reenviar um formulário e apenas atualizar o mesmo registro, isso continua contando como um lead. O relatório usa a data de criação do registro como data de captação.
