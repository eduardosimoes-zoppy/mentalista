---
name: analise-criativa
description: Análise de QUALIDADE dos inputs dos funis do Meta Ads da Zoppy — o que não é número - legenda do anúncio (inclusive várias versões de texto e carrossel), roteiro e vídeo, arte de estático, LP e o casamento entre eles. Avalia cada peça por um checklist fixo, liga cada item à ponta da cascata que ele mexe (CTR, hook, hold, Lead/clique, MQL/Lead), lê junto o número do anúncio (hook, hold, %LP do Meta; leads e MQL do HubSpot), guarda uma ficha por peça na biblioteca do Projeto Mentalista e registra etiquetas para cruzar qualidade × resultado. Use quando o usuário pedir "analisa a copy do X", "analisa o vídeo X", "analisa a LP do funil Y", "o anúncio casa com a página?", "por que esse criativo não converte?", "o que esse vencedor tem de diferente?", ou quando o diagnostico-funil apontar CTR, hook, hold, Lead/clique ou MQL/Lead como a ponta quebrada. Só lê.
---

# analise-criativa

SKILL: `analise-criativa` · PROJETO: Mentalista. É a parte **qualitativa** do diagnóstico: o `diagnostico-funil` diz **onde** a cascata quebrou (número); esta skill olha **o que o lead viu** para dizer **por quê**.

**O que entrega:** para cada peça analisada (legenda, vídeo, arte, LP), uma avaliação item a item (✅ ⚠️ ❌) com o porquê citando a peça, ligada à ponta da cascata e ao número do anúncio, mais sugestões concretas. Guarda tudo numa **ficha** e em **etiquetas** para, com o tempo, descobrir quais elementos trazem MQL.

**Lentes:** legenda (copy) · roteiro · vídeo · arte · LP · casamento (peça × LP e peça × legenda).

---

## 00 — Regras de ouro

- **Status primeiro.** Antes de analisar, puxar o status de cada anúncio. Análise e sugestões são para o que está **ativo**. Anúncio desligado entra só como **referência** (o que funcionou ou não), marcado assim na ficha, e nunca recebe sugestão de "reescrever": a sugestão vai para a versão nova (.2) ou para os ativos. (11/11: 491.1, 463.1 e 186.1 foram analisados sem ver que estavam desligados desde 05/11.)
- **Número junto da qualidade.** Ao lado de cada peça, o número dela: hook, hold, CTR e %LP do Meta (`meta_criativo.py metricas`) e leads, MQL, CPL e CPMQL do HubSpot (tabela de criativos do `diagnostico-funil`). Qualidade sem número é opinião; número sem qualidade não explica.
- **Comparar, não julgar no vácuo.** Analisar o criativo que converte **junto** com os que não convertem no mesmo funil: a diferença entre eles é a pista. Peça "boa" que não converte e "ruim" que converte são achado, não erro.
- **Legenda costuma ser a mesma em todos os anúncios do funil** (11/11: Comunidade e Plano26 com texto e título idênticos em todos). O `copia.py` avisa. Aí a legenda vira **ficha do funil** (`tipo: copy`, `id: <FUNIL>`, em quantos ativos ela roda) e a diferença entre quem converte e quem não converte é buscada **na peça** (vídeo/arte).
- **Checklist fixo.** Avaliar pelos itens do `checklist.json`, na ordem, com ✅ ⚠️ ❌ ou —, e **um porquê curto citando a peça** (o trecho do texto, o segundo do vídeo, o elemento da arte). Nada de nota sem citação.
- **Ligar à ponta.** Cada item tem a ponta que costuma mexer. Dar mais peso aos itens da ponta que o diagnóstico apontou como quebrada.
- **O checklist é provisório.** O usuário corrige depois de cada uso; a correção vai para o `checklist.json` com o OK dele.
- **Só lê.** Não edita anúncio nem página. Sugestão de texto, roteiro ou arte é para o usuário avaliar, não para subir. Nunca enviar formulário de LP (cria lead falso no HubSpot).
- **Funis fora da conta:** `funis_ignorados` no `config.json` (hoje: ChatAI). Não analisar nem cobrar acesso deles.
- **Não abrir a chave da conta de serviço nem mostrar o token do Meta.** Os scripts leem `config.json` e `config.local.json`. Configure a chave Google em `GOOGLE_SA_JSON` ou `conta_servico`. Configure a variável do token (`META_ACCESS_TOKEN` ou `META_ADS_ACCESS`).

