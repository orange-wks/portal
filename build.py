"""
orange-wks/portal build script v4
- index.html   : 最新の記事を先頭に大きく出し、残りを話題で絞れるカードで並べる
- archive.html : 全記事の一覧
- articles/*/index.html : assets/article.css を使う記事に、先頭・目次・「次に読む」を付ける
  (記事は _template.html の形のまま書く。何度実行しても同じ結果になる)
- articles/*/card.jpg, hero.jpg : cover.png から作る軽い画像 (カード用、先頭用)

meta.json の section: "featured" / "recent" (default) / "archive"
meta.json の topic  : TOPICS のどれか (archive 以外の記事に付ける)
meta.json の hero   : 題の文字が入った表紙は false にすると、先頭の大きな絵に使わない
Pillow が必要: pip install pillow
"""
import glob
import html
import io
import json
import os
import re
import sys

from PIL import Image

BLOG_DIR = os.path.dirname(os.path.abspath(__file__))
SITE_URL = "https://orangewks.com"
TOPICS = ["AI", "開発", "作品", "考えごと"]
HERO_MIN_WIDTH = 1000   # トップの先頭に出す表紙の最小の幅
CHARS_PER_MIN = 500     # 読む時間の目安

FONT_LINK = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Zen+Kaku+Gothic+New:wght@400;700;900&display=swap">'


# --- 読み込み ---

def save_jpg(im, path, width):
    im = im.copy()
    im.thumbnail((width, width))
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=84, optimize=True)
    data = buf.getvalue()
    if os.path.exists(path):
        with open(path, 'rb') as f:
            if f.read() == data:
                return
    with open(path, 'wb') as f:
        f.write(data)


def load_articles():
    articles = []
    for meta_path in glob.glob(os.path.join(BLOG_DIR, 'articles', '*', 'meta.json')):
        with open(meta_path, encoding='utf-8') as f:
            a = json.load(f)
        folder = os.path.dirname(meta_path)
        a['_dir'] = os.path.basename(folder)
        a['_section'] = a.get('section', 'recent')
        a['_archive'] = a['_section'] == 'archive'
        if not a['_archive'] and a.get('topic') not in TOPICS:
            sys.exit(f"{a['_dir']}/meta.json: topic を {' / '.join(TOPICS)} のどれかにしてください")
        a['_cover_width'] = 0
        a['_hero'] = False
        if a['cover'] == 'cover.png':
            im = Image.open(os.path.join(folder, 'cover.png')).convert('RGB')
            save_jpg(im, os.path.join(folder, 'card.jpg'), 760)
            a['_cover_width'] = im.width
            a['_card_size'] = Image.open(os.path.join(folder, 'card.jpg')).size
            a['_hero'] = a.get('hero', True) and not a['_archive']
            if a['_hero']:
                save_jpg(im, os.path.join(folder, 'hero.jpg'), 1600)
                a['_hero_size'] = Image.open(os.path.join(folder, 'hero.jpg')).size
            r, g, b = im.resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))
            a['_bright'] = (r * 299 + g * 587 + b * 114) / 1000 > 110
        articles.append(a)
    articles.sort(key=lambda a: (a.get('date', '0000-00-00'), a.get('publish_at', ''), a['_dir']), reverse=True)
    return articles


# --- 部品 ---

def esc(text):
    """HTML に入れる文字。「320 万個」のような数字と単位の間では改行させない。"""
    return re.sub(r'(\d) (?=[万個秒分])', '\\1\u00a0', html.escape(text))


def link(a, root):
    url = a.get('url')
    if url and url.startswith(('http://', 'https://')):
        return f'href="{url}" target="_blank" rel="noopener"'
    return f'href="{root}{url or "articles/" + a["_dir"] + "/"}"'


def picture(a, root):
    if not a['_cover_width']:
        return ''
    w, h = a['_card_size']
    return f'<img src="{root}articles/{a["_dir"]}/card.jpg" alt="" width="{w}" height="{h}" loading="lazy">'


def meta_line(a, extra=''):
    topic = '' if a['_archive'] else f'<b>{a["topic"]}</b>'
    return f'{topic}<span>{a["date"].replace("-", ".")}</span>{extra}'


def card(a, root='', cls='card'):
    pic = picture(a, root)
    featured = ' data-featured' if a['_section'] == 'featured' else ''
    topic = '' if a['_archive'] else f' data-topic="{a["topic"]}"'
    return (f'<a class="{cls}{"" if pic else " moji"}"{topic}{featured} {link(a, root)}>{pic}'
            f'<span class="tx"><span class="meta">{meta_line(a)}</span><strong>{esc(a["title"])}</strong>'
            f'<span class="ds">{esc(a["description"])}</span></span></a>')


