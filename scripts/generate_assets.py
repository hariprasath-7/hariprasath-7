#!/usr/bin/env python3
"""Generate v2 Keynote dual-theme (Obsidian Dark & Ceramic Light) animated SVGs
for hariprasath-7's GitHub profile README.

Zero third-party dependencies — pure Python standard library.
- Fetches live GitHub public stats via REST API (optional GITHUB_TOKEN).
- Embeds pre-optimized images from assets/media/*.jpg as base64 data URIs.
- Outputs 22 animated dual-theme SVGs into assets/.
"""

from __future__ import annotations

import base64
import datetime as dt
import html
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

USERNAME = "hariprasath-7"
# Optional live portfolio URL — set once deployed (e.g. "https://hariprasath.vercel.app").
PORTFOLIO_URL = os.environ.get("PORTFOLIO_URL", "").strip()
REPO_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = REPO_ROOT / "assets"
MEDIA_DIR = ASSETS_DIR / "media"
SNAPSHOT_PATH = REPO_ROOT / "scripts" / "data_snapshot.json"

FONT_SANS = (
    "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', "
    "'Liberation Sans', Helvetica, Arial, sans-serif"
)
FONT_MONO = (
    "'JetBrains Mono', 'SFMono-Regular', Consolas, "
    "'Liberation Mono', Menlo, monospace"
)

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "name": "dark",
        "canvas": "#060608",
        "card": "#0D0C10",
        "card_alt": "#141218",
        "surface": "#1B1820",
        "surface_hi": "#231F29",
        "border_top": "rgba(245,208,138,0.24)",
        "border_mid": "rgba(255,255,255,0.07)",
        "border_bot": "rgba(184,131,46,0.09)",
        "border_flat": "#242029",
        "ink": "#FAF8F4",
        "ink_2": "#E7E2D8",
        "ink_muted": "#A8A29E",
        "ink_dim": "#78716C",
        "accent_a": "#FCE7B2",   # luminous champagne
        "accent_b": "#E5B763",   # brushed gold
        "accent_c": "#B8832E",   # burnished amber
        "accent_soft": "rgba(229,183,99,0.11)",
        "accent_border": "rgba(245,208,138,0.34)",
        "cta_ink": "#0D0C10",
        "live": "#34D399",       # emerald jade
        "live_soft": "rgba(16,185,129,0.11)",
        "live_border": "rgba(52,211,153,0.34)",
        "jade": "#34D399",
        "jade_soft": "rgba(52,211,153,0.12)",
        "jade_border": "rgba(52,211,153,0.34)",
        "sapphire": "#60A5FA",
        "sapphire_soft": "rgba(96,165,250,0.12)",
        "sapphire_border": "rgba(96,165,250,0.34)",
        "amethyst": "#C084FC",
        "amethyst_soft": "rgba(192,132,252,0.12)",
        "amethyst_border": "rgba(192,132,252,0.34)",
        "teal": "#2DD4BF",
        "bronze": "#FDBA74",
        "bronze_soft": "rgba(253,186,116,0.11)",
        "bronze_border": "rgba(253,186,116,0.32)",
        "arc": "#38BDF8",         # Arc-Reactor cyan
        "arc_soft": "rgba(56,189,248,0.11)",
        "arc_border": "rgba(56,189,248,0.34)",
        "browser_bar": "#17141C",
        "star": "#F5D08A",
        "shadow_color": "#000000",
        "shadow_op": "0.62",
        "grid_dot": "#F5D08A",
        "grid_op": "0.06",
    },
    "light": {
        "name": "light",
        "canvas": "#FAF7F2",
        "card": "#FFFFFF",
        "card_alt": "#F7F3EC",
        "surface": "#F1ECE3",
        "surface_hi": "#EAE3D7",
        "border_top": "rgba(138,93,22,0.18)",
        "border_mid": "rgba(120,113,108,0.10)",
        "border_bot": "rgba(184,131,46,0.14)",
        "border_flat": "#E7E0D4",
        "ink": "#141210",
        "ink_2": "#3F3A34",
        "ink_muted": "#57534E",
        "ink_dim": "#78716C",
        "accent_a": "#9E6E1E",   # deep brushed gold
        "accent_b": "#C9953B",   # warm honey gold
        "accent_c": "#7C5312",   # antique bronze
        "accent_soft": "rgba(201,149,59,0.10)",
        "accent_border": "rgba(158,110,30,0.26)",
        "cta_ink": "#FFFFFF",
        "live": "#047857",
        "live_soft": "rgba(5,150,105,0.09)",
        "live_border": "rgba(5,150,105,0.28)",
        "jade": "#059669",
        "jade_soft": "rgba(5,150,105,0.09)",
        "jade_border": "rgba(5,150,105,0.28)",
        "sapphire": "#2563EB",
        "sapphire_soft": "rgba(37,99,235,0.08)",
        "sapphire_border": "rgba(37,99,235,0.25)",
        "amethyst": "#7E22CE",
        "amethyst_soft": "rgba(126,34,206,0.08)",
        "amethyst_border": "rgba(126,34,206,0.24)",
        "teal": "#0D9488",
        "bronze": "#B45309",
        "bronze_soft": "rgba(180,83,9,0.08)",
        "bronze_border": "rgba(180,83,9,0.24)",
        "arc": "#0284C7",         # sapphire blueprint cyan
        "arc_soft": "rgba(2,132,199,0.08)",
        "arc_border": "rgba(2,132,199,0.26)",
        "browser_bar": "#F3EFE7",
        "star": "#B8832E",
        "shadow_color": "#5C4018",
        "shadow_op": "0.07",
        "grid_dot": "#8A5D16",
        "grid_op": "0.06",
    },
}

LANG_COLORS: dict[str, str] = {
    "Python": "#D4A14D",
    "TypeScript": "#3B82F6",
    "JavaScript": "#F59E0B",
    "Jupyter Notebook": "#FB923C",
    "HTML": "#F43F5E",
    "CSS": "#A855F7",
    "Other": "#78716C",
}


def esc(val: Any) -> str:
    return html.escape(str(val), quote=True)


def est_w(text: str, size: float = 11.0, mono: bool = False) -> float:
    if mono:
        return len(text) * size * 0.62
    total = 0.0
    for ch in text:
        if ch in "ilIjtfr.,:;!'|()[] ":
            total += size * 0.34
        elif ch in "mwMW@%#&":
            total += size * 0.82
        elif ch.isupper():
            total += size * 0.66
        else:
            total += size * 0.55
    return total


def b64_media(filename: str) -> str:
    path = MEDIA_DIR / filename
    raw = path.read_bytes()
    return "data:image/jpeg;base64," + base64.b64encode(raw).decode("ascii")


def api_get(url: str) -> Any:
    headers = {
        "User-Agent": f"{USERNAME}-profile-generator",
        "Accept": "application/vnd.github+json",
    }
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_github_data() -> dict[str, Any]:
    try:
        user = api_get(f"https://api.github.com/users/{USERNAME}")
        repos: list[dict[str, Any]] = []
        page = 1
        while True:
            batch = api_get(
                f"https://api.github.com/users/{USERNAME}/repos"
                f"?per_page=100&type=owner&sort=pushed&page={page}"
            )
            if not batch:
                break
            repos.extend(batch)
            if len(batch) < 100 or page >= 5:
                break
            page += 1

        try:
            events = api_get(
                f"https://api.github.com/users/{USERNAME}/events/public?per_page=100"
            )
        except Exception:
            events = []

        non_fork = [r for r in repos if not r.get("fork")]
        total_stars = sum(int(r.get("stargazers_count", 0)) for r in non_fork)
        total_forks = sum(int(r.get("forks_count", 0)) for r in non_fork)
        live_count = sum(
            1
            for r in non_fork
            if (r.get("homepage") or "").strip().startswith(("http://", "https://"))
        )

        lang_counts: dict[str, int] = {}
        for r in non_fork:
            if r.get("name") == USERNAME:
                continue
            lang = r.get("language")
            if lang:
                lang_counts[lang] = lang_counts.get(lang, 0) + 1

        sorted_langs = sorted(lang_counts.items(), key=lambda x: x[1], reverse=True)
        top_langs = [{"name": k, "count": v} for k, v in sorted_langs[:5]]
        if len(sorted_langs) > 5:
            other = sum(v for _, v in sorted_langs[5:])
            if other > 0:
                top_langs.append({"name": "Other", "count": other})

        recent_repos = []
        for r in sorted(
            [x for x in non_fork if x.get("name") != USERNAME],
            key=lambda x: x.get("pushed_at") or "",
            reverse=True,
        ):
            recent_repos.append(
                {
                    "name": r.get("name", ""),
                    "language": r.get("language") or "Code",
                    "pushed_at": (r.get("pushed_at") or "")[:10],
                    "live": bool(
                        (r.get("homepage") or "").strip().startswith(("http://", "https://"))
                    ),
                    "stars": int(r.get("stargazers_count", 0)),
                }
            )
            if len(recent_repos) >= 4:
                break

        star_map = {
            r.get("name", ""): int(r.get("stargazers_count", 0)) for r in non_fork
        }

        push_commits = 0
        push_days: set[str] = set()
        for ev in events:
            if ev.get("type") == "PushEvent":
                payload = ev.get("payload") or {}
                size = payload.get("size")
                if size is None:
                    size = len(payload.get("commits") or []) or 1
                push_commits += int(size)
                created = (ev.get("created_at") or "")[:10]
                if created:
                    push_days.add(created)

        data = {
            "updated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
            "public_repos": int(user.get("public_repos", len(repos))),
            "owned_repos": len(non_fork),
            "followers": int(user.get("followers", 0)),
            "total_stars": total_stars,
            "total_forks": total_forks,
            "live_deployments": live_count,
            "joined_year": (user.get("created_at") or "2024")[:4],
            "recent_pushes": push_commits,
            "recent_active_days": len(push_days),
            "languages": top_langs,
            "recent_repos": recent_repos,
            "repo_stars": {
                "bugdrop": star_map.get("bugdrop", 0),
                "shopora-ai": star_map.get("shopora-ai", 0),
                "jarvis": star_map.get("jarvis", 0),
                "waste-to-resource-ml": star_map.get("waste-to-resource-ml", 0),
            },
            "year": dt.datetime.now(dt.timezone.utc).year,
            "suite_metrics": fetch_suite_metrics(non_fork),
            "streaks": fetch_streak_data(),
        }
        SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
        SNAPSHOT_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        return data
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        print(f"[warn] GitHub API failed ({exc}); using snapshot.")
        if SNAPSHOT_PATH.exists():
            snap = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
            snap.setdefault("year", dt.datetime.now(dt.timezone.utc).year)
            return snap
        raise


_IGNORE_DIRS = (
    "node_modules/",
    "dist/",
    "build/",
    ".next/",
    "__pycache__/",
    ".venv/",
    "venv/",
    ".git/",
)

_DEFAULT_SUITE_METRICS: dict[str, str] = {
    "bugdrop": "125 files · 79 TS/JS · 9 tests · 2 SQL",
    "shopora": "68 files · 33 Py · 8 tests · hybrid RAG",
    "jarvis": "309 files · 104 Py / 107 TS · 58 tests",
    "waste": "15 files · EfficientNet · OpenCV",
    "magizh": "76 files · 43 TS/JS + 8 Py · Neon PostgreSQL",
    "padikkalam": "137 Py / 121 TS source · 60 tests · 3 SQL",
}


def _repo_tree_counts(repo_name: str, branch: str) -> dict[str, int] | None:
    try:
        tree = api_get(
            f"https://api.github.com/repos/{USERNAME}/{repo_name}/git/trees/{branch}?recursive=1"
        )
    except Exception:
        return None
    counts = {"files": 0, "py": 0, "tsjs": 0, "tests": 0, "sql": 0}
    for item in tree.get("tree") or []:
        if item.get("type") != "blob":
            continue
        path = str(item.get("path") or "")
        if any(seg in path or path.startswith(seg) for seg in _IGNORE_DIRS):
            continue
        counts["files"] += 1
        low = path.lower()
        name = low.rsplit("/", 1)[-1]
        if low.endswith(".py"):
            counts["py"] += 1
        elif low.endswith((".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")):
            counts["tsjs"] += 1
        elif low.endswith(".sql"):
            counts["sql"] += 1
        if (
            "test_" in name
            or "_test." in name
            or ".test." in name
            or ".spec." in name
        ):
            counts["tests"] += 1
    return counts


def _sum_repos(repos_by_name: dict[str, dict[str, Any]], names: list[str]) -> dict[str, int] | None:
    total = {"files": 0, "py": 0, "tsjs": 0, "tests": 0, "sql": 0}
    hit = 0
    for nm in names:
        meta = repos_by_name.get(nm)
        branch = (meta or {}).get("default_branch") or "main"
        c = _repo_tree_counts(nm, branch)
        if c is None:
            continue
        hit += 1
        for k in total:
            total[k] += c[k]
    return total if hit == len(names) else None


