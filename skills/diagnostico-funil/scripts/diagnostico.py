#!/usr/bin/env python3
"""diagnostico.py - contas da skill diagnostico-funil (um funil por vez).

  consultas --ate AAAA-MM-DD --ids ID1[,ID2] --crm twenty
      Imprime as consultas de mídia e o comando de coleta do Twenty. Para histórico, use --crm hubspot.
  relatorio --ate AAAA-MM-DD --funil NOME --dados PASTA [--modo auto|problema|sucesso]
      Le os resultados salvos e imprime o diagnostico em markdown.

Arquivos na PASTA:
  dia.json   consulta DIA  (serie diaria do funil, banco), salva EXATAMENTE como o MCP devolveu
  ads.json   consulta ADS  (por anuncio e janela, banco), idem
  leads.tsv mql.tsv sql.tsv ra.tsv rr.tsv venda.tsv receita.tsv   CRM por utmTarget e dia.
  crm-fonte.json   manifesto da coleta Twenty, ausente nos dados legados do HubSpot.

Janelas: Mes (dia 1 ate --ate), 7 dias anteriores (ate-13 a ate-7), Ultimos 7 dias. Serie diaria: ultimos 14 dias.
"""
import argparse, calendar, datetime as dt, json, math, os, re, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
# reaproveita a leitura da previsao da skill analise-diaria (pasta irma)
sys.path.insert(0, os.path.join(AQUI, "..", "..", "analise-diaria", "scripts"))
from dados import fonte_crm, instrucao_twenty, le_banco, sql_compacto  # noqa: E402

STAGE = {"sql": "205124023", "ra": "135818547", "rr": "135818548", "venda": "135818551"}
ETAPAS_HS = ["leads", "mql", "sql", "ra", "rr", "venda", "receita"]
TIPOS = {"VIDEO", "ESTATICO", "SINGLE", "CARROSSEL", "ADVERTORIAL", "IMAGEM"}


def d(s): return dt.date.fromisoformat(str(s)[:10])
def fd(x): return x.strftime("%d/%m")
def num(x):
    try: return float(x)
    except (TypeError, ValueError): return 0.0
def div(a, b): return a / b if b else None
def brl(x, c=0):
    if x is None: return "—"
    return "R$ " + f"{x:,.{c}f}".replace(",", "X").replace(".", ",").replace("X", ".")
def pct(x, c=1): return "—" if x is None else f"{x * 100:.{c}f}%".replace(".", ",")
def var(a, b): return None if (a is None or b in (None, 0)) else a / b - 1
def fv(x): return "—" if x is None else f"{x:+.0%}"


def janelas(ate):
    return [("Mês", ate.replace(day=1), ate), ("7d anteriores", ate - dt.timedelta(days=13), ate - dt.timedelta(days=7)),
            ("Últimos 7d", ate - dt.timedelta(days=6), ate)]


def inicio(ate):
    return min(ate.replace(day=1), ate - dt.timedelta(days=13))


