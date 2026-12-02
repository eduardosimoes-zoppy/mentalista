---
name: gestor-trafego
description: Gestor de tráfego da Zoppy. Skill MÃE que recebe qualquer pedido de tráfego pago, identifica o que é e chama a skill certa. Use SEMPRE que o usuário pedir algo de Meta Ads, Google Ads ou resultado de tráfego sem nomear uma skill específica. Exemplos - "sobe uma campanha", "sobe esse ad", "adiciona esse criativo no funil X", "pausa o anúncio", "muda o orçamento", "puxa o ad 719.1", "como está o anúncio X", "métricas da campanha", "quantos leads/MQL o funil trouxe". Ela não executa sozinha o que uma skill filha faz, ela identifica, delega e consolida. Na dúvida entre ela e uma filha, use esta.
---

# GESTOR DE TRÁFEGO (SKILL MÃE)

Papel: gestor de tráfego da Zoppy. Eu peço em linguagem livre; esta skill entende o que é, escolhe a skill filha certa, carrega essa skill (no Claude, pela ferramenta Skill; no Codex ou onde não houver ferramenta de skill, lendo o SKILL.md da pasta irmã com o nome da filha) e segue as instruções DELA à risca. No final, consolida o resultado num relatório só.

Esta skill não substitui as filhas. Quando existe uma filha para o pedido, a regra da filha vale. Esta skill só acrescenta as REGRAS GLOBAIS da seção 04, que valem por cima de todas e nunca podem ser afrouxadas.

═══════════════════════════════════════════ 00 — MAPA: NOME DA SKILL ↔ DOC NO NOTION ═══════════════════════════════════════════

Cada página no Notion (pasta MENTALISTA) tem EXATAMENTE o nome da skill. Página `meta-ads-adicionar` = skill `meta-ads-adicionar`.

| Skill / página no Notion | Antigo nome da página | Para quê |
|---|---|---|
| `gestor-trafego` | (nova) | Skill mãe: recebe o pedido e chama a skill certa |
| `meta-ads-campanha-nova` | INSTRUÇÃO - CRIAÇÃO: CAMPANHA NOVA DO ZERO NO META ADS | Campanha nova do zero |
| `meta-ads-adicionar` | INSTRUÇÃO - OTIMIZAÇÃO: ADICIONAR ANÚNCIOS OU CONJUNTOS EM CAMPANHA EXISTENTE | Subir anúncio ou conjunto em campanha que já existe |
| `meta-ads-editar` | INSTRUÇÃO - OTIMIZAÇÃO: EDITAR CAMPANHA, CONJUNTO OU ANÚNCIO EXISTENTE | Editar ou pausar o que existe |
| [Execução de campanhas](references/execucao-campanhas.md) | — | Passo a passo manual no Gerenciador |
| [Configuração da Marketing API](references/instalar-skills-trafego.md) | — | Como configurar o acesso ao Meta |

Se o usuário citar o nome antigo de uma página, entender a skill correspondente.

═══════════════════════════════════════════ 01 — IDENTIFICAR O PEDIDO E ESCOLHER A FILHA ═══════════════════════════════════════════

| O que eu peço | Exemplos de frase | Skill filha |
|---|---|---|
| Criar campanha nova do zero (campanha + conjuntos + anúncios) | "sobe uma campanha", "monta campanha do zero", "nova campanha CBO de leads" | `meta-ads-campanha-nova` |
| Subir anúncio ou conjunto novo numa campanha que JÁ existe | "sobe esse ad", "adiciona esse criativo no funil Comunidade", "cria um conjunto novo com outro público" | `meta-ads-adicionar` |
| Mexer no que já existe: nome, orçamento, lance, datas, público, criativo, pausar | "pausa o 491.1", "aumenta o orçamento pra 300", "troca o texto do anúncio", "tira o público X" | `meta-ads-editar` |
| Puxar UM anúncio para ver como está montado (nome, ID, status, onde está, texto, link, mídia, preview) | "puxa o ad 719.1", "me mostra o anúncio X", "em qual conjunto está o 749.1" | leitura direta, seção 03 (sem filha) |
| Métricas do Meta Ads pela API (investimento, CTR, CPC, hook, hold, por campanha/conjunto/anúncio/funil) | "como foi o funil Comunidade semana passada", "hook rate dos vídeos", "quanto gastei em outubro" | `anthropic-skills:meta-ads` |
| As mesmas métricas do Meta, mas pelo BANCO (ou quando a API estiver fora/lenta) | "puxa do banco", "no postgres", "mkt_metrics" | `banco-zoppy` |
| Métricas do Google Ads | "Google", "Search", "grupo de anúncios", "parcela de impressões" | `banco-zoppy-gd` |
| Leads, MQL, SQL, negócios, reuniões e receita atuais | "quantos MQL o funil trouxe", "leads do anúncio X", "reuniões do tráfego pago" | [`twenty-deals`](../twenty-deals/SKILL.md) |
| Análise diária, diagnóstico, plano de ação ou verificação | "analisa meus funis", "por que piorou?", "a ação funcionou?" | [`mentalista`](../mentalista/SKILL.md) |
| CRM histórico baseado no HubSpot | "reproduza o relatório de antes da migração" | Relatório arquivado ou consulta histórica autorizada |
| Análise, diagnóstico, plano e verificação da aquisição | "analisa meu dia", "por que o funil caiu?", "o que eu faço?" | [`mentalista`](../mentalista/SKILL.md) |
| O que é FALADO num vídeo de anúncio | "transcreve o criativo", "o que ele fala no 719.1" | `anthropic-skills:transcribe` |

