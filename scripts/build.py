"""Build the offline-friendly travel guide from the preserved slide content."""
from pathlib import Path
import json
import re
import hashlib
from urllib.parse import quote, urlparse, parse_qs
from html import escape as e

ROOT = Path(__file__).resolve().parent.parent
slides = json.loads((ROOT / 'slides.json').read_text())
advisory = json.loads((ROOT / 'travel-advisory.json').read_text())
budget = json.loads((ROOT / 'budget.json').read_text())
# The budget page is generated here rather than taken from the slides; it sits after the checklist.
slides.insert(next(i for i,s in enumerate(slides) if s['number']==39)+1,{'number':41,'title':'旅行預算','paragraphs':['旅行預算',budget['note']]+[c['item'] for c in budget['costs']],'links':[]})
# Freely licensed Wikimedia Commons photos, keyed by sight name.
photos = json.loads((ROOT / 'sight-photos.json').read_text())
days = [s for s in slides if s['paragraphs'] and s['paragraphs'][0].startswith('DAY')]
FOOD_PAGES={9,13,18,22,29,35}
KIND_LABELS={'day':'每日行程','food':'美食','practical':'交通與準備','chapter':'旅程與城市'}
def page_kind(n):
    return 'day' if any(d['number']==n for d in days) else 'food' if n in FOOD_PAGES else 'practical' if n>=38 else 'chapter'

def filters(prefix):
    return '<div class="filter-tabs" role="group" aria-label="內容類型">'+''.join(f'<button type="button" data-{prefix}-kind="{kind}" aria-pressed="{str(kind=="all").lower()}">{label}</button>' for kind,label in [('all','全部'),('day','行程'),('food','美食'),('practical','交通準備')])+'</div>'

# Mobile shows one screen at a time; a city cover shares the screen of the day after it.
TABS=[('home',1,'首頁','<path d="M4 11.5 12 5l8 6.5V20h-5.5v-5h-5v5H4Z"/>'),('day',6,'行程','<rect x="4" y="6" width="16" height="14" rx="3"/><path d="M4 11h16M8.5 3.5V8m7-4.5V8"/>'),('map',2,'地圖','<path d="M12 21s7-6.5 7-11.5a7 7 0 0 0-14 0C5 14.5 12 21 12 21Z"/><circle cx="12" cy="9.5" r="2.5"/>'),('food',9,'美食','<path d="M4 12h16a8 8 0 0 1-5 7.5H9A8 8 0 0 1 4 12Zm5-3.5c-1.5-2 1.5-2.5 0-4.5m6 4.5c-1.5-2 1.5-2.5 0-4.5"/>'),('prep',39,'準備','<rect x="5" y="8" width="14" height="12" rx="3"/><path d="M9 8V4.5h6V8m-6 5.5 2.200 2.200 4-4"/>')]
FOOD_STRIP=[(9,'伊斯坦堡'),(13,'番紅花城'),(18,'卡帕多奇亞'),(22,'內姆魯特山'),(29,'地中海'),(35,'愛琴海')]
PREP_STRIP=[(39,'行前清單'),(41,'預算'),(38,'交通總表'),(40,'資料來源')]
REGIONS=[('istanbul','mosque',{5,6,7,8,9,36,37}),('safranbolu','house',{10,11,12,13}),('cappadocia','balloon',{14,15,16,17,18}),('nemrut','mountain',{19,20,21,22}),('coast','boat',{23,24,25,26,27,28,29}),('pamukkale','pools',{30,31}),('ephesus','column',{32,33,34,35})]
def region_of(n):
    return next(((key,icon) for key,icon,pages in REGIONS if n in pages),('trip',''))
def sticker(n):
    icon=region_of(n)[1]
    return f'<svg class="sticker" aria-hidden="true" focusable="false"><use href="#st-{icon}"/></svg>' if icon else ''
def screen_of(n):
    if n in {1,3,4}:return 'home',1
    if n==2:return 'map',2
    if n in FOOD_PAGES:return 'food',n
    if n>=38:return 'prep',n
    return 'day',min(d['number'] for d in days if d['number']>=n)

day_targets = {int(re.search(r'DAY (\d+)', s['paragraphs'][0])[1]): s['number'] for s in days}

def p(text):
    return f'<p>{e(text)}</p>'

def link(label, url, cls=''):
    return f'<a class="{cls}" href="{e(url, quote=True)}" target="_blank" rel="noopener noreferrer">{e(label)}<span class="sr-only">（另開分頁）</span></a>'

