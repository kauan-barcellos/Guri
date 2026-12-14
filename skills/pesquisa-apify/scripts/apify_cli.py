"""Cliente CLI oficial do Assistente de Pesquisa (Apify) com travas de custo e cache diario.

Implementa as regras do Sistema 5:
- 3 Actors principais:
  1. apify/web-fetch (paginas com JS / protecao anti-bot)
  2. compass/crawler-google-places (fichas e avaliacoes do Google Maps)
  3. apify/instagram-scraper (posts e metricas de perfis do Instagram)
- Dry-run obrigatorio por padrao (so executa de verdade com --confirm).
- Teto padrao de seguranca: max_items <= 50 e max_usd <= 0.50 (acima disso exige --allow-high-budget).
- Cache diario por (actor, alvo) para nunca pagar duas vezes pela mesma coleta no mesmo dia.
- Le APIFY_TOKEN do ambiente ou de ~/.gemini/config/.env (sem expor segredo).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path
from typing import Any

API_BASE = "https://api.apify.com/v2"
DEFAULT_MAX_ITEMS = 50
DEFAULT_MAX_USD = 0.50
CACHE_DIR = Path.home() / ".gemini" / "antigravity-cli" / "apify_cache"

# Catalogo de referencia dos 3 Actors recomendados (precos base de estimativa)
ACTOR_CATALOG: dict[str, dict[str, Any]] = {
    "web": {
        "actor_id": "apify/web-fetch",
        "label": "Web Fetch (sites com JS e protecao anti-bot)",
        "unit_usd": 0.0015,
        "unit_name": "pagina",
    },
    "maps": {
        "actor_id": "compass/crawler-google-places",
        "label": "Google Maps Scraper (fichas e avaliacoes)",
        "unit_usd": 0.0040,
        "review_usd": 0.0005,
        "unit_name": "ficha",
    },
    "instagram": {
        "actor_id": "apify/instagram-scraper",
        "label": "Instagram Scraper (posts e metricas de perfil)",
        "unit_usd": 0.0027,
        "unit_name": "post/resultado",
    },
}


def load_apify_token() -> str | None:
    token = os.environ.get("APIFY_TOKEN") or os.environ.get("APIFY_API_TOKEN")
    if token:
        return token.strip()
    env_candidates = [
        Path.home() / ".gemini" / "config" / ".env",
        Path.home() / "Guri" / ".env",
    ]
    for env_path in env_candidates:
        if not env_path.exists():
            continue
        for raw_line in env_path.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() in ("APIFY_TOKEN", "APIFY_API_TOKEN") and v.strip():
                return v.strip().strip('"').strip("'")
    return None


def _http_json(
    url: str,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    token: str | None = None,
    timeout: int = 120,
) -> Any:
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body: bytes | None = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"Erro HTTP {exc.code} na API Apify: {detail}") from exc


def _cache_path(actor_id: str, cache_key_data: Any) -> Path:
    today = date.today().isoformat()
    digest = hashlib.sha256(
        json.dumps({"actor": actor_id, "data": cache_key_data}, sort_keys=True).encode("utf-8")
    ).hexdigest()[:16]
    return CACHE_DIR / f"{today}_{actor_id.replace('/', '_')}_{digest}.json"


def _enforce_budget_guard(
    max_items: int,
    max_usd: float,
    allow_high_budget: bool,
) -> None:
    if not allow_high_budget:
        if max_items > DEFAULT_MAX_ITEMS:
            raise ValueError(
                f"TRAVA DE SEGURANCA: max_items={max_items} excede o limite padrao ({DEFAULT_MAX_ITEMS}). "
                "Confirme com o usuario e passe --allow-high-budget para liberar."
            )
        if max_usd > DEFAULT_MAX_USD:
            raise ValueError(
                f"TRAVA DE SEGURANCA: max_usd=US$ {max_usd:.2f} excede o teto padrao (US$ {DEFAULT_MAX_USD:.2f}). "
                "Confirme com o usuario e passe --allow-high-budget para liberar."
            )


def cmd_estimate(actor_key: str, items: int, reviews_per_place: int = 0) -> int:
    meta = ACTOR_CATALOG[actor_key]
    est = items * meta["unit_usd"]
    extra = ""
    if actor_key == "maps" and reviews_per_place > 0:
        est += items * reviews_per_place * meta["review_usd"]
        extra = f" + {items * reviews_per_place} avaliacoes"

    print("=== APIFY | ESTIMATIVA DE CUSTO (DRY-RUN, US$ 0.00 GASTO) ===")
    print(f"Actor      : {meta['actor_id']}")
    print(f"Descricao  : {meta['label']}")
    print(f"Volume     : {items} {meta['unit_name']}(s){extra}")
    print(f"Estimativa : ~US$ {est:.4f}")
    print(
        f"Status     : {'DENTRO DO TETO PADRAO (<= US$ 0.50)' if est <= DEFAULT_MAX_USD else 'ACIMA DO TETO PADRAO (exige aprovacao)'}"
    )
    return 0


def cmd_search_actors(query: str, limit: int = 5) -> int:
    qs = urllib.parse.urlencode({"search": query, "limit": limit})
    url = f"{API_BASE}/store?{qs}"
    data = _http_json(url)
    items = data.get("data", {}).get("items", [])
    print(f"=== APIFY STORE | '{query}' ({len(items)} resultado(s), custo US$ 0.00) ===")
    for idx, it in enumerate(items, start=1):
        full_name = f"{it.get('username', '')}/{it.get('name', '')}"
        title = it.get("title", full_name)
        runs = it.get("stats", {}).get("totalRuns", 0)
        print(f"{idx}. {full_name} — {title} (runs: {runs})")
    return 0


def cmd_usage() -> int:
    token = load_apify_token()
    if not token:
        print("APIFY_TOKEN nao encontrado. Crie conta gratis em https://apify.com (US$ 5/mes sem cartao) e salve APIFY_TOKEN no .env.")
        return 1
    data = _http_json(f"{API_BASE}/users/me/limits", token=token)
    limits = data.get("data", {}).get("limits", {})
    current = data.get("data", {}).get("current", {})
    max_usd = limits.get("maxMonthlyUsageUsd", 5.0)
    used_usd = current.get("monthlyUsageUsd", 0.0)
    pct = (used_usd / max_usd * 100.0) if max_usd else 0.0
    print("=== APIFY | USO MENSAL ===")
    print(f"Consumido : US$ {used_usd:.4f} / US$ {max_usd:.2f} ({pct:.1f}%)")
    print(f"Disponivel: US$ {max(0.0, max_usd - used_usd):.4f}")
    return 0


def _run_actor(
    actor_id: str,
    actor_input: dict[str, Any],
    max_items: int,
    max_usd: float,
    estimated_usd: float,
    confirm: bool,
    allow_high_budget: bool,
    output_path: str | None,
    no_cache: bool,
) -> int:
    _enforce_budget_guard(max_items, max_usd, allow_high_budget)

    cache_file = _cache_path(actor_id, {"input": actor_input, "max_items": max_items})
    if not no_cache and cache_file.exists():
        cached = json.loads(cache_file.read_text(encoding="utf-8"))
        print(f"[CACHE DIARIO] Resultado reutilizado de hoje ({len(cached)} itens, custo US$ 0.00): {cache_file}")
        if output_path:
            Path(output_path).write_text(json.dumps(cached, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"Salvo tambem em: {output_path}")
        return 0

    print("=== APIFY | PLANO DE EXECUCAO ===")
    print(f"Actor             : {actor_id}")
    print(f"maxItems          : {max_items}")
    print(f"maxTotalChargeUsd : US$ {max_usd:.2f}")
    print(f"Custo estimado    : ~US$ {estimated_usd:.4f}")
    print(f"Input             : {json.dumps(actor_input, ensure_ascii=False)}")

    if not confirm:
        print("\n[DRY-RUN] Nada foi executado nem cobrado. Passe --confirm para rodar no Apify.")
        return 0

    token = load_apify_token()
    if not token:
        print("\nERRO: APIFY_TOKEN nao configurado. Defina $env:APIFY_TOKEN ou salve em ~/.gemini/config/.env.")
        return 1

    actor_slug = actor_id.replace("/", "~")
    qs = urllib.parse.urlencode(
        {
            "maxItems": max_items,
            "maxTotalChargeUsd": f"{max_usd:.2f}",
            "clean": "true",
            "format": "json",
        }
    )
    url = f"{API_BASE}/acts/{actor_slug}/run-sync-get-dataset-items?{qs}"
    items = _http_json(url, method="POST", payload=actor_input, token=token, timeout=180)

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[OK] {len(items)} item(ns) coletado(s) em {date.today().isoformat()}. Cache: {cache_file}")

    if output_path:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Exportado para: {out}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Apify CLI com travas de custo e cache diario (Sistema 5)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_est = sub.add_parser("estimate", help="Estima custo sem gastar creditos")
    p_est.add_argument("actor", choices=["web", "maps", "instagram"])
    p_est.add_argument("--items", type=int, default=10)
    p_est.add_argument("--reviews", type=int, default=0, help="Avaliacoes por ficha (apenas maps)")

    p_store = sub.add_parser("search-actors", help="Busca Actors na Apify Store (custo US$ 0)")
    p_store.add_argument("query")
    p_store.add_argument("--limit", type=int, default=5)

    sub.add_parser("usage", help="Consulta consumo mensal atual da conta Apify")

    def add_common_run_flags(p: argparse.ArgumentParser) -> None:
        p.add_argument("--max-items", type=int, default=10)
        p.add_argument("--max-usd", type=float, default=DEFAULT_MAX_USD)
        p.add_argument("--confirm", action="store_true", help="Confirma execucao real (sem esta flag, faz dry-run)")
        p.add_argument("--allow-high-budget", action="store_true", help="Libera limites acima de 50 itens ou US$ 0.50")
        p.add_argument("--output", default=None, help="Salva dataset JSON neste arquivo")
        p.add_argument("--no-cache", action="store_true", help="Ignora cache diario")

    p_web = sub.add_parser("run-web", help="Coleta paginas web via apify/web-fetch")
    p_web.add_argument("--urls", required=True, help="URLs separadas por virgula")
    add_common_run_flags(p_web)

    p_maps = sub.add_parser("run-maps", help="Coleta fichas/avaliacoes via compass/crawler-google-places")
    p_maps.add_argument("--query", required=True, help="Busca no Maps (ex: 'clinica odontologica em Campinas')")
    p_maps.add_argument("--max-reviews", type=int, default=0, help="Maximo de avaliacoes por ficha")
    p_maps.add_argument("--language", default="pt-BR")
    add_common_run_flags(p_maps)

    p_ig = sub.add_parser("run-instagram", help="Coleta posts de perfis via apify/instagram-scraper")
    p_ig.add_argument("--profiles", required=True, help="URLs ou @usernames separados por virgula")
    p_ig.add_argument("--results-limit", type=int, default=15)
    add_common_run_flags(p_ig)

    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        if args.cmd == "estimate":
            return cmd_estimate(args.actor, args.items, args.reviews)
        if args.cmd == "search-actors":
            return cmd_search_actors(args.query, args.limit)
        if args.cmd == "usage":
            return cmd_usage()
        if args.cmd == "run-web":
            urls = [u.strip() for u in args.urls.split(",") if u.strip()]
            actor_input = {"urls": [{"url": u} for u in urls], "maxRequestsPerCrawl": args.max_items}
            est = min(len(urls), args.max_items) * ACTOR_CATALOG["web"]["unit_usd"]
            return _run_actor(
                ACTOR_CATALOG["web"]["actor_id"],
                actor_input,
                args.max_items,
                args.max_usd,
                est,
                args.confirm,
                args.allow_high_budget,
                args.output,
                args.no_cache,
            )
        if args.cmd == "run-maps":
            actor_input = {
                "searchStringsArray": [args.query],
                "maxCrawledPlacesPerSearch": args.max_items,
                "maxReviews": args.max_reviews,
                "language": args.language,
            }
            est = (
                args.max_items * ACTOR_CATALOG["maps"]["unit_usd"]
                + args.max_items * args.max_reviews * ACTOR_CATALOG["maps"]["review_usd"]
            )
            return _run_actor(
                ACTOR_CATALOG["maps"]["actor_id"],
                actor_input,
                args.max_items,
                args.max_usd,
                est,
                args.confirm,
                args.allow_high_budget,
                args.output,
                args.no_cache,
            )
        if args.cmd == "run-instagram":
            profiles = []
            for p in args.profiles.split(","):
                p = p.strip().lstrip("@")
                if not p:
                    continue
                profiles.append(p if p.startswith("http") else f"https://www.instagram.com/{p}/")
            actor_input = {"directUrls": profiles, "resultsType": "posts", "resultsLimit": args.results_limit}
            total_est_items = len(profiles) * args.results_limit
            est = min(total_est_items, args.max_items) * ACTOR_CATALOG["instagram"]["unit_usd"]
            return _run_actor(
                ACTOR_CATALOG["instagram"]["actor_id"],
                actor_input,
                args.max_items,
                args.max_usd,
                est,
                args.confirm,
                args.allow_high_budget,
                args.output,
                args.no_cache,
            )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