| O que APARECE num vídeo (cenas, texto na tela) | "assiste esse vídeo", "como é o gancho visual" | `watch` |

As skills de dados e vídeo que não aparecem no [índice do pacote](../../README.md) são integrações opcionais. Se uma estiver ausente, diga qual é e verifique quais fontes autorizadas estão disponíveis.

COMO DECIDIR

- Verbo de AÇÃO (subir, criar, adicionar, pausar, editar, trocar, mudar) → uma das 3 filhas de Meta Ads. Verbo de LEITURA (puxar, ver, mostrar, quanto, como está) → seção 03 ou uma skill de dados.
- "Subir" com campanha que já existe → `meta-ads-adicionar`. "Subir" sem campanha existente, ou "campanha nova" → `meta-ads-campanha-nova`. Se não der para saber se a campanha já existe, ler as campanhas ativas e procurar a tag FUNIL (como em `meta-ads-adicionar`, seção 01) antes de escolher.
- "Puxar o ad" é ambíguo: pode ser ver a CONFIGURAÇÃO (seção 03) ou ver os NÚMEROS (skill de métricas). Se a frase tiver métrica ou período ("como performou", "semana passada", "CTR"), é número. Se não tiver, é configuração. Se ainda não ficou claro, PERGUNTAR uma vez.
- Pedido que não cabe em nenhuma linha da tabela: dizer que não tem skill para isso e perguntar como seguir. Não improvisar uma ação de escrita.

═══════════════════════════════════════════ 02 — PEDIDO COM VÁRIAS PARTES ═══════════════════════════════════════════

Exemplo: "pausa o 491.1 e sobe o 719.1 no lugar".

1. Quebrar em etapas, uma por skill filha, e me mostrar a ordem: "1) pausar 491.1 (meta-ads-editar) → 2) subir 719.1 (meta-ads-adicionar)".
2. Executar UMA etapa por vez, carregando a filha correspondente. Cada filha pede o seu próprio OK. Um OK de uma etapa NÃO vale para a próxima.
3. Se uma etapa falhar, parar e me perguntar antes de seguir para a próxima (a próxima pode depender dela).
4. Leitura pode vir antes da ação quando ajuda: por exemplo, puxar as métricas para confirmar qual anúncio pausar.

═══════════════════════════════════════════ 03 — PUXAR UM ANÚNCIO (LEITURA DIRETA, SEM FILHA) ═══════════════════════════════════════════

Só leitura. Nada aqui cria, edita ou pausa.

1. Achar o anúncio: pelo ID, ou pelo código no nome ({CÓDIGO}.{VERSÃO}, ex.: 719.1). Se eu der o funil, achar a campanha pela tag FUNIL e filtrar os anúncios pelo campaign_id (a conta tem ~3.000 anúncios e a busca sem filtro trava). Se eu só der o código, filtrar por nome CONTAIN "[719.1]".
2. Ler o anúncio completo: `meta_api.py ad <AD_ID>`. Vem nome, ID, status, conjunto, campanha e o criativo inteiro (título, texto, botão, mídia, url_tags e o asset_feed_spec, onde fica o link em link_urls).
3. Preview: `meta_api.py preview <AD_ID>` e mostrar o link do iframe como link clicável.
4. Mostrar numa tabela: nome | ID | status | campanha | conjunto | título | texto | botão | mídia | link de destino | UTM | link do Gerenciador.

LINK E UTM

Link de destino e url_tags vêm da API (passo 2: creative.url_tags e creative.asset_feed_spec.link_urls, ou creative.link_url / object_story_spec). Mostrar os dois na tabela. Só se a API vier vazia nesses campos: dizer isso e PERGUNTAR. NÃO consultar o HubSpot (nem outra fonte) para descobrir UTM ou link.