def maps(query, label='Google Maps', context=''):
    """Link to a named-place search, without claiming a verified address."""
    url='https://www.google.com/maps/search/?api=1&query='+quote(query)
    if query.startswith('Karaköy Güllüoğlu '):
        # Store link published on the restaurant's official contact page.
        url='https://goo.gl/maps/FVRjnF1j5tXco4Ma9'
    return f'<a class="map-link" href="{e(url,quote=True)}" target="_blank" rel="noopener noreferrer">{e(label)}<span class="sr-only">：{e(context or query)}（另開分頁）</span></a>'

STAY_AREAS={6:'Sultanahmet Istanbul',7:'Sultanahmet Istanbul',8:'Sultanahmet Istanbul',11:'Safranbolu old town',12:'Safranbolu',14:'Goreme',16:'Goreme',17:'Goreme',19:'Kahta',21:'Kahta',24:'Kaleici Antalya',26:'Kas Antalya',27:'Kas Antalya',28:'Oludeniz Fethiye',31:'Pamukkale village',32:'Selcuk',34:'Karakoy Galata Istanbul'}
CITY_QUERIES={'伊斯坦堡':'Istanbul','番紅花城':'Safranbolu','安卡拉':'Ankara','格雷梅':'Goreme','Kayseri':'Kayseri','Kahta':'Kahta','Adıyaman':'Adiyaman','安塔利亞':'Antalya','卡什':'Kas Antalya','費特希耶':'Fethiye','Ölüdeniz':'Oludeniz','代尼茲利':'Denizli','棉堡':'Pamukkale','塞爾丘克':'Selcuk','伊茲密爾機場':'Izmir Adnan Menderes Airport','伊茲密爾':'Izmir','希林傑':'Sirince'}

def place_query(text):
    for name in sorted(CITY_QUERIES,key=len,reverse=True):
        if name in text:return CITY_QUERIES[name]+' Turkey'
    return text+' Turkey'

def sight_photo(name):
    photo=photos.get(name)
    if not photo:return ''
    position=f' style="object-position:{photo["position"]}"' if 'position' in photo else ''
    return f'<a class="sight-photo" href="{e(photo["page"],quote=True)}" target="_blank" rel="noopener noreferrer"><img src="{e(photo["src"],quote=True)}" width="{photo["width"]}" height="{photo["height"]}" loading="lazy" decoding="async" alt="{e(photo.get('note',name),quote=True)}的照片"{position}><span class="sr-only">（看大圖，另開分頁）</span></a>'

def photo_credits():
    return '<details class="photo-credits"><summary>景點照片授權</summary><p>照片來自 Wikimedia Commons，顯示時裁切為縮圖。</p><ul>'+''.join(f'<li>{e(name)}：{link(photo["title"],photo["page"])}，{e(photo["artist"])}，'+(link(photo['license'],photo['license_url']) if photo['license_url'] else e(photo['license']))+'</li>' for name,photo in photos.items())+'</ul></details>'

def references(s, integrated=()):
    remaining=[item for item in s['links'] if item['url'] not in integrated]
    if not remaining: return ''
    return '<details class="references"><summary>照片與參考連結</summary><ul>'+''.join('<li>'+link(l['text'],l['url'])+'</li>' for l in remaining)+'</ul></details>'

