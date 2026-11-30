---
name: meta-ads-campanha-nova
description: Use esta skill quando o usuário pedir para CRIAR UMA CAMPANHA NOVA DO ZERO no Meta Ads da Zoppy via MCP (campanha + conjuntos + anúncios). Disparar com "cria uma campanha nova", "monta campanha do zero", "nova campanha CBO/ABO", "sobe uma campanha de leads/vendas". Pergunta tudo que faltar (pixel, evento, utm_medium sempre), segue os modelos de criativo PLACEMENT e deixa tudo em rascunho, sem publicar. Para adicionar anúncios em campanha existente, usar meta-ads-adicionar; para editar, meta-ads-editar.
---

# INSTRUÇÃO - CRIAÇÃO: CAMPANHA NOVA DO ZERO NO META ADS

SKILL: `meta-ads-campanha-nova` · PÁGINA NO NOTION: `meta-ads-campanha-nova` (pasta MENTALISTA, mesmo nome da skill) · CHAMADA PELA SKILL MÃE: `gestor-trafego`

MEIO: API do Meta, pelo script da skill `gestor-trafego` (pasta irmã: `../gestor-trafego/scripts/`; no Windows rodar SEMPRE pelo lançador `meta.ps1`, que acha o Python certo; começar a sessão com `check`; seção 07 do SKILL.md dela: comando, travas e tabela ads_* → comando). Onde este texto cita uma ferramenta ads_*, usar o comando equivalente do script. Não usar o conector META ADS. Pela API não existe rascunho: tudo é criado PAUSED e edição vale na hora; todo comando de escrita roda primeiro SEM --confirm, mostra ao usuário e só com o OK roda com --confirm.

═══════════════════════════════════════════
00 — REGRAS
═══════════════════════════════════════════

- NUNCA publicar (não usar ads_activate_entity). Tudo fica como rascunho; eu publico.
- Se faltar qualquer item obrigatório abaixo: PARAR e PERGUNTAR. Não assumir valor.
- Pixel, evento de conversão e utm_medium mudam a cada campanha: SEMPRE perguntar.
- Toda edição de criativo substitui o criativo inteiro: antes de editar algo já criado,
ler o rascunho (ads_get_ad_entities, object_state=draft) e reenviar tudo. Avisar antes.

O QUE EU PRECISO TE PASSAR
Campanha:  objetivo | nome | CBO ou ABO | orçamento (valor + diário ou total)
Conjunto:  nome(s) | pixel + evento | data/hora de início | localização | idade mínima |
públicos a excluir (se houver) | sugestões de público (se houver) | posicionamentos
Anúncios:  nome(s) | conjunto de cada um | mídias (já na biblioteca) | link | título |
texto principal | botão | utm_medium

IDS FIXOS

- Conta: Zoppy 2 — <META_AD_ACCOUNT_ID>
- Página: Zoppy — <PAGE_ID> | Instagram: zoppy.com.br — <INSTAGRAM_ACTOR_ID>
- Pixels disponíveis (escolher o que eu informar):
    - PIXEL WHATSCOMMERCE — <PIXEL_WHATSCOMMERCE_ID>
    - Pixel Zoppy 2 — <PIXEL_ZOPPY_ID>
- Transparência: beneficiário <BENEFICIARY_ID> | pagador <PAYER_ID>

═══════════════════════════════════════════
01 — CAMPANHA
═══════════════════════════════════════════

1. Configuração manual (não usar campanha Advantage+ de vendas/app).
2. Objetivo: Reconhecimento | Tráfego | Engajamento | Leads | Promoção do app | Vendas.
    - MCP: OUTCOME_AWARENESS | OUTCOME_TRAFFIC | OUTCOME_ENGAGEMENT | OUTCOME_LEADS |
    OUTCOME_APP_PROMOTION | OUTCOME_SALES. buying_type = AUCTION. special_ad_categories = [].
3. Nomenclatura: exatamente o nome que eu passar.
Referência: [PP] [VENDA] [DD/MM] [CBO] [PRODUTO] [OFERTA]
4. Estratégia de orçamento:
    - CBO: orçamento na campanha (campaign_daily_budget ou campaign_lifetime_budget).
    - ABO: campanha SEM orçamento; orçamento vai em cada conjunto.
5. Orçamento: valor + diário ou total (total exige data de término).
    - Em centavos (R$ 200,00 = 20000). Lance: LOWEST_COST_WITHOUT_CAP, salvo pedido.

═══════════════════════════════════════════
02 — CONJUNTOS
═══════════════════════════════════════════

1. Nome: exatamente o que eu passar. Ex.: 00 - [ABERTO] [LEAD] [ESTÁTICOS]
2. Conversão:
2.1 Local: Site (destination_type = WEBSITE), salvo indicação.
2.2 Meta: maximizar conversões (optimization_goal = OFFSITE_CONVERSIONS).
2.3 Pixel: o que eu informar. Se for outro, confirmar com ads_get_datasets.
2.4 Evento:
- Padrão (Purchase, Lead...): custom_event_type = PURCHASE, LEAD...
- Personalizado (ex.: LeadCadastro): custom_event_type = OTHER + custom_event_str.
    - billing_event = IMPRESSIONS.
