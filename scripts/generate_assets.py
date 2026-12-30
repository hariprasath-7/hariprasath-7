#!/usr/bin/env python3
"""Generate dual-theme (light & dark) editorial Bento SVGs for hariprasath-7's GitHub profile README.

Zero third-party dependencies — pure Python standard library.
Uses GitHub's public REST API (with optional GITHUB_TOKEN for higher rate limits).
Falls back to scripts/data_snapshot.json if the network is unavailable.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

USERNAME = "hariprasath-7"
REPO_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = REPO_ROOT / "assets"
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
    "light": {
        "name": "light",
        "bg": "#FFFFFF",
        "surface": "#F8FAFC",
        "surface_alt": "#F1F5F9",
        "border": "#E2E8F0",
        "border_strong": "#CBD5E1",
        "ink": "#0F172A",
        "ink_secondary": "#334155",
        "ink_muted": "#64748B",
        "ink_subtle": "#94A3B8",
        "accent": "#4F46E5",
        "accent_end": "#7C3AED",
        "accent_soft": "#EEF2FF",
        "accent_border": "#C7D2FE",
        "accent_ink": "#4338CA",
        "live": "#059669",
        "live_dot": "#10B981",
        "live_soft": "#ECFDF5",
        "live_border": "#A7F3D0",
        "dot_pattern": "#CBD5E1",
        "node_bg": "#FFFFFF",
        "star": "#D97706",
    },
    "dark": {
        "name": "dark",
        "bg": "#0B1120",
        "surface": "#111827",
        "surface_alt": "#162033",
        "border": "#1E293B",
        "border_strong": "#334155",
        "ink": "#F8FAFC",
        "ink_secondary": "#CBD5E1",
        "ink_muted": "#94A3B8",
        "ink_subtle": "#64748B",
        "accent": "#818CF8",
        "accent_end": "#A78BFA",
        "accent_soft": "#1E1B4B",
        "accent_border": "#3730A3",
        "accent_ink": "#C7D2FE",
        "live": "#34D399",
        "live_dot": "#10B981",
        "live_soft": "#064E3B",
        "live_border": "#065F46",
        "dot_pattern": "#1E293B",
        "node_bg": "#0F172A",
        "star": "#FBBF24",
    },
}

LANG_COLORS: dict[str, str] = {
    "Python": "#4F46E5",
    "TypeScript": "#2563EB",
    "JavaScript": "#D97706",
    "Jupyter Notebook": "#EA580C",
    "HTML": "#E11D48",
    "CSS": "#7C3AED",
    "Dockerfile": "#0891B2",
    "Shell": "#059669",
}


def esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def estimate_width(text: str, font_size: float = 11.0, mono: bool = False) -> float:
    """Conservative text width estimator so pills/badges never clip across OS fonts."""
    if mono:
        return len(text) * font_size * 0.64
    total = 0.0
    for ch in text:
        if ch in "ilIjtfr.,:;!'|()[] ":
            total += font_size * 0.36
        elif ch in "mwMW@%#&":
            total += font_size * 0.84
        elif ch.isupper():
            total += font_size * 0.68
        else:
            total += font_size * 0.56
    return total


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
    """Fetch public profile, repositories, and recent push count via GitHub REST API."""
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

        # Language counts across original repos (excluding profile README repo)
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
            other_count = sum(v for _, v in sorted_langs[5:])
            if other_count > 0:
                top_langs.append({"name": "Other", "count": other_count})

        # Recent active original repos (deduplicated, excluding profile repo)
        recent_repos = []
        for r in sorted(
            [x for x in non_fork if x.get("name") != USERNAME],
            key=lambda x: x.get("pushed_at") or "",
            reverse=True,
        ):
            pushed = (r.get("pushed_at") or "")[:10]
            recent_repos.append(
                {
                    "name": r.get("name", ""),
                    "language": r.get("language") or "Code",
                    "pushed_at": pushed,
                    "live": bool(
                        (r.get("homepage") or "").strip().startswith(("http://", "https://"))
                    ),
                    "stars": int(r.get("stargazers_count", 0)),
                }
            )
            if len(recent_repos) >= 4:
                break

        # Star map for featured repos
        star_map = {
            r.get("name", ""): int(r.get("stargazers_count", 0)) for r in non_fork
        }

        # Public push commits & active days from recent events window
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

        # Joined year
        joined_year = (user.get("created_at") or "2024")[:4]

        data = {
            "updated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
            "public_repos": int(user.get("public_repos", len(repos))),
            "owned_repos": len(non_fork),
            "followers": int(user.get("followers", 0)),
            "total_stars": total_stars,
            "total_forks": total_forks,
            "live_deployments": live_count,
            "joined_year": joined_year,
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
        }
        SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
        SNAPSHOT_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        return data
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        print(f"[warn] GitHub API fetch failed ({exc}); using snapshot fallback.")
        if SNAPSHOT_PATH.exists():
            return json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
        raise


def fmt_short_date(iso_date: str) -> str:
    if not iso_date:
        return "—"
    try:
        parsed = dt.date.fromisoformat(iso_date[:10])
        return parsed.strftime("%b %d")
    except ValueError:
        return iso_date[:10]


def pill(
    x: float,
    y: float,
    label: str,
    t: dict[str, str],
    *,
    height: float = 23,
    font_size: float = 10.5,
    pad_x: float = 9,
    mono: bool = False,
    variant: str = "neutral",
) -> tuple[str, float]:
    """Render a crisp rounded pill and return (svg_markup, pill_width)."""
    w = round(estimate_width(label, font_size=font_size, mono=mono) + pad_x * 2, 1)
    if variant == "accent":
        fill, stroke, ink = t["accent_soft"], t["accent_border"], t["accent_ink"]
    elif variant == "live":
        fill, stroke, ink = t["live_soft"], t["live_border"], t["live"]
    else:
        fill, stroke, ink = t["surface_alt"], t["border"], t["ink_secondary"]
    ff = FONT_MONO if mono else FONT_SANS
    ty = round(y + height / 2 + font_size * 0.35, 1)
    svg = (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{height:.1f}" '
        f'rx="{height/2:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1"/>'
        f'<text x="{x + w/2:.1f}" y="{ty:.1f}" text-anchor="middle" '
        f'font-family="{ff}" font-size="{font_size}" font-weight="500" '
        f'fill="{ink}">{esc(label)}</text>'
    )
    return svg, w


def render_hero(t: dict[str, str], data: dict[str, Any]) -> str:
    w, h = 840, 276
    uid = f"hero-{t['name']}"
    # Minimal right-side AI / Full-Stack architecture graph motif
    graph = f"""
    <g transform="translate(566, 40)">
      <rect x="0" y="0" width="238" height="196" rx="14" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1"/>
      <text x="16" y="24" font-family="{FONT_MONO}" font-size="9.5" font-weight="600" letter-spacing="0.08em" fill="{t['ink_subtle']}">SYSTEM ARCHITECTURE</text>
      <circle cx="218" cy="20" r="3" fill="{t['live_dot']}"/>

      <!-- Edges -->
      <path d="M58 76 C92 76, 86 106, 119 106" fill="none" stroke="{t['accent_border']}" stroke-width="1.5"/>
      <path d="M58 136 C92 136, 86 106, 119 106" fill="none" stroke="{t['accent_border']}" stroke-width="1.5"/>
      <path d="M119 106 C152 106, 146 76, 180 76" fill="none" stroke="url(#{uid}-grad)" stroke-width="1.6"/>
      <path d="M119 106 C152 106, 146 136, 180 136" fill="none" stroke="url(#{uid}-grad)" stroke-width="1.6"/>
      <path d="M180 76 L180 136" fill="none" stroke="{t['border_strong']}" stroke-width="1.2" stroke-dasharray="3 3"/>

      <!-- Left nodes: Client / Triggers -->
      <rect x="16" y="58" width="60" height="36" rx="8" fill="{t['node_bg']}" stroke="{t['border_strong']}" stroke-width="1"/>
      <text x="46" y="75" text-anchor="middle" font-family="{FONT_SANS}" font-size="9.5" font-weight="600" fill="{t['ink']}">React</text>
      <text x="46" y="87" text-anchor="middle" font-family="{FONT_MONO}" font-size="8" fill="{t['ink_muted']}">TS / Next</text>

      <rect x="16" y="118" width="60" height="36" rx="8" fill="{t['node_bg']}" stroke="{t['border_strong']}" stroke-width="1"/>
      <text x="46" y="135" text-anchor="middle" font-family="{FONT_SANS}" font-size="9.5" font-weight="600" fill="{t['ink']}">APIs</text>
      <text x="46" y="147" text-anchor="middle" font-family="{FONT_MONO}" font-size="8" fill="{t['ink_muted']}">FastAPI</text>

      <!-- Center hub: Agent Core -->
      <rect x="92" y="84" width="54" height="44" rx="10" fill="{t['accent_soft']}" stroke="{t['accent']}" stroke-width="1.5"/>
      <text x="119" y="103" text-anchor="middle" font-family="{FONT_SANS}" font-size="9.5" font-weight="700" fill="{t['accent_ink']}">Agent</text>
      <text x="119" y="116" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.5" fill="{t['accent']}">LangGraph</text>

      <!-- Right nodes: Vector DB / LLM -->
      <rect x="162" y="58" width="60" height="36" rx="8" fill="{t['node_bg']}" stroke="{t['border_strong']}" stroke-width="1"/>
      <text x="192" y="75" text-anchor="middle" font-family="{FONT_SANS}" font-size="9.5" font-weight="600" fill="{t['ink']}">RAG</text>
      <text x="192" y="87" text-anchor="middle" font-family="{FONT_MONO}" font-size="8" fill="{t['ink_muted']}">pgvector</text>

      <rect x="162" y="118" width="60" height="36" rx="8" fill="{t['node_bg']}" stroke="{t['border_strong']}" stroke-width="1"/>
      <text x="192" y="135" text-anchor="middle" font-family="{FONT_SANS}" font-size="9.5" font-weight="600" fill="{t['ink']}">Cache</text>
      <text x="192" y="147" text-anchor="middle" font-family="{FONT_MONO}" font-size="8" fill="{t['ink_muted']}">Redis</text>

      <!-- Footer chip inside motif -->
      <rect x="16" y="166" width="206" height="18" rx="5" fill="{t['surface_alt']}"/>
      <text x="119" y="178" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.2" fill="{t['ink_muted']}">Docker · PostgreSQL · Vercel · Render</text>
    </g>
    """

    status_label = "OPEN TO FULL-TIME  ·  REMOTE & INDIA"
    status_w = round(estimate_width(status_label, font_size=9.5, mono=True) + 32, 1)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Hari Prasath S — AI and Full-Stack Engineer">
  <defs>
    <linearGradient id="{uid}-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['accent']}"/>
      <stop offset="100%" stop-color="{t['accent_end']}"/>
    </linearGradient>
    <pattern id="{uid}-dots" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r="1" fill="{t['dot_pattern']}" opacity="0.55"/>
    </pattern>
    <clipPath id="{uid}-clip">
      <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="16"/>
    </clipPath>
  </defs>

  <g clip-path="url(#{uid}-clip)">
    <rect x="0" y="0" width="{w}" height="{h}" fill="{t['bg']}"/>
    <rect x="0" y="0" width="{w}" height="{h}" fill="url(#{uid}-dots)"/>
    <rect x="0" y="0" width="{w}" height="4" fill="url(#{uid}-grad)"/>

    <!-- Subtle radial glow behind graph -->
    <circle cx="690" cy="140" r="150" fill="{t['accent']}" opacity="0.06"/>

    <!-- Status pill -->
    <rect x="36" y="38" width="{status_w}" height="24" rx="12" fill="{t['live_soft']}" stroke="{t['live_border']}" stroke-width="1"/>
    <circle cx="49" cy="50" r="3.5" fill="{t['live_dot']}"/>
    <text x="59" y="53.5" font-family="{FONT_MONO}" font-size="9.5" font-weight="600" letter-spacing="0.04em" fill="{t['live']}">{esc(status_label)}</text>

    <!-- Name & Role -->
    <text x="36" y="108" font-family="{FONT_SANS}" font-size="38" font-weight="800" letter-spacing="-0.03em" fill="{t['ink']}">Hari Prasath S</text>
    <text x="36" y="138" font-family="{FONT_SANS}" font-size="18.5" font-weight="600" letter-spacing="-0.01em" fill="url(#{uid}-grad)">AI &amp; Full-Stack Engineer</text>

    <!-- Concise value proposition -->
    <text x="36" y="169" font-family="{FONT_SANS}" font-size="13.5" fill="{t['ink_secondary']}">I architect production LLM systems, agentic RAG pipelines, and</text>
    <text x="36" y="189" font-family="{FONT_SANS}" font-size="13.5" fill="{t['ink_secondary']}">FastAPI microservices paired with crisp TypeScript &amp; React apps.</text>

    <!-- Metadata row -->
    <line x1="36" y1="212" x2="532" y2="212" stroke="{t['border']}" stroke-width="1"/>
    <text x="36" y="236" font-family="{FONT_SANS}" font-size="11.5" font-weight="500" fill="{t['ink_muted']}">Coimbatore, India</text>
    <circle cx="144" cy="232" r="2" fill="{t['ink_subtle']}"/>
    <text x="157" y="236" font-family="{FONT_SANS}" font-size="11.5" font-weight="500" fill="{t['ink_muted']}">Intern @ Magizh Technologies</text>
    <circle cx="337" cy="232" r="2" fill="{t['ink_subtle']}"/>
    <text x="350" y="236" font-family="{FONT_SANS}" font-size="11.5" font-weight="500" fill="{t['ink_muted']}">B.S. Data Science · IIT Madras</text>

    {graph}
  </g>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="16" fill="none" stroke="{t['border']}" stroke-width="1"/>
</svg>
"""


