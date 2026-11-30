"""Busca criativos na planilha de anuncios (PAINEL ANUNCIOS) pelo codigo.

    python -X utf8 painel.py busca --codigos 491.1,186.1,742.1
    python -X utf8 painel.py busca --nomes "[175.1][1][meta][shopify][shopify][aberto][carrossel];;[491.1][7][Comunidade]..."

Com --nomes (nomenclatura completa do anúncio) a busca confere o FUNIL e o tipo (vídeo × estático):
o mesmo código pode existir em abas diferentes (ex.: 175.1 vídeo antigo de Consultoria × 175.1 carrossel do Shopify).

Devolve, por codigo: aba, status, funil, formato, angulo, mensagem, persona,
quem escreveu a copy, quem editou e o link do arquivo (coluna URL FINAL) e da copy, quando houver.
Só leitura (conta de serviço, escopo spreadsheets.readonly).
"""
import argparse, json, sys
import gspread
from google.oauth2.service_account import Credentials
from comum import config

CAMPOS = ["STATUS", "DATA PUBLICAÇÃO", "FUNIL", "LEVA", "FORMATO", "ÂNGULO", "MENSAGEM", "PERSONA", "HOOK", "PÚBLICO", "EDIÇÃO"]


def _norm(x):
    return (x or "").lower().replace("26", "").replace("zoppy-", "").replace("-", "").strip()


def busca(codigos, pistas=None):
    """pistas: {codigo: {"funil": "shopify", "video": True/False}} para desempatar."""
    pistas = pistas or {}
    c = config()
    cred = Credentials.from_service_account_file(c["conta_servico"], scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"])
    sh = gspread.authorize(cred).open_by_key(c["painel_anuncios_key"])
    cand = {k: [] for k in codigos}
    for aba in c["painel_abas"]:
        meta = sh.fetch_sheet_metadata(params={"ranges": f"'{aba}'!A1:Z2500", "includeGridData": "true",
                                              "fields": "sheets.data.rowData.values(formattedValue,hyperlink)"})
        linhas = meta["sheets"][0]["data"][0].get("rowData", [])
        if not linhas:
            continue
        cab = [(x.get("formattedValue") or "").strip().upper() for x in linhas[0].get("values", [])]
        try:
            i_cod, i_ver = cab.index("CÓDIGO"), cab.index("VERSÃO")
        except ValueError:
            continue
        for rd in linhas[1:]:
            v = rd.get("values", [])
            g = lambda i: (v[i].get("formattedValue") or "").strip() if i < len(v) else ""
            k = f"{g(i_cod)}.{g(i_ver)}"
            if k not in cand:
                continue
            r = {"codigo": k, "aba": aba}
            for i, nome in enumerate(cab):
                if i >= len(v) or not nome:
                    continue
                val, link = g(i), v[i].get("hyperlink")
                if nome == "URL FINAL":
                    r["arquivo"] = link or ""
                elif nome == "COPY":  # duas colunas COPY: uma é o link (📂), a outra é quem escreveu
                    if val == "📂" or link:
                        r["copy_link"] = link or ""
                    elif val:
                        r["copy_autor"] = val
                elif nome.startswith("STATUS"):
                    r.setdefault("status", val)
                elif nome in CAMPOS and val:
                    r[nome.lower()] = val
            cand[k].append(r)
    res = {}
    for k, rs in cand.items():
        pi = pistas.get(k, {})
        if pi.get("funil"):
            rs2 = [r for r in rs if _norm(r.get("funil")) and (_norm(r.get("funil")) in _norm(pi["funil"]) or _norm(pi["funil"]) in _norm(r.get("funil")))]
            rs = rs2 or rs
        if "video" in pi:
            rs2 = [r for r in rs if ("ESTÁTICO" not in r["aba"]) == pi["video"]]
            rs = rs2 or rs
        if not rs:
            res[k] = None
        else:
            res[k] = dict(rs[0], ambiguo=f"{len(rs)} linhas com esse código" if len(rs) > 1 else "")
            if pi.get("funil") and _norm(rs[0].get("funil")) and _norm(pi["funil"]) not in _norm(rs[0].get("funil")) and _norm(rs[0].get("funil")) not in _norm(pi["funil"]):
                res[k]["aviso"] = f"funil da planilha ({rs[0].get('funil')}) diferente do anúncio ({pi['funil']}): provavelmente outro criativo com o mesmo código"
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("busca"); b.add_argument("--codigos"); b.add_argument("--nomes")
    a = ap.parse_args()
    import re
    pistas, cods = {}, []
    if a.nomes:
        for n in [x.strip() for x in a.nomes.split(";;") if x.strip()]:
            toks = [t for t in re.split(r"[\[\]]", n) if t]
            k = toks[0]
            fun = next((t for t in toks[1:] if not t.isdigit() and t.lower() not in ("meta", "f1", "f2", "aberto")), "")
            pistas[k] = {"funil": fun, "video": toks[-1].lower() in ("video", "vídeo")}
            cods.append(k)
    if a.codigos:
        cods += [x.strip() for x in a.codigos.split(",") if x.strip()]
    res = busca(cods, pistas)
    for k, r in res.items():
        if r is None:
            print(f"- {k}: não está na planilha de anúncios (abas {', '.join(config()['painel_abas'])})")
        else:
            print(f"- {k}: " + " · ".join(f"{c}={v}" for c, v in r.items() if c != "codigo" and v))
