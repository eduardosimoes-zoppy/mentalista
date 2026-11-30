---
name: meta-ads-editar
description: Use esta skill quando o usuário pedir para EDITAR algo que já existe no Meta Ads da Zoppy via MCP — mudar nome, orçamento, lance, datas, público/segmentação, criativo (título, texto, link, botão, mídia) ou PAUSAR campanha, conjunto ou anúncio existente. Disparar com "edita", "altera", "muda o orçamento", "troca o público", "pausa o anúncio/conjunto/campanha", "ajusta o criativo". Mostra tabela antes/depois e só aplica com OK; nunca ativa, publica, arquiva ou deleta. Para criar anúncios/conjuntos novos em campanha existente, usar meta-ads-adicionar; para campanha do zero, meta-ads-campanha-nova.
---

# INSTRUÇÃO - OTIMIZAÇÃO: EDITAR CAMPANHA, CONJUNTO OU ANÚNCIO EXISTENTE

SKILL: `meta-ads-editar` · PÁGINA NO NOTION: `meta-ads-editar` (pasta MENTALISTA, mesmo nome da skill) · CHAMADA PELA SKILL MÃE: `gestor-trafego`

MEIO: API do Meta, pelo script da skill `gestor-trafego` (pasta irmã: `../gestor-trafego/scripts/`; no Windows rodar SEMPRE pelo lançador `meta.ps1`, que acha o Python certo; começar a sessão com `check`; seção 07 do SKILL.md dela: comando, travas e tabela ads_* → comando). Onde este texto cita uma ferramenta ads_*, usar o comando equivalente do script. Não usar o conector META ADS. Pela API não existe rascunho: tudo é criado PAUSED e edição vale na hora; todo comando de escrita roda primeiro SEM --confirm, mostra ao usuário e só com o OK roda com --confirm.

Esta instrução vale para EDITAR o que já existe. Para criar anúncios ou conjuntos novos, usar a skill meta-ads-adicionar (instrução "Adicionar anúncios ou conjuntos").

═══════════════════════════════════════════ 00 — REGRAS ═══════════════════════════════════════════

- MOSTRAR ANTES, APLICAR DEPOIS DO MEU OK. Para cada edição, mostrar uma tabela "item | campo | valor atual | valor novo" e esperar eu confirmar. Só então aplicar.
- Editar SÓ o que eu pedir. Não mexer em nenhum outro campo, nem em outras campanhas, conjuntos ou anúncios.
- STATUS: pode PAUSAR (status PAUSED) o que eu pedir. NUNCA ativar nem publicar (não usar ads_activate_entity). Também NUNCA arquivar nem deletar (ARCHIVED, DELETED): se eu pedir, avisar que isso eu faço sozinho.
- Edição de item que já está no ar fica como RASCUNHO pendente. Eu publico. Dizer sempre que a mudança está pendente e não no ar.
- Pausa: quando for só pausar, enviar apenas {"status":"PAUSED"}. Isso vale na hora. NÃO chamar ads_activate_entity depois. Conferir lendo a entidade.
- Não reorganizar a estrutura: não mover anúncio de conjunto nem conjunto de campanha, e não mudar o objetivo da campanha.
- PRIMEIRO ler o estado atual do item (ads_get_ad_entities) e partir dele. Nunca editar "de memória".
- Se o pedido for ambíguo (qual campanha? qual conjunto? qual valor?), PERGUNTAR.

IDS FIXOS

- Conta: Zoppy 2 — <META_AD_ACCOUNT_ID>
- Página: Zoppy — <PAGE_ID> | Instagram: zoppy.com.br — <INSTAGRAM_ACTOR_ID>
- Transparência: beneficiário <BENEFICIARY_ID> | pagador <PAYER_ID>

═══════════════════════════════════════════ 01 — ACHAR O QUE VAI SER EDITADO ═══════════════════════════════════════════

Não existe lista fixa de funis. O item é descoberto lendo a conta e entendendo a nomenclatura.

COMO A CAMPANHA É NOMEADA

Padrão atual: [INTENÇÃO] [OBJETIVO] | [DATA] | [MODELO] | [FUNIL] | [NOME]

Padrão antigo (ainda existe em campanhas ativas): [INTENÇÃO] [OBJETIVO] [DATA] [MODELO] [FUNIL] - [NOME]

- INTENÇÃO: REC · ACQ · RMKT · ENG (no padrão antigo também PP, perpétuo).
- OBJETIVO: LEADS · MQL · SQL · RA · RR (no antigo também CONTATO, VENDA).
- MODELO: CBO ou ABO.
- FUNIL: a tag que vem logo DEPOIS do modelo (CBO/ABO).
- NOME: especificação. Tudo o que vem depois do FUNIL só diferencia campanhas do mesmo funil.

