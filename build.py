"""Generate the static weekly issues, downloads and searchable library.

Run python build.py after adding data/YYYY-Www.json and its illustrations.
Trial pages stay at their original URLs. No dependencies or network access.
"""
from hashlib import sha256
from html import escape as esc
import json
from pathlib import Path
import re
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
SITE = 'https://samuel-chao.github.io/hci-weekly/'
SECTIONS = [
    ('deep_dives', 'dives', '专题深挖', 'dive'),
    ('recent', 'recent', '近期研究', 'pick'),
    ('surprises', 'surprises', '意外发现', 'extra'),
    ('watch', 'watch', '值得留意', 'watch'),
]
ICONS = {
    'book': 'M6 3.5h12a1 1 0 0 1 1 1v16.8l-7-4.6-7 4.6V4.5a1 1 0 0 1 1-1Z',
    'share': 'M12 15V3m-4.5 4.5L12 3l4.5 4.5M6 10H5a1.5 1.5 0 0 0-1.5 1.5v8A1.5 1.5 0 0 0 5 21h14a1.5 1.5 0 0 0 1.5-1.5v-8A1.5 1.5 0 0 0 19 10h-1',
    'search': 'M16.5 16.5 21 21M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 0 1 15 0Z',
    'plus': 'M4 12h16M12 4v16',
    'down': 'M12 3v17m-7-7 7 7 7-7',
    'next': 'M4 12h16m-7-7 7 7-7 7',
    'chevron': 'm6 9 6 6 6-6',
    'out': 'M6 18 18 6M7 6h11v11',
    'link': 'M10 13l4-4M8 9l-3 3a5 5 0 1 0 7 7l3-3M9 8l3-3a5 5 0 0 1 7 7l-3 3',
    'download': 'M12 3v12m-5-5 5 5 5-5M4 15v4a1.5 1.5 0 0 0 1.5 1.5h13a1.5 1.5 0 0 0 1.5-1.5v-4',
    'copy': 'M9 9h12v12H9zM14 6V3H3v11h3',
}


def icon(name):
    return f'<svg aria-hidden="true" class="icon {name}" viewBox="0 0 24 24"><path d="{ICONS[name]}"/></svg>'


def ext(url, label):
    if not url.startswith('https://'):
        raise ValueError(url)
    return f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(label)}{icon("out")}</a>'


def doi(p):
    return ext('https://doi.org/' + p['doi'], p['doi'])


def asset(name):
    return name + '?v=' + sha256((ROOT / name).read_bytes()).hexdigest()[:10]


def frame(page, title, description, nav, content):
    is_library = page == 'library.html'
    canonical = SITE + page
    brand = '<a class="brand" href="./" aria-label="HCI Weekly 首页"><img src="mark.svg" alt="" width="35" height="35">HCI Weekly</a>'
    tools = f"""<a class="lib" href="library.html">{icon('search')}文献库</a>
    <a class="saved" href="library.html?saved=1" aria-label="我的收藏">{icon('book')}<span>收藏</span><b id="count" hidden></b></a>"""
    if not is_library:
        tools += f'<button data-share="" title="复制本期固定链接" aria-label="复制本期链接">{icon("share")}</button>'
    return f"""<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · HCI Weekly</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{canonical}">
<link rel="icon" type="image/svg+xml" href="mark.svg">
<meta property="og:type" content="{'website' if is_library else 'article'}">
<meta property="og:title" content="{esc(title)} · HCI Weekly">
<meta property="og:site_name" content="HCI Weekly">
<meta property="og:url" content="{canonical}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:image" content="{SITE}cover.png">
<meta property="og:image:alt" content="蓝色点阵人脸，HCI Weekly">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="{asset('weekly.css')}">
<script src="{asset('weekly.js')}" defer></script>
</head>
<body id="top" class="{'catalog' if is_library else 'issue'}">
<a class="skip" href="#main">跳到正文</a>
<header class="mast"><div class="wrap">
{brand}
<nav aria-label="{'站点' if is_library else '本期目录'}">{nav}</nav>
<div class="tools">{tools}</div>
</div></header>
<main id="main" class="wrap">{content}</main>
<footer><div class="wrap">{brand}<a href="library.html">全部文献</a><a href="#archive">往期</a><a href="#top">回到顶部 ↑</a></div></footer>
<div id="toast" role="status" aria-live="polite"></div>
</body></html>
"""


def item_id(prefix, p):
    label = p.get('art') or re.sub('[^a-z0-9]+', '-', p['doi'].lower()).strip('-')
    return f'{prefix}-{label}'


