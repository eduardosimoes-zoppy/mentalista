#!/usr/bin/env python3
"""verifica.py - antes x depois de uma acao registrada (skill verificacao-acoes).

  pendentes --hoje AAAA-MM-DD
      O que ja pode ser verificado, o que ainda esta aguardando e o que esta atrasado.
  consultas --id A-0001 --hoje AAAA-MM-DD [--dias 7] --crm twenty
      Consultas de mídia e comando de coleta do Twenty. Para histórico, use --crm hubspot.
  relatorio --id A-0001 --dados PASTA --hoje AAAA-MM-DD [--dias 7]
      Tabela antes x depois, a metrica-alvo da acao e um veredito sugerido.

Janelas: ANTES = os N dias antes do dia da execucao; DEPOIS = do dia seguinte a execucao ate N dias (ou ate ontem).
O dia da execucao fica fora (dia de transicao).
Arquivos na PASTA: dia.json (banco) e leads.tsv, mql.tsv, ra.tsv do CRM, com crm-fonte.json no Twenty.
"""
import argparse, datetime as dt, json, os, re, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "..", "plano-de-acao", "scripts"))
import registro as REG  # noqa: E402
sys.path.insert(0, os.path.join(AQUI, "..", "..", "analise-diaria", "scripts"))
from dados import fonte_crm, instrucao_twenty, le_banco, sql_compacto  # noqa: E402

MENOR_MELHOR = {"CPM", "CPL", "CPMQL", "CPRA", "CPC"}
LIMITE = 0.10  # variacao minima para dizer que mexeu (PROVISORIO)


def d(s): return dt.date.fromisoformat(str(s)[:10])
def fd(x): return x.strftime("%d/%m")
def num(x):
    try: return float(x)
    except (TypeError, ValueError): return 0.0
def div(a, b): return a / b if b else None
def brl(x, c=0):
    return "—" if x is None else "R$ " + f"{x:,.{c}f}".replace(",", "X").replace(".", ",").replace("X", ".")
def pct(x, c=1): return "—" if x is None else f"{x * 100:.{c}f}%".replace(".", ",")
def f1(x): return "—" if x is None else f"{x:.1f}".replace(".", ",")


def janelas(exe, hoje, n):
    antes = (exe - dt.timedelta(days=n), exe - dt.timedelta(days=1))
    depois = (exe + dt.timedelta(days=1), min(exe + dt.timedelta(days=n), hoje - dt.timedelta(days=1)))
    return antes, depois


def acao(i):
    r = REG.acha(REG.le(), i)
    if not r["executada_em"]:
        sys.exit(f"{i} ainda não foi marcada como executada (use registro.py executa --id {i} --data AAAA-MM-DD).")
    if not r["campanha_id"]:
        sys.exit(f"{i} não tem campanha_id no registro: sem ele não dá para medir.")
    return r


def cmd_pendentes(a):
    hoje = d(a.hoje); rows = REG.le()
    prontas = [r for r in rows if r["status"] == "executada" and r["verificar_em"] and d(r["verificar_em"]) <= hoje]
    aguard = [r for r in rows if r["status"] == "executada" and r["verificar_em"] and d(r["verificar_em"]) > hoje]
    atras = [r for r in rows if r["status"] == "planejada" and r["prazo"] and d(r["prazo"]) < hoje]
    plan = [r for r in rows if r["status"] == "planejada" and not (r["prazo"] and d(r["prazo"]) < hoje)]
    for rot, lst in [("✅ Prontas para verificar", prontas), ("⏳ Executadas, aguardando a data de verificar", aguard),
                     ("⚠️ Planejadas com prazo vencido (foram feitas? marcar como executada ou descartar)", atras),
                     ("📋 Planejadas, dentro do prazo", plan)]:
        print(f"## {rot} ({len(lst)})\n"); print(REG.tabela(lst)); print()


