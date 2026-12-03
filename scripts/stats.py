"""Gera assets/stats.svg e assets/langs.svg no tema Higanbana.

Usa GITHUB_TOKEN. Por padrão conta só repositórios públicos; com
STATS_INCLUDE_PRIVATE=1 (e um token com acesso) inclui os privados.
"""
import json, os, urllib.request
from html import escape

LOGIN = os.environ.get("STATS_LOGIN", "vercorsa")
TOKEN = os.environ["GITHUB_TOKEN"]
PRIVATE = os.environ.get("STATS_INCLUDE_PRIVATE") == "1"
# código gerado por templates (runner do Flutter etc.) distorce o gráfico
SKIP = {"CMake", "C", "C++", "Swift", "Objective-C", "Kotlin", "Ruby"}

RED, BG, BORDER, FG, SUB = "#d3122a", "#fbfbfc", "#e3e6ea", "#1c1c22", "#5f6873"
SANS = "'Segoe UI', Helvetica, Arial, sans-serif"
SERIF = "Georgia, 'Times New Roman', serif"
KANJI = "'Yu Mincho','MS Mincho','Noto Serif JP',serif"

QUERY = """
query($login: String!, $privacy: RepositoryPrivacy) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions restrictedContributionsCount
      totalPullRequestContributions totalIssueContributions
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: $privacy) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}"""


def gql():
    body = json.dumps({"query": QUERY, "variables": {"login": LOGIN, "privacy": None if PRIVATE else "PUBLIC"}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body, {
        "Authorization": f"bearer {TOKEN}", "Content-Type": "application/json", "User-Agent": "profile-stats"})
    data = json.load(urllib.request.urlopen(req))
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]["user"]


def card(w, h, title, kanji, inner):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="10" fill="{BG}" stroke="{BORDER}"/>
  <rect x="0.5" y="0.5" width="4" height="{h-1}" rx="2" fill="{RED}"/>
  <text x="26" y="38" font-family="{SERIF}" font-size="19" fill="{RED}">{title}</text>
  <text x="{w-24}" y="38" text-anchor="end" font-family="{KANJI}" font-size="16" fill="{SUB}" opacity="0.55">{kanji}</text>
{inner}
</svg>'''


def stats_svg(u):
    c = u["contributionsCollection"]
    rows = [
        ("Commits no último ano", c["totalCommitContributions"] + c["restrictedContributionsCount"]),
        ("Pull requests", c["totalPullRequestContributions"]),
        ("Issues", c["totalIssueContributions"]),
        ("Repositórios" + ("" if PRIVATE else " públicos"), u["repositories"]["totalCount"]),
        ("Estrelas recebidas", sum(r["stargazerCount"] for r in u["repositories"]["nodes"])),
    ]
    inner = "".join(
        f'  <text x="26" y="{72+i*22}" font-family="{SANS}" font-size="13.5" fill="{SUB}">{escape(k)}</text>\n'
        f'  <text x="394" y="{72+i*22}" text-anchor="end" font-family="{SANS}" font-size="14" font-weight="600" fill="{FG}">{v}</text>\n'
        for i, (k, v) in enumerate(rows))
    return card(420, 180, "Estatísticas", "咲", inner)


def langs_svg(u):
    totals, colors = {}, {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            n = e["node"]["name"]
            if n in SKIP:
                continue
            totals[n] = totals.get(n, 0) + e["size"]
            colors[n] = e["node"]["color"] or "#8b949e"
    top = sorted(totals.items(), key=lambda kv: -kv[1])[:6]
    total = sum(v for _, v in top) or 1
    x, bar, legend = 26.0, [], []
    for i, (n, v) in enumerate(top):
        w = 368 * v / total
        bar.append(f'<rect x="{x:.1f}" y="58" width="{w:.1f}" height="10" fill="{colors[n]}"/>')
        x += w
        cx, cy = 26 + (i % 2) * 190, 96 + (i // 2) * 24
        legend.append(
            f'  <circle cx="{cx+5}" cy="{cy-4}" r="5" fill="{colors[n]}"/>\n'
            f'  <text x="{cx+16}" y="{cy}" font-family="{SANS}" font-size="13" fill="{FG}">{escape(n)}'
            f' <tspan fill="{SUB}">{100*v/total:.1f}%</tspan></text>\n')
    inner = (f'  <clipPath id="bar"><rect x="26" y="58" width="368" height="10" rx="5"/></clipPath>\n'
             f'  <g clip-path="url(#bar)">{"".join(bar)}</g>\n' + "".join(legend))
    return card(420, 180, "Linguagens", "紅", inner)


if __name__ == "__main__":
    u = gql()
    out = os.path.join(os.path.dirname(__file__), "..", "assets")
    for name, svg in (("stats.svg", stats_svg(u)), ("langs.svg", langs_svg(u))):
        with open(os.path.join(out, name), "w", encoding="utf-8") as fh:
            fh.write(svg)
    print("cards atualizados")
