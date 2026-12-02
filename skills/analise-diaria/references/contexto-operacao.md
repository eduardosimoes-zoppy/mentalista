# CONTEXTO DA OPERAÇÃO — Tráfego pago Zoppy (Meta Ads)

Base de contexto do projeto **Mentalista**: skills de **análise**, **diagnóstico** e **plano de ação** para deixar os funis do Meta Ads constantes, sem oscilar. O contexto reúne o processo de tráfego, as práticas de HubSpot e as métricas do Meta Ads. Se algo mudar na operação, muda aqui primeiro e as skills leem daqui.

---

## 1. O objetivo

- **Problema:** os funis oscilam ao longo do tempo.
- **Objetivo:** extrair o máximo de cada funil e deixá-lo **constante**, melhorando todas as pontas (anúncio, leilão, página, formulário, qualificação, comercial).
- **Lema da estrutura:** *menor gasto, maior resultado*. Testar barato e escalar rápido.
- **Resultado principal do time de aquisição:** **CPRA** (custo por reunião agendada).

---

## 2. Metas e farol S / H / T

Todo funil, campanha e anúncio é classificado num destes estágios:

| Estágio | Significa | Ação |
|---|---|---|
| **S — Scale** | Resultado no ideal | Mais orçamento |
| **H — Hold** | Alerta, pode piorar | Segurar e rever o que fazer |
| **T — Turn off** | Não acompanha a meta | Desligar |

| Métrica | O que mede | Meta | S | H | T |
|---|---|---|---|---|---|
| **CPRA** | Investimento ÷ reuniões agendadas (demanda) | **R$ 630** | até R$ 500 | R$ 500–700 | acima de R$ 700 |
| **CPA** | Investimento ÷ vendas (conversão) | **R$ 4.600** | até R$ 3.000 | R$ 3.000–5.000 | acima de R$ 5.000 |
| **CPR** | Investimento ÷ NMRR (receita) | **a definir** ⚠️ | até R$ 5 | R$ 5–6 | acima de R$ 6 |

---

## 3. Estrutura de campanhas (a que roda hoje)

**Cada funil é uma campanha CBO, com orçamento alto.** Cada funil tem o seu próprio farol.

**Os funis não são fixos**: são pausados e lançados o tempo todo. O que manda são as **campanhas que gastaram no período** e a **nomenclatura** delas (o funil é a tag depois de CBO/ABO; aquisição = intenção `[ACQ]`).

Os IDs mudam quando um funil ganha campanha nova: na dúvida, o funil é a tag que vem depois de CBO/ABO no nome da campanha. Fora da análise de aquisição: DAYONE, `[LAUNCH]`, `[ENG]`, `[TRÁFEGO]`, `[LIVE]`, `[ALCANCE]`, `[IMPULSIONAR]`, webinário e `[PP]` de ChatAI (venda direta).

### O esperado do mês

O que se espera de cada funil é definido no começo do mês no Google Sheets. Configure a planilha e a aba **`Previsão <Mês>`** em `config.local.json` na skill `analise-diaria`. O bloco **OQT** ("o que eu quero ter") inclui orçamento diário, investimento, a cascata inteira (`#`, `%`, `$`) e uma nota de estratégia por funil. O OT ("o que eu tenho") é a projeção se nada mudar. A análise diária compara o realizado com o OQT proporcional aos dias que já passaram.

## 4. A cascata do funil (onde cada ponta pode quebrar)

```
Investimento → Impressões → Cliques no link → Page views → Leads → MQL → SQL → RA → RR → Venda → NMRR
   (Meta)        (Meta)          (Meta)          (Meta)     (Twenty: Leads até SQL, Negócios de RA em diante)
```

**Árvore do CPRA** — o CPRA é o produto das pontas. Quando ele piora, uma (ou mais) destas mudou:

```
CPRA = CPM ÷ 1000 ÷ ( CTR link × %LP × Lead/LP × MQL/Lead × RA/MQL )
```