Conjunto: [ID] | [PÚBLICO] | [LOCAL] | [EVENTO] | [NOME] (o padrão antigo é, por exemplo, "00 - [ABERTO] [MQL] [GERAL]").

Anúncio: [{CÓDIGO}.{VERSÃO}] [LEVA] [FUNIL] [FORMATO] [ÂNGULO] [MENSAGEM] [TIPO]

COMO ENCONTRAR

1. Eu informo o funil como aparece no nome da campanha, e o que mais precisar para diferenciar (nome da campanha, conjunto, anúncio). Também posso informar o ID direto.
2. Ler as campanhas da conta (ads_get_ad_entities, nível campaign) e achar a que tem essa tag FUNIL.
    - Nenhuma: PARAR e perguntar.
    - Mais de uma: PERGUNTAR qual, listando nomes completos e IDs.
3. Se a edição for em conjunto ou anúncio, ler os conjuntos/anúncios daquela campanha (filtrar sempre pelo campaign_id, a conta tem ~3.000 anúncios e a consulta trava sem esse filtro) e achar o item pedido.
4. Mostrar o item achado com nome completo e ID, junto com o estado atual, e esperar meu OK.

═══════════════════════════════════════════ 02 — O QUE PODE SER EDITADO ═══════════════════════════════════════════

CAMPANHA

- Nome
- Orçamento (CBO): daily_budget ou lifetime_budget
- Estratégia de lance (bid_strategy), limite de gasto (spend_cap)
- Datas: start_time, stop_time
- Pausar

CONJUNTO

- Nome
- Orçamento (só se a campanha for ABO)
- Público e segmentação (targeting): público, idade, locais, posicionamentos, exclusões
- Programação e datas
- Pausar

ANÚNCIO

- Nome
- Criativo (título, texto, link, botão, mídia) — ver seção 04
- Melhorias Advantage+ do criativo (ligar/desligar)
- Pausar

NÃO PODE (nesta instrução): ativar, publicar, arquivar, deletar, mover de lugar, mudar objetivo.

═══════════════════════════════════════════ 03 — COMO EDITAR CADA ELEMENTO ═══════════════════════════════════════════

NOME (campanha, conjunto ou anúncio)

- O novo nome tem que seguir a nomenclatura da seção 01. Se eu der um nome fora do padrão, avisar antes.
- Anúncio já existente: NÃO mudar o {CÓDIGO}.{VERSÃO}. O código identifica o criativo nos relatórios e uma mudança quebra a análise. Só mexer nele se eu pedir explicitamente.
- Mudar a tag FUNIL de uma campanha muda o jeito de achá-la depois. Avisar.

ORÇAMENTO

- Campanha CBO: o orçamento fica na campanha. Conjunto de campanha CBO NÃO recebe orçamento. Campanha ABO: o orçamento fica no conjunto.
- Os valores vão em centavos (unidade menor da moeda): R$ 50,00 = 5000. Eu falo em reais; mostrar a conversão ("R$ 50,00 → 5000").
- Sempre mostrar o orçamento atual, o novo e a variação em %. Avisar que mudança de orçamento em item no ar pode reiniciar a fase de aprendizado.
- Diário ou vitalício: manter o mesmo tipo do atual, a não ser que eu peça para trocar.

PÚBLICO E SEGMENTAÇÃO

- A mudança em targeting SUBSTITUI a segmentação inteira do conjunto. Por isso: ler a segmentação atual, copiar tudo e mudar SÓ o que eu pedi. Não perder nada (exclusões, posicionamentos, targeting_automation).
- Manter o Advantage+ Audience LIGADO (targeting_automation.advantage_audience = 1), como está. Só desligar se eu pedir isso explicitamente, e nesse caso informar o motivo (advantage_audience_off_reason = ADVERTISER_REQUESTED_OFF).
- Trocar idade, gênero, interesses ou públicos personalizados não exige desligar o Advantage+ Audience. Para uma faixa de idade mais estreita, usar targeting.age_range (ex.: [30,50]) e não age_min/age_max rígidos.
- Mudar público muda o jeito de interpretar o resultado. Avisar se o nome do conjunto ([PÚBLICO]) passa a não descrever mais o que ele faz, e sugerir renomear.

PROGRAMAÇÃO E DATAS

- start_time e stop_time em formato de data e hora. Mostrar a data atual e a nova.

PAUSAR

- Pedir só {"status":"PAUSED"}. Vale na hora, no objeto no ar.
- Pausar campanha ou conjunto para a entrega de tudo que está dentro dele. Mostrar quantos itens ativos serão afetados antes de pausar.
- Depois de pausar, conferir lendo o item (ads_get_ad_entities). Não chamar ads_activate_entity.

