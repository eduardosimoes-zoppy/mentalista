#!/usr/bin/env python3
"""plano.py - simula quanto o funil melhora e lista as acoes possiveis (skill plano-de-acao).

  simula --ate AAAA-MM-DD --funil NOME --dados PASTA [--hoje AAAA-MM-DD]
      Usa a MESMA pasta de dados do diagnostico-funil (dia.json, ads.json, leads.tsv, mql.tsv, ra.tsv).
  catalogo
      Imprime o catalogo de acoes (catalogo.json) em tabela.

A simulacao troca UMA ponta por vez: "meio caminho" (metade da distancia ate o plano) e "no plano".
CPMQL = CPM / 1000 / (CTR x Lead/clique x MQL/Lead).  CPRA = CPMQL / (RA/MQL).
"""
import argparse, calendar, datetime as dt, json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "..", "diagnostico-funil", "scripts"))
import diagnostico as D  # noqa: E402

CAT = json.load(open(os.path.join(AQUI, "..", "catalogo.json"), encoding="utf-8"))
PONTAS = ["CPM", "CTR", "Lead/clique", "MQL/Lead", "RA/MQL"]


def fmt(k, v):
    if v is None:
        return "—"
    return D.brl(v, 2) if k == "CPM" else D.pct(v, 2 if k == "CTR" else 1)


def f1(x):
    return "—" if x is None else f"{x:.1f}".replace(".", ",")


def cpmql(v):
    try:
        den = v["CTR"] * v["Lead/clique"] * v["MQL/Lead"]
        return v["CPM"] / 1000 / den if den else None
    except TypeError:
        return None


def cmd_catalogo(a):
    print("| Ponta | Ação | Tipo | Quem executa | Fazer em | Verificar depois de | Métrica |\n|---|---|---|---|---|---|---|")
    for ponta, itens in CAT.items():
        if ponta.startswith("_"):
            continue
        for x in itens:
            print(f"| {ponta} | {x['acao']} | {x['tipo']} | {x['executa']} | {x['fazer_dias']} dia(s) | {x['verificar_dias']} dia(s) | {x['metrica']} |")


