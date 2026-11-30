#!/usr/bin/env python3
"""esperado.py - le o OQT ("o que eu quero ter") da aba 'Previsao <Mes>' da planilha de planejamento
e devolve, por funil, o esperado do mes inteiro e o esperado proporcional aos dias que ja passaram.

Uso:  python -X utf8 esperado.py --ate 2026-11-09 [--mes Novembro] [--bloco OQT|OT]
Saida: JSON no stdout.

Le a planilha so para leitura. Onde ela esta fica no config.json da skill (planilha, aba, bloco,
  titulo do bloco, conta de servico). Variaveis GOOGLE_SA_JSON e PLANILHA_TP_KEY tem prioridade.
"""
import argparse, calendar, datetime as dt, json, os, re, sys

MESES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto",
         "Setembro", "Outubro", "Novembro", "Dezembro"]
ETAPAS = ["Investimento", "Impressões", "Cliques", "Page views", "Leads", "MQLs", "SQLs", "RA", "RR", "Vendas"]
# Onde esta a previsao: config.json da skill (uma pasta acima). Variaveis de ambiente tem prioridade.
_CFG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config.json")
with open(_CFG_PATH, encoding="utf-8") as f:
    CFG = json.load(f)
_local = os.path.join(os.path.dirname(_CFG_PATH), "config.local.json")
if os.path.isfile(_local):
    with open(_local, encoding="utf-8") as f:
        CFG.update(json.load(f))
SA = os.environ.get("GOOGLE_SA_JSON") or CFG.get("conta_servico", "")
KEY = os.environ.get("PLANILHA_TP_KEY") or CFG.get("planilha_key", "")
ABA = CFG.get("aba", "Previsão {mes}")
TITULO = CFG.get("titulo_bloco", "{MES} - {bloco}")
PREFIXO = CFG.get("prefixo_funil", "{bloco} - ")

# nome do bloco na planilha -> funil (tag da campanha no Meta)
FUNIL = {"NUVEMSHOP": "NUVEMSHOP", "COMUNIDADE": "COMUNIDADE", "SHOPIFY": "SHOPIFY", "PLANO 2026": "PLANO26",
         "PLANO26": "PLANO26", "FUNIL CONSULTORIA": "CONSULTORIA", "CONSULTORIA": "CONSULTORIA", "TRAY": "TRAY",
         "VAREJO": "VAREJO", "BLING": "BLING", "LOW DO VOLUME": "LOW DO VOLUME"}


def num(s):
    """'R$ 1.675,00' -> 1675.0 ; '0,62%' -> 0.0062 ; '1.444.358' -> 1444358 ; '' / '-' -> None"""
    if s is None:
        return None
    s = str(s).strip()
    if s in ("", "-", "—"):
        return None
    pct = s.endswith("%")
    s = re.sub(r"[^\d,.\-]", "", s).replace(".", "").replace(",", ".")
    try:
        v = float(s)
    except ValueError:
        return None
    return v / 100 if pct else v


class ErroEsperado(Exception):
    pass


