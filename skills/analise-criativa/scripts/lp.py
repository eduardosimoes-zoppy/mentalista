"""Extrai o que importa de uma LP (sem navegador): texto na ordem, título, primeira dobra,
botões, formulário, provas e termos de qualificação.

    python -X utf8 lp.py extrai --url https://www.zoppy.com.br/comunidade [--saida lp.json]

O que é VISUAL (print no celular, formulário renderizado, velocidade/LCP) a IA faz no navegador
do painel, seguindo o SKILL.md. Este script dá a base de texto.
"""
import argparse, json, re, time
from html.parser import HTMLParser
import requests
from comum import config

IGNORA = {"script", "style", "noscript", "svg", "template", "head"}
BLOCO = {"h1", "h2", "h3", "h4", "p", "li", "a", "button", "div", "section", "span", "label"}


class Leitor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.pilha, self.blocos, self.ctas, self.titulo, self.meta = [], [], [], "", {}
        self._t, self._ign, self._a = [], 0, None
        self.iframes = []

    def handle_starttag(self, tag, attrs):
        at = dict(attrs)
        if tag in IGNORA:
            self._ign += 1
        if tag == "meta" and at.get("name") in ("description",) or at.get("property") in ("og:title", "og:description"):
            self.meta[at.get("name") or at.get("property")] = at.get("content", "")
        if tag in ("a", "button"):
            self._a = {"tag": tag, "href": at.get("href", ""), "txt": []}
        if tag == "iframe":
            if at.get("srcdoc") or "googletagmanager" not in at.get("src", ""):  # o iframe padrão do GTM não conta
                self.iframes.append("srcdoc (página embutida)" if at.get("srcdoc") else at.get("src", ""))
            if at.get("srcdoc"):  # LP montada dentro de um iframe: ler o conteúdo dele também
                sub = Leitor(); sub.feed(at["srcdoc"])
                self.blocos += sub.blocos; self.ctas += sub.ctas; self.iframes += sub.iframes
        self.pilha.append(tag)

    def handle_endtag(self, tag):
        if tag in IGNORA and self._ign:
            self._ign -= 1
        if tag in ("a", "button") and self._a is not None:
            t = " ".join(" ".join(self._a["txt"]).split())
            if t:
                self.ctas.append({"texto": t, "href": self._a["href"]})
            self._a = None
        if self.pilha:
            self.pilha.pop()

    def handle_data(self, data):
        if self._ign:
            return
        t = " ".join(data.split())
        if not t:
            return
        tag = next((x for x in reversed(self.pilha) if x in BLOCO or x == "title"), "")
        if tag == "title":
            self.titulo += t
            return
        if self._a is not None:
            self._a["txt"].append(t)
        nivel = next((x for x in reversed(self.pilha) if x in ("h1", "h2", "h3")), "")
        if self.blocos and self.blocos[-1][0] == nivel and nivel:
            self.blocos[-1][1] += " " + t
        else:
            self.blocos.append([nivel, t])


def extrai(url):
    c = config()
    t0 = time.time()
    r = requests.get(url, timeout=40, headers={"User-Agent": "Mozilla/5.0 (Linux; Android 13) Mobile"})
    dt = time.time() - t0
    h = r.content.decode("utf-8", errors="replace")
    L = Leitor(); L.feed(h)
    # tira repetição: faixas rolando (marquee) e texto duplicado para leitor de tela
    vistos, blocos = {}, []
    for n, t in L.blocos:
        t = re.sub(r"\b(\w+)( \1\b)+", r"\1", t)  # "Supere Supere" -> "Supere"
        vistos[t] = vistos.get(t, 0) + 1
        if vistos[t] > 2 or (blocos and blocos[-1][1] == t):
            continue
        blocos.append((n, t))
    L.blocos = blocos
    texto = [t for _, t in L.blocos]
    corrido = " ".join(texto)
    palavras = corrido.split()
    h1 = list(dict.fromkeys(t for n, t in L.blocos if n == "h1"))
    h2 = list(dict.fromkeys(t for n, t in L.blocos if n in ("h2", "h3")))
    cont = {}
    for x in L.ctas:
        if len(x["texto"]) <= 60:
            cont.setdefault(x["texto"], {"vezes": 0, "href": set()})
            cont[x["texto"]]["vezes"] += 1; cont[x["texto"]]["href"].add(x["href"])
    saidas = sorted({x["href"] for x in L.ctas if x["href"].startswith("http") and "zoppy.com.br" not in x["href"]})
    low = h.lower()
    forms = [n for n, ok in [("formulário HTML", "<form" in low), ("HubSpot", "hsforms" in low or "hs-form" in low or "js.hsforms" in low),
                              ("Typebot", "typebot" in low), ("âncora #forms", "#forms" in low), ("Framer", "framer" in low)] if ok]
    qual = sorted({t.strip() for t in c["termos_qualificacao"] if t.lower() in corrido.lower()})
    provas = re.findall(r"[^.!?]{0,40}(?:\+?\d[\d.,]*\s?(?:mil|%|lojas|clientes|marcas)|mais de \d[\d.,]*\s?\w+)[^.!?]{0,30}", corrido, re.I)
    return {
        "url": url, "status": r.status_code, "resposta_servidor_s": round(dt, 2), "html_kb": len(h) // 1024,
        "titulo_aba": L.titulo, "meta": L.meta, "h1": h1, "subtitulos": h2[:25],
        "primeira_dobra_aprox": " ".join(palavras[:70]),
        "ctas": [{"texto": k, "vezes": v["vezes"], "destinos": sorted(v["href"])[:3]} for k, v in sorted(cont.items(), key=lambda kv: -kv[1]["vezes"])][:15],
        "links_de_saida": saidas[:15], "formulario_detectado": forms,
        "termos_qualificacao": qual, "provas": [" ".join(p.split()) for p in provas][:12],
        "palavras": len(palavras), "texto": texto[:400], "iframes": L.iframes,
    }


def imprime(d):
    print(f"# LP — {d['url']}")
    print(f"HTTP {d['status']} · servidor {d['resposta_servidor_s']} s · HTML {d['html_kb']} KB · {d['palavras']} palavras")
    print(f"Título da aba: {d['titulo_aba']}")
    print(f"H1: {' | '.join(d['h1']) or '— (sem H1)'}")
    print(f"Primeira dobra (aprox., primeiras 70 palavras): {d['primeira_dobra_aprox']}")
    print("Subtítulos: " + " · ".join(d["subtitulos"][:12]))
    print("Botões/links (texto × vezes): " + " · ".join(f"\"{c['texto']}\"×{c['vezes']} → {','.join(c['destinos'])}" for c in d["ctas"][:10]))
    print(f"Links de saída do site: {', '.join(d['links_de_saida']) or 'nenhum'}")
    print(f"Formulário detectado no HTML: {', '.join(d['formulario_detectado']) or 'nenhum (pode ser carregado por script: conferir no navegador)'}")
    if d["iframes"]:
        print(f"⚠️ Conteúdo em iframe: {', '.join(d['iframes'][:4])}. Conferir se o formulário dentro do iframe recebe as UTMs da página (rastreio).")
    print(f"Termos de qualificação: {', '.join(d['termos_qualificacao']) or 'nenhum'}")
    print("Provas: " + (" | ".join(d["provas"][:8]) or "nenhuma"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extrai"); e.add_argument("--url", required=True); e.add_argument("--saida")
    a = ap.parse_args()
    d = extrai(a.url)
    imprime(d)
    if a.saida:
        with open(a.saida, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
