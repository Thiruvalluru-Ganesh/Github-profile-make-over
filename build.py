#!/usr/bin/env python3
"""Build Ganesh's animated GitHub profile README assets from the local portrait."""
from pathlib import Path
import os, json, math, random, urllib.request, urllib.error, subprocess, base64, html
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
USERNAME = "Thiruvalluru-Ganesh"
DISPLAY_NAME = "Ganesh"
THEME = (194, 166, 255)
random.seed(23)

def github_json(url, token=None):
    headers = {"Accept":"application/vnd.github+json", "User-Agent":"ganesh-profile-builder"}
    if token: headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)

def get_token():
    token = os.getenv("GITHUB_TOKEN")
    if token: return token
    try: return subprocess.check_output(["gh","auth","token"], text=True, stderr=subprocess.DEVNULL).strip() or None
    except Exception: return None

def fetch_data():
    token = get_token()
    user = github_json(f"https://api.github.com/users/{USERNAME}", token)
    repos = github_json(f"https://api.github.com/users/{USERNAME}/repos?type=owner&sort=updated&per_page=100", token)
    repos = [r for r in repos if not r.get("fork") and not r.get("archived")]
    repos.sort(key=lambda r:(r.get("stargazers_count",0), r.get("forks_count",0)), reverse=True)
    top = repos[:4]
    languages = {}
    for r in repos:
        try:
            lang = github_json(r["languages_url"], token)
            for k,v in lang.items(): languages[k] = languages.get(k,0)+v
        except Exception: pass
    result = {"user":user, "repos":top, "all_repos":repos, "languages":languages,
              "fetched_at":__import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat()}
    # Contributions are only available from GraphQL; don't fabricate them.
    if token:
        query = {"query": "query($login:String!){user(login:$login){contributionsCollection(from: \"2025-12-09T00:00:00Z\",to: \"2026-12-09T23:59:59Z\"){contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}",
                 "variables":{"login":USERNAME}}
        try:
            req=urllib.request.Request("https://api.github.com/graphql",data=json.dumps(query).encode(),
                headers={"Authorization":f"Bearer {token}","Content-Type":"application/json","User-Agent":"ganesh-profile-builder"})
            with urllib.request.urlopen(req,timeout=25) as r: gql=json.load(r)
            cal=gql["data"]["user"]["contributionsCollection"]["contributionCalendar"]
            result["contributions"]={"total":cal["totalContributions"],"days":[d for wk in cal["weeks"] for d in wk["contributionDays"]]}
        except Exception: result["contributions"]=None
    else: result["contributions"]=None
    return result

def svg_header(w,h,title,desc):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc"><title id="title">{html.escape(title)}</title><desc id="desc">{html.escape(desc)}</desc>'

def bg(w,h,seed=2):
    random.seed(seed)
    s=f'<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#171329"/><stop offset=".55" stop-color="#282044"/><stop offset="1" stop-color="#171b32"/></linearGradient><radialGradient id="aur"><stop stop-color="#c2a6ff" stop-opacity=".28"/><stop offset="1" stop-color="#c2a6ff" stop-opacity="0"/></radialGradient><filter id="glow"><feGaussianBlur stdDeviation="5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs><rect width="100%" height="100%" rx="28" fill="url(#bg)"/><ellipse cx="250" cy="40" rx="360" ry="190" fill="url(#aur)"/><ellipse cx="850" cy="500" rx="320" ry="220" fill="url(#aur)"/>'
    for x in range(18,w,24):
        for y in range(18,h,24):
            s+=f'<circle cx="{x}" cy="{y}" r=".8" fill="#d8ccff" opacity=".13"/>'
    for _ in range(34):
        x=random.randrange(w); y=random.randrange(h); r=random.choice([1,1.5,2.2,3])
        s+=f'<circle cx="{x}" cy="{y}" r="{r}" fill="#e7dcff" opacity="{random.uniform(.12,.48):.2f}"/>'
    return s

def portrait_svg(cx,cy,scale=1):
    data=json.loads((ASSETS/"portrait_dots.json").read_text())
    out=f'<g transform="translate({cx},{cy}) scale({scale})" filter="url(#glow)">'
    n=len(data)
    for i,(x,y,r,c) in enumerate(data):
        dx=random.randint(-470,470); dy=random.randint(-260,260); delay=random.uniform(0,1.8)
        color="#%02x%02x%02x"%tuple(c)
        out+=f'<circle cx="{x}" cy="{y}" r="{r:.2f}" fill="{color}" opacity=".94" style="--dx:{dx}px;--dy:{dy}px;--delay:{delay:.2f}s;transform:translate(var(--dx),var(--dy)) scale(.03);transform-box:fill-box;transform-origin:center;animation:assemble 2.8s cubic-bezier(.18,.72,.22,1) var(--delay) forwards"/>'
    return out+"</g>"