| Ponta | Métrica | Fonte | Se piorar, olhar |
|---|---|---|---|
| Leilão | CPM | Meta | público saturado, criativo penalizado, campanha sem ads novos |
| Criativo | Hook, Hold, CTR link | Meta | gancho, desenvolvimento, oferta/CTA |
| Clique → página | %LP (page views ÷ cliques) | Meta | página lenta, link quebrado, clique acidental |
| Página → lead | Lead/LP | Meta + Twenty | página, formulário, Typebot |
| Qualificação | MQL/Lead | Twenty | público errado (faturamento < R$10 mil, segmento "Outros") |
| SDR | RA/MQL (e SQL) | Twenty | contato, SLA, agenda |
| Comparecimento | RR/RA | Twenty | no-show |
| Comercial | Venda/RR, ticket | Twenty | proposta, preço, fit |

---

## 5. Fontes de dados e regras de ouro

| Dado | Fonte |
|---|---|
| Entrega (investimento, alcance, impressões, frequência, CPM, cliques, CTR, CPC, hook, hold, page views) | **Meta**: banco `mkt_metrics` (MCP zoppy_postgres) ou API do Meta |
| Leads registrados | **Twenty:** Medium Touch + No Touch, um registro por ID |
| MQL, SQL | **Twenty:** datas de entrada em Medium Touch |
| RA, RR, venda e receita | **Twenty:** Negócios do pipeline Sales e datas das etapas |

- **CRM atual: Twenty.** Para o histórico, identifique a fonte publicada e a cobertura. A captação dos formulários é medida pelos leads registrados no Twenty.
- **CTR e CPC são sempre de clique no link.**
- **Sempre mostrar o ID** junto do nome. O ID liga mídia e CRM pelo campo `utmCampaign` do Twenty.
- **Agrupar por ID de campanha**, não por `utmMedium` (o mesmo meio pode aparecer em campanhas diferentes).
- **Criativo se mede pelo código** (`197.1`) no `utmTarget`, somando todos os IDs de anúncio dele.
- **Coorte por `createdAt`** em cada objeto, origem `PAID_TRAFFIC` e datas de entrada verificadas.
- **Lead do dia** é o registro criado no Twenty no fuso de Brasília. Use essa mesma data para a métrica de captação dos formulários.
- **Fuso:** Brasília (início do dia = 03:00 UTC).
- **Semana** = segunda a domingo. A semana corrente sai subestimada (lead de sexta só agenda na segunda).
- Investigue `utmCampaign` quebrada, marcadores de teste, ChatIA e WPP. Reconcilie apenas atribuições verificáveis.
- Lançamentos ficam fora do recorte de aquisição. Use o catálogo de campanhas e a origem confirmada.
- Etapas do Sales Pipeline 2.0: MQL `135818546` · SQL `205124023` · RA `135818547` · RR `135818548` · Closed Won `135818551` · Closed Lost `135818552`.

---

## 6. A rotina diária (como o trabalho acontece hoje)

1. Ver os resultados no **Meta** e no **relatório do banco** (zoppy_postgres).
2. **Conferir o resultado no Twenty.** Cruze cada campanha ativa com os resultados CRM. Coloque lacunas de UTMs e datas de etapas em Irregularidades.
3. **Monitorar contra o esperado do mês**: cada funil contra o OQT da `Previsão <Mês>`, proporcional aos dias, com farol.
4. **Olhar quatro recortes** — mês, cada semana (segunda a domingo), últimos 7 e últimos 3 dias — para separar oscilação de problema real. Nenhum recorte sozinho é verdade absoluta.

---

## 7. O método: MASP / PDCA

> Gerenciar é resolver problema. Problema é a diferença entre o realizado e a meta. O método é o caminho para alcançar a meta.

Planejamento em **working backwards**: começa pelo que se quer (a meta) e volta para o que precisa ser feito.