---

## 01 — Onde está cada coisa

| Input | Fonte | Como ler |
|---|---|---|
| **Status, legenda, título, CTA, link, url_tags** — inclusive anúncio com **várias versões de texto** e **carrossel** (cada card) | Meta (Marketing API) | `scripts/meta_criativo.py textos --campanha <id>` (só ativos; `--todos` inclui desligados) ou `--ads <ids>` → salvar como `copy.json` |
| **Hook, hold, CTR, %LP por anúncio** | Meta (insights) | `scripts/meta_criativo.py metricas --campanha <id> --desde AAAA-MM-DD --ate AAAA-MM-DD` |
| **Arte** (estático e cards do carrossel, tamanho real) | Meta | as URLs em `imagens` / `cards[].imagem` do `textos` → baixar (curl) e abrir com Read |
| **Roteiro** (fala escrita do vídeo) | Drive, pasta "COPYS DOS ADS": uma pasta por funil, um doc por leva | `scripts/roteiro.py busca --nomes "<nome1>;;<nome2>"` |
| **Vídeo** (arquivo final: imagem, edição, texto na tela) | Drive (pastas de vídeo compartilhadas com a conta de serviço); o arquivo tem o nome do anúncio | `scripts/video.py prepara --nomes ... --pasta <trabalho>`. Plano B: `meta_criativo.py video --ad <id> --saida <arq>` e depois os quadros |
| **Atributos** (formato, ângulo, mensagem, persona, quem escreveu, quem editou) | Planilha de anúncios (PAINEL ANÚNCIOS) | `scripts/painel.py busca --nomes "<nome1>;;<nome2>"` |
| **LP** | `lp_por_funil` no `config.json` (ou o link do anúncio no `textos`) | `scripts/lp.py extrai --url <LP>` (texto) + navegador do painel (visual) |
| **Leads, MQL, RA por criativo** | HubSpot | tabela de criativos do `diagnostico-funil` (mesma pasta de dados) |

- **Qual LP:** o link que o anúncio usa (`links` no `textos`) manda. Sem link, `lp_por_funil`; os "a confirmar" → perguntar ao usuário e gravar no config.
- **Mesmo código em dois lugares** (175.1 vídeo antigo de Consultoria × 175.1 carrossel do Shopify; 603.1 Comunidade × YoutubeAds): usar sempre `--nomes` com a nomenclatura completa; os scripts conferem funil e tipo.
- **Roteiro de leva antiga** ("AD 01, AD 02" sem código): o `roteiro.py` casa pela mensagem da nomenclatura e marca **CONFIRMAR** — dizer isso na entrega. O roteiro é o texto escrito para gravar; o vídeo final é a verdade quando os dois diferem.
- **Vídeo que não aparece:** `video.py cobertura` lista, por funil, os vídeos da planilha que a conta de serviço não abre. Se aparecer algum, pedir ao usuário para compartilhar a pasta dele (Leitor).

---

## 02 — Passo a passo

Pasta de trabalho: no scratchpad, `criativa-<funil>-<data>/`.

**1. Escolher o que analisar** (vem do `diagnostico-funil` ou do pedido):
- funil-problema: os ativos que levam verba sem MQL (🕳️), o que converte (se ativo) e a LP; os desligados que trazem resultado entram como referência;
- funil bom: os 🏆 e 👀 ativos + a LP.

