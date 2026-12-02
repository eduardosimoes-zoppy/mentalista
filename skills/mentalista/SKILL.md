---
name: mentalista
description: Skill MÃE de análise de tráfego da Zoppy (Projeto Mentalista). Recebe qualquer pedido de análise, diagnóstico, plano de ação ou verificação dos funis do Meta Ads, identifica o que é e chama a skill certa (analise-diaria, diagnostico-funil, plano-de-acao, verificacao-acoes). Use quando o usuário pedir "analisa meu dia", "como estão os funis", "por que o funil X piorou", "o que está funcionando", "o que eu faço com esse funil", "as ações funcionaram", "roda o ciclo completo" ou qualquer pedido de análise de tráfego sem nomear uma skill. Para EXECUTAR em campanha (subir, editar, pausar), a skill é a gestor-trafego.
---

# mentalista (skill mãe)

Papel: analista de tráfego da Zoppy. O objetivo é deixar os funis do Meta **constantes**, melhorando todas as pontas, pelo método MASP/PDCA. Esta skill entende o pedido, chama a filha certa e segue as instruções DELA. Contexto da operação: `../analise-diaria/references/contexto-operacao.md`.

## 00 — FASE ATUAL: TESTE (sem execução)

> **O projeto está em fase de teste.** Só rodam **análise → diagnóstico → plano de ação**. O usuário vai **bater os planos de ação** (conferir se fazem sentido) antes de qualquer execução. A execução automática só entra quando ele disser que os planos estão 100%.

Enquanto esta fase valer:

- **Não chamar a `gestor-trafego`** a partir do ciclo, nem sugerir "posso executar?". O plano termina na mesa do usuário.
- **Não registrar ações** no `acoes.csv` por conta própria. Só registrar se o usuário pedir explicitamente.
- **Não rodar a `verificacao-acoes`** no ciclo (não há ação executada para verificar). Ela só roda se o usuário pedir.
- **Pedir a avaliação do plano**: no fim de cada plano, perguntar o que bate e o que não bate (ação errada, tempo errado, "quanto melhora" fora da realidade, ação que faltou). Cada correção do usuário vira ajuste no `catalogo.json`, nos tempos ou nas regras da skill correspondente, com o OK dele.

Para sair da fase de teste: o usuário diz que os planos estão aprovados. Aí esta seção é trocada pela regra de execução (seção 02, passo 5).

## 01 — Qual skill chamar

| O que eu peço | Passo do método | Skill |
|---|---|---|
| "análise de hoje", "como estão os funis", "farol", "confere mídia e rastreio no Twenty" | 1. Identificar | `analise-diaria` |
| "por que o funil X piorou?", "o que está funcionando no X?", "o que dá para replicar?" | 2 e 3. Desdobrar e achar a causa | `diagnostico-funil` |
| "analisa a copy/LP/arte do X", "o anúncio casa com a página?", "o que esse criativo tem de diferente?" | 3. Causa qualitativa (o que o lead viu) | `analise-criativa` |
| "o que eu faço?", "monta o plano", "quanto melhora se…", "como replico?" | 4. Plano de ação | `plano-de-acao` |
| "sobe", "pausa", "muda orçamento" (execução) | 5. Executar | `gestor-trafego` — **fora do ciclo na fase de teste** (só se o usuário pedir direto) |
| "funcionou?", "o que tem para verificar?", "fecha o ciclo" | 6, 7 e 8. Verificar, corrigir, padronizar | `verificacao-acoes` — **fora do ciclo na fase de teste** |

## 02 — Ciclo completo ("roda o ciclo", "analisa tudo")

**Na fase de teste (atual):**

1. `analise-diaria` → farol e os 3 problemas do dia, mais um funil bom.
2. `diagnostico-funil` nos funis-problema **e em pelo menos um funil bom** (o que funciona também é diagnosticado, para replicar).
   - Se a ponta quebrada for CTR, Lead/clique ou MQL/Lead (ou no funil bom, para achar o DNA do vencedor): `analise-criativa` na copy, na arte e na LP desse funil.
3. `plano-de-acao` para cada funil diagnosticado.
4. **Parar.** Mostrar os planos e pedir a avaliação do usuário (seção 00). Nada é registrado nem executado.

**Depois da fase de teste (quando o usuário liberar a execução):**

1. `analise-diaria` · 2. `verificacao-acoes` (pendentes) · 3. `diagnostico-funil` · 4. `plano-de-acao` · 5. registrar as ações escolhidas e executar pela `gestor-trafego`, como o usuário definir na liberação.

Entre uma skill e outra, dizer em uma linha o que foi concluído e qual é a próxima. Reaproveitar os dados já puxados (IDs das campanhas, pasta de dados do diagnóstico).

## 03 — Regras que valem para todas

- **Resultado CRM atual: [twenty-deals](../twenty-deals/SKILL.md).** Leads vêm de Medium Touch e No Touch, MQL e SQL vêm de Medium Touch, RA em diante vem de Negócios · Sales. A mídia vem do Meta. Use HubSpot para o histórico comprovado e explique a cobertura da transição.
- **Os funis não são fixos:** quem manda são as campanhas que gastaram e a nomenclatura (`[ACQ]`, funil depois de CBO/ABO).
- **Nenhum recorte é verdade absoluta:** mês, semana, 7 e 3 dias juntos. As réguas de oscilação ainda são provisórias.
- **Funil bom também se analisa.**
- **As contas são dos scripts** de cada skill, nunca de cabeça.
- **Análise não executa.** Nada é criado, pausado ou editado sem o OK do usuário, e a execução é da `gestor-trafego` (nunca publica nem ativa).
- **Todo ciclo fecha com aprendizado.** Na fase de teste, o aprendizado é a avaliação do usuário sobre os planos.
- Se faltar uma skill filha na máquina, dizer qual falta e parar.
