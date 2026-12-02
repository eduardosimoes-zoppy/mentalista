---
name: verificacao-acoes
description: Verifica se as ações do plano funcionaram, nos funis do Meta Ads da Zoppy. Compara antes × depois de cada ação registrada (CPM, CTR, hook, hold, lead/clique, MQL/lead, CPL, CPMQL, CPRA, volume), diz se funcionou, funcionou em parte, não funcionou ou se é cedo, analisa o desvio contra o esperado, propõe a correção e escreve o aprendizado para virar padrão. Use quando o usuário pedir "as ações funcionaram?", "verifica a ação X", "o que tem para verificar hoje?", "deu certo o anúncio que subi?", "fecha o ciclo do funil X", "quais ações estão pendentes?". Só lê dados e atualiza o registro de ações.
---

# verificacao-acoes

SKILL: `verificacao-acoes` · PROJETO: Mentalista (passos 6, 7 e 8 do MASP: verificar, corrigir o desvio e padronizar) · Contexto em `../analise-diaria/references/contexto-operacao.md`.

**O que entrega:** para cada ação executada, o **antes × depois**, um **veredito**, a **análise do desvio** (por que ficou diferente do esperado e o que fazer) e o **aprendizado** registrado. Fecha o ciclo aberto pela `plano-de-acao`.

Lê o registro da `plano-de-acao` (`acoes.csv`, na pasta definida em `../plano-de-acao/config.json`). Não mexe em campanha.

---

## 00 — Regras de ouro

- **Só se verifica o que foi executado.** Ação planejada com prazo vencido: perguntar ao usuário se foi feita (marcar como executada, com a data real) ou se é para descartar.
- **Respeitar a data de verificar.** Antes de 3 dias completos depois da execução, o veredito é "cedo demais". RA demora mais: ação que mira RA/MQL ou CPRA só fecha com o RA maduro.
- **Uma ação raramente age sozinha.** Sempre olhar: outras ações no mesmo funil no período (o script lista), mudança de verba entre as janelas (o script avisa a partir de 20%) e o que a `analise-diaria` mostrou no período.
- **Volume pequeno engana.** Com menos de 5 MQL numa das janelas, dizer que a oscilação normal pode explicar a variação. Não declarar vitória nem derrota em cima de 1 ou 2 MQL.
- **Ponta que melhora sem o resultado acompanhar não é sucesso.** Ex.: CPL caiu e o CPMQL piorou = lead mais barato e menos qualificado. O veredito é "parcial".
- Use o [Twenty](../twenty-deals/SKILL.md) para resultados atuais. Para antes × depois, mantenha a mesma fonte, o mesmo critério de captação e janelas comparáveis. Se a ação cruzar a migração, registre a limitação e evite atribuir a diferença à ação.
- **Todo fechamento gera aprendizado**, inclusive (e principalmente) quando não funcionou.

---

## 01 — Passo a passo

**1. Ver o que há para verificar:**

    python -X utf8 "<PASTA DESTA SKILL>/scripts/verifica.py" pendentes --hoje <hoje>

Traz quatro listas: prontas para verificar · executadas aguardando a data · planejadas com prazo vencido · planejadas no prazo. Mostrar ao usuário e resolver as vencidas com ele.

**2. Para cada ação pronta, gerar as consultas:**

    python -X utf8 "<PASTA DESTA SKILL>/scripts/verifica.py" consultas --id <A-0001> --hoje <hoje> [--dias 7] --crm twenty

Janelas: **antes** = os 7 dias antes do dia da execução; **depois** = do dia seguinte até 7 dias (ou até ontem). O dia da execução fica de fora.

**3. Rodar e salvar** numa pasta de dados nova (scratchpad, ex.: `verif-<id>/`): DIA no `zoppy_postgres` → `dia.json` (o resultado exatamente como voltou, uma linha compactada); rode o comando Twenty indicado para salvar os TSV de CRM e `crm-fonte.json` na mesma pasta. Lead inclui Medium Touch e No Touch. RA vem de Negócios · Sales.

**4. Rodar a verificação:**

    python -X utf8 "<PASTA DESTA SKILL>/scripts/verifica.py" relatorio --id <A-0001> --dados <pasta> --hoje <hoje>

O script devolve a tabela antes × depois de todas as métricas (a métrica-alvo da ação marcada), os avisos (outras ações no período, mudança de verba, amostra pequena, RA sem amadurecer) e um **veredito sugerido**: funcionou · parcial · sem efeito claro · piorou · cedo demais · inconclusivo.

**5. Fechar a análise** (a IA escreve, seção 02) e mostrar ao usuário.

**6. Com o OK do usuário, registrar o fechamento:**

    python -X utf8 "<pasta plano-de-acao>/scripts/registro.py" fecha --id <A-0001> --resultado <funcionou|parcial|nao_funcionou|inconclusivo> --depois "<valor da métrica depois>" --aprendizado "<texto>" --data <hoje>

Isso marca a ação como verificada e acrescenta o aprendizado em `aprendizados.md` (mesma pasta do registro). "Cedo demais" não fecha: fica para a próxima verificação. O script só fecha ação que está como **executada**.

---

## 02 — Como fechar (a IA escreve)

```
# Verificação — <ID> · <FUNIL> · <ação>

Resultado: 🟢 funcionou / 🟡 parcial / 🔴 não funcionou / ⚪ inconclusivo / ⏳ cedo demais
Métrica-alvo: <métrica> — antes <x> → esperado <y> → ficou <z>
Resultado do funil no período: CPMQL <antes → depois> · volume <leads · MQL · RA antes → depois>

## O que aconteceu
<2 a 4 linhas, com os números da tabela: o que mexeu, o que não mexeu, e o que mais mudou no período>

## Desvio (passo 7)
<Se ficou diferente do esperado: por quê (hipótese ancorada nos dados) e a ação corretiva proposta.
 Se funcionou: o que manter e se dá para repetir em outro funil.>

## Aprendizado (passo 8)
<1 ou 2 frases, no formato de regra: "Quando <situação>, <fazer/não fazer>, porque <o que os dados mostraram>.">

## Próximo passo
<nova ação para o plano-de-acao, replicar em outro funil, ou encerrar>
```

- O veredito do script é **sugestão**: conferir com os avisos antes de assumir. Pode discordar do script, dizendo por quê.
- **Aprendizado em formato de regra**, curto, para entrar na página APRENDIZADOS do Notion. Não repetir aprendizado que já está no `aprendizados.md` ou no contexto: se confirmou um existente, dizer "confirma: …".
- **Ação corretiva ou replicação** vira nova ação pela skill `plano-de-acao` (não executar daqui).
- Quando um aprendizado mudar uma regra das skills (um limite, um tempo do catálogo, um alerta), **avisar o usuário e propor a atualização** da skill correspondente.

---

## 03 — Limitações

- **Antes × depois não é teste controlado**: a comparação mostra o que mudou junto com a ação, não prova que foi ela. Por isso os avisos de outras ações, verba e volume.
- O limite de ±10% para dizer que "mexeu" é provisório, até o usuário definir a régua de oscilação de cada métrica.
- Mede o **funil (campanha) inteiro**, não o anúncio. Para ação de criativo, complementar com o `diagnostico-funil` (criativos por código) se precisar ver o anúncio em si.
- Ação sem `campanha_id` no registro não pode ser medida.
- Hook/hold por anúncio e %LP dependem da API do Meta (token).