def day_content(s):
    items=s['paragraphs']; scenic=items.index('景點介紹'); stay=items.index('今晚住宿')
    region_end=stay-(1 if items[stay-1]=='示意插圖' else 0)
    region=items[region_end-1]
    summary=items[2]
    mode,duration=re.match(r'交通\s*(.*?)\s*｜\s*預估\s*(.*)',summary).groups()
    body=f'<section class="travel-info" id="transport-{s["number"]}" tabindex="-1" aria-label="交通與時間"><h3>交通與時間</h3><dl class="transport-summary"><div><dt>交通方式</dt><dd>{e(mode)}</dd></div><div><dt>預估時間</dt><dd>{e(duration)}</dd></div></dl><ul class="travel-notes">'
    for note in items[3:scenic]:
        note_label=('航班' if note.startswith(('土航 TK','另一選擇 TK')) else '進城交通' if note.startswith('機場 → 舊城') else '路線方案' if note.startswith('方案') else '行程順序' if note.startswith(('順序：','路線：')) else '交通與提醒')
        body+=f'<li><span class="travel-note-label">{note_label}</span><span class="travel-note-text">{e(note)}</span></li>'
    body+='</ul></section>'
    body+='<section class="sights"><h3>這一天的行程</h3>'
    sights=items[scenic+1:region_end-1]
    integrated=set()
    for i in range(0,len(sights),2):
        source=next((item for item in s['links'] if item['text']==sights[i]),None)
        heading=e(sights[i])
        if source:integrated.add(source['url'])
        if not sights[i].startswith('關於'):
            source=next((l for l in s['links'] if l['text']==sights[i]),None)
            query=parse_qs(urlparse(source['url']).query).get('q',[sights[i]+' '+region])[0] if source else sights[i]+' '+region
            destination={'蘇丹艾哈邁德廣場夜景':'Sultanahmet Meydanı, Binbirdirek, Fatih, İstanbul, Türkiye'}.get(sights[i],query+' Turkey')
            heading=maps(destination,sights[i],'景點 Google Maps：'+sights[i])
        body+=f'<section class="sight">{sight_photo(sights[i])}<h4>{heading}</h4>'
        if i+1<len(sights):body+=p(sights[i+1])
        body+='</section>'
    stay_name=items[stay+1]
    stay_heading='今晚住宿' if s['number'] in STAY_AREAS else '過夜安排'
    stay_link=maps(STAY_AREAS[s['number']]+' Turkey',stay_name,'住宿區域 Google Maps：'+stay_name) if s['number'] in STAY_AREAS else e(stay_name)
    body+=f'</section><section class="stay" aria-label="{stay_heading}"><h3>{stay_heading}</h3><p>{stay_link}</p></section>'
    return region,body+references(s,integrated)

def rows(data, width):
    assert len(data)%width == 0, (len(data),width)
    return [data[i:i+width] for i in range(0,len(data),width)]

