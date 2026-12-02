---
name: analise-diaria
description: Análise diária mastigada dos funis do Meta Ads da Zoppy contra o esperado do mês. Use quando o usuário pedir "análise de hoje", "análise diária", "como estão os funis", "como estamos no mês", "farol dos funis", "confere a atribuição no Twenty", "estamos no ritmo da previsão?". Olha o mês, cada semana (segunda a domingo), os últimos 7 e os últimos 3 dias, para separar oscilação de problema real. Compara o realizado (Meta pelo banco + resultado do Twenty) com a previsão do mês na planilha Google, dá o farol S/H/T de cada funil, registra irregularidades de atribuição, mostra hook, hold e onde cada funil quebra, levanta os alertas de rotina e fecha com os 3 problemas do dia. Só lê dados, não mexe em campanha.
---

# analise-diaria

SKILL: `analise-diaria` · PROJETO: Mentalista (passo 1 do MASP: identificar o problema) · Contexto da operação em `references/contexto-operacao.md`.

**O que entrega:** um relatório do dia, sempre no mesmo formato, comparando cada funil com a previsão do mês em **quatro recortes de tempo** (mês, semanas, últimos 7 dias, últimos 3 dias). Só leitura: nada aqui cria, edita ou pausa campanha.

**Todas as contas são feitas pelo script `scripts/calcula.py`.** A IA busca os dados, salva e roda o script. Não refazer soma nem taxa de cabeça.

---

## 00 — Regras de ouro

- Resultados do CRM atual vêm do [Twenty](../twenty-deals/SKILL.md). A entrega (investimento, impressões, cliques, CPM, CTR, hook, hold e frequência) vem do Meta. O histórico anterior à migração usa a fonte original identificada.
- **Os funis não são fixos.** Funis são pausados e lançados o tempo todo. **Quem manda são as campanhas que gastaram no período e a nomenclatura delas**: o funil é a tag que vem depois de CBO/ABO no nome, e só entra na análise de aquisição a campanha com intenção `[ACQ]`. Nunca usar lista fixa de IDs.
- **Nenhum recorte é verdade absoluta.** Um funil só é "problema" quando o mês e as janelas recentes concordam. Ruim só nos 3 dias = oscilação, observar. Ruim no mês, na semana e nos 7 dias = problema real.
- **Período padrão:** do dia 1º até **ontem** (hoje está incompleto). Se o usuário pedir outro corte, usar o dele e dizer qual foi.
- **Coorte pela criação no Twenty.** A data de entrada comprova a etapa. Os leads são registros do CRM, com recorte em Brasília.
- **RA atrasa.** Lead dos últimos 2–3 dias ainda não foi agendado: nas janelas curtas, ler CPMQL e CPL, não CPRA.
- **Amostra pequena:** com menos de 3 RA o CPRA é frágil; dizer isso.
- Mostrar sempre o **ID** junto do nome da campanha.

---

## 01 — A previsão do mês (planilha Google)

O esperado de cada funil fica numa planilha Google Sheets. **Onde ela está e como ler fica em `config.json`** (pasta desta skill):

| Chave | Hoje |
|---|---|
| `planilha_nome` / `planilha_key` | "Análise TP Junho" |
| `aba` | `Previsão {mes}` (ex.: Previsão Novembro) |
| `bloco` | `OQT` (o que eu quero ter). `OT` = o que eu tenho |
| `titulo_bloco` | `{MES} - {bloco}` (ex.: NOVEMBRO - OQT, na coluna A) |
| `prefixo_funil` | `{bloco} - ` (ex.: OQT - NUVEMSHOP) |
| `conta_servico` | chave da conta de serviço Google (só leitura) |

O script `scripts/esperado.py` lê esse bloco e devolve, por funil, o mês inteiro, as taxas planejadas, os custos-alvo (CPM, CPL, CPMQL, CPRA, CPA, CPR), a nota de estratégia do funil e a nota geral do mês. O `calcula.py` já chama ele sozinho.