def save(p):
    return (f'<button data-save="{esc(p["doi"])}" aria-label="收藏《{esc(p["name"])}》" '
            f'title="收藏" aria-pressed="false">{icon("book")}</button>')


def actions(p, anchor):
    return (f'<div class="actions">{save(p)}<button data-share="{anchor}" '
            f'aria-label="复制《{esc(p["name"])}》的链接" title="复制单篇链接">{icon("link")}</button></div>')


def score(p):
    points = p['scores']
    return f'<span class="score"><b>{sum(points)}</b><span> / {len(points)*5}</span></span>'


def split_score(p):
    return '　'.join(f'{k} {v}/5' for k, v in zip(['新颖性', '可转化性', '契合度'], p['scores']))


def source(p):
    link = ext('https://pubmed.ncbi.nlm.nih.gov/'+str(p['pmid'])+'/', 'PubMed 摘要') if p.get('pmid') else ''
    return f"""<h3 lang="en">{esc(p['title'])}</h3>
    <div class="refs"><span>{esc(p['j'])} · {esc(p['date'])}</span>{doi(p)}{link}</div>"""


def line(k, v):
    return f'<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>'


def body(p):
    extra = ''
    if p.get('resources'):
        links = '　'.join(ext(r['url'], r['label']) for r in p['resources'])
        extra = f'<h4>开放资源</h4><p>{links}　{esc(p.get("resources_note", ""))}</p>'
    if p.get('reading'):
        extra += '<h4>延伸阅读</h4>'
        for r in p['reading']:
            extra += f'<p>{ext("https://doi.org/"+r["doi"], r["title"])} · {esc(r["j"])} {r["date"][:4]}<br>{esc(r["note"])}</p>'
    tags = ''.join(f'<a href="library.html?q={quote(t)}">{esc(t)}</a>' for t in p['topics'] + p['methods'])
    headline = '仅标题' if p.get('title_only') else '原文发现 · 据摘要'
    return f"""<div class="body">
    {source(p)}
    <div class="points">{split_score(p)}</div>
    <h4>{headline}</h4><p>{esc(p['find'])}</p>
    <dl>{line('实验部件',p['parts'])}{line('证据强度',p['evidence'])}</dl>
    <section class="proposal"><h4>实验构想 <small>待验证</small></h4>
    <p>{esc(p['decision'])}</p><p class="rq" lang="en">{esc(p['rq'])}</p>
    <dl>{line('研究草图',p['plan'])}{line('所需设备',p['gear'])}</dl>
    <button data-copy>{icon('copy')}复制研究问题与草图</button></section>
    {extra}<div class="related"><span>在文献库查找</span>{tags}</div>
    </div>"""


def issue_item(p, prefix, idx):
    anchor = item_id(prefix, p)
    act = actions(p, anchor)
    meta = esc(p['j']) + ' · ' + p['date'][:4] + (' · 仅标题' if p.get('title_only') else '')
    if prefix == 'watch':
        return f"""<article class="watch-item" id="{anchor}">
        <div><h3 lang="en">{esc(p['title'])}</h3>
        <div class="refs"><span>{meta}</span>{doi(p)}</div></div>
        <p>{esc(p['try'])}</p>{act}</article>"""
    if prefix == 'extra':
        return f"""<article class="surprise" id="{anchor}">
        <div class="meta">{meta}{score(p)}</div>
        <h3>{esc(p['question'])}</h3>
        <details><summary>论文与评分 {icon("chevron")}</summary>
        {source(p)}<div class="points">{split_score(p)}</div></details>{act}</article>"""
    title = (p.get('claim') or p['takeaway']).rstrip('。')
    role = p.get('role') or p['kind']
    img = f'<img class="thumb" width="800" height="380" src="{esc(p["art"])}.svg" alt="">' if p.get('art') else ''
    return f"""<article class="paper" id="{anchor}">
    <details><summary>
    <span class="num">{idx:02}</span>{img}
    <span class="intro">
    <span class="meta"><b>{esc(role)}</b><span>{meta}</span><span>{esc(p['tag'])}</span></span>
    <strong>{esc(title)}</strong>
    <span class="paper-title" lang="en">{esc(p['title'])}</span>
    </span>{score(p)}{icon('plus')}
    </summary>{body(p)}</details>{act}</article>"""


