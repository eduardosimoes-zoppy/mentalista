"""Leitura do Meta para a analise-criativa (só leitura), pela Marketing API (token em META_ACCESS_TOKEN ou META_ADS_ACCESS).
Reaproveita as funções de chamada do gestor-trafego/scripts/meta_api.py.

    python -X utf8 meta_criativo.py textos  --campanha <id> [--todos]          > copy.json  (padrão: só ativos)
    python -X utf8 meta_criativo.py textos  --ads <ad_id,ad_id>                > copy.json
    python -X utf8 meta_criativo.py metricas --ads <ad_id,...> --desde AAAA-MM-DD --ate AAAA-MM-DD
    python -X utf8 meta_criativo.py metricas --campanha <id> --desde ... --ate ... [--todos]
    python -X utf8 meta_criativo.py video   --ad <ad_id> --saida <arquivo.mp4>   (plano B quando o vídeo não está no Drive)

textos: um item por anúncio, no formato que o copia.py lê:
  {"codigo", "ad_id", "nome", "status", "body", "title", "bodies": [...], "titles": [...], "descriptions": [...],
   "cta", "links": [...], "url_tags", "imagens": [url...], "video_ids": [...], "cards": [{"titulo","descricao","imagem","link"}]}
  - Anúncio comum: body/title do criativo.
  - Várias versões de texto (asset_feed_spec, formato PLACEMENT): todas as versões em bodies/titles.
  - Carrossel: cada card em "cards" (título, descrição, imagem, link).
metricas: hook (visualizações de 3 s ÷ impressões), hold (75% ÷ 3 s), CTR, %LP (page views ÷ cliques no link), por anúncio.
"""
import argparse, importlib.util, json, os, re, sys, urllib.request

_MA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "gestor-trafego", "scripts", "meta_api.py")
_spec = importlib.util.spec_from_file_location("meta_api", _MA)
meta_api = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(meta_api)
call, get_all, ACT = meta_api.call, meta_api.get_all, meta_api.ACT

CRIATIVO = "id,title,body,call_to_action_type,link_url,url_tags,image_url,image_hash,video_id,thumbnail_url,object_story_spec,asset_feed_spec"


def _codigo(nome):
    m = re.search(r"\[(\d+\.\d+)\]", nome or "")
    return m.group(1) if m else ""


def _ads(args):
    if args.ads:
        return [call("GET", a.strip(), {"fields": f"id,name,effective_status,creative{{{CRIATIVO}}}"}) for a in args.ads.split(",") if a.strip()]
    params = {"fields": f"id,name,effective_status,creative{{{CRIATIVO}}}", "limit": 100}
    if not args.todos:
        params["effective_status"] = json.dumps(["ACTIVE"])
    return get_all(f"{args.campanha}/ads", params)


def _urls_imagens(hashes):
    if not hashes:
        return {}
    rows = get_all(f"{ACT}/adimages", {"hashes": json.dumps(sorted(hashes)), "fields": "hash,url"})
    return {r["hash"]: r.get("url") for r in rows}


