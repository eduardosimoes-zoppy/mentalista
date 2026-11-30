# EXECUÇÃO CAMPANHAS

Passo a passo do que configurar no Gerenciador de Anúncios do Meta, na ordem das telas, com o padrão da Zoppy em cada campo. Serve para subir na mão e também de referência para as skills. Se um campo estiver diferente do padrão, é porque alguém pediu: confira antes de publicar.

**Esta página não é uma skill.** É a referência manual. As skills são as páginas abaixo.

## Mapa das páginas

Cada página de skill tem **o mesmo nome da skill**. Para pedir, pode usar o nome da página.

| Página / skill | Para quê |
|---|---|
| `gestor-trafego` | Skill mãe: recebe o pedido e chama a skill certa |
| `meta-ads-campanha-nova` | Campanha nova do zero |
| `meta-ads-adicionar` | Subir anúncio ou conjunto em campanha que já existe |
| `meta-ads-editar` | Editar ou pausar o que existe |
| EXECUÇÃO CAMPANHAS (esta página) | Passo a passo manual no Gerenciador, não é skill |
| [Configuração da Marketing API](instalar-skills-trafego.md) | Como configurar e testar o acesso à API |
| [Instalação](../../../README.md) | Como instalar o pacote de skills |

---

## 00 — Antes de começar: o que ter em mãos

- [ ] **Funil** e **objetivo** da campanha (ex.: Comunidade, MQL)
- [ ] **Nomes** de campanha, conjuntos e anúncios, já na nomenclatura (seção 05)
- [ ] **CBO ou ABO** e o **orçamento** (valor + diário ou total)
- [ ] **Pixel** e **evento de conversão** (mudam a cada campanha)
- [ ] **Data e hora de início**
- [ ] **Públicos a excluir** e **sugestões de público**, se houver
- [ ] **Mídias já na biblioteca**: estático = 1 imagem de feed + 1 imagem de stories; vídeo = 1 arquivo
- [ ] **Link** de destino (sem UTM), **título**, **texto principal**, **botão**
- [ ] **utm_medium** da campanha

Faltou algum? Pergunte antes de começar. Não suba com valor "chutado".

---

## 01 — Campanha

| # | Campo no Gerenciador | O que colocar | Observação |
|---|---|---|---|
| 1 | Configuração | **Manual** | Nunca campanha Advantage+ de vendas/app |
| 2 | Objetivo | Reconhecimento · Tráfego · Engajamento · **Leads** · Promoção do app · Vendas | Na Zoppy, o mais comum é Leads |
| 3 | Nome da campanha | Nomenclatura da seção 05 | A tag FUNIL vem logo depois de CBO/ABO |
| 4 | Estratégia de orçamento | **CBO** (orçamento na campanha) ou **ABO** (orçamento em cada conjunto) | Em ABO, a campanha fica sem orçamento |
| 5 | Orçamento | Valor + **diário** ou **total** | Total exige data de término |
| 6 | Estratégia de lance | **Maior volume** (sem limite de custo) | Só muda se pedirem |
| 7 | Categoria especial de anúncio | Nenhuma | |

---

## 02 — Conjunto de anúncios

| # | Campo no Gerenciador | O que colocar | Observação |
|---|---|---|---|
| 1 | Nome do conjunto | Nomenclatura da seção 05 | Ex.: `00 - [ABERTO] [MQL] [COMUNIDADE]` |
| 2 | Local da conversão | **Site** | Salvo pedido diferente |
| 3 | Meta de desempenho | **Maximizar o número de conversões** | |
| 4 | Conjunto de dados (pixel) | **PIXEL WHATSCOMMERCE** (<PIXEL_WHATSCOMMERCE_ID>) ou **Pixel Zoppy 2** (<PIXEL_ZOPPY_ID>) | Sempre confirmar qual |
| 5 | Evento de conversão | Padrão (Lead, Purchase…) ou **personalizado** (ex.: LeadCadastro) | Sempre confirmar qual |
| 6 | Orçamento do conjunto | **Só se a campanha for ABO** | Em CBO, deixar sem orçamento |
| 7 | Programação | Data e hora de **início** | Término só se for orçamento total ou se pedirem |
| 8 | Localização | **Brasil** (quem mora, esteve recentemente ou frequenta) | |
| 9 | Idade | **18 a 65** | Faixa menor entra como sugestão, sem travar idade |
| 10 | Excluir públicos personalizados | Só os informados | |
| 11 | Público | **Advantage+ aberto** (ligado) | Interesses e públicos entram como **sugestão**. Não desligar o Advantage+ sem pedido |
| 12 | Transparência dos anúncios | Beneficiário **<BENEFICIARY_ID>** · Pagador **<PAYER_ID>** | Sem isso dá o erro "Anunciante ausente" |
| 13 | Posicionamentos | **Advantage+** (padrão) | Se for só Instagram: Feed, Stories, Reels, Explorar, Explorar (início), Feed do perfil, Reels do perfil, Resultados da pesquisa |

---

## 03 — Anúncio