def render_pillars(t: dict[str, str]) -> str:
    w, h = 840, 152
    card_w = 270
    gap = 15
    pillars = [
        {
            "num": "01",
            "title": "Applied AI & Agents",
            "line1": "LangGraph workflows, hybrid RAG,",
            "line2": "pgvector retrieval, tool-calling,",
            "line3": "and local-first Ollama runtimes.",
            "icon": (
                '<circle cx="12" cy="6" r="2.2"/><circle cx="6" cy="18" r="2.2"/>'
                '<circle cx="18" cy="18" r="2.2"/>'
                '<path d="M10.9 8L7.1 16M13.1 8l3.8 8M8.2 18h7.6"/>'
            ),
        },
        {
            "num": "02",
            "title": "End-to-End Shipping",
            "line1": "React, Next.js & TypeScript UIs",
            "line2": "wired cleanly to FastAPI, Redis,",
            "line3": "and deployed on Vercel & Render.",
            "icon": (
                '<path d="M4 17l6-6-6-6M12 19h8"/>'
            ),
        },
        {
            "num": "03",
            "title": "Backend & Foundations",
            "line1": "Dockerized microservices, RBAC,",
            "line2": "Argon2/JWT auth, pytest suites,",
            "line3": "and clean LLD / DSA discipline.",
            "icon": (
                '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9L12 3z"/>'
                '<path d="M12 12l8-4.5M12 12v9M12 12L4 7.5"/>'
            ),
        },
    ]

    cards_svg = []
    for i, p in enumerate(pillars):
        cx = i * (card_w + gap)
        cards_svg.append(
            f"""
    <g transform="translate({cx}, 0)">
      <rect x="0.5" y="0.5" width="{card_w-1}" height="{h-1}" rx="14" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
      <rect x="20" y="20" width="32" height="32" rx="8" fill="{t['accent_soft']}" stroke="{t['accent_border']}" stroke-width="1"/>
      <g transform="translate(26, 26) scale(0.833)" fill="none" stroke="{t['accent']}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{p['icon']}</g>
      <text x="{card_w-20}" y="40" text-anchor="end" font-family="{FONT_MONO}" font-size="11" font-weight="600" fill="{t['ink_subtle']}">{esc(p['num'])}</text>
      <text x="20" y="76" font-family="{FONT_SANS}" font-size="14.5" font-weight="700" letter-spacing="-0.01em" fill="{t['ink']}">{esc(p['title'])}</text>
      <text x="20" y="99" font-family="{FONT_SANS}" font-size="11.8" fill="{t['ink_muted']}">{esc(p['line1'])}</text>
      <text x="20" y="116" font-family="{FONT_SANS}" font-size="11.8" fill="{t['ink_muted']}">{esc(p['line2'])}</text>
      <text x="20" y="133" font-family="{FONT_SANS}" font-size="11.8" fill="{t['ink_muted']}">{esc(p['line3'])}</text>
    </g>"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Engineering pillars: Applied AI, End-to-End Shipping, Backend and Foundations">
  {"".join(cards_svg)}
</svg>
"""


def render_experience(t: dict[str, str]) -> str:
    w, h = 840, 264
    left_w = 486
    gap = 16
    right_x = left_w + gap
    right_w = w - right_x
    uid = f"exp-{t['name']}"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Experience and Education">
  <defs>
    <linearGradient id="{uid}-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['accent']}"/>
      <stop offset="100%" stop-color="{t['accent_end']}"/>
    </linearGradient>
  </defs>

  <!-- Left Card: Experience -->
  <rect x="0.5" y="0.5" width="{left_w-1}" height="{h-1}" rx="14" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="24" y="31" font-family="{FONT_MONO}" font-size="10" font-weight="600" letter-spacing="0.09em" fill="{t['accent']}">EXPERIENCE</text>
  <rect x="{left_w-128}" y="17" width="104" height="21" rx="10.5" fill="{t['live_soft']}" stroke="{t['live_border']}" stroke-width="1"/>
  <circle cx="{left_w-116}" cy="27.5" r="2.8" fill="{t['live_dot']}"/>
  <text x="{left_w-70}" y="31" text-anchor="middle" font-family="{FONT_MONO}" font-size="9" font-weight="600" fill="{t['live']}">CURRENT ROLE</text>

  <text x="24" y="64" font-family="{FONT_SANS}" font-size="17" font-weight="700" letter-spacing="-0.01em" fill="{t['ink']}">Magizh Technologies</text>
  <text x="24" y="84" font-family="{FONT_SANS}" font-size="12.5" font-weight="600" fill="{t['ink_secondary']}">AI &amp; Python Backend Developer Intern</text>
  <text x="24" y="102" font-family="{FONT_MONO}" font-size="10.5" fill="{t['ink_muted']}">Dec 2025 – Present  ·  Coimbatore, Tamil Nadu</text>

  <line x1="24" y1="117" x2="{left_w-24}" y2="117" stroke="{t['border']}" stroke-width="1"/>

  <!-- Bullet 1 -->
  <circle cx="30" cy="138" r="2.5" fill="{t['accent']}"/>
  <text x="42" y="142" font-family="{FONT_SANS}" font-size="11.8" fill="{t['ink_secondary']}">Built a tool-calling AI chatbot in <tspan font-weight="600" fill="{t['ink']}">fitness-coach</tspan> analyzing meal</text>
  <text x="42" y="158" font-family="{FONT_SANS}" font-size="11.8" fill="{t['ink_secondary']}">&amp; workout photos/videos to log activities and personalize plans.</text>

  <!-- Bullet 2 -->
  <circle cx="30" cy="180" r="2.5" fill="{t['accent']}"/>
  <text x="42" y="184" font-family="{FONT_SANS}" font-size="11.8" fill="{t['ink_secondary']}">Shipped full-stack features &amp; fixed <tspan font-weight="600" fill="{t['ink']}">5+ integration bugs</tspan> across</text>
  <text x="42" y="200" font-family="{FONT_SANS}" font-size="11.8" fill="{t['ink_secondary']}">Xamprepp: study modals, LaTeX auto-fix, speech-synthesis hooks.</text>

  <!-- Bullet 3 -->
  <circle cx="30" cy="222" r="2.5" fill="{t['accent']}"/>
  <text x="42" y="226" font-family="{FONT_SANS}" font-size="11.8" fill="{t['ink_secondary']}">Developed &amp; containerized <tspan font-weight="600" fill="{t['ink']}">FastAPI microservices</tspan> with Docker</text>
  <text x="42" y="242" font-family="{FONT_SANS}" font-size="11.8" fill="{t['ink_secondary']}">for scalable REST API delivery and clean Git/PR workflows.</text>

  <!-- Right Card: Education -->
  <g transform="translate({right_x}, 0)">
    <rect x="0.5" y="0.5" width="{right_w-1}" height="{h-1}" rx="14" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
    <text x="22" y="31" font-family="{FONT_MONO}" font-size="10" font-weight="600" letter-spacing="0.09em" fill="{t['accent']}">EDUCATION</text>

    <!-- IIT Madras -->
    <rect x="22" y="50" width="{right_w-44}" height="88" rx="10" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1"/>
    <rect x="22" y="50" width="3.5" height="88" rx="1.75" fill="url(#{uid}-grad)"/>
    <text x="38" y="75" font-family="{FONT_SANS}" font-size="13.5" font-weight="700" fill="{t['ink']}">IIT Madras</text>
    <text x="38" y="94" font-family="{FONT_SANS}" font-size="11.5" font-weight="500" fill="{t['ink_secondary']}">B.S. in Data Science &amp; Applications</text>
    <rect x="38" y="106" width="76" height="20" rx="10" fill="{t['accent_soft']}" stroke="{t['accent_border']}" stroke-width="1"/>
    <text x="76" y="119.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" font-weight="600" fill="{t['accent_ink']}">PURSUING</text>

    <!-- CMS College -->
    <rect x="22" y="152" width="{right_w-44}" height="88" rx="10" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1"/>
    <text x="38" y="177" font-family="{FONT_SANS}" font-size="13" font-weight="700" fill="{t['ink']}">CMS College of Science &amp; Commerce</text>
    <text x="38" y="196" font-family="{FONT_SANS}" font-size="11.5" font-weight="500" fill="{t['ink_secondary']}">B.Sc. in Information Technology</text>
    <text x="38" y="218" font-family="{FONT_MONO}" font-size="10.2" fill="{t['ink_muted']}">2023 – 2026  ·  Coimbatore</text>
  </g>
</svg>
"""


def render_stats(t: dict[str, str], data: dict[str, Any]) -> str:
    w, h = 840, 268
    uid = f"stats-{t['name']}"
    kpis = [
        ("PUBLIC REPOS", str(data.get("public_repos", 0)), f"{data.get('owned_repos', 0)} original builds"),
        ("STARS EARNED", str(data.get("total_stars", 0)), f"across open repos"),
        ("LIVE DEPLOYMENTS", str(data.get("live_deployments", 0)), "shipped on Vercel / web"),
        (
            "RECENT PUSHES",
            str(data.get("recent_pushes", 0)),
            f"{data.get('recent_active_days', 0)} active days (latest)",
        ),
    ]

    kpi_w = 192
    kpi_gap = 12
    kpi_svgs = []
    for i, (label, val, sub) in enumerate(kpis):
        kx = 18 + i * (kpi_w + kpi_gap)
        kpi_svgs.append(
            f"""
    <rect x="{kx}" y="48" width="{kpi_w}" height="74" rx="10" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1"/>
    <text x="{kx+16}" y="69" font-family="{FONT_MONO}" font-size="9.2" font-weight="600" letter-spacing="0.06em" fill="{t['ink_subtle']}">{esc(label)}</text>
    <text x="{kx+16}" y="96" font-family="{FONT_SANS}" font-size="25" font-weight="800" letter-spacing="-0.02em" fill="{t['ink']}">{esc(val)}</text>
    <text x="{kx+16}" y="112" font-family="{FONT_SANS}" font-size="10.2" fill="{t['ink_muted']}">{esc(sub)}</text>"""
        )

    # Language bar
    langs = data.get("languages") or []
    total_lang = sum(int(x.get("count", 0)) for x in langs) or 1
    bar_x, bar_y, bar_w, bar_h = 34, 166, 366, 12
    seg_svgs = []
    cur_x = bar_x
    for idx, item in enumerate(langs):
        cnt = int(item.get("count", 0))
        seg_w = (cnt / total_lang) * bar_w
        if idx == len(langs) - 1:
            seg_w = bar_x + bar_w - cur_x
        color = LANG_COLORS.get(item.get("name", ""), t["ink_subtle"])
        seg_svgs.append(
            f'<rect x="{cur_x:.2f}" y="{bar_y}" width="{max(seg_w, 1):.2f}" height="{bar_h}" fill="{color}"/>'
        )
        cur_x += seg_w

    legend_svgs = []
    for idx, item in enumerate(langs[:6]):
        col = idx % 2
        row = idx // 2
        lx = 34 + col * 188
        ly = 199 + row * 20
        color = LANG_COLORS.get(item.get("name", ""), t["ink_subtle"])
        pct = round((int(item.get("count", 0)) / total_lang) * 100)
        legend_svgs.append(
            f'<circle cx="{lx+4}" cy="{ly-3.5}" r="3.8" fill="{color}"/>'
            f'<text x="{lx+14}" y="{ly}" font-family="{FONT_SANS}" font-size="11" font-weight="500" fill="{t["ink_secondary"]}">{esc(item["name"])}</text>'
            f'<text x="{lx+174}" y="{ly}" text-anchor="end" font-family="{FONT_MONO}" font-size="10.2" fill="{t["ink_muted"]}">{pct}% ({item["count"]})</text>'
        )

    # Recent active repos list
    recent = data.get("recent_repos") or []
    recent_svgs = []
    for idx, r in enumerate(recent[:4]):
        ry = 176 + idx * 21
        color = LANG_COLORS.get(r.get("language", ""), t["ink_subtle"])
        live_tag = (
            f'<circle cx="716" cy="{ry-3.5}" r="2.8" fill="{t["live_dot"]}"/>'
            f'<text x="723" y="{ry}" font-family="{FONT_MONO}" font-size="9" font-weight="600" fill="{t["live"]}">LIVE</text>'
            if r.get("live")
            else ""
        )
        rname = r.get("name", "")
        if len(rname) > 22:
            rname = rname[:20] + "…"
        recent_svgs.append(
            f'<circle cx="446" cy="{ry-3.5}" r="3.5" fill="{color}"/>'
            f'<text x="456" y="{ry}" font-family="{FONT_MONO}" font-size="10.8" font-weight="500" fill="{t["ink"]}">{esc(rname)}</text>'
            f'{live_tag}'
            f'<text x="806" y="{ry}" text-anchor="end" font-family="{FONT_MONO}" font-size="10" fill="{t["ink_muted"]}">{esc(fmt_short_date(r.get("pushed_at", "")))}</text>'
        )

    updated = data.get("updated_at", "")
    sync_label = f"synced {updated}"
    sync_dot_x = round(820 - estimate_width(sync_label, font_size=9.5, mono=True) - 8, 1)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Live GitHub Engineering Snapshot">
  <defs>
    <clipPath id="{uid}-bar">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="6"/>
    </clipPath>
  </defs>

  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="14" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="20" y="30" font-family="{FONT_MONO}" font-size="10" font-weight="600" letter-spacing="0.09em" fill="{t['accent']}">LIVE ENGINEERING SNAPSHOT</text>
  <circle cx="{sync_dot_x}" cy="26.5" r="2.8" fill="{t['live_dot']}"/>
  <text x="820" y="30" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" fill="{t['ink_muted']}">{esc(sync_label)}</text>

  {"".join(kpi_svgs)}

  <!-- Bottom left: Languages -->
  <rect x="18" y="134" width="398" height="118" rx="10" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="34" y="155" font-family="{FONT_MONO}" font-size="9.2" font-weight="600" letter-spacing="0.07em" fill="{t['ink_subtle']}">PRIMARY LANGUAGES (BY REPO COUNT)</text>
  <g clip-path="url(#{uid}-bar)">
    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" fill="{t['surface_alt']}"/>
    {"".join(seg_svgs)}
  </g>
  {"".join(legend_svgs)}

  <!-- Bottom right: Recently Active -->
  <rect x="428" y="134" width="394" height="118" rx="10" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="444" y="155" font-family="{FONT_MONO}" font-size="9.2" font-weight="600" letter-spacing="0.07em" fill="{t['ink_subtle']}">RECENTLY ACTIVE REPOSITORIES</text>
  {"".join(recent_svgs)}
</svg>
"""


def render_project_card(
    t: dict[str, str],
    *,
    slug: str,
    title: str,
    badge: str,
    badge_variant: str,
    subtitle: str,
    desc_lines: list[str],
    tags: list[str],
    meta: str,
    stars: int = 0,
    icon_svg: str,
) -> str:
    w, h = 412, 224
    uid = f"proj-{slug}-{t['name']}"

    # Badge on top right
    badge_w = round(estimate_width(badge, font_size=9.2, mono=True) + 18, 1)
    if badge_variant == "live":
        bf, bs, bi = t["live_soft"], t["live_border"], t["live"]
    elif badge_variant == "accent":
        bf, bs, bi = t["accent_soft"], t["accent_border"], t["accent_ink"]
    else:
        bf, bs, bi = t["surface_alt"], t["border"], t["ink_secondary"]

    # Tags row
    tx = 22.0
    tag_svgs = []
    for tag in tags:
        psvg, pw = pill(tx, 148, tag, t, height=22, font_size=9.8, pad_x=8.5, mono=True)
        if tx + pw > w - 20:
            break
        tag_svgs.append(psvg)
        tx += pw + 6

    desc_svgs = []
    for i, line in enumerate(desc_lines[:3]):
        desc_svgs.append(
            f'<text x="22" y="{98 + i*16.5}" font-family="{FONT_SANS}" font-size="11.6" fill="{t["ink_secondary"]}">{esc(line)}</text>'
        )

    star_svg = ""
    if stars > 0:
        star_svg = (
            f'<path d="M{w-124} 197.5l1.6 3.3 3.6.5-2.6 2.5.6 3.6-3.2-1.7-3.2 1.7.6-3.6-2.6-2.5 3.6-.5z" '
            f'fill="{t["star"]}"/>'
            f'<text x="{w-112}" y="206" font-family="{FONT_MONO}" font-size="10.2" font-weight="600" fill="{t["ink_secondary"]}">{stars}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)} project card">
  <defs>
    <linearGradient id="{uid}-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['accent']}"/>
      <stop offset="100%" stop-color="{t['accent_end']}"/>
    </linearGradient>
    <clipPath id="{uid}-clip">
      <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="14"/>
    </clipPath>
  </defs>

  <g clip-path="url(#{uid}-clip)">
    <rect x="0" y="0" width="{w}" height="{h}" fill="{t['bg']}"/>
    <rect x="0" y="0" width="{w}" height="3" fill="url(#{uid}-grad)"/>

    <!-- Icon -->
    <rect x="22" y="20" width="36" height="36" rx="9" fill="{t['accent_soft']}" stroke="{t['accent_border']}" stroke-width="1"/>
    <g transform="translate(30, 28) scale(0.833)" fill="none" stroke="{t['accent']}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{icon_svg}</g>

    <!-- Title & Subtitle -->
    <text x="68" y="36" font-family="{FONT_SANS}" font-size="16" font-weight="700" letter-spacing="-0.015em" fill="{t['ink']}">{esc(title)}</text>
    <text x="68" y="52" font-family="{FONT_MONO}" font-size="10" fill="{t['ink_muted']}">{esc(subtitle)}</text>

    <!-- Badge -->
    <rect x="{w - 22 - badge_w}" y="22" width="{badge_w}" height="21" rx="10.5" fill="{bf}" stroke="{bs}" stroke-width="1"/>
    <text x="{w - 22 - badge_w/2}" y="35.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.2" font-weight="600" fill="{bi}">{esc(badge)}</text>

    <!-- Description -->
    {"".join(desc_svgs)}

    <!-- Tags -->
    {"".join(tag_svgs)}

    <!-- Footer -->
    <line x1="22" y1="184" x2="{w-22}" y2="184" stroke="{t['border']}" stroke-width="1"/>
    <text x="22" y="206" font-family="{FONT_MONO}" font-size="10" fill="{t['ink_muted']}">{esc(meta)}</text>
    {star_svg}
    <text x="{w-22}" y="206" text-anchor="end" font-family="{FONT_SANS}" font-size="10.8" font-weight="600" fill="{t['accent']}">View repo →</text>
  </g>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="14" fill="none" stroke="{t['border']}" stroke-width="1"/>
</svg>
"""


def render_stack(t: dict[str, str]) -> str:
    w, h = 840, 232
    categories = [
        (
            "AI & LLM ENGINEERING",
            [
                "LangGraph",
                "LangChain",
                "RAG",
                "Tool Calling",
                "Google GenAI",
                "Ollama",
                "pgvector",
                "Embeddings",
                "TensorFlow",
                "OpenCV",
                "Scikit-learn",
            ],
            "accent",
        ),
        (
            "BACKEND & ARCHITECTURE",
            [
                "Python",
                "FastAPI",
                "REST APIs",
                "Microservices",
                "BackgroundTasks",
                "SQLAlchemy",
                "Tortoise-ORM",
                "Flask",
                "Argon2 / JWT",
            ],
            "neutral",
        ),
        (
            "FRONTEND & PRODUCT",
            [
                "TypeScript",
                "JavaScript",
                "React",
                "Next.js",
                "Vite",
                "Tailwind CSS",
                "Shadow DOM",
                "TanStack Query",
                "npm Packages",
            ],
            "neutral",
        ),
        (
            "DATA, DEVOPS & TOOLS",
            [
                "PostgreSQL",
                "Neon",
                "MySQL",
                "Redis",
                "ChromaDB",
                "Docker",
                "Kubernetes",
                "pytest",
                "Git / GitHub",
                "Linux",
                "Vercel / Render",
            ],
            "neutral",
        ),
    ]

    box_w, box_h = 396, 86
    gap_x, gap_y = 14, 12
    boxes_svg = []
    for idx, (label, items, variant) in enumerate(categories):
        col = idx % 2
        row = idx // 2
        bx = 17 + col * (box_w + gap_x)
        by = 46 + row * (box_h + gap_y)

        # Wrap pills cleanly inside box across up to 2 lines
        px = bx + 14.0
        py = by + 30.0
        line_num = 0
        pill_svgs = []
        for item in items:
            psvg, pw = pill(
                px,
                py,
                item,
                t,
                height=21,
                font_size=9.4,
                pad_x=6.6,
                mono=False,
                variant=variant if idx == 0 else "neutral",
            )
            if px + pw > bx + box_w - 12:
                if line_num == 0:
                    line_num = 1
                    px = bx + 14.0
                    py += 27.0
                    psvg, pw = pill(
                        px,
                        py,
                        item,
                        t,
                        height=21,
                        font_size=9.4,
                        pad_x=6.6,
                        mono=False,
                        variant=variant if idx == 0 else "neutral",
                    )
                else:
                    continue
            pill_svgs.append(psvg)
            px += pw + 4.5

        boxes_svg.append(
            f"""
    <rect x="{bx}" y="{by}" width="{box_w}" height="{box_h}" rx="10" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1"/>
    <text x="{bx+14}" y="{by+20}" font-family="{FONT_MONO}" font-size="9.4" font-weight="600" letter-spacing="0.07em" fill="{t['ink_subtle']}">{esc(label)}</text>
    {"".join(pill_svgs)}"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Technical Stack">
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="14" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="20" y="30" font-family="{FONT_MONO}" font-size="10" font-weight="600" letter-spacing="0.09em" fill="{t['accent']}">TECHNICAL STACK</text>
  <text x="{w-20}" y="30" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" fill="{t['ink_muted']}">production-tested across shipped projects &amp; internship</text>
  {"".join(boxes_svg)}
</svg>
"""


def render_footer(t: dict[str, str], data: dict[str, Any]) -> str:
    w, h = 840, 118
    uid = f"footer-{t['name']}"
    updated = data.get("updated_at", "")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Connect with Hari Prasath S">
  <defs>
    <linearGradient id="{uid}-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['accent']}"/>
      <stop offset="100%" stop-color="{t['accent_end']}"/>
    </linearGradient>
    <clipPath id="{uid}-clip">
      <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="14"/>
    </clipPath>
  </defs>

  <g clip-path="url(#{uid}-clip)">
    <rect x="0" y="0" width="{w}" height="{h}" fill="{t['bg']}"/>
    <rect x="0" y="0" width="{w}" height="3" fill="url(#{uid}-grad)"/>
    <text x="32" y="47" font-family="{FONT_SANS}" font-size="18.5" font-weight="700" letter-spacing="-0.02em" fill="{t['ink']}">Let&apos;s build production AI &amp; full-stack products together.</text>
    <text x="32" y="70" font-family="{FONT_SANS}" font-size="12.5" fill="{t['ink_muted']}">Open to full-time AI / GenAI / Full-Stack Engineering roles — Remote &amp; India.</text>
    <line x1="32" y1="86" x2="{w-32}" y2="86" stroke="{t['border']}" stroke-width="1"/>
    <text x="32" y="105" font-family="{FONT_MONO}" font-size="9.6" fill="{t['ink_subtle']}">hariprasathai07@gmail.com  ·  linkedin.com/in/hariprasath-ai</text>
    <text x="{w-32}" y="105" text-anchor="end" font-family="{FONT_MONO}" font-size="9.6" fill="{t['ink_subtle']}">Auto-updated {esc(updated)} via GitHub Actions</text>
  </g>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="14" fill="none" stroke="{t['border']}" stroke-width="1"/>
</svg>
"""


def write_svg(filename: str, content: str) -> None:
    path = ASSETS_DIR / filename
    path.write_text(content.strip() + "\n", encoding="utf-8")


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    data = fetch_github_data()
    stars = data.get("repo_stars", {})

    projects = [
        {
            "slug": "bugdrop",
            "title": "BugDrop",
            "badge": "NPM + LIVE",
            "badge_variant": "live",
            "subtitle": "@bugdrop-js/react",
            "desc_lines": [
                "Shadow DOM-isolated embeddable bug widget that turns",
                "annotated screenshots, console errors & network failures",
                "straight into private GitHub Issues via bugdrop-server.",
            ],
            "tags": ["TypeScript", "Shadow DOM", "React", "GitHub API"],
            "meta": "3-repo suite · Vercel hosted",
            "stars": int(stars.get("bugdrop", 0)),
            "icon_svg": '<path d="M8 2l1.5 2M16 2l-1.5 2"/><rect x="6" y="7" width="12" height="12" rx="6"/><path d="M3 13h3M18 13h3M4.5 7.5L7 9M19.5 7.5L17 9M4.5 18.5L7 17M19.5 18.5L17 17M12 7v12"/>',
        },
        {
            "slug": "shopora",
            "title": "Shopora AI",
            "badge": "FLAGSHIP AI",
            "badge_variant": "accent",
            "subtitle": "Agentic commerce",
            "desc_lines": [
                "Production-oriented AI shopping assistant with hybrid",
                "lexical + pgvector semantic search, LangGraph tool-calling",
                "agents, Argon2/JWT auth, and full cart-to-shipment flows.",
            ],
            "tags": ["FastAPI", "LangGraph", "pgvector", "Redis", "React"],
            "meta": "Docker · pytest · Render + Vercel",
            "stars": int(stars.get("shopora-ai", 0)),
            "icon_svg": '<path d="M6 2L3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"/><path d="M3 6h18M16 10a4 4 0 0 1-8 0"/>',
        },
        {
            "slug": "jarvis",
            "title": "JARVIS + DAYMARK",
            "badge": "LOCAL-FIRST",
            "badge_variant": "accent",
            "subtitle": "Agent + tracker",
            "desc_lines": [
                "Open-source personal AI assistant with Ollama streaming,",
                "auditable tool runtime & Argon2id/CSRF auth, paired with",
                "DAYMARK — a FastAPI + PostgreSQL productivity platform.",
            ],
            "tags": ["Python", "Ollama", "FastAPI", "PostgreSQL", "TS"],
            "meta": "2 connected repos · encrypted API",
            "stars": int(stars.get("jarvis", 0)),
            "icon_svg": '<rect x="4" y="4" width="16" height="16" rx="4"/><path d="M9 9h.01M15 9h.01M9 15c1.5 1.5 4.5 1.5 6 0"/>',
        },
        {
            "slug": "waste",
            "title": "Waste-to-Resource",
            "badge": "PINNED CV",
            "badge_variant": "neutral",
            "subtitle": "Computer vision",
            "desc_lines": [
                "Deep-learning waste classification and smart reuse",
                "recommendation system powered by EfficientNet CNN,",
                "OpenCV, and Flask for circular-economy sustainability.",
            ],
            "tags": ["EfficientNet", "TensorFlow", "OpenCV", "Flask"],
            "meta": "Python · deep learning pipeline",
            "stars": int(stars.get("waste-to-resource-ml", 0)),
            "icon_svg": '<path d="M7 19H4.815a1.83 1.83 0 0 1-1.57-.881 1.785 1.785 0 0 1-.004-1.784L7.196 9.5"/><path d="M11 19h8.2a1.8 1.8 0 0 0 1.55-.89l.63-1.08a1.8 1.8 0 0 0-.02-1.82L17 9"/><path d="M9.5 4.5L11 7l2.5-1.5"/>',
        },
    ]

    for theme_name, theme in THEMES.items():
        write_svg(f"hero-{theme_name}.svg", render_hero(theme, data))
        write_svg(f"pillars-{theme_name}.svg", render_pillars(theme))
        write_svg(f"experience-{theme_name}.svg", render_experience(theme))
        write_svg(f"stats-{theme_name}.svg", render_stats(theme, data))
        write_svg(f"stack-{theme_name}.svg", render_stack(theme))
        write_svg(f"footer-{theme_name}.svg", render_footer(theme, data))
        for p in projects:
            write_svg(
                f"project-{p['slug']}-{theme_name}.svg",
                render_project_card(theme, **p),
            )

    print(
        f"[ok] Generated 20 SVGs in {ASSETS_DIR} "
        f"(repos={data['public_repos']}, owned={data['owned_repos']}, "
        f"stars={data['total_stars']}, live={data['live_deployments']})"
    )


if __name__ == "__main__":
    main()
