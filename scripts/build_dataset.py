"""Stdlib-only daily builder for live AI/tech startup salaries from public Ashby APIs."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timezone
import html
import json
import pathlib
import statistics
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DOCS_DIR = ROOT / "docs"

COMPANY_SLUGS = [
    "openai", "harvey", "ramp", "sierra", "perplexity", "baseten", "cohere",
    "fireworks", "mercor", "langchain", "decagon", "modal", "exa", "ashby",
    "parallel", "abridge", "writer", "livekit", "replit", "watershed", "vanta",
    "linear", "pinecone", "magic", "cognition", "mintlify", "notion", "factory",
    "supabase", "elevenlabs", "resend", "posthog", "runway", "poolside",
]

DISPLAY_NAMES = {
    "openai": "OpenAI",
    "elevenlabs": "ElevenLabs",
    "posthog": "PostHog",
    "livekit": "LiveKit",
    "langchain": "LangChain",
    "perplexity": "Perplexity",
    "baseten": "Baseten",
    "fireworks": "Fireworks AI",
    "decagon": "Decagon",
    "watershed": "Watershed",
    "mintlify": "Mintlify",
    "cognition": "Cognition",
    "supabase": "Supabase",
}

CSV_FIELDS = (
    "jobKey",
    "company",
    "companySlug",
    "title",
    "department",
    "location",
    "isRemote",
    "salaryMin",
    "salaryMax",
    "currency",
    "offersEquity",
    "compensationSummary",
    "publishedAt",
    "jobUrl",
)

INDEXNOW_KEY = "d8f4a92c6b1e4073a5c8f19e2d4b7a63"
CF_BEACON = "28a9e392ba214ce3b0c98f9e4c1db54a"


def display_company(slug: str) -> str:
    return DISPLAY_NAMES.get(slug, slug.replace("-", " ").title())


def parse_ashby_job(raw: dict, slug: str) -> dict | None:
    if raw.get("isListed") is False:
        return None
    jid = str(raw.get("id") or "").strip()
    if not jid:
        return None
    comp = raw.get("compensation") or {}
    summary = str(comp.get("compensationTierSummary") or comp.get("scrapeableCompensationSalarySummary") or "").strip()
    components = comp.get("summaryComponents") or []

    smin = smax = None
    currency = None
    offers_equity = bool(comp.get("hasEquity")) or ("equity" in summary.lower())

    salary_parts = []
    for part in components:
        if not isinstance(part, dict):
            continue
        ctype = str(part.get("compensationType") or "")
        if "equity" in ctype.lower():
            offers_equity = True
        if ctype.lower() == "salary":
            salary_parts.insert(0, part)
        else:
            salary_parts.append(part)

    for part in salary_parts:
        mn = part.get("minValue")
        mx = part.get("maxValue")
        # Filter out percentage/share values so only annual/real monetary salaries land in salaryMin/Max
        if (mn is not None and mn >= 1000) or (mx is not None and mx >= 1000):
            smin = float(mn) if mn is not None else None
            smax = float(mx) if mx is not None else None
            currency = str(part.get("currencyCode") or "USD").upper()
            break

    return {
        "jobKey": f"{slug}:{jid}",
        "company": display_company(slug),
        "companySlug": slug,
        "title": str(raw.get("title") or "").strip(),
        "department": str(raw.get("department") or "").strip(),
        "location": str(raw.get("location") or "").strip(),
        "isRemote": bool(raw.get("isRemote")),
        "salaryMin": smin,
        "salaryMax": smax,
        "currency": currency,
        "offersEquity": offers_equity,
        "compensationSummary": summary,
        "publishedAt": str(raw.get("publishedAt") or "").strip(),
        "jobUrl": str(raw.get("jobUrl") or f"https://jobs.ashbyhq.com/{slug}/{jid}").strip(),
    }


def fetch_board(slug: str, timeout: int = 15) -> tuple[str, list[dict]]:
    url = f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true"
    req = urllib.request.Request(url, headers={"User-Agent": "ai-startup-salaries-live/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            payload = json.loads(r.read().decode("utf-8", errors="replace"))
        jobs = []
        for raw in payload.get("jobs") or []:
            parsed = parse_ashby_job(raw, slug)
            if parsed:
                jobs.append(parsed)
        return slug, jobs
    except Exception:
        return slug, []


def compute_diff(prev_jobs: list[dict], curr_jobs: list[dict], now_iso: str) -> dict:
    prev_map = {j["jobKey"]: j for j in prev_jobs if j.get("jobKey")}
    curr_map = {j["jobKey"]: j for j in curr_jobs if j.get("jobKey")}
    added = [curr_map[k] for k in curr_map if k not in prev_map]
    removed = [prev_map[k] for k in prev_map if k not in curr_map]
    compact = lambda j: {
        "jobKey": j["jobKey"],
        "company": j["company"],
        "title": j["title"],
        "salaryMin": j.get("salaryMin"),
        "salaryMax": j.get("salaryMax"),
        "currency": j.get("currency"),
        "jobUrl": j.get("jobUrl"),
    }
    return {
        "updatedAt": now_iso,
        "addedCount": len(added),
        "removedCount": len(removed),
        "added": [compact(j) for j in added[:50]],
        "removed": [compact(j) for j in removed[:50]],
    }


def fmt_usd(val: float | None, cur: str | None = "USD") -> str:
    if val is None:
        return "—"
    sym = "$" if (cur or "USD") == "USD" else f"{cur} "
    return f"{sym}{int(round(val)):,}"


def fmt_range(job: dict) -> str:
    mn, mx, cur = job.get("salaryMin"), job.get("salaryMax"), job.get("currency") or "USD"
    if mn is None and mx is None:
        return job.get("compensationSummary") or "—"
    if mn is not None and mx is not None:
        if int(round(mn)) == int(round(mx)):
            return fmt_usd(mn, cur)
        return f"{fmt_usd(mn, cur)} – {fmt_usd(mx, cur)}"
    return fmt_usd(mx if mx is not None else mn, cur)


def build_summary(jobs: list[dict], now_iso: str, diff: dict) -> dict:
    by_slug: dict[str, list[dict]] = {}
    for j in jobs:
        by_slug.setdefault(j["companySlug"], []).append(j)

    companies = []
    for slug, cjobs in by_slug.items():
        usd_mids = [
            ((j["salaryMin"] or j["salaryMax"]) + (j["salaryMax"] or j["salaryMin"])) / 2.0
            for j in cjobs
            if (j.get("currency") == "USD") and (j.get("salaryMin") is not None or j.get("salaryMax") is not None)
        ]
        usd_maxes = [
            j["salaryMax"] or j["salaryMin"]
            for j in cjobs
            if (j.get("currency") == "USD") and (j.get("salaryMin") is not None or j.get("salaryMax") is not None)
        ]
        salaried = sum(1 for j in cjobs if j.get("salaryMin") is not None or j.get("salaryMax") is not None or j.get("compensationSummary"))
        companies.append({
            "company": display_company(slug),
            "slug": slug,
            "boardUrl": f"https://jobs.ashbyhq.com/{slug}",
            "activeJobs": len(cjobs),
            "salariedJobs": salaried,
            "medianUsd": round(statistics.median(usd_mids)) if usd_mids else None,
            "maxUsd": round(max(usd_maxes)) if usd_maxes else None,
        })
    companies.sort(key=lambda c: (-c["salariedJobs"], -c["activeJobs"], c["company"]))

    salaried_total = sum(1 for j in jobs if j.get("salaryMin") is not None or j.get("salaryMax") is not None or j.get("compensationSummary"))
    return {
        "updatedAt": now_iso,
        "companiesCount": len(companies),
        "totalJobs": len(jobs),
        "salariedJobs": salaried_total,
        "addedToday": diff["addedCount"],
        "removedToday": diff["removedCount"],
        "companies": companies,
    }


def render_html(summary: dict, top_roles: list[dict]) -> str:
    date_str = summary["updatedAt"][:10]
    company_rows = []
    for c in summary["companies"]:
        med = fmt_usd(c["medianUsd"], "USD") if c["medianUsd"] else "—"
        mx = fmt_usd(c["maxUsd"], "USD") if c["maxUsd"] else "—"
        company_rows.append(
            f'<tr>'
            f'<td><a href="{html.escape(c["boardUrl"])}" target="_blank" rel="noopener">{html.escape(c["company"])}</a></td>'
            f'<td class="num">{c["activeJobs"]}</td>'
            f'<td class="num">{c["salariedJobs"]}</td>'
            f'<td class="num">{med}</td>'
            f'<td class="num">{mx}</td>'
            f'</tr>'
        )

    role_rows = []
    for r in top_roles:
        eq = ' <span class="badge">Equity</span>' if r.get("offersEquity") else ""
        rem = ' · Remote' if r.get("isRemote") else ""
        loc = html.escape(r.get("location") or ("Remote" if r.get("isRemote") else "—"))
        search_blob = html.escape(f"{r['company']} {r['title']} {r.get('location','')} {r.get('department','')}".lower())
        role_rows.append(
            f'<tr data-q="{search_blob}">'
            f'<td>{html.escape(r["company"])}</td>'
            f'<td><a href="{html.escape(r["jobUrl"])}" target="_blank" rel="noopener">{html.escape(r["title"])}</a></td>'
            f'<td>{loc}{rem if loc != "Remote" else ""}</td>'
            f'<td class="num">{html.escape(fmt_range(r))}{eq}</td>'
            f'</tr>'
        )

    json_ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": "AI Startup Salaries Live — Open Roles & Published Compensation",
        "description": (
            f"Daily updated public dataset of {summary['totalJobs']:,} active roles and "
            f"{summary['salariedJobs']:,} published salaries across {summary['companiesCount']} top AI and tech startups on AshbyHQ."
        ),
        "url": "https://rcarloc.github.io/ai-startup-salaries-live/",
        "dateModified": date_str,
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "creator": {"@type": "Person", "name": "rcarloc", "url": "https://github.com/rcarloc"},
        "distribution": [
            {
                "@type": "DataDownload",
                "encodingFormat": "text/csv",
                "contentUrl": "https://raw.githubusercontent.com/rcarloc/ai-startup-salaries-live/main/data/salaries-latest.csv",
            },
            {
                "@type": "DataDownload",
                "encodingFormat": "application/json",
                "contentUrl": "https://raw.githubusercontent.com/rcarloc/ai-startup-salaries-live/main/data/salaries-latest.json",
            },
        ],
    }, indent=2)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AI Startup Salaries Live ({date_str}) — {summary['salariedJobs']:,}+ Published Roles (OpenAI, Ramp, Perplexity)</title>
  <meta name="description" content="Daily updated open dataset of {summary['totalJobs']:,} live jobs and {summary['salariedJobs']:,} published salaries across {summary['companiesCount']} top AI startups (OpenAI, Harvey, Ramp, Perplexity, Sierra, Cohere, LangChain). Free CSV & JSON downloads." />
  <link rel="canonical" href="https://rcarloc.github.io/ai-startup-salaries-live/" />
  <script type="application/ld+json">{json_ld}</script>
  <style>
    :root {{ --bg: #0b1120; --card: #111827; --border: #1f2937; --text: #f1f5f9; --muted: #94a3b8; --accent: #14b8a6; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; background: var(--bg); color: var(--text); line-height: 1.5; }}
    .wrap {{ max-width: 1080px; margin: 0 auto; padding: 30px 18px 52px; }}
    h1 {{ margin: 0 0 8px; font-size: 1.85rem; }}
    h2 {{ margin: 30px 0 12px; font-size: 1.25rem; border-bottom: 1px solid var(--border); padding-bottom: 6px; }}
    p {{ color: #cbd5e1; margin: 0 0 14px; }}
    .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin: 18px 0; }}
    .stat {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 14px 16px; }}
    .stat strong {{ display: block; font-size: 1.45rem; color: #5eead4; }}
    .stat span {{ font-size: 0.84rem; color: var(--muted); }}
    .cta {{ background: #1e1b4b; border: 1px solid #4c1d95; border-radius: 12px; padding: 14px 18px; display: flex; flex-wrap: wrap; gap: 12px; justify-content: space-between; align-items: center; margin: 18px 0; }}
    .btn {{ background: var(--accent); color: #042f2e; font-weight: 700; padding: 8px 14px; border-radius: 8px; text-decoration: none; display: inline-block; font-size: 0.9rem; }}
    .btn.sec {{ background: #1e293b; color: var(--text); border: 1px solid #334155; }}
    input[type="search"] {{ width: 100%; max-width: 420px; background: #0f172a; color: var(--text); border: 1px solid #334155; border-radius: 8px; padding: 9px 12px; margin-bottom: 12px; font-size: 0.95rem; }}
    table {{ width: 100%; border-collapse: collapse; background: var(--card); border: 1px solid var(--border); border-radius: 8px; overflow: hidden; font-size: 0.88rem; }}
    th, td {{ padding: 9px 10px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: top; }}
    th {{ background: #1e293b; color: #f8fafc; }}
    td.num, th.num {{ text-align: right; white-space: nowrap; }}
    a {{ color: #5eead4; text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    .badge {{ display: inline-block; background: #4c1d95; color: #ede9fe; font-size: 0.72rem; padding: 1px 6px; border-radius: 5px; margin-left: 4px; }}
    footer {{ margin-top: 32px; border-top: 1px solid var(--border); padding-top: 14px; font-size: 0.85rem; color: var(--muted); }}
    footer a {{ margin-right: 12px; }}
    @media (max-width: 640px) {{ table {{ display: block; overflow-x: auto; }} }}
  </style>
  <script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{{"token": "{CF_BEACON}"}}'></script>
</head>
<body>
  <div class="wrap">
    <header>
      <h1>AI Startup Salaries Live — {date_str}</h1>
      <p>Daily updated open dataset of active roles and published compensation across {summary['companiesCount']} top AI and tech startups using AshbyHQ's public posting API (<code>includeCompensation=true</code>). Download raw CSV/JSON or filter the pre-rendered table below.</p>
    </header>

    <div class="stats">
      <div class="stat"><strong>{summary['companiesCount']}</strong><span>Tracked AI/Tech Startups</span></div>
      <div class="stat"><strong>{summary['totalJobs']:,}</strong><span>Active Open Roles</span></div>
      <div class="stat"><strong>{summary['salariedJobs']:,}</strong><span>Roles with Published Salary</span></div>
      <div class="stat"><strong>+{summary['addedToday']} / -{summary['removedToday']}</strong><span>Daily Net-New / Closed</span></div>
    </div>

    <div class="cta">
      <div>
        <strong>Need daily Slack alerts or a custom 500-company watchlist?</strong><br />
        <span style="font-size:0.88rem;color:#ddd6fe;">Run <code>accommodating_fuel/ashby-jobs-delta-scraper</code> ($0.40/1K jobs) or our 6-ATS monitor on Apify.</span>
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:8px;">
        <a class="btn" href="https://apify.com/accommodating_fuel/ashby-jobs-delta-scraper" target="_blank" rel="noopener">Run Ashby Actor</a>
        <a class="btn sec" href="https://raw.githubusercontent.com/rcarloc/ai-startup-salaries-live/main/data/salaries-latest.csv" target="_blank" rel="noopener">Download CSV</a>
        <a class="btn sec" href="https://raw.githubusercontent.com/rcarloc/ai-startup-salaries-live/main/data/salaries-latest.json" target="_blank" rel="noopener">Download JSON</a>
      </div>
    </div>

    <h2>All {summary['companiesCount']} Tracked Startups (Median &amp; Max Published USD Salary)</h2>
    <table>
      <thead>
        <tr>
          <th>Company</th>
          <th class="num">Active Roles</th>
          <th class="num">With Salary</th>
          <th class="num">Median USD</th>
          <th class="num">Max USD</th>
        </tr>
      </thead>
      <tbody>
        {"".join(company_rows)}
      </tbody>
    </table>

    <h2>Top {len(top_roles)} Highest-Paying Live AI Startup Roles</h2>
    <input id="role-filter" type="search" placeholder="Filter roles by company, title, or location..." aria-label="Filter roles" />
    <table id="roles-table">
      <thead>
        <tr>
          <th>Company</th>
          <th>Role</th>
          <th>Location</th>
          <th class="num">Published Salary</th>
        </tr>
      </thead>
      <tbody>
        {"".join(role_rows)}
      </tbody>
    </table>

    <footer>
      <strong>More Zero-Login Tools:</strong>
      <a href="https://rcarloc.github.io/">All Tools Hub</a>
      <a href="https://rcarloc.github.io/ashby-jobs-delta-scraper/">Ashby Salary Explorer</a>
      <a href="https://rcarloc.github.io/ats-jobs-delta-scraper/">Multi-ATS Jobs Explorer</a>
      <a href="https://rcarloc.github.io/shopify-price-stock-delta-monitor/">Shopify Price Explorer</a>
      <a href="https://github.com/rcarloc/ai-startup-salaries-live">Dataset GitHub Repo</a>
    </footer>
  </div>
  <script>
    const input = document.getElementById('role-filter');
    const rows = Array.from(document.querySelectorAll('#roles-table tbody tr'));
    input.addEventListener('input', () => {{
      const q = input.value.trim().toLowerCase();
      for (const tr of rows) {{
        tr.style.display = (!q || (tr.dataset.q || '').includes(q)) ? '' : 'none';
      }}
    }});
  </script>
</body>
</html>
"""


