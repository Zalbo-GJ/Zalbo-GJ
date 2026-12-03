"""Write the latest public GitHub activity between the activity markers in README.md."""
import json, os, re, urllib.request

USER = os.environ["GH_USER"]
MAX_LINES = int(os.environ.get("MAX_LINES", "5"))
req = urllib.request.Request(
    f"https://api.github.com/users/{USER}/events/public?per_page=100",
    headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"},
)
events = json.load(urllib.request.urlopen(req))

_public = {}
def is_public(repo):
    """Skip repos that are private now (they would 404 for visitors)."""
    if repo not in _public:
        r = urllib.request.Request(f"https://api.github.com/repos/{repo}", headers={"Accept": "application/vnd.github+json", "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"})
        try:
            _public[repo] = not json.load(urllib.request.urlopen(r)).get("private", True)
        except Exception:
            _public[repo] = False
    return _public[repo]

def link(repo):
    return f"[{repo.split('/')[1]}](https://github.com/{repo})"

lines, seen = [], set()
for e in events:
    repo, p, t = e["repo"]["name"], e["payload"], e["type"]
    if repo == f"{USER}/{USER}" or not is_public(repo):
        continue  # skip the profile repo's own commits and private repos
    if t == "PushEvent":
        key = ("push", repo)
        n = p.get("size") or len(p.get("commits", [])) or 1
        text = f"🔨 Pushed {n} commit{'s' if n != 1 else ''} to {link(repo)}"
    elif t == "CreateEvent" and p.get("ref_type") == "repository":
        key, text = ("create", repo), f"✨ Created {link(repo)}"
    elif t == "PullRequestEvent" and p.get("action") in ("opened", "closed"):
        pr = p["pull_request"]
        verb = "Merged" if pr.get("merged") else ("Opened" if p["action"] == "opened" else "Closed")
        key, text = ("pr", pr["html_url"]), f"🔀 {verb} PR [#{pr['number']}]({pr['html_url']}) in {link(repo)}"
    elif t == "ReleaseEvent":
        r = p["release"]
        key, text = ("rel", r["html_url"]), f"🚀 Released [{r['tag_name']}]({r['html_url']}) of {link(repo)}"
    elif t == "IssuesEvent" and p.get("action") == "opened":
        i = p["issue"]
        key, text = ("issue", i["html_url"]), f"❗ Opened issue [#{i['number']}]({i['html_url']}) in {link(repo)}"
    else:
        continue
    if key in seen:
        continue
    seen.add(key)
    lines.append(f"{len(lines) + 1}. {text}")
    if len(lines) == MAX_LINES:
        break

if not lines:
    print("No recent public activity; leaving README unchanged.")
    raise SystemExit(0)

readme = open("README.md", encoding="utf-8").read()
new = re.sub(r"(<!--START_SECTION:activity-->\n).*?(<!--END_SECTION:activity-->)",
             lambda m: m.group(1) + "\n".join(lines) + "\n" + m.group(2), readme, flags=re.S)
if new.count("<!--START_SECTION:activity-->") != 1:
    raise SystemExit("Activity markers missing from README.md")
open("README.md", "w", encoding="utf-8").write(new)
print("\n".join(lines))