def carregar(ate_str, mes=None, bloco=None):
    """Devolve o dict do esperado. Levanta ErroEsperado com a mensagem se nao der para ler."""
    class A: pass
    a = A(); a.ate = ate_str; a.mes = mes; a.bloco = bloco or CFG.get("bloco", "OQT")
    ate = dt.date.fromisoformat(a.ate)
    mes = a.mes or MESES[ate.month - 1]
    dias_mes = calendar.monthrange(ate.year, ate.month)[1]
    dias = ate.day
    frac = dias / dias_mes

    try:
        import gspread
    except ImportError:
        raise ErroEsperado("pacote gspread nao instalado: pip install gspread")
    if not SA or not os.path.exists(SA):
        raise ErroEsperado(f"chave da conta de servico nao encontrada em '{SA}' (config.local.json: conta_servico ou GOOGLE_SA_JSON)")
    if not KEY:
        raise ErroEsperado("defina planilha_key no config.local.json da skill ou PLANILHA_TP_KEY")
    sh = gspread.service_account(filename=SA).open_by_key(KEY)
    aba = ABA.format(mes=mes, MES=mes.upper(), bloco=a.bloco)
    try:
        v = sh.worksheet(aba).get_all_values()
    except gspread.WorksheetNotFound:
        raise ErroEsperado(f"aba '{aba}' nao existe na planilha")

    alvo = TITULO.format(mes=mes, MES=mes.upper(), bloco=a.bloco).strip().upper()
    r0 = next((i for i, r in enumerate(v) if r and r[0].strip().upper() == alvo), None)
    if r0 is None:
        raise ErroEsperado(f"titulo '{alvo}' nao encontrado na coluna A da aba {aba}")

    funis = []
    for c, cel in enumerate(v[r0]):
        pref = re.sub(r"\\\s+|\\-", r"\\s*\\-?\\s*", re.escape(PREFIXO.format(bloco=a.bloco).strip()))
        m = re.match(rf"{pref}\s*(.+)", cel.strip(), re.I)
        if not m:
            continue
        nome = m.group(1).strip().upper()
        bloco = {"bloco": nome, "funil": FUNIL.get(nome, nome), "coluna": c + 1,
                 "orcamento_diario": None, "mes": {}, "taxas": {}, "nota": ""}
        for r in range(r0 + 1, min(r0 + 20, len(v))):
            lab = v[r][c].strip() if c < len(v[r]) else ""
            val = lambda k: v[r][c + k] if c + k < len(v[r]) else ""
            if bloco["orcamento_diario"] is None and num(lab) is not None and lab.startswith("R$"):
                bloco["orcamento_diario"] = num(lab)
            elif lab in ETAPAS:
                bloco["mes"][lab] = num(val(1))
                if num(val(2)) is not None:
                    bloco["taxas"][lab] = num(val(2))
            elif lab == "TM":
                bloco["mes"]["TM"] = num(val(1))
            elif lab == "NMRR":
                bloco["mes"]["NMRR"] = num(val(1))
            elif lab and bloco["mes"].get("NMRR") is not None and not bloco["nota"]:
                bloco["nota"] = lab  # nota de estrategia logo abaixo do bloco
        if not bloco["mes"].get("Investimento"):
            continue  # bloco vazio (funil sem verba no mes)
        inv = bloco["mes"]["Investimento"]
        bloco["proporcional"] = {k: round(x * frac, 2) for k, x in bloco["mes"].items()
                                 if x is not None and k in ETAPAS}
        ra, vendas, nmrr = bloco["mes"].get("RA"), bloco["mes"].get("Vendas"), bloco["mes"].get("NMRR")
        bloco["custos_alvo"] = {
            "CPM": round(inv / bloco["mes"]["Impressões"] * 1000, 2) if bloco["mes"].get("Impressões") else None,
            "CPL": round(inv / bloco["mes"]["Leads"], 2) if bloco["mes"].get("Leads") else None,
            "CPMQL": round(inv / bloco["mes"]["MQLs"], 2) if bloco["mes"].get("MQLs") else None,
            "CPRA": round(inv / ra, 2) if ra else None,
            "CPA": round(inv / vendas, 2) if vendas else None,
            "CPR": round(inv / nmrr, 2) if nmrr else None,
        }
        funis.append(bloco)

    # nota geral do mes: primeiro texto na coluna A depois da linha NMRR do bloco total
    nota_geral, viu_nmrr = "", False
    for r in range(r0 + 1, min(r0 + 22, len(v))):
        lab = v[r][0].strip() if v[r] else ""
        if lab == "NMRR":
            viu_nmrr = True
        elif viu_nmrr and lab:
            nota_geral = lab
            break

    total = {}
    for b in funis:
        for k, x in b["proporcional"].items():
            total[k] = round(total.get(k, 0) + x, 2)
    return {"aba": aba, "bloco": a.bloco, "ate": a.ate, "dias_considerados": dias,
            "dias_do_mes": dias_mes, "fracao": round(frac, 4), "nota_geral": nota_geral, "funis": funis,
            "total_proporcional": total}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ate", required=True, help="ultimo dia considerado (AAAA-MM-DD), normalmente ontem")
    ap.add_argument("--mes", help="nome do mes da aba (padrao: o mes de --ate)")
    ap.add_argument("--bloco", help="OQT (padrao do config.json) ou OT")
    a = ap.parse_args()
    try:
        print(json.dumps(carregar(a.ate, a.mes, a.bloco), ensure_ascii=False, indent=2))
    except ErroEsperado as e:
        sys.exit(json.dumps({"erro": str(e)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
