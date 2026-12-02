---
name: plano-de-acao
description: Monta o plano de ação de um funil do Meta Ads da Zoppy a partir do diagnóstico. Traz TODAS as ações possíveis, cada uma com tipo (Impacto, Análise, Enabler, Padronização), quem executa, tempo para fazer, data de verificar e QUANTO melhora o funil (CPMQL, CPRA e reuniões a mais), simulado na árvore do funil. Vale para funil ruim (ações contra a causa) e para funil bom (testes de replicação do que funciona). Registra as ações escolhidas para a verificação depois. Use quando o usuário pedir "monta o plano de ação", "o que eu faço com esse funil?", "quais ações posso tomar?", "como replico o que deu certo?", "quanto melhora se eu arrumar X?", ou depois do diagnostico-funil. Não executa nada, a execução é da skill gestor-trafego.
---

# plano-de-acao

SKILL: `plano-de-acao` · PROJETO: Mentalista (passo 4 do MASP: plano de ação) · Contexto em `../analise-diaria/references/contexto-operacao.md`.

**O que entrega:** para um funil, a lista de todas as ações possíveis, com **tempo** e **quanto melhora**, e o registro das que o usuário escolher. Não executa: subir, pausar e editar é com a skill `gestor-trafego`, depois do OK.

**Entra depois do `diagnostico-funil`** e usa a mesma pasta de dados dele. Sem diagnóstico do funil, rodar o diagnóstico primeiro: plano sem causa é chute.

---

## 00 — Regras de ouro

- **Ação ataca causa.** Cada ação do plano aponta para uma causa ou um achado do diagnóstico (ponta abaixo do plano, criativo que parou, verba sem MQL, vencedor a replicar). Ação sem causa não entra.
- **Primeiro o que destrava.** Se o funil está gastando sem lead há 2 dias ou mais, as ações de **Rastreio** vêm antes de tudo: não adianta otimizar criativo se o lead não está chegando.
- **Análise antes de Impacto quando a causa é hipótese.** Se a confiança do diagnóstico é baixa, a primeira ação é de Análise (confirma a causa) e a de Impacto fica condicionada a ela.
- **Não pausar sem substituto.** Numa CBO, só pausar o criativo que traz a maior parte dos leads ou MQL quando outro anúncio do funil já trouxe MQL. Sem substituto, a verba vai para quem converte pior. Foi o que aconteceu no ciclo de 11/11: a pausa do 491.1, do 680.1 e do 186.1 em 05/11 zerou ou quase zerou os leads de 3 funis. "Ruim" se compara com o **resto do funil**, não só com o plano. Sem substituto, o plano é subir a versão .2 primeiro e pausar depois que ela tiver MQL. O script avisa quando isso acontece ("Não pausar sem substituto").
- **Uma mudança por vez no mesmo funil**, quando der. Duas ações de Impacto no mesmo dia no mesmo funil impedem saber qual funcionou; se forem juntas, dizer isso no plano.
- **"Quanto melhora" é simulação, não promessa.** Mostrar sempre a faixa "meio caminho → no plano" e a confiança. Com menos de 5 MQL no mês, dizer que é ordem de grandeza.
- **Funil bom também tem plano:** testes de replicação. Não mexer no que está no plano ou melhor.
- Tipos de ação (apresentação de KPIs):
  - **Impacto**: ataca uma causa identificada e mexe direto no indicador;
  - **Análise**: aprofunda o entendimento antes de agir;
  - **Enabler**: cria condição para performar melhor (ferramenta, automação, dado, rotina, alinhamento);
  - **Padronização**: documenta o que funcionou e vira regra.

---

Use o diagnóstico e os agregados do Twenty com a mesma janela. Se faltarem dados de qualificação, datas de etapa ou atribuição, proponha uma verificação de coleta ou rastreio antes de simular ganhos.

## 01 — Passo a passo

**1. Base numérica** (mesma pasta de dados do diagnóstico):

    python -X utf8 "<PASTA DESTA SKILL>/scripts/plano.py" simula --ate <ontem> --funil <FUNIL> --dados <pasta do diagnóstico> --hoje <hoje>

O script devolve:
1. **Quanto o funil melhora se cada ponta for corrigida**: uma ponta por vez, com CPMQL, CPRA e reuniões em 30 dias em três pontos: hoje → meio caminho → no plano. Ordenado pelo que mais destrava. Lista também as pontas que já estão no plano (não mexer).
2. **Criativos**: verba sem MQL (e quanto o CPMQL melhoraria), criativo que trazia os leads e parou (ritmo antes × depois), campanha centralizada, vencedores e promissores.
3. **Ações possíveis do catálogo**, já com "fazer até" e "verificar em" a partir de hoje.

**2. Montar o plano** (a IA escreve, seção 02).

**3. Mostrar ao usuário e esperar ele escolher** quais ações entram. Não registrar nada antes.

