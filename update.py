"""Redraws the profile tiles from live GitHub data."""
import base64, json, pathlib, subprocess, urllib.request

Q = '''{
  user(login: "rdbtCVS") {
    avatarUrl(size: 188)
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions totalPullRequestContributions totalPullRequestReviewContributions
      contributionCalendar { totalContributions weeks { contributionDays { contributionCount } } }
    }
  }
  horizon: repository(owner: "horizon-rust", name: "horizon") { stargazerCount }
  v5: repository(owner: "V5-Client", name: "V5") { stargazerCount }
}'''
data = json.loads(subprocess.check_output(["gh", "api", "graphql", "-f", "query=" + Q]))["data"]
user = data["user"]
year = user["contributionsCollection"]
calendar = year["contributionCalendar"]
weeks = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in calendar["weeks"]]
with urllib.request.urlopen(user["avatarUrl"], timeout=30) as r:
    avatar = f'data:{r.headers["Content-Type"]};base64,{base64.b64encode(r.read()).decode()}'

GREEN, DIM, BOLD = "#3dff8f", "#7d9488", 'font-weight="800"'
out = pathlib.Path(__file__).parent / "tiles"
out.mkdir(exist_ok=True)


def stars(n):
    return f"★ {n / 1000:.1f}k" if n >= 1000 else f"★ {n}"


def box(w, h, fill="#0b1014", stroke="#1c2a24"):
    return f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="18" fill="{fill}" stroke="{stroke}"/>'


def text(x, y, s, size=16, fill="#e8fff1", extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{s}</text>'


def save(name, w, h, *parts, arrow=GREEN):
    parts += (text(w - 30, 30, "↗", 18, arrow, BOLD),)  # marks the tile as a link
    # 5px of margin on every side makes the gaps between tiles in the README.
    (out / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w + 10}" height="{h + 10}" viewBox="-5 -5 {w + 10} {h + 10}" '
        f'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">{"".join(parts)}</svg>\n'
    )


save("hello", 550, 150, box(550, 150),
     '<clipPath id="a"><circle cx="75" cy="75" r="47"/></clipPath>',
     f'<image href="{avatar}" x="28" y="28" width="94" height="94" clip-path="url(#a)"/>',
     text(146, 72, "hey, I'm rdbt", 32, extra=BOLD),
     text(146, 104, "Rust · Minecraft internals · client mods", 15, DIM))
save("followers", 280, 150, box(280, 150, GREEN, GREEN),
     text(24, 78, f'{user["followers"]["totalCount"]:,}', 48, "#04210f", BOLD),
     text(24, 110, "followers", 16, "#04210f"), arrow="#04210f")

peak = max(max(weeks), 1) ** 0.5
step = 784 / len(weeks)
bars = []
for i, v in enumerate(weeks):
    h = max(3, v ** 0.5 / peak * 130)  # square root, so quiet weeks still show
    bars.append(f'<rect x="{28 + i * step:.1f}" y="{246 - h:.1f}" width="{step - 4:.1f}" height="{h:.1f}" rx="2" fill="{GREEN}"/>')
total = f'{calendar["totalContributions"]:,}'
save("year", 840, 270, box(840, 270, "#05080a"),
     text(28, 34, "last 12 months", 14, DIM),
     text(28, 94, total, 58, GREEN, BOLD),
     text(28 + len(total) * 35 + 22, 94, "contributions", 16),
     *bars)

save("horizon", 550, 150,
     '<linearGradient id="o" x2="1" y2="1"><stop stop-color="#c2410c"/><stop offset="1" stop-color="#63230e"/></linearGradient>',
     box(550, 150, "url(#o)", "#d9622b"),
     text(28, 56, stars(data["horizon"]["stargazerCount"]), 40, extra=BOLD),
     text(28, 94, "horizon", 20, extra=BOLD),
     text(28, 122, "Minecraft, rewritten from scratch in Rust", 15), arrow="#e8fff1")
save("v5", 280, 150, box(280, 150),
     text(24, 56, stars(data["v5"]["stargazerCount"]), 40, GREEN, BOLD),
     text(24, 94, "V5", 20, extra=BOLD),
     text(24, 122, "rdbt.top", 15, GREEN))

# 850 units across, like the other rows: 283 + 284 + 283.
for name, w, key, label in [
    ("commits", 273, "totalCommitContributions", "commits"),
    ("pull-requests", 274, "totalPullRequestContributions", "pull requests"),
    ("reviews", 273, "totalPullRequestReviewContributions", "reviews"),
]:
    save(name, w, 90, box(w, 90), text(22, 40, f"{year[key]:,}", 28, extra=BOLD), text(22, 68, label, 14, DIM))
