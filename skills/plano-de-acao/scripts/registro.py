#!/usr/bin/env python3
"""registro.py - registro das acoes do Projeto Mentalista (acoes.csv + aprendizados.md).

  add --json ARQ            adiciona acoes (lista de objetos) como 'planejada' e devolve os IDs
  lista [--status S] [--funil F]
  executa --id A-0001 --data AAAA-MM-DD [--obs TEXTO]
  fecha --id A-0001 --resultado funcionou|parcial|nao_funcionou|inconclusivo --depois TEXTO --aprendizado TEXTO [--data D]
  descarta --id A-0001 --motivo TEXTO

O local do registro fica no config.json da skill plano-de-acao (registro_dir) ou na variavel MENTALISTA_REGISTRO.
"""
import argparse, csv, datetime as dt, json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
_CFG = os.path.join(AQUI, "..", "config.json")
with open(_CFG, encoding="utf-8") as f:
    CFG = json.load(f)
_local = os.path.join(os.path.dirname(_CFG), "config.local.json")
if os.path.isfile(_local):
    with open(_local, encoding="utf-8") as f:
        CFG.update(json.load(f))
DIR = os.environ.get("MENTALISTA_REGISTRO") or CFG.get("registro_dir")
DIR = DIR or os.path.join(AQUI, "..", "..", "..", "registro")
DIR = os.path.abspath(os.path.expanduser(DIR))
ARQ = os.path.join(DIR, "acoes.csv")
APR = os.path.join(DIR, "aprendizados.md")

COLS = ["id", "criada_em", "funil", "campanha_id", "origem", "tipo", "acao", "causa", "metrica", "valor_antes",
        "valor_esperado", "melhora_esperada", "executa", "prazo", "verificar_em", "status", "executada_em",
        "valor_depois", "resultado", "aprendizado", "obs"]
TIPOS = ["Impacto", "Análise", "Enabler", "Padronização"]
ORIGENS = ["problema", "replicação"]
RESULTADOS = ["funcionou", "parcial", "nao_funcionou", "inconclusivo"]
OBRIG = ["funil", "tipo", "acao", "metrica", "prazo", "verificar_em"]


def le():
    if not os.path.exists(ARQ):
        return []
    with open(ARQ, encoding="utf-8-sig", newline="") as f:
        return [{c: (r.get(c) or "") for c in COLS} for r in csv.DictReader(f)]


def grava(rows):
    os.makedirs(DIR, exist_ok=True)
    with open(ARQ, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)


def acha(rows, i):
    r = next((x for x in rows if x["id"].upper() == i.upper()), None)
    if not r:
        sys.exit(f"ação {i} não existe no registro ({ARQ})")
    return r


def data(s):
    return dt.date.fromisoformat(s).isoformat()


def tabela(rows):
    if not rows:
        return "(nenhuma ação)"
    o = ["| ID | Funil | Tipo | Ação | Métrica | Antes → esperado | Prazo | Verificar | Status | Resultado |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        o.append(f"| {r['id']} | {r['funil']} | {r['tipo']} | {r['acao']} | {r['metrica']} | {r['valor_antes']} → {r['valor_esperado']} | "
                 f"{r['prazo']} | {r['verificar_em']} | {r['status']}" + (f" ({r['executada_em']})" if r["executada_em"] else "")
                 + f" | {r['resultado']} |")
    return "\n".join(o)