# ---------------------------------------------------------------- consultas
def cmd_consultas(a):
    ate = d(a.ate); ids = [x.strip() for x in a.ids.split(",") if x.strip()]
    ini = inicio(ate); lst = ", ".join(f"'{i}'" for i in ids)
    vals = ",\n  ".join(f"('{n}', '{x0}', '{x1}')" for n, x0, x1 in janelas(ate))
    print("-- DIA (banco, zoppy_postgres) -> salvar o resultado como voltou em dia.json")
    print(sql_compacto(["dia", "inv", "imp", "cliques", "alcance", "v3s", "v75"],
                       f"""select date::text dia, round(sum(spend),2) inv, sum(impressions) imp, sum(link_clicks) cliques,
  sum(reach) alcance, sum(three_second_video_plays) v3s, sum(video_p75_views) v75
from v_campaign_daily_facebook where campaign_id in ({lst}) and date between '{ini}' and '{ate}'
group by 1"""))
    print()
    print("-- ADS (banco) -> salvar o resultado como voltou em ads.json")
    print(sql_compacto(["janela", "ad_id", "ad_name", "estreia", "ultimo_gasto", "inv", "imp", "cliques"],
                       f"""with j(janela, ini, fim) as (values
  {vals}),
estreia as (select ad_id, min(date) d0, max(date) d1 from v_ad_daily_facebook
            where campaign_id in ({lst}) and spend > 0 and date >= '{ate - dt.timedelta(days=90)}' group by 1)
select j.janela, a.ad_id, max(a.ad_name) ad_name, e.d0::text estreia, e.d1::text ultimo_gasto,
  round(sum(a.spend),2) inv, sum(a.impressions) imp, sum(a.clicks) cliques
from j join v_ad_daily_facebook a on a.date between j.ini::date and j.fim::date
join estreia e on e.ad_id = a.ad_id
where a.campaign_id in ({lst})
group by 1, 2, e.d0, e.d1 having sum(a.spend) >= 1"""))
    print()
    if a.crm == "twenty":
        instrucao_twenty(ini, ate, ids)
        return
    h0, h1 = ini - dt.timedelta(days=1), ate + dt.timedelta(days=1)
    print("-- HUBSPOT (query_crm_data, verbosityLevel LOW). Uma por campanha; salvar o 'Dataset TSV' no arquivo indicado.")
    for cid in ids:
        base = (f"FROM DEAL WHERE pipeline = '70103329' AND createdate >= '{h0}' AND createdate <= '{h1}' "
                f"AND deal__utm_campaign = '{cid}' AND deal__origem_do_negocio LIKE '%fego%'")
        grp = "GROUP BY deal__utm_target, DATE_TRUNC(createdate, 'DAY') LIMIT 2000"
        print(f"\n# campanha {cid}")
        print(f"leads.tsv:   SELECT utm_target, DATE_TRUNC(recent_conversion_date, 'DAY'), COUNT(*) FROM CONTACT "
              f"WHERE recent_conversion_date >= '{h0}' AND recent_conversion_date <= '{h1}' AND utm_campaign = '{cid}' "
              f"GROUP BY utm_target, DATE_TRUNC(recent_conversion_date, 'DAY') LIMIT 2000")
        print(f"mql.tsv:     SELECT deal__utm_target, DATE_TRUNC(createdate, 'DAY'), COUNT(*) {base} {grp}")
        for k, sid in STAGE.items():
            print(f"{k}.tsv:{' ' * (8 - len(k))}SELECT deal__utm_target, DATE_TRUNC(createdate, 'DAY'), COUNT(*) {base} "
                  f"AND hs_v2_date_entered_{sid} IS NOT NULL {grp}")
        print(f"receita.tsv: SELECT deal__utm_target, DATE_TRUNC(createdate, 'DAY'), SUM(amount) {base} "
              f"AND hs_v2_date_entered_{STAGE['venda']} IS NOT NULL {grp}")


