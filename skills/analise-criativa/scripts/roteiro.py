"""Lê os roteiros dos anúncios (fala do vídeo) na pasta "COPYS DOS ADS" do Drive.

A pasta está liberada por link: a leitura é pela página pública do Drive (lista da pasta)
e pela exportação em texto do Google Docs. Não usa a API do Drive nem a conta de serviço.

    python -X utf8 roteiro.py lista                       # pastas por funil e docs gerais
    python -X utf8 roteiro.py lista --funil COMUNIDADE    # docs (levas) do funil
    python -X utf8 roteiro.py busca --nomes "[707.1][8][Comunidade]...;;[742.1][15][plano26]..." [--saida roteiros.json]

Organização (nov/2026): uma pasta por funil, um doc por leva ("ADS - COMUNIDADE - L8").
- Levas novas: cada roteiro começa numa linha com o código ("[700.1] - COMUNIDADE", "AD 719 - COMUNIDADE (LO-FI)")
  ou com o código no fim ("AD 02 - TALKING HEAD - ... [651]").
- Levas antigas: só "AD 01", "AD 02"... → a busca casa pela MENSAGEM do anúncio (nomenclatura) e marca CONFIRMAR.
Há também docs gerais na raiz ("ROTEIROS GERAL - S2 NOVEMBRO", "CAIXINHAS DE PERGUNTA - NOVEMBRO").
Ordem da busca: doc da leva do anúncio → outros docs do funil → docs gerais → semelhança pela mensagem (doc da leva).
O roteiro é o texto ESCRITO para gravar: a edição final pode cortar ou mudar falas.
"""
import argparse, html, json, os, re, unicodedata
import requests
from comum import config, biblioteca

CAB = re.compile(r"^\s*(?:AD\s*)?\[?\s*(\d{3})(?:\.(\d+))?\s*\]?\s*[-–—:]", re.I)
AD_N = re.compile(r"^\s*AD\s*0?(\d{1,2})\b(?!\s*\d)", re.I)
COD_FIM = re.compile(r"\[(\d{3})(?:\.(\d+))?\]\s*$")


def _norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s)


def _tokens(s):
    s = unicodedata.normalize("NFKD", (s or "").lower()).encode("ascii", "ignore").decode()
    return {t for t in re.findall(r"[a-z0-9]+", s) if len(t) >= 3}


def lista_pasta(fid):
    h = requests.get(f"https://drive.google.com/embeddedfolderview?id={fid}", timeout=40).text
    out = []
    for href, nome in re.findall(r'<a href="([^"]+)"[^>]*>.*?<div class="flip-entry-title">(.*?)</div>', h, re.S):
        m = re.search(r"/folders/([\w-]+)|/d/([\w-]+)|id=([\w-]+)", href)
        i = next(g for g in m.groups() if g) if m else ""
        tipo = "pasta" if "/folders/" in href else "doc" if "document" in href else "outro"
        out.append({"tipo": tipo, "nome": html.unescape(nome).strip(), "id": i})
    return out


def texto_doc(did):
    t = requests.get(f"https://docs.google.com/document/d/{did}/export?format=txt", timeout=40).content.decode("utf-8-sig", errors="replace")
    d = os.path.join(biblioteca(), "roteiros")
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, f"{did}.txt"), "w", encoding="utf-8").write(t)  # cópia local da última leitura
    return t


def blocos(texto):
    """Lista de {chave, cabecalho, texto}. chave = código ('700.1', '719') quando o cabeçalho traz o código;
    senão 'AD 02' (docs antigos numeram por ordem)."""
    out, atual = [], None
    for linha in texto.splitlines():
        curta = len(linha) < 160
        m = CAB.match(linha) if curta else None
        m3 = AD_N.match(linha) if curta else None
        m2 = COD_FIM.search(linha.strip()) if (curta and m3) else None
        if m or m2 or m3:
            if atual:
                out.append(atual)
            g = m or m2
            if g:
                chave = g.group(1) + (f".{g.group(2)}" if g.group(2) else "")
            else:
                chave = f"AD {int(m3.group(1)):02d}"
            atual = {"chave": chave, "cabecalho": linha.strip(), "linhas": [linha.strip()]}
        elif atual:
            atual["linhas"].append(linha.rstrip())
    if atual:
        out.append(atual)
    for b in out:
        b["texto"] = re.sub(r"\n{3,}", "\n\n", "\n".join(b.pop("linhas")).strip())
    return out


