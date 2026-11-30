---
name: meta-ads-adicionar
description: Use esta skill quando o usuário pedir para ADICIONAR/SUBIR anúncios novos ou um conjunto novo dentro de uma campanha que JÁ EXISTE no Meta Ads da Zoppy via MCP. Disparar com "sobe esses anúncios", "adiciona criativo no funil X", "cria um conjunto novo na campanha", "duplica o conjunto com outro público". Acha o destino pela nomenclatura (tag FUNIL), copia configurações existentes e cria tudo como rascunho ou PAUSED, nunca ativo. Para editar o que já existe, usar meta-ads-editar; para campanha do zero, meta-ads-campanha-nova.
---

# INSTRUÇÃO - OTIMIZAÇÃO: ADICIONAR ANÚNCIOS OU CONJUNTOS EM CAMPANHA EXISTENTE

SKILL: `meta-ads-adicionar` · PÁGINA NO NOTION: `meta-ads-adicionar` (pasta MENTALISTA, mesmo nome da skill) · CHAMADA PELA SKILL MÃE: `gestor-trafego`

MEIO: API do Meta, pelo script da skill `gestor-trafego` (pasta irmã: `../gestor-trafego/scripts/`; no Windows rodar SEMPRE pelo lançador `meta.ps1`, que acha o Python certo; começar a sessão com `check`; seção 07 do SKILL.md dela: comando, travas e tabela ads_* → comando). Onde este texto cita uma ferramenta ads_*, usar o comando equivalente do script. Não usar o conector META ADS. Pela API não existe rascunho: tudo é criado PAUSED e edição vale na hora; todo comando de escrita roda primeiro SEM --confirm, mostra ao usuário e só com o OK roda com --confirm.

═══════════════════════════════════════════ 00 — REGRAS ═══════════════════════════════════════════

- NUNCA ativar nem deixar nada no ar (não usar ads_activate_entity). O novo fica como rascunho; eu publico.
- Se a API não permitir criar como rascunho, pode criar publicado, mas SEMPRE DESATIVADO (status PAUSED), tanto o anúncio quanto o conjunto novo. Eu ativo depois. Conferir ao final que o status ficou PAUSED e avisar que foi criado desse jeito.
- NÃO alterar a campanha, os conjuntos nem os anúncios que já existem. Só criar o que eu pedir.
- PRIMEIRO ler a estrutura existente (ads_get_ad_entities) e COPIAR as configurações dela. Só perguntar o que for novo ou o que não der para copiar.
- DESTINO: o anúncio só pode ser criado na campanha e no conjunto que eu confirmar depois de seguir a seção 01. Nunca escolher o destino por conta própria.
- utm_medium: usar o mesmo dos anúncios existentes daquela campanha. Se não der para ler ou se houver mais de um, PERGUNTAR.
- Toda edição de criativo substitui o criativo inteiro: antes de editar algo existente, ler o rascunho (object_state=draft), reenviar tudo e avisar antes.

IDS FIXOS

- Conta: Zoppy 2 — <META_AD_ACCOUNT_ID>
- Página: Zoppy — <PAGE_ID> | Instagram: zoppy.com.br — <INSTAGRAM_ACTOR_ID>
- Transparência: beneficiário <BENEFICIARY_ID> | pagador <PAYER_ID>

═══════════════════════════════════════════ 01 — ONDE SUBIR: ACHAR O DESTINO PELA NOMENCLATURA ═══════════════════════════════════════════

Cada funil de venda tem a sua própria campanha e o seu próprio conjunto, e eles mudam com o tempo. Por isso NÃO existe lista fixa de funis aqui: o destino é descoberto lendo as campanhas ativas e entendendo o nome delas.

COMO A CAMPANHA É NOMEADA

Padrão atual: [INTENÇÃO] [OBJETIVO] | [DATA] | [MODELO] | [FUNIL] | [NOME]

Padrão antigo (ainda existe em campanhas ativas): [INTENÇÃO] [OBJETIVO] [DATA] [MODELO] [FUNIL] - [NOME]

- INTENÇÃO: REC (reconhecimento) · ACQ (aquisição) · RMKT (remarketing) · ENG (engajamento). No padrão antigo também aparece PP (perpétuo).
- OBJETIVO: LEADS · MQL · SQL · RA · RR (no padrão antigo também CONTATO, VENDA).
- DATA: dia/mês de criação da campanha.
- MODELO: CBO ou ABO.
- FUNIL: o funil de venda. É a tag que vem logo DEPOIS do modelo (CBO/ABO).
- NOME: especificação da campanha. Tudo o que vem depois do FUNIL (ex.: "ESCALA", "OfertaR$1", "B1 - ABERTO s/ LAL") só diferencia campanhas do mesmo funil.