def cmd_add(a):
    novas = json.load(open(a.json, encoding="utf-8"))
    rows = le()
    n = max([int(r["id"].split("-")[1]) for r in rows] or [0])
    hoje = a.hoje or dt.date.today().isoformat()
    add = []
    for x in novas:
        falta = [k for k in OBRIG if not str(x.get(k, "")).strip()]
        if falta:
            sys.exit(f"ação sem {falta}: {x.get('acao', '')[:60]}")
        if x["tipo"] not in TIPOS:
            sys.exit(f"tipo '{x['tipo']}' inválido. Use: {TIPOS}")
        if x.get("origem") and x["origem"] not in ORIGENS:
            sys.exit(f"origem '{x['origem']}' inválida. Use: {ORIGENS}")
        n += 1
        r = {c: str(x.get(c, "")) for c in COLS}
        r.update(id=f"A-{n:04d}", criada_em=hoje, status="planejada", prazo=data(x["prazo"]), verificar_em=data(x["verificar_em"]),
                 executada_em="", valor_depois="", resultado="", aprendizado="")
        add.append(r)
    grava(rows + add)
    print(f"{len(add)} ação(ões) registrada(s) em {ARQ}\n")
    print(tabela(add))


def cmd_lista(a):
    rows = le()
    if a.status:
        rows = [r for r in rows if r["status"] == a.status]
    if a.funil:
        rows = [r for r in rows if r["funil"].upper() == a.funil.upper()]
    print(tabela(rows))


def cmd_executa(a):
    rows = le(); r = acha(rows, a.id)
    r["status"] = "executada"; r["executada_em"] = data(a.data)
    if a.obs:
        r["obs"] = (r["obs"] + " | " if r["obs"] else "") + a.obs
    grava(rows); print(tabela([r]))


def cmd_fecha(a):
    rows = le(); r = acha(rows, a.id)
    if a.resultado not in RESULTADOS:
        sys.exit(f"resultado inválido. Use: {RESULTADOS}")
    if r["status"] != "executada":
        sys.exit(f"{r['id']} está como '{r['status']}': só dá para fechar ação executada (use 'executa' antes, ou 'descarta').")
    r.update(status="verificada", resultado=a.resultado, valor_depois=a.depois, aprendizado=a.aprendizado)
    grava(rows)
    os.makedirs(DIR, exist_ok=True)
    novo = not os.path.exists(APR)
    with open(APR, "a", encoding="utf-8") as f:
        if novo:
            f.write("# APRENDIZADOS — Projeto Mentalista\n\nUm bloco por ação verificada. O que funcionou vira padrão; o que não funcionou vira aviso.\n")
        f.write(f"\n## {a.data or dt.date.today().isoformat()} · {r['funil']} · {r['id']} · {a.resultado}\n"
                f"- **Ação:** {r['acao']} ({r['tipo']}; executada em {r['executada_em'] or '—'})\n"
                f"- **Métrica:** {r['metrica']}: {r['valor_antes']} → esperado {r['valor_esperado']} → ficou {a.depois}\n"
                f"- **Aprendizado:** {a.aprendizado}\n")
    print(tabela([r])); print(f"\nAprendizado gravado em {APR}")


def cmd_descarta(a):
    rows = le(); r = acha(rows, a.id)
    r["status"] = "descartada"; r["obs"] = (r["obs"] + " | " if r["obs"] else "") + "descartada: " + a.motivo
    grava(rows); print(tabela([r]))


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("add"); s.add_argument("--json", required=True); s.add_argument("--hoje"); s.set_defaults(fn=cmd_add)
    s = sub.add_parser("lista"); s.add_argument("--status"); s.add_argument("--funil"); s.set_defaults(fn=cmd_lista)
    s = sub.add_parser("executa"); s.add_argument("--id", required=True); s.add_argument("--data", required=True); s.add_argument("--obs"); s.set_defaults(fn=cmd_executa)
    s = sub.add_parser("fecha"); s.add_argument("--id", required=True); s.add_argument("--resultado", required=True)
    s.add_argument("--depois", required=True); s.add_argument("--aprendizado", required=True); s.add_argument("--data"); s.set_defaults(fn=cmd_fecha)
    s = sub.add_parser("descarta"); s.add_argument("--id", required=True); s.add_argument("--motivo", required=True); s.set_defaults(fn=cmd_descarta)
    a = ap.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
