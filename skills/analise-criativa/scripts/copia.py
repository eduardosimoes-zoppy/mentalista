"""Mede o que é objetivo na copy dos anúncios (o julgamento do checklist é da IA).

    python -X utf8 copia.py mede --json copy.json [--lp lp.json]

copy.json: a saída do `meta_criativo.py textos` (ou uma lista de {"codigo", "ad_id", "body", "title", "cta"}).
Anúncio com várias versões de texto traz "bodies"/"titles": cada versão é medida.
Carrossel traz "cards": título e descrição de cada card.
Com --lp, mostra quais palavras da promessa do anúncio aparecem na primeira dobra da LP (apoio para o casamento).
"""
import argparse, json, re
from comum import config

PARE = set("a o e é de da do das dos que para com sem um uma na no nas nos em por se sua seu seus suas mais você voce como ao à às pra the".split())


def palavras(t):
    return {w for w in re.findall(r"[a-zà-ú0-9%]+", (t or "").lower()) if len(w) > 3 and w not in PARE}


def _versoes(x):
    bodies = x.get("bodies") or ([x["body"]] if x.get("body") else [])
    titles = x.get("titles") or ([x["title"]] if x.get("title") else [])
    return [b.strip() for b in bodies if b], [t.strip() for t in titles if t]


def _mede_texto(body, title, c, lp):
    linha1 = body[:125]
    frases = [f for f in re.split(r"(?<=[.!?])\s+|\n+", body) if f.strip()]
    numeros = re.findall(r"(?:R\$\s?)?\+?\d[\d.,]*\s?(?:%|mil|x|dias|lojas|clientes)?", body + " " + title)
    qual = sorted({t.strip() for t in c["termos_qualificacao"] if t.lower() in body.lower() or t.lower() in title.lower()})
    emojis = len(re.findall(r"[\U0001F300-\U0001FAFF☀-➿]", body))
    print(f"  - Primeira linha (até o 'ver mais'): \"{linha1}{'…' if len(body) > 125 else ''}\"")
    print(f"  - Tamanho: {len(body)} caracteres · {len(frases)} frases · {emojis} emojis")
    print(f"  - Números citados: {', '.join(n.strip() for n in numeros if n.strip()) or 'nenhum'}")
    print(f"  - Termos de qualificação (fala com quem fatura?): {', '.join(qual) or 'nenhum'}")
    if lp:
        dobra = lp.get("primeira_dobra_aprox", "") + " " + " ".join(lp.get("h1", []))
        comum = sorted(palavras(body[:300] + " " + title) & palavras(dobra))
        print(f"  - Palavras do anúncio que aparecem na primeira dobra da LP: {', '.join(comum) or 'nenhuma'}")


def mede(itens, lp=None):
    c = config()
    # mesma copy em vários anúncios: a diferença entre eles está na peça (vídeo/arte), não no texto
    grupos = {}
    for x in itens:
        b, t = _versoes(x)
        if b or t:
            grupos.setdefault((tuple(b), tuple(t)), []).append(x.get("codigo") or x.get("ad_id"))
    for _, cods in grupos.items():
        if len(cods) > 1:
            print(f"⚠️ **Copy idêntica em {', '.join(cods)}** (texto e título iguais). A diferença de resultado entre eles NÃO vem da copy: olhar o vídeo/arte. Avaliar a copy uma vez só, como copy do funil.\n")
    for x in itens:
        bodies, titles = _versoes(x)
        st = f" · {x['status']}" if x.get("status") else ""
        print(f"## {x.get('codigo')} (ad {x.get('ad_id', '—')}{st})")
        if x.get("links"):
            print(f"- Link: {', '.join(x['links'])}" + (f" · url_tags: {x['url_tags']}" if x.get("url_tags") else ""))
        if x.get("cards"):
            print(f"- Carrossel com {len(x['cards'])} cards:")
            for i, cd in enumerate(x["cards"], 1):
                print(f"  {i}. \"{cd.get('titulo') or '—'}\" — {cd.get('descricao') or ''}")
        if not bodies and not titles:
            print("- Sem texto no criativo.\n")
            continue
        print(f"- CTA: {x.get('cta') or '—'} · {len(bodies)} versão(ões) de texto · {len(titles)} de título")
        for i, t in enumerate(titles, 1):
            print(f"- Título {i}: \"{t}\"")
        for i, b in enumerate(bodies, 1):
            print(f"- Texto {i}:")
            _mede_texto(b, titles[0] if titles else "", c, lp)
        print()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("mede"); m.add_argument("--json", required=True); m.add_argument("--lp")
    a = ap.parse_args()
    with open(a.json, encoding="utf-8") as f:
        itens = json.load(f)
    lp = None
    if a.lp:
        with open(a.lp, encoding="utf-8") as f:
            lp = json.load(f)
    mede(itens, lp)
