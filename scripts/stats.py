"""Builds assets/stats.svg from GitHub data. No third-party services."""
import datetime, json, os, re, urllib.request
from html import escape

USER = "meha7hak"

def get(url, auth=False):
    h = {"User-Agent": USER}
    if auth and os.getenv("GITHUB_TOKEN"):
        h["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
        return r.read().decode()

def calendar():
    html = get(f"https://github.com/users/{USER}/contributions")
    dates = {i: d for d, i in re.findall(r'data-date="([\d-]+)" id="([^"]+)"', html)}
    days = {}
    for i, tip in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)</tool-tip>', html):
        if i in dates:
            m = re.match(r"\s*([\d,]+) contribution", tip)
            days[dates[i]] = int(m[1].replace(",", "")) if m else 0
    if not days:  # keep the previous image instead of writing zeros
        raise SystemExit("Could not read the contribution calendar")
    return [days[d] for d in sorted(days)]

def profile():
    user = json.loads(get(f"https://api.github.com/users/{USER}", True))
    repos, page = [], 1
    while True:
        batch = json.loads(get(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}", True))
        repos += batch
        if len(batch) < 100: break
        page += 1
    langs = {}
    for r in repos:
        if not r["fork"]:
            for k, v in json.loads(get(r["languages_url"], True)).items():
                langs[k] = langs.get(k, 0) + v
    return {"Public repos": user["public_repos"], "Stars earned": sum(r["stargazers_count"] for r in repos),
            "Followers": user["followers"]}, langs

def render(counts, langs, meta, path="assets/stats.svg"):
    best = run = 0
    for c in counts:
        run = run + 1 if c else 0
        best = max(best, run)
    cur = 0
    for c in (counts if counts[-1] else counts[:-1])[::-1]:  # today may still be empty
        if not c: break
        cur += 1
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 440" width="840" height="440" font-family="Segoe UI,Helvetica,Arial,sans-serif">',
         '<rect width="840" height="440" rx="14" fill="#0B0F0E" stroke="#064E3B"/>']
    def text(x, y, s, size=14, fill="#F3F4F6", anchor="start", weight=400):
        o.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{escape(str(s))}</text>')
    top = [("Contributions, past year", f"{sum(counts):,}"), ("Current streak (days)", cur),
           ("Longest streak, past year", best), ("Active days", sum(1 for c in counts if c))]
    for i, (label, val) in enumerate(top):
        x = 105 + i * 210
        text(x, 52, val, 32, "#34D399", "middle", 700); text(x, 78, label, 14, "#9CA3AF", "middle")

    text(32, 124, "Contribution activity, weekly", 15, weight=600)
    weeks = [sum(counts[max(0, e - 7):e]) for e in range(len(counts), 0, -7)][::-1]
    peak = max(weeks) or 1
    pts = " ".join(f"{32 + i * 776 / max(len(weeks) - 1, 1):.1f},{220 - w / peak * 76:.1f}" for i, w in enumerate(weeks))
    o.append(f'<polygon points="32,220 {pts} 808,220" fill="#064E3B" opacity=".6"/><polyline points="{pts}" fill="none" stroke="#10B981" stroke-width="2"/>')

    text(32, 260, "Most-used languages", 15, weight=600)
    total = sum(langs.values()) or 1
    best_langs = sorted(langs.items(), key=lambda kv: -kv[1])[:6]
    shades = ["#10B981", "#34D399", "#6EE7B7", "#047857", "#A7F3D0", "#065F46"]
    shown = sum(v for _, v in best_langs) or 1
    x = 32
    for (name, v), c in zip(best_langs, shades):
        w = 776 * v / shown
        o.append(f'<rect x="{x:.1f}" y="274" width="{w:.1f}" height="10" fill="{c}"/>'); x += w
    for i, ((name, v), c) in enumerate(zip(best_langs, shades)):
        cx, cy = 38 + (i % 3) * 270, 310 + (i // 3) * 26
        o.append(f'<circle cx="{cx}" cy="{cy - 5}" r="5" fill="{c}"/>')
        text(cx + 14, cy, f"{name}  {v / total:.1%}")

    text(32, 370, "Trophies", 15, weight=600)
    items = [(k, v) for k, v in {**meta, "Languages used": len(langs)}.items() if v]
    w = (776 - 12 * (len(items) - 1)) / len(items)
    for i, (label, v) in enumerate(items):
        x = 32 + i * (w + 12)
        o.append(f'<rect x="{x:.1f}" y="382" width="{w:.1f}" height="40" rx="8" fill="#0F1D18" stroke="#064E3B"/>')
        o.append(f'<path transform="translate({x + 14:.1f},392)" d="M4 0h12v6a6 6 0 0 1-4.500 5.800V16h4v3H4.500v-3h4v-4.200A6 6 0 0 1 4 6zM0 2h3v6C1 7 0 5 0 2zm17 0h3c0 3-1 5-3 6z" fill="#10B981"/>')
        text(f"{x + w / 2 + 12:.1f}", 407, f"{v} {label.lower()}", 14, anchor="middle")
    o.append("</svg>")
    open(path, "w").write("\n".join(o))

if __name__ == "__main__":
    meta, langs = profile()
    render(calendar(), langs, meta)
