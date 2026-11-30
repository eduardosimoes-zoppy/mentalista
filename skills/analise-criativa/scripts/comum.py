"""Funcoes comuns da analise-criativa: config, checklist e leitura da planilha de anuncios."""
import json, os, re

PASTA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def config():
    with open(os.path.join(PASTA, "config.json"), encoding="utf-8") as f:
        valores = json.load(f)
    local = os.path.join(PASTA, "config.local.json")
    if os.path.isfile(local):
        with open(local, encoding="utf-8") as f:
            valores.update(json.load(f))
    valores["conta_servico"] = os.environ.get("GOOGLE_SA_JSON") or valores["conta_servico"]
    return valores


def checklist():
    with open(os.path.join(PASTA, "checklist.json"), encoding="utf-8") as f:
        return json.load(f)


def codigo(nome):
    """[491.1][7][Comunidade]... -> 491.1"""
    m = re.search(r"\[(\d+\.\d+)\]", nome or "")
    return m.group(1) if m else None


def biblioteca():
    d = os.environ.get("MENTALISTA_BIBLIOTECA") or config()["biblioteca_dir"]
    d = d or os.path.join(PASTA, "..", "..", "biblioteca")
    d = os.path.abspath(os.path.expanduser(d))
    for sub in ("criativos", "lps"):
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    return d