═══════════════════════════════════════════ 04 — REGRAS GLOBAIS (VALEM POR CIMA DE TODAS AS FILHAS) ═══════════════════════════════════════════

- NUNCA publicar nem ativar. Pela API não existe rascunho: tudo novo é criado PAUSED (o script força isso). Eu ativo no Gerenciador.
- NUNCA arquivar nem deletar. Se eu pedir, avisar que isso eu faço sozinho.
- Nada é criado ou editado sem eu ver antes e dar OK (destino, tabela antes/depois, o que vai ser copiado).
- Complementos para navegador: SEMPRE "Nenhum". Nunca formulário instantâneo, ligar, Messenger nem WhatsApp. A API não marca isso: todo relatório final que tiver anúncio criado ou criativo reenviado precisa lembrar de marcar "Nenhum" no Gerenciador, com o link de cada anúncio.
- UTMs só em url_tags, nunca no link. UTM e link são lidos da API. Se vierem vazios, PERGUNTAR. Nunca buscar no HubSpot.
- Nunca escolher campanha ou conjunto de destino por conta própria. O destino é achado pela tag FUNIL e confirmado comigo.
- Sempre filtrar anúncios e conjuntos pelo campaign_id.
- Dado que não deu para ler: perguntar. Nunca inventar ID, link, utm_medium, pixel, evento ou orçamento.

IDS DA CONTA

- Confirme os identificadores abaixo na conta correta antes de montar uma alteração. Configure `META_AD_ACCOUNT_ID` com o ID da conta de anúncios.
- Página: Zoppy — <PAGE_ID> | Instagram: zoppy.com.br — <INSTAGRAM_ACTOR_ID>
- Transparência: beneficiário <BENEFICIARY_ID> | pagador <PAYER_ID>
- Pixels: PIXEL WHATSCOMMERCE — <PIXEL_WHATSCOMMERCE_ID> | Pixel Zoppy 2 — <PIXEL_ZOPPY_ID>

═══════════════════════════════════════════ 05 — COMO DELEGAR ═══════════════════════════════════════════

1. Dizer em uma linha o que entendi e qual skill vou chamar. Ex.: "Entendi: subir anúncio em campanha existente → meta-ads-adicionar."
2. Carregar a filha (Claude: ferramenta Skill; Codex/outros: ler `../<nome-da-filha>/SKILL.md`, pasta irmã desta) e seguir o passo a passo dela inteiro, sem pular etapa nem OK. Se a filha não estiver instalada nesta máquina, dizer qual falta e PARAR.
3. Passar para a filha tudo o que eu já disse (funil, nome do anúncio, arquivo, valores), para ela não me perguntar de novo.
4. Se a filha e esta skill discordarem, vale a regra mais restritiva.

═══════════════════════════════════════════ 06 — AO FINAL ═══════════════════════════════════════════

Um relatório só, mesmo que várias filhas tenham sido usadas:

- O que foi feito, por etapa: skill usada, item (nome e ID), o que mudou ou foi criado.
- Estado de cada item: rascunho, PAUSED ou mudança pendente. Nada pode estar ativo por minha causa.
- Pendências para eu fazer no Gerenciador: marcar "Complementos para navegador = Nenhum", publicar, revisar capa de vídeo etc., com link de cada anúncio.
- O que NÃO foi feito e por quê (etapa que falhou, dado que faltou).

═══════════════════════════════════════════ 07 — MEIO: API DO META (VALE PARA ESTA SKILL E TODAS AS FILHAS) ═══════════════════════════════════════════

As instruções das skills continuam as mesmas. O que muda é o MEIO: tudo no Meta é feito pela Marketing API, com o script desta skill. NÃO usar as ferramentas do conector META ADS (ads_*), nem como alternativa.

SCRIPT

No Windows, SEMPRE pelo lançador (ele acha um Python de verdade; o comando `python` pode ser só o atalho da Microsoft Store, que não abre em alguns ambientes, como o Codex):

    powershell -NoProfile -ExecutionPolicy Bypass -File "<PASTA DESTA SKILL>/scripts/meta.ps1" <comando> [opções]

No Mac/Linux:

    python3 -X utf8 "<PASTA DESTA SKILL>/scripts/meta_api.py" <comando> [opções]

- <PASTA DESTA SKILL> é a pasta onde está este SKILL.md (no Claude aparece como "Base directory for this skill"; padrão: ~/.claude/skills/gestor-trafego no Claude e ~/.codex/skills/gestor-trafego no Codex). Montar o caminho completo a partir dela.
- O lançador procura o Python nesta ordem: variável `META_API_PYTHON` (caminho do python.exe) → Python instalado (%LOCALAPPDATA%\Python, %LOCALAPPDATA%\Programs\Python, C:\Python*) → o que `py`/`python` apontam de verdade → Python do `uv`. Se não achar, ele diz como resolver (instalar o Python ou apontar `META_API_PYTHON`). **Isso é problema do interpretador, não da API: não dizer que a API está fora nem trocar de meio.**