def fetch_suite_metrics(non_fork: list[dict[str, Any]]) -> dict[str, str]:
    cached: dict[str, str] = {}
    if SNAPSHOT_PATH.exists():
        try:
            cached = dict(json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8")).get("suite_metrics") or {})
        except Exception:
            cached = {}
    out = {**_DEFAULT_SUITE_METRICS, **cached}
    by_name = {r.get("name", ""): r for r in non_fork}

    bug = _sum_repos(by_name, ["bugdrop", "bugdrop-server", "bugdrop-dashboard-"])
    if bug:
        out["bugdrop"] = f"{bug['files']} files · {bug['tsjs']} TS/JS · {bug['tests']} tests · {bug['sql']} SQL"

    shop = _sum_repos(by_name, ["shopora-ai"])
    if shop:
        out["shopora"] = f"{shop['files']} files · {shop['py']} Py · {shop['tests']} tests · hybrid RAG"

    jar = _sum_repos(by_name, ["jarvis", "daymark"])
    if jar:
        out["jarvis"] = f"{jar['files']} files · {jar['py']} Py / {jar['tsjs']} TS · {jar['tests']} tests"

    was = _sum_repos(by_name, ["waste-to-resource-ml"])
    if was:
        out["waste"] = f"{was['files']} files · EfficientNet · OpenCV"

    mag = _sum_repos(by_name, ["sslc_10_english"])
    if mag:
        out["magizh"] = f"{mag['files']} files · {mag['tsjs']} TS/JS + {mag['py']} Py · Neon PostgreSQL"

    pad = _sum_repos(by_name, ["12-english-webapp"])
    if pad:
        out["padikkalam"] = f"{pad['py']} Py / {pad['tsjs']} TS source · {pad['tests']} tests · {pad['sql']} SQL"

    return out


_DEFAULT_STREAKS: dict[str, Any] = {
    "total_contributions": 0,
    "active_days": 0,
    "current": 0,
    "current_start": "",
    "current_end": "",
    "longest": 0,
    "longest_start": "",
    "longest_end": "",
    "last_14": [0] * 14,
}


def fetch_streak_data() -> dict[str, Any]:
    """Parse real GitHub contribution calendar for streaks & 14-day intensity (no token needed)."""
    cached: dict[str, Any] = {}
    if SNAPSHOT_PATH.exists():
        try:
            cached = dict(json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8")).get("streaks") or {})
        except Exception:
            cached = {}
    fallback = {**_DEFAULT_STREAKS, **cached}
    try:
        req = urllib.request.Request(
            f"https://github.com/users/{USERNAME}/contributions",
            headers={"User-Agent": f"{USERNAME}-profile-generator"},
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            page = resp.read().decode("utf-8", errors="ignore")

        m_tot = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", page, re.I)
        total_contrib = int(m_tot.group(1).replace(",", "")) if m_tot else 0
        days = sorted(
            (d, int(lvl))
            for d, lvl in re.findall(
                r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d+)"', page
            )
        )
        if not days:
            return fallback

        active_days = sum(1 for _, lvl in days if lvl > 0)

        longest = cur = 0
        l_start = l_end = run_start = ""
        for d, lvl in days:
            if lvl > 0:
                if cur == 0:
                    run_start = d
                cur += 1
                if cur > longest:
                    longest = cur
                    l_start, l_end = run_start, d
            else:
                cur = 0

        today = dt.datetime.now(dt.timezone.utc).date().isoformat()
        by_date = dict(days)
        past_dates = [d for d, _ in reversed(days) if d <= today]
        idx = 1 if (past_dates and by_date.get(past_dates[0], 0) == 0) else 0
        current = 0
        c_start = c_end = ""
        while idx < len(past_dates) and by_date.get(past_dates[idx], 0) > 0:
            if current == 0:
                c_end = past_dates[idx]
            c_start = past_dates[idx]
            current += 1
            idx += 1

        last_14 = [lvl for d, lvl in days if d <= today][-14:]
        if len(last_14) < 14:
            last_14 = ([0] * (14 - len(last_14))) + last_14

        return {
            "total_contributions": total_contrib,
            "active_days": active_days,
            "current": current,
            "current_start": c_start,
            "current_end": c_end,
            "longest": longest,
            "longest_start": l_start,
            "longest_end": l_end,
            "last_14": last_14,
        }
    except Exception as exc:
        print(f"[warn] Contributions scrape failed ({exc}); using cached streaks.")
        return fallback


def fmt_date(iso: str) -> str:
    try:
        return dt.date.fromisoformat(iso[:10]).strftime("%b %d")
    except Exception:
        return iso[:10] or "—"


def hp_monogram(x: float, y: float, size: float, t: dict[str, str], uid: str) -> str:
    """Custom geometric HP monogram mark."""
    s = size
    return f"""<g transform="translate({x},{y})">
      <rect x="0" y="0" width="{s}" height="{s}" rx="{s*0.26:.1f}" fill="{t['surface']}" stroke="url(#{uid}-rim)" stroke-width="1"/>
      <path d="M{s*0.24:.1f} {s*0.27:.1f} V{s*0.73:.1f} M{s*0.24:.1f} {s*0.50:.1f} H{s*0.50:.1f} M{s*0.50:.1f} {s*0.27:.1f} V{s*0.73:.1f}" fill="none" stroke="{t['ink']}" stroke-width="{s*0.095:.2f}" stroke-linecap="round"/>
      <path d="M{s*0.50:.1f} {s*0.27:.1f} H{s*0.66:.1f} C{s*0.80:.1f} {s*0.27:.1f} {s*0.80:.1f} {s*0.52:.1f} {s*0.66:.1f} {s*0.52:.1f} H{s*0.50:.1f}" fill="none" stroke="url(#{uid}-acc)" stroke-width="{s*0.095:.2f}" stroke-linecap="round" stroke-linejoin="round"/>
      <circle cx="{s*0.76:.1f}" cy="{s*0.71:.1f}" r="{s*0.055:.2f}" fill="{t['accent_a']}"/>
    </g>"""


def common_defs(uid: str, t: dict[str, str]) -> str:
    return f"""
    <linearGradient id="{uid}-acc" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['accent_a']}"/>
      <stop offset="52%" stop-color="{t['accent_b']}"/>
      <stop offset="100%" stop-color="{t['accent_c']}"/>
    </linearGradient>
    <linearGradient id="{uid}-rim" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{t['border_top']}"/>
      <stop offset="45%" stop-color="{t['border_mid']}"/>
      <stop offset="100%" stop-color="{t['border_bot']}"/>
    </linearGradient>
    <linearGradient id="{uid}-beam" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['accent_a']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{t['accent_a']}" stop-opacity="0.9"/>
      <stop offset="100%" stop-color="{t['accent_c']}" stop-opacity="0"/>
      <animate attributeName="x1" values="-100%;120%" dur="6.5s" repeatCount="indefinite"/>
      <animate attributeName="x2" values="0%;220%" dur="6.5s" repeatCount="indefinite"/>
    </linearGradient>
    <linearGradient id="{uid}-shimmer" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['accent_a']}"/>
      <stop offset="45%" stop-color="{t['accent_b']}"/>
      <stop offset="70%" stop-color="{t['accent_c']}"/>
      <stop offset="100%" stop-color="{t['accent_a']}"/>
      <animate attributeName="x1" values="-60%;40%;-60%" dur="9s" repeatCount="indefinite"/>
      <animate attributeName="x2" values="80%;180%;80%" dur="9s" repeatCount="indefinite"/>
    </linearGradient>
    <filter id="{uid}-glow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="28"/>
    </filter>
    <filter id="{uid}-softglow" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="6"/>
    </filter>
    <filter id="{uid}-shadow" x="-6%" y="-6%" width="112%" height="118%">
      <feDropShadow dx="0" dy="8" stdDeviation="12" flood-color="{t['shadow_color']}" flood-opacity="{t['shadow_op']}"/>
    </filter>"""


def pulse_dot(cx: float, cy: float, color: str, r: float = 3.2) -> str:
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}" opacity="0.5">'
        f'<animate attributeName="r" values="{r};{r*2.4:.1f};{r}" dur="2.6s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0.55;0;0.55" dur="2.6s" repeatCount="indefinite"/>'
        f'</circle>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}"/>'
    )


def chip(x: float, y: float, label: str, t: dict[str, str], *, h: float = 22, size: float = 9.8, accent: bool = False) -> tuple[str, float]:
    w = round(est_w(label, size, mono=True) + 18, 1)
    fill = t["accent_soft"] if accent else t["surface"]
    stroke = t["accent_border"] if accent else t["border_flat"]
    ink = t["accent_a"] if accent else t["ink_2"]
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="1"/>'
        f'<text x="{x+w/2:.1f}" y="{y+h/2+size*0.34:.1f}" text-anchor="middle" '
        f'font-family="{FONT_MONO}" font-size="{size}" font-weight="500" fill="{ink}">{esc(label)}</text>',
        w,
    )


def render_hero(t: dict[str, str], data: dict[str, Any], media: dict[str, str]) -> str:
    w, h = 860, 314
    uid = f"hero-{t['name']}"
    art_uri = media["hero_dark"] if t["name"] == "dark" else media["hero_light"]
    bg_fade = t["canvas"]
    badge_label = "OPEN TO FULL-TIME  ·  REMOTE & INDIA"
    badge_w = round(est_w(badge_label, 9.4, mono=True) + 34, 1)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Hari Prasath S — AI and Full-Stack Engineer">
  <defs>
    {common_defs(uid, t)}
    <clipPath id="{uid}-clip"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="20"/></clipPath>
    <linearGradient id="{uid}-fade-l" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{bg_fade}" stop-opacity="1"/>
      <stop offset="28%" stop-color="{bg_fade}" stop-opacity="0.82"/>
      <stop offset="56%" stop-color="{bg_fade}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="{uid}-fade-tb" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{bg_fade}" stop-opacity="0.95"/>
      <stop offset="18%" stop-color="{bg_fade}" stop-opacity="0"/>
      <stop offset="84%" stop-color="{bg_fade}" stop-opacity="0"/>
      <stop offset="100%" stop-color="{bg_fade}" stop-opacity="0.88"/>
    </linearGradient>
    <pattern id="{uid}-dots" width="26" height="26" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r="0.9" fill="{t['grid_dot']}" opacity="{t['grid_op']}"/>
    </pattern>
  </defs>

  <g clip-path="url(#{uid}-clip)">
    <rect x="0" y="0" width="{w}" height="{h}" fill="{t['canvas']}"/>
    <rect x="0" y="0" width="{w}" height="{h}" fill="url(#{uid}-dots)"/>

    <!-- Ambient drifting aurora orbs -->
    <ellipse cx="260" cy="110" rx="220" ry="100" fill="{t['accent_b']}" opacity="0.10" filter="url(#{uid}-glow)">
      <animate attributeName="cx" values="230;310;230" dur="16s" repeatCount="indefinite"/>
      <animate attributeName="cy" values="90;135;90" dur="13s" repeatCount="indefinite"/>
    </ellipse>
    <ellipse cx="690" cy="175" rx="180" ry="120" fill="{t['accent_a']}" opacity="0.12" filter="url(#{uid}-glow)">
      <animate attributeName="cx" values="670;720;670" dur="18s" repeatCount="indefinite"/>
    </ellipse>

    <!-- Bespoke 3D sculpture art seamlessly feathered into canvas -->
    <g transform="translate(508, 30)">
      <image href="{art_uri}" x="0" y="0" width="352" height="284" preserveAspectRatio="xMidYMid slice"/>
      <rect x="0" y="0" width="150" height="284" fill="url(#{uid}-fade-l)"/>
      <rect x="0" y="0" width="352" height="284" fill="url(#{uid}-fade-tb)"/>
    </g>

    <!-- Stark Lab rotating holographic CAD reticle around 3D sculpture -->
    <g transform="translate(688, 174)">
      <circle cx="0" cy="0" r="68" fill="{t['arc']}" opacity="{'0.08' if t['name']=='dark' else '0.04'}" filter="url(#{uid}-glow)">
        <animate attributeName="r" values="58;78;58" dur="7s" repeatCount="indefinite"/>
      </circle>
      <!-- Outer blueprint compass ring -->
      <circle cx="0" cy="0" r="134" fill="none" stroke="{t['accent_b']}" stroke-width="0.7" opacity="0.28"/>
      <line x1="-142" y1="0" x2="-126" y2="0" stroke="{t['accent_b']}" stroke-width="0.9" opacity="0.45"/>
      <line x1="126" y1="0" x2="142" y2="0" stroke="{t['accent_b']}" stroke-width="0.9" opacity="0.45"/>
      <line x1="0" y1="-142" x2="0" y2="-126" stroke="{t['accent_b']}" stroke-width="0.9" opacity="0.45"/>
      <line x1="0" y1="126" x2="0" y2="142" stroke="{t['accent_b']}" stroke-width="0.9" opacity="0.45"/>
      <!-- Rotating dashed gold telemetry ring -->
      <circle cx="0" cy="0" r="122" fill="none" stroke="{t['accent_a']}" stroke-width="1" stroke-dasharray="3 9 18 9" opacity="0.42">
        <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="38s" repeatCount="indefinite"/>
      </circle>
      <!-- Counter-rotating Arc-Reactor cyan segmented ring -->
      <circle cx="0" cy="0" r="106" fill="none" stroke="{t['arc']}" stroke-width="1.15" stroke-dasharray="34 26 8 22 46 28" opacity="{'0.52' if t['name']=='dark' else '0.36'}">
        <animateTransform attributeName="transform" type="rotate" from="360" to="0" dur="24s" repeatCount="indefinite"/>
      </circle>
    </g>

    <!-- Animated top specular beam -->
    <rect x="0" y="0" width="{w}" height="2" fill="url(#{uid}-beam)"/>

    <!-- Top header row: Monogram + Identity + Live status -->
    {hp_monogram(40, 28, 34, t, uid)}
    <text x="86" y="43" font-family="{FONT_MONO}" font-size="10.2" font-weight="600" letter-spacing="0.1em" fill="{t['ink']}">HARI PRASATH</text>
    <text x="86" y="57" font-family="{FONT_MONO}" font-size="9" letter-spacing="0.06em" fill="{t['ink_dim']}">github.com/hariprasath-7</text>

    <rect x="{w - 38 - badge_w}" y="30" width="{badge_w}" height="26" rx="13" fill="{'#071E18' if t['name']=='dark' else '#ECFDF5'}" stroke="{t['live_border']}" stroke-width="1"/>
    {pulse_dot(w - 38 - badge_w + 15, 43, t['live'], 3.2)}
    <text x="{w - 38 - badge_w + 26}" y="46.5" font-family="{FONT_MONO}" font-size="9.2" font-weight="600" letter-spacing="0.05em" fill="{t['live']}">{esc(badge_label)}</text>

    <!-- Eyebrow -->
    <text x="42" y="106" font-family="{FONT_MONO}" font-size="10" font-weight="600" letter-spacing="0.14em" fill="{t['accent_a']}">ENGINEERING DOSSIER  ·  {data.get('year', dt.datetime.now(dt.timezone.utc).year)}</text>

    <!-- Oversized display typography -->
    <text x="40" y="160" font-family="{FONT_SANS}" font-size="50" font-weight="800" letter-spacing="-0.04em" fill="{t['ink']}">Hari Prasath S</text>
    <text x="42" y="192" font-family="{FONT_SANS}" font-size="21" font-weight="600" letter-spacing="-0.015em" fill="url(#{uid}-shimmer)">AI &amp; Full-Stack Engineer</text>

    <!-- Value proposition -->
    <text x="42" y="226" font-family="{FONT_SANS}" font-size="13.5" fill="{t['ink_2']}">Architecting production LLM systems, hybrid RAG pipelines,</text>
    <text x="42" y="245" font-family="{FONT_SANS}" font-size="13.5" fill="{t['ink_2']}">and containerized FastAPI microservices with React &amp; TypeScript.</text>

    <!-- Single crisp metadata line (no duplicate stats!) -->
    <line x1="42" y1="266" x2="500" y2="266" stroke="{t['border_flat']}" stroke-width="1"/>
    <text x="42" y="288" font-family="{FONT_MONO}" font-size="10.2" font-weight="500" fill="{t['ink_muted']}">Coimbatore, India   ·   B.S. Data Science, IIT Madras   ·   Intern @ Magizh Tech</text>
  </g>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="20" fill="none" stroke="url(#{uid}-rim)" stroke-width="1.2"/>
