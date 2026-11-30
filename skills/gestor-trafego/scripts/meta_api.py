#!/usr/bin/env python3
"""meta_api.py - Marketing API do Meta para as skills de trafego da Zoppy.

Le o token da variavel de ambiente META_ACCESS_TOKEN (nunca de arquivo da skill).
Travas embutidas:
  - nada e ativado/publicado: tudo que e criado sai com status PAUSED;
  - update nao aceita status ACTIVE, ARCHIVED nem DELETED, nem mover de lugar;
  - nao existe comando de excluir;
  - todo comando que escreve so envia com --confirm; sem ele, mostra o que seria enviado.

Uso: python -X utf8 meta_api.py <comando> [opcoes]   (python ... -h para ajuda)
"""
import argparse
import json
import mimetypes
import os
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid

API_VERSION = os.environ.get("META_API_VERSION", "v24.0")
BASE = f"https://graph.facebook.com/{API_VERSION}"
ACCOUNT = os.environ.get("META_AD_ACCOUNT_ID", "").strip().removeprefix("act_")
ACT = f"act_{ACCOUNT}"

CAMP_FIELDS = "id,name,status,effective_status,objective,buying_type,bid_strategy,daily_budget,lifetime_budget,spend_cap,start_time,stop_time,created_time"
ADSET_FIELDS = "id,name,status,effective_status,campaign_id,daily_budget,lifetime_budget,bid_strategy,optimization_goal,billing_event,destination_type,promoted_object,targeting,start_time,end_time,created_time"
CREATIVE_FIELDS = "id,name,title,body,url_tags,call_to_action_type,link_url,video_id,image_hash,object_story_spec,asset_feed_spec,effective_object_story_id"
AD_FIELDS = f"id,name,status,effective_status,adset_id,campaign_id,created_time,creative{{{CREATIVE_FIELDS}}}"
VIDEO_FIELDS = "id,title,length,status,created_time,picture"

FORBIDDEN_STATUS = {"ACTIVE", "ARCHIVED", "DELETED"}
FORBIDDEN_KEYS = {"campaign_id", "adset_id"}  # mover de lugar