def cmd_consultas(a):
    r = acao(a.id); hoje = d(a.hoje); exe = d(r["executada_em"])
    (a0, a1), (d0, d1) = janelas(exe, hoje, a.dias)
    if d1 < d0:
        sys.exit(f"Ainda não há nenhum dia completo depois da execução ({fd(exe)}). Verificar a partir de {fd(exe + dt.timedelta(days=2))}.")
    ids = [x.strip() for x in r["campanha_id"].split(",") if x.strip()]
    lst = ", ".join(f"'{i}'" for i in ids)
    print(f"# {r['id']} · {r['funil']} · {r['acao']}\n# executada em {fd(exe)} · ANTES {fd(a0)}–{fd(a1)} · DEPOIS {fd(d0)}–{fd(d1)}\n")
    print("-- DIA (banco, zoppy_postgres) -> salvar o resultado como voltou em dia.json")
    print(sql_compacto(["dia", "inv", "imp", "cliques", "alcance", "v3s", "v75"],
                       f"""select date::text dia, round(sum(spend),2) inv, sum(impressions) imp, sum(link_clicks) cliques,
  sum(reach) alcance, sum(three_second_video_plays) v3s, sum(video_p75_views) v75
from v_campaign_daily_facebook where campaign_id in ({lst}) and date between '{a0}' and '{d1}'
group by 1"""))
    print()
    if a.crm == "twenty":
        instrucao_twenty(a0, d1, ids)
        return
    h0, h1 = a0 - dt.timedelta(days=1), d1 + dt.timedelta(days=1)
    print("-- HUBSPOT (query_crm_data, verbosityLevel LOW). Uma por campanha; salvar o 'Dataset TSV' no arquivo indicado.")
    for cid in ids:
        base = (f"FROM DEAL WHERE pipeline = '70103329' AND createdate >= '{h0}' AND createdate <= '{h1}' "
                f"AND deal__utm_campaign = '{cid}' AND deal__origem_do_negocio LIKE '%fego%'")
        print(f"\n# campanha {cid}")
        print(f"leads.tsv: SELECT DATE_TRUNC(recent_conversion_date, 'DAY'), COUNT(*) FROM CONTACT WHERE recent_conversion_date >= '{h0}' "
              f"AND recent_conversion_date <= '{h1}' AND utm_campaign = '{cid}' GROUP BY DATE_TRUNC(recent_conversion_date, 'DAY') LIMIT 500")
        print(f"mql.tsv:   SELECT DATE_TRUNC(createdate, 'DAY'), COUNT(*) {base} GROUP BY DATE_TRUNC(createdate, 'DAY') LIMIT 500")
        print(f"ra.tsv:    SELECT DATE_TRUNC(createdate, 'DAY'), COUNT(*) {base} AND hs_v2_date_entered_135818547 IS NOT NULL "
              f"GROUP BY DATE_TRUNC(createdate, 'DAY') LIMIT 500")