def render_readme(summary: dict, top_roles: list[dict]) -> str:
    date_str = summary["updatedAt"][:10]
    lines = [
        f"# AI Startup Salaries Live ({date_str})",
        "",
        f"Daily auto-updating open dataset of **{summary['totalJobs']:,} live jobs** and **{summary['salariedJobs']:,} published salaries** across **{summary['companiesCount']} top AI and tech startups** (OpenAI, Harvey, Ramp, Sierra, Perplexity, Baseten, Cohere, Fireworks AI, LangChain, and more) fetched from official public AshbyHQ JSON APIs (`includeCompensation=true`).",
        "",
        f"- **Live Searchable Page:** https://rcarloc.github.io/ai-startup-salaries-live/",
        f"- **Download CSV:** https://raw.githubusercontent.com/rcarloc/ai-startup-salaries-live/main/data/salaries-latest.csv",
        f"- **Download JSON:** https://raw.githubusercontent.com/rcarloc/ai-startup-salaries-live/main/data/salaries-latest.json",
        f"- **Daily Changes:** `+{summary['addedToday']}` new / `-{summary['removedToday']}` closed ([`data/daily-changes.json`](data/daily-changes.json))",
        f"- **Automate Custom Watchlists / Slack Alerts:** [`accommodating_fuel/ashby-jobs-delta-scraper`](https://apify.com/accommodating_fuel/ashby-jobs-delta-scraper) (`$0.40/1K` jobs, `$0` add-ons) · [`ats-jobs-delta-scraper`](https://apify.com/accommodating_fuel/ats-jobs-delta-scraper) (6 ATS platforms)",
        "",
        "## Top 20 Highest-Paying Live Roles",
        "",
        "| Company | Role | Location | Published Salary | Equity |",
        "|---|---|---|---|---|",
    ]
    for r in top_roles[:20]:
        eq = "Yes" if r.get("offersEquity") else "—"
        title = r["title"].replace("|", "/")
        loc = (r.get("location") or ("Remote" if r.get("isRemote") else "—")).replace("|", "/")
        lines.append(f"| {r['company']} | [{title}]({r['jobUrl']}) | {loc} | {fmt_range(r)} | {eq} |")
    lines.extend([
        "",
        "## Methodology",
        "",
        "A daily GitHub Action (`08:00 UTC`) executes [`scripts/build_dataset.py`](scripts/build_dataset.py) (stdlib-only Python) against public `api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true` feeds, diffs against the prior snapshot, and publishes static pre-rendered HTML, CSV, and JSON. Data belongs to the respective employers; verify terms directly on each posting.",
        "",
    ])
    return "\n".join(lines)


