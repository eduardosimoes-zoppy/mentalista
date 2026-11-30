"""Acha, baixa e prepara os vídeos dos anúncios (Drive, pela conta de serviço, só leitura).

    python -X utf8 video.py busca --nomes "[707.1][8][Comunidade]...;;[742.1][15][plano26]..."
    python -X utf8 video.py prepara --nomes "<nome>" --pasta <pasta de trabalho>
    python -X utf8 video.py cobertura [--aba "VÍDEOS ZLAB"]   # quais vídeos da planilha ainda não abrem

Os arquivos ficam no Drive com o nome do anúncio ("[707.1][8][Comunidade][BATE-PAPO]...mp4").
A busca procura por "[código" no nome e confere o funil (o mesmo código pode existir em dois funis,
ex.: 603.1 Comunidade × 603.1 YoutubeAds). Se não achar pelo nome, tenta o link da coluna URL FINAL
da planilha de anúncios (painel.py).

`prepara` baixa o vídeo e, com o ffmpeg, gera em <pasta>/<código>/:
- gancho_00.0s.jpg … gancho_03.0s.jpg  → os 3 primeiros segundos (o que decide o hook)
- cena_XXs.jpg a cada ~6 s             → o resto do vídeo (ritmo, texto na tela, CTA final)
- final.jpg                             → último quadro (CTA)
e imprime duração, proporção e resolução. A IA abre os quadros com Read.
Para a fala, usar o roteiro (roteiro.py) e, se precisar do que foi realmente dito, a skill `transcribe` no arquivo baixado.
Os vídeos são pesados (50–150 MB): baixar só os que vão ser analisados e apagar a pasta de trabalho depois.
"""
import argparse, glob, json, os, re, shutil, subprocess, unicodedata
from google.oauth2.service_account import Credentials
from google.auth.transport.requests import AuthorizedSession
from comum import config

API = "https://www.googleapis.com/drive/v3/files"


def _sessao():
    cred = Credentials.from_service_account_file(config()["conta_servico"], scopes=["https://www.googleapis.com/auth/drive.readonly"])
    return AuthorizedSession(cred)


def _norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s).replace("26", "")


def _quebra(nome):
    toks = [t for t in re.split(r"[\[\]]", nome) if t]
    cod = toks[0]
    funil = next((t for t in toks[1:] if not t.isdigit() and t.lower() not in ("meta", "f1", "f2", "aberto")), "")
    return cod, funil


def acha(s, nome):
    cod, funil = _quebra(nome)
    base = cod.split(".")[0]
    r = s.get(API, params={"q": f"name contains '[{base}' and mimeType contains 'video/' and trashed=false",
                           "fields": "files(id,name,size,mimeType,videoMediaMetadata,modifiedTime)", "pageSize": 50,
                           "supportsAllDrives": True, "includeItemsFromAllDrives": True})
    fs = r.json().get("files", []) if r.ok else []
    exatos = [f for f in fs if f["name"].startswith(f"[{cod}]")] or [f for f in fs if cod.endswith(".1") and f["name"].startswith(f"[{base}]")]
    if funil:
        mesmo = [f for f in exatos if _norm(funil) in _norm(f["name"])]
        exatos = mesmo or exatos
    if exatos:
        f = sorted(exatos, key=lambda x: x.get("modifiedTime", ""), reverse=True)[0]
        f["achado_por"] = "nome" + (f" ({len(exatos)} arquivos com esse código: usei o mais recente)" if len(exatos) > 1 else "")
        return f
    # plano B: link da planilha de anúncios
    try:
        from painel import busca as busca_painel
        lin = busca_painel([cod], {cod: {"funil": funil, "video": True}}).get(cod) or {}
        m = re.search(r"/d/([\w-]+)", lin.get("arquivo", ""))
        if m:
            r = s.get(f"{API}/{m.group(1)}", params={"fields": "id,name,size,mimeType,videoMediaMetadata", "supportsAllDrives": True})
            if r.ok:
                f = r.json(); f["achado_por"] = "link da planilha"
                return f
            return {"erro": "o link da planilha existe, mas o arquivo não está numa pasta compartilhada com a conta de serviço"}
    except Exception as e:  # planilha fora do ar não pode travar a busca
        return {"erro": f"não achei pelo nome; planilha falhou: {type(e).__name__}"}
    return {"erro": "não achei pelo nome nem na planilha"}


def baixa(s, f, destino):
    with s.get(f"{API}/{f['id']}", params={"alt": "media", "supportsAllDrives": True}, stream=True) as r:
        r.raise_for_status()
        with open(destino, "wb") as o:
            for ch in r.iter_content(1 << 20):
                o.write(ch)


