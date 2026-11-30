"""Guarda a análise na biblioteca (Projeto Mentalista/biblioteca) e registra as etiquetas.

    python -X utf8 ficha.py salvar --json ficha.json
    python -X utf8 ficha.py lista
    python -X utf8 ficha.py mostra --id 491.1

ficha.json:
{
  "tipo": "criativo" | "lp" | "copy", "id": "491.1" | "comunidade" | "COMUNIDADE", "funil": "COMUNIDADE", "data": "AAAA-MM-DD",
  "status": "ativo" | "desligado em DD/MM (referência)",
  "fonte": {"ad_id": "...", "url": "...", "planilha": {...}},
  "conteudo": {"titulo": "...", "texto": "...", "primeira_dobra": "..."},
  "numeros": "CPL R$ 166 · 2 MQL · CPMQL R$ 331 (mês)",
  "lentes": {"copy": [{"id": "C1", "nota": "⚠️", "porque": "..."}], "lp": [...], "casamento": [...]},
  "resumo": "uma frase", "sugestoes": ["..."]
}

Cada item avaliado vira uma linha em etiquetas.csv (data, tipo, id, funil, lente, item, nota):
é essa tabela que, com o tempo, cruza qualidade × resultado do HubSpot.
"""
import argparse, csv, json, os
from comum import biblioteca, checklist

COLS = ["data", "tipo", "id", "funil", "lente", "item", "nota"]


def salvar(f):
    d = json.load(open(f, encoding="utf-8"))
    base = biblioteca()
    ck = checklist()
    nomes = {i["id"]: i["item"] for l in ("copy", "roteiro", "video", "arte", "lp", "casamento") if l in ck for i in ck[l]}
    PASTAS = {"criativo": "criativos", "lp": "lps", "copy": "copys"}
    ROTULO = {"criativo": "Criativo", "lp": "LP", "copy": "Copy do funil"}
    pasta = os.path.join(base, PASTAS[d["tipo"]])
    os.makedirs(pasta, exist_ok=True)
    arq = os.path.join(pasta, f"{d['id']}.md")
    anterior = open(arq, encoding="utf-8").read() if os.path.exists(arq) else ""
    hist = anterior.split("\n## Histórico\n", 1)[1] if "\n## Histórico\n" in anterior else ""
    if anterior:
        ult = anterior.split("\n## Histórico\n", 1)[0]
        hist = f"\n<details><summary>Análise anterior</summary>\n\n{ult}\n</details>\n" + hist
    L = [f"# {ROTULO[d['tipo']]} {d['id']} — {d.get('funil', '')}",
         f"_Análise de {d['data']}_\n"]
    if d.get("status"):
        L.append(f"**Status no Meta:** {d['status']}\n")
    if d.get("resumo"):
        L.append(f"**Resumo:** {d['resumo']}\n")
    if d.get("numeros"):
        L.append(f"**Números (HubSpot):** {d['numeros']}\n")
    for k, v in (d.get("fonte") or {}).items():
        L.append(f"- {k}: {json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v}")
    for k, v in (d.get("conteudo") or {}).items():
        L.append(f"\n**{k.replace('_', ' ').capitalize()}:**\n\n> " + str(v).replace("\n", "\n> "))
    for lente, itens in (d.get("lentes") or {}).items():
        L.append(f"\n## Lente: {lente}\n\n| Item | Nota | Por quê |\n|---|---|---|")
        for i in itens:
            L.append(f"| {i['id']} {nomes.get(i['id'], '')} | {i['nota']} | {i.get('porque', '')} |")
    if d.get("sugestoes"):
        L.append("\n## Sugestões\n\n" + "\n".join(f"- {s}" for s in d["sugestoes"]))
    L.append("\n## Histórico\n" + hist)
    open(arq, "w", encoding="utf-8").write("\n".join(L))
    # etiquetas
    et = os.path.join(base, "etiquetas.csv")
    linhas = list(csv.DictReader(open(et, encoding="utf-8"))) if os.path.exists(et) else []
    linhas = [r for r in linhas if not (r["data"] == d["data"] and r["tipo"] == d["tipo"] and r["id"] == d["id"])]
    for lente, itens in (d.get("lentes") or {}).items():
        for i in itens:
            linhas.append({"data": d["data"], "tipo": d["tipo"], "id": d["id"], "funil": d.get("funil", ""),
                           "lente": lente, "item": i["id"], "nota": i["nota"]})
    with open(et, "w", encoding="utf-8", newline="") as fo:
        w = csv.DictWriter(fo, fieldnames=COLS); w.writeheader(); w.writerows(linhas)
    print(f"ficha salva: {arq}\netiquetas: {et} ({sum(len(v) for v in (d.get('lentes') or {}).values())} itens)")


def lista():
    base = biblioteca()
    for sub in ("copys", "criativos", "lps"):
        if not os.path.isdir(os.path.join(base, sub)):
            continue
        fs = sorted(os.listdir(os.path.join(base, sub)))
        print(f"{sub}: {', '.join(x[:-3] for x in fs if x.endswith('.md')) or 'nenhuma'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("salvar"); s.add_argument("--json", required=True)
    sub.add_parser("lista")
    m = sub.add_parser("mostra"); m.add_argument("--id", required=True)
    a = ap.parse_args()
    if a.cmd == "salvar":
        salvar(a.json)
    elif a.cmd == "lista":
        lista()
    else:
        base = biblioteca()
        for sub_ in ("copys", "criativos", "lps"):
            p = os.path.join(base, sub_, f"{a.id}.md")
            if os.path.exists(p):
                print(open(p, encoding="utf-8").read())
