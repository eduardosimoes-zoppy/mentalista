#!/usr/bin/env python3
"""calcula.py - as contas da analise diaria (skill analise-diaria).

Dois comandos:
  consultas --ate AAAA-MM-DD --crm twenty
      Imprime META e ADS (MCP zoppy_postgres) e o comando de coleta do Twenty.
      Para reproduzir a consulta histórica, use --crm hubspot.
  relatorio --ate AAAA-MM-DD --dados PASTA
      Le os resultados salvos e imprime o relatorio em markdown.

Arquivos na PASTA:
  meta.json   resultado da consulta META, salvo EXATAMENTE como o MCP devolveu (uma linha compactada)
  ads.json    resultado da consulta ADS, idem (opcional)
  leads.tsv mql.tsv sql.tsv ra.tsv rr.tsv venda.tsv receita.tsv
  crm-fonte.json   manifesto da coleta Twenty. Os dados legados do HubSpot não têm este arquivo.

Janelas: mes (dia 1 ate --ate), cada semana de segunda a domingo dentro do mes, ultimos 7 e ultimos 3 dias.
Funil: tag depois de CBO/ABO no nome da campanha. Entra na analise de aquisicao quem tem intencao ACQ.
"""
import argparse, calendar, datetime as dt, json, os, re, sys, unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from dados import fonte_crm, instrucao_twenty, le_banco, sql_compacto  # noqa: E402

ETAPAS_HS = ["leads", "mql", "sql", "ra", "rr", "venda", "receita"]
STAGE = {"sql": "205124023", "ra": "135818547", "rr": "135818548", "venda": "135818551"}
MODELOS = {"CBO", "ABO", "COSTCAP", "ASC"}


# ---------------------------------------------------------------- utilidades
def d(s):
    return dt.date.fromisoformat(str(s)[:10])


def fmt_d(x):
    return x.strftime("%d/%m")


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().upper()
    s = re.sub(r"[^A-Z0-9]", "", s)
    return {"PLANO2026": "PLANO26", "FUNILCONSULTORIA": "CONSULTORIA", "LOWDOVOLUME": "LOW"}.get(s, s)


def brl(x, casas=0):
    if x is None:
        return "—"
    s = f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {s}"


def pct(x, casas=1):
    return "—" if x is None else f"{x * 100:.{casas}f}%".replace(".", ",")


def div(a, b):
    return a / b if b else None


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


# ---------------------------------------------------------------- janelas
def janelas(ate):
    """Mes ate ontem, semanas inteiras de segunda a domingo (a primeira pode comecar no mes anterior,
    a atual vai so ate ontem), ultimos 7 e ultimos 3 dias."""
    dia1 = ate.replace(day=1)
    out = [("Mês", dia1, ate, "mes")]
    ini = dia1 - dt.timedelta(days=dia1.weekday())
    while ini <= ate:
        fim = min(ini + dt.timedelta(days=6), ate)
        rot = f"Sem {fmt_d(ini)}–{fmt_d(fim)}"
        if fim < ini + dt.timedelta(days=6):
            rot += " (em andamento)"
        elif ini < dia1:
            rot += " (cruza o mês)"
        out.append((rot, ini, fim, "semana"))
        ini = fim + dt.timedelta(days=1)
    out.append(("Últimos 7d", ate - dt.timedelta(days=6), ate, "7d"))
    out.append(("Últimos 3d", ate - dt.timedelta(days=2), ate, "3d"))
    return out


def inicio_dados(ate):
    dia1 = ate.replace(day=1)
    return min(dia1 - dt.timedelta(days=dia1.weekday()), ate - dt.timedelta(days=6))