def content(s):
    n=s['number']; a=s['paragraphs']
    if n==2:
        stops=[('伊斯坦堡','DAY 01–03 · 18–19',6,240,111),('番紅花城','DAY 04–05',11,648,119),('安卡拉','DAY 06 · 途經',14,687,235),('卡帕多奇亞','DAY 06–09',14,805,342),('Kahta','DAY 09–10',21,903,457),('安塔利亞','DAY 11',24,454,593),('卡什','DAY 12–13',26,212,593),('死海 Ölüdeniz','DAY 14',28,97,510),('棉堡','DAY 15',31,138,414),('塞爾丘克','DAY 16–17',32,139,316)]
        pins=''.join(f'<a class="route-pin" href="#slide-{target}" style="left:{x/1217*100:.2f}%;top:{y/702*100:.2f}%" aria-label="{e(city)}，{e(day)}，閱讀行程"><span>{e(city)}</span></a>' for city,day,target,x,y in stops)
        cities=''.join(f'<li><a href="#slide-{target}"><span class="route-stop-number">{i:02d}</span><span><strong>{e(city)}</strong><small>{e(day)}</small></span><span aria-hidden="true">↗</span></a></li>' for i,(city,day,target,x,y) in enumerate(stops,1))
        illustration='<figure class="illustrated-route"><div class="route-map-visual"><a class="route-map-image" href="assets/turkey-route-map.webp" target="_blank" rel="noopener noreferrer" aria-label="開啟完整土耳其路線大圖"><img src="assets/turkey-route-map.webp" width="1217" height="702" loading="lazy" decoding="async" alt="土耳其十九日環線插畫：由伊斯坦堡出發，經番紅花城、安卡拉、卡帕多奇亞、Kahta，沿地中海與愛琴海返回；藍色海域與米白陸地上以紅色箭頭串連城市。"></a><nav class="route-map-pins" aria-label="地圖城市行程">'+pins+'</nav></div><figcaption><span>沿著紅色路線，走一圈土耳其</span><a href="assets/turkey-route-map.webp" target="_blank" rel="noopener noreferrer">開啟大圖 ↗</a></figcaption></figure><nav aria-label="沿途城市行程"><ol class="route-stops">'+cities+'</ol></nav>'
        body=illustration+p(a[1])+'<div class="stats"><span><strong>18</strong>晚住宿</span><span><strong>11</strong>段交通</span><span><strong>3</strong>次熱氣球機會</span></div><ol class="route-list">'
        for number,route,time in rows(a[11:],3):
            match=re.match(r'(.*?)（(.*?)）$',route)
            path,mode=match.groups() if match else (route,'計程車＋飛機')
            parts=path.split(' → ')
            origin,destination=parts[0],parts[-1]
            via='途經 '+' → '.join(parts[1:-1]) if len(parts)>2 else ''
            if number=='5':via='計程車至 Adıyaman 機場，再轉機'
            duration=time.replace('1h15','1 小時 15 分').replace('h',' 小時')
            body+=f'<li aria-label="{e(route)}，{e(duration)}"><span class="route-step" aria-hidden="true">{int(number):02d}</span><div class="route-leg"><div class="route-endpoints"><strong>{e(origin)}</strong><span class="route-direction" aria-hidden="true">→</span><strong>{e(destination)}</strong></div><div class="route-leg-meta"><span class="route-mode">{e(mode)}</span>'+(f'<span class="route-via">{e(via)}</span>' if via else '')+f'</div></div><span class="route-duration">{e(duration)}</span></li>'
        return body+'</ol>'
    if n==4:
        data=[t for t in a[1:] if t not in ['Day','日期','行程','住宿']]
        body='<ol class="overview">'
        for day,date,title,stay in rows(data,4):
            stay_label='返程' if int(day)==19 else '住宿'
            body+=f'<li data-region="{region_of(day_targets[int(day)])[0]}"><a href="#slide-{day_targets[int(day)]}"><span class="overview-date"><span class="overview-day">DAY {int(day):02d}</span><span>{e(date)}</span></span><span class="overview-detail"><strong>{e(title)}</strong><span class="overview-stay">{stay_label} · {e(stay)}</span></span><span class="overview-arrow" aria-hidden="true">→</span></a></li>'
        return body+'</ol>'
    if n in FOOD_PAGES:
        body='<div class="food-list">'
        for title,description,place in rows(a[3:-1],3):
            heading=e(title)
            if title not in ['必吃美食','必吃甜點','小提醒','旅館餐廳']:
                city={9:'Istanbul',13:'Safranbolu',18:'Uchisar Cappadocia' if '烏奇沙' in place else 'Goreme Cappadocia',22:'Kahta',29:'Antalya' if '安塔利亞' in place else 'Kas Antalya',35:place_query(place)}[n]
                heading=maps(title+' '+city+('' if 'Turkey' in city else ' Turkey'),title,'餐廳 Google Maps：'+title)
            body+=f'<section><h3>{heading}</h3>{p(description)}'+(f'<p class="place">地點 · {e(place)}</p>' if place!='—' else '')+'</section>'
        return body+'</div>'
    if n==38:
        body='<div class="transport-list">'
        for number,route,mode,time,schedule in rows(a[6:-1],5):
            body+=f'<section><h3>{e(route)}</h3><p class="transport-meta">{e(mode)} · {e(time)}</p>{p(schedule)}'
            points=route.split(' → ')
            body+='<div class="transport-maps">'+maps(place_query(points[0]),'出發地 Google Maps',points[0])+maps(place_query(points[-1]),'目的地 Google Maps',points[-1])+'</div></section>'
        return body+'</div>'+p(a[-1])
    if n==39:
        body=f'<section class="travel-advisory" id="travel-advisory" aria-labelledby="advisory-title"><div class="advisory-heading"><span class="advisory-level">{e(advisory["level"])}</span><h3 id="advisory-title">{e(advisory["title"])}</h3></div>{p(advisory["summary"])}<h4>調升原因</h4>{p(advisory["reason"])}<h4>旅行時留意</h4><ul>'+''.join(f'<li>{e(advisory[key])}</li>' for key in ['regions','documents','actions'])+f'</ul><p class="advisory-date">公告更新：<time datetime="{advisory["updated"]}">{advisory["updated"]}</time> · 查核：<time datetime="{advisory["checked"]}">{advisory["checked"]}</time></p><div class="advisory-links">'+link('外交部旅遊警示原文',advisory['source'])+link('旅外國人動態登錄',advisory['registration'])+'</div></section><div class="prep-list">'
        for number,title,text in rows(a[1:],3):body+=f'<section class="prep-item"><label><input class="prep-check" type="checkbox" data-key="prep-{number}"><span>{e(title)}</span></label>{p(text)}</section>'
        body+='<p id="prep-progress" role="status">已完成 0 / 4 項</p><button id="reset-prep" class="js-only">重設準備清單</button>'
        return body+'</div>'
    if n==41:
        symbols={'USD':'US$','EUR':'€','TRY':'TL '}
        rates=budget['rates'];people=budget['travellers']
        def amount(c):
            value=lambda x:f'{x:,.2f}'.rstrip('0').rstrip('.')
            return symbols[c['currency']]+value(c['low'])+('' if c['low']==c['high'] else '–'+value(c['high']))
        def known_total():
            # Same rule as app.js: group prices are split, and an either-or activity counts once.
            low=high=0;choices={}
            for c in budget['costs']:
                share=1/people if c.get('per_group') else 1
                pair=(c['low']*rates[c['currency']]*share,c['high']*rates[c['currency']]*share)
                if c.get('choice'):
                    seen=choices.get(c['choice']);choices[c['choice']]=(min(seen[0],pair[0]),max(seen[1],pair[1])) if seen else pair;continue
                low+=pair[0];high+=pair[1]
            for pair in choices.values():low+=pair[0];high+=pair[1]
            return low,high
        known=known_total()
        low=sum(x['low'] for x in budget['estimates'])+known[0];high=sum(x['high'] for x in budget['estimates'])+known[1]
        money=lambda x:f'NT$ {round(x,-3):,.0f}'
        body=f'<div class="budget-total" id="budget-total" role="status" aria-live="polite"><span>每人預估</span><strong>{money(low)}–{money(high)[4:]}</strong><small>{people} 人合計約 {money(low*people)}–{money(high*people)[4:]}</small></div>'
        body+=p(budget['note'])
        body+='<h3>機票、住宿與餐飲（每人）</h3><ul class="known-costs budget-estimates">'
        for x in budget['estimates']:
            body+=f'<li><div><strong>{e(x["item"])}</strong><small>{e(x["basis"])}</small></div><span class="cost-amount">NT$ {x["low"]:,}–{x["high"]:,}</span></li>'
        body+=f'<li><div><strong>行程裡的活動與車票</strong><small>下方 11 項換算台幣，包車由 {people} 人分攤，滑翔傘與遊船二選一</small></div><span class="cost-amount" id="known-sum">NT$ {round(known[0]):,}–{round(known[1]):,}</span></li></ul>'
        body+='<h3>行程裡已知的費用</h3><ul class="known-costs">'
        for c in budget['costs']:
            body+=f'<li><div><a href="#slide-{c["slide"]}">{e(c["item"])}</a><small>{e(c["detail"])}</small></div><span class="cost-amount">{e(amount(c))}<small>{e(c["unit"])}</small></span></li>'
        body+='</ul><div class="budget-tool js-only" data-costs="'+e(json.dumps(budget['costs'],ensure_ascii=False),quote=True)+'" data-estimates="'+e(json.dumps(budget['estimates'],ensure_ascii=False),quote=True)+'">'
        body+=f'<h3>調整人數與匯率</h3><p class="budget-help">預設為 {people} 人同行、{rates["checked"]} 的匯率（{e(rates["basis"])}）。修改後總額會重算，只存在這個瀏覽器。</p><div class="budget-fields">'
        body+=f'<label>人數<input type="number" inputmode="numeric" min="1" max="20" step="1" value="{people}" data-default="{people}" data-budget="people"></label>'
        body+=''.join(f'<label>1 {label} =<span><input type="number" inputmode="decimal" min="0" step="0.001" value="{rates[code]}" data-default="{rates[code]}" data-budget="rate-{code}"> 元</span></label>' for code,label in [('USD','美元'),('EUR','歐元'),('TRY','里拉')])
        body+='</div><button id="reset-budget" type="button">恢復預設</button></div>'
        return body
    if n==40:
        return '<ul class="source-list">'+''.join('<li>'+link(l['text'],l['url'])+'</li>' for l in s['links'])+'</ul>'+p('每日行程下方的「照片與參考連結」可查看實景搜尋，原始簡報請由右上角連結開啟。')+photo_credits()
    return ''.join(p(t) for t in a)