**2. Meta — status, textos e números:**

    python -X utf8 "<PASTA DESTA SKILL>/scripts/meta_criativo.py" textos --campanha <id> > <pasta>/copy.json
    python -X utf8 "<PASTA DESTA SKILL>/scripts/meta_criativo.py" metricas --campanha <id> --desde <1º do mês> --ate <ontem>
    python -X utf8 "<PASTA DESTA SKILL>/scripts/copia.py" mede --json <pasta>/copy.json --lp <pasta>/lp-<slug>.json

**3. Planilha, roteiro e vídeo** (só dos anúncios escolhidos):

    python -X utf8 "<PASTA DESTA SKILL>/scripts/painel.py"  busca   --nomes "<nome1>;;<nome2>"
    python -X utf8 "<PASTA DESTA SKILL>/scripts/roteiro.py" busca   --nomes "<nome1>;;<nome2>" --saida <pasta>/roteiros.json
    python -X utf8 "<PASTA DESTA SKILL>/scripts/video.py"   prepara --nomes "<nome1>;;<nome2>" --pasta <pasta>/videos

O `video.py prepara` baixa (50–150 MB, ~40 s por vídeo) e gera em `<pasta>/videos/<código>/`: `gancho_00.0s…03.0s.jpg` (os 3 primeiros segundos), `cena_XXs.jpg` (a cada 6 s) e `final.jpg`. Abrir os quadros com Read. Para o que foi **dito de fato** (quando o roteiro diverge ou não existe), rodar a skill `transcribe` no arquivo baixado. **Apagar a pasta de vídeos no fim.**

**4. Arte:** baixar as URLs de `imagens` e `cards[].imagem` do `copy.json` para `<pasta>/arte/` e abrir com Read.

**5. LP:**

    python -X utf8 "<PASTA DESTA SKILL>/scripts/lp.py" extrai --url <LP> --saida <pasta>/lp-<slug>.json

E no navegador do painel (o que o script não vê):
- `resize_window` preset **mobile** → `navigate` para a LP → screenshot da **primeira dobra** (L1). Se sair apagado ou com texto sobreposto (animação), esperar 3 s e repetir.
- Rolar até o formulário: campos, pergunta de faturamento/segmento, etapas (L5). As etapas seguintes vêm pelo texto do `lp.py`.
- Velocidade (L6), com o painel **visível** (escondido, o navegador não registra; aí L6 = — "não medido"):

      await Promise.race([new Promise(r => new PerformanceObserver(l => { const e = l.getEntries(); r({lcp_s: +(e[e.length-1].startTime/1000).toFixed(2)}) }).observe({type: 'largest-contentful-paint', buffered: true})), new Promise(r => setTimeout(() => r({lcp_s: null, motivo: 'painel escondido'}), 8000))])

  Recarregar antes de medir; conferir também `document.documentElement.scrollWidth` × `innerWidth` (rolagem lateral no celular). Medição aproximada (computador emulando celular).
- `lp.py` avisa **conteúdo em iframe**: conferir se o formulário dentro dele recebe as UTMs da página.
- Voltar o painel para desktop no fim.

**6. Avaliar pelo checklist** (`checklist.json`):
- **copy**: uma vez por legenda diferente (todas as versões, se houver várias);
- **roteiro** e **vídeo**: cada vídeo ativo escolhido;
- **arte**: cada estático e cada carrossel (card a card);
- **lp**: a página;
- **casamento**: peça × LP (M1–M3) e peça × legenda (M4).

**7. Guardar as fichas:**

    python -X utf8 "<PASTA DESTA SKILL>/scripts/ficha.py" salvar --json <pasta>/ficha-<id>.json

Formato no topo do `ficha.py` (`tipo`: `criativo` | `copy` | `lp`; `status`: ativo ou "desligado em DD/MM — referência"). Vai para `biblioteca/{criativos|copys|lps}/<id>.md`. As notas vão para `biblioteca/etiquetas.csv`. Use `MENTALISTA_BIBLIOTECA` ou `biblioteca_dir` para mudar a pasta.

**8. Entregar** no formato da seção 03.

---

## 03 — Formato da entrega