</svg>
"""


def render_bento_identity(t: dict[str, str]) -> str:
    w, h = 860, 286
    uid = f"id-{t['name']}"
    lw = 492
    rx = lw + 16
    rw = w - rx
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Experience and Education">
  <defs>{common_defs(uid, t)}</defs>

  <!-- Left: Experience -->
  <g filter="url(#{uid}-shadow)">
    <rect x="0.5" y="0.5" width="{lw-1}" height="{h-1}" rx="18" fill="{t['card']}" stroke="url(#{uid}-rim)" stroke-width="1"/>
  </g>
  <ellipse cx="140" cy="40" rx="140" ry="60" fill="{t['accent_b']}" opacity="0.06" filter="url(#{uid}-glow)"/>

  <text x="28" y="34" font-family="{FONT_MONO}" font-size="9.6" font-weight="600" letter-spacing="0.12em" fill="{t['accent_a']}">EXPERIENCE</text>
  <rect x="{lw-114}" y="19" width="88" height="22" rx="11" fill="{t['live_soft']}" stroke="{t['live_border']}" stroke-width="1"/>
  {pulse_dot(lw - 101, 30, t['live'], 2.8)}
  <text x="{lw-62}" y="33.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.8" font-weight="600" fill="{t['live']}">ACTIVE</text>

  <text x="28" y="70" font-family="{FONT_SANS}" font-size="22" font-weight="700" letter-spacing="-0.025em" fill="{t['ink']}">Magizh Technologies</text>
  <text x="28" y="92" font-family="{FONT_SANS}" font-size="13" font-weight="600" fill="url(#{uid}-acc)">AI &amp; Python Backend Developer Intern</text>
  <text x="28" y="111" font-family="{FONT_MONO}" font-size="10.2" fill="{t['ink_dim']}">Dec 2025 – Present  ·  Coimbatore, Tamil Nadu</text>

  <!-- Vertical timeline rail -->
  <line x1="34" y1="138" x2="34" y2="246" stroke="{t['border_flat']}" stroke-width="1.5"/>

  <circle cx="34" cy="144" r="4" fill="{t['accent_a']}"/>
  <text x="50" y="147" font-family="{FONT_SANS}" font-size="12" fill="{t['ink_2']}">Built a <tspan font-weight="600" fill="{t['ink']}">tool-calling AI chatbot</tspan> in fitness-coach analyzing</text>
  <text x="50" y="164" font-family="{FONT_SANS}" font-size="12" fill="{t['ink_muted']}">meal &amp; workout photos/videos for personalized activity logs.</text>

  <circle cx="34" cy="193" r="4" fill="{t['accent_b']}"/>
  <text x="50" y="196" font-family="{FONT_SANS}" font-size="12" fill="{t['ink_2']}">Shipped full-stack features &amp; fixed <tspan font-weight="600" fill="{t['ink']}">5+ integration bugs</tspan> on</text>
  <text x="50" y="213" font-family="{FONT_SANS}" font-size="12" fill="{t['ink_muted']}">Xamprepp: study modals, LaTeX auto-fix &amp; speech-synthesis.</text>

  <circle cx="34" cy="242" r="4" fill="{t['accent_c']}"/>
  <text x="50" y="245" font-family="{FONT_SANS}" font-size="12" fill="{t['ink_2']}">Containerized <tspan font-weight="600" fill="{t['ink']}">FastAPI microservices</tspan> with Docker for</text>
  <text x="50" y="262" font-family="{FONT_SANS}" font-size="12" fill="{t['ink_muted']}">scalable REST delivery and clean Git/PR engineering workflows.</text>

  <!-- Right stacked education bento -->
  <g transform="translate({rx}, 0)">
    <!-- IIT Madras -->
    <g filter="url(#{uid}-shadow)">
      <rect x="0.5" y="0.5" width="{rw-1}" height="150" rx="18" fill="{t['card']}" stroke="url(#{uid}-rim)" stroke-width="1"/>
    </g>
    <rect x="1" y="26" width="3.5" height="98" rx="1.75" fill="url(#{uid}-acc)"/>
    <text x="26" y="34" font-family="{FONT_MONO}" font-size="9.6" font-weight="600" letter-spacing="0.12em" fill="{t['accent_a']}">EDUCATION  ·  01</text>
    <text x="26" y="68" font-family="{FONT_SANS}" font-size="20" font-weight="700" letter-spacing="-0.025em" fill="{t['ink']}">IIT Madras</text>
    <text x="26" y="90" font-family="{FONT_SANS}" font-size="12.5" font-weight="500" fill="{t['ink_2']}">B.S. in Data Science &amp; Applications</text>
    <rect x="26" y="106" width="82" height="22" rx="11" fill="{t['accent_soft']}" stroke="{t['accent_border']}" stroke-width="1"/>
    <text x="67" y="120.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="9" font-weight="600" fill="{t['accent_a']}">PURSUING</text>

    <!-- CMS College -->
    <g transform="translate(0, 166)">
      <g filter="url(#{uid}-shadow)">
        <rect x="0.5" y="0.5" width="{rw-1}" height="119" rx="18" fill="{t['card']}" stroke="url(#{uid}-rim)" stroke-width="1"/>
      </g>
      <text x="26" y="32" font-family="{FONT_MONO}" font-size="9.6" font-weight="600" letter-spacing="0.12em" fill="{t['ink_dim']}">EDUCATION  ·  02</text>
      <text x="26" y="62" font-family="{FONT_SANS}" font-size="15.5" font-weight="700" letter-spacing="-0.02em" fill="{t['ink']}">CMS College of Science &amp; Commerce</text>
      <text x="26" y="82" font-family="{FONT_SANS}" font-size="12" fill="{t['ink_2']}">B.Sc. in Information Technology</text>
      <text x="26" y="102" font-family="{FONT_MONO}" font-size="10" fill="{t['ink_dim']}">2023 – 2026  ·  Coimbatore</text>
    </g>
  </g>
</svg>
"""