3. Orçamento do conjunto: só se for ABO.
4. Programação: data/hora de início (start_time). Término só se eu informar ou se for total.
5. Público:
5.1 Localização: padrão Brasil, location_types home / recent / frequently_in.
5.2 Idade: padrão age_min 18, age_max 65.
5.3 Excluir públicos: só se eu passar (excluded_custom_audiences).
5.4 Sugestões: padrão Advantage+ aberto (targeting_automation.advantage_audience = 1).
6. Transparência: sempre beneficiário e pagador (regional_regulation_identities).
Sem isso dá o erro "Anunciante ausente".
7. Posicionamentos:
    - Padrão: Advantage+ (não enviar restrição).
    - Só Instagram: publisher_platforms ["instagram"] com
    stream, story, reels, explore, explore_home, profile_feed, profile_reels, ig_search.

═══════════════════════════════════════════
03 — ANÚNCIOS
═══════════════════════════════════════════

1. Nome: exatamente a nomenclatura que eu passar.
2. Identidade: página Zoppy | Instagram zoppy.com.br.
3. Anúncio novo, criativo manual, imagem ou vídeo único.
Vários anunciantes: DESATIVADO (contextual_multi_ads OPT_OUT).
4. Destino: link SEM UTM. Complementos para o navegador: SEMPRE "Nenhum" (nunca formulário
instantâneo, ligar, Messenger nem WhatsApp; não criar nem vincular formulário). A API não tem
campo conhecido que marque "Nenhum": em campanha de Leads com destino Site, o Gerenciador
pré-seleciona "Formulário instantâneo (sugerido)". No resumo final, avisar que é preciso marcar
"Nenhum" em cada anúncio no Gerenciador antes de publicar.
5. Criativo: mídia (biblioteca: ads_get_ad_images / ads_get_ad_videos), título,
texto principal, botão (padrão LEARN_MORE). Aprimoramentos: TODOS DESATIVADOS.
6. Rastreamento: o mesmo pixel do conjunto. UTMs SÓ em url_tags:
utm_source=facebook&utm_medium=<UTM_MEDIUM_INFORMADO>&utm_campaign={{campaign.id}}&utm_content={{adset.id}}&utm_term={{ad.id}}&utm_target={{ad.name}}

COMO MONTAR (formato que aparece certo no editor)

- Criar com ads_create_ad e aplicar o criativo com ads_update_entity (campo "creative").
- asset_feed_spec com optimization_type "PLACEMENT" e EXATAMENTE 2 regras:
regra 1: story, reels, profile_reels, ig_search → mídia vertical
regra 2: stream, explore, explore_home, profile_feed → mídia de feed

MODELO — ESTÁTICO
{"creative":{
"name":"<NOME DO ANÚNCIO>",
"object_story_spec":{"page_id":"<PAGE_ID>","instagram_user_id":"<INSTAGRAM_ACTOR_ID>"},
"url_tags":"<UTM>",
"asset_feed_spec":{
"ad_formats":["SINGLE_IMAGE"],
"optimization_type":"PLACEMENT",
"images":[
{"hash":"<HASH_FEED>","adlabels":[{"name":"feed_img"}]},
{"hash":"<HASH_STORIES>","adlabels":[{"name":"story_img"}]}
],
"titles":[{"text":"<TÍTULO>"}],
"bodies":[{"text":"<TEXTO PRINCIPAL>"}],
"link_urls":[{"website_url":"<LINK SEM UTM>"}],
"call_to_action_types":["LEARN_MORE"],
"asset_customization_rules":[
{"customization_spec":{"publisher_platforms":["instagram"],
"instagram_positions":["story","reels","profile_reels","ig_search"]},
"image_label":{"name":"story_img"}},
{"customization_spec":{"publisher_platforms":["instagram"],
"instagram_positions":["stream","explore","explore_home","profile_feed"]},
"image_label":{"name":"feed_img"}}
]}}}

MODELO — VÍDEO
{"creative":{
"name":"<NOME DO ANÚNCIO>",
"object_story_spec":{"page_id":"<PAGE_ID>","instagram_user_id":"<INSTAGRAM_ACTOR_ID>"},
"url_tags":"<UTM>",
"asset_feed_spec":{
"ad_formats":["SINGLE_VIDEO"],
"optimization_type":"PLACEMENT",
"videos":[{"video_id":"<VIDEO_ID>","adlabels":[{"name":"vid_feed"},{"name":"vid_story"}]}],
"titles":[{"text":"<TÍTULO>"}],
"bodies":[{"text":"<TEXTO PRINCIPAL>"}],
"link_urls":[{"website_url":"<LINK SEM UTM>"}],
"call_to_action_types":["LEARN_MORE"],
"asset_customization_rules":[
{"customization_spec":{"publisher_platforms":["instagram"],
"instagram_positions":["story","reels","profile_reels","ig_search"]},
"video_label":{"name":"vid_story"}},
{"customization_spec":{"publisher_platforms":["instagram"],
"instagram_positions":["stream","explore","explore_home","profile_feed"]},
"video_label":{"name":"vid_feed"}}
]}}}

NÃO FAZER

- Não usar video_data, creative_id de ads_create_creative, nem headline em vídeo.
- Não usar asset_feed_spec sem optimization_type "PLACEMENT" (vira criativo dinâmico).
- Não usar só 1 regra de posicionamento. Sempre as 2.
- Não colocar UTM no link.

═══════════════════════════════════════════
04 — AO FINAL
═══════════════════════════════════════════

- Conferir active_errors = [] em campanha, conjuntos e anúncios.
- Resumo: campanha, conjuntos (pixel, evento, público, posicionamentos) e anúncios
(nome, mídia). Apontar pendências (ex.: capa de vídeo). Não publicar.
- PENDÊNCIA OBRIGATÓRIA: marcar "Complementos para navegador = Nenhum" em cada anúncio no
Gerenciador antes de publicar (a API não faz isso). Dar o link de cada anúncio.