def method(d):
    m = d['method']
    c = m['candidates']
    journals = '　'.join(f'{esc(j)} {n}' for j,n in m['per_journal'].items())
    rubric = ''.join(line(k,v) for k,v in m['rubric'])
    total = sum(len(d[k]) for k, *_ in SECTIONS[:3])
    return f"""<section id="method" class="lower">
    <details><summary><h2>检索与评分方法</h2><span>候选 {c['merged']} 篇 · 精选 {total} 篇</span>{icon("plus")}</summary>
    <div class="body"><h3>近 {m.get('days',60)} 天 · {m['recent_total']:,} 篇</h3>
    <p>{esc(m['window'])}<br>{journals}</p><p>{esc(m['recent_text'])}</p>
    <h3>历年检索 · 另筛 {m['past_screened']} 篇</h3><p>{esc(m['past_text'])}</p>
    <h3>合并与评分</h3>
    <p>排除已展示的 {m['excluded_shown']} 个 DOI 后，近期留存 {c['recent']} 篇、新增 {c['new']} 篇，历年候选 {c['past']} 篇。合并去重后共 {c['merged']} 篇。另列 {len(d['watch'])} 篇值得留意的论文。</p>
    <dl>{rubric}</dl><p>{esc(m['notes'])}</p></div></details>
    <a class="download" href="{d['issue']}.md" download>{icon('download')}下载本期 Markdown</a>
    </section>"""


def protocol(d):
    if not d.get('prompts'):
        return ''
    questions = ''.join(f'<li>{esc(line)}</li>' for line in d['prompts'])
    return f"""<div class="protocol">
    <div><h3>思维探针怎么问？</h3><p>本刊草案 · 待验证</p>
    <button data-protocol>{icon('copy')}复制提问</button></div>
    <div><ol>{questions}</ol><p>{esc(d.get("followup",""))}</p>
    <details><summary>如何安排实验 {icon('chevron')}</summary>
    <p>{esc(d['experiment'])}{esc(d['experiment_note'])}</p></details></div></div>"""


def archive(editions, current=None):
    rows = []
    for d in editions:
        slug = d['issue']
        label = ('本期 · ' if slug == current else '') + d['question']
        rows.append(f'<a href="{slug}.html"><span>{slug}</span>{esc(label)}{icon("next")}</a>')
    trials = {p['href']:p for d in editions for p in d.get('archive', [])}
    for url, entry in trials.items():
        rows.append(f'<a href="{esc(url)}"><span>{esc(entry["range"])}</span>{esc(entry["label"])}{icon("next")}</a>')
    return '<section class="lower" id="archive"><h2>各期周报</h2>' + ''.join(rows) + '</section>'


def issue_page(d, editions):
    emphasis = d.get('emphasis', '')
    q = esc(d['question'].removesuffix(emphasis))
    if emphasis:
        mini = ''
        if d.get('compact_cover'):
            mini = f'<img src="{esc(d["compact_cover"])}" alt="" width="136" height="60">'
        q += f'<em>{esc(emphasis)}{mini}</em>'
    art = ''
    if d.get('cover'):
        art = f'<img class="figure" width="530" height="330" src="{esc(d["cover"])}" alt="{esc(d["cover_alt"])}">'
    sections, nav = [], []
    count = 0
    evidence = ''
    for key, target, label, prefix in SECTIONS:
        papers = d[key]
        if not papers:
            continue
        nav.append(f'<a href="#{target}" aria-label="{label}，{len(papers)} 篇">{label}<small>{len(papers)}</small></a>')
        col = ''.join(issue_item(p, prefix, i) for i,p in enumerate(papers, count+1))
        count += len(papers)
        note = toggle = ''
        if prefix in ('dive','pick'):
            note = '实验建议' if prefix == 'dive' else f'实验建议 · 近 {d["method"].get("days", 60)} 天'
            toggle = f'<button data-expand aria-pressed="false">展开全部 {icon("plus")}</button>'
            if not evidence:
                evidence = f'<a class="jump" href="#{item_id(prefix,papers[0])}">查看判断依据 {icon("down")}</a>'
        if prefix == 'extra':
            note = '可检验的新问题 · 不计契合度'
        sections.append(f"""<section class="block" id="{target}">
        <div class="section-head"><h2>{label}</h2><span>{note}</span>{toggle}</div>
        <div class="items">{col}</div>{protocol(d) if prefix == 'dive' else ''}</section>""")
    hero = f"""<section id="overview" class="hero">
    <div class="lead">
    <div class="kicker"><a href="#archive">{d['issue']}{icon('chevron')}</a><b>{esc(d['theme'])}</b>
    <time datetime="{d['updated']}">{esc(d['updated_label'])}</time></div>
    <h1>{q}</h1>
    <p class="answer"><b>本刊判断</b>{esc(d['answer'])}</p>
    {evidence}</div>{art}</section>"""
    main = hero + ''.join(sections) + method(d) + archive(editions,d['issue'])
    return frame(d['issue']+'.html', d['question']+'｜'+d['issue'],
                 '本刊判断 · '+d['answer']+d.get('summary',''), ''.join(nav), main)