═══════════════════════════════════════════ 04 — EDITAR O CRIATIVO DE UM ANÚNCIO ═══════════════════════════════════════════

- Cada edição de criativo SUBSTITUI o criativo inteiro. Antes de editar: ler o anúncio e o rascunho (object_state=draft), copiar TUDO o que já existe (UTM, título, texto, link, botão, mídia) e reenviar completo, mudando só o que eu pedi. Avisar antes de mexer.
- Usar os mesmos MODELOS DE CRIATIVO da skill meta-ads-adicionar: asset_feed_spec com optimization_type "PLACEMENT" e exatamente 2 regras de posicionamento; UTMs só em url_tags; nada de UTM no link.
- Complementos para navegador: SEMPRE "Nenhum". Nunca adicionar formulário instantâneo nem vincular formulário. Depois de reenviar um criativo, avisar que o Gerenciador pode voltar a sugerir "Formulário instantâneo" e que é preciso conferir e marcar "Nenhum" antes de publicar (a API não tem campo conhecido para isso).
- Em anúncio que já está no ar, editar o criativo cria um criativo novo: o anúncio volta para revisão e pode reiniciar o aprendizado. Avisar ANTES e esperar meu OK. A versão atual segue rodando até a nova ser aprovada.
- Se a edição de criativo for recusada (criativo imutável), NÃO insistir. Propor: criar um anúncio novo pela skill meta-ads-adicionar e PAUSAR o antigo (a pausa eu autorizo). Esperar meu OK.
- Anúncio com criativo dinâmico, formato flexível ou post existente pode não aceitar edição pela API. Se for o caso, avisar que a edição precisa ser feita no Gerenciador.
- Para trocar só o nome do criativo na biblioteca, usar ads_creative_update (nome e rótulos). Texto, mídia, link e botão não mudam por aí.
- Melhorias Advantage+ do criativo: ligar ou desligar sozinhas, sem enviar outros campos junto. Valem para imagem única, vídeo único e carrossel estático.

═══════════════════════════════════════════ 05 — PASSO A PASSO ═══════════════════════════════════════════

1. Achar o item pela seção 01 e ler o estado atual.
2. Montar a tabela "item | campo | valor atual | valor novo" e me mostrar, junto com os avisos da seção 03 e 04 que se aplicam (reinício de aprendizado, volta para revisão, itens afetados).
3. ESPERAR meu OK. Sem OK, não aplicar.
4. Aplicar com ads_update_entity, UMA entidade por vez, só com os campos pedidos.
5. Ler o retorno: is_draft (se true, a mudança está pendente e não no ar) e active_errors (precisa estar vazio ou ausente). O campo updated_fields só repete o que foi enviado, não é prova de que gravou: conferir lendo a entidade de novo (ads_get_ad_entities, e object_state=draft para o que ficou pendente).
6. Se aparecer erro de validação, explicar o que precisa mudar e perguntar. Não tentar contornar.

EDITAR VÁRIOS ITENS DE UMA VEZ

- Só os itens que eu listei ou que o filtro que eu dei seleciona. Mostrar a lista completa (nome, ID, valor atual e novo) e esperar o OK da lista inteira.
- Se algum item da lista der erro, seguir com os outros e relatar o que falhou. Não repetir às cegas.

DESCARTAR O RASCUNHO

- Só se eu pedir. O primeiro pedido apenas MOSTRA o que seria descartado (inclui mudanças feitas por mim no Gerenciador). Mostrar a lista, esperar meu OK e só então confirmar. Não dá para desfazer.

═══════════════════════════════════════════ NÃO FAZER ═══════════════════════════════════════════

- Não ativar, publicar, arquivar nem deletar.
- Não aplicar nada sem o meu OK sobre a tabela de antes e depois.
- Não editar um criativo sem ler o rascunho antes e reenviar tudo (a edição apaga o que eu coloquei no Gerenciador).
- Não colocar orçamento em conjunto de campanha CBO.
- Não desligar o Advantage+ Audience sem eu pedir.
- Não trocar o {CÓDIGO}.{VERSÃO} de anúncio existente.
- Não editar item que eu não indiquei, nem "aproveitar" para ajustar outros campos.

═══════════════════════════════════════════ AO FINAL ═══════════════════════════════════════════

- Listar o que foi mudado: item (nome e ID), campo, valor antes e depois.
- Dizer, para cada mudança, se ficou PENDENTE no rascunho (eu publico) ou foi aplicada na hora (pausa).
- Confirmar que não há erros e que nada fora do pedido foi alterado.
- Lembrar os efeitos: item que volta para revisão ou pode reiniciar o aprendizado.