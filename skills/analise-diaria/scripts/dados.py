#!/usr/bin/env python3
"""dados.py - leitura dos resultados do banco (MCP zoppy_postgres), usada pelas skills do Projeto Mentalista.

As consultas do banco saem "compactadas": uma linha so, com o cabecalho e todas as linhas juntas num texto
(colunas separadas por TAB, linhas por quebra de linha). Assim o resultado do MCP e pequeno e pode ser salvo
EXATAMENTE como voltou, sem transcrever linha por linha.

le_banco(pasta, nome) aceita qualquer um destes formatos no arquivo <nome>.json (ou .txt / .tsv):
  - o resultado compactado como o MCP devolve:  [{"dados": "col1\\tcol2\\nv1\\tv2\\n..."}]
  - so o texto compactado (com TAB e quebras de linha reais, ou com \\t e \\n escritos)
  - o formato antigo: lista JSON de objetos, uma linha por objeto
"""
import json, os


def sql_compacto(colunas, sql_interno):
    """Embrulha uma consulta para devolver uma linha so: cabecalho + linhas, separadas por TAB / quebra de linha."""
    cab = "\t".join(colunas)
    campos = ", ".join(f"coalesce({c}::text, '')" for c in colunas)
    return (f"select concat_ws(chr(10), '{cab}'".replace("\t", "' || chr(9) || '")
            + f", string_agg(concat_ws(chr(9), {campos}), chr(10))) as dados\nfrom (\n{sql_interno}\n) q;")


def le_banco(pasta, nome, obrigatorio=True):
    path = next((os.path.join(pasta, nome + e) for e in (".json", ".txt", ".tsv") if os.path.exists(os.path.join(pasta, nome + e))), None)
    if not path:
        if obrigatorio:
            raise SystemExit(f"faltou o arquivo {nome}.json na pasta {pasta}")
        return []
    raw = open(path, encoding="utf-8-sig").read().strip()
    try:
        obj = json.loads(raw)
    except ValueError:
        obj = None
    txt = None
    if isinstance(obj, list):
        if not obj:
            return []
        if isinstance(obj[0], dict) and len(obj) == 1 and len(obj[0]) == 1:
            v = next(iter(obj[0].values()))
            if v is None:
                return []
            if isinstance(v, str) and ("\t" in v or "\n" in v or "\\t" in v):
                txt = v
        if txt is None:
            return obj  # formato antigo: uma linha por objeto
    elif isinstance(obj, dict) and len(obj) == 1:
        txt = next(iter(obj.values())) or ""
    elif isinstance(obj, str):
        txt = obj
    else:
        txt = raw
    if "\t" not in txt and "\\t" in txt:
        txt = txt.replace("\\t", "\t").replace("\\n", "\n")
    linhas = [l for l in txt.replace("\r", "").split("\n") if l.strip()]
    if not linhas:
        return []
    cab = [c.strip() for c in linhas[0].split("\t")]
    return [dict(zip(cab, l.split("\t"))) for l in linhas[1:]]