def render_telemetry(t: dict[str, str], data: dict[str, Any]) -> str:
    w, h = 860, 224
    uid = f"tel-{t['name']}"
    kpis = [
        ("PUBLIC REPOS", str(data["public_repos"]), f"{data['owned_repos']} original builds", t["ink"]),
        ("STARS EARNED", str(data["total_stars"]), "open-source impact", t["star"]),
        ("LIVE DEPLOYS", str(data["live_deployments"]), "production URLs", t["accent_a"]),
        ("RECENT PUSHES", str(data["recent_pushes"]), f"{data['recent_active_days']} active days", t["live"]),
    ]

    kw, kgap = 196, 12
    kpi_svgs = []
    for i, (label, val, sub, color) in enumerate(kpis):
        kx = 20 + i * (kw + kgap)
        kpi_svgs.append(
            f'<rect x="{kx}" y="46" width="{kw}" height="68" rx="12" fill="{t["card_alt"]}" stroke="{t["border_flat"]}" stroke-width="1"/>'
            f'<text x="{kx+16}" y="66" font-family="{FONT_MONO}" font-size="8.8" font-weight="600" letter-spacing="0.08em" fill="{t["ink_dim"]}">{esc(label)}</text>'
            f'<text x="{kx+16}" y="92" font-family="{FONT_SANS}" font-size="24" font-weight="800" letter-spacing="-0.03em" fill="{color}">{esc(val)}</text>'
            f'<text x="{kx+16}" y="106" font-family="{FONT_SANS}" font-size="10" fill="{t["ink_muted"]}">{esc(sub)}</text>'
        )

    langs = data.get("languages") or []
    total_lang = sum(int(x["count"]) for x in langs) or 1
    bx, by, bw, bh = 36, 152, 376, 10
    cur = bx
    segs = []
    for idx, item in enumerate(langs):
        sw = (int(item["count"]) / total_lang) * bw
        if idx == len(langs) - 1:
            sw = bx + bw - cur
        col = LANG_COLORS.get(item["name"], "#64748B")
        segs.append(f'<rect x="{cur:.2f}" y="{by}" width="{max(sw,1):.2f}" height="{bh}" fill="{col}"/>')
        cur += sw

    legend = []
    for idx, item in enumerate(langs[:6]):
        c, r = idx % 3, idx // 3
        lx = 36 + c * 128
        ly = 180 + r * 18
        col = LANG_COLORS.get(item["name"], "#64748B")
        pct = round((int(item["count"]) / total_lang) * 100)
        name = item["name"].replace("Jupyter Notebook", "Notebooks")
        legend.append(
            f'<circle cx="{lx+3}" cy="{ly-3.5}" r="3.2" fill="{col}"/>'
            f'<text x="{lx+11}" y="{ly}" font-family="{FONT_SANS}" font-size="10.2" font-weight="500" fill="{t["ink_2"]}">{esc(name)}</text>'
            f'<text x="{lx+118}" y="{ly}" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" fill="{t["ink_dim"]}">{pct}%</text>'
        )

    recent = data.get("recent_repos") or []
    rsvgs = []
    for idx, r in enumerate(recent[:4]):
        ry = 148 + idx * 16.5
        col = LANG_COLORS.get(r.get("language", ""), "#64748B")
        rname = r["name"] if len(r["name"]) <= 22 else r["name"][:20] + "…"
        live_el = (
            f'<circle cx="728" cy="{ry-3}" r="2.5" fill="{t["live"]}"/>'
            f'<text x="735" y="{ry}" font-family="{FONT_MONO}" font-size="8.4" font-weight="600" fill="{t["live"]}">LIVE</text>'
            if r.get("live")
            else ""
        )
        rsvgs.append(
            f'<circle cx="462" cy="{ry-3}" r="3" fill="{col}"/>'
            f'<text x="472" y="{ry}" font-family="{FONT_MONO}" font-size="10.2" fill="{t["ink"]}">{esc(rname)}</text>'
            f'{live_el}'
            f'<text x="824" y="{ry}" text-anchor="end" font-family="{FONT_MONO}" font-size="9.4" fill="{t["ink_dim"]}">{esc(fmt_date(r.get("pushed_at","")))}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Live GitHub Telemetry">
  <defs>
    {common_defs(uid, t)}
    <clipPath id="{uid}-bar"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="5"/></clipPath>
  </defs>

  <g filter="url(#{uid}-shadow)">
    <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="18" fill="{t['card']}" stroke="url(#{uid}-rim)" stroke-width="1"/>
  </g>
  <rect x="20" y="0" width="{w-40}" height="1.5" fill="url(#{uid}-beam)"/>

  <text x="22" y="30" font-family="{FONT_MONO}" font-size="9.6" font-weight="600" letter-spacing="0.12em" fill="{t['accent_a']}">LIVE TELEMETRY</text>
  {pulse_dot(732, 26.5, t['live'], 2.6)}
  <text x="838" y="30" text-anchor="end" font-family="{FONT_MONO}" font-size="9.4" fill="{t['ink_dim']}">synced {esc(data['updated_at'])}</text>

  {"".join(kpi_svgs)}

  <!-- Language spectrum -->
  <rect x="20" y="124" width="408" height="84" rx="12" fill="{t['card_alt']}" stroke="{t['border_flat']}" stroke-width="1"/>
  <text x="36" y="143" font-family="{FONT_MONO}" font-size="8.6" font-weight="600" letter-spacing="0.08em" fill="{t['ink_dim']}">LANGUAGE SPECTRUM</text>
  <g clip-path="url(#{uid}-bar)">
    <rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="{t['surface']}"/>
    {"".join(segs)}
  </g>
  {"".join(legend)}

  <!-- Active deploys -->
  <rect x="442" y="124" width="398" height="84" rx="12" fill="{t['card_alt']}" stroke="{t['border_flat']}" stroke-width="1"/>
  {"".join(rsvgs)}
</svg>
"""


def browser_frame(
    x: float,
    y: float,
    w: float,
    h: float,
    url_label: str,
    inner_svg: str,
    t: dict[str, str],
    uid: str,
) -> str:
    bar_h = 26
    return f"""<g transform="translate({x},{y})">
      <defs>
        <clipPath id="{uid}-bclip"><rect x="0" y="{bar_h}" width="{w}" height="{h-bar_h}"/></clipPath>
        <clipPath id="{uid}-wclip"><rect x="0" y="0" width="{w}" height="{h}" rx="12"/></clipPath>
      </defs>
      <g clip-path="url(#{uid}-wclip)">
        <rect x="0" y="0" width="{w}" height="{h}" fill="{t['card_alt']}"/>
        <rect x="0" y="0" width="{w}" height="{bar_h}" fill="{t['browser_bar']}"/>
        <circle cx="14" cy="13" r="3.2" fill="#EF4444" opacity="0.85"/>
        <circle cx="25" cy="13" r="3.2" fill="#F59E0B" opacity="0.85"/>
        <circle cx="36" cy="13" r="3.2" fill="#10B981" opacity="0.85"/>
        <rect x="52" y="6" width="{w-64}" height="14" rx="5" fill="{t['surface']}"/>
        <text x="{52 + (w-64)/2}" y="16" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.4" fill="{t['ink_dim']}">{esc(url_label)}</text>
        <line x1="0" y1="{bar_h}" x2="{w}" y2="{bar_h}" stroke="{t['border_flat']}" stroke-width="1"/>
        <g clip-path="url(#{uid}-bclip)">{inner_svg}</g>
      </g>
      <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12" fill="none" stroke="url(#{uid}-rim)" stroke-width="1"/>
    </g>"""


def render_spotlight_bugdrop(t: dict[str, str], data: dict[str, Any], media: dict[str, str]) -> str:
    w, h = 860, 336
    uid = f"sp-bug-{t['name']}"
    stars = int(data.get("repo_stars", {}).get("bugdrop", 0))
    tx = 32.0
    tags_svg = []
    for label, acc in [("TypeScript", True), ("Shadow DOM", False), ("React", False), ("npm", False)]:
        csvg, cw = chip(tx, 224, label, t, accent=acc)
        tags_svg.append(csvg)
        tx += cw + 6

    shot = f'<image href="{media["bugdrop"]}" x="0" y="26" width="444" height="260" preserveAspectRatio="xMidYMin slice"/>'
    browser = browser_frame(388, 25, 444, 286, "bugdrop-dashboard.vercel.app", shot, t, uid)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="BugDrop — Featured Spotlight">
  <defs>
    {common_defs(uid, t)}
    <clipPath id="{uid}-clip"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="20"/></clipPath>
  </defs>

  <g clip-path="url(#{uid}-clip)">
    <rect x="0" y="0" width="{w}" height="{h}" fill="{t['card']}"/>
    <ellipse cx="640" cy="170" rx="220" ry="150" fill="{t['jade']}" opacity="0.11" filter="url(#{uid}-glow)"/>
    <rect x="0" y="0" width="{w}" height="2" fill="url(#{uid}-beam)"/>

    <!-- Left copy -->
    <text x="32" y="48" font-family="{FONT_MONO}" font-size="9.6" font-weight="600" letter-spacing="0.12em" fill="{t['jade']}">01  /  FLAGSHIP SUITE</text>
    <rect x="200" y="34" width="98" height="21" rx="10.5" fill="{t['jade_soft']}" stroke="{t['jade_border']}" stroke-width="1"/>
    {pulse_dot(213, 44.5, t['jade'], 2.5)}
    <text x="256" y="47.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.6" font-weight="600" fill="{t['jade']}">NPM + LIVE</text>

    <text x="32" y="96" font-family="{FONT_SANS}" font-size="34" font-weight="800" letter-spacing="-0.035em" fill="{t['ink']}">BugDrop</text>
    <text x="32" y="118" font-family="{FONT_MONO}" font-size="11.2" fill="{t['accent_b']}">@bugdrop-js/react  ·  3-repo platform</text>

    <text x="32" y="152" font-family="{FONT_SANS}" font-size="12.6" fill="{t['ink_2']}">Lightweight Shadow DOM-isolated bug widget that captures</text>
    <text x="32" y="170" font-family="{FONT_SANS}" font-size="12.6" fill="{t['ink_2']}">annotated screenshots, console errors &amp; failed requests</text>
    <text x="32" y="188" font-family="{FONT_SANS}" font-size="12.6" fill="{t['ink_2']}">straight into private GitHub Issues — zero frontend tokens.</text>

    {"".join(tags_svg)}

    <line x1="32" y1="268" x2="356" y2="268" stroke="{t['border_flat']}" stroke-width="1"/>
    <text x="32" y="294" font-family="{FONT_MONO}" font-size="10.2" font-weight="600" fill="{t['star']}">★ {stars}</text>
    <text x="72" y="294" font-family="{FONT_MONO}" font-size="9.6" fill="{t['ink_dim']}">{esc(data.get('suite_metrics', {}).get('bugdrop', _DEFAULT_SUITE_METRICS['bugdrop']))}</text>
    <text x="356" y="294" text-anchor="end" font-family="{FONT_SANS}" font-size="11.2" font-weight="600" fill="{t['jade']}">Suite →</text>

    {browser}
  </g>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="20" fill="none" stroke="url(#{uid}-rim)" stroke-width="1.1"/>
</svg>
"""


def render_spotlight_shopora(t: dict[str, str], data: dict[str, Any] | None = None) -> str:
    w, h = 860, 314
    uid = f"sp-shop-{t['name']}"
    # Bespoke high-craft Shopora AI agent interface mockup inside browser window
    inner = f"""
      <rect x="0" y="26" width="446" height="240" fill="{t['card']}"/>
      <!-- Sidebar -->
      <rect x="0" y="26" width="112" height="240" fill="{t['card_alt']}"/>
      <line x1="112" y1="26" x2="112" y2="266" stroke="{t['border_flat']}" stroke-width="1"/>
      <text x="14" y="48" font-family="{FONT_SANS}" font-size="11.5" font-weight="700" fill="{t['ink']}">Shopora<tspan fill="{t['accent_a']}">.</tspan></text>
      <rect x="12" y="60" width="88" height="22" rx="6" fill="{t['sapphire_soft']}" stroke="{t['sapphire_border']}" stroke-width="0.8"/>
      <text x="22" y="74" font-family="{FONT_SANS}" font-size="9" font-weight="600" fill="{t['sapphire']}">AI Concierge</text>
      <text x="22" y="98" font-family="{FONT_SANS}" font-size="8.8" fill="{t['ink_dim']}">Orders &amp; Cart</text>
      <text x="22" y="116" font-family="{FONT_SANS}" font-size="8.8" fill="{t['ink_dim']}">Saved Items</text>
      <text x="22" y="134" font-family="{FONT_SANS}" font-size="8.8" fill="{t['ink_dim']}">Embeddings</text>
      <rect x="12" y="228" width="88" height="22" rx="6" fill="{t['live_soft']}"/>
      {pulse_dot(22, 239, t['live'], 2.2)}
      <text x="30" y="242" font-family="{FONT_MONO}" font-size="7.6" font-weight="600" fill="{t['live']}">pgvector OK</text>

      <!-- User query bubble -->
      <rect x="166" y="40" width="264" height="32" rx="10" fill="{t['surface']}" stroke="{t['border_flat']}" stroke-width="0.8"/>
      <text x="178" y="59.5" font-family="{FONT_SANS}" font-size="9.2" fill="{t['ink']}">&quot;Best wireless ANC headphones under ₹10k?&quot;</text>

      <!-- Tool trace chip -->
      <rect x="128" y="82" width="224" height="20" rx="6" fill="{t['accent_soft']}" stroke="{t['accent_border']}" stroke-width="0.8"/>
      <text x="138" y="95" font-family="{FONT_MONO}" font-size="7.8" font-weight="600" fill="{t['accent_a']}">⚡ LangGraph → hybrid_search(k=3)</text>

      <!-- Product comparison cards -->
      <rect x="128" y="112" width="146" height="92" rx="10" fill="{t['card_alt']}" stroke="{t['border_flat']}" stroke-width="0.9"/>
      <rect x="138" y="122" width="44" height="16" rx="8" fill="{t['live_soft']}"/>
      <text x="160" y="133" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.4" font-weight="600" fill="{t['live']}">0.94 cos</text>
      <text x="138" y="155" font-family="{FONT_SANS}" font-size="10.2" font-weight="700" fill="{t['ink']}">Sony WH-CH720N</text>
      <text x="138" y="170" font-family="{FONT_SANS}" font-size="8.4" fill="{t['ink_muted']}">35h battery · Dual ANC</text>
      <text x="138" y="191" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{t['accent_a']}">₹8,990</text>
      <rect x="220" y="180" width="44" height="16" rx="5" fill="{t['accent_soft']}"/>
      <text x="242" y="191" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.2" font-weight="600" fill="{t['accent_a']}">+ Cart</text>

      <rect x="284" y="112" width="146" height="92" rx="10" fill="{t['card_alt']}" stroke="{t['border_flat']}" stroke-width="0.9"/>
      <rect x="294" y="122" width="44" height="16" rx="8" fill="{t['accent_soft']}"/>
      <text x="316" y="133" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.4" font-weight="600" fill="{t['accent_a']}">0.91 cos</text>
      <text x="294" y="155" font-family="{FONT_SANS}" font-size="10.2" font-weight="700" fill="{t['ink']}">Soundcore Space Q45</text>
      <text x="294" y="170" font-family="{FONT_SANS}" font-size="8.4" fill="{t['ink_muted']}">50h battery · LDAC</text>
      <text x="294" y="191" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{t['accent_a']}">₹9,499</text>
      <rect x="376" y="180" width="44" height="16" rx="5" fill="{t['surface']}"/>
      <text x="398" y="191" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.2" fill="{t['ink_2']}">Compare</text>

      <!-- Bottom input bar -->
      <rect x="128" y="218" width="302" height="32" rx="9" fill="{t['surface']}" stroke="{t['border_flat']}" stroke-width="0.8"/>
      <text x="140" y="237.5" font-family="{FONT_SANS}" font-size="8.8" fill="{t['ink_dim']}">Ask Shopora to compare, filter, or checkout…</text>
      <circle cx="414" cy="234" r="9" fill="url(#{uid}-acc)"/>
      <path d="M411 234h6M414 231l3 3-3 3" fill="none" stroke="#FFFFFF" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/>
    """

    browser = browser_frame(28, 24, 446, 266, "shopora-ai.vercel.app", inner, t, uid)

    # Animated RAG pipeline strip on right column
    pipe_svg = f"""
      <path id="{uid}-p" d="M510 218 L814 218" fill="none" stroke="{t['border_flat']}" stroke-width="1.5"/>
      <circle r="3" fill="{t['accent_a']}" filter="url(#{uid}-softglow)">
        <animateMotion dur="3.4s" repeatCount="indefinite"><mpath href="#{uid}-p"/></animateMotion>
      </circle>
      <circle r="2.2" fill="#FFFFFF">
        <animateMotion dur="3.4s" repeatCount="indefinite"><mpath href="#{uid}-p"/></animateMotion>
      </circle>
      <rect x="502" y="205" width="60" height="26" rx="7" fill="{t['surface']}" stroke="{t['border_flat']}" stroke-width="0.9"/>
      <text x="532" y="221" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.2" font-weight="600" fill="{t['ink']}">Query</text>
      <rect x="578" y="205" width="70" height="26" rx="7" fill="{t['accent_soft']}" stroke="{t['accent_border']}" stroke-width="0.9"/>
      <text x="613" y="221" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.2" font-weight="600" fill="{t['accent_a']}">pgvector</text>
      <rect x="664" y="205" width="78" height="26" rx="7" fill="{t['surface']}" stroke="{t['border_flat']}" stroke-width="0.9"/>
      <text x="703" y="221" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.2" font-weight="600" fill="{t['ink']}">LangGraph</text>
      <rect x="758" y="205" width="66" height="26" rx="7" fill="{t['live_soft']}" stroke="{t['live_border']}" stroke-width="0.9"/>
      <text x="791" y="221" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.2" font-weight="600" fill="{t['live']}">Order</text>
    """

    tx = 502.0
    tags_svg = []
    for label, acc in [("FastAPI", True), ("Redis", False), ("Docker", False), ("pytest", False)]:
        csvg, cw = chip(tx, 246, label, t, h=20, size=9.2, accent=acc)
        tags_svg.append(csvg)
        tx += cw + 5

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Shopora AI — Agentic Commerce Spotlight">
  <defs>
    {common_defs(uid, t)}
    <clipPath id="{uid}-clip"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="20"/></clipPath>
  </defs>

  <g clip-path="url(#{uid}-clip)">
    <rect x="0" y="0" width="{w}" height="{h}" fill="{t['card']}"/>
    <ellipse cx="220" cy="150" rx="220" ry="150" fill="{t['sapphire']}" opacity="0.11" filter="url(#{uid}-glow)"/>

    {browser}

    <!-- Right editorial -->
    <text x="502" y="48" font-family="{FONT_MONO}" font-size="9.6" font-weight="600" letter-spacing="0.12em" fill="{t['sapphire']}">02  /  AGENTIC COMMERCE</text>
    <text x="502" y="92" font-family="{FONT_SANS}" font-size="32" font-weight="800" letter-spacing="-0.035em" fill="{t['ink']}">Shopora AI</text>
    <text x="502" y="114" font-family="{FONT_MONO}" font-size="10.8" fill="{t['accent_b']}">Hybrid RAG  ·  Argon2 + rotating JWT</text>

    <text x="502" y="146" font-family="{FONT_SANS}" font-size="12.2" fill="{t['ink_2']}">Conversational shopping assistant fusing lexical +</text>
    <text x="502" y="164" font-family="{FONT_SANS}" font-size="12.2" fill="{t['ink_2']}">pgvector semantic search with LangGraph tool-calling</text>
    <text x="502" y="182" font-family="{FONT_SANS}" font-size="12.2" fill="{t['ink_2']}">across cart, checkout, orders, and shipments.</text>

    {pipe_svg}
    {"".join(tags_svg)}

    <text x="502" y="294" font-family="{FONT_MONO}" font-size="9.6" fill="{t['ink_dim']}">{esc((data or {}).get('suite_metrics', {}).get('shopora', _DEFAULT_SUITE_METRICS['shopora']))}</text>
    <text x="824" y="294" text-anchor="end" font-family="{FONT_SANS}" font-size="11.2" font-weight="600" fill="{t['sapphire']}">View repo →</text>
  </g>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="20" fill="none" stroke="url(#{uid}-rim)" stroke-width="1.1"/>
</svg>
"""


def render_showcase_jarvis(t: dict[str, str], data: dict[str, Any] | None = None) -> str:
    w, h = 422, 330
    uid = f"sh-jar-{t['name']}"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="JARVIS and DAYMARK — Local-First AI Assistant">
  <defs>
    {common_defs(uid, t)}
    <clipPath id="{uid}-clip"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="20"/></clipPath>
  </defs>

  <g clip-path="url(#{uid}-clip)">
    <rect x="0" y="0" width="{w}" height="{h}" fill="{t['card']}"/>
    <ellipse cx="211" cy="95" rx="170" ry="90" fill="{t['amethyst']}" opacity="0.11" filter="url(#{uid}-glow)"/>

    <!-- Stylized desktop chat + tool-trace mockup with Stark Lab HUD -->
    <rect x="20" y="18" width="382" height="176" rx="12" fill="{t['card_alt']}" stroke="url(#{uid}-rim)" stroke-width="1"/>
    <!-- Precision calibration corner brackets -->
    <path d="M26 30 V24 H32 M390 24 H396 V30 M26 182 V188 H32 M390 188 H396 V182" fill="none" stroke="{t['arc']}" stroke-width="1.2" opacity="0.55"/>
    <rect x="20" y="18" width="382" height="24" rx="12" fill="{t['browser_bar']}"/>
    <rect x="20" y="32" width="382" height="10" fill="{t['browser_bar']}"/>
    <line x1="20" y1="42" x2="402" y2="42" stroke="{t['border_flat']}" stroke-width="1"/>
    <!-- Mini rotating Arc-Reactor orbital ring -->
    <g transform="translate(36, 30)">
      <circle cx="0" cy="0" r="6" fill="none" stroke="{t['arc']}" stroke-width="0.9" stroke-dasharray="6 4" opacity="0.85">
        <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="8s" repeatCount="indefinite"/>
      </circle>
      <circle cx="0" cy="0" r="2.1" fill="{t['arc']}"/>
    </g>
    <text x="48" y="34" font-family="{FONT_MONO}" font-size="8.6" font-weight="600" fill="{t['ink']}">JARVIS  //  local-runtime</text>
    <!-- Animated token-stream waveform bars -->
    <g transform="translate(302, 24)" fill="{t['arc']}">
      <rect x="0" y="4" width="2" height="6" rx="1"><animate attributeName="height" values="4;11;5;9;4" dur="1.4s" repeatCount="indefinite"/><animate attributeName="y" values="5;1.5;4.5;2.5;5" dur="1.4s" repeatCount="indefinite"/></rect>
      <rect x="4" y="2" width="2" height="10" rx="1"><animate attributeName="height" values="10;4;12;6;10" dur="1.2s" repeatCount="indefinite"/><animate attributeName="y" values="2;5;1;4;2" dur="1.2s" repeatCount="indefinite"/></rect>
      <rect x="8" y="4" width="2" height="7" rx="1"><animate attributeName="height" values="6;12;4;10;6" dur="1.5s" repeatCount="indefinite"/><animate attributeName="y" values="4;1;5;2;4" dur="1.5s" repeatCount="indefinite"/></rect>
      <rect x="12" y="3" width="2" height="8" rx="1"><animate attributeName="height" values="9;5;11;4;9" dur="1.3s" repeatCount="indefinite"/><animate attributeName="y" values="2.5;4.5;1.5;5;2.5" dur="1.3s" repeatCount="indefinite"/></rect>
      <rect x="16" y="5" width="2" height="5" rx="1"><animate attributeName="height" values="4;9;5;8;4" dur="1.6s" repeatCount="indefinite"/><animate attributeName="y" values="5;2.5;4.5;3;5" dur="1.6s" repeatCount="indefinite"/></rect>
    </g>
    {pulse_dot(336, 30, t['live'], 2.4)}
    <text x="346" y="33.5" font-family="{FONT_MONO}" font-size="7.8" fill="{t['live']}">ollama</text>

    <!-- User prompt -->
    <rect x="122" y="54" width="266" height="26" rx="8" fill="{t['surface']}" stroke="{t['border_flat']}" stroke-width="0.8"/>
    <text x="134" y="70.5" font-family="{FONT_SANS}" font-size="9.4" fill="{t['ink']}">&quot;What&apos;s on my DAYMARK schedule today?&quot;</text>

    <!-- Tool trace -->
    <rect x="34" y="90" width="252" height="20" rx="6" fill="{t['amethyst_soft']}" stroke="{t['amethyst_border']}" stroke-width="0.8"/>
    <text x="44" y="103" font-family="{FONT_MONO}" font-size="7.8" font-weight="600" fill="{t['amethyst']}">&gt; daymark_list_tasks(today)  ·  3 found</text>

    <!-- Agent response -->
    <rect x="34" y="118" width="354" height="62" rx="9" fill="{t['card']}" stroke="{t['border_flat']}" stroke-width="0.8"/>
    <text x="46" y="136" font-family="{FONT_MONO}" font-size="8.6" fill="{t['ink_2']}">09:30  Ship BugDrop dashboard telemetry PR</text>
    <text x="46" y="152" font-family="{FONT_MONO}" font-size="8.6" fill="{t['ink_2']}">14:00  Benchmark hybrid pgvector recall</text>
    <text x="46" y="168" font-family="{FONT_MONO}" font-size="8.6" fill="{t['accent_a']}">17:30  Review IITM ML notes</text>
    <rect x="192" y="159" width="5.5" height="11" rx="1" fill="{t['accent_a']}">
      <animate attributeName="opacity" values="1;0;1" dur="1.1s" repeatCount="indefinite"/>
    </rect>

    <!-- Editorial bottom -->
    <text x="24" y="220" font-family="{FONT_MONO}" font-size="9.2" font-weight="600" letter-spacing="0.11em" fill="{t['amethyst']}">03  /  LOCAL-FIRST AI</text>
    <text x="24" y="250" font-family="{FONT_SANS}" font-size="22" font-weight="800" letter-spacing="-0.03em" fill="{t['ink']}">JARVIS + DAYMARK</text>
    <text x="24" y="272" font-family="{FONT_SANS}" font-size="11.5" fill="{t['ink_muted']}">Ollama streaming agent with Argon2id/CSRF security</text>
    <text x="24" y="288" font-family="{FONT_SANS}" font-size="11.5" fill="{t['ink_muted']}">&amp; encrypted read-only link to your productivity tracker.</text>

    <line x1="24" y1="302" x2="398" y2="302" stroke="{t['border_flat']}" stroke-width="1"/>
    <text x="24" y="319" font-family="{FONT_MONO}" font-size="9.1" fill="{t['ink_dim']}">{esc((data or {}).get('suite_metrics', {}).get('jarvis', _DEFAULT_SUITE_METRICS['jarvis']))}</text>
    <text x="398" y="319" text-anchor="end" font-family="{FONT_SANS}" font-size="10.6" font-weight="600" fill="{t['amethyst']}">2 repos →</text>
  </g>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="20" fill="none" stroke="url(#{uid}-rim)" stroke-width="1.1"/>
</svg>
"""


def render_showcase_waste(t: dict[str, str], data: dict[str, Any], media: dict[str, str]) -> str:
    w, h = 422, 330
    uid = f"sh-was-{t['name']}"
    stars = int(data.get("repo_stars", {}).get("waste-to-resource-ml", 0))
    ix, iy, iw, ih = 20, 18, 382, 176

    def bbox(bx: float, by: float, bw: float, bh: float, label: str, col: str) -> str:
        L = 9
        return f"""
        <path d="M{bx} {by+L}V{by}H{bx+L} M{bx+bw-L} {by}H{bx+bw}V{by+L} M{bx} {by+bh-L}V{by+bh}H{bx+L} M{bx+bw-L} {by+bh}H{bx+bw}V{by+bh-L}" fill="none" stroke="{col}" stroke-width="1.8" stroke-linecap="round"/>
        <rect x="{bx}" y="{by-16}" width="{round(est_w(label, 7.6, mono=True)+10,1)}" height="14" rx="4" fill="{col}"/>
        <text x="{bx+5}" y="{by-6.2}" font-family="{FONT_MONO}" font-size="7.6" font-weight="700" fill="#050507">{esc(label)}</text>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Waste-to-Resource ML — Computer Vision">
  <defs>
    {common_defs(uid, t)}
    <clipPath id="{uid}-clip"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="20"/></clipPath>
    <clipPath id="{uid}-img"><rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" rx="12"/></clipPath>
    <linearGradient id="{uid}-scan" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#2DD4BF" stop-opacity="0"/>
      <stop offset="78%" stop-color="#2DD4BF" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#F5D08A" stop-opacity="0.95"/>
    </linearGradient>
  </defs>

  <g clip-path="url(#{uid}-clip)">
    <rect x="0" y="0" width="{w}" height="{h}" fill="{t['card']}"/>
    <g clip-path="url(#{uid}-img)">
      <image href="{media['waste']}" x="{ix}" y="{iy}" width="{iw}" height="{ih}" preserveAspectRatio="xMidYMid slice"/>
      <rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" fill="#050507" opacity="0.16"/>
      {bbox(90, 44, 54, 114, "GLASS 0.98", "#2DD4BF")}
      {bbox(182, 78, 56, 82, "METAL 0.96", "#F5D08A")}
      {bbox(272, 66, 70, 96, "PAPER 0.97", "#FB923C")}

      <!-- Animated laser scan beam -->
      <rect x="{ix}" y="{iy}" width="{iw}" height="28" fill="url(#{uid}-scan)">
        <animateTransform attributeName="transform" type="translate" values="0 -28; 0 {ih}; 0 -28" dur="4.8s" repeatCount="indefinite"/>
      </rect>
    </g>
    <rect x="{ix+0.5}" y="{iy+0.5}" width="{iw-1}" height="{ih-1}" rx="12" fill="none" stroke="url(#{uid}-rim)" stroke-width="1"/>

    <!-- Editorial bottom -->
    <text x="24" y="220" font-family="{FONT_MONO}" font-size="9.2" font-weight="600" letter-spacing="0.11em" fill="{t['teal']}">04  /  COMPUTER VISION  ·  PINNED</text>
    <text x="24" y="250" font-family="{FONT_SANS}" font-size="22" font-weight="800" letter-spacing="-0.03em" fill="{t['ink']}">Waste-to-Resource</text>
    <text x="24" y="272" font-family="{FONT_SANS}" font-size="11.5" fill="{t['ink_muted']}">EfficientNet CNN classification &amp; reuse advisor</text>
    <text x="24" y="288" font-family="{FONT_SANS}" font-size="11.5" fill="{t['ink_muted']}">built with TensorFlow, OpenCV &amp; Flask for sustainability.</text>

    <line x1="24" y1="302" x2="398" y2="302" stroke="{t['border_flat']}" stroke-width="1"/>
    <text x="24" y="319" font-family="{FONT_MONO}" font-size="9.1" fill="{t['star']}">★ {stars}  <tspan fill="{t['ink_dim']}">·  {esc(data.get('suite_metrics', {}).get('waste', _DEFAULT_SUITE_METRICS['waste']))}</tspan></text>
    <text x="398" y="319" text-anchor="end" font-family="{FONT_SANS}" font-size="10.6" font-weight="600" fill="{t['teal']}">Repo →</text>
  </g>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="20" fill="none" stroke="url(#{uid}-rim)" stroke-width="1.1"/>
</svg>
"""


def render_edtech_gallery(t: dict[str, str], media: dict[str, str], data: dict[str, Any] | None = None) -> str:
    w, h = 860, 272
    uid = f"edt-{t['name']}"

    magizh_shot = f'<image href="{media["magizh"]}" x="0" y="26" width="384" height="150" preserveAspectRatio="xMidYMin slice"/>'
    magizh_browser = browser_frame(20, 44, 384, 174, "sslc-10-english.vercel.app", magizh_shot, t, f"{uid}-m")

    # Padikkalam 12 sleek bilingual Study Mode + FastAPI preview mockup
    pad_inner = f"""
      <rect x="0" y="26" width="384" height="148" fill="{t['card']}"/>
      <rect x="14" y="38" width="170" height="122" rx="9" fill="{t['card_alt']}" stroke="{t['border_flat']}" stroke-width="0.9"/>
      <text x="26" y="57" font-family="{FONT_MONO}" font-size="7.8" font-weight="600" fill="{t['accent_a']}">STUDY MODE · BILINGUAL</text>
      <text x="26" y="76" font-family="{FONT_SANS}" font-size="11" font-weight="700" fill="{t['ink']}">Two Gentlemen of Verona</text>
      <text x="26" y="92" font-family="{FONT_SANS}" font-size="8.4" fill="{t['ink_muted']}">Simple English + Tamil rationale</text>
      <rect x="26" y="102" width="146" height="22" rx="6" fill="{t['live_soft']}" stroke="{t['live_border']}" stroke-width="0.8"/>
      <text x="34" y="116" font-family="{FONT_MONO}" font-size="7.6" font-weight="600" fill="{t['live']}">✓ AI Question Gen ready</text>
      <text x="26" y="144" font-family="{FONT_MONO}" font-size="7.4" fill="{t['ink_dim']}">Supabase OAuth · RBAC · Admin CMS</text>

      <rect x="196" y="38" width="174" height="122" rx="9" fill="{t['card_alt']}" stroke="{t['border_flat']}" stroke-width="0.9"/>
      <text x="208" y="57" font-family="{FONT_MONO}" font-size="7.8" font-weight="600" fill="{t['accent_b']}">FASTAPI  /api/v1</text>
      <text x="208" y="77" font-family="{FONT_MONO}" font-size="8" fill="{t['live']}">GET  /health         200</text>
      <text x="208" y="94" font-family="{FONT_MONO}" font-size="8" fill="{t['ink_2']}">GET  /chapters       200</text>
      <text x="208" y="111" font-family="{FONT_MONO}" font-size="8" fill="{t['ink_2']}">POST /ai/generate    202</text>
      <text x="208" y="128" font-family="{FONT_MONO}" font-size="8" fill="{t['ink_2']}">GET  /tests/submit   200</text>
      <rect x="208" y="138" width="148" height="12" rx="4" fill="{t['accent_soft']}"/>
      <text x="282" y="147" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.9" font-weight="600" fill="{t['accent_a']}">SQLAlchemy · Alembic · Worker</text>
    """
    pad_browser = browser_frame(456, 44, 384, 174, "12-english-webapp · api + spa", pad_inner, t, f"{uid}-p")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Live Shipped EdTech Apps">
  <defs>{common_defs(uid, t)}</defs>

  <rect x="0.5" y="0.5" width="422" height="{h-1}" rx="18" fill="{t['card']}" stroke="url(#{uid}-rim)" stroke-width="1"/>
  <text x="22" y="29" font-family="{FONT_MONO}" font-size="9.2" font-weight="600" letter-spacing="0.1em" fill="{t['bronze']}">LIVE EDTECH  ·  SSLC 2027</text>
  <text x="402" y="29" text-anchor="end" font-family="{FONT_SANS}" font-size="10.2" font-weight="600" fill="{t['ink']}">Magizh English</text>
  {magizh_browser}
  <text x="22" y="242" font-family="{FONT_SANS}" font-size="11.2" font-weight="600" fill="{t['ink']}">{esc((data or {}).get('suite_metrics', {}).get('magizh', _DEFAULT_SUITE_METRICS['magizh']))}</text>
  <text x="402" y="242" text-anchor="end" font-family="{FONT_MONO}" font-size="9.4" fill="{t['bronze']}">Live →</text>
  <text x="22" y="257" font-family="{FONT_SANS}" font-size="10.1" fill="{t['ink_dim']}">Free SSLC Class 10 exam-prep platform (React + FastAPI)</text>

  <rect x="437.5" y="0.5" width="422" height="{h-1}" rx="18" fill="{t['card']}" stroke="url(#{uid}-rim)" stroke-width="1"/>
  <text x="458" y="29" font-family="{FONT_MONO}" font-size="9.2" font-weight="600" letter-spacing="0.1em" fill="{t['bronze']}">FULL-STACK LMS  ·  CLASS 12</text>
  <text x="838" y="29" text-anchor="end" font-family="{FONT_SANS}" font-size="10.2" font-weight="600" fill="{t['ink']}">Padikkalam 12</text>
  {pad_browser}
  <text x="458" y="242" font-family="{FONT_SANS}" font-size="11.2" font-weight="600" fill="{t['ink']}">{esc((data or {}).get('suite_metrics', {}).get('padikkalam', _DEFAULT_SUITE_METRICS['padikkalam']))}</text>
  <text x="838" y="242" text-anchor="end" font-family="{FONT_MONO}" font-size="9.4" fill="{t['bronze']}">Repo →</text>
  <text x="458" y="257" font-family="{FONT_SANS}" font-size="10.1" fill="{t['ink_dim']}">Modular monolith LMS · AI question gen · RBAC &amp; CMS</text>
</svg>
"""


def render_stack(t: dict[str, str]) -> str:
    """Crisp 6×3 Keynote glass showroom with authentic vector brand marks."""
    w, h = 860, 272
    uid = f"stk-{t['name']}"

    # (name, subtitle, brand_color, svg_icon_24x24)
    items = [
        ("Python", "Core AI / API", "#38BDF8", '<path d="M12 2C9 2 8 3.5 8 5.5V8h4v1H6.5C4.5 9 3 10.5 3 13s1.5 4 3.5 4H8v-2c0-2 1.5-3.5 3.5-3.5h4c1.5 0 2.5-1 2.5-2.5V5.5C18 3.5 16 2 12 2zm-1.5 2.5a1 1 0 110 2 1 1 0 010-2zM12 22c3 0 4-1.5 4-3.5V16h-4v-1h5.5c2 0 3.5-1.5 3.5-4s-1.5-4-3.5-4H16v2c0 2-1.5 3.5-3.5 3.5h-4C7 12.5 6 13.5 6 15v3.5C6 20.5 8 22 12 22zm1.5-2.5a1 1 0 110-2 1 1 0 010 2z"/>'),
        ("TypeScript", "Typed UI & SDK", "#3B82F6", '<rect x="3" y="3" width="18" height="18" rx="3" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M7 10h6M10 10v7M17 11.5c-.5-.5-1.5-.8-2.2-.3-.7.5-.7 1.4 0 1.8l1.6.9c.7.4.7 1.4 0 1.9-.7.5-1.8.2-2.4-.4" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>'),
        ("React", "Frontend UI", "#38BDF8", '<circle cx="12" cy="12" r="2"/><ellipse cx="12" cy="12" rx="9" ry="3.5" fill="none" stroke="currentColor" stroke-width="1.5"/><ellipse cx="12" cy="12" rx="9" ry="3.5" transform="rotate(60 12 12)" fill="none" stroke="currentColor" stroke-width="1.5"/><ellipse cx="12" cy="12" rx="9" ry="3.5" transform="rotate(120 12 12)" fill="none" stroke="currentColor" stroke-width="1.5"/>'),
        ("Next.js", "SSR / Full-Stack", t["ink"], '<circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.7"/><path d="M9 16V8l7 10M15 8v5" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>'),
        ("FastAPI", "Async Backend", "#10B981", '<circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.7"/><path d="M13 6l-5 7h4l-1 5 5-7h-4l1-5z" fill="currentColor"/>'),
        ("PostgreSQL", "pgvector / SQL", "#60A5FA", '<ellipse cx="12" cy="6" rx="7" ry="3" fill="none" stroke="currentColor" stroke-width="1.7"/><path d="M5 6v6c0 1.7 3.1 3 7 3s7-1.3 7-3V6M5 12v6c0 1.7 3.1 3 7 3s7-1.3 7-3v-6" fill="none" stroke="currentColor" stroke-width="1.7"/>'),
        ("LangGraph", "Agentic Flows", "#818CF8", '<circle cx="6" cy="6" r="2.2"/><circle cx="18" cy="6" r="2.2"/><circle cx="12" cy="18" r="2.2"/><path d="M8 6h8M7 8l4 8M17 8l-4 8" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>'),
        ("LangChain", "RAG & Tools", "#34D399", '<path d="M10 13a5 5 0 0 0 7.5.5l2-2a5 5 0 0 0-7-7l-1.5 1.5M14 11a5 5 0 0 0-7.5-.5l-2 2a5 5 0 0 0 7 7l1.5-1.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>'),
        ("Ollama", "Local LLMs", t["ink"], '<circle cx="12" cy="12" r="7" fill="none" stroke="currentColor" stroke-width="1.7"/><circle cx="9.5" cy="11" r="1"/><circle cx="14.5" cy="11" r="1"/><path d="M9.5 15c1.5 1 3.5 1 5 0M7 6L6 3M17 6l1-3" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>'),
        ("Redis", "Cache / Queues", "#F43F5E", '<path d="M12 4l8 3.5-8 3.5-8-3.5L12 4zM4 12l8 3.5 8-3.5M4 16.5L12 20l8-3.5" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>'),
        ("Docker", "Containers", "#0EA5E9", '<rect x="5" y="10" width="3" height="3" fill="currentColor"/><rect x="9" y="10" width="3" height="3" fill="currentColor"/><rect x="13" y="10" width="3" height="3" fill="currentColor"/><rect x="9" y="6" width="3" height="3" fill="currentColor"/><path d="M3 14h16c-.5 4-3 6-8 6-4.5 0-8-2.5-8-6z" fill="none" stroke="currentColor" stroke-width="1.6"/>'),
        ("Kubernetes", "Orchestration", "#60A5FA", '<polygon points="12,3 20,7.5 20,16.5 12,21 4,16.5 4,7.5" fill="none" stroke="currentColor" stroke-width="1.6"/><circle cx="12" cy="12" r="2.5" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M12 3v6.5M20 7.5l-5.8 3.2M4 7.5l5.8 3.2M12 14.5V21" stroke="currentColor" stroke-width="1.3"/>'),
        ("TensorFlow", "Deep Learning", "#FB923C", '<path d="M4 8l8-4 8 4v3l-4-2v11l-4 2-4-2V9l-4 2V8z" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/>'),
        ("OpenCV", "Vision / CNN", "#22D3EE", '<circle cx="12" cy="6.5" r="3" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="7" cy="16" r="3" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="17" cy="16" r="3" fill="none" stroke="currentColor" stroke-width="1.8"/>'),
        ("Tailwind", "Design System", "#38BDF8", '<path d="M12 6c-2.5 0-4 1.3-4.5 3.8 1-.8 2-1.1 3-.8.6.2 1 .6 1.5 1.1.8.8 1.7 1.7 3.7 1.7 2.5 0 4-1.3 4.5-3.8-1 .8-2 1.1-3 .8-.6-.2-1-.6-1.5-1.1C14.9 6.9 14 6 12 6zM7.5 12.2c-2.5 0-4 1.3-4.5 3.8 1-.8 2-1.1 3-.8.6.2 1 .6 1.5 1.1.8.8 1.7 1.7 3.7 1.7 2.5 0 4-1.3 4.5-3.8-1 .8-2 1.1-3 .8-.6-.2-1-.6-1.5-1.1-.8-.8-1.7-1.7-3.7-1.7z" fill="currentColor"/>'),
        ("pytest", "Test Suites", "#A78BFA", '<path d="M9 3h6M10 3v6l-5 9a2 2 0 001.7 3h10.6a2 2 0 001.7-3l-5-9V3" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/><path d="M7.5 15h9" stroke="currentColor" stroke-width="1.5"/>'),
        ("Git & Linux", "CI / Workflows", "#F97316", '<circle cx="6" cy="6" r="2"/><circle cx="18" cy="6" r="2"/><circle cx="6" cy="18" r="2"/><path d="M6 8v8M18 8c0 5-6 4-12 8" fill="none" stroke="currentColor" stroke-width="1.7"/>'),
        ("Vercel", "Edge Deploy", t["ink"], '<path d="M12 4l9 15H3L12 4z" fill="currentColor"/>'),
    ]

    cols = 6
    tw, th = 128, 60
    gx, gy = 10, 10
    tiles = []
    for i, (name, sub, color, icon) in enumerate(items):
        c, r = i % cols, i // cols
        tx = 21 + c * (tw + gx)
        ty = 52 + r * (th + gy)
        tiles.append(
            f'<g transform="translate({tx},{ty})">'
            f'<rect x="0" y="0" width="{tw}" height="{th}" rx="12" fill="{t["card_alt"]}" stroke="{t["border_flat"]}" stroke-width="1"/>'
            f'<g transform="translate(11, 18) scale(0.95)" color="{color}" fill="{color}">{icon}</g>'
            f'<text x="41" y="27" font-family="{FONT_SANS}" font-size="11.2" font-weight="700" fill="{t["ink"]}">{esc(name)}</text>'
            f'<text x="41" y="42" font-family="{FONT_MONO}" font-size="8.2" fill="{t["ink_dim"]}">{esc(sub)}</text>'
            f'</g>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Technical Stack Showroom">
  <defs>{common_defs(uid, t)}</defs>
  <g filter="url(#{uid}-shadow)">
    <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="18" fill="{t['card']}" stroke="url(#{uid}-rim)" stroke-width="1"/>
  </g>
  <text x="24" y="32" font-family="{FONT_MONO}" font-size="9.6" font-weight="600" letter-spacing="0.12em" fill="{t['accent_a']}">TECHNICAL STACK</text>
  <text x="{w-24}" y="32" text-anchor="end" font-family="{FONT_MONO}" font-size="9.2" fill="{t['ink_dim']}">production-tested across shipped apps &amp; internship</text>
  {"".join(tiles)}
</svg>
"""


def render_footer(t: dict[str, str], data: dict[str, Any]) -> str:
    w, h = 860, 158
    uid = f"ftr-{t['name']}"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Connect with Hari Prasath S">
  <defs>
    {common_defs(uid, t)}
    <clipPath id="{uid}-clip"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="20"/></clipPath>
  </defs>

  <g clip-path="url(#{uid}-clip)">
    <rect x="0" y="0" width="{w}" height="{h}" fill="{t['canvas']}"/>
    <ellipse cx="430" cy="140" rx="280" ry="70" fill="{t['accent_b']}" opacity="0.14" filter="url(#{uid}-glow)">
      <animate attributeName="rx" values="250;310;250" dur="12s" repeatCount="indefinite"/>
    </ellipse>
    <rect x="0" y="0" width="{w}" height="2" fill="url(#{uid}-beam)"/>

    {hp_monogram(36, 32, 36, t, uid)}
    <text x="88" y="49" font-family="{FONT_SANS}" font-size="23" font-weight="800" letter-spacing="-0.03em" fill="{t['ink']}">Let&apos;s build intelligent software together.</text>
    <text x="88" y="72" font-family="{FONT_SANS}" font-size="12.6" fill="{t['ink_muted']}">Open to full-time AI, GenAI &amp; Full-Stack Engineering roles — Remote &amp; India.</text>

    <rect x="{w-170}" y="42" width="134" height="32" rx="16" fill="url(#{uid}-acc)"/>
    <text x="{w-103}" y="62" text-anchor="middle" font-family="{FONT_SANS}" font-size="11.5" font-weight="700" fill="{t['cta_ink']}">Say hello →</text>

    <line x1="36" y1="104" x2="{w-36}" y2="104" stroke="{t['border_flat']}" stroke-width="1"/>
    <text x="36" y="131" font-family="{FONT_MONO}" font-size="9.6" fill="{t['ink_dim']}">hariprasathai07@gmail.com   ·   linkedin.com/in/hariprasath-ai</text>
    <text x="{w-36}" y="131" text-anchor="end" font-family="{FONT_MONO}" font-size="9.4" fill="{t['ink_dim']}">Auto-synced {esc(data['updated_at'])} via GitHub Actions</text>
  </g>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="20" fill="none" stroke="url(#{uid}-rim)" stroke-width="1.2"/>
</svg>
"""


def render_typing(t: dict[str, str]) -> str:
    """Pure local animated typing/cycling tagline SVG — zero 3rd-party dependency."""
    w, h = 860, 44
    uid = f"typ-{t['name']}"
    lines = [
        "AI &amp; Full-Stack Engineer  ·  Building Systems That Ship",
        "Architecting LangGraph Workflows &amp; Hybrid pgvector RAG",
        "Production FastAPI Microservices + React &amp; TypeScript",
        "B.S. Data Science @ IIT Madras  ·  Intern @ Magizh Tech",
    ]
    dur = 16.0  # 4s per line
    anim_lines = []
    for idx, text in enumerate(lines):
        if idx == 0:
            vals = "1;1;0;0;1"
            kts = "0;0.210;0.250;0.960;1"
        else:
            t0 = idx / len(lines)
            t_in = min(1.0, t0 + 0.035)
            t_hold = min(1.0, t0 + 0.215)
            t_out = min(1.0, t0 + 0.250)
            vals = "0;0;1;1;0;0"
            kts = f"0;{t0:.3f};{t_in:.3f};{t_hold:.3f};{t_out:.3f};1"
        anim_lines.append(
            f'<text x="{w/2}" y="27" text-anchor="middle" font-family="{FONT_MONO}" '
            f'font-size="13.5" font-weight="600" letter-spacing="0.03em" fill="url(#{uid}-acc)" opacity="{1 if idx==0 else 0}">'
            f'{text}'
            f'<animate attributeName="opacity" values="{vals}" keyTimes="{kts}" dur="{dur}s" repeatCount="indefinite"/>'
            f'</text>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Role tagline">
  <defs>{common_defs(uid, t)}</defs>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12" fill="{t['card']}" stroke="url(#{uid}-rim)" stroke-width="1"/>
  <rect x="18" y="0" width="{w-36}" height="1.5" fill="url(#{uid}-beam)"/>
  {pulse_dot(26, 22, t['accent_b'], 2.8)}
  {"".join(anim_lines)}
  <rect x="{w-30}" y="15" width="4.5" height="14" rx="1" fill="{t['accent_a']}">
    <animate attributeName="opacity" values="1;0;1" dur="1.0s" repeatCount="indefinite"/>
  </rect>
</svg>
"""


def render_journey(t: dict[str, str], data: dict[str, Any] | None = None) -> str:
    """Horizontal animated Journey Arc SVG: CMS College -> IIT Madras -> Magizh Tech -> Production AI."""
    w, h = 860, 178
    uid = f"jrn-{t['name']}"
    cur_year = (data or {}).get("year", dt.datetime.now(dt.timezone.utc).year)
    live_deploys = (data or {}).get("live_deployments", 14)
    stops = [
        ("2023 – 2026", "CMS College", "B.Sc. Information Tech", "Foundations in CS & Python", t["bronze"]),
        ("PURSUING", "IIT Madras", "B.S. Data Science", "ML, stats & applied AI", t["sapphire"]),
        ("DEC 2025 – NOW", "Magizh Tech", "AI & Backend Intern", "Multimodal bots & FastAPI", t["jade"]),
        (f"{cur_year} & BEYOND", "Production AI", f"{live_deploys}+ Live Deployments", "BugDrop, Shopora & JARVIS", t["accent_b"]),
    ]
    xs = [112, 324, 536, 748]
    rail_y = 66
    cards = []
    for i, (yr, title, role, note, col) in enumerate(stops):
        cx = xs[i]
        cards.append(
            f'<circle cx="{cx}" cy="{rail_y}" r="8" fill="{col}" opacity="0.22">'
            f'<animate attributeName="r" values="7;14;7" begin="{i*0.6:.1f}s" dur="3.2s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.32;0;0.32" begin="{i*0.6:.1f}s" dur="3.2s" repeatCount="indefinite"/>'
            f'</circle>'
            f'<circle cx="{cx}" cy="{rail_y}" r="5.5" fill="{col}" stroke="{t["card"]}" stroke-width="2"/>'
            f'<text x="{cx}" y="44" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.6" font-weight="600" letter-spacing="0.08em" fill="{col}">{esc(yr)}</text>'
            f'<rect x="{cx-92}" y="86" width="184" height="72" rx="11" fill="{t["card_alt"]}" stroke="{t["border_flat"]}" stroke-width="1"/>'
            f'<text x="{cx}" y="109" text-anchor="middle" font-family="{FONT_SANS}" font-size="13.5" font-weight="700" fill="{t["ink"]}">{esc(title)}</text>'
            f'<text x="{cx}" y="127" text-anchor="middle" font-family="{FONT_SANS}" font-size="10.8" font-weight="500" fill="{t["ink_2"]}">{esc(role)}</text>'
            f'<text x="{cx}" y="144" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.8" fill="{t["ink_dim"]}">{esc(note)}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Engineering Journey Timeline">
  <defs>{common_defs(uid, t)}</defs>
  <g filter="url(#{uid}-shadow)">
    <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="18" fill="{t['card']}" stroke="url(#{uid}-rim)" stroke-width="1"/>
  </g>
  <text x="24" y="26" font-family="{FONT_MONO}" font-size="9.2" font-weight="600" letter-spacing="0.12em" fill="{t['accent_b']}">THE JOURNEY</text>
  <text x="{w-24}" y="26" text-anchor="end" font-family="{FONT_MONO}" font-size="8.8" fill="{t['ink_dim']}">Coimbatore → Production AI Engineering</text>

  <path id="{uid}-rail" d="M{xs[0]} {rail_y} L{xs[-1]} {rail_y}" fill="none" stroke="{t['border_flat']}" stroke-width="2.5"/>
  <circle r="4.5" fill="{t['accent_a']}" filter="url(#{uid}-softglow)">
    <animateMotion dur="5.5s" repeatCount="indefinite"><mpath href="#{uid}-rail"/></animateMotion>
  </circle>
  <circle r="2.6" fill="#FFFFFF">
    <animateMotion dur="5.5s" repeatCount="indefinite"><mpath href="#{uid}-rail"/></animateMotion>
  </circle>

  {"".join(cards)}
</svg>
"""


def render_quote(t: dict[str, str]) -> str:
    """Museum-grade closing credo card."""
    w, h = 860, 106
    uid = f"qt-{t['name']}"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Engineering Credo">
  <defs>{common_defs(uid, t)}</defs>
  <g filter="url(#{uid}-shadow)">
    <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="16" fill="{t['card']}" stroke="url(#{uid}-rim)" stroke-width="1"/>
  </g>
  <rect x="24" y="0" width="{w-48}" height="1.5" fill="url(#{uid}-beam)"/>
  <text x="42" y="54" font-family="Georgia, 'Times New Roman', serif" font-size="42" font-weight="700" fill="url(#{uid}-acc)" opacity="0.65">&#x201C;</text>
  <text x="{w/2}" y="52" text-anchor="middle" font-family="Georgia, 'Times New Roman', serif" font-style="italic" font-size="18.5" fill="{t['ink']}">First, make it work. Then make it resilient. Then ship it to real users.</text>
  <line x1="340" y1="68" x2="520" y2="68" stroke="{t['border_flat']}" stroke-width="1"/>
  <text x="{w/2}" y="86" text-anchor="middle" font-family="{FONT_MONO}" font-size="9" font-weight="600" letter-spacing="0.14em" fill="{t['accent_b']}">HARI PRASATH S  ·  ENGINEERING CREDO</text>
</svg>
"""


def render_schematic(t: dict[str, str]) -> str:
    """Stark Lab inspired SYSTEM SCHEMATIC blueprint SVG (dual-theme: Holographic Lab / Drafting Blueprint)."""
    w, h = 860, 298
    uid = f"sch-{t['name']}"
    is_dark = t["name"] == "dark"
    grid_col = "#38BDF8" if is_dark else "#8A5D16"
    grid_op = "0.05" if is_dark else "0.055"

    # Bus paths connecting real architecture layers
    p_top_l = "M176 92 C210 92, 206 144, 240 144"
    p_bot_l = "M176 196 C210 196, 206 144, 240 144"
    p_gw_core = "M366 144 L388 144"
    p_core_mem = "M524 144 C562 144, 566 92, 608 92"
    p_core_inf = "M524 144 C562 144, 566 196, 608 196"
    p_bus = "M608 92 L608 196"

    def packet(path_id: str, color: str, dur: float, begin: float = 0.0, r: float = 2.6) -> str:
        return (
            f'<circle r="{r}" fill="{color}" filter="url(#{uid}-softglow)">'
            f'<animateMotion dur="{dur}s" begin="{begin}s" repeatCount="indefinite">'
            f'<mpath href="#{path_id}"/></animateMotion></circle>'
            f'<circle r="{r*0.55:.1f}" fill="#FFFFFF">'
            f'<animateMotion dur="{dur}s" begin="{begin}s" repeatCount="indefinite">'
            f'<mpath href="#{path_id}"/></animateMotion></circle>'
        )

    def node(x: float, y: float, nw: float, nh: float, eyebrow: str, title: str, sub: str, accent: str) -> str:
        return (
            f'<rect x="{x}" y="{y}" width="{nw}" height="{nh}" rx="10" fill="{t["card_alt"]}" stroke="{t["border_flat"]}" stroke-width="1"/>'
            f'<path d="M{x+1} {y+10} V{y+1} H{x+10} M{x+nw-10} {y+1} H{x+nw-1} V{y+10}" fill="none" stroke="{accent}" stroke-width="1.2" opacity="0.7"/>'
            f'<text x="{x+14}" y="{y+20}" font-family="{FONT_MONO}" font-size="7.8" font-weight="600" letter-spacing="0.09em" fill="{accent}">{esc(eyebrow)}</text>'
            f'<text x="{x+14}" y="{y+39}" font-family="{FONT_SANS}" font-size="13" font-weight="700" fill="{t["ink"]}">{esc(title)}</text>'
            f'<text x="{x+14}" y="{y+55}" font-family="{FONT_MONO}" font-size="8.2" fill="{t["ink_dim"]}">{esc(sub)}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Production AI System Schematic">
  <defs>
    {common_defs(uid, t)}
    <clipPath id="{uid}-clip"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="20"/></clipPath>
    <pattern id="{uid}-grid" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M24 0 H0 V24" fill="none" stroke="{grid_col}" stroke-width="0.6" opacity="{grid_op}"/>
    </pattern>
  </defs>

  <g clip-path="url(#{uid}-clip)">
    <rect x="0" y="0" width="{w}" height="{h}" fill="{t['card']}"/>
    <rect x="0" y="0" width="{w}" height="{h}" fill="url(#{uid}-grid)"/>
    <ellipse cx="456" cy="144" rx="180" ry="110" fill="{t['arc']}" opacity="{'0.08' if is_dark else '0.04'}" filter="url(#{uid}-glow)"/>
    <rect x="0" y="0" width="{w}" height="1.8" fill="url(#{uid}-beam)"/>

    <!-- Calibration corner brackets -->
    <path d="M16 30 V16 H30 M830 16 H844 V30 M16 268 V282 H30 M830 282 H844 V268" fill="none" stroke="{t['accent_b']}" stroke-width="1.3" opacity="0.5"/>

    <!-- Header telemetry -->
    <text x="28" y="34" font-family="{FONT_MONO}" font-size="9.4" font-weight="600" letter-spacing="0.14em" fill="{t['arc']}">SYSTEM SCHEMATIC  //  MK-IV</text>
    <text x="832" y="34" text-anchor="end" font-family="{FONT_MONO}" font-size="8.6" letter-spacing="0.08em" fill="{t['ink_dim']}">LIVE REFERENCE ARCHITECTURE  ·  END-TO-END AI STACK</text>

    <!-- Bus paths -->
    <path id="{uid}-pt" d="{p_top_l}" fill="none" stroke="{t['border_flat']}" stroke-width="1.5"/>
    <path id="{uid}-pb" d="{p_bot_l}" fill="none" stroke="{t['border_flat']}" stroke-width="1.5"/>
    <path id="{uid}-pg" d="{p_gw_core}" fill="none" stroke="{t['accent_b']}" stroke-width="1.3" opacity="0.45"/>
    <path id="{uid}-pm" d="{p_core_mem}" fill="none" stroke="{t['arc']}" stroke-width="1.3" opacity="0.38"/>
    <path id="{uid}-pi" d="{p_core_inf}" fill="none" stroke="{t['accent_b']}" stroke-width="1.3" opacity="0.38"/>
    <path d="{p_bus}" fill="none" stroke="{t['border_flat']}" stroke-width="1" stroke-dasharray="3 4"/>

    <!-- Flowing signal packets -->
    {packet(f"{uid}-pt", t['arc'], 2.8, 0.0)}
    {packet(f"{uid}-pb", t['accent_a'], 3.2, 1.1)}
    {packet(f"{uid}-pm", t['arc'], 2.6, 0.4)}
    {packet(f"{uid}-pi", t['accent_a'], 2.9, 1.4)}

    <!-- Left input nodes -->
    {node(32, 58, 144, 68, "01 · CLIENT", "React & Next.js", "TypeScript · Tailwind", t['accent_b'])}
    {node(32, 162, 144, 68, "02 · EDGE SDK", "Shadow DOM", "BugDrop · Vercel CDN", t['jade'])}

    <!-- Gateway node -->
    {node(240, 110, 126, 68, "03 · GATEWAY", "FastAPI", "Argon2id · JWT · CSRF", t['sapphire'])}

    <!-- CENTERPIECE: Rotating Holographic Core Engine -->
    <g transform="translate(456, 144)">
      <circle cx="0" cy="0" r="68" fill="none" stroke="{t['accent_b']}" stroke-width="0.9" stroke-dasharray="4 7 18 7" opacity="0.55">
        <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="22s" repeatCount="indefinite"/>
      </circle>
      <circle cx="0" cy="0" r="57" fill="none" stroke="{t['arc']}" stroke-width="1.25" stroke-dasharray="28 16 10 14 36 16" opacity="0.82">
        <animateTransform attributeName="transform" type="rotate" from="360" to="0" dur="14s" repeatCount="indefinite"/>
      </circle>
      <circle cx="0" cy="0" r="46" fill="{t['card_alt']}" stroke="{t['arc_border']}" stroke-width="1.4"/>
      <circle cx="0" cy="0" r="39" fill="{t['arc_soft']}"/>
      <text x="0" y="-6" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.4" font-weight="600" letter-spacing="0.1em" fill="{t['arc']}">CORE</text>
      <text x="0" y="9" text-anchor="middle" font-family="{FONT_SANS}" font-size="11.5" font-weight="800" fill="{t['ink']}">LangGraph</text>
      <text x="0" y="21" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.8" fill="{t['ink_muted']}">tool runtime</text>
    </g>

    <!-- Right memory & inference nodes -->
    {node(608, 58, 220, 68, "04 · HYBRID MEMORY", "PostgreSQL + pgvector", "BM25 + cosine · Redis cache", t['arc'])}
    {node(608, 162, 220, 68, "05 · INFERENCE", "Ollama · Google GenAI", "Local-first SSE streaming", t['amethyst'])}

    <!-- Bottom technical spec strip -->
    <line x1="32" y1="248" x2="828" y2="248" stroke="{t['border_flat']}" stroke-width="1"/>
    <text x="32" y="270" font-family="{FONT_MONO}" font-size="8.4" fill="{t['ink_dim']}"><tspan fill="{t['arc']}">●</tspan>  HYBRID RETRIEVAL (LEXICAL + VECTOR)</text>
    <text x="278" y="270" font-family="{FONT_MONO}" font-size="8.4" fill="{t['ink_dim']}"><tspan fill="{t['jade']}">●</tspan>  ASYNC BACKGROUND TASKS</text>
    <text x="478" y="270" font-family="{FONT_MONO}" font-size="8.4" fill="{t['ink_dim']}"><tspan fill="{t['accent_b']}">●</tspan>  ARGON2ID + HTTPONLY ROTATING JWT</text>
    <text x="828" y="270" text-anchor="end" font-family="{FONT_MONO}" font-size="8.4" fill="{t['ink_dim']}"><tspan fill="{t['amethyst']}">●</tspan>  DOCKER · PYTEST</text>
  </g>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="20" fill="none" stroke="url(#{uid}-rim)" stroke-width="1.1"/>
</svg>
"""


def _fmt_span(start: str, end: str) -> str:
    if not start or not end:
        return "—"
    return f"{fmt_date(start)} – {fmt_date(end)}"


def render_streaks(t: dict[str, str], data: dict[str, Any]) -> str:
    """Stark Lab 860px dual-theme Streaks, Longest Streak & Reach card with animated CAD icons."""
    w, h = 860, 212
    uid = f"strk-{t['name']}"
    s = {**_DEFAULT_STREAKS, **(data.get("streaks") or {})}
    cur_val = int(s["current"])
    lng_val = int(s["longest"])
    tot_val = int(s["total_contributions"])
    act_val = int(s["active_days"])
    cur_span = _fmt_span(s["current_start"], s["current_end"])
    lng_span = _fmt_span(s["longest_start"], s["longest_end"])
    last_14 = list(s.get("last_14") or [0] * 14)[-14:]
    if len(last_14) < 14:
        last_14 = ([0] * (14 - len(last_14))) + last_14

    is_dark = t["name"] == "dark"
    lvl_palette = (
        [t["surface"], "#3b3019", "#7c5c20", "#c9953b", "#fce7b2"]
        if is_dark
        else [t["surface"], "#ede2cc", "#dcbe86", "#b58129", "#7c5312"]
    )

    # 3 equal precision chambers
    cw, gap = 264, 12
    x0 = 22
    cy_card = 44
    ch = 114

    # 1) Rotating Arc-Reactor Flame Core (Current Streak)
    flame_icon = f"""<g transform="translate({x0 + 48}, {cy_card + 57})">
      <circle cx="0" cy="0" r="29" fill="{t['accent_soft']}" stroke="{t['accent_border']}" stroke-width="1"/>
      <circle cx="0" cy="0" r="24" fill="none" stroke="{t['accent_b']}" stroke-width="1" stroke-dasharray="10 6 4 6" opacity="0.8">
        <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="14s" repeatCount="indefinite"/>
      </circle>
      <circle cx="0" cy="0" r="18.5" fill="none" stroke="{t['arc']}" stroke-width="0.9" stroke-dasharray="6 5" opacity="0.65">
        <animateTransform attributeName="transform" type="rotate" from="360" to="0" dur="9s" repeatCount="indefinite"/>
      </circle>
      <path d="M0 -11 C4 -6 8 -2 8 3 C8 8 4.4 11 0 11 C-4.4 11 -8 8 -8 3 C-8 -1 -5.2 -3.6 -3.5 -6 C-3 -2.5 -1 -1.5 0 -11 Z" fill="url(#{uid}-acc)">
        <animate attributeName="opacity" values="0.88;1;0.88" dur="2.2s" repeatCount="indefinite"/>
      </path>
      <path d="M0 -2 C2.2 1 3.6 3 3.6 5.2 C3.6 7.5 2 9 0 9 C-2 9 -3.6 7.5 -3.6 5.2 C-3.6 3 -2.2 1 0 -2 Z" fill="{t['arc'] if is_dark else '#FFFFFF'}" opacity="0.88"/>
    </g>"""

    # 2) Counter-rotating CAD Peak / Crown Emblem (Longest Streak)
    crown_icon = f"""<g transform="translate({x0 + (cw + gap) + 48}, {cy_card + 57})">
      <circle cx="0" cy="0" r="29" fill="{t['accent_soft']}" stroke="{t['accent_border']}" stroke-width="1"/>
      <polygon points="0,-24 21,-12 21,12 0,24 -21,12 -21,-12" fill="none" stroke="{t['accent_b']}" stroke-width="0.9" stroke-dasharray="4 3" opacity="0.72">
        <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="24s" repeatCount="indefinite"/>
      </polygon>
      <circle cx="0" cy="0" r="18" fill="none" stroke="{t['accent_a']}" stroke-width="1" stroke-dasharray="14 8" opacity="0.75">
        <animateTransform attributeName="transform" type="rotate" from="360" to="0" dur="12s" repeatCount="indefinite"/>
      </circle>
      <path d="M-11 7 L-8 -5 L-2 1 L0 -8 L2 1 L8 -5 L11 7 Z" fill="url(#{uid}-acc)" stroke="{t['accent_a']}" stroke-width="0.6" stroke-linejoin="round"/>
      <rect x="-10" y="9" width="20" height="2.4" rx="1.2" fill="{t['accent_a']}"/>
    </g>"""

    # 3) Sweeping Radar-Eye Optical Scanner (Profile Reach / Contributions)
    eye_icon = f"""<g transform="translate({x0 + (cw + gap) * 2 + 48}, {cy_card + 57})">
      <circle cx="0" cy="0" r="29" fill="{t['arc_soft']}" stroke="{t['arc_border']}" stroke-width="1"/>
      <circle cx="0" cy="0" r="23" fill="none" stroke="{t['arc']}" stroke-width="0.9" stroke-dasharray="3 5" opacity="0.75">
        <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="18s" repeatCount="indefinite"/>
      </circle>
      <line x1="0" y1="0" x2="21" y2="0" stroke="{t['live']}" stroke-width="1.4" opacity="0.75">
        <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="4.2s" repeatCount="indefinite"/>
      </line>
      <path d="M-14 0 C-9 -8.5 9 -8.5 14 0 C9 8.5 -9 8.5 -14 0 Z" fill="none" stroke="{t['arc']}" stroke-width="1.6" stroke-linejoin="round"/>
      <circle cx="0" cy="0" r="4.8" fill="none" stroke="{t['live']}" stroke-width="1.4"/>
      <circle cx="0" cy="0" r="2.1" fill="{t['live']}">
        <animate attributeName="r" values="1.8;2.6;1.8" dur="2.2s" repeatCount="indefinite"/>
      </circle>
    </g>"""

    def chamber(idx: int, label: str, value: str, unit: str, sub: str, accent: str) -> str:
        cx = x0 + idx * (cw + gap)
        val_len = len(value)
        val_size = 34 if val_len <= 3 else (28 if val_len == 4 else 23)
        # Generous bold-digit width estimate so 1..5 digit numbers NEVER collide with unit text
        num_w = val_len * (val_size * 0.64) + 8
        unit_x = cx + 92 + num_w
        return f"""
      <rect x="{cx}" y="{cy_card}" width="{cw}" height="{ch}" rx="14" fill="{t['card_alt']}" stroke="{t['border_flat']}" stroke-width="1"/>
      <path d="M{cx+6} {cy_card+14} V{cy_card+6} H{cx+14} M{cx+cw-14} {cy_card+6} H{cx+cw-6} V{cy_card+14}" fill="none" stroke="{accent}" stroke-width="1.1" opacity="0.55"/>
      <text x="{cx+92}" y="{cy_card+32}" font-family="{FONT_MONO}" font-size="8.8" font-weight="600" letter-spacing="0.1em" fill="{accent}">{esc(label)}</text>
      <text x="{cx+92}" y="{cy_card+72}" font-family="{FONT_SANS}" font-size="{val_size}" font-weight="800" letter-spacing="-0.03em" fill="{t['ink']}">{esc(value)}</text>
      <text x="{unit_x:.1f}" y="{cy_card+68}" font-family="{FONT_MONO}" font-size="9.2" font-weight="600" letter-spacing="0.04em" fill="{t['ink_muted']}">{esc(unit)}</text>
      <text x="{cx+92}" y="{cy_card+93}" font-family="{FONT_MONO}" font-size="8.9" fill="{t['ink_dim']}">{esc(sub)}</text>"""

    # 14-day live contribution heatmap strip — crisp uniform rounded squares (luxury mini calendar)
    squares = []
    sq = 13
    sgap = 4.5
    strip_w = 14 * sq + 13 * sgap
    bx0 = w - 22 - strip_w
    for i, lvl in enumerate(last_14):
        lvl_c = max(0, min(4, int(lvl)))
        squares.append(
            f'<rect x="{bx0 + i * (sq + sgap):.1f}" y="179" width="{sq}" height="{sq}" rx="3.5" '
            f'fill="{lvl_palette[lvl_c]}" stroke="{t["border_flat"] if lvl_c == 0 else "none"}" stroke-width="0.8"/>'
        )

    record_tag = "NEW RECORD" if (cur_val > 0 and cur_val > lng_val) else ("RECORD TIED" if (cur_val > 0 and cur_val == lng_val) else "ACTIVE RUN")
    right_meta = f"{record_tag}  ·  {data['updated_at']}"
    # Dynamic dot position with guaranteed clean gap before right-aligned mono text
    dot_cx = round(838 - (len(right_meta) * 5.2 + 12), 1)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="GitHub Streaks, Longest Streak and Activity Reach">
  <defs>{common_defs(uid, t)}</defs>
  <g filter="url(#{uid}-shadow)">
    <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="18" fill="{t['card']}" stroke="url(#{uid}-rim)" stroke-width="1"/>
  </g>
  <rect x="20" y="0" width="{w-40}" height="1.5" fill="url(#{uid}-beam)"/>

  <text x="22" y="29" font-family="{FONT_MONO}" font-size="9.6" font-weight="600" letter-spacing="0.12em" fill="{t['accent_a']}">STREAKS &amp; REACH</text>
  {pulse_dot(dot_cx, 25.5, t['live'], 2.5)}
  <text x="838" y="29" text-anchor="end" font-family="{FONT_MONO}" font-size="9.2" fill="{t['ink_dim']}">{esc(right_meta)}</text>

  {chamber(0, "CURRENT STREAK", str(cur_val), "DAYS", cur_span, t['accent_a'])}
  {chamber(1, "LONGEST STREAK", str(lng_val), "DAYS", lng_span, t['accent_b'])}
  {chamber(2, "YEAR ACTIVITY", str(tot_val), "COMMITS", f"{act_val} active days / yr", t['arc'])}

  {flame_icon}
  {crown_icon}
  {eye_icon}

  <line x1="22" y1="168" x2="{w-22}" y2="168" stroke="{t['border_flat']}" stroke-width="1"/>
  <text x="22" y="189" font-family="{FONT_MONO}" font-size="8.6" fill="{t['ink_dim']}"><tspan fill="{t['accent_a']}">●</tspan>  LIVE CONTRIBUTION CALENDAR  ·  LAST 14 DAYS</text>
  <text x="{bx0 - 12:.1f}" y="189" text-anchor="end" font-family="{FONT_MONO}" font-size="8.2" fill="{t['ink_dim']}">LESS → MORE</text>
  {"".join(squares)}
</svg>
"""


def render_action_slot(
    t: dict[str, str],
    slug: str,
    label: str,
    icon_svg: str,
    *,
    width: int = 208,
    height: int = 42,
    primary: bool = False,
) -> str:
    """Architectural low-radius action slot (rx=10) aligned flush in an 860px 4-column bar."""
    uid = f"act-{slug}-{t['name']}"
    fill = t["surface"] if (primary and t["name"] == "dark") else (t["card_alt"] if primary else t["card"])
    stroke = t["accent_border"] if primary else f"url(#{uid}-rim)"
    ink = t["accent_a"] if primary else t["ink"]
    icon_col = t["accent_b"] if primary else t["ink_muted"]
    top_gleam = (
        f'<line x1="16" y1="1.2" x2="{width-16}" y2="1.2" stroke="url(#{uid}-acc)" stroke-width="1.4" opacity="0.85"/>'
        if primary
        else ""
    )
    # Center icon + text as one balanced visual unit
    text_w = est_w(label, 12.2, mono=False)
    icon_sz = 14.5
    gap = 7.5
    group_w = icon_sz + gap + text_w
    gx = (width - group_w) / 2.0
    tx = gx + icon_sz + gap + text_w / 2.0

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{esc(label)}">
  <defs>{common_defs(uid, t)}</defs>
  <rect x="0.75" y="0.75" width="{width-1.5}" height="{height-1.5}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="1"/>
  {top_gleam}
  <g transform="translate({gx:.1f}, {(height-icon_sz)/2:.1f}) scale({icon_sz/24:.4f})" fill="none" stroke="{icon_col}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{icon_svg}</g>
  <text x="{tx:.1f}" y="{height/2+4.2:.1f}" text-anchor="middle" font-family="{FONT_SANS}" font-size="12.2" font-weight="600" letter-spacing="0.015em" fill="{ink}">{esc(label)}</text>
</svg>
"""


def write_svg(filename: str, content: str) -> None:
    (ASSETS_DIR / filename).write_text(content.strip() + "\n", encoding="utf-8")


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    data = fetch_github_data()
    media = {
        "hero_dark": b64_media("hero-art-dark.jpg"),
        "hero_light": b64_media("hero-art-light.jpg"),
        "waste": b64_media("waste-sample.jpg"),
        "bugdrop": b64_media("bugdrop-shot.jpg"),
        "magizh": b64_media("magizh-shot.jpg"),
    }

    # Remove superseded v1 SVGs cleanly
    for stale in ASSETS_DIR.glob("*.svg"):
        stale.unlink()

    action_specs = [
        ("resume", "Resume", '<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>', True),
        ("linkedin", "LinkedIn", '<rect x="3" y="3" width="18" height="18" rx="4"/><path d="M8 11v5M8 8v.01M12 16v-5M16 16v-3a2 2 0 0 0-4 0"/>', False),
        ("email", "Email", '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>', False),
        ("work", "Work", '<path d="M12 5v14M7 14l5 5 5-5"/>', False),
        ("view-pdf", "View PDF", '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M8 13h8M8 17h5"/>', False),
    ]

    for name, theme in THEMES.items():
        write_svg(f"hero-{name}.svg", render_hero(theme, data, media))
        write_svg(f"bento-identity-{name}.svg", render_bento_identity(theme))
        write_svg(f"telemetry-{name}.svg", render_telemetry(theme, data))
        write_svg(f"streaks-{name}.svg", render_streaks(theme, data))
        write_svg(f"spotlight-bugdrop-{name}.svg", render_spotlight_bugdrop(theme, data, media))
        write_svg(f"spotlight-shopora-{name}.svg", render_spotlight_shopora(theme, data))
        write_svg(f"showcase-jarvis-{name}.svg", render_showcase_jarvis(theme, data))
        write_svg(f"showcase-waste-{name}.svg", render_showcase_waste(theme, data, media))
        write_svg(f"gallery-edtech-{name}.svg", render_edtech_gallery(theme, media, data))
        write_svg(f"stack-{name}.svg", render_stack(theme))
        write_svg(f"schematic-{name}.svg", render_schematic(theme))
        write_svg(f"footer-{name}.svg", render_footer(theme, data))
        for slug, label, icon_svg, primary in action_specs:
            write_svg(f"btn-{slug}-{name}.svg", render_action_slot(theme, slug, label, icon_svg, primary=primary))

    portfolio_note = f" · portfolio={PORTFOLIO_URL}" if PORTFOLIO_URL else ""
    print(
        f"[ok] Generated {24 + len(action_specs)*2} v5.4 Stark Lab SVGs "
        f"(year={data.get('year')}, repos={data['public_repos']}, stars={data['total_stars']}, "
        f"live={data['live_deployments']}, streak={data.get('streaks', {}).get('current', 0)}d{portfolio_note})"
    )


if __name__ == "__main__":
    main()