COMO A CAMPANHA É ENCONTRADA

1. Eu informo o funil da forma como ele aparece no nome da campanha. Se houver mais de uma campanha para o mesmo funil, eu informo também o NOME (ou a data) para diferenciar.
2. Ler as campanhas ATIVAS da conta (ads_get_ad_entities, nível campaign, effective_status ACTIVE).
3. Em cada nome, extrair a tag FUNIL (a que vem depois de CBO/ABO) e comparar com o funil que eu informei.
    - Nenhuma campanha ativa com esse funil: PARAR e perguntar. Não criar campanha nem subir em outra.
    - Uma só: é o destino.
    - Mais de uma: PERGUNTAR qual, listando os nomes completos e os IDs.
4. Ler os conjuntos dessa campanha (nível adset, filtrando pelo campaign_id) e escolher o conjunto:
    - Um só conjunto ativo: é o destino.
    - Mais de um: usar o que eu informei (público, tipo do anúncio, número do conjunto). Se não deu para decidir, PERGUNTAR listando os conjuntos com ID.
5. Antes de criar, me mostrar o destino: "Funil X → campanha Y (ID) → conjunto Z (ID)", e esperar meu OK.

O FUNIL DO NOME DO ANÚNCIO É DIFERENTE DO FUNIL DE DESTINO?

O nome do anúncio também tem um campo FUNIL, mas o destino é o funil da campanha que eu pedi. Se os dois forem diferentes, AVISAR antes de criar e esperar minha confirmação.

═══════════════════════════════════════════ A — ADICIONAR ANÚNCIOS (caso mais comum) ═══════════════════════════════════════════

O QUE EU PRECISO TE PASSAR

- FUNIL de destino, como aparece no nome da campanha (a campanha e o conjunto são achados pela seção 01). Se houver mais de uma campanha ou conjunto possível, também o que diferencia (nome da campanha, público ou tipo do anúncio)
- Nome de cada anúncio, na nomenclatura: [{CÓDIGO}.{VERSÃO}] [LEVA] [FUNIL] [FORMATO] [ÂNGULO] [MENSAGEM] [TIPO]
- Mídias: estático = feed + stories | vídeo = 1 arquivo. Podem estar na biblioteca OU no computador (aí sobem com upload-video / upload-image, com o meu OK)
- Se mudar: link, título, texto principal, botão. Se eu não disser, copiar de um anúncio existente do mesmo conjunto (ler antes e me mostrar o que vai ser copiado).

PASSO A PASSO

1. Achar o destino pela seção 01 e esperar meu OK.
2. Ler o conjunto de destino e um anúncio existente dele (link, título, texto, url_tags). Link e UTM vêm da API: ler o criativo do anúncio de referência (ads_get_creatives com o creative_id; se ele estiver em rascunho, também ads_get_ad_entities com object_state=draft) e pegar o link e o utm_medium dos url_tags. Só se a API vier vazia nesses campos: PERGUNTAR. NÃO consultar o HubSpot (nem outra fonte) para descobrir UTM ou link.
3. Localizar as mídias novas: ads_get_ad_images (hash) / ads_get_ad_videos (video_id). Se a mídia estiver só no computador, subir com upload-video / upload-image e esperar o vídeo ficar com status ready (comando video <ID>).
4. Criar cada anúncio com ads_create_ad no conjunto e aplicar o criativo com ads_update_entity, usando os MODELOS abaixo.
5. Conferir active_errors = [] em cada um.

═══════════════════════════════════════════ B — ADICIONAR CONJUNTO NOVO ═══════════════════════════════════════════

O QUE EU PRECISO TE PASSAR

- FUNIL de destino (a campanha é achada pela seção 01) | nome do novo conjunto | conjunto de referência para copiar
- O que muda em relação à referência (ex.: público, posicionamento, idade)
- Os anúncios do novo conjunto (seguir o bloco A)

PASSO A PASSO

1. Achar a campanha pela seção 01. Ler a campanha (CBO ou ABO) e o conjunto de referência.
2. Criar o novo conjunto COPIANDO da referência: pixel, evento, otimização, destino, público, posicionamentos e transparência. Aplicar SÓ as mudanças que eu pedir.
3. Orçamento: se a campanha for CBO, NÃO colocar orçamento no conjunto. Se for ABO, perguntar o valor.
4. Transparência: sempre beneficiário e pagador (regional_regulation_identities).
5. Conferir active_errors = [] e depois criar os anúncios (bloco A).