def make_hero():
    s=svg_header(1000,480,"Ganesh — animated GitHub profile","Lavender particle portrait and typed profile introduction.")
    s+=bg(1000,480,11)
    s+='<style>@keyframes assemble{to{transform:translate(0,0) scale(1)}}@keyframes type{to{opacity:1}}@keyframes sweep{0%{transform:translateX(-240px);opacity:0}30%{opacity:.55}100%{transform:translateX(540px);opacity:0}}.typed{opacity:0;animation:type .08s forwards}.cursor{animation:blink 1s steps(2) infinite}@keyframes blink{50%{opacity:0}}</style>'
    s+='<text x="58" y="92" fill="#cbb7ff" font-size="19" letter-spacing="4" font-family="Arial,sans-serif">HELLO THERE</text>'
    # Character-level tspan animation, staggered.
    lines=[("HI, I'M",58,151,24),("Ganesh",58,222,58)]
    delay=0
    for text,x,y,size in lines:
        s+=f'<text x="{x}" y="{y}" fill="#fff" font-size="{size}" font-weight="700" font-family="Arial,sans-serif">'
        for ch in text:
            s+=f'<tspan class="typed" style="animation-delay:{delay:.2f}s">{html.escape(ch)}</tspan>'; delay+=.075
        s+='</text>'
    for txt,y,size,color in [("GitHub profile",270,21,"#d8ccff"),("Building, learning & sharing",310,17,"#bdb3d7")]:
        s+=f'<text x="60" y="{y}" fill="{color}" font-size="{size}" font-family="Arial,sans-serif">{html.escape(txt)}</text>'
    s+='<text x="60" y="380" fill="#d8ccff" font-size="15" font-family="Arial,sans-serif">github.com/Thiruvalluru-Ganesh</text>'
    s+=portrait_svg(620,28,.78)
    s+='<rect x="690" y="0" width="22" height="480" fill="#fff" opacity=".16" filter="url(#glow)" style="animation:sweep 3.2s ease-in-out 2.8s infinite"/>'
    s+='</svg>'
    (ASSETS/"hero.svg").write_text(s)

def make_about(data):
    s=svg_header(1000,540,"About Ganesh","Profile card and selected public repositories.")
    s+=bg(1000,540,12)
    s+='<style>@keyframes swing{0%,100%{transform:rotate(-2deg)}50%{transform:rotate(2deg)}}.card{transform-origin:210px 80px;animation:swing 5s ease-in-out infinite}</style>'
    s+='<g class="card"><path d="M145 0 L145 70 M265 0 L265 70" stroke="#d8ccff" stroke-width="3"/><rect x="85" y="65" width="240" height="390" rx="18" fill="#eee8ff" opacity=".96"/><rect x="100" y="82" width="210" height="210" rx="12" fill="#d7c8ff"/>'
    s+='<image href="headshot.webp" x="104" y="86" width="202" height="202" preserveAspectRatio="xMidYMid slice"/>'
    s+='<text x="205" y="330" text-anchor="middle" fill="#29213f" font-size="26" font-weight="700" font-family="Arial">Ganesh</text><text x="205" y="357" text-anchor="middle" fill="#51466b" font-size="13" font-family="Arial">GitHub</text>'
    for i in range(26): s+=f'<rect x="{110+i*7}" y="390" width="{3 if i%3 else 5}" height="28" fill="#302847"/>'
    s+='</g><text x="390" y="70" fill="#e8ddff" font-size="25" font-family="Arial" font-weight="700">Selected projects</text>'
    repos=data["repos"]
    if not repos:
        s+='<text x="390" y="125" fill="#d8ccff" font-size="17" font-family="Arial">No public non-fork repositories were returned by GitHub.</text>'
    for i,r in enumerate(repos):
        y=105+i*100
        s+=f'<rect x="380" y="{y}" width="570" height="84" rx="14" fill="#ffffff" opacity=".07" stroke="#c2a6ff" stroke-opacity=".28"/>'
        s+=f'<text x="402" y="{y+27}" fill="#fff" font-size="19" font-family="Arial" font-weight="700">{html.escape(r["name"][:42])}</text>'
        desc=r.get("description") or "No description provided on GitHub."
        s+=f'<text x="402" y="{y+49}" fill="#cfc5e8" font-size="12" font-family="Arial">{html.escape(desc[:72])}</text>'
        meta=f'{r.get("language") or "Language not specified"}  ·  ★ {r.get("stargazers_count",0)}  ·  Forks {r.get("forks_count",0)}'
        s+=f'<text x="402" y="{y+70}" fill="#bda9f2" font-size="11" font-family="Arial">{html.escape(meta)}</text>'
    s+='</svg>'
    (ASSETS/"about.svg").write_text(s)