def bar(root, cls=''):
    return (f'<header class="bar{cls}"><a class="logo" href="{root or "./"}"><img src="{root}assets/orange.png" width="34" height="34" alt="">orange-wks</a>'
            f'<nav><a href="{root or "./"}#list">記事</a><a href="{root}archive.html">Archive</a></nav></header>')


def hero_image(a, root):
    w, h = a['_hero_size']
    return f'<img src="{root}articles/{a["_dir"]}/hero.jpg" width="{w}" height="{h}" alt="">'


FOOTER_HTML = """<footer>
  <p>this blog is mostly written by coding agents</p>
  <p>まあちらかってるじぶんをまとめるのもいいかなって　きみがいるなら</p>
</footer>"""


def page(title, path, body):
    return f'''<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title}</title>
  <meta name="color-scheme" content="light dark">
  <meta property="og:title" content="orange-wks">
  <meta property="og:description" content="apps, music, words, and whatever catches my eye">
  <meta property="og:image" content="{SITE_URL}/assets/ogp.jpg">
  <meta property="og:url" content="{SITE_URL}/{path}">
  <meta property="og:type" content="website">
  <meta name="twitter:image" content="{SITE_URL}/assets/ogp.jpg">
  <meta name="twitter:card" content="summary_large_image">
  {FONT_LINK}
  <link rel="stylesheet" href="assets/portal.css">
</head>
<body>
{body}

{FOOTER_HTML}
<script src="assets/portal.js"></script>
</body>
</html>
'''


def write(path, text):
    with open(os.path.join(BLOG_DIR, path), 'w', encoding='utf-8') as f:
        f.write(text)


# --- トップと Archive ---

def build_index(articles):
    shown = [a for a in articles if not a['_archive']]
    lead = next(a for a in shown if a['_hero'] and a['_cover_width'] >= HERO_MIN_WIDTH)
    rest = [a for a in shown if a is not lead]
    chips = ''.join(f'<button type="button" aria-pressed="{"true" if t == "すべて" else "false"}">{t}</button>'
                    for t in ['すべて', 'おすすめ', *TOPICS])
    sides = '\n'.join(card(a, cls='card side') for a in rest[:3])
    cards = '\n'.join(card(a) for a in rest[3:])
    write('index.html', page('orange-wks', '', f'''{bar('', ' on-hero')}
<main>
<h1 class="vh">orange-wks</h1>
<a class="hero{' bright' if lead['_bright'] else ''}" {link(lead, '')}>{hero_image(lead, '')}<span class="in"><span class="tx"><span class="meta">{meta_line(lead)}</span><strong>{esc(lead['title'])}</strong><span class="ds">{esc(lead['description'])}</span></span></span></a>
<section class="wrap sides" aria-label="新しい記事">
{sides}
</section>
<section class="wrap" id="list">
<h2 class="sec">記事</h2>
<div class="chips" role="group" aria-label="話題で絞る">{chips}</div>
<div class="grid">
{cards}
</div>
<button type="button" class="more" hidden>もっと見る</button>
<p class="to-archive"><a href="archive.html">Archive（全 {len(articles)} 本）</a></p>
</section>
</main>'''))


def build_archive(articles):
    rows = '\n'.join(
        f'<li><a {link(a, "")}><span class="meta"><span>{a["date"].replace("-", ".")}</span>'
        f'{"".join(f"<i>{esc(t)}</i>" for t in a.get("tags", []))}</span><strong>{esc(a["title"])}</strong></a></li>'
        for a in articles)
    write('archive.html', page('Archive - orange-wks', 'archive.html', f'''{bar('')}
<main class="wrap archive">
<h1 class="sec">Archive</h1>
<ol>
{rows}
</ol>
</main>'''))


# --- 記事 ---

def block(name, body):
    return f'<!-- portal:{name} -->{body}<!-- /portal:{name} -->'


def cut_block(name, text):
    return re.sub(rf'\n?<!-- portal:{name} -->.*?<!-- /portal:{name} -->', '', text, flags=re.S)


def next_reads(a, articles):
    """次に読む 3 本。古いほうへ、同じ話題を先に選ぶ(記事が増えても前の記事の中身が変わらない)。"""
    pool = [b for b in articles if b['_archive'] == a['_archive']]
    i = pool.index(a)
    older = sorted(pool[i + 1:], key=lambda b: b.get('topic') != a.get('topic'))
    return (older + pool[:i][::-1])[:3]


def text_of(fragment):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', fragment)).strip()