sections=[]
for s in slides:
    n=s['number']; a=s['paragraphs']; is_day=s in days; cover=not a
    search=' '.join([s['title']]+a+(list(advisory.values()) if n==39 else []))
    tab,screen=screen_of(n)
    attrs=f'id="slide-{n}" data-tab="{tab}" data-screen="{screen}" data-region="{region_of(n)[0]}" class="slide {"on-screen " if tab=="home" else ""}{"day" if is_day else "chapter" if cover else "reference-page"}" aria-labelledby="title-{n}" tabindex="-1" data-kind="{page_kind(n)}" data-kind-label="{KIND_LABELS[page_kind(n)]}" data-search="{e(search,quote=True)}"'
    if n==1:
        sections.append(f'<article {attrs}><div class="hero-art"><img src="assets/rabbit-trip.svg" alt="穿著橘色衣服的小白兔帶著藍色行李箱，準備熱氣球旅行" width="900" height="600" fetchpriority="high"></div><div class="hero-copy"><p class="eyebrow">9/24 — 10/12</p><h1 id="title-1">土耳其環線<br>19 天的小旅行</h1><p>從伊斯坦堡的老街，到卡帕多奇亞的天空，沿著地中海，一路走回愛琴海。</p><a class="primary" href="#slide-4">查看 19 天行程</a><a class="secondary" href="#slide-6">從第一天開始</a></div></article>')
        continue
    if is_day:
        region,body=day_content(s); title='台北 → 伊斯坦堡' if n==6 else a[1]
        head=f'<p class="day-label">{e(a[0])}<span>{e(region)}</span></p><h2 id="title-{n}">{e(title)}</h2>{sticker(n)}'
    elif cover:
        head=f'<p class="eyebrow">旅途風景</p><h2 id="title-{n}">{e(s["title"])}</h2>{sticker(n)}'
        body='<p class="chapter-summary">9/24–10/12 · 19 天、18 晚，順時針環遊土耳其。</p>' if n==3 else ''
    else:
        head=f'<p class="eyebrow">旅行手帖</p><h2 id="title-{n}">{e(s["title"])}</h2>{sticker(n)}'; body=content(s)
    tools=''
    if is_day:
        index=days.index(s)
        food=9 if n<=8 else 13 if n<=14 else 18 if n<=19 else 22 if n<=21 else 29 if n<=28 else 35 if n<=34 else 9
        tools=f'<nav class="day-shortcuts" aria-label="當日快速導覽"><a href="#transport-{n}">交通資訊</a><a href="#slide-{food}">當地美食</a><a href="#slide-4">行程總覽</a></nav>'
        previous=f'<a rel="prev" href="#slide-{days[index-1]["number"]}">前一天 · DAY {index:02d}</a>' if index else '<a href="#slide-4">行程總覽</a>'
        following=f'<a rel="next" href="#slide-{days[index+1]["number"]}">下一天 · DAY {index+2:02d}</a>' if index<len(days)-1 else '<a href="#slide-39">行前準備</a>'
        body+=f'<nav class="day-pagination" aria-label="第 {index+1} 天前後行程">{previous}{following}</nav>'
    sections.append(f'<article {attrs}><div class="slide-heading">{head}</div>{tools}{body}</article>')

