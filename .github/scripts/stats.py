"""Generate animated light/dark GitHub stats cards from the GraphQL API.

Writes assets/generated/stats-light.svg and stats-dark.svg.
Languages that only come from framework boilerplate (Flutter's C++/CMake runners and so on) are skipped.
"""
import collections, json, os, urllib.request

USER = os.environ["GH_USER"]
OUT = "assets/generated"
SKIP_LANGS = {"HTML", "C++", "CMake", "C", "Objective-C", "Swift", "Ruby", "Batchfile", "Shell", "PowerShell",
              "Dockerfile", "Makefile", "Procfile", "Mako", "Jinja", "Kotlin", "Cython"}
QUERY = """query($login:String!){user(login:$login){createdAt
  contributionsCollection{contributionCalendar{totalContributions}}
  repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount
    nodes{name stargazerCount languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}}}"""

req = urllib.request.Request("https://api.github.com/graphql",
    data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
    headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"})
user = json.load(urllib.request.urlopen(req))["data"]["user"]

sizes, colors = collections.Counter(), {}
for repo in user["repositories"]["nodes"]:
    if repo["name"] == USER:
        continue
    for e in repo["languages"]["edges"]:
        name = e["node"]["name"]
        if name in SKIP_LANGS:
            continue
        sizes[name] += e["size"]
        colors[name] = e["node"]["color"] or "#8b949e"
total = sum(sizes.values()) or 1
langs = [(n, s / total * 100, colors[n]) for n, s in sizes.most_common(6)]

contribs = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]
repos = user["repositories"]["totalCount"]
since = user["createdAt"][:4]

SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace"
THEMES = {
    "dark": dict(bg="#0d1117", card="#161b22", border="#30363d", fg="#f0f6fc", mute="#9198a1", track="#21262d", a1="#8b7cf6"),
    "light": dict(bg="#ffffff", card="#f6f8fa", border="#d1d9e0", fg="#1f2328", mute="#59636e", track="#eaeef2", a1="#6d5ce8"),
}


def card(t):
    kpis = [(f"{contribs:,}", "contributions", "in the last year"), (str(repos), "public", "repositories"),
            (since, "joined", "GitHub")]
    k = []
    for i, (n, l1, l2) in enumerate(kpis):
        y = 28 + i * 84
        k.append(f'''<g class="up" style="animation-delay:{0.1 + i*0.12:.2f}s">
  <rect x="24" y="{y}" width="300" height="72" rx="12" fill="{t['card']}" stroke="{t['border']}"/>
  <text x="44" y="{y+46}" class="kpi">{n}</text>
  <text x="{44 + len(n)*19 + 14}" y="{y+33}" class="lab">{l1}</text>
  <text x="{44 + len(n)*19 + 14}" y="{y+51}" class="lab">{l2}</text>
</g>''')
    bars, bx, bw = [], 380, 560
    for i, (name, pct, color) in enumerate(langs):
        y = 66 + i * 36
        w = max(bw * pct / max(p for _, p, _ in langs), 6)
        bars.append(f'''<g class="up" style="animation-delay:{0.3 + i*0.08:.2f}s">
  <text x="{bx}" y="{y}" class="lang">{name}</text>
  <text x="{bx + 150 + bw + 12}" y="{y}" class="pct">{pct:.1f}%</text>
  <rect x="{bx + 150}" y="{y-11}" width="{bw}" height="12" rx="6" fill="{t['track']}"/>
  <rect class="bar" x="{bx + 150}" y="{y-11}" width="{w:.1f}" height="12" rx="6" fill="{color}" style="animation-delay:{0.45 + i*0.1:.2f}s"/>
</g>''')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="300" viewBox="0 0 1280 300" role="img" aria-label="{contribs} contributions in the last year, {repos} public repositories, on GitHub since {since}. Top languages: {', '.join(f'{n} {p:.0f}%' for n, p, _ in langs)}.">
<style>
  text{{font-family:{SANS};fill:{t['fg']}}}
  .kpi{{font-size:34px;font-weight:800;letter-spacing:-.5px}}
  .lab{{font:500 12px {MONO};fill:{t['mute']};text-transform:uppercase;letter-spacing:.06em}}
  .h{{font:600 13px {MONO};fill:{t['mute']};text-transform:uppercase;letter-spacing:.12em}}
  .lang{{font-size:16px;font-weight:600}} .pct{{font:500 14px {MONO};fill:{t['mute']}}}
  .up{{opacity:0;animation:up .6s cubic-bezier(.2,.7,.2,1) both}}
  .bar{{transform-box:fill-box;transform-origin:left;transform:scaleX(0);animation:grow 1.1s cubic-bezier(.2,.7,.2,1) forwards}}
  @keyframes up{{from{{opacity:0;transform:translateY(10px)}}to{{opacity:1;transform:translateY(0)}}}}
  @keyframes grow{{to{{transform:scaleX(1)}}}}
  @media (prefers-reduced-motion: reduce){{*{{animation:none!important}}.up{{opacity:1}}.bar{{transform:none}}}}
</style>
<rect width="1280" height="300" rx="18" fill="{t['bg']}" stroke="{t['border']}"/>
{"".join(k)}
<text x="{bx}" y="38" class="h">Most used languages · public repos</text>
{"".join(bars)}
</svg>'''


os.makedirs(OUT, exist_ok=True)
for name, t in THEMES.items():
    with open(f"{OUT}/stats-{name}.svg", "w", encoding="utf-8") as f:
        f.write(card(t))
print(f"{contribs} contributions, {repos} repos, langs: {langs}")