> ⚠️ **FASE DE TESTE (atual):** o usuário está **batendo os planos** antes de liberar a execução. O plano termina no passo 3: mostrar e **pedir a avaliação** — o que bate, o que não bate (ação errada, tempo errado, "quanto melhora" fora da realidade, ação que faltou). **Não registrar (passo 4) nem executar (passo 5)**, a não ser que o usuário peça explicitamente. Cada correção dele vira ajuste no `catalogo.json` ou nas regras desta skill, com o OK dele. Os passos 4 e 5 voltam a valer quando ele disser que os planos estão aprovados.

**4. Registrar as escolhidas:** escrever um JSON (lista) numa pasta temporária e rodar

    python -X utf8 "<PASTA DESTA SKILL>/scripts/registro.py" add --json <arquivo.json> --hoje <hoje>

Campos de cada ação: `funil`, `campanha_id`, `origem` (`problema` ou `replicação`), `tipo`, `acao`, `causa`, `metrica` (CPM, CTR, Hook, Hold, Lead/clique, MQL/Lead, RA/MQL, CPL, CPMQL, CPRA, Leads/dia ou MQL/dia), `valor_antes`, `valor_esperado`, `melhora_esperada`, `executa`, `prazo` e `verificar_em` (AAAA-MM-DD).

**5. Execução:** as ações que são de campanha (subir anúncio, pausar, orçamento) vão para a skill `gestor-trafego`, uma por vez, com o OK do usuário. Quando uma ação for executada (por ele ou pela skill), marcar:

    python -X utf8 "<PASTA DESTA SKILL>/scripts/registro.py" executa --id A-0001 --data <AAAA-MM-DD>

Outros comandos: `lista [--status planejada|executada|verificada] [--funil X]` · `descarta --id … --motivo …`. O fechamento (`fecha`) é da skill `verificacao-acoes`.

---

## 02 — Formato do plano (a IA escreve)

```
# Plano de ação — <FUNIL> — <data>

Causa (do diagnóstico): <uma frase> · Confiança: alta/média/baixa
Onde o funil está: CPMQL R$ x · CPRA R$ y · farol <🟢🟡🔴> · Alvo do mês: CPRA R$ z

## Ações
| # | Ação | Tipo | Ataca | Quem executa | Tempo para fazer | Verificar em | Quanto melhora (meio caminho → teto) | Confiança |
|---|---|---|---|---|---|---|---|---|
| 1 | … | Análise | Rastreio | você | hoje | amanhã | destrava o funil: hoje 0 lead/dia, antes 1,4 | alta |
| 2 | … | Impacto | MQL/Lead | gestor-trafego | hoje | 15/11 | CPMQL R$ 1.815 → R$ 654 → R$ 399 · RA em 30 dias 1,8 → 5,1 → 8,3 | média |

## Ordem sugerida
1. <o que fazer primeiro e por quê> 2. … (o que depende do quê)

## O que não mexer
<pontas no plano ou melhores; criativos vencedores>

## Se nada for feito
<o que a simulação mostra: CPRA e reuniões em 30 dias no ritmo de hoje, contra o plano do mês>
```

- **Trazer todas as ações possíveis**, não só as 3 melhores: o usuário escolhe. Mas ordenar por impacto e marcar as recomendadas.
- **Adaptar o texto do catálogo ao caso**: citar o criativo pelo código, o funil, o valor ("pausar 668.1 e 647.1, que levaram R$ 622 sem MQL"), não deixar a frase genérica.
- **Quanto melhora** vem da simulação: para ação que ataca uma ponta, usar a linha da ponta; para ação de criativo, usar o cenário da seção 2 do script. Ação de Análise não tem número: dizer o que ela destrava.
- **Tempo**: "tempo para fazer" e "verificar em" do catálogo, ajustados se o usuário disser que o criativo já está pronto, etc. Verificar nunca antes de 3 dias para ação de Impacto em campanha (aprendizado do Meta e atraso do RA).
- Pode propor ação **fora do catálogo** quando o diagnóstico pedir; dizer que é fora do catálogo.

---

## 03 — Catálogo e registro

- **Catálogo:** `catalogo.json` (pasta desta skill), por ponta: Rastreio, Criativo, CPM, CTR, Lead/clique, MQL/Lead, RA/MQL e Replicação. Ver em tabela: `plano.py catalogo`. Quando o usuário trouxer uma ação nova ou corrigir um tempo, **atualizar o catálogo**. ⚠️ Os tempos (fazer e verificar) são provisórios até o usuário validar.
- **Registro:** `acoes.csv` e `aprendizados.md` na pasta definida em `config.json` (`registro_dir`; hoje `CLAUDE/Projeto Mentalista/registro`). É a memória do método: a `verificacao-acoes` lê daqui. O registro do Notion (base ⚡ Ações) continua sendo do usuário; se ele pedir, gerar o texto ou o CSV para colar lá.

---

## 04 — Limitações

- A simulação muda **uma ponta por vez** e segura as outras. Na vida real elas se mexem juntas (ex.: CPM mais alto costuma vir com CTR mais alto). É faixa de potencial.
- A verba de referência é o **orçamento do plano** em 30 dias; se o funil está gastando diferente, dizer.
- Sem a previsão do mês, não há simulação contra o plano: o script avisa e traz só criativos e catálogo.
- Hook/hold por anúncio e %LP dependem da API do Meta (token).