nav=[(1,'旅程封面'),(4,'19 天行程總覽'),(5,'伊斯坦堡'),(10,'番紅花城'),(15,'卡帕多奇亞'),(20,'內姆魯特山'),(23,'地中海海岸'),(30,'棉堡與以弗所'),(36,'回到伊斯坦堡'),(38,'交通總表'),(39,'行前準備'),(41,'旅行預算'),(40,'資料來源')]
menu='<div class="menu-group"><div class="menu-overview">'+''.join(f'<a data-menu-item data-kind="chapter" href="#slide-{n}">{e(label)}</a>' for n,label in [(1,'旅程首頁'),(2,'路線地圖'),(4,'19 天總覽')])+'</div></div><section class="menu-group"><h3 id="menu-days">每日行程</h3><ol class="menu-days">'
for day in days:
    number=int(re.search(r'DAY (\d+)',day['paragraphs'][0])[1])
    date=re.sub(r'^DAY \d+\s*','',day['paragraphs'][0])
    title='台北 → 伊斯坦堡' if day['number']==6 else day['paragraphs'][1]
    menu+=f'<li><a data-menu-item data-kind="day" href="#slide-{day["number"]}"><span class="menu-day-number">{number:02d}</span><span><small>{e(date)}</small><strong>{e(title)}</strong></span></a></li>'
menu+='</ol></section><section class="menu-group"><h3>城市・美食・實用資料</h3><div class="menu-places">'+''.join(f'<a data-menu-item data-kind="{page_kind(x["number"])}" href="#slide-{x["number"]}">{e(x["title"])}</a>' for x in slides[4:] if x not in days)+'</div></section>'
# All 40 pages, including the image-only overview, remain reachable.
menu+='<a data-menu-item data-kind="chapter" class="menu-extra" href="#slide-3">旅程總覽</a>'
def day_chip(day):
    date,weekday=re.search(r'(\d+/\d+)（(.)）',day['paragraphs'][0]).groups()
    number=re.search(r'DAY (\d+)',day['paragraphs'][0])[1]
    n=day['number']
    return f'<a href="#slide-{n}" data-region="{region_of(n)[0]}" aria-label="第 {int(number)} 天，{date} 星期{weekday}"><small>{weekday}</small><b>{date}</b></a>'