def make_stats(data):
    s=svg_header(1000,680,"GitHub statistics for Ganesh","Public GitHub profile and repository statistics.")
    s+=bg(1000,680,13)
    user=data["user"]; repos=data["all_repos"]
    stars=sum(r.get("stargazers_count",0) for r in repos); forks=sum(r.get("forks_count",0) for r in repos)
    vals=[("STARS",stars),("FORKS",forks),("FOLLOWERS",user.get("followers",0)),("PUBLIC REPOS",user.get("public_repos",0))]
    for i,(label,val) in enumerate(vals):
        x=55+(i%2)*230; y=55+(i//2)*105
        s+=f'<rect x="{x}" y="{y}" width="205" height="82" rx="16" fill="#fff" opacity=".08" stroke="#c2a6ff" stroke-opacity=".35"/>'
        s+=f'<text x="{x+18}" y="{y+29}" fill="#cfc2f4" font-size="12" font-family="Arial">{label}</text><text x="{x+18}" y="{y+62}" fill="#fff" font-size="27" font-weight="700" font-family="Arial">{val}</text>'
    # Language donut based on exact API byte totals
    s+='<text x="560" y="70" fill="#e8ddff" font-size="22" font-family="Arial" font-weight="700">Languages by bytes</text>'
    langs=sorted(data["languages"].items(),key=lambda x:x[1],reverse=True)[:6]
    total=sum(v for _,v in langs) or 1
    colors=["#8dd3c7","#b9a1ff","#f5c77e","#89b9f4","#e6a6c7","#a8d18d"]
    angle=-90
    for i,(name,val) in enumerate(langs):
        sweep=360*val/total
        # Use SVG arc path
        a1=math.radians(angle); a2=math.radians(angle+sweep)
        x1=690+72*math.cos(a1); y1=190+72*math.sin(a1)
        x2=690+72*math.cos(a2); y2=190+72*math.sin(a2)
        large=1 if sweep>180 else 0
        s+=f'<path d="M 690 190 L {x1:.2f} {y1:.2f} A 72 72 0 {large} 1 {x2:.2f} {y2:.2f} Z" fill="{colors[i%len(colors)]}"/>'
        s+=f'<circle cx="790" cy="{116+i*25}" r="5" fill="{colors[i%len(colors)]}"/><text x="804" y="{120+i*25}" fill="#e8ddff" font-size="13" font-family="Arial">{html.escape(name)} · {val:,} B</text>'
        angle+=sweep
    s+='<text x="55" y="310" fill="#e8ddff" font-size="22" font-family="Arial" font-weight="700">Contribution activity</text>'
    if data.get("contributions"):
        days=data["contributions"]["days"][-30:]
        maxv=max([d["contributionCount"] for d in days]+[1])
        pts=[]
        for i,d in enumerate(days):
            x=60+i*29.5; y=440-(d["contributionCount"]/maxv)*90
            pts.append(f"{x:.1f},{y:.1f}")
        s+=f'<polyline points="{" ".join(pts)}" fill="none" stroke="#8dd3c7" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="1000" stroke-dashoffset="1000"><animate attributeName="stroke-dashoffset" from="1000" to="0" dur="2s" fill="freeze"/></polyline>'
        s+=f'<text x="60" y="470" fill="#cfc5e8" font-size="13" font-family="Arial">Last 30 days · {data["contributions"]["total"]} contributions in fetched year</text>'
    else:
        s+='<text x="60" y="365" fill="#cfc5e8" font-size="15" font-family="Arial">Contribution calendar requires a GitHub token with GraphQL access.</text>'
    s+='<text x="55" y="535" fill="#e8ddff" font-size="22" font-family="Arial" font-weight="700">Repository stars</text>'
    top=sorted(repos,key=lambda r:r.get("stargazers_count",0),reverse=True)[:6]
    if top:
        maxstar=max([r.get("stargazers_count",0) for r in top]+[1])
        for i,r in enumerate(top):
            y=570+i*17
            s+=f'<text x="60" y="{y}" fill="#e4dcf7" font-size="11" font-family="Arial">{html.escape(r["name"][:24])}</text><rect x="250" y="{y-9}" width="{max(2,350*r.get("stargazers_count",0)/maxstar):.1f}" height="9" rx="4" fill="{colors[i%len(colors)]}"/>'
    else:
        s+='<text x="60" y="580" fill="#cfc5e8" font-size="14" font-family="Arial">No public repository data available.</text>'
    s+='</svg>'
    (ASSETS/"stats.svg").write_text(s)

def main():
    if not (ASSETS/"portrait_dots.json").exists():
        raise SystemExit("Missing assets/portrait_dots.json. Restore it from the project package.")
    data=fetch_data()
    (ASSETS/"github_data.json").write_text(json.dumps(data,indent=2))
    make_hero(); make_about(data); make_stats(data)
    print("Built hero.svg, about.svg, stats.svg and github_data.json")

if __name__=="__main__": main()