def markdown(d):
    """Render a downloadable issue. The optional md fields preserve published prose."""
    def link(p):
        return f"[{p['doi']}](https://doi.org/{p['doi']})"

    def citation(p):
        scope = "　｜　仅标题" if p.get("title_only") else ""
        return f"{p['j']} · {p['date']} 在线发表　｜　{link(p)}{scope}"

    def score(p):
        points = p["scores"]
        return " / ".join(map(str, points)) + f"　合计 {sum(points)}/{5 * len(points)}"

    md, m = d.get("md", {}), d["method"]
    c = m["candidates"]
    deep, recent, extra, watch = d["deep_dives"], d["recent"], d["surprises"], d["watch"]
    papers = deep + recent
    n = len(papers) + len(extra)
    out = [
        f"# HCI Weekly · {d['issue']}｜{md.get('theme', d['theme'])}",
        "## 本周概览",
        f"**{d['question']}**　{md.get('answer', d['answer'])}",
        f"**{d['updated_label']}**　近 {m.get('days', 60)} 天 {m['recent_total']:,} 篇 · "
        f"历年另筛 {m['past_screened']} 篇 · 候选 {c['merged']} 篇 · "
        f"精选 {n} 篇（含 {len(extra)} 篇意外发现）· 留意 {len(watch)} 篇",
        md.get("overview", d.get("experiment", "") + d.get("experiment_note", "")),
        "## 精选论文",
        "分项按新颖性、可转化性、契合度排列，各 1–5 分。" if papers else "本周无",
    ]
    for i, p in enumerate(papers, 1):
        out.extend([
            f"### {i:02}　{p['title']}",
            citation(p),
            f"{p['origin']} · {p['tag']}　｜　{score(p)}",
            f"**核心发现**　{p['find']}",
            f"**改变的决策**　{p['decision']}",
            f"- **可借用的实验部件**　{p['parts']}\n- **证据强度**　{p['evidence']}",
            f"**RQ**　{p['rq']}",
            f"**研究草图**　{p['plan']}  \n**设备**　{p['gear']}",
        ])
        if p.get("resources"):
            urls = " · ".join(f"[{r['label']}]({r['url']})" for r in p["resources"])
            out.append(f"**开放资源**　{urls}。{p.get('resources_note', '')}")
        for r in p.get("reading", []):
            out.append(f"**延伸阅读**　{r['note']}  \n{r['title']} · {r['j']} · {r['date'][:4]} · {link(r)}")
    out.extend(["## 意外发现", "单独复查，只评新颖性与可转化性，契合度不适用。" if extra else "本周无"])
    for i, p in enumerate(extra, len(papers) + 1):
        out.extend([f"### {i:02}　{p['title']}", f"{citation(p)}　｜　{score(p)}",
                    f"**它可能开启的新问题**　{p['question']}"])
    out.extend([
        "## 值得留意",
        "\n".join(f"- {p['title']} · {link(p)}{'（仅标题）' if p.get('title_only') else ''}　{p['try']}"
                  for p in watch) or "本周无",
        "## 检索与核验",
        md.get("recent_text", f"近期扫描覆盖 {m['window']}。{m['recent_text']}"),
        md.get("past_text", m["past_text"]),
        f"排除历次已展示的 {m['excluded_shown']} 个 DOI 后，近期留存候选 {c['recent']} 篇、新增 {c['new']} 篇、"
        f"历年候选 {c['past']} 篇，合并去重后 {c['merged']} 篇。精选 {n} 篇，含历史深挖 {len(deep)} 篇、"
        f"近期常规 {len(recent)} 篇、意外发现 {len(extra)} 篇。另列 {len(watch)} 篇值得留意。",
        md.get("notes", m["notes"]),
    ])
    return "\n\n".join(filter(None, out)) + "\n"


def catalog_row(p):
    search = ' '.join([p['tag'], *p.get('topics', []), *p.get('methods', []),
                        *(p.get(k,'') for k in ['rq','plan','parts','decision','find','gear'])])
    day = p['date']
    return f"""<article class="result" data-keywords="{esc(search)}" data-journal="{esc(p['j'])}" data-issue="{esc(p['issue'])}" data-date="{day}">
    <div><div class="meta"><b>{esc(p['j'])} · {day}</b><span>{esc(p['issue'])}</span><span>{esc(p['tag'])}</span></div>
    <h3><a href="{esc(p['href'])}">{esc(p['name'])}{icon('next')}</a></h3>
    <p>{esc(p['blurb'])}</p><p class="paper-title" lang="en">{esc(p['title'])}</p>
    <div class="refs">{doi(p)}</div></div>{save(p)}</article>"""