def cmd_simula(a):
    ate = D.d(a.ate); hoje = D.d(a.hoje) if a.hoje else ate + dt.timedelta(days=1)
    x0 = ate.replace(day=1); P = a.dados
    D.fonte_crm(P, x0, ate, ["leads", "mql", "ra"])
    dias_mes = calendar.monthrange(ate.year, ate.month)[1]
    dia = sorted(D.le_banco(P, "dia"), key=lambda r: r["dia"])
    ads = D.le_banco(P, "ads")
    HS = {k: (D.le_tsv(os.path.join(P, f"{k}.tsv"), x0, ate) or {}) for k in ["leads", "mql", "ra"]}

    def hs(k, cod=None, a0=x0, a1=ate):
        return sum(v for c, dd in HS[k].items() if cod is None or c == cod for q, v in dd.items() if a0 <= q <= a1)

    inv = sum(D.num(r["inv"]) for r in dia if x0 <= D.d(r["dia"]) <= ate)
    imp = sum(D.num(r["imp"]) for r in dia if x0 <= D.d(r["dia"]) <= ate)
    cl = sum(D.num(r["cliques"]) for r in dia if x0 <= D.d(r["dia"]) <= ate)
    L, M, R = hs("leads"), hs("mql"), hs("ra")
    atual = {"CPM": D.div(inv * 1000, imp), "CTR": D.div(cl, imp), "Lead/clique": D.div(L, cl),
             "MQL/Lead": D.div(M, L), "RA/MQL": D.div(R, M)}
    E, erro = D.esperado_funil(ate, a.funil)

    o = []; p = o.append
    p(f"# Base do plano de ação — {a.funil.upper()} — {D.fd(x0)} a {D.fd(ate)}\n")
    p(f"Mês até ontem: {D.brl(inv)} · {L:.0f} leads · {M:.0f} MQL · {R:.0f} RA · CPMQL {D.brl(D.div(inv, M))} · CPRA {D.brl(D.div(inv, R))}\n")

    gaps = []
    if not E:
        p(f"⚠️ Sem a previsão do mês ({erro}): não dá para simular contra o plano. Seguem só os criativos e o catálogo.\n")
    else:
        tx, ca = E["taxas"], E["custos_alvo"]
        plano = {"CPM": ca["CPM"], "CTR": tx.get("Cliques"),
                 "Lead/clique": (tx.get("Page views") or 0) * (tx.get("Leads") or 0) or None,
                 "MQL/Lead": tx.get("MQLs"), "RA/MQL": (tx.get("SQLs") or 0) * (tx.get("RA") or 0) or None}
        verba30 = (E.get("orcamento_diario") or (E["mes"]["Investimento"] / dias_mes)) * 30
        rm_proprio = M >= 5 and atual["RA/MQL"]
        rm_base = atual["RA/MQL"] if rm_proprio else plano["RA/MQL"]

        def cen(over):
            v = dict(atual); v.update(over)
            c = cpmql(v); rm = over.get("RA/MQL", rm_base)
            cr = c / rm if (c and rm) else None
            return c, cr, (verba30 / cr if cr else None)

        c0, r0, ra0 = cen({})
        p("## 1. Quanto o funil melhora se cada ponta for corrigida\n")
        p(f"Verba de referência: {D.brl(verba30)} em 30 dias (orçamento do plano). Uma ponta por vez, as outras ficam como estão. "
          f"**Meio caminho** = metade da distância até o plano (expectativa realista); **no plano** = teto.\n")
        if not rm_proprio:
            p(f"_RA/MQL do mês tem amostra pequena ({M:.0f} MQL): o CPRA abaixo usa o RA/MQL do plano ({fmt('RA/MQL', plano['RA/MQL'])})._\n")
        p("| Ponta | Hoje | Plano | CPMQL: hoje → meio → plano | CPRA: hoje → meio → plano | RA em 30 dias: hoje → meio → plano |")
        p("|---|---|---|---|---|---|")
        linhas, ok = [], []
        for k in PONTAS:
            a_, p_ = atual[k], plano[k]
            if p_ is None:
                continue
            if k == "RA/MQL" and not rm_proprio:
                continue  # amostra pequena: o cenário já usa o RA/MQL do plano, simular aqui daria conta sem sentido
            pior = (not a_) or (a_ > p_ * 1.03 if k == "CPM" else a_ < p_ * 0.97)
            if not pior:
                ok.append(f"{k} ({fmt(k, a_)} vs plano {fmt(k, p_)})")
                continue
            meio = (a_ + p_) / 2 if a_ else p_ / 2
            cm, rm_, ram = cen({k: meio}); cp, rp, rap = cen({k: p_})
            linhas.append((k, a_, p_, cm, rm_, ram, cp, rp, rap))
        linhas.sort(key=lambda z: -(z[8] or 0))
        for k, a_, p_, cm, rm_, ram, cp, rp, rap in linhas:
            p(f"| **{k}** | {fmt(k, a_)} | {fmt(k, p_)} | {D.brl(c0)} → {D.brl(cm)} → {D.brl(cp)} | "
              f"{D.brl(r0)} → {D.brl(rm_)} → {D.brl(rp)} | {f1(ra0)} → {f1(ram)} → {f1(rap)} |")
            gaps.append(k)
        if len(gaps) > 1:
            ct, rt, rat = cen({k: plano[k] for k in gaps})
            p(f"| Todas as de cima no plano | | | {D.brl(c0)} → {D.brl(ct)} | {D.brl(r0)} → {D.brl(rt)} | {f1(ra0)} → {f1(rat)} |")
        if c0 is None:
            p("\n_\"—\" = sem MQL no mês: o custo só existe quando a ponta zerada (MQL/Lead ou Lead/clique) volta a funcionar. "
              "Corrigir as outras pontas sozinhas não destrava o funil._")
        if ok:
            p("\nPontas no plano ou melhores (não mexer; candidatas a replicar): " + " · ".join(ok) + ".")
        if M < 5:
            p(f"\n⚠️ Amostra pequena ({M:.0f} MQL no mês): os números acima são ordem de grandeza, não previsão.")

    # criativos
    p("\n## 2. Criativos: onde a verba está e o que ela rende\n")
    cri = {}
    for r in ads:
        if r["janela"] != "Mês":
            continue
        k = D.codigo(r["ad_name"])
        c = cri.setdefault(k, {"nome": r["ad_name"], "inv": 0.0, "ult": r["ultimo_gasto"], "est": r["estreia"]})
        c["inv"] += D.num(r["inv"]); c["ult"] = max(c["ult"], r["ultimo_gasto"]); c["est"] = min(c["est"], r["estreia"])
    tot = sum(c["inv"] for c in cri.values()) or 1
    for k, c in cri.items():
        c["leads"], c["mql"], c["ra"] = hs("leads", k), hs("mql", k), hs("ra", k)
    alvo = E["custos_alvo"]["CPMQL"] if E else None
    sem = [(k, c) for k, c in cri.items() if c["inv"] / tot >= .10 and c["mql"] == 0]
    conv = [(k, c) for k, c in cri.items() if c["mql"] > 0 and c["inv"] > 0]
    venc = [(k, c) for k, c in conv if c["mql"] >= 2 and (alvo is None or c["inv"] / c["mql"] <= alvo)]
    prom = [(k, c) for k, c in conv if c["mql"] == 1 and alvo and c["inv"] <= alvo]
    quando = set()
    if sem and conv:
        inv_sem = sum(c["inv"] for _, c in sem)
        cp_conv = sum(c["inv"] for _, c in conv) / sum(c["mql"] for _, c in conv)
        m_novo = M + inv_sem / cp_conv
        p(f"- **Verba sem MQL:** {', '.join(k for k, _ in sem)} levaram {D.brl(inv_sem)} ({inv_sem / tot:.0%} da verba) sem nenhum MQL. "
          f"Se essa verba rendesse o CPMQL dos criativos que convertem ({D.brl(cp_conv)}), seriam +{f1(inv_sem / cp_conv)} MQL no período "
          f"e o CPMQL do funil iria de {D.brl(D.div(inv, M))} para {D.brl(inv / m_novo)}. (Cenário otimista: a CBO não redistribui de forma linear.)")
        quando.add("sem_mql")
    elif sem:
        p(f"- **Verba sem MQL:** {', '.join(k for k, _ in sem)} levaram {D.brl(sum(c['inv'] for _, c in sem))} sem nenhum MQL, e nenhum outro criativo converteu no mês.")
        quando.add("sem_mql")
    totL = sum(c["leads"] for c in cri.values())
    for k, c in cri.items():
        if c["ult"] and D.d(c["ult"]) < ate and totL and c["leads"] / totL >= .5:
            parou = D.d(c["ult"]); antes = hs("leads", None, x0, parou); depois = hs("leads", None, parou + dt.timedelta(days=1), ate)
            da, dd = (parou - x0).days + 1, (ate - parou).days
            p(f"- **Criativo que trazia os leads parou:** o {k} trouxe {c['leads'] / totL:.0%} dos leads e parou de gastar em {D.fd(parou)}. "
              f"O funil fazia {f1(antes / da)} lead/dia antes e {f1(depois / dd)} depois. Voltar ao ritmo anterior = "
              f"+{(antes / da - depois / dd) * 30:.0f} leads em 30 dias.")
            quando.add("parou")
    # criativo ativo que carrega o funil: avisar para não pausar sem substituto
    totM = sum(c["mql"] for c in cri.values())
    for k, c in cri.items():
        ativo = c["ult"] and D.d(c["ult"]) >= ate
        peso = max(c["leads"] / totL if totL else 0, c["mql"] / totM if totM else 0)
        outros_mql = totM - c["mql"]
        if ativo and peso >= .5 and outros_mql == 0:
            p(f"- **Não pausar sem substituto:** o {k} traz {peso:.0%} dos leads/MQL e nenhum outro anúncio do funil tem MQL no mês. "
              f"Se ele estiver ruim contra o plano, subir a versão .2 primeiro e pausar só depois que ela trouxer MQL.")
    top = max(cri.items(), key=lambda kc: kc[1]["inv"], default=None)
    if top and top[1]["inv"] / tot >= .70:
        p(f"- **Campanha centralizada:** o {top[0]} leva {top[1]['inv'] / tot:.0%} da verba.")
        quando.add("centralizada")
    for rot, lst in [("🏆 Vencedor", venc), ("👀 Promissor", prom)]:
        for k, c in lst:
            at = D.atributos(c["nome"])
            p(f"- **{rot} {k}** ({at['tipo']}, {at['formato']}, {at['angulo']}, \"{at['mensagem']}\"): {c['mql']:.0f} MQL a "
              f"{D.brl(c['inv'] / c['mql'])} com {c['inv'] / tot:.0%} da verba.")
    if not (sem or venc or prom or quando):
        p("- Nada fora do padrão nos criativos.")

    # dias sem lead
    seq = 0
    for r in dia:
        q = D.d(r["dia"])
        if q < x0 or q > ate:
            continue
        seq = seq + 1 if (D.num(r["inv"]) > 0 and hs("leads", None, q, q) == 0) else 0

    # catalogo
    p("\n## 3. Ações possíveis (do catálogo), com datas a partir de hoje\n")
    p(f"Hoje = {D.fd(hoje)}. \"Fazer até\" = hoje + tempo de execução. \"Verificar em\" = depois de executar + tempo para o efeito aparecer.\n")
    grupos = []
    if seq >= 2:
        grupos.append(("Rastreio", f"{seq} dias seguidos gastando sem lead: conferir ANTES de qualquer otimização"))
    if quando:
        grupos.append(("Criativo", "o que a seção 2 mostrou"))
    for k in gaps:
        grupos.append((k, "ponta abaixo do plano, na ordem de quanto destrava"))
    if venc or prom:
        grupos.append(("Replicação", "o que está funcionando"))
    if not grupos:
        grupos.append(("Replicação", "funil dentro do plano: foco em replicar"))
    p("| Ataca | Ação | Tipo | Quem executa | Fazer até | Verificar em |\n|---|---|---|---|---|---|")
    for g, motivo in grupos:
        for x in CAT.get(g, []):
            if x.get("quando") and x["quando"] not in quando:
                continue
            fazer = hoje + dt.timedelta(days=x["fazer_dias"]); ver = fazer + dt.timedelta(days=x["verificar_dias"])
            p(f"| {g} | {x['acao']} | {x['tipo']} | {x['executa']} | {D.fd(fazer)} | {D.fd(ver) if x['verificar_dias'] else 'na hora'} |")
    p("\n_O catálogo é ponto de partida: a IA escolhe as que respondem à causa do diagnóstico, adapta o texto ao funil e ao criativo, "
      "e pode propor ação fora do catálogo. Tempos são provisórios._")
    print("\n".join(o))


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("simula"); s.add_argument("--ate", required=True); s.add_argument("--funil", required=True)
    s.add_argument("--dados", required=True); s.add_argument("--hoje"); s.set_defaults(fn=cmd_simula)
    s = sub.add_parser("catalogo"); s.set_defaults(fn=cmd_catalogo)
    a = ap.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