| # | Campo no Gerenciador | O que colocar | Observação |
|---|---|---|---|
| 1 | Nome do anúncio | Nomenclatura da seção 05 | Ex.: `[719.1][8][Comunidade][LO-FI][ALAVANCA_OCULTA][100_lojistas][video]` |
| 2 | Identidade | Página **Zoppy** · Instagram **zoppy.com.br** | |
| 3 | Configuração do anúncio | **Criar anúncio** · fonte **manual** · formato **imagem ou vídeo único** | Não usar post existente nem modelo |
| 4 | Anúncios com vários anunciantes | **Desativado** | |
| 5 | Destino | **Site** · URL **sem UTM** | UTM vai só no campo do item 11 |
| 6 | Complementos para navegador | **Nenhum** | ⚠️ O Gerenciador costuma marcar sozinho "Formulário instantâneo (sugerido)". Sempre trocar para **Nenhum** |
| 7 | Mídia | **Estático**: imagem de feed + imagem vertical de stories. **Vídeo**: 1 arquivo | Personalizar por posicionamento (abaixo) |
| 8 | Título | O informado | Se não informarem, copiar de um anúncio do mesmo conjunto |
| 9 | Texto principal | O informado | Idem |
| 10 | Botão (CTA) | **Saiba mais** | Salvo pedido diferente |
| 11 | Aprimoramentos (Advantage+ criativo) | **Todos desativados** | |
| 12 | Rastreamento · Evento do site | **O mesmo pixel do conjunto** | |
| 13 | Rastreamento · Parâmetros de URL | Ver bloco abaixo | Nunca no link |

### Personalização por posicionamento (como a mídia fica)

| Grupo | Posicionamentos | Mídia |
|---|---|---|
| Vertical | Stories, Reels, Reels do perfil, Resultados da pesquisa | Imagem de stories (estático) ou o vídeo |
| Feed | Feed, Explorar, Explorar (início), Feed do perfil | Imagem de feed (estático) ou o vídeo |

Sempre os **dois grupos**. Só um grupo dá erro, e sem personalização por posicionamento o anúncio vira criativo dinâmico.

### Parâmetros de URL (copiar e trocar só o utm_medium)

```
utm_source=facebook&utm_medium=<UTM_MEDIUM>&utm_campaign={{campaign.id}}&utm_content={{adset.id}}&utm_term={{ad.id}}&utm_target={{ad.name}}
```

Ex.: funil Comunidade → `utm_medium=funil_comunidade`. Em campanha que já existe, usar o mesmo utm_medium dos anúncios dela.

---

## 04 — Revisão antes de publicar

- [ ] Campanha, conjunto e anúncio com o **nome certo** (seção 05)
- [ ] Orçamento no lugar certo: **CBO na campanha**, **ABO no conjunto**, nunca nos dois
- [ ] Pixel e evento de conversão **conferidos**
- [ ] Transparência preenchida (beneficiário e pagador)
- [ ] Advantage+ público **ligado**
- [ ] **Complementos para navegador = Nenhum** em todos os anúncios
- [ ] Link **sem UTM**; UTMs só em Parâmetros de URL, com o utm_medium certo
- [ ] Mídia certa em cada grupo de posicionamento (feed × vertical) e capa do vídeo ok
- [ ] Aprimoramentos **todos desativados**
- [ ] "Vários anunciantes" **desativado**
- [ ] Sem erros nem avisos pendentes no Gerenciador

Só então publicar. **Quem publica é você**: as skills deixam tudo em rascunho (ou pausado) e nunca ativam.

---

## 05 — Nomenclatura

**Campanha (padrão atual)**

```
[INTENÇÃO] [OBJETIVO] | [DATA] | [MODELO] | [FUNIL] | [NOME]
```

Padrão antigo, ainda ativo em algumas campanhas: `[INTENÇÃO] [OBJETIVO] [DATA] [MODELO] [FUNIL] - [NOME]`

| Parte | Valores |
|---|---|
| INTENÇÃO | REC (reconhecimento) · ACQ (aquisição) · RMKT (remarketing) · ENG (engajamento) · PP (perpétuo, padrão antigo) |
| OBJETIVO | LEADS · MQL · SQL · RA · RR (antigo: CONTATO, VENDA) |
| DATA | dia/mês de criação |
| MODELO | CBO ou ABO |
| FUNIL | o funil de venda. É por ele que as skills acham a campanha |
| NOME | o que diferencia campanhas do mesmo funil (ex.: ESCALA) |

**Conjunto:** `[ID] | [PÚBLICO] | [LOCAL] | [EVENTO] | [NOME]` (antigo: `00 - [ABERTO] [MQL] [GERAL]`)

**Anúncio:** `[{CÓDIGO}.{VERSÃO}] [LEVA] [FUNIL] [FORMATO] [ÂNGULO] [MENSAGEM] [TIPO]`. O código identifica o criativo nos relatórios: **não mudar o código de anúncio que já existe**.

---

## 06 — Quando NÃO é campanha nova

| Situação | O que muda no passo a passo | Página / skill |
|---|---|---|
| **Campanha nova** | Fazer tudo: 01, 02, 03 e 04 | `meta-ads-campanha-nova` |
| **Subir anúncio** em campanha que já existe | Pular 01 e 02. Achar a campanha pela tag FUNIL, usar o conjunto ativo e copiar link, título, texto e UTM de um anúncio do mesmo conjunto. Fazer só a seção 03 | `meta-ads-adicionar` |
| **Conjunto novo** em campanha que já existe | Pular 01. Duplicar um conjunto de referência e mudar só o que foi pedido. Em CBO, sem orçamento no conjunto | `meta-ads-adicionar` |
| **Editar** o que existe | Mexer só no campo pedido. Trocar orçamento ou criativo de item no ar pode reiniciar o aprendizado e mandar o anúncio para revisão | `meta-ads-editar` |
| **Pausar** | Só pausar, nada mais. Arquivar e excluir é sempre manual | `meta-ads-editar` |

Em qualquer caso, a skill mãe `gestor-trafego` identifica o pedido e chama a skill certa.