def build_article(a, articles):
    path = os.path.join(BLOG_DIR, 'articles', a['_dir'], 'index.html')
    if not os.path.exists(path):
        return False
    with open(path, encoding='utf-8') as f:
        src = f.read()
    if 'assets/article.css' not in src:
        return False    # 専用の見た目を持つ記事
    root = '../../'

    # 題とタグは記事の中の物を使う
    old = re.search(r'<!-- portal:head -->.*?<!-- /portal:head -->', src, re.S) or re.search(r'<header>.*?</header>', src, re.S)
    title = re.search(r'<h1[^>]*>(.*?)</h1>', old[0], re.S)[1].strip()
    src = src.replace(old[0], '@@HEAD@@', 1)
    top = re.search(r'\s*<div class="article-meta">(.*?)</div>', src, re.S)
    tags = re.findall(r'<span class="article-tag">(.*?)</span>', top[1] if top else old[0])
    if top:
        src = src.replace(top[0], '', 1)
    src = re.sub(r'\s*<img class="article-cover"[^>]*>', '', src)
    src = re.sub(r'\s*<div class="nav-links"><a href="\.\./\.\./">&larr; orange-wks</a></div>', '', src)
    src = re.sub(r'\s*<div class="bottom-nav"><a href="\.\./\.\./">&larr; orange-wks</a></div>', '', src)
    for name in ('toc-s', 'toc', 'next'):
        src = cut_block(name, src)
    if FONT_LINK not in src:
        src = re.sub(r'( *)(<link rel="stylesheet" href="\.\./\.\./assets/article\.css">)', rf'\1{FONT_LINK}\n\1\2', src, count=1)
    src = re.sub(r'<main(?: class="cols")?>', '<main class="cols">', src, count=1)

    # 見出しに id を付けて目次を作る
    start = src.index('<main class="cols">')
    end = src.index('</main>', start)
    body = src[start:end]
    level = 'h1' if len(re.findall(r'<h1\b', body)) >= 3 else 'h2'
    used = set(re.findall(r'\bid="([^"]*)"', body))
    toc = []

    def heading(m):
        attrs, inner = m[1], m[2]
        found = re.search(r'\bid="([^"]*)"', attrs)
        if found:
            hid = found[1]
        else:
            n = 1
            while f's{n}' in used:
                n += 1
            hid = f's{n}'
            used.add(hid)
            attrs += f' id="{hid}"'
        toc.append((hid, text_of(inner)))
        return f'<{level}{attrs}>{inner}</{level}>'

    body = re.sub(rf'<{level}\b([^>]*)>(.*?)</{level}>', heading, body, flags=re.S)
    if len(toc) >= 3:
        links = ''.join(f'<a href="#{h}">{t}</a>' for h, t in toc)
        if 'class="toc"' not in body:    # 本文に目次がある記事では、畳んだ目次を重ねない
            body = re.sub(r'(<div class="article-body">)', lambda m: m[1] + '\n' + block('toc-s', f'<details class="p-toc-s"><summary>目次</summary>{links}</details>'), body, count=1)
        body = body.rstrip() + '\n' + block('toc', f'<nav class="p-toc" aria-label="目次"><p>目次</p>{links}</nav>') + '\n'
        if 'assets/portal.js' not in src:
            end_tag = src.rindex('</body>')
            src = src[:end_tag] + f'<script src="{root}assets/portal.js"></script>\n' + src[end_tag:]

    chars = len(re.sub(r'\s', '', text_of(cut_block('toc', cut_block('toc-s', body)))))
    minutes = '' if a['_archive'] else f'<span>約 {max(1, round(chars / CHARS_PER_MIN))} 分</span>'
    tag_html = ''.join(f'<span class="article-tag">{t}</span>' for t in tags)
    cut_off = a['description'].rstrip().endswith(('...', '…'))    # 本文の頭を途中で切っただけの説明は出さない
    lede = '' if a['_archive'] or cut_off else f'<p class="lede">{esc(a["description"])}</p>'
    cover = a['_hero']
    cls = 'hero' + (' bright' if cover and a['_bright'] else '') if cover else 'hero plain'
    if len(text_of(title)) > 44:
        cls += ' long'
    head = (f'{bar(root, " on-hero" if cover else " on-orange")}\n'
            f'<header class="{cls}">{hero_image(a, root) if cover else ""}<div class="in"><div class="tx">'
            f'<p class="meta">{meta_line(a, minutes + tag_html)}</p><h1>{title}</h1>{lede}</div></div></header>')
    more = (f'\n<section class="wrap next"><h2 class="sec">次に読む</h2><div class="grid">'
            f'{"".join(card(b, root) for b in next_reads(a, articles))}</div></section>')

    out = src[:start] + body + '</main>\n' + block('next', more) + src[end + len('</main>'):]
    out = out.replace('@@HEAD@@', block('head', '\n' + head + '\n'), 1)
    if out != open(path, encoding='utf-8').read():
        with open(path, 'w', encoding='utf-8') as f:
            f.write(out)
    return True


def build():
    articles = load_articles()
    build_index(articles)
    build_archive(articles)
    n = sum(build_article(a, articles) for a in articles)
    count = {s: sum(a['_section'] == s for a in articles) for s in ('featured', 'recent', 'archive')}
    print(f"Built {count['featured']} featured + {count['recent']} recent + {count['archive']} archive")
    print(f'  -> index.html, archive.html, articles x {n}')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    build()