def options(papers, name):
    return ''.join(f'<option>{esc(value)}</option>' for value in dict.fromkeys(p[name] for p in papers))


def library(editions, trials):
    index = {}
    for d in editions:
        for key, _, _, prefix in SECTIONS:
            for p in d[key]:
                href = d['issue'] + '.html#' + item_id(prefix, p)
                hint = next(p[k] for k in ('claim', 'takeaway', 'question', 'try') if k in p)
                index.setdefault(p['doi'].lower(), dict(p, href=href, issue=d['issue'], blurb=hint))
    for p in trials:
        index.setdefault(p['doi'].lower(), p)
    papers = list(index.values())
    rows = ''.join(catalog_row(p) for p in papers)
    topics = ['EEG', '嗅觉', '走神', '自传体记忆', '运动能动感']
    chips = ''.join(f'<button type="button" data-q="{t}" aria-pressed="false">{t}</button>' for t in topics if t in rows)
    nav = '<a href="./">最新一期</a><a href="#archive">各期周报</a>'
    head = f"""<div class="library-head">
    <div class="kicker">HCI WEEKLY　/　跨期检索</div>
    <h1>文献库 <span>{len(papers)} 篇</span></h1>
    <p>按论文、实验建议或研究方法查找。收藏仅保存在当前浏览器中。</p></div>
    <form id="filters" role="search" method="get" action="library.html">
    <label class="query">{icon("search")}<input type="search" name="q" placeholder="搜索题名、关键词或 DOI" aria-label="搜索题名、关键词或 DOI"></label>
    <select name="journal" aria-label="期刊"><option value="">全部期刊</option>{options(papers,'j')}</select>
    <select name="issue" aria-label="期次"><option value="">全部期次</option>{options(papers,'issue')}</select>
    <select name="sort" aria-label="排序"><option value="">按周报顺序</option><option value="date">最新发表</option></select>
    <div class="chips"><button type="button" id="saved-only" aria-pressed="false">{icon("book")}只看收藏</button>{chips}
    <button id="reset" type="reset">清除筛选</button></div></form>
    <div class="section-head"><h2 id="hits" role="status" aria-live="polite">全部 {len(papers)} 篇</h2><a href="#archive">各期周报 {icon('down')}</a></div>
    <div id="results">{rows}</div><div id="blank" hidden><p></p><button>查看全部文献</button></div>"""
    return frame('library.html', '文献库', '查找 HCI Weekly 历期论文与研究构想。', nav, head+archive(editions))


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def build():
    data = ROOT / 'data'
    editions = [read(f) for f in sorted(data.glob('????-W??.json'), reverse=True)]
    pages = {}
    trials = read(data/'trial-editions.json')
    previous = {p['doi'].lower() for p in trials}
    for d in editions:
        week = d['issue']
        if not re.fullmatch(r'\d{4}-W\d{2}',week) or read(data/(week+'.json')) != d:
            raise ValueError(week)
        unique, anchors = set(), set()
        for key, _, _, prefix in SECTIONS:
            for p in d[key]:
                code = p['doi'].lower()
                if not re.fullmatch(r'10\.\d{4,9}/[-._;()a-z0-9/:]+',code) or code in unique:
                    raise ValueError(code)
                unique.add(code)
                anchor = item_id(prefix, p)
                if anchor in anchors:
                    raise ValueError(f'Duplicate anchor {anchor} in {week}')
                anchors.add(anchor)
                if prefix != 'watch':
                    if code in previous:
                        raise ValueError(f'Already recommended {code}')
                    previous.add(code)
                points = p.get('scores', [])
                if len(points) != {'watch':0, 'extra':2}.get(prefix,3) or not all(1 <= s <= 5 for s in points):
                    raise ValueError(f'Invalid scores on {code}')
        pages[week+'.html'] = issue_page(d, editions)
        pages[week+'.md'] = markdown(d)
    pages['index.html'] = pages[editions[0]['issue']+'.html']
    pages['library.html'] = library(editions, trials)
    for file, text in pages.items():
        (ROOT / file).write_text(text, encoding='utf-8', newline='\n')
    print('Built', ', '.join(pages))


if __name__ == '__main__':
    build()
