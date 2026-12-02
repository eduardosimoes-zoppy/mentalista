---
name: diagnostico-funil
description: Diagnóstico de UM funil do Meta Ads da Zoppy, nos dois sentidos. Funil ruim (🔴/🟡) - vai do sintoma até a causa - qual ponta da cascata quebrou (CPM, CTR, lead/clique, MQL/lead, RA/MQL), em qual criativo e em qual dia, e por quê. Funil bom (🟢) - mostra o que está funcionando (criativos vencedores, formato, ângulo, mensagem, tipo, pontas acima do plano) e levanta hipóteses de replicação. Use quando o usuário pedir "por que o funil X piorou?", "diagnostica o Plano", "o que está acontecendo com o Comunidade?", "o que está funcionando no Nuvemshop?", "o que dá para replicar?", ou depois da analise-diaria para aprofundar um dos 3 problemas do dia. Só lê dados.
---

# diagnostico-funil

SKILL: `diagnostico-funil` · PROJETO: Mentalista (passos 2 e 3 do MASP: desdobrar o problema e achar a causa) · Contexto em `../analise-diaria/references/contexto-operacao.md`.

**O que entrega:** o diagnóstico de **um funil por vez**, em um de três modos, escolhido sozinho pelo farol do funil no mês:

| Farol do mês (CPRA) | Modo | Pergunta que responde |
|---|---|---|
| 🔴 T (acima de R$ 700, ou sem RA com mais de R$ 700 gastos) | **Problema** | Onde quebrou, em qual criativo, quando e por quê? |
| 🟡 H (R$ 500–700) | **Hold** (os dois) | O que está segurando o funil **e** o que está funcionando? |
| 🟢 S (até R$ 500) | **Sucesso** | O que está funcionando e como replicar? |

O usuário pode forçar o modo ("o que está funcionando no Plano?" = sucesso, mesmo com farol ruim). **Funil bom também é diagnosticado**: o objetivo é descobrir o que funciona para replicar com novos testes.

Só leitura. Nada aqui cria, edita ou pausa campanha. **Todas as contas são do script `scripts/diagnostico.py`**; não refazer de cabeça.

---

## 00 — Regras de ouro

- O [Twenty](../twenty-deals/SKILL.md) dá o resultado comercial atual. O Meta dá a entrega. Preserve a distinção entre leads registrados e envios.
- **Criativo = código** (`197.1`), somando todos os IDs de anúncio do mesmo criativo. O Twenty pode trazer o nome do anúncio em `utmTarget`. Verifique os identificadores de anúncio disponíveis e separe criativos sem atribuição.
- **Os atributos do criativo vêm da nomenclatura** `[CÓDIGO.VERSÃO][LEVA][FUNIL][FORMATO][ÂNGULO][MENSAGEM][TIPO]`. O formato é reconhecido quando o 4º campo vem em MAIÚSCULAS (ex.: `TALKING HEAD`, `LO-FI`); o ângulo, quando o nome tem os 7 campos. Anúncio na nomenclatura antiga não tem formato/ângulo: aparece "—".
- **RA atrasa**: a decomposição usa CPMQL; o RA dos últimos dias ainda não amadureceu.
- **Amostra pequena**: 1 MQL não é vencedor, é **promissor** (vale testar com mais verba). Vencedor = 2+ MQL abaixo do CPMQL-alvo do funil.
- Gasto sem lead por 2+ dias seguidos: **antes de qualquer otimização, conferir rastreio, formulário e página** (pode não ser o anúncio).

---

## 01 — Passo a passo

**1. Achar as campanhas do funil.** Pela nomenclatura (tag depois de CBO/ABO, intenção `[ACQ]`), entre as campanhas que gastaram no mês. Se a `analise-diaria` já rodou hoje, os IDs estão lá.

**2. Gerar as consultas:**

    python -X utf8 "<PASTA DESTA SKILL>/scripts/diagnostico.py" consultas --ate <ontem> --ids <ID1>[,<ID2>] --crm twenty

**3. Rodar e salvar** numa pasta de dados nova (scratchpad, ex.: `diag-<funil>-AAAA-MM-DD/`):

| Consulta | Onde roda | Salvar como |
|---|---|---|
| DIA | `zoppy_postgres` | `dia.json` — o resultado exatamente como voltou (uma linha compactada) |
| ADS | `zoppy_postgres` | `ads.json` — idem (só anúncios com R$ 1 ou mais de gasto na janela) |
| Leads, MQL, SQL, RA, RR, vendas e receita | Comando Twenty impresso em `consultas` | TSV por etapa e `crm-fonte.json` |

Linhas com valor 0 podem ficar de fora; nada mais muda. "Showing X of Y" com X < Y = refazer com `LIMIT` maior.

**4. Rodar o diagnóstico:**

    python -X utf8 "<PASTA DESTA SKILL>/scripts/diagnostico.py" relatorio --ate <ontem> --funil <FUNIL> --dados <pasta> [--modo problema|sucesso|hold]

**Guardar a pasta de dados**: a skill `plano-de-acao` usa a mesma pasta para simular quanto o funil melhora.

**5. Entregar** o que o script imprimiu e **fechar com a seção 03** (a IA escreve).

---

## 02 — O que o script traz