**Se a planilha mudar** (outro arquivo, outra aba, outro nome de bloco): pedir o link/nome novo ao usuário e **atualizar só o `config.json`**. Se o **formato** mudar (o bloco não segue mais o desenho "título na coluna A, blocos `OQT - FUNIL` com Investimento…Vendas, TM e NMRR em linhas"), ler a aba nova, mostrar ao usuário como ela está e ajustar o `esperado.py`. Até lá, seguir sem previsão (só farol S/H/T) e avisar.

---

## 02 — Passo a passo

**1. Gerar as consultas** (já com as datas de cada janela):

    python -X utf8 "<PASTA DESTA SKILL>/scripts/calcula.py" consultas --ate <ontem AAAA-MM-DD> --crm twenty

`<PASTA DESTA SKILL>` é a pasta deste SKILL.md.

**2. Rodar e salvar** numa pasta de dados nova (no scratchpad, ex.: `dados-AAAA-MM-DD/`):

| Consulta | Onde roda | Salvar como |
|---|---|---|
| META | `zoppy_postgres` (query) | `meta.json` — o resultado **exatamente como voltou** (é uma linha só, compactada) |
| ADS | `zoppy_postgres` (query) | `ads.json` — idem |
| Leads, MQL, SQL, RA, RR, vendas e receita | Comando Twenty impresso em `consultas` | Sete arquivos TSV e `crm-fonte.json` na mesma pasta do relatório |

- As consultas do banco já vêm **compactadas** (cabeçalho e linhas num texto só, dentro de `[{"dados": "..."}]`). Salvar o resultado inteiro, sem transcrever nem reformatar: o script lê assim.
- A coleta Twenty usa limites em Brasília e separa novos de importados. Se o mês, as semanas ou as janelas recentes atravessarem a migração sem cobertura comparável, entregue a cascata do intervalo coberto. Para reconstruir uma edição histórica, use `--crm hubspot` com a fonte histórica e salve em outra pasta.
- A coleta deixa somente cabeçalho no TSV de uma etapa efetivamente zerada. Um arquivo ausente é uma coleta incompleta.
- Junte a fonte de mídia e o CRM no mesmo recorte de dias completos.

**3. Rodar o relatório:**

    python -X utf8 "<PASTA DESTA SKILL>/scripts/calcula.py" relatorio --ate <ontem> --dados <pasta de dados>

**4. Entregar:** mostrar o relatório que o script imprimiu e, no fim, escrever a seção **"Os 3 problemas do dia"** (seção 04).

---

## 03 — O que o relatório traz (feito pelo script)

**Janelas:** Mês (dia 1 até ontem) · cada **semana de segunda a domingo** (a primeira pode começar no mês anterior e vem marcada "cruza o mês"; a atual vem "em andamento") · **Últimos 7 dias** · **Últimos 3 dias**. Em cada janela, o esperado é a previsão do mês proporcional aos dias da janela. **Funil que estreou dentro do mês** (primeiro dia de gasto depois do dia 1º, coluna `primeiro_dia_gasto` da consulta META): o mês planejado se espalha só pelos dias entre a estreia e o fim do mês, e as janelas antes da estreia ficam sem esperado. Com menos de 7 dias de gasto, a leitura diz "funil novo: cedo para chamar de estrutural".

1. **Farol dos funis (mês):** verba, leads, MQL e RA (realizado / esperado), CPRA, CPRA-alvo do funil, farol do mês, dos 7 e dos 3 dias e a **leitura de oscilação**:
   - *oscilação recente*: só os 3 dias pioraram (mais de 25% no CPMQL ou CPL contra o mês). Observar antes de agir;
   - *piorando há uma semana*: 7 e 3 dias pioraram;
   - *estrutural*: ruim no mês e nas janelas recentes;
   - *melhorando* / *estável contra o mês*. Quando o mês não está 🔴 mas os 7 e os 3 dias estão, a leitura acrescenta "mas acima do alvo nos 7 e nos 3 dias" (comparar só com o próprio mês esconde que o mês já está fora do alvo).

   ⚠️ **Os limites de oscilação (25% e 20%) são provisórios.** O usuário ainda vai definir a régua de oscilação de cada métrica; quando ele passar, trocar no `calcula.py` (função `leitura` e bloco de alertas) e nesta seção.