Por funil:

```
## <Funil> — LP <url> · ponta quebrada: <do diagnóstico>

### Números dos ativos
| Criativo | Status | Verba | Hook | Hold | CTR | %LP | Leads | MQL | CPMQL |

### Legenda do funil (roda em N ativos)
| Item | Nota | Por quê (citação) |

### Peças (vídeo / arte)
| Criativo | R1 | R2 | R3 | R4 | R5 | V1 | V2 | V3 | V4 | V5 | V6 | M1 | M4 |   (ou A1–A6 para arte)
(o que converte primeiro; desligados marcados como referência)

### LP
| Item | Nota | Por quê |  (+ print da primeira dobra no celular, LCP)

### O que separa quem converte de quem não converte
- 2 a 4 diferenças concretas, com citação e com o número que as acompanha

### Sugestões (para o usuário avaliar — nada é subido)
- Legenda: primeira linha / título / filtro de público, com o texto proposto
- Peça: o que muda na versão .2 (gancho, texto na tela, CTA final)
- LP: o que mudar e em qual dobra
```

---

## 04 — Onde entra no ciclo do Mentalista

| O diagnóstico apontou | Lentes | Itens que mais pesam |
|---|---|---|
| CTR ou hook baixo | copy + roteiro + vídeo + arte | C1, C3, C6, R1, R2, V1, V2, V6, A1–A3, M4 |
| Hold baixo | vídeo + roteiro | V3, V4, R2 |
| Lead/clique ou %LP baixo | LP + casamento | L1, L3, L4, L5, L6, M1, M3 |
| MQL/Lead baixo | copy + roteiro + arte + LP + casamento | C2, R3, A4, L2, L5, M2 |
| RA/MQL baixo | LP | L7 (o que o lead espera depois do formulário) |
| Funil bom | todas, nos 🏆/👀 | o que o vencedor tem que os outros não têm → briefing da versão .2 |

O `plano-de-acao` usa as sugestões desta skill como ações de Impacto (ex.: "707.2 com filtro de público na fala"), com a ponta e o "quanto melhora" da simulação dele.

---

## 05 — Etiquetas: qualidade × resultado

Cada nota vira uma linha em `biblioteca/etiquetas.csv` (data, tipo, id, funil, lente, item, nota). Com o tempo, cruzar com o HubSpot e com o hook/hold por código: "vídeos com V1 ✅ têm hook X pontos maior", "legendas com C2 ✅ têm MQL/Lead Y% maior". **Só tirar conclusão com 10+ peças em cada lado**; antes disso, é pista.

---

## 06 — Se der errado

| Problema | O que fazer |
|---|---|
| `meta_criativo.py` diz "Token do Meta não encontrado" | Pedir ao usuário para criar a variável `META_ACCESS_TOKEN` ou `META_ADS_ACCESS` (veja o [guia de instalação](../gestor-trafego/references/instalar-skills-trafego.md)) |
| `python` não abre (atalho da Microsoft Store, comum no Codex) | Rodar pelo lançador do gestor-trafego: `powershell -NoProfile -ExecutionPolicy Bypass -File "<skills>/gestor-trafego/scripts/meta.ps1" -Script "<PASTA DESTA SKILL>/scripts/<script>.py" <args>` |
| Erro da API do Meta (token vencido, permissão) | Mostrar a mensagem de erro (sem o token) e pedir um token novo |
| Vídeo não encontrado | `video.py cobertura`; se o vídeo está numa pasta não compartilhada, pedir para compartilhar com a conta de serviço (Leitor); plano B `meta_criativo.py video` |
| Roteiro não encontrado | Usar o vídeo (quadros + `transcribe`) e dizer que não há roteiro escrito |
| LP com 0 palavras | Página montada por script: ler pelo navegador (`get_page_text`) |
| `painel.py` com aviso de funil diferente | Outro criativo com o mesmo código: seguir sem atributos da planilha e avisar |
| Erro na conta de serviço | Não abrir a chave; avisar o usuário |
