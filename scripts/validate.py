"""Check generated guide structure, preserved source content and local assets."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, parse_qs
import json
import re
import hashlib

ROOT = Path(__file__).resolve().parent.parent
class Guide(HTMLParser):
    def __init__(self):
        super().__init__();self.ids=[];self.links=[];self.assets=[];self.text=[];self.options=[];self.days=0;self.originals=0;self.nodes=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);self.nodes.append((tag,a))
        if 'id' in a:self.ids.append(a['id'])
        if tag=='a':self.links.append(a.get('href',''))
        if tag=='a' and a.get('href','').startswith('#slide-') and a['href'][1:] not in self.options:self.options.append(a['href'][1:])
        if tag=='article' and 'day' in a.get('class','').split():self.days+=1
        if tag=='details' and 'original' in a.get('class','').split():self.originals+=1
        if tag in ['img','script','link']:
            asset=a.get('src') or a.get('href')
            if asset and not asset.startswith(('http','data:')):self.assets.append(urlsplit(asset).path)
        if tag=='source':self.assets.extend(item.strip().split()[0] for item in a['srcset'].split(','))
    def handle_data(self,text):self.text.append(text)

guide=Guide();guide.feed((ROOT/'index.html').read_text())
slides=json.loads((ROOT/'slides.json').read_text());text=''.join(guide.text)
assert len(guide.ids)==len(set(guide.ids)), 'Duplicate IDs'
assert all(href[1:] in guide.ids for href in guide.links if href.startswith('#')), 'Broken internal links'
assert {f'slide-{i}' for i in range(1,41)}<=set(guide.ids)
aliases={a['data-anchor']:a['id'] for t,a in guide.nodes if t=='article' and 'data-anchor' in a}
resolve=lambda href:aliases.get(href[1:],href[1:])
assert len(aliases)==20 and aliases['day-01']=='slide-6' and aliases['budget']=='slide-41'
assert all(alias in guide.ids for alias in aliases)
targets={resolve(h) for h in guide.links if h.startswith('#') and resolve(h).startswith('slide-')}
assert {f'slide-{i}' for i in range(1,42)}==targets, 'Incomplete jump menu'
assert not any(h=='#'+aliases_id for h in guide.links for aliases_id in aliases.values()), 'Days must link to their readable address'
assert guide.days==19 and guide.originals==0
for asset in guide.assets:assert (ROOT/asset).is_file(),f'Missing asset: {asset}'
for slide in slides:
    for source in slide['links']:
        # Matching daily sight references are replaced by one Maps title link.
        replaced=slide['paragraphs'] and slide['paragraphs'][0].startswith('DAY') and source['text'] in slide['paragraphs']
        if not replaced:assert source['url'] in guide.links,source['url']
    if slide['paragraphs'] and slide['paragraphs'][0].startswith('DAY'):
        mode,duration=re.match(r'交通\s*(.*?)\s*｜\s*預估\s*(.*)',slide['paragraphs'][2]).groups()
        assert mode in text and duration in text
        for paragraph in slide['paragraphs'][3:]:
            if paragraph in ['示意插圖','景點介紹'] or paragraph.startswith('看實景照片'):continue
            assert paragraph in text,(slide['number'],paragraph)
for file in ['app.js','style.css','guide-core.js']:
    assert re.search(rf'{re.escape(file)}\?v=[a-f0-9]{{10}}',(ROOT/'index.html').read_text())
assert len(re.findall('class="transport-summary"',(ROOT/'index.html').read_text()))==19
assert len(re.findall('class="travel-notes"',(ROOT/'index.html').read_text()))==19
assert 'Miffy' in (ROOT/'IMPROVEMENTS.md').read_text()
assert len(re.findall(r'^\d+\. ',(ROOT/'IMPROVEMENTS.md').read_text(),re.M))==30
print('Validated 41 pages, 19 days, no slide thumbnails, source references and merged sight map links, all directory targets and local assets, 30 improvements.')

map_links=[url for url in guide.links if url.startswith('https://www.google.com/maps/search/')]
assert len(map_links)==114
assert 'https://goo.gl/maps/FVRjnF1j5tXco4Ma9' in guide.links
for url in map_links:
    query=parse_qs(urlsplit(url).query)
    assert query.get('api')==['1'] and query.get('query'),url
assert any('Sultanahmet Köftecisi' in parse_qs(urlsplit(url).query)['query'][0] for url in map_links)
assert any(parse_qs(urlsplit(url).query)['query'][0]=='Karakoy Galata Istanbul Turkey' for url in map_links)
print(f'Validated {len(map_links)} Google Maps search links, including restaurants, lodging areas, cities and transport endpoints.')

markup=(ROOT/'index.html').read_text()
photos=json.loads((ROOT/'sight-photos.json').read_text())
sight_names=[re.sub(r'<span class="sr-only">.*?</span>|<[^>]+>|\n','',h,flags=re.S).strip() for h in re.findall(r'<section class="sight">.*?<h4>(.*?)</h4>',markup,re.S)]
assert {name for name in sight_names if not name.startswith('關於')}==set(photos),'Every sight needs exactly one photo'
for name,photo in photos.items():
    assert photo['src'].startswith('https://') and photo['artist'] and photo['license'] and photo['page'] in guide.links,name
assert markup.count('class="sight-photo"')==len(photos)
assert markup.count('<img ')==2+len(photos) and 'assets/slides/' not in markup
assert '<select' not in markup and 'id="trip-menu"' in markup
assert 'save-day' not in markup and 'share-day' not in markup and 'saved-toggle' not in markup
assert markup.count('https://docs.google.com/presentation/d/1R3rRgthyyVZKir0g0Ztm9C8AtsBktX26/edit')==1
print('Verified custom directory, split transport summaries, removed collection/share controls and slide thumbnails.')

# Verify generated controls, fallback paths, version accuracy and payload budget.
for tag,attrs in guide.nodes:
    for attribute in ['aria-controls','aria-labelledby','aria-describedby']:
        for identifier in attrs.get(attribute,'').split():assert identifier in guide.ids,(attribute,identifier)
    if tag=='button':assert attrs.get('type')=='button'
    if tag=='a' and attrs.get('target')=='_blank':assert {'noopener','noreferrer'}<=set(attrs.get('rel','').split())
    if tag=='article':assert attrs.get('data-kind') in {'chapter','day','food','practical'}
    if tag=='img':assert attrs.get('alt') and attrs.get('width') and attrs.get('height')
menu_targets=[attrs['href'] for tag,attrs in guide.nodes if tag=='a' and 'data-menu-item' in attrs]
assert len(menu_targets)==41 and len(set(menu_targets))==41
assert {attrs['data-search-kind'] for tag,attrs in guide.nodes if 'data-search-kind' in attrs}=={'all','day','food','practical'}
assert {attrs['data-menu-kind'] for tag,attrs in guide.nodes if 'data-menu-kind' in attrs}=={'all','day','food','practical'}
for asset in ['style.css','app.js','guide-core.js','assets/favicon.svg','assets/rabbit-trip.svg','assets/turkey-route-map.webp']:
    version=hashlib.sha256((ROOT/asset).read_bytes()).hexdigest()[:10]
    assert f'{asset}?v={version}' in markup,asset
assert len(re.findall(r'^\d+\. ',(ROOT/'OPTIMIZATIONS-50.md').read_text(),re.M))==50
assert 'onerror="document.documentElement.classList.remove' in markup
assert 'id="print-guide"' not in markup and 'class="permalink"' not in markup
assert '行程可直接閱讀。' not in markup
payload_files={'index.html','style.css','app.js','guide-core.js','assets/rabbit-trip.svg','assets/favicon.svg'}
payload=sum((ROOT/asset).stat().st_size for asset in payload_files)
# Raw size; Pages serves it gzipped (about a fifth). Raised from 300 KiB for sight photos and the budget page.
assert payload<340*1024,f'Initial payload over budget: {payload}'
print(f'Verified 50 improvements, ARIA targets, 41 unique directory items, exact asset versions and {payload/1024:.1f} KiB initial payload.')

assert markup.count('class="route-pin"')==10
assert 'class="route-stops"' in markup
assert 'loading="lazy" decoding="async"' in markup

# The first-night square must use its place name, not the source image search.
assert any(parse_qs(urlsplit(url).query)['query'][0]=='Sultanahmet Meydanı, Binbirdirek, Fatih, İstanbul, Türkiye' for url in map_links)
assert not any('Sultanahmet Square night' in parse_qs(urlsplit(url).query)['query'][0] for url in map_links)

assert '沿途城市 Google Maps' not in markup

assert not re.search(r'</h4>\s*<a class="map-link"',markup)
assert re.search(r'<h4>\s*<a class="map-link"[^>]*>蘇丹艾哈邁德廣場夜景',markup)

assert markup.count('class="route-step"')==11
assert markup.count('class="route-duration"')==11

# Advisory is dated, sourced, region-specific and searchable.
advisory=json.loads((ROOT/'travel-advisory.json').read_text())
assert advisory['source'] in guide.links and advisory['registration'] in guide.links
assert 'travel-advisory' in guide.ids and 'advisory-title' in guide.ids
for key in ['title','summary','reason','regions','documents','actions']:assert advisory[key] in text
assert any(tag=='article' and attrs.get('id')=='slide-39' and advisory['title'] in attrs.get('data-search','') for tag,attrs in guide.nodes)

# App screens: every page belongs to exactly one screen that a tab, strip or the home list can open.
articles={attrs['id']:attrs for tag,attrs in guide.nodes if tag=='article'}
assert {a['data-tab'] for a in articles.values()}=={'home','day','map','food','prep'}
assert all(f"slide-{a['data-screen']}" in articles for a in articles.values())
assert [i for i,a in articles.items() if 'on-screen' in a['class'].split()]==['slide-1','slide-3','slide-4']
day_strip=markup.split('data-strip="day"')[1].split('</nav>')[0]
assert [aliases[a] for a in re.findall(r'href="#(day-\d+)"',day_strip)]==[i for i,a in articles.items() if 'day' in a['class'].split()]
assert markup.count('data-app-tab=')==5
manifest=json.loads((ROOT/'manifest.webmanifest').read_text())
for icon in manifest['icons']:assert (ROOT/icon['src']).is_file(),icon['src']
for target in re.findall(r'<use href="#([\w-]+)"',markup):assert target in guide.ids,target