# ---------------------------------------------------------------- consultas
def cmd_consultas(a):
    ate = d(a.ate)
    J = janelas(ate)
    ini = inicio_dados(ate)
    vals = ",\n  ".join(f"({i}, '{x0}', '{x1}')" for i, (n, x0, x1, _) in enumerate(J))
    print("-- META (banco, MCP zoppy_postgres) -> salvar o resultado como voltou em meta.json")
    print(sql_compacto(
        ["ordem", "campaign_id", "nome", "ultimo_dia_gasto", "primeiro_dia_gasto", "inv", "imp", "cliques", "alcance_soma",
         "v3s", "v75", "leads_db", "mqls_db", "ras_db"],
        f"""with j(ordem, ini, fim) as (values
  {vals})
select j.ordem, c.campaign_id, max(c.campaign_name) nome,
  max(case when c.spend > 0 then c.date end)::text ultimo_dia_gasto,
  min(case when c.spend > 0 then c.date end)::text primeiro_dia_gasto,
  round(sum(c.spend),2) inv, sum(c.impressions) imp, sum(c.link_clicks) cliques, sum(c.reach) alcance_soma,
  sum(c.three_second_video_plays) v3s, sum(c.video_p75_views) v75,
  sum(c.leads) leads_db, sum(c.mqls) mqls_db, sum(c.ras) ras_db
from j join v_campaign_daily_facebook c on c.date between j.ini::date and j.fim::date
group by 1, 2 having sum(c.spend) > 0 and (j.ordem = 0 or max(c.campaign_name) ilike '[ACQ]%')"""))
    print()
    print("-- ADS (banco) -> salvar o resultado como voltou em ads.json")
    print(sql_compacto(
        ["campaign_id", "ultima_estreia", "novos_5d", "novos_7d", "nomes_7d"],
        f"""with estreia as (
  select campaign_id, ad_id, max(ad_name) ad_name, min(date) d
  from v_ad_daily_facebook where spend > 0 and date between '{ate - dt.timedelta(days=60)}' and '{ate}' group by 1, 2)
select campaign_id, max(d)::text ultima_estreia,
  count(*) filter (where d >= date '{ate}' - 4) novos_5d,
  count(*) filter (where d >= date '{ate}' - 6) novos_7d,
  string_agg(case when d >= date '{ate}' - 6 then left(ad_name, 32) end, ' ; ') nomes_7d
from estreia
where campaign_id in (select distinct campaign_id from v_campaign_daily_facebook
                      where date between '{ini}' and '{ate}' and spend > 0)
group by 1"""))
    print()
    if a.crm == "twenty":
        instrucao_twenty(ini, ate)
        return
    # O HubSpot filtra o dia em UTC e agrupa no horario de Brasilia: busca 1 dia a mais de cada lado
    # e o relatorio so usa os dias dentro do periodo.
    h0, h1 = ini - dt.timedelta(days=1), ate + dt.timedelta(days=1)
    base = (f"FROM DEAL WHERE pipeline = '70103329' AND createdate >= '{h0}' AND createdate <= '{h1}' "
            f"AND deal__utm_source = 'facebook' AND deal__origem_do_negocio LIKE '%fego%'")
    grp = "GROUP BY deal__utm_campaign, DATE_TRUNC(createdate, 'DAY') LIMIT 2000"
    print("-- HUBSPOT (query_crm_data). Salvar o bloco 'Dataset TSV' de cada uma no arquivo indicado.")
    print(f"leads.tsv:  SELECT utm_campaign, DATE_TRUNC(recent_conversion_date, 'DAY'), COUNT(*) FROM CONTACT "
          f"WHERE recent_conversion_date >= '{h0}' AND recent_conversion_date <= '{h1}' AND utm_source = 'facebook' "
          f"GROUP BY utm_campaign, DATE_TRUNC(recent_conversion_date, 'DAY') LIMIT 2000")
    print(f"mql.tsv:    SELECT deal__utm_campaign, DATE_TRUNC(createdate, 'DAY'), COUNT(*) {base} {grp}")
    for k, sid in STAGE.items():
        print(f"{k}.tsv:{' ' * (7 - len(k))}SELECT deal__utm_campaign, DATE_TRUNC(createdate, 'DAY'), COUNT(*) {base} "
              f"AND hs_v2_date_entered_{sid} IS NOT NULL {grp}")
    print(f"receita.tsv: SELECT deal__utm_campaign, DATE_TRUNC(createdate, 'DAY'), SUM(amount) {base} "
          f"AND hs_v2_date_entered_{STAGE['venda']} IS NOT NULL {grp}")