# ---------------------------------------------------------------- leitura
def le_tsv(path, d0, d1):
    """{codigo_do_criativo: {data: valor}}; aceita varios blocos com cabecalho no mesmo arquivo."""
    out = {}
    if not os.path.exists(path):
        return None
    cab = None
    for l in open(path, encoding="utf-8"):
        l = l.rstrip("\n")
        if "\t" not in l:
            continue
        cols = [c.strip() for c in l.split("\t")]
        if any("utm_target" in c for c in cols):
            cab = cols
            continue
        if not cab:
            continue
        i_t = next(i for i, c in enumerate(cab) if "utm_target" in c)
        i_v = next((i for i, c in enumerate(cab) if c.startswith("(")), len(cab) - 1)
        i_d = next((i for i, c in enumerate(cols) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", c)), None)
        if i_d is None or len(cols) < len(cab):
            continue
        dia = d(cols[i_d])
        if d0 <= dia <= d1:
            k = codigo(cols[i_t])
            out.setdefault(k, {})[dia] = out.get(k, {}).get(dia, 0) + num(cols[i_v])
    return out


def codigo(nome):
    m = re.match(r"\s*\[(\d+\.\d+)\]", nome or "")
    return m.group(1) if m else ("(sem código)" if nome else "(sem utm_target)")


def atributos(nome):
    """[COD][LEVA][FUNIL][FORMATO][ANGULO][MENSAGEM][TIPO] (novo) ou [COD][LEVA][funil][...][mensagem][tipo] (antigo)."""
    t = [x.strip() for x in re.findall(r"\[([^\]]*)\]", nome or "")]
    tipo = t[-1].upper() if t and t[-1].upper() in TIPOS else "—"
    tipo = {"SINGLE": "ESTATICO", "IMAGEM": "ESTATICO"}.get(tipo, tipo)
    # formato = 4o campo quando vem em MAIUSCULAS e nao repete o funil; angulo = 5o campo, idem (nomes de 7 campos)
    def maiusc(i):
        return len(t) > i + 2 and t[i].isupper() and t[i].upper() != t[2].upper() and not t[i].isdigit()
    formato = t[3] if maiusc(3) else "—"
    angulo = t[4] if (formato != "—" and len(t) >= 7 and maiusc(4)) else "—"
    return {"leva": t[1] if len(t) > 1 else "—", "formato": formato, "angulo": angulo,
            "mensagem": t[-2] if len(t) >= 2 else "—", "tipo": tipo}


def esperado_funil(ate, funil):
    try:
        import esperado
        e = esperado.carregar(str(ate))
    except Exception as x:  # noqa
        return None, str(x)
    alvo = re.sub(r"[^A-Z0-9]", "", funil.upper())
    for b in e["funis"]:
        if re.sub(r"[^A-Z0-9]", "", b["funil"].upper()) == alvo:
            return b, None
    return None, f"funil {funil} não está na previsão do mês"


# ---------------------------------------------------------------- relatorio
def cmd_relatorio(a):
    ate = d(a.ate); J = janelas(ate); ini = inicio(ate); P = a.dados
    crm, _ = fonte_crm(P, ini, ate, ETAPAS_HS)
    dias_mes = calendar.monthrange(ate.year, ate.month)[1]
    dia = sorted(le_banco(P, "dia"), key=lambda r: r["dia"])
    ads = le_banco(P, "ads")
    HS = {k: le_tsv(os.path.join(P, f"{k}.tsv"), ini, ate) for k in ETAPAS_HS}
    faltou = [k for k, v in HS.items() if v is None]
    HS = {k: (v or {}) for k, v in HS.items()}
    E, erro_e = esperado_funil(ate, a.funil)

    def hs(k, x0, x1, cod=None):
        return sum(v for c, dd in HS[k].items() if cod is None or c == cod for dd_, v in dd.items() if x0 <= dd_ <= x1)

    def meta_jan(x0, x1):
        s = {k: 0.0 for k in ["inv", "imp", "cliques", "alcance", "v3s", "v75"]}
        for r in dia:
            if x0 <= d(r["dia"]) <= x1:
                for k in s: s[k] += num(r.get(k))
        return s

    def arvore(m, x0, x1):
        h = {k: hs(k, x0, x1) for k in ETAPAS_HS}
        return {"inv": m["inv"], "CPM": div(m["inv"] * 1000, m["imp"]), "CTR": div(m["cliques"], m["imp"]),
                "Lead/clique": div(h["leads"], m["cliques"]), "MQL/Lead": div(h["mql"], h["leads"]),
                "RA/MQL": div(h["ra"], h["mql"]), "Hook": div(m["v3s"], m["imp"]), "Hold": div(m["v75"], m["v3s"]),
                "CPL": div(m["inv"], h["leads"]), "CPMQL": div(m["inv"], h["mql"]), "CPRA": div(m["inv"], h["ra"]),
                "h": h}

    A = {n: arvore(meta_jan(x0, x1), x0, x1) for n, x0, x1 in J}
    plano = None
    if E:
        tx, ca = E["taxas"], E["custos_alvo"]
        plano = {"CPM": ca["CPM"], "CTR": tx.get("Cliques"),
                 "Lead/clique": (tx.get("Page views") or 0) * (tx.get("Leads") or 0) or None,
                 "MQL/Lead": tx.get("MQLs"), "RA/MQL": (tx.get("SQLs") or 0) * (tx.get("RA") or 0) or None,
                 "Hook": None, "Hold": None, "CPL": ca["CPL"], "CPMQL": ca["CPMQL"], "CPRA": ca["CPRA"]}

    mes = A["Mês"]
    if a.modo == "auto":
        ra, inv = mes["h"]["ra"], mes["inv"]
        cpra = inv / ra if ra else None
        if cpra is not None and cpra <= 500:
            modo = "sucesso"
        elif (cpra is None and inv > 700) or (cpra is not None and cpra > 700):
            modo = "problema"
        else:
            modo = "ambos"  # farol H: o que esta segurando e o que esta funcionando
    else:
        modo = "ambos" if a.modo == "hold" else a.modo

    o = []; p = o.append
    p(f"# Diagnóstico — {a.funil.upper()} — {fd(ate.replace(day=1))} a {fd(ate)}\n")
    if crm == "Twenty":
        p("**CRM:** Twenty · leads registrados em Medium Touch e No Touch.\n")
    rot_modo = {"problema": "🔴 PROBLEMA — do sintoma até a causa", "sucesso": "🟢 SUCESSO — o que está funcionando e como replicar",
                "ambos": "🟡 HOLD — o que está segurando o funil E o que está funcionando"}[modo]
    p(f"**Modo:** {rot_modo}"
      + (f" · Nota do plano: \"{E['nota'].replace(chr(10), ' / ')}\"" if E and E.get("nota") else "") + "\n")
    if erro_e:
        p(f"⚠️ Sem a previsão: {erro_e}. Comparação só entre janelas.\n")

    # 1. arvore
    p("## 1. Onde o resultado se forma (árvore)\n")
    p("CPMQL = CPM ÷ 1000 ÷ (CTR × Lead/clique × MQL/Lead). CPRA = CPMQL ÷ RA/MQL.\n")
    cols = ["Plano"] + [n for n, _, _ in J] if plano else [n for n, _, _ in J]
    p("| Ponta | " + " | ".join(cols) + " |")
    p("|---|" + "---|" * len(cols))
    for k in ["CPM", "CTR", "Hook", "Hold", "Lead/clique", "MQL/Lead", "RA/MQL", "CPL", "CPMQL", "CPRA"]:
        f = (lambda z: brl(z, 2)) if k == "CPM" else (lambda z: brl(z)) if k.startswith("CP") else (lambda z: pct(z, 2 if k == "CTR" else 1))
        vals = ([f(plano[k])] if plano else []) + [f(A[n][k]) for n, _, _ in J]
        p(f"| {k} | " + " | ".join(vals) + " |")
    p("| Volume (leads · MQL · RA) | " + ("— | " if plano else "") + " | ".join(
        f"{A[n]['h']['leads']:.0f} · {A[n]['h']['mql']:.0f} · {A[n]['h']['ra']:.0f}" for n, _, _ in J) + " |")

    def decompoe(x, y, rot):
        """efeito de cada ponta no CPMQL de x para y. CPMQL = CPM / (CTR x Lead/clique x MQL/Lead)."""
        if not x.get("CPMQL") or not y.get("CPMQL"):
            return f"- {rot}: sem dado suficiente (falta MQL em uma das janelas)."
        pts = []
        for k, sinal in [("CPM", 1), ("CTR", -1), ("Lead/clique", -1), ("MQL/Lead", -1)]:
            if x.get(k) and y.get(k):
                efeito = math.exp(sinal * math.log(y[k] / x[k])) - 1
                pts.append((k, var(y[k], x[k]), efeito))
        pts.sort(key=lambda z: -z[2])
        partes = [f"{k} {fv(v)} → CPMQL {fv(e)}" for k, v, e in pts if abs(e) > .03]
        return (f"- {rot}: CPMQL {brl(x['CPMQL'])} → {brl(y['CPMQL'])} ({fv(var(y['CPMQL'], x['CPMQL']))}). "
                + ("; ".join(partes) if partes else "nenhuma ponta mexeu mais que 3%") + ".")

    p("\n**O que explica o CPMQL** (cada ponta: quanto ela mudou → quanto ela sozinha mexeu no CPMQL; + encarece, − barateia):")
    if plano:
        p(decompoe(plano, mes, "Plano → mês"))
    p(decompoe(A["7d anteriores"], A["Últimos 7d"], "7 dias anteriores → últimos 7 dias"))
    p("_RA/MQL fica fora da decomposição: o RA dos últimos dias ainda não amadureceu._\n")

    # 2. criativos
    p("## 2. Criativos (por código) — mês\n")
    cri = {}
    for r in ads:
        if r["janela"] != "Mês":
            continue
        c = cri.setdefault(codigo(r["ad_name"]), {"nome": r["ad_name"], "inv": 0.0, "imp": 0.0, "cliques": 0.0,
                                                   "estreia": r["estreia"], "ultimo": r["ultimo_gasto"], "ids": set()})
        c["inv"] += num(r["inv"]); c["imp"] += num(r["imp"]); c["cliques"] += num(r["cliques"]); c["ids"].add(r["ad_id"])
        c["estreia"] = min(c["estreia"], r["estreia"]); c["ultimo"] = max(c["ultimo"], r["ultimo_gasto"])
    x0m, x1m = J[0][1], J[0][2]
    for k in set().union(*[set(HS[e].keys()) for e in ETAPAS_HS]):
        if k not in cri and hs("leads", x0m, x1m, k) + hs("mql", x0m, x1m, k) > 0:
            cri[k] = {"nome": k, "inv": 0.0, "imp": 0.0, "cliques": 0.0, "estreia": None, "ultimo": None, "ids": set()}
    tot_inv = sum(c["inv"] for c in cri.values()) or 1
    alvo_mql = plano["CPMQL"] if plano else None
    linhas = []
    for k, c in cri.items():
        h = {e: hs(e, x0m, x1m, k) for e in ETAPAS_HS}
        c.update(h=h, attr=atributos(c["nome"]), share=c["inv"] / tot_inv,
                 cpmql=div(c["inv"], h["mql"]), cpl=div(c["inv"], h["leads"]), cpra=div(c["inv"], h["ra"]))
        tag = []
        if h["mql"] >= 2 and c["cpmql"] is not None and (alvo_mql is None or c["cpmql"] <= alvo_mql):
            tag.append("🏆 vencedor")
        elif h["mql"] == 1 and c["inv"] > 0 and alvo_mql and c["inv"] <= alvo_mql:
            tag.append("👀 promissor (1 MQL barato: testar com mais verba)")
        if c["share"] >= .10 and h["mql"] == 0:
            tag.append("🕳️ verba sem MQL")
        if c["estreia"] and (ate - d(c["estreia"])).days <= 7:
            tag.append("🆕 novo")
        if c["inv"] == 0:
            tag.append("sem gasto no mês (anúncio antigo ainda gerando)")
        elif c["ultimo"] and d(c["ultimo"]) < ate:
            tag.append(f"parou {fd(d(c['ultimo']))}")
        c["tag"] = " ".join(tag)
        linhas.append((k, c))
    linhas.sort(key=lambda kc: (-kc[1]["inv"], -kc[1]["h"]["mql"]))
    p("| Criativo | Tipo · formato · ângulo · mensagem | Verba (%) | CTR | CPC | Leads | CPL | MQL | CPMQL | RA | CPRA | Marca |")
    p("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for k, c in linhas[:15]:
        at = c["attr"]; h = c["h"]
        p(f"| **{k}** | {at['tipo']} · {at['formato']} · {at['angulo']} · {at['mensagem']} | {brl(c['inv'])} ({c['share']:.0%}) | "
          f"{pct(div(c['cliques'], c['imp']), 2)} | {brl(div(c['inv'], c['cliques']), 2)} | {h['leads']:.0f} | {brl(c['cpl'])} | "
          f"{h['mql']:.0f} | {brl(c['cpmql'])} | {h['ra']:.0f} | {brl(c['cpra'])} | {c['tag']} |")
    if len(linhas) > 15:
        resto = linhas[15:]
        p(f"| outros {len(resto)} | | {brl(sum(c['inv'] for _, c in resto))} | | | {sum(c['h']['leads'] for _, c in resto):.0f} | | "
          f"{sum(c['h']['mql'] for _, c in resto):.0f} | | {sum(c['h']['ra'] for _, c in resto):.0f} | | |")
    top = linhas[0][1] if linhas else None
    if top and top["share"] >= .70:
        p(f"\n⚠️ **Campanha centralizada:** o {linhas[0][0]} leva {top['share']:.0%} da verba. A CBO está concentrando num anúncio só "
          f"(o aprendizado é subir 2 anúncios a cada 5 dias para não depender de um).")
    ativos7 = [k for k, c in linhas if c["ultimo"] and d(c["ultimo"]) >= ate]
    novos = [k for k, c in linhas if "🆕" in c["tag"]]
    p(f"\nAnúncios com gasto ontem: {len(ativos7)} · novos nos últimos 7 dias: {len(novos)}"
      + (f" ({', '.join(novos)})" if novos else "") + ". Hook e hold por anúncio não estão no banco (precisam da API do Meta).")

    # 3. atributos
    p("\n## 3. O que funciona por atributo (mês)\n")
    for campo, rot in [("tipo", "Tipo"), ("formato", "Formato"), ("angulo", "Ângulo")]:
        g = {}
        for k, c in linhas:
            v = c["attr"][campo]
            s = g.setdefault(v, {"n": 0, "inv": 0.0, "leads": 0.0, "mql": 0.0, "ra": 0.0})
            s["n"] += 1; s["inv"] += c["inv"]; s["leads"] += c["h"]["leads"]; s["mql"] += c["h"]["mql"]; s["ra"] += c["h"]["ra"]
        if len(g) <= 1 and "—" in g:
            p(f"- **{rot}:** os anúncios deste funil ainda estão na nomenclatura antiga (sem {rot.lower()}).")
            continue
        p(f"**{rot}**\n\n| {rot} | Criativos | Verba | Leads | MQL | CPMQL | RA |\n|---|---|---|---|---|---|---|")
        for v, s in sorted(g.items(), key=lambda kv: -kv[1]["inv"]):
            p(f"| {v} | {s['n']} | {brl(s['inv'])} | {s['leads']:.0f} | {s['mql']:.0f} | {brl(div(s['inv'], s['mql']))} | {s['ra']:.0f} |")
        p("")

    # 4. quando
    p("## 4. Quando (últimos 14 dias)\n")
    p("| Dia | Verba | CPM | CTR | Hook | Leads | MQL | RA | Obs. |\n|---|---|---|---|---|---|---|---|---|")
    for r in dia:
        dd = d(r["dia"])
        if dd < ate - dt.timedelta(days=13):
            continue
        inv, imp, cl = num(r["inv"]), num(r["imp"]), num(r["cliques"])
        L, M, R = hs("leads", dd, dd), hs("mql", dd, dd), hs("ra", dd, dd)
        obs = "gastou sem lead" if inv > 0 and L == 0 else ""
        p(f"| {fd(dd)} ({'SEG TER QUA QUI SEX SÁB DOM'.split()[dd.weekday()]}) | {brl(inv)} | {brl(div(inv * 1000, imp), 2)} | "
          f"{pct(div(cl, imp), 2)} | {pct(div(num(r['v3s']), imp))} | {L:.0f} | {M:.0f} | {R:.0f} | {obs} |")
    seq = 0
    for r in dia:
        dd = d(r["dia"])
        seq = seq + 1 if (num(r["inv"]) > 0 and hs("leads", dd, dd) == 0) else 0
    if seq >= 2:
        p(f"\n⚠️ **{seq} dias seguidos gastando sem lead até ontem.** Antes de mexer em criativo, conferir rastreio, formulário e página.")

    # 5. pistas
    p("\n## 5. Pistas para a IA fechar a análise\n")
    if modo in ("problema", "ambos"):
        p("**O que está segurando o funil**")
        base = plano or A["7d anteriores"]
        piores = []
        for k in ["CPM", "CTR", "Lead/clique", "MQL/Lead"]:
            v = var(mes[k], base.get(k))
            if v is None: continue
            piora = v if k == "CPM" else -v
            if piora > .10: piores.append((k, piora))
        piores.sort(key=lambda z: -z[1])
        DIC = {"CPM": "leilão: público saturado, frequência, anúncio penalizado, campanha sem anúncio novo, época cara",
               "CTR": "criativo/oferta: gancho (hook), promessa (hold), CTA, fadiga do anúncio que leva a verba",
               "Lead/clique": "página/formulário/rastreio: LP lenta, formulário quebrado, UTM perdida, Typebot; conferir dias com gasto sem lead",
               "MQL/Lead": "público/qualificação: lead abaixo de R$10 mil ou segmento errado; mensagem atraindo quem está começando"}
        if piores:
            for k, v in piores:
                p(f"- **{k}** está {v:.0%} pior que {'o plano' if plano else 'os 7 dias anteriores'} → hipóteses: {DIC[k]}.")
        else:
            p("- Nenhuma ponta de Meta/página/qualificação está mais de 10% pior. Se o CPRA está ruim, olhar RA/MQL (SDR, agenda, no-show) e o atraso do RA.")
        # criativo que trazia a maior parte dos leads parou de gastar?
        tot_leads = sum(c["h"]["leads"] for _, c in linhas) or 0
        for k, c in linhas:
            if c["ultimo"] and d(c["ultimo"]) < ate and tot_leads and c["h"]["leads"] / tot_leads >= .5:
                parou = d(c["ultimo"])
                depois = hs("leads", parou + dt.timedelta(days=1), ate)
                dias_dep = (ate - parou).days
                antes = hs("leads", J[0][1], parou)
                dias_ant = (parou - J[0][1]).days + 1
                r_inv = sum(o["inv"] for kk, o in linhas if kk != k)
                r_l = sum(o["h"]["leads"] for kk, o in linhas if kk != k)
                r_m = sum(o["h"]["mql"] for kk, o in linhas if kk != k)
                m_ele, cp_resto = c["h"]["mql"], div(r_inv, r_m)
                if m_ele == 0 and r_m == 0:
                    juizo = "nenhum dos dois trouxe MQL: ele estava ruim, mas o resto não é substituto (o problema é o que herdou a verba)"
                elif m_ele > 0 and (r_m == 0 or c["cpmql"] < cp_resto):
                    juizo = "**ele ainda era o melhor do funil**: reativar ou subir a versão .2"
                else:
                    juizo = "o resto do funil converte melhor que ele: a pausa se sustenta"
                p(f"- **O criativo {k} trazia {c['h']['leads'] / tot_leads:.0%} dos leads do mês e parou de gastar em {fd(parou)}.** "
                  f"Antes: {antes:.0f} leads em {dias_ant} dias; depois: {depois:.0f} em {dias_dep} dias. "
                  f"Ele no mês: CPL {brl(c['cpl'])}, {m_ele:.0f} MQL, CPMQL {brl(c['cpmql'])} · "
                  f"o resto do funil ({brl(r_inv)}): CPL {brl(div(r_inv, r_l))}, {r_m:.0f} MQL, CPMQL {brl(cp_resto)} → {juizo}. "
                  f"Conferir no histórico de atividades da conta por que ele parou (pausa manual, reprovação ou a CBO tirou) "
                  f"antes de qualquer outra mudança.")
        sem = [k for k, c in linhas if "🕳️" in c["tag"]]
        if sem:
            p(f"- Criativos consumindo verba sem MQL: {', '.join(sem)}.")
    if modo in ("sucesso", "ambos"):
        p("\n**O que está funcionando**")
        venc = [(k, c) for k, c in linhas if "🏆" in c["tag"] or "👀" in c["tag"]]
        if venc:
            for k, c in venc[:3]:
                at = c["attr"]
                p(f"- **{k}** ({at['tipo']}, {at['formato']}, {at['angulo']}, \"{at['mensagem']}\"): {c['h']['mql']:.0f} MQL a {brl(c['cpmql'])}, "
                  f"{c['share']:.0%} da verba.")
        else:
            p("- Nenhum criativo vencedor ou promissor no mês: o resultado vem espalhado; olhar a árvore.")
        melhores = []
        for k in ["CPM", "CTR", "Lead/clique", "MQL/Lead"]:
            v = var(mes[k], (plano or {}).get(k))
            if v is None: continue
            ganho = -v if k == "CPM" else v
            if ganho > .05: melhores.append((k, ganho))
        if melhores:
            p("- Pontas acima do plano: " + ", ".join(f"{k} ({g:+.0%})" for k, g in melhores) + ".")
        p("- Ideias de replicação para validar: nova versão (.2) do vencedor mudando só uma coisa · mesmo ângulo/mensagem em vídeo · "
          "mesma peça adaptada para outro funil com o mesmo público · escala de verba se o farol segue 🟢 nos 7 dias.")
    fora = ["hook/hold por anúncio e %LP precisam da API do Meta"]
    if faltou: fora.append(f"faltou do {crm}: " + ", ".join(faltou))
    p("\n_Limites: " + "; ".join(fora) + "; criativo é agrupado pelo código (soma todos os IDs do mesmo criativo)._")
    print("\n".join(o))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("consultas"); s.add_argument("--ate", required=True); s.add_argument("--ids", required=True); s.set_defaults(fn=cmd_consultas)
    s.add_argument("--crm", choices=("twenty", "hubspot"), default="hubspot")
    s = sub.add_parser("relatorio"); s.add_argument("--ate", required=True); s.add_argument("--funil", required=True)
    s.add_argument("--dados", required=True); s.add_argument("--modo", default="auto", choices=["auto", "problema", "sucesso", "hold"])
    s.set_defaults(fn=cmd_relatorio)
    a = ap.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