def textos(args):
    ads = _ads(args)
    hashes = set()
    for a in ads:
        c = a.get("creative", {})
        if c.get("image_hash"):
            hashes.add(c["image_hash"])
        for im in (c.get("asset_feed_spec") or {}).get("images", []):
            if im.get("hash"):
                hashes.add(im["hash"])
        oss = c.get("object_story_spec") or {}
        for ch in (oss.get("link_data") or {}).get("child_attachments", []):
            if ch.get("image_hash"):
                hashes.add(ch["image_hash"])
    urls = _urls_imagens(hashes)
    out = []
    for a in ads:
        c = a.get("creative", {})
        afs = c.get("asset_feed_spec") or {}
        oss = c.get("object_story_spec") or {}
        ld, vd = oss.get("link_data") or {}, oss.get("video_data") or {}
        bodies = [b.get("text") for b in afs.get("bodies", []) if b.get("text")] or [x for x in [c.get("body"), ld.get("message"), vd.get("message")] if x][:1]
        titles = [t.get("text") for t in afs.get("titles", []) if t.get("text")] or [x for x in [c.get("title"), ld.get("name"), vd.get("title")] if x][:1]
        descs = [d.get("text") for d in afs.get("descriptions", []) if d.get("text")] or [x for x in [ld.get("description"), vd.get("link_description")] if x][:1]
        links = [l.get("website_url") for l in afs.get("link_urls", []) if l.get("website_url")] or \
                [x for x in [c.get("link_url"), ld.get("link"), ((vd.get("call_to_action") or {}).get("value") or {}).get("link")] if x]
        cta = (afs.get("call_to_action_types") or [None])[0] or c.get("call_to_action_type") or (vd.get("call_to_action") or {}).get("type")
        imgs = [c.get("image_url")] if c.get("image_url") else []
        imgs += [urls.get(im.get("hash")) for im in afs.get("images", []) if urls.get(im.get("hash"))]
        if c.get("image_hash") and urls.get(c["image_hash"]):
            imgs.append(urls[c["image_hash"]])
        vids = [v.get("video_id") for v in afs.get("videos", []) if v.get("video_id")] or [x for x in [c.get("video_id"), vd.get("video_id")] if x]
        cards = [{"titulo": ch.get("name"), "descricao": ch.get("description"), "link": ch.get("link"),
                  "imagem": urls.get(ch.get("image_hash")) or ch.get("picture")} for ch in ld.get("child_attachments", [])]
        out.append({"codigo": _codigo(a.get("name")), "ad_id": a["id"], "nome": a.get("name"), "status": a.get("effective_status"),
                    "body": bodies[0] if bodies else "", "title": titles[0] if titles else "",
                    "bodies": bodies, "titles": titles, "descriptions": descs, "cta": cta,
                    "links": sorted(set(links)), "url_tags": c.get("url_tags", ""),
                    "imagens": list(dict.fromkeys(i for i in imgs if i)), "video_ids": vids, "cards": cards})
    print(json.dumps(out, ensure_ascii=False, indent=1))


def _acao(lista, tipo):
    return sum(float(x.get("value", 0)) for x in (lista or []) if x.get("action_type") == tipo)


def metricas(args):
    ids = [a.strip() for a in args.ads.split(",")] if args.ads else [a["id"] for a in _ads(args)]
    tr = json.dumps({"since": args.desde, "until": args.ate})
    campos = "ad_id,ad_name,spend,impressions,inline_link_clicks,actions,video_p75_watched_actions,video_thruplay_watched_actions"
    print("| Criativo | Verba | Impr. | CTR | Hook | Hold | %LP |\n|---|---|---|---|---|---|---|")
    for i in ids:
        rows = call("GET", f"{i}/insights", {"fields": campos, "time_range": tr}).get("data", [])
        if not rows:
            continue
        r = rows[0]
        imp, cl = float(r.get("impressions", 0)), float(r.get("inline_link_clicks", 0))
        v3 = _acao(r.get("actions"), "video_view")
        v75 = _acao(r.get("video_p75_watched_actions"), "video_view")
        lpv = _acao(r.get("actions"), "landing_page_view")
        pct = lambda a, b: f"{a / b:.1%}" if b else "—"
        print(f"| {_codigo(r.get('ad_name')) or i} | R$ {float(r.get('spend', 0)):,.0f} | {imp:,.0f} | {pct(cl, imp)} | {pct(v3, imp)} | {pct(v75, v3)} | {pct(lpv, cl)} |".replace(",", "."))


def video(args):
    a = call("GET", args.ad, {"fields": f"creative{{{CRIATIVO}}}"})
    c = a.get("creative", {})
    vid = c.get("video_id") or ((c.get("object_story_spec") or {}).get("video_data") or {}).get("video_id") or \
          next((v.get("video_id") for v in (c.get("asset_feed_spec") or {}).get("videos", [])), None)
    if not vid:
        meta_api.die("Esse anúncio não tem vídeo.")
    src = call("GET", vid, {"fields": "source"}).get("source")
    if not src:
        meta_api.die("O Meta não devolveu o arquivo (source) desse vídeo: usar o Drive.")
    urllib.request.urlretrieve(src, args.saida)
    print(f"vídeo {vid} salvo em {args.saida}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for nome in ("textos", "metricas"):
        s = sub.add_parser(nome)
        g = s.add_mutually_exclusive_group(required=True)
        g.add_argument("--campanha"); g.add_argument("--ads")
        s.add_argument("--todos", action="store_true", help="inclui desligados (padrão: só ativos)")
        if nome == "metricas":
            s.add_argument("--desde", required=True); s.add_argument("--ate", required=True)
    v = sub.add_parser("video"); v.add_argument("--ad", required=True); v.add_argument("--saida", required=True)
    a = ap.parse_args()
    {"textos": textos, "metricas": metricas, "video": video}[a.cmd](a)
