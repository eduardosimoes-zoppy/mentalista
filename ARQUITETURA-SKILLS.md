# ARQUITETURA DAS SKILLS — Projeto Mentalista

A skill `mentalista` conduz a análise e o `gestor-trafego` encaminha a execução para as três skills de gestão do Meta Ads. Todas ficam em `skills/`.

| Skill | Passo do método | O que entrega | Pedido típico |
|---|---|---|---|
| `mentalista` (mãe) | — | Identifica o pedido, chama a filha e conduz o ciclo completo | "analisa meu dia", "roda o ciclo" |
| `analise-diaria` | 1. Identificar | Entrega Meta e resultado do Twenty por funil, em 4 recortes (mês, semanas seg–dom, 7 e 3 dias), contra a previsão do mês: farol S/H/T, conferência, hook e hold, ponta suspeita, alertas e os 3 problemas do dia | "análise de hoje", "como estão os funis?" |
| `diagnostico-funil` | 2 e 3. Desdobrar e achar a causa | Um funil por vez. 🔴 problema: onde quebrou, em qual criativo, quando e por quê. 🟢 sucesso: o que funciona e hipóteses de replicação. 🟡 hold: os dois | "por que o Plano piorou?", "o que está funcionando no Nuvemshop?" |
| `analise-criativa` | 3. Investigar a causa qualitativa | Checklist de criativos, roteiros, copy e LP, ligado às métricas do funil | "analisa a copy e a LP" |
| `plano-de-acao` | 4. Plano | Todas as ações possíveis, com tipo, quem executa, tempo e **quanto melhora** (CPMQL, CPRA e reuniões: hoje → meio caminho → no plano). Registra as escolhidas | "monta o plano", "como replico?" |
| `gestor-trafego` | 5. Executar | Sobe, edita e pausa no Meta, sempre com OK e sem publicar | "sobe o ad", "pausa o 668.1" |
| `verificacao-acoes` | 6, 7 e 8. Verificar, corrigir, padronizar | Antes × depois de cada ação, veredito, desvio, ação corretiva e aprendizado registrado | "funcionou?", "o que tem para verificar?" |
| `twenty-deals` | Coleta do CRM | Consulta leads e negócios e fornece a cascata agregada, com cobertura e irregularidades | "quantas reuniões foram agendadas?", "puxa o funil" |

## Como as peças se ligam

```
analise-diaria ──► diagnostico-funil ──► plano-de-acao ──► gestor-trafego ──► verificacao-acoes
   (farol,            (causa ou o            (ações, tempo,      (executa          (antes × depois,
  3 problemas)       que funciona)          quanto melhora)      com OK)           aprendizado)
        ▲                                         │                                      │
        └──────────────── registro/acoes.csv e aprendizados.md ◄─────────────────────────┘
```

- **Dados do Meta** no banco `mkt_metrics` (MCP `zoppy_postgres`). **Resultado atual** no Twenty, com o histórico identificado pela fonte correspondente. **Previsão do mês** na planilha Google (configurada em `skills/analise-diaria/config.local.json`).
- **Contas:** sempre pelos scripts de cada skill (`calcula.py`, `diagnostico.py`, `plano.py`, `verifica.py`). As consultas do banco voltam compactadas e são lidas pelo `dados.py` da `analise-diaria`, que as outras skills reaproveitam.
- **Registro das ações:** pasta `registro/` deste projeto (`acoes.csv` e `aprendizados.md`), configurável em `skills/plano-de-acao/config.local.json`. Ela é criada na primeira ação registrada.
- **Catálogo de ações:** `plano-de-acao/catalogo.json`.

O [coletor compartilhado do Twenty](skills/twenty-deals/SKILL.md) gera os TSVs para análise diária, diagnóstico, simulação e verificação. O manifesto de cobertura registra o período e a fonte da coleta para preservar comparações válidas. A métrica de captação dos formulários usa os mesmos leads registrados no Twenty.

## O que ainda é provisório (esperando a sua régua)

| Item | Onde está | Valor de hoje |
|---|---|---|
| Limite de oscilação na leitura dos funis | `analise-diaria` (`calcula.py`) | 25% no CPMQL/CPL |
| Farol das janelas recentes (com \*) | `analise-diaria` (`calcula.py`) | pelo CPMQL: S até 0,8× o alvo do funil, H até 1,1× |
| Limite dos alertas de 3 dias | `analise-diaria` (`calcula.py`) | 20% em CPM, hook, hold, CTR |
| Limite para dizer que uma ação "mexeu" | `verificacao-acoes` (`verifica.py`) | ±10% |
| Tempos de fazer e de verificar cada ação | `plano-de-acao/catalogo.json` | 0 a 3 dias para fazer; 1 a 14 para verificar |
| Vencedor, promissor, verba sem MQL, centralizada | `diagnostico-funil` | 2+ MQL abaixo do alvo · 1 MQL barato · 10% da verba · 70% da verba |
| Meta do CPR | contexto | a definir |

## O que falta

- **Acesso à Marketing API do Meta** (`META_AD_ACCOUNT_ID` e `META_ACCESS_TOKEN`): libera %LP, page views e hook/hold por anúncio.
- **Onde guardar as ações:** hoje no registro local; decidir como espelhar na base ⚡ Ações do Notion.
- **Página das skills no Notion** (como foi feito com as do gestor de tráfego).