def le_dias(path):
    """{data: valor}. Acha a coluna de data em cada linha e o valor na coluna '(Contagem)'/'(Soma)' (ou a ultima)."""
    out = {}
    if not os.path.exists(path):
        return None
    cab = None
    for l in open(path, encoding="utf-8"):
        cols = [c.strip() for c in l.rstrip("\n").split("\t")]
        if len(cols) < 2:
            continue
        i_d = next((i for i, c in enumerate(cols) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", c)), None)
        if i_d is None:
            cab = cols
            continue
        i_v = next((i for i, c in enumerate(cab or []) if c.startswith("(")), len(cols) - 1)
        out[d(cols[i_d])] = out.get(d(cols[i_d]), 0) + num(cols[i_v])
    return out


def cmd_relatorio(a):
    r = acao(a.id); hoje = d(a.hoje); exe = d(r["executada_em"])
    (a0, a1), (d0, d1) = janelas(exe, hoje, a.dias)
    crm, _ = fonte_crm(a.dados, a0, d1, ["leads", "mql", "ra"])
    dia = le_banco(a.dados, "dia")
    HS = {k: le_dias(os.path.join(a.dados, f"{k}.tsv")) for k in ["leads", "mql", "ra"]}
    faltou = [k for k, v in HS.items() if v is None]
    HS = {k: (v or {}) for k, v in HS.items()}

    def jan(x0, x1):
        n = (x1 - x0).days + 1
        m = {k: sum(num(q.get(k)) for q in dia if x0 <= d(q["dia"]) <= x1) for k in ["inv", "imp", "cliques", "alcance", "v3s", "v75"]}
        h = {k: sum(v for q, v in HS[k].items() if x0 <= q <= x1) for k in HS}
        return {"dias": n, "Verba/dia": m["inv"] / n, "CPM": div(m["inv"] * 1000, m["imp"]), "CTR": div(m["cliques"], m["imp"]),
                "CPC": div(m["inv"], m["cliques"]), "Hook": div(m["v3s"], m["imp"]), "Hold": div(m["v75"], m["v3s"]),
                "Lead/clique": div(h["leads"], m["cliques"]), "MQL/Lead": div(h["mql"], h["leads"]), "RA/MQL": div(h["ra"], h["mql"]),
                "CPL": div(m["inv"], h["leads"]), "CPMQL": div(m["inv"], h["mql"]), "CPRA": div(m["inv"], h["ra"]),
                "Leads/dia": h["leads"] / n, "MQL/dia": h["mql"] / n, "n": h, "inv": m["inv"]}

    A, B = jan(a0, a1), jan(d0, d1)
    fmt = {"Verba/dia": brl, "CPM": lambda x: brl(x, 2), "CPC": lambda x: brl(x, 2), "CPL": brl, "CPMQL": brl, "CPRA": brl,
           "CTR": lambda x: pct(x, 2), "Hook": pct, "Hold": pct, "Lead/clique": pct, "MQL/Lead": pct, "RA/MQL": pct,
           "Leads/dia": f1, "MQL/dia": f1}
    alvo = next((k for k in fmt if k.upper() == r["metrica"].strip().upper()), None)

    def melhora(k):
        if A[k] in (None, 0) or B[k] is None:
            return None
        v = B[k] / A[k] - 1
        return -v if k in MENOR_MELHOR else v

    o = []; p = o.append
    p(f"# Verificação — {r['id']} · {r['funil']}\n")
    if crm == "Twenty":
        p("**CRM:** Twenty · leads registrados em Medium Touch e No Touch.\n")
    p(f"**Ação:** {r['acao']} ({r['tipo']}) · executada em {fd(exe)}")
    p(f"**Causa atacada:** {r['causa'] or '—'}")
    p(f"**Métrica-alvo:** {r['metrica']} · antes (no plano): {r['valor_antes'] or '—'} · esperado: {r['valor_esperado'] or '—'}"
      + (f" · {r['melhora_esperada']}" if r["melhora_esperada"] else "") + "\n")
    p(f"| Métrica | Antes ({fd(a0)}–{fd(a1)}, {A['dias']} dias) | Depois ({fd(d0)}–{fd(d1)}, {B['dias']} dias) | Variação | |")
    p("|---|---|---|---|---|")
    for k in fmt:
        v = None if (A[k] in (None, 0) or B[k] is None) else B[k] / A[k] - 1
        m = melhora(k)
        sinal = "" if (m is None or k == "Verba/dia" or abs(m) < LIMITE) else ("🟢 melhorou" if m > 0 else "🔴 piorou")
        p(f"| {'**' + k + '** ← alvo' if k == alvo else k} | {fmt[k](A[k])} | {fmt[k](B[k])} | {'—' if v is None else f'{v:+.0%}'} | {sinal} |")
    p(f"| Volume (leads · MQL · RA) | {A['n']['leads']:.0f} · {A['n']['mql']:.0f} · {A['n']['ra']:.0f} | "
      f"{B['n']['leads']:.0f} · {B['n']['mql']:.0f} · {B['n']['ra']:.0f} | | |")

    if (A["MQL/Lead"] or 0) > 1 or (B["MQL/Lead"] or 0) > 1:
        p("")
        if crm == "Twenty":
            p("_MQL/Lead acima de 100% indica divergência na coleta. Confira se os MQLs pertencem à mesma base de leads antes de concluir._")
        else:
            p("_MQL/Lead acima de 100% = mais negócios criados que leads contados na janela (lead que já existia, ou formulário e negócio em dias diferentes). Ler pelo volume._")
    # outras acoes no mesmo funil dentro das janelas
    outras = [x for x in REG.le() if x["id"] != r["id"] and x["funil"].upper() == r["funil"].upper()
              and x["executada_em"] and a0 <= d(x["executada_em"]) <= d1]
    if outras:
        p("\n⚠️ **Outras ações no mesmo funil no período** (podem ter mexido no resultado): "
          + "; ".join(f"{x['id']} em {fd(d(x['executada_em']))}: {x['acao']}" for x in outras) + ".")
    vd = B["Verba/dia"] / A["Verba/dia"] - 1 if A["Verba/dia"] else None
    if vd is not None and abs(vd) >= .20:
        p(f"\n⚠️ A verba por dia mudou {vd:+.0%} entre as janelas: parte da variação pode vir disso, não da ação.")

    # veredito
    p("\n## Veredito sugerido\n")
    avisos = []
    if B["dias"] < 3:
        ver = "⏳ **Cedo demais**: menos de 3 dias completos depois da execução."
    elif alvo is None:
        ver = f"A métrica \"{r['metrica']}\" não é uma das que o script mede: a IA avalia pela tabela."
    else:
        m = melhora(alvo)
        base = {"Lead/clique": B["n"]["leads"], "CPL": B["n"]["leads"], "Leads/dia": B["n"]["leads"], "MQL/Lead": B["n"]["leads"],
                "CPMQL": B["n"]["mql"], "MQL/dia": B["n"]["mql"], "RA/MQL": B["n"]["mql"], "CPRA": B["n"]["ra"]}.get(alvo)
        if base is not None and base < 3:
            avisos.append(f"amostra pequena depois ({base:.0f}): leitura frágil")
        if alvo in ("RA/MQL", "CPRA") and (hoje - d1).days <= 3:
            avisos.append("RA dos últimos dias ainda não amadureceu")
        if min(A["n"]["mql"], B["n"]["mql"]) < 5:
            avisos.append(f"volumes pequenos ({A['n']['mql']:.0f} e {B['n']['mql']:.0f} MQL): oscilação normal pode explicar parte da variação")
        mc = melhora("CPMQL")
        if m is None:
            ver = f"**Inconclusivo**: sem {alvo} em uma das janelas."
            if B[alvo] is None and alvo in MENOR_MELHOR and B["inv"] > 0:
                ver = f"🔴 **Não funcionou (até aqui)**: gastou {brl(B['inv'])} depois e não gerou o resultado que forma o {alvo}."
        elif m >= LIMITE:
            ver = f"🟢 **Funcionou**: {alvo} melhorou {m:.0%} ({fmt[alvo](A[alvo])} → {fmt[alvo](B[alvo])})."
            if alvo != "CPMQL" and mc is not None and mc <= -LIMITE:
                ver = (f"🟡 **Parcial**: {alvo} melhorou {m:.0%}, mas o CPMQL piorou {-mc:.0%} "
                       f"({brl(A['CPMQL'])} → {brl(B['CPMQL'])}). A ponta mexeu e o resultado não acompanhou.")
        elif m <= -LIMITE:
            ver = f"🔴 **Piorou**: {alvo} piorou {-m:.0%} ({fmt[alvo](A[alvo])} → {fmt[alvo](B[alvo])})."
        else:
            ver = f"⚪ **Sem efeito claro**: {alvo} variou {m:+.0%} ({fmt[alvo](A[alvo])} → {fmt[alvo](B[alvo])}), dentro de ±{LIMITE:.0%}."
    p(ver + (" _(" + "; ".join(avisos) + ")_" if avisos else ""))
    p(f"\n_O veredito é sugestão do script (limite de ±{LIMITE:.0%}, provisório). A IA confere com as outras ações do período, a verba "
      f"e o que era esperado, e fecha com resultado e aprendizado._" + (f" Faltou do {crm}: {', '.join(faltou)}." if faltou else ""))
    print("\n".join(o))


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("pendentes"); s.add_argument("--hoje", required=True); s.set_defaults(fn=cmd_pendentes)
    for nome, fn in [("consultas", cmd_consultas), ("relatorio", cmd_relatorio)]:
        s = sub.add_parser(nome); s.add_argument("--id", required=True); s.add_argument("--hoje", required=True)
        s.add_argument("--dias", type=int, default=7); s.set_defaults(fn=fn)
        if nome == "relatorio":
            s.add_argument("--dados", required=True)
        else:
            s.add_argument("--crm", choices=("twenty", "hubspot"), default="hubspot")
    a = ap.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