def write_outputs(jobs: list[dict], now_iso: str, out_root: pathlib.Path = ROOT) -> dict:
    data_dir = out_root / "data"
    docs_dir = out_root / "docs"
    data_dir.mkdir(parents=True, exist_ok=True)
    docs_dir.mkdir(parents=True, exist_ok=True)

    prev_path = data_dir / "salaries-latest.json"
    prev_jobs: list[dict] = []
    if prev_path.exists():
        try:
            prev_jobs = json.loads(prev_path.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            prev_jobs = []

    jobs_sorted = sorted(
        jobs,
        key=lambda j: (
            -(j["salaryMax"] or j["salaryMin"] or 0.0) if (j.get("currency") == "USD") else 0.0,
            j["company"],
            j["title"],
        ),
    )

    diff = compute_diff(prev_jobs, jobs_sorted, now_iso)
    summary = build_summary(jobs_sorted, now_iso, diff)
    top_roles = [
        j for j in jobs_sorted
        if (j.get("currency") == "USD") and (j.get("salaryMax") or j.get("salaryMin"))
    ][:150]

    (data_dir / "salaries-latest.json").write_text(json.dumps(jobs_sorted, ensure_ascii=False, indent=2), encoding="utf-8")
    (data_dir / "daily-changes.json").write_text(json.dumps(diff, ensure_ascii=False, indent=2), encoding="utf-8")
    (data_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    with (data_dir / "salaries-latest.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(jobs_sorted)

    (docs_dir / "index.html").write_text(render_html(summary, top_roles), encoding="utf-8")
    (docs_dir / "robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: https://rcarloc.github.io/ai-startup-salaries-live/sitemap.xml\n", encoding="utf-8")
    (docs_dir / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'  <url><loc>https://rcarloc.github.io/ai-startup-salaries-live/</loc><lastmod>{now_iso[:10]}</lastmod></url>\n'
        f'</urlset>\n',
        encoding="utf-8",
    )
    (docs_dir / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY, encoding="utf-8")
    (out_root / "README.md").write_text(render_readme(summary, top_roles), encoding="utf-8")
    return summary


def main() -> int:
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    all_jobs: list[dict] = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        for slug, jobs in ex.map(fetch_board, COMPANY_SLUGS):
            all_jobs.extend(jobs)
    summary = write_outputs(all_jobs, now_iso)
    print(
        f"BUILT ai-startup-salaries-live: companies={summary['companiesCount']} "
        f"jobs={summary['totalJobs']} salaried={summary['salariedJobs']} "
        f"added={summary['addedToday']} removed={summary['removedToday']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