def out(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def die(msg, code=2):
    print(json.dumps({"error": msg}, ensure_ascii=False, indent=2), file=sys.stderr)
    sys.exit(code)


# Nomes aceitos para a variavel do token (o primeiro que existir vale). Nunca imprimir o valor.
TOKEN_VARS = ("META_ACCESS_TOKEN", "META_ADS_ACCESS")


def _var_usuario_windows(nome):
    """Le a variavel direto do registro do usuario (HKCU\\Environment): pega o setx feito
    depois que o Claude/Codex abriu, sem precisar reiniciar."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            return str(winreg.QueryValueEx(k, nome)[0])
    except Exception:
        return ""


def token():
    for nome in TOKEN_VARS:
        t = (os.environ.get(nome) or _var_usuario_windows(nome) or "").strip()
        if t:
            return t
    die(f"Token do Meta nao encontrado: defina uma destas variaveis de ambiente: {', '.join(TOKEN_VARS)} "
        "(ver pagina instalar-skills-trafego, passo 2).")


def encode_form(data):
    return urllib.parse.urlencode(
        {k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v) for k, v in data.items()}
    ).encode("utf-8")


def multipart(data, files):
    boundary = uuid.uuid4().hex
    parts = []
    for k, v in data.items():
        v = json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else str(v)
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode("utf-8"))
    for field, path in files.items():
        p = pathlib.Path(path)
        ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        head = f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"; filename="{p.name}"\r\nContent-Type: {ctype}\r\n\r\n'
        parts.append(head.encode("utf-8") + p.read_bytes() + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def call(method, path, params=None, data=None, files=None):
    if not ACCOUNT.isascii() or not ACCOUNT.isdecimal():
        die("Defina META_AD_ACCOUNT_ID com o ID numerico da conta de anuncios.")
    url = path if path.startswith("http") else f"{BASE}/{path.lstrip('/')}"
    headers = {"Authorization": f"Bearer {token()}"}
    body = None
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    if method != "GET":
        if files:
            body, headers["Content-Type"] = multipart(data or {}, files)
        else:
            body = encode_form(data or {})
            headers["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=900) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            err = json.load(e).get("error", {})
        except Exception:
            err = {"http_status": e.code}
        die({"meta_error": err}, 1)
    except urllib.error.URLError as e:
        die(f"Sem conexao com a API do Meta: {e.reason}", 1)


def get_all(path, params, limit_pages=50):
    res = call("GET", path, params)
    rows = list(res.get("data", []))
    pages = 1
    nxt = res.get("paging", {}).get("next")
    while nxt and pages < limit_pages:
        res = call("GET", nxt)
        rows += res.get("data", [])
        nxt = res.get("paging", {}).get("next")
        pages += 1
    return rows


def write(args, method, path, data, files=None):
    """Toda escrita passa por aqui: sem --confirm, so mostra."""
    if not args.confirm:
        out({"dry_run": True, "aviso": "Nada foi enviado. Mostre isto ao usuario e, com o OK dele, rode de novo com --confirm.",
             "method": method, "path": path, "payload": data, "files": files or {}})
        sys.exit(0)
    return call(method, path, data=data, files=files)


def load_json(arg):
    p = pathlib.Path(arg)
    txt = p.read_text(encoding="utf-8") if p.exists() else arg
    try:
        return json.loads(txt)
    except json.JSONDecodeError as e:
        die(f"JSON invalido: {e}")


def name_filter(text):
    return json.dumps([{"field": "name", "operator": "CONTAIN", "value": text}])


# ---------------- leitura ----------------

def cmd_check(args):
    me = call("GET", "me", {"fields": "id,name"})
    acc = call("GET", ACT, {"fields": "id,name,account_status,currency,timezone_name"})
    out({"token_de": me, "conta": acc, "api_version": API_VERSION})


def cmd_get(args):
    params = dict(kv.split("=", 1) for kv in (args.param or []))
    if args.fields:
        params["fields"] = args.fields
    out(get_all(args.path, params) if args.all else call("GET", args.path, params))


def cmd_campaigns(args):
    params = {"fields": CAMP_FIELDS, "limit": 200}
    if args.status:
        params["effective_status"] = json.dumps(args.status)
    if args.name_contains:
        params["filtering"] = name_filter(args.name_contains)
    out(get_all(f"{ACT}/campaigns", params))


def cmd_adsets(args):
    params = {"fields": ADSET_FIELDS, "limit": 200}
    if args.status:
        params["effective_status"] = json.dumps(args.status)
    out(get_all(f"{args.campaign}/adsets", params))


def cmd_ads(args):
    if not (args.campaign or args.adset):
        die("Informe --campaign ou --adset (a conta tem milhares de anuncios; nunca listar sem filtro).")
    parent = args.adset or args.campaign
    params = {"fields": "id,name,status,effective_status,adset_id,campaign_id,created_time,creative{id}", "limit": 200}
    if args.status:
        params["effective_status"] = json.dumps(args.status)
    if args.name_contains:
        params["filtering"] = name_filter(args.name_contains)
    out(get_all(f"{parent}/ads", params))


def cmd_ad(args):
    out(call("GET", args.ad_id, {"fields": AD_FIELDS}))


def cmd_preview(args):
    out(call("GET", f"{args.ad_id}/previews", {"ad_format": args.format}))


def cmd_videos(args):
    rows = get_all(f"{ACT}/advideos", {"fields": VIDEO_FIELDS, "limit": 100}, limit_pages=args.pages)
    if args.title:
        rows = [r for r in rows if args.title.lower() in (r.get("title") or "").lower()]
    out(rows)


def cmd_video(args):
    out(call("GET", args.video_id, {"fields": VIDEO_FIELDS}))


def cmd_images(args):
    params = {"fields": "hash,name,width,height,created_time", "limit": 100}
    rows = get_all(f"{ACT}/adimages", params, limit_pages=args.pages)
    if args.name:
        rows = [r for r in rows if args.name.lower() in (r.get("name") or "").lower()]
    out(rows)


# ---------------- escrita (sempre com travas) ----------------

def cmd_upload_video(args):
    f = pathlib.Path(args.file)
    if not f.exists():
        die(f"Arquivo nao encontrado: {f}")
    title = args.title or f.stem
    out(write(args, "POST", f"{ACT}/advideos", {"title": title, "name": title}, {"source": str(f)}))


def cmd_upload_image(args):
    f = pathlib.Path(args.file)
    if not f.exists():
        die(f"Arquivo nao encontrado: {f}")
    out(write(args, "POST", f"{ACT}/adimages", {}, {"filename": str(f)}))


def force_paused(spec):
    spec = dict(spec)
    if spec.get("status") not in (None, "PAUSED"):
        die(f"Status '{spec.get('status')}' bloqueado: tudo e criado PAUSED. Quem ativa e o usuario, no Gerenciador.")
    spec["status"] = "PAUSED"
    return spec


def cmd_create_campaign(args):
    spec = force_paused(load_json(args.spec))
    spec.setdefault("special_ad_categories", [])
    out(write(args, "POST", f"{ACT}/campaigns", spec))


def cmd_create_adset(args):
    spec = force_paused(load_json(args.spec))
    if "campaign_id" not in spec:
        die("O spec do conjunto precisa de campaign_id.")
    out(write(args, "POST", f"{ACT}/adsets", spec))


def unwrap_creative(spec):
    spec = spec.get("creative", spec)
    spec = dict(spec)
    spec.setdefault("contextual_multi_ads", {"enroll_status": "OPT_OUT"})
    return spec


def cmd_create_ad(args):
    creative = unwrap_creative(load_json(args.creative_spec))
    ad = {"name": args.name, "adset_id": args.adset, "status": "PAUSED"}
    if not args.confirm:
        out({"dry_run": True, "aviso": "Nada foi enviado. Mostre isto ao usuario e, com o OK dele, rode de novo com --confirm.",
             "passo_1": {"method": "POST", "path": f"{ACT}/adcreatives", "payload": creative},
             "passo_2": {"method": "POST", "path": f"{ACT}/ads", "payload": {**ad, "creative": {"creative_id": "<id do passo 1>"}}}})
        return
    cr = call("POST", f"{ACT}/adcreatives", data=creative)
    ad["creative"] = {"creative_id": cr["id"]}
    res = call("POST", f"{ACT}/ads", data=ad)
    check = call("GET", res["id"], {"fields": "id,name,status,effective_status,adset_id,campaign_id"})
    out({"creative_id": cr["id"], "ad": check,
         "gerenciador": f"https://www.facebook.com/adsmanager/manage/ads/edit?act={ACCOUNT}&selected_ad_ids={res['id']}"})


def cmd_create_creative(args):
    out(write(args, "POST", f"{ACT}/adcreatives", unwrap_creative(load_json(args.creative_spec))))


def cmd_update(args):
    fields = load_json(args.fields)
    bad = FORBIDDEN_KEYS & set(fields)
    if bad:
        die(f"Campos bloqueados: {sorted(bad)} (nao mover anuncio/conjunto de lugar).")
    st = fields.get("status")
    if st in FORBIDDEN_STATUS:
        die(f"Status '{st}' bloqueado. So PAUSED e permitido; ativar, arquivar e excluir o usuario faz no Gerenciador.")
    res = write(args, "POST", args.entity_id, fields)
    out({"resultado": res, "agora": call("GET", args.entity_id, {"fields": "id,name,status,effective_status"})})


def cmd_pause(args):
    res = write(args, "POST", args.entity_id, {"status": "PAUSED"})
    out({"resultado": res, "agora": call("GET", args.entity_id, {"fields": "id,name,status,effective_status"})})


def main():
    ap = argparse.ArgumentParser(description="Marketing API do Meta - skills de trafego Zoppy")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def p(name, fn, help_):
        s = sub.add_parser(name, help=help_)
        s.set_defaults(fn=fn)
        return s

    p("check", cmd_check, "testa o token e a conta")
    s = p("get", cmd_get, "leitura generica: get <id ou caminho> [--fields] [--param k=v] [--all]")
    s.add_argument("path"); s.add_argument("--fields"); s.add_argument("--param", action="append"); s.add_argument("--all", action="store_true")
    s = p("campaigns", cmd_campaigns, "lista campanhas da conta")
    s.add_argument("--status", nargs="*"); s.add_argument("--name-contains")
    s = p("adsets", cmd_adsets, "lista conjuntos de uma campanha")
    s.add_argument("--campaign", required=True); s.add_argument("--status", nargs="*")
    s = p("ads", cmd_ads, "lista anuncios de uma campanha ou conjunto")
    s.add_argument("--campaign"); s.add_argument("--adset"); s.add_argument("--status", nargs="*"); s.add_argument("--name-contains")
    s = p("ad", cmd_ad, "um anuncio completo, com criativo, link e url_tags")
    s.add_argument("ad_id")
    s = p("preview", cmd_preview, "preview de um anuncio")
    s.add_argument("ad_id"); s.add_argument("--format", default="INSTAGRAM_STANDARD")
    s = p("videos", cmd_videos, "videos da biblioteca")
    s.add_argument("--title"); s.add_argument("--pages", type=int, default=5)
    s = p("video", cmd_video, "status de um video")
    s.add_argument("video_id")
    s = p("images", cmd_images, "imagens da biblioteca (hash)")
    s.add_argument("--name"); s.add_argument("--pages", type=int, default=5)

    for name, fn, h, extra in [
        ("upload-video", cmd_upload_video, "sobe video local para a biblioteca", [("file",), ("--title",)]),
        ("upload-image", cmd_upload_image, "sobe imagem local para a biblioteca", [("file",)]),
        ("create-campaign", cmd_create_campaign, "cria campanha PAUSED a partir de um JSON", [("--spec",)]),
        ("create-adset", cmd_create_adset, "cria conjunto PAUSED a partir de um JSON", [("--spec",)]),
        ("create-creative", cmd_create_creative, "cria so o criativo (para trocar criativo de anuncio)", [("--creative-spec",)]),
        ("create-ad", cmd_create_ad, "cria criativo + anuncio PAUSED", [("--adset",), ("--name",), ("--creative-spec",)]),
        ("update", cmd_update, "edita campos de campanha/conjunto/anuncio (sem ativar)", [("entity_id",), ("--fields",)]),
        ("pause", cmd_pause, "pausa campanha/conjunto/anuncio", [("entity_id",)]),
    ]:
        s = p(name, fn, h)
        for a in extra:
            if a[0].startswith("--") and a[0] != "--title":
                s.add_argument(a[0], required=True)
            else:
                s.add_argument(a[0])
        s.add_argument("--confirm", action="store_true", help="envia de verdade (so depois do OK do usuario)")

    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