═══════════════════════════════════════════ MODELOS DE CRIATIVO (formato que aparece certo no editor) ═══════════════════════════════════════════

- asset_feed_spec com optimization_type "PLACEMENT" e EXATAMENTE 2 regras: regra 1: story, reels, profile_reels, ig_search → mídia vertical regra 2: stream, explore, explore_home, profile_feed → mídia de feed
- UTMs SÓ em url_tags: utm_source=facebook&utm_medium=<UTM_MEDIUM>&utm_campaign={{campaign.id}}&utm_content={{adset.id}}&utm_term={{ad.id}}&utm_target={{ad.name}}
- COMPLEMENTOS PARA NAVEGADOR: SEMPRE "Nenhum". Nunca formulário instantâneo, ligar, Messenger nem WhatsApp. Não criar nem vincular formulário (nada de lead_gen_form_id). A API não tem campo conhecido que marque "Nenhum": em campanha de Leads com destino Site, o Gerenciador pré-seleciona "Formulário instantâneo (sugerido)" sozinho. Por isso, AO FINAL, avisar com destaque que é preciso marcar "Nenhum" em cada anúncio criado antes de publicar, com o link do Gerenciador de cada um.

MODELO — ESTÁTICO {"creative":{ "name":"<NOME DO ANÚNCIO>", "object_story_spec":{"page_id":"<PAGE_ID>","instagram_user_id":"<INSTAGRAM_ACTOR_ID>"}, "url_tags":"", "asset_feed_spec":{ "ad_formats":["SINGLE_IMAGE"], "optimization_type":"PLACEMENT", "images":[ {"hash":"<HASH_FEED>","adlabels":[{"name":"feed_img"}]}, {"hash":"<HASH_STORIES>","adlabels":[{"name":"story_img"}]} ], "titles":[{"text":"<TÍTULO>"}], "bodies":[{"text":""}], "link_urls":[{"website_url":""}], "call_to_action_types":["LEARN_MORE"], "asset_customization_rules":[ {"customization_spec":{"publisher_platforms":["instagram"], "instagram_positions":["story","reels","profile_reels","ig_search"]}, "image_label":{"name":"story_img"}}, {"customization_spec":{"publisher_platforms":["instagram"], "instagram_positions":["stream","explore","explore_home","profile_feed"]}, "image_label":{"name":"feed_img"}} ]}}}

MODELO — VÍDEO {"creative":{ "name":"<NOME DO ANÚNCIO>", "object_story_spec":{"page_id":"<PAGE_ID>","instagram_user_id":"<INSTAGRAM_ACTOR_ID>"}, "url_tags":"", "asset_feed_spec":{ "ad_formats":["SINGLE_VIDEO"], "optimization_type":"PLACEMENT", "videos":[{"video_id":"<VIDEO_ID>","adlabels":[{"name":"vid_feed"},{"name":"vid_story"}]}], "titles":[{"text":"<TÍTULO>"}], "bodies":[{"text":""}], "link_urls":[{"website_url":""}], "call_to_action_types":["LEARN_MORE"], "asset_customization_rules":[ {"customization_spec":{"publisher_platforms":["instagram"], "instagram_positions":["story","reels","profile_reels","ig_search"]}, "video_label":{"name":"vid_story"}}, {"customization_spec":{"publisher_platforms":["instagram"], "instagram_positions":["stream","explore","explore_home","profile_feed"]}, "video_label":{"name":"vid_feed"}} ]}}}

NÃO FAZER

- Não usar video_data, creative_id de ads_create_creative, nem headline em vídeo.
- Não usar asset_feed_spec sem optimization_type "PLACEMENT" (vira criativo dinâmico).
- Não usar só 1 regra de posicionamento. Sempre as 2.
- Não colocar UTM no link.
- Não subir anúncio em campanha ou conjunto que eu não tenha confirmado.
- Não deixar complemento para navegador (formulário instantâneo etc.) e não vincular formulário.

═══════════════════════════════════════════ AO FINAL ═══════════════════════════════════════════

- Listar o que foi criado (funil, campanha, conjunto, anúncios, mídias) e o que foi copiado de onde.
- Confirmar que não há erros e que nada existente foi alterado.
- Dizer em que estado ficou cada item criado: rascunho ou publicado desativado (PAUSED). Nada pode ficar ativo.
- PENDÊNCIA OBRIGATÓRIA: lembrar de marcar "Complementos para navegador = Nenhum" em cada anúncio no Gerenciador antes de publicar (a API não faz isso). Dar o link de cada anúncio.