strips='<nav class="app-strip day-strip" data-strip="day" aria-label="選擇日期" hidden>'+''.join(day_chip(d) for d in days)+'</nav>'
for key,label,items in [('food','選擇美食城市',FOOD_STRIP),('prep','選擇準備資料',PREP_STRIP)]:
    strips+=f'<nav class="app-strip" data-strip="{key}" aria-label="{label}" hidden>'+''.join(f'<a href="#slide-{n}">{text}</a>' for n,text in items)+'</nav>'
tabbar='<nav class="app-tabs js-only" aria-label="主要分頁">'+''.join(f'<a href="#slide-{n}" data-app-tab="{key}"'+(' aria-current="page"' if key=='home' else '')+f'><svg viewBox="0 0 24 24" aria-hidden="true">{icon}</svg><span>{label}</span></a>' for key,n,label,icon in TABS)+'</nav>'
sticker_sheet=(ROOT/'assets/stickers.svg').read_text().strip()
html='''<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="theme-color" content="#f1f6f8"><meta name="description" content="土耳其 19 天自由行，手機也能輕鬆閱讀的每日行程、交通、住宿與美食手帖。"><meta property="og:title" content="土耳其環線 · 旅行手帖"><meta property="og:description" content="19 天自由行：每日交通、景點、住宿與美食"><meta property="og:type" content="website"><link rel="canonical" href="https://nibbles724bot.github.io/TravelTurkey/"><meta name="color-scheme" content="light"><meta name="format-detection" content="telephone=no"><link rel="manifest" href="manifest.webmanifest"><link rel="apple-touch-icon" href="assets/icon-180.png"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="土耳其手帖"><meta name="apple-mobile-web-app-status-bar-style" content="default"><link rel="icon" href="assets/favicon.svg" type="image/svg+xml"><title>土耳其環線 · 旅行手帖</title><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Chiron+GoRound+TC:wght@400..800&amp;display=swap"><link rel="stylesheet" href="style.css"><script>document.documentElement.classList.add("js")</script><script src="guide-core.js" defer onerror="document.documentElement.classList.remove('js')"></script><script src="app.js" defer onerror="document.documentElement.classList.remove('js')"></script></head><body>'''+sticker_sheet+'''<a class="skip" href="#journey">跳至行程</a><div class="reading-progress" aria-hidden="true"><span id="reading-progress"></span></div><header><a class="brand" href="#slide-1">TÜRKİYE <span>土耳其旅行</span></a><a class="source" href="https://docs.google.com/presentation/d/1R3rRgthyyVZKir0g0Ztm9C8AtsBktX26/edit" target="_blank" rel="noopener noreferrer">原始簡報<span class="sr-only">（另開分頁）</span></a></header><div class="mobile-toolbar js-only"><button id="jump-toggle" type="button" aria-expanded="false" aria-haspopup="dialog" aria-controls="trip-menu"><span class="jump-copy"><span id="jump-label">選擇行程</span><strong id="jump-subtitle">19 天土耳其旅行</strong></span><svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true"><path d="m5 7 5 5 5-5" fill="none" stroke="currentColor" stroke-width="1.7"/></svg></button><button id="search-toggle" aria-expanded="false" aria-controls="guide-nav"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><circle cx="10" cy="10" r="6" fill="none" stroke="currentColor" stroke-width="1.7"/><path d="m15 15 5 5" stroke="currentColor" stroke-width="1.7"/></svg><span>搜尋</span></button>'''+strips+'''</div><dialog id="trip-menu" aria-labelledby="menu-title" aria-describedby="menu-help"><div class="menu-header"><div><p class="eyebrow">TÜRKİYE</p><h2 id="menu-title">今天想看哪一天？</h2><p id="menu-help" class="sr-only">可搜尋日期、城市或美食。按 Escape 關閉，選擇行程後會直接跳轉。</p></div><button id="close-menu" aria-label="關閉行程目錄">關閉</button></div><div class="menu-controls"><label class="sr-only" for="menu-search">搜尋行程目錄</label><div class="search-row"><input id="menu-search" type="search" maxlength="120" placeholder="找日期、城市或美食" autocomplete="off" enterkeyhint="search"><button id="menu-clear" type="button" aria-label="清除目錄搜尋">清除</button></div>'''+filters("menu")+'''<p id="menu-count" role="status" aria-live="polite">41 個章節</p></div><div class="menu-body">'''+menu+'''<div id="menu-empty" hidden><p>沒有符合的章節</p><button id="menu-reset" type="button">顯示全部章節</button></div></div></dialog><div class="layout"><aside id="guide-nav" aria-label="行程導覽"><div class="sidebar-title"><p class="eyebrow">旅行手帖</p><p class="sidebar-heading">19 天，<br>繞一圈土耳其。</p></div><div class="search-tools js-only"><button id="desktop-menu" type="button" aria-haspopup="dialog" aria-controls="trip-menu" aria-expanded="false">行程目錄</button><button id="font-toggle" aria-pressed="false">放大文字</button></div><div class="search-ui js-only"><label for="search">搜尋城市、景點或交通</label><div class="search-row"><input id="search" type="search" maxlength="120" placeholder="例如：格雷梅、獨木舟" autocomplete="off" enterkeyhint="search" aria-describedby="result"><button id="clear-search" aria-label="清除搜尋">清除</button></div>'''+filters('search')+'''<div id="search-suggestions" class="suggestions" aria-label="常用搜尋"><button type="button" data-query="熱氣球">熱氣球</button><button type="button" data-query="機場">機場</button><button type="button" data-query="棉堡">棉堡</button></div><p id="result" role="status" aria-live="polite" aria-atomic="true">19 天行程・美食・交通準備</p><ol id="search-results" aria-label="搜尋結果" tabindex="-1" hidden></ol></div><nav aria-label="章節">'''+''.join(f'<a href="#slide-{n}">{e(t)}</a>' for n,t in nav)+'''</nav></aside><div id="search-backdrop" hidden></div><main id="journey" tabindex="-1"><div id="resume" class="resume" hidden><p id="resume-label"></p><a id="resume-link" href="#slide-1">繼續閱讀</a><button id="dismiss-resume" aria-label="關閉繼續閱讀提示">關閉</button></div>'''+''.join(sections)+'''<div id="empty" hidden><h2>找不到符合的行程</h2><p>試試城市、景點或交通方式，或清除搜尋看完整旅程。</p><button id="reset-search">顯示全部行程</button></div><footer>依原始 Google Slides 完整轉製 · 40 頁<br>班次、票價與入境資訊保留原稿內容及資料年份，請由參考連結確認出發時資訊。<a href="#slide-1">回到旅程開頭</a></footer></main></div>'''+tabbar+'''<div id="notice" class="notice" role="status" aria-live="polite"></div><button id="back-top" class="js-only" hidden aria-label="回到頁首">頂端</button><noscript><p class="noscript-note">可直接閱讀全部行程；使用瀏覽器「在頁面中尋找」搜尋內容。</p></noscript></body></html>'''
# Readable addresses: #day-07 for each day and #budget; an empty alias anchor keeps them working without JavaScript.
ALIASES={d['number']:'day-'+re.search(r'DAY (\d+)',d['paragraphs'][0])[1] for d in days}|{41:'budget'}
html=re.sub(r'href="#slide-(\d+)"',lambda m:f'href="#{ALIASES.get(int(m[1]),"slide-"+m[1])}"',html)
for n,alias in ALIASES.items():
    html=html.replace(f'<article id="slide-{n}" ',f'<article id="slide-{n}" data-anchor="{alias}" ',1)
    html=re.sub(rf'(<article id="slide-{n}" [^>]*>)',lambda m:m[1]+f'<span id="{alias}" class="anchor-alias"></span>',html,count=1)
for asset in ['style.css', 'guide-core.js', 'app.js', 'assets/favicon.svg', 'assets/rabbit-trip.svg', 'assets/turkey-route-map.webp']:
    version=hashlib.sha256((ROOT/asset).read_bytes()).hexdigest()[:10]
    html=html.replace(f'"{asset}"', f'"{asset}?v={version}"')
html=re.sub(r'<button(?![^>]*\btype=)', '<button type="button"', html)
(ROOT/'index.html').write_text(html.replace('><', '>\n<')+'\n')
print(f'Built {len(slides)} pages and {len(days)} readable day itineraries.')