def quadros(arq, pasta):
    ff = shutil.which("ffmpeg"); fp = shutil.which("ffprobe")
    if not ff:
        return {"erro": "ffmpeg não encontrado no PATH"}
    info = json.loads(subprocess.run([fp, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                                      "-of", "json", arq], capture_output=True, text=True).stdout or "{}")
    dur = float(info.get("format", {}).get("duration", 0) or 0)
    st = (info.get("streams") or [{}])[0]
    w, h = st.get("width", 0), st.get("height", 0)
    for t in (0, 1, 2, 3):
        subprocess.run([ff, "-v", "error", "-y", "-ss", str(t), "-i", arq, "-frames:v", "1", "-vf", "scale=-2:640", os.path.join(pasta, f"gancho_{t:04.1f}s.jpg")])
    passo = 6
    for t in range(6, int(dur), passo):
        subprocess.run([ff, "-v", "error", "-y", "-ss", str(t), "-i", arq, "-frames:v", "1", "-vf", "scale=-2:480", os.path.join(pasta, f"cena_{t:02d}s.jpg")])
    if dur > 1:
        subprocess.run([ff, "-v", "error", "-y", "-ss", str(max(dur - 0.5, 0)), "-i", arq, "-frames:v", "1", "-vf", "scale=-2:640", os.path.join(pasta, "final.jpg")])
    prop = "9:16" if h and abs(w / h - 9 / 16) < 0.03 else "4:5" if h and abs(w / h - 4 / 5) < 0.03 else "1:1" if w == h else f"{w}x{h}"
    return {"duracao_s": round(dur, 1), "proporcao": prop, "resolucao": f"{w}x{h}", "quadros": len(glob.glob(os.path.join(pasta, "*.jpg")))}


def cobertura(s, aba="VÍDEOS ZLAB"):
    """Quais vídeos linkados na aba da planilha a conta de serviço NÃO consegue abrir, por funil."""
    import collections, gspread
    from google.oauth2.service_account import Credentials as Cr
    c = config()
    sh = gspread.authorize(Cr.from_service_account_file(c["conta_servico"], scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"])).open_by_key(c["painel_anuncios_key"])
    meta = sh.fetch_sheet_metadata(params={"ranges": f"'{aba}'!A1:Z2500", "includeGridData": "true", "fields": "sheets.data.rowData.values(formattedValue,hyperlink)"})
    rows = meta["sheets"][0]["data"][0].get("rowData", [])
    cab = [(x.get("formattedValue") or "").strip().upper() for x in rows[0]["values"]]
    iu, ic, iv, iff = cab.index("URL FINAL"), cab.index("CÓDIGO"), cab.index("VERSÃO"), cab.index("FUNIL")
    total, falta = 0, collections.defaultdict(list)
    for rd in rows[1:]:
        v = rd.get("values", [])
        g = lambda i: v[i] if i < len(v) else {}
        m = re.search(r"/file/d/([\w-]+)", g(iu).get("hyperlink") or "")
        if not m:
            continue
        if (g(iff).get("formattedValue") or "").strip().lower() in {x.lower() for x in c.get("funis_ignorados", [])}:
            continue
        total += 1
        if not s.get(f"{API}/{m.group(1)}", params={"fields": "id", "supportsAllDrives": True}).ok:
            falta[g(iff).get("formattedValue") or "?"].append(f"{g(ic).get('formattedValue')}.{g(iv).get('formattedValue')}")
    n = sum(len(x) for x in falta.values())
    ign = ", ".join(c.get("funis_ignorados", []))
    print(f"{aba}: {total - n} de {total} vídeos linkados abrem" + (f" (fora da conta: {ign})." if ign else "."))
    for f, cods in falta.items():
        print(f"- não abrem ({f}): {', '.join(cods)} → compartilhar a pasta desses vídeos com a conta de serviço (Leitor)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("busca"); b.add_argument("--nomes", required=True)
    p = sub.add_parser("prepara"); p.add_argument("--nomes", required=True); p.add_argument("--pasta", required=True)
    cb = sub.add_parser("cobertura"); cb.add_argument("--aba", default="VÍDEOS ZLAB")
    a = ap.parse_args()
    s = _sessao()
    if a.cmd == "cobertura":
        cobertura(s, a.aba)
        raise SystemExit
    for nome in [x.strip() for x in a.nomes.split(";;") if x.strip()]:
        cod, _ = _quebra(nome)
        f = acha(s, nome)
        if "erro" in f:
            print(f"- {cod}: {f['erro']}")
            continue
        dur = (f.get("videoMediaMetadata") or {}).get("durationMillis")
        print(f"- {cod}: {f['name']} · {int(f.get('size', 0)) / 1e6:.0f} MB · {int(dur) / 1000:.0f} s · achado por {f['achado_por']}" if dur else
              f"- {cod}: {f['name']} · {int(f.get('size', 0)) / 1e6:.0f} MB · achado por {f['achado_por']}")
        if a.cmd == "prepara":
            pasta = os.path.join(a.pasta, cod)
            os.makedirs(pasta, exist_ok=True)
            arq = os.path.join(pasta, "video" + os.path.splitext(f["name"])[1])
            baixa(s, f, arq)
            print("  ", quadros(arq, pasta), "→", pasta)