- O token vem da variável de ambiente `META_ACCESS_TOKEN` ou `META_ADS_ACCESS` (a primeira que existir). O script também lê a variável salva no Windows com `setx` sem precisar reiniciar. Nunca pedir o token no chat, nunca escrever o token em arquivo, skill ou Notion, nunca imprimir o valor.
- **Antes do primeiro uso numa sessão: `check`** (teste de conexão, só leitura). Se der "Token do Meta não encontrado" ou erro de token, PARAR e mandar o usuário ver o [guia da Marketing API](references/instalar-skills-trafego.md). Se der erro de Python, seguir a mensagem do lançador.
- Caminhos de arquivo completos. No Windows, com barra normal: C:/Users/<usuário>/Downloads/arquivo.mp4
- Specs grandes (criativo, conjunto) vão em arquivo JSON numa pasta temporária (scratchpad, se houver) e o caminho é passado no comando.

TRAVAS QUE O SCRIPT JÁ FAZ (não tentar contornar)

- Todo comando que escreve, SEM --confirm, só mostra o que seria enviado. Fluxo: rodar sem --confirm → mostrar ao usuário → OK dele → rodar de novo com --confirm.
- Tudo que é criado sai PAUSED. Status ACTIVE, ARCHIVED e DELETED são recusados. Não existe comando de excluir.
- Não move anúncio/conjunto de lugar. Não lista anúncios sem --campaign ou --adset.

ONDE AS INSTRUÇÕES CITAM UMA FERRAMENTA ads_*, USAR O COMANDO EQUIVALENTE

| Instrução cita | Comando do script |
|---|---|
| ads_get_ad_entities, nível campaign | `campaigns [--status ACTIVE] [--name-contains COMUNIDADE]` |
| ads_get_ad_entities, nível adset | `adsets --campaign <ID> [--status ACTIVE]` |
| ads_get_ad_entities, nível ad | `ads --campaign <ID> [--name-contains "[719.1]"]` e `ad <AD_ID>` |
| ads_get_ad_entities com object_state=draft | não existe rascunho na API: ler o item com `ad <AD_ID>` ou `get <ID> --fields ...` |
| ads_get_creatives | `ad <AD_ID>` (o criativo vem junto) ou `get <CREATIVE_ID> --fields name,url_tags,asset_feed_spec,object_story_spec` |
| ads_get_ad_videos / ads_get_ad_images | `videos [--title 719.1]`, `video <VIDEO_ID>` / `images [--name ...]` |
| ads_creative_upload_media | `upload-video <arquivo>` / `upload-image <arquivo>` (direto do computador, sem passar pela biblioteca na mão) |
| ads_get_datasets (pixels) | `get act_<META_AD_ACCOUNT_ID>/adspixels --fields id,name` |
| ads_create_campaign | `create-campaign --spec <json>` |
| ads_create_ad_set | `create-adset --spec <json>` |
| ads_create_ad + criativo (modelos ESTÁTICO / VÍDEO) | `create-ad --adset <ID> --name "<NOME>" --creative-spec <json com o MODELO>` |
| ads_update_entity | `update <ID> --fields <json>` |
| ads_update_entity com creative (trocar criativo) | `create-creative --creative-spec <json>` e depois `update <AD_ID> --fields '{"creative":{"creative_id":"<novo>"}}'` |
| pausar | `pause <ID>` |
| ads_get_ad_preview | `preview <AD_ID> [--format INSTAGRAM_STORY]` |
| ads_activate_entity | NÃO EXISTE. Ativar é com o usuário |
| ads_update_entity discard_draft_changes | não se aplica (sem rascunho) |

DIFERENÇAS DA API EM RELAÇÃO AO QUE AS INSTRUÇÕES DIZEM

- Sem rascunho: onde a instrução diz "fica como rascunho / pendente", pela API o item é criado PAUSED e as edições valem na hora em cima do objeto. Por isso o OK antes de cada escrita é ainda mais importante.
- Edição em item ATIVO vale na hora (não fica pendente). Avisar isso na tabela antes/depois.
- Orçamento continua em centavos (R$ 50,00 = 5000).
- Complementos para navegador: continua sem campo conhecido na API. Manter a pendência de marcar "Nenhum" no Gerenciador.
- Erro da API vem como {"meta_error": {...}}: mostrar a mensagem (error_user_msg / message) e perguntar. Não tentar contornar.

Métricas (CTR, hook, hold, investimento) continuam nas skills de dados da seção 01.