**Irregularidades ao final:** gasto sem leads registrados, UTMs incompletas ou conciliadas, etapas sem datas e campanhas fora do escopo.
3. **Cada funil por janela:** tabela com verba, CPM, CTR, **hook rate** (vídeo 3s ÷ impressões), **hold rate** (75% ÷ 3s), leads, CPL, MQL, CPMQL, RA, CPRA e farol, mais a **ponta suspeita** do mês (a taxa da cascata mais abaixo do plano; etapas com menos de 5 na base ficam de fora).
4. **Alertas de rotina:** mais de 7 dias sem anúncio novo · menos de 2 anúncios novos em 5 dias · CPM dos 3 dias 20% acima do mês · hook, hold ou CTR dos 3 dias 20% abaixo do mês · frequência subindo com CTR caindo.
5. **Candidatos** aos problemas do dia, ordenados pelo farol.

**Farol S/H/T (pelo CPRA):** S até R$ 500 · H R$ 500–700 · T acima de R$ 700. Sem RA: gastou mais de R$ 700 → T; entre R$ 500 e 700 → H; menos → cedo.

**Farol com \* (janelas recentes):** nos últimos 7 e 3 dias e na semana em andamento, o RA ainda não amadureceu, então o farol é pelo **CPMQL contra o CPMQL-alvo do funil** na previsão, nas mesmas proporções do farol oficial: S até 0,8× o alvo · H até 1,1× · T acima. Sem previsão do mês, volta a ser pelo CPRA (sem \*). ⚠️ Proporção provisória, entra na régua de oscilação do usuário.

**Três dias sem resultado nem sempre é piora:** se o esperado para 3 dias era menos de 2 (MQL ou leads), a leitura diz "volume baixo demais para concluir".

---

## 04 — Os 3 problemas do dia (a IA escreve)

A partir dos candidatos, escolher **até 3** e escrever, para cada um:

`<Funil> — <o que está fora> — o que as janelas dizem (oscilação ou consistente) — ponta suspeita — próximo passo`

- Priorizar: (1) funil gastando sem gerar lead (pode ser rastreio/formulário quebrado: conferir antes de qualquer otimização); (2) problema **consistente** em mês + 7d + 3d; (3) piora que já dura uma semana. Oscilação só de 3 dias entra como "observar".
- Ligar com a **nota do plano** do funil quando ela já previa o problema (ex.: "Conversão de LP").
- Lembrar o dilema **CPM × CTR × %LP**: CPM mais alto tem vindo com CTR mais alto; antes de culpar o leilão, olhar CPC e CPL.
- **Não montar plano de ação aqui.** O próximo passo de cada problema é a skill `diagnostico-funil` (achar a causa) e, depois dela, a `plano-de-acao`.
- **Apontar também um funil bom**, se houver (🟢 no mês e nas janelas recentes, ou a melhor ponta acima do plano): ele vai para a `diagnostico-funil` no modo sucesso, para descobrir o que replicar.
- Se houver ações com data de verificar vencida, lembrar em uma linha (skill `verificacao-acoes`).

---

## 05 — Limitações (dizer no fim, em uma linha)

- **%LP e Lead/LP:** o banco não tem page views. Use a API da conta em `META_AD_ACCOUNT_ID` e leia `landing_page_view` em `actions` do endpoint `insights`. O script do `gestor-trafego` usa `META_ACCESS_TOKEN`.
- **Frequência** é aproximada (o banco soma o alcance diário).
- **Hook e hold da campanha** misturam vídeo e estático; conclusão de criativo é por anúncio.

---

## 06 — Se der errado

| Problema | O que fazer |
|---|---|
| `zoppy_postgres` não responde (timeout 5432) | IP da máquina não liberado no RDS. Informar a lacuna de mídia e seguir com o recorte confirmado no CRM |
| Banco sem o dia de ontem | Avisar ("banco atualizado até <data>") e rodar com `--ate` no último dia disponível |
| Erro da previsão (aba, chave, gspread) | O relatório sai sem esperado; avisar e ver a seção 01 |
| Campanha sem nomenclatura padrão | Aparece em "fora da análise de aquisição"; avisar o usuário para corrigir o nome |
| Cobertura insuficiente no Twenty | Identifique as datas cobertas. Mostre o recorte validado separado do histórico. |