# ---------------------------------------------------------------- leitura dos dados
def le_tsv(path, d0, d1):
    """{campanha: {data: valor}} so com as datas entre d0 e d1."""
    out = {}
    if not os.path.exists(path):
        return None
    linhas = [l.rstrip("\n") for l in open(path, encoding="utf-8") if l.strip()]
    linhas = [l for l in linhas if "\t" in l]
    if not linhas:
        return out
    # a ordem das colunas muda de consulta para consulta: achar pelo cabecalho
    cab = linhas[0].split("\t")
    i_c = next((i for i, c in enumerate(cab) if "utm_campaign" in c), None)
    i_v = next((i for i, c in enumerate(cab) if c.startswith("(")), len(cab) - 1)  # (Contagem) / (Soma)
    for l in linhas[1:]:
        cols = [c.strip() for c in l.split("\t")]
        i_d = next((i for i, c in enumerate(cols) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", c)), None)
        if i_d is None or i_c is None or len(cols) < len(cab):
            continue
        dia = d(cols[i_d])
        if d0 <= dia <= d1:
            k = cols[i_c] or "(sem utm_campaign)"
            out.setdefault(k, {})[dia] = out.get(k, {}).get(dia, 0) + num(cols[i_v])
    return out


def casa_ids_truncados(HS, conhecidas, d0, d1):
    """O HubSpot as vezes grava o ID da campanha como numero e perde os ultimos digitos (…510 no lugar de …514:
    um numero desse tamanho so tem precisao de 16 em 16). Junta o ID quebrado na campanha conhecida de mesmo tamanho
    que fica a no maximo 16 de distancia, se for uma so. Devolve {(id_quebrado, id_certo): leads entre d0 e d1}."""
    ids = [c for c in conhecidas if str(c).isdigit()]
    casados = {}
    for k, tab in HS.items():
        for cid in list(tab):
            if cid in conhecidas or not cid.isdigit() or len(cid) < 16:
                continue
            perto = [c for c in ids if len(c) == len(cid) and abs(int(c) - int(cid)) <= 16]
            if len(perto) != 1:
                continue
            dias = tab.pop(cid)
            dest = tab.setdefault(perto[0], {})
            for dia, v in dias.items():
                dest[dia] = dest.get(dia, 0) + v
            par = (cid, perto[0])
            casados.setdefault(par, 0)
            if k == "leads":
                casados[par] += sum(v for dia, v in dias.items() if d0 <= dia <= d1)
    return casados


def parse_nome(nome):
    toks = [t.strip(" -") for t in re.split(r"[\[\]|]", nome or "") if t.strip(" -")]
    intencao = toks[0].upper() if toks else ""
    funil = None
    for i, t in enumerate(toks):
        if t.upper() in MODELOS and i + 1 < len(toks):
            funil = toks[i + 1].upper()
            break
    return intencao, funil


# ---------------------------------------------------------------- relatorio
def farol(inv, ra):
    if not inv:
        return "⚪"
    if not ra:
        return "🔴 T" if inv > 700 else ("🟡 H" if inv > 500 else "⚪ cedo")
    c = inv / ra
    return "🟢 S" if c <= 500 else ("🟡 H" if c <= 700 else "🔴 T")


def farol_mql(inv, mql, alvo):
    """Janela recente (RA ainda nao amadureceu): farol pelo CPMQL contra o CPMQL-alvo do funil.
    Mesmas proporcoes do farol oficial (S ate 500 e H ate 700 para uma meta de 630): S ate 0,8x o alvo, H ate 1,1x. PROVISORIO."""
    if not inv:
        return "⚪"
    s, h = alvo * 0.8, alvo * 1.1
    if not mql:
        return "🔴 T*" if inv > h else ("🟡 H*" if inv > s else "⚪ cedo")
    c = inv / mql
    return "🟢 S*" if c <= s else ("🟡 H*" if c <= h else "🔴 T*")


def ating(r, e):
    return f"{r:.0f} / {e:.1f}".replace(".", ",") if e else f"{r:.0f}"


def cmd_relatorio(a):
    ate = d(a.ate)
    J = janelas(ate)
    dia1 = ate.replace(day=1)
    dias_mes = calendar.monthrange(ate.year, ate.month)[1]
    ini = inicio_dados(ate)
    P = a.dados
    crm, auditoria = fonte_crm(P, ini, ate, ETAPAS_HS)

    meta = le_banco(P, "meta")
    ads = le_banco(P, "ads", obrigatorio=False)
    ordem_de = {j[0]: i for i, j in enumerate(J)}
    for r in meta:  # formato antigo trazia o nome da janela; o novo traz so a ordem
        if "ordem" not in r or r["ordem"] in ("", None):
            r["ordem"] = ordem_de.get(r.get("janela"), -1)
        r["ordem"] = int(float(r["ordem"]))
    HS = {k: le_tsv(os.path.join(P, f"{k}.tsv"), ini, ate) for k in ETAPAS_HS}
    faltando = [k for k, v in HS.items() if v is None]
    HS = {k: (v or {}) for k, v in HS.items()}

    # esperado (planilha). Sem ele, segue so com farol.
    esp, erro_esp = None, None
    try:
        import esperado
        esp = esperado.carregar(a.ate)
    except Exception as e:  # noqa
        erro_esp = str(e)
    ESP = {norm(b["funil"]): b for b in (esp or {}).get("funis", [])}

    # campanhas -> funil, pela nomenclatura
    camp = {}
    for r in meta:
        c = camp.setdefault(r["campaign_id"], {"nome": r.get("nome") or "", "ultimo": None, "primeiro": None})
        if r.get("nome"):
            c["nome"] = r["nome"]
        if r.get("ultimo_dia_gasto") and (c["ultimo"] is None or r["ultimo_dia_gasto"] > c["ultimo"]):
            c["ultimo"] = r["ultimo_dia_gasto"]
        if r.get("primeiro_dia_gasto") and (c["primeiro"] is None or r["primeiro_dia_gasto"] < c["primeiro"]):
            c["primeiro"] = r["primeiro_dia_gasto"]
    for cid, c in camp.items():
        c["intencao"], c["funil"] = parse_nome(c["nome"])
    acq = {cid: c for cid, c in camp.items() if c["intencao"] == "ACQ" and c["funil"]}
    funis = {}
    for cid, c in acq.items():
        funis.setdefault(norm(c["funil"]), {"rotulo": c["funil"], "camps": []})["camps"].append(cid)
    # funil que estreou dentro do mes: o esperado do mes se distribui a partir da estreia (sem a coluna, fica None)
    for f in funis.values():
        prim = [camp[c]["primeiro"] for c in f["camps"]]
        f["estreia"] = d(min(prim)) if prim and all(prim) and d(min(prim)) > dia1 else None
    # IDs que o HubSpot gravou truncados (…510 no lugar de …514) voltam para a campanha certa
    truncados = casa_ids_truncados(HS, set(camp), dia1, ate) if crm == "HubSpot" else {}

    def esperado_janela(e, x0, x1, estreia):
        """Esperado da janela = previsao do mes proporcional aos dias. Funil novo: so conta dias a partir da estreia,
        e o mes planejado se espalha pelos dias entre a estreia e o fim do mes."""
        if not e:
            return {}
        if estreia:
            dias_plano = dias_mes - estreia.day + 1
            fr = max(0, (x1 - max(x0, estreia)).days + 1) / dias_plano
        else:
            fr = ((x1 - x0).days + 1) / dias_mes
        return {k: (e["mes"].get(k) or 0) * fr for k in ["Investimento", "Leads", "MQLs", "RA"]}

    def soma_meta(ids, nome_j):
        s = {k: 0.0 for k in ["inv", "imp", "cliques", "alcance_soma", "v3s", "v75", "leads_db", "mqls_db", "ras_db"]}
        for r in meta:
            if r["ordem"] == ordem_de[nome_j] and r["campaign_id"] in ids:
                for k in s:
                    s[k] += num(r.get(k))
        return s

    def soma_hs(ids, x0, x1):
        return {k: sum(v for cid in ids for dia, v in HS[k].get(cid, {}).items() if x0 <= dia <= x1) for k in ETAPAS_HS}

    def linha(ids, j, chave_esp, e_fixo=None, estreia=None):
        nome_j, x0, x1, tipo = j
        m = soma_meta(ids, nome_j)
        h = soma_hs(ids, x0, x1)
        e = e_fixo or (ESP.get(chave_esp) if chave_esp else None)
        ee = esperado_janela(e, x0, x1, estreia)
        return {"j": j, "m": m, "h": h, "e": ee, "esp": e,
                "cpm": div(m["inv"] * 1000, m["imp"]), "ctr": div(m["cliques"], m["imp"]), "cpc": div(m["inv"], m["cliques"]),
                "hook": div(m["v3s"], m["imp"]), "hold": div(m["v75"], m["v3s"]), "freq": div(m["imp"], m["alcance_soma"]),
                "cpl": div(m["inv"], h["leads"]), "cpmql": div(m["inv"], h["mql"]), "cpra": div(m["inv"], h["ra"]),
                "lead_clique": div(h["leads"], m["cliques"]), "mql_lead": div(h["mql"], h["leads"]),
                "sql_mql": div(h["sql"], h["mql"]), "ra_sql": div(h["ra"], h["sql"]),
                "farol": (farol_mql(m["inv"], h["mql"], e["custos_alvo"]["CPMQL"])
                          if (e and e["custos_alvo"].get("CPMQL") and tipo != "mes" and (ate - x1).days < 3)
                          else farol(m["inv"], h["ra"]))}

    def leitura(L, estreia=None):
        """Compara 7d e 3d com o mes no custo principal (CPMQL; sem MQL, CPL)."""
        mes, d7, d3 = L["Mês"], L["Últimos 7d"], L["Últimos 3d"]
        if estreia and (ate - estreia).days + 1 < 7:
            return (f"funil novo: estreou em {fmt_d(estreia)} ({(ate - estreia).days + 1} dias de gasto): "
                    "cedo para chamar de estrutural, ler o volume e o CPL")
        k = "cpmql" if mes["cpmql"] else "cpl"
        base = mes[k]
        if not base:
            return "sem resultado no mês ainda: ver se o funil está gerando lead (conferência)"
        def var(x):
            return None if x[k] is None else x[k] / base - 1
        v7, v3 = var(d7), var(d3)
        nome = "CPMQL" if k == "cpmql" else "CPL"
        if v3 is None and d3["m"]["inv"] > 0:
            oq = "MQL" if k == "cpmql" else "lead"
            esp3 = d3["e"].get("MQLs" if k == "cpmql" else "Leads")
            if esp3 is not None and esp3 < 2:
                return (f"sem {oq} nos últimos 3 dias, mas o esperado para 3 dias era só {esp3:.1f}".replace(".", ",")
                        + ": volume baixo demais para concluir")
            return f"sem {oq} nos últimos 3 dias com {brl(d3['m']['inv'])} gastos: piora recente"
        ruim_mes = mes["farol"].startswith("🔴")
        # comparar so com o proprio mes engana quando o mes ja esta fora do alvo: dizer isso junto
        alvo = (mes["esp"] or {}).get("custos_alvo", {}).get("CPMQL")
        acima = ""
        if not ruim_mes and d7["farol"].startswith("🔴") and d3["farol"].startswith("🔴"):
            acima = (f", mas acima do alvo nos 7 e nos 3 dias (CPMQL 3d {brl(d3['cpmql'])} × alvo {brl(alvo)})"
                     if alvo and d3["cpmql"] else ", mas 🔴 nos 7 e nos 3 dias")
        if v7 is not None and v3 is not None:
            if v7 > .25 and v3 > .25:
                return f"piorando há uma semana ({nome} 7d {v7:+.0%}, 3d {v3:+.0%} vs mês)" + (" — e o mês já está ruim: estrutural" if ruim_mes else "")
            if v3 > .25 >= v7:
                return f"oscilação recente ({nome} 3d {v3:+.0%} vs mês, 7d {v7:+.0%}): observar antes de agir"
            if v7 < -.25 and v3 < -.25:
                return f"melhorando ({nome} 7d {v7:+.0%}, 3d {v3:+.0%} vs mês){acima}"
        return (f"estável contra o mês ({nome} 7d {'—' if v7 is None else f'{v7:+.0%}'}, 3d {'—' if v3 is None else f'{v3:+.0%}'})"
                + acima + (" — ruim no mês todo: estrutural" if ruim_mes else ""))

    R, parados = {}, []
    for fk, f in sorted(funis.items(), key=lambda kv: -soma_meta(kv[1]["camps"], "Mês")["inv"]):
        if soma_meta(f["camps"], "Mês")["inv"] <= 0:
            parados.append(f["rotulo"])  # so gastou na semana que cruza o mes
            continue
        R[fk] = {j[0]: linha(f["camps"], j, fk, estreia=f["estreia"]) for j in J}
    todos = [cid for fk in R for cid in funis[fk]["camps"]]
    e_tot = None
    if ESP:
        soma = {k: sum((b["mes"].get(k) or 0) for b in ESP.values()) for k in ["Investimento", "Leads", "MQLs", "RA"]}
        e_tot = {"mes": soma, "custos_alvo": {"CPMQL": div(soma["Investimento"], soma["MQLs"])}}
    TOT = {j[0]: linha(todos, j, None, e_tot) for j in J}
    if ESP:  # esperado do total = soma do esperado de cada funil (funil novo conta a partir da estreia)
        for j in J:
            partes = [esperado_janela(b, j[1], j[2], funis.get(k, {}).get("estreia")) for k, b in ESP.items()]
            TOT[j[0]]["e"] = {k: sum(x[k] for x in partes) for k in ["Investimento", "Leads", "MQLs", "RA"]}

    o = []
    p = o.append
    p(f"# Análise diária — {fmt_d(dia1)} a {fmt_d(ate)} ({ate.day} de {dias_mes} dias)\n")
    if crm == "Twenty":
        p("**CRM:** Twenty · leads registrados em Medium Touch e No Touch.\n")
    if esp:
        p(f"**Plano do mês:** {esp['nota_geral'].replace(chr(10), ' · ')}\n")
    else:
        p(f"⚠️ Sem o esperado da planilha ({erro_esp}). Só farol S/H/T.\n")
    p("Farol: 🟢 S · 🟡 H · 🔴 T · ⚪ cedo, pelo CPRA. Com **\\*** = janela recente, em que o RA ainda não amadureceu: "
      "o farol é pelo CPMQL contra o CPMQL-alvo do funil. \"a / b\" = realizado / esperado proporcional à janela.\n")

    # 1. farol do mes
    p("## 1. Farol dos funis (mês)\n")
    p("| Funil | Status | Verba | Leads | MQL | RA | CPRA | Alvo | Mês | 7d | 3d | Leitura |")
    p("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for fk, L in R.items():
        f = funis[fk]; m = L["Mês"]
        ult = max((camp[c]["ultimo"] or "") for c in f["camps"])
        status = "ativa" if ult == str(ate) else f"parou {fmt_d(d(ult))}" if ult else "—"
        if f["estreia"]:
            status += f" (estreou {fmt_d(f['estreia'])})"
        alvo = m["esp"]["custos_alvo"]["CPRA"] if m["esp"] else None
        p(f"| **{f['rotulo']}** | {status} | {brl(m['m']['inv'])} / {brl(m['e'].get('Investimento'))} | "
          f"{ating(m['h']['leads'], m['e'].get('Leads'))} | {ating(m['h']['mql'], m['e'].get('MQLs'))} | "
          f"{ating(m['h']['ra'], m['e'].get('RA'))} | {brl(m['cpra'])} | {brl(alvo)} | {m['farol']} | "
          f"{L['Últimos 7d']['farol']} | {L['Últimos 3d']['farol']} | {leitura(L, f['estreia'])} |")
    t = TOT["Mês"]
    p(f"| **TOTAL** | | {brl(t['m']['inv'])} / {brl(t['e'].get('Investimento'))} | {ating(t['h']['leads'], t['e'].get('Leads'))} | "
      f"{ating(t['h']['mql'], t['e'].get('MQLs'))} | {ating(t['h']['ra'], t['e'].get('RA'))} | {brl(t['cpra'])} | | {t['farol']} | "
      f"{TOT['Últimos 7d']['farol']} | {TOT['Últimos 3d']['farol']} | |")
    v = t["h"]["venda"]
    if v:
        p(f"\nVendas no mês: {v:.0f} · receita {brl(t['h']['receita'])} · CPA {brl(div(t['m']['inv'], v))} · "
          f"CPR {brl(div(t['m']['inv'], t['h']['receita']), 2)} (amostra pequena)")
    planejados = [b["funil"] for k, b in ESP.items() if k not in R]
    fora_plano = [funis[k]["rotulo"] for k in R if ESP and k not in ESP]
    if planejados:
        p(f"\nPlanejados sem gasto no mês: {', '.join(planejados)}.")
    if fora_plano:
        p(f"Gastando fora do plano do mês: {', '.join(fora_plano)}.")
    if parados:
        p(f"Pararam antes do mês (só aparecem na semana que cruza o mês): {', '.join(parados)}.")

    i_conferencia = len(o)
    p("\n## Irregularidades\n" if crm == "Twenty" else "\n## 2. Meta × HubSpot\n")
    achados = []
    for fk, L in R.items():
        d3 = L["Últimos 3d"]
        if d3["m"]["inv"] > 0 and d3["h"]["leads"] == 0:
            achados.append(f"**{funis[fk]['rotulo']}** gastou {brl(d3['m']['inv'])} nos últimos 3 dias e tem **0 lead** no {crm} nesses dias.")
    conhecidas = set(camp)
    sem_gasto = {}
    for cid, dias in HS["leads"].items():
        n = sum(x for dia, x in dias.items() if dia1 <= dia <= ate)
        if n and cid not in conhecidas:
            sem_gasto[cid] = n
    if truncados:
        achados.append("IDs de campanha **gravados truncados no HubSpot** (a UTM foi salva como número e perdeu os últimos dígitos), "
                       "já somados na campanha certa: "
                       + ", ".join(f"`{q}` → {camp[c]['funil'] or camp[c]['nome'][:30]} (`{c}`) {n:.0f} lead(s) no mês"
                                   for (q, c), n in sorted(truncados.items(), key=lambda kv: -kv[1]))
                       + ". Corrigir na origem (formulário/LP que grava a UTM).")
    if sem_gasto:
        achados.append("Leads de campanhas **sem gasto no período** (campanha antiga, UTM quebrada ou teste): "
                       + ", ".join(f"`{k}` {v:.0f}" for k, v in sorted(sem_gasto.items(), key=lambda kv: -kv[1])) + ".")
    difs = []
    for fk, L in R.items():
        m = L["Mês"]
        dif = [f"{n} banco {m['m'][b]:.0f} × HubSpot {m['h'][h]:.0f}" for n, b, h in
               [("leads", "leads_db", "leads"), ("MQL", "mqls_db", "mql"), ("RA", "ras_db", "ra")] if round(m["m"][b]) != round(m["h"][h])]
        if dif:
            difs.append(f"{funis[fk]['rotulo']} ({'; '.join(dif)})")
    if difs and crm == "HubSpot":
        achados.append("Banco diferente do HubSpot no mês (vale o HubSpot): " + " · ".join(difs) + ".")
    if auditoria:
        rotulos = {"sem_campanha": "sem campanha", "sem_canal": "sem canal", "id_reconciliado": "com ID de campanha reconciliado",
                   "etapa_sem_data": "com etapa atual sem data", "valor_indisponivel": "com receita em BRL indisponível"}
        achados.extend(f"{auditoria[k]} registro(s) {v} na coleta." for k, v in rotulos.items() if auditoria.get(k))
    p("\n".join(f"- {x}" for x in achados) if achados else f"- Nenhuma irregularidade encontrada na coleta do {crm}.")
    fora = sorted(((c["nome"], soma_meta([cid], "Mês")["inv"]) for cid, c in camp.items() if cid not in acq), key=lambda x: -x[1])
    if fora:
        p("\nFora da análise de aquisição (outra intenção ou sem nomenclatura): "
          + "; ".join(f"{n[:45]} {brl(i)}" for n, i in fora if i) + ".")
    irregularidades = o[i_conferencia:] if crm == "Twenty" else []
    if irregularidades:
        del o[i_conferencia:]

    # 3. janelas por funil
    p("\n## 3. Cada funil por janela\n")
    for fk, L in R.items():
        f = funis[fk]; e = L["Mês"]["esp"]
        nomes = " · ".join(f"{camp[c]['nome']} (`{c}`)" for c in f["camps"])
        p(f"### {f['rotulo']}\n{nomes}")
        if f["estreia"]:
            p(f"Estreou em {fmt_d(f['estreia'])}: o esperado do mês foi espalhado pelos dias da estreia até o fim do mês.")
        if e:
            ca = e["custos_alvo"]
            p(f"Alvo do mês: CPM {brl(ca['CPM'], 2)} · CPL {brl(ca['CPL'])} · CPMQL {brl(ca['CPMQL'])} · CPRA {brl(ca['CPRA'])}"
              + (f" · Nota: \"{e['nota'].replace(chr(10), ' / ')}\"" if e.get("nota") else ""))
        p("\n| Janela | Verba | CPM | CTR | Hook | Hold | Leads | CPL | MQL | CPMQL | RA | CPRA | Farol |")
        p("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for j in J:
            x = L[j[0]]
            p(f"| {j[0]} | {brl(x['m']['inv'])} | {brl(x['cpm'], 2)} | {pct(x['ctr'], 2)} | {pct(x['hook'])} | {pct(x['hold'])} | "
              f"{ating(x['h']['leads'], x['e'].get('Leads'))} | {brl(x['cpl'])} | {ating(x['h']['mql'], x['e'].get('MQLs'))} | "
              f"{brl(x['cpmql'])} | {ating(x['h']['ra'], x['e'].get('RA'))} | {brl(x['cpra'])} | {x['farol']} |")
        # onde quebra (mes x plano)
        if e:
            tx, m = e["taxas"], L["Mês"]
            plano = {"CPM": e["custos_alvo"]["CPM"], "CTR": tx.get("Cliques"),
                     "Lead/clique": (tx.get("Page views") or 0) * (tx.get("Leads") or 0) or None,
                     "MQL/Lead": tx.get("MQLs"), "SQL/MQL": tx.get("SQLs"), "RA/SQL": tx.get("RA")}
            real = {"CPM": m["cpm"], "CTR": m["ctr"], "Lead/clique": m["lead_clique"], "MQL/Lead": m["mql_lead"],
                    "SQL/MQL": m["sql_mql"], "RA/SQL": m["ra_sql"]}
            # amostra minima: taxa de etapa so entra se a etapa anterior tiver pelo menos 5
            base_n = {"MQL/Lead": m["h"]["leads"], "SQL/MQL": m["h"]["mql"], "RA/SQL": m["h"]["sql"]}
            partes, pior = [], (None, 0)
            for k in plano:
                if plano[k] is None or real[k] is None:
                    continue
                if base_n.get(k, 99) < 5:
                    continue
                gap = (plano[k] / real[k] - 1) if k == "CPM" else (real[k] / plano[k] - 1)
                if gap < pior[1]:
                    pior = (k, gap)
                fm = (lambda z: brl(z, 2)) if k == "CPM" else (lambda z: pct(z))
                partes.append(f"{k} {fm(real[k])} (plano {fm(plano[k])})")
            p("\nNo mês contra o plano: " + " · ".join(partes)
              + (f" → **ponta suspeita: {pior[0]}** ({pior[1]:+.0%})" if pior[0] else " → nenhuma ponta abaixo do plano"))
        p("")

    # 4. alertas
    p("## 4. Alertas de rotina\n")
    al = []
    ADS = {r["campaign_id"]: r for r in ads}
    for fk, L in R.items():
        f = funis[fk]; rot = f["rotulo"]
        ativos = [c for c in f["camps"] if camp[c]["ultimo"] == str(ate)]
        if ads and ativos:
            ult = max((ADS.get(c, {}).get("ultima_estreia") or "") for c in ativos)
            n5 = sum(int(num(ADS.get(c, {}).get("novos_5d"))) for c in ativos)
            if ult and (ate - d(ult)).days > 7:
                al.append(f"**{rot}**: {(ate - d(ult)).days} dias sem anúncio novo (último em {fmt_d(d(ult))}). Acima de 7 dias o CPM tende a subir.")
            if n5 < 2:
                al.append(f"**{rot}**: {n5} anúncio(s) novo(s) nos últimos 5 dias (a regra é 2 a cada 5 dias).")
        mes, d3 = L["Mês"], L["Últimos 3d"]
        for k, nome, lim, sinal in [("cpm", "CPM", .20, 1), ("hook", "Hook", -.20, -1), ("hold", "Hold", -.20, -1), ("ctr", "CTR", -.20, -1)]:
            if mes[k] and d3[k]:
                v = d3[k] / mes[k] - 1
                if (sinal > 0 and v >= lim) or (sinal < 0 and v <= lim):
                    al.append(f"**{rot}**: {nome} dos últimos 3 dias {v:+.0%} contra o mês.")
        if mes["freq"] and d3["freq"] and mes["ctr"] and d3["ctr"] and d3["freq"] > mes["freq"] * 1.05 and d3["ctr"] < mes["ctr"] * 0.95:
            al.append(f"**{rot}**: frequência subindo e CTR caindo nos últimos 3 dias: sinal de fadiga.")
    p("\n".join(f"- {x}" for x in al) if al else "- Nenhum alerta.")
    if not ads:
        p("- (sem a consulta ADS: alertas de anúncio novo não calculados)")

    # 5. candidatos
    p("\n## 5. Candidatos aos 3 problemas do dia (a IA escolhe e explica)\n")
    peso = {"🔴": 3, "🟡": 2, "🟢": 0, "⚪": 1}
    cand = sorted(R.items(), key=lambda kv: -(peso[kv[1]["Mês"]["farol"][0]] * 2 + peso[kv[1]["Últimos 7d"]["farol"][0]]
                                             + peso[kv[1]["Últimos 3d"]["farol"][0]]))
    for fk, L in cand[:4]:
        p(f"- {funis[fk]['rotulo']}: mês {L['Mês']['farol']}, 7d {L['Últimos 7d']['farol']}, 3d {L['Últimos 3d']['farol']} — {leitura(L, funis[fk]['estreia'])}")

    fora_txt = []
    if faltando:
        fora_txt.append("faltou o HubSpot: " + ", ".join(faltando))
    fora_txt.append("%LP e Lead/LP sem page views (precisam da API do Meta); frequência é aproximada (soma do alcance diário); "
                    "hook e hold da campanha misturam vídeo e estático (para conclusão de criativo, olhar por anúncio); "
                    "etapas com menos de 5 na base ficam fora da ponta suspeita; "
                    "semana que cruza o mês usa o esperado deste mês")
    p("\n_Fora desta análise: " + "; ".join(fora_txt) + "._")
    o.extend(irregularidades)
    print("\n".join(o))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("consultas"); s.add_argument("--ate", required=True); s.set_defaults(fn=cmd_consultas)
    s.add_argument("--crm", choices=("twenty", "hubspot"), default="hubspot")
    s = sub.add_parser("relatorio"); s.add_argument("--ate", required=True); s.add_argument("--dados", required=True); s.set_defaults(fn=cmd_relatorio)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
