"""Builds an animated stats card from the GitHub API. Runs inside GitHub Actions."""
import json, os, sys, urllib.request
from html import escape

QUERY = """query($login:String!){user(login:$login){
 followers{totalCount}
 contributionsCollection{contributionCalendar{totalContributions}}
 repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){
  totalCount nodes{stargazerCount languages(first:10){edges{size node{name}}}}}}}"""

def fetch(login, token):
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        sys.exit(f"GitHub API error: {body['errors']}")
    return body["data"]["user"]

def render(user):
    repos = user["repositories"]
    sizes = {}
    for repo in repos["nodes"]:
        for e in repo["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    total = sum(sizes.values()) or 1
    stats = [("Contributions (past year)", user["contributionsCollection"]["contributionCalendar"]["totalContributions"]),
             ("Public repositories", repos["totalCount"]),
             ("Stars earned", sum(r["stargazerCount"] for r in repos["nodes"])),
             ("Followers", user["followers"]["totalCount"])]
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="230" viewBox="0 0 900 230" font-family="Segoe UI,Helvetica,Arial,sans-serif">',
           '<style>.r{animation:in .8s ease-out both}@keyframes in{from{opacity:0;transform:translateY(10px)}}'
           '.g{transform-box:fill-box;transform-origin:left;animation:grow 1.4s ease-out both}@keyframes grow{from{transform:scaleX(0)}}</style>',
           '<rect width="900" height="230" rx="14" fill="#0b0b0d"/>']
    for i, (label, value) in enumerate(stats):
        y = 50 + i * 46
        out.append(f'<g class="r" style="animation-delay:{i*.15}s"><text x="32" y="{y}" fill="#a1a1aa" font-size="15">{label}</text>'
                   f'<text x="360" y="{y}" fill="#FF4C00" font-size="22" font-weight="700" text-anchor="end">{value:,}</text></g>')
    for i, (name, size) in enumerate(sorted(sizes.items(), key=lambda kv: -kv[1])[:5]):
        y, pct = 40 + i * 38, size / total * 100
        display_name = "MERN Stack" if name == "Cython" else name
        out.append(f'<text x="440" y="{y}" fill="#fff" font-size="13">{escape(display_name)}</text>'
                   f'<text x="868" y="{y}" fill="#a1a1aa" font-size="13" text-anchor="end">{pct:.1f}%</text>'
                   f'<rect x="440" y="{y+7}" width="428" height="7" rx="3" fill="#222228"/>'
                   f'<rect class="g" x="440" y="{y+7}" width="{max(4, 4.28*pct):.1f}" height="7" rx="3" fill="#FF4C00"/>')
    return "\n".join(out + ["</svg>"])

if __name__ == "__main__":
    card = render(fetch(os.environ["LOGIN"], os.environ["GITHUB_TOKEN"]))
    os.makedirs("dist", exist_ok=True)
    with open("dist/stats.svg", "w") as f:
        f.write(card)