1. **Árvore do resultado** — Plano × Mês × 7 dias anteriores × Últimos 7 dias, em cada ponta: CPM, CTR, hook, hold, lead/clique, MQL/lead, RA/MQL, CPL, CPMQL, CPRA. E a **decomposição**: quanto cada ponta, sozinha, mexeu no CPMQL (plano → mês e semana anterior → última semana).
2. **Criativos (por código)** — verba e % da verba, CTR, CPC, leads, CPL, MQL, CPMQL, RA, CPRA, com marcas:
   - 🏆 **vencedor**: 2+ MQL abaixo do CPMQL-alvo;
   - 👀 **promissor**: 1 MQL barato, vale testar com mais verba;
   - 🕳️ **verba sem MQL**: 10% ou mais da verba e nenhum MQL;
   - 🆕 **novo**: estreou nos últimos 7 dias;
   - **parou DD/MM**;
   - **sem gasto no mês**: anúncio antigo que ainda gera lead.

   Mais o alerta de **campanha centralizada** (um anúncio com 70% ou mais da verba).
3. **O que funciona por atributo** — tipo (vídeo/estático/carrossel), formato e ângulo: verba, leads, MQL, CPMQL, RA.
4. **Quando** — os últimos 14 dias, dia a dia (verba, CPM, CTR, hook, leads, MQL, RA), marcando dia que gastou sem lead e sequência de dias sem lead.
5. **Pistas** — hipóteses por ponta que piorou; **criativo que trazia a maior parte dos leads e parou de gastar** (antes × depois); criativos que consomem verba sem MQL; vencedores, promissores e pontas acima do plano.

---

## 03 — Como fechar (a IA escreve)

**Modo problema (e a parte "segurando" do hold): o porquê, em 5 porquês curtos, ancorado nos números.**

```
Problema: <indicador fora> (<real> vs <plano>)
1. Por quê? <a ponta que mais pesou na decomposição>
2. Por quê? <onde: criativo/dia que explica>
3. Por quê? <o que mudou: criativo parou, verba migrou, CPM subiu, página…>
4. Por quê? <causa provável>
5. Causa raiz: <uma frase> · Confiança: alta/média/baixa · O que confirmaria: <dado ou checagem>
```

- A causa precisa estar **nos dados** do relatório. Se for hipótese, dizer "hipótese" e o que confirmaria.
- Se houver dias seguidos sem lead, a primeira checagem é rastreio/formulário/página, mesmo que o criativo pareça a causa.
- **Ponta quebrada em CTR, Lead/clique ou MQL/Lead → chamar a `analise-criativa`** (copy, arte, LP e casamento anúncio × LP) para o porquê qualitativo. Passar a ela os criativos que convertem e os 🕳️ do mesmo funil, com os números da tabela de criativos.
- **Se a pista "criativo que trazia os leads parou" aparecer, olhar o histórico de atividades da conta antes de fechar.** Usar `ads_account_get_activity_logs` (MCP do Meta, só leitura), conta configurada em `META_AD_ACCOUNT_ID`, do dia anterior ao último gasto até o dia seguinte, com `limit` alto. Filtrar pelo nome do anúncio, que costuma vir num arquivo grande: ler com python. Dizer o que foi: **pausa manual** (status Active → Inactive feito por usuário), **reprovação** (Ad Review) ou **a CBO tirou a verba** (nenhuma mudança de status). Se foi pausa, usar a comparação que o script já traz (ele × resto do funil) para dizer se ele ainda era o melhor do funil. Era o melhor → a ação é reativar ou subir a .2. Ruim também contra o resto → não reativar; o problema é o que herdou a verba.

**Modo sucesso (e a parte "funcionando" do hold): o que replicar.**

```
O que está funcionando: <criativo(s), atributo(s), ponta(s)> — com os números
Por que provavelmente funciona: <mensagem, formato, ângulo, público que atrai>
Hipóteses de replicação (cada uma = um teste):
- <nova versão do vencedor (.2), mudando UMA coisa>
- <mesmo ângulo/mensagem em outro formato ou tipo>
- <mesma peça adaptada para outro funil com público parecido>
- <mais verba no promissor / escala do funil, se o farol segue 🟢 nos 7 dias>
```

- Cada hipótese tem que dizer **o que muda** e **qual métrica deve mexer**.
- **Não montar o plano aqui** (tempo, prazo, quanto melhora). Isso é da skill `plano-de-acao`.

---

## 04 — Limitações (dizer no fim, em uma linha)

- **Hook e hold por anúncio** e **%LP** não estão no banco (precisam da API do Meta com `META_ACCESS_TOKEN`). Hook/hold do funil é da campanha e mistura vídeo e estático.
- A semana que cruza o mês usa a previsão deste mês.
- Atributo "—" = anúncio na nomenclatura antiga.

## 05 — Se der errado

| Problema | O que fazer |
|---|---|
| Funil com mais de uma campanha | `--ids` com todos os IDs; na coleta Twenty, passe todos os IDs em `-Campanha` no mesmo comando |
| Sem previsão do mês | O script compara só entre janelas e avisa |
| Banco fora do ar | Avisar; sem `dia.json`/`ads.json` o diagnóstico não roda |
| Janela sem cobertura comparável no CRM | Entregue as métricas do recorte coberto e qualifique o que ficou pendente. |