def pasta_do_funil(funil, raiz):
    alias = config().get("pastas_roteiro_alias", {})
    alvo = _norm(alias.get((funil or "").upper(), funil))
    pastas = [x for x in raiz if x["tipo"] == "pasta"]
    exata = next((p for p in pastas if _norm(p["nome"]) == alvo), None)
    return exata or next((p for p in pastas if alvo and (alvo in _norm(p["nome"]) or _norm(p["nome"]) in alvo)), None)


def _leva_do_doc(nome):
    m = re.search(r"\bL\s?(\d+)\b", nome, re.I)
    return int(m.group(1)) if m else None


def _quebra_nome(nome):
    toks = [t for t in re.split(r"[\[\]]", nome) if t]
    cod = toks[0]
    leva = next((int(t) for t in toks[1:3] if t.isdigit()), None)
    funil = next((t for t in toks[1:] if not t.isdigit() and t.lower() not in ("meta", "f1", "f2", "aberto")), "")
    mensagem = toks[-2] if len(toks) >= 3 else ""  # [...][mensagem][tipo]
    return cod, leva, funil, mensagem


def busca(nomes):
    raiz = lista_pasta(config()["pasta_copy_drive"])
    gerais = [x for x in raiz if x["tipo"] == "doc"]
    cache_docs, cache_txt, res = {}, {}, {}

    def blocos_do(dc):
        if dc["id"] not in cache_txt:
            cache_txt[dc["id"]] = blocos(texto_doc(dc["id"]))
        return cache_txt[dc["id"]]

    for nome in nomes:
        cod, leva, funil, mensagem = _quebra_nome(nome)
        p = pasta_do_funil(funil, raiz)
        docs = []
        if p:
            if p["id"] not in cache_docs:
                cache_docs[p["id"]] = [x for x in lista_pasta(p["id"]) if x["tipo"] == "doc"]
            docs = sorted(cache_docs[p["id"]], key=lambda x: 0 if _leva_do_doc(x["nome"]) == leva else 1)
        achado = None
        base = cod.split(".")[0]
        for dc in docs + gerais:
            bl = blocos_do(dc)
            b = next((x for x in bl if x["chave"] == cod), None)
            if not b and cod.endswith(".1"):
                b = next((x for x in bl if x["chave"] == base), None)
            if b:
                achado = {"codigo": cod, "doc": dc["nome"], "doc_id": dc["id"], "roteiro": b["texto"],
                          "obs": "" if b["chave"] == cod else f"no doc o roteiro está como '{b['chave']}' (sem versão)"}
                break
        if not achado and mensagem:
            alvo = _tokens(mensagem.replace("_", " "))
            melhor = None
            for dc in docs:
                if _leva_do_doc(dc["nome"]) != leva:
                    continue
                for x in blocos_do(dc):
                    sc = len(alvo & _tokens(x["cabecalho"] + " " + x["texto"][:400]))
                    if sc and (not melhor or sc > melhor[0]):
                        melhor = (sc, dc, x)
            if melhor:
                achado = {"codigo": cod, "doc": melhor[1]["nome"], "doc_id": melhor[1]["id"], "roteiro": melhor[2]["texto"],
                          "obs": f"CONFIRMAR: achado por semelhança com a mensagem '{mensagem}' ({melhor[2]['cabecalho'][:60]})"}
        res[cod] = achado or {"codigo": cod, "doc": None, "roteiro": None,
                              "obs": f"não achei (pasta do funil: {p['nome'] if p else 'não encontrada'}; leva {leva}; mensagem '{mensagem}')"}
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    l = sub.add_parser("lista"); l.add_argument("--funil")
    b = sub.add_parser("busca"); b.add_argument("--nomes", required=True); b.add_argument("--saida")
    a = ap.parse_args()
    if a.cmd == "lista":
        raiz = lista_pasta(config()["pasta_copy_drive"])
        if a.funil:
            p = pasta_do_funil(a.funil, raiz)
            print(f"Pasta: {p['nome'] if p else 'não encontrada'}")
            for x in (lista_pasta(p["id"]) if p else []):
                print(f"- {x['nome']}")
        else:
            for x in raiz:
                print(f"- [{x['tipo']}] {x['nome']}")
    else:
        res = busca([x.strip() for x in a.nomes.split(";;") if x.strip()])
        for k, r in res.items():
            print(f"## {k} — {r['doc'] or 'sem roteiro'}{' · ' + r['obs'] if r.get('obs') else ''}")
            if r["roteiro"]:
                print(r["roteiro"][:1800] + ("…" if len(r["roteiro"]) > 1800 else ""))
            print()
        if a.saida:
            json.dump(res, open(a.saida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