| # | Fase | Etapa | Na prática do tráfego |
|---|---|---|---|
| 1 | P | Identificar o problema | Qual funil/indicador está fora da meta (ex.: CPRA do Comunidade acima de R$ 630) |
| 2 | P | Desdobrar o problema | Onde, quando e como: por campanha, conjunto, anúncio, semana, ponta da cascata |
| 3 | P | Analisar as causas | Qual ponta explica o desvio (CPM? CTR? %LP? qualificação? no-show?) e por quê (5 porquês) |
| 4 | P | Plano de ação | Ações contra a causa, com tipo, responsável, prazo e métrica esperada |
| 5 | D | Executar | Novos ads, mudar LP, orçamento, público… (execução via skill `gestor-trafego`) |
| 6 | C | Verificar | A ação foi feita? A métrica e o CPRA melhoraram? |
| 7 | A | Desvios e correção | Se não melhorou, por quê, e qual nova ação |
| 8 | A | Padronizar | Virar aprendizado, regra ou playbook |

**Tipos de ação**

| Tipo | Para quê |
|---|---|
| **Impacto** | Ataca uma causa identificada e mexe direto no indicador |
| **Análise** | Aprofunda o entendimento do desvio antes de agir |
| **Enabler** | Cria condição para performar melhor (ferramenta, automação, dados, rotina) |
| **Padronização** | Documenta o aprendizado e vira processo |

**Farol de atingimento** (realizado ÷ meta, na apresentação de KPIs): < 60% abaixo do esperado · 60–80% em construção · 80–95% quase lá · > 95% meta batida. Para custo (CPRA, CPA), quanto menor melhor: atingimento = meta ÷ realizado.

---

## 8. Documentação das ações

Toda ação feita no gerenciador ou no funil é registrada no Notion (base **⚡ Ações** / Ciclos), para analisar o pós-resultado e virar aprendizado:

- **Ação = fato** (o que fiz, quando, onde). **Ciclo = raciocínio** (por que fiz, o que deu).
- Campos da ação: Ação, Data, Funil, Onde, Tipo. Padrão de nome: `AD NOVO - [nome]`, `Desativação de AD - [nome]`; Onde `CBO <FUNIL>`; Tipo `Subi anúncio` / `Desliguei anúncio` / `Mexi no orçamento`.

---

## 9. Aprendizados já validados

- **Campanha não pode ficar mais de 7 dias sem anúncio novo**: o CPM sobe. (O Cost Cap teve CPM maior que a CBO por ficar mais tempo sem reposição.)
- **Subir 2 anúncios a cada 5 dias em cada funil**: evita a campanha centralizar e matar anúncios rápido; distribui orçamento e alonga a vida dos ads.
- **Dilema CPM × CTR × %LP**: CPM subindo tem levado o CTR a subir. Observar se, com o CPM caindo, CTR e %LP caem e se CPC/CPL ficam iguais ou altos. Critério importante antes de concluir melhoria de página.
- **CPC barato não é bom por si**: CPC mede tráfego, não qualidade.
- **Frequência subindo + CTR caindo = fadiga** (trocar criativo ou ampliar público). Alcance caindo com verba estável = teto do público.
- **Acompanhar o no-show do Meta:** RR/RA ajuda a detectar perda entre reuniões agendadas e realizadas.

---

## 10. As skills do projeto

| Passo do método | Skill |
|---|---|
| 1. Identificar | `analise-diaria` |
| 2 e 3. Desdobrar e achar a causa (funil ruim) ou o que funciona (funil bom) | `diagnostico-funil` |
| 3. Causa qualitativa | `analise-criativa` |
| 4. Plano de ação, com tempo e quanto melhora | `plano-de-acao` |
| 5. Executar | `gestor-trafego` |
| 6, 7 e 8. Verificar, corrigir e padronizar | `verificacao-acoes` |
| Coordenação do ciclo | `mentalista` |

Ações e aprendizados ficam na pasta local `registro/` (`acoes.csv` e `aprendizados.md`).
