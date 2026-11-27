"""Release-only artwork policy. Never mutate the source website's data/assets."""
import json
from pathlib import Path


PORTRAIT_DIR = Path(__file__).resolve().parent / 'portrait-art'


def is_photo(path):
    return any(s in str(path) for s in ('-references/', 'portraits-tv/', '-costume-reference-', 'xiaomi-tv-reference-'))


SCENES = {
    'arrival': 'hall-arrival-day-v01',
    'scholar': 'hall-scholar-chair-v04',
    'ordinary': 'hall-ordinary-day-v01',
    'guest-shiniang': 'hall-shiniang-day-v01',
    'hall-floor-night': 'hall-floor-night-v03',
    'hall-heartvoices': 'hall-heartvoices-day-v03',
    'hall-mother-mahjong': 'hall-mother-mahjong-v01',
    'guest-mother-emperor': 'guest-mother-emperor-v01',
    'guest-mother-truth': 'guest-mother-truth-v01',
    'women-wait-bai': 'women-wait-bai-night-v02',
    'women-feigned-illness': 'women-feigned-illness-day-v02',
    'yard-onion-apology': 'courtyard-onion-duo-v01',
    'yard-world-beautiful': 'courtyard-ep41-composed-v01',
}


def prepare_data(data, src, report_path):
    report = {'illustratedCharacters': [], 'newPortraits': [], 'nameplateCharacters': [], 'illustratedStories': [], 'removedPhotoAssets': []}
    for c in data['data/characters.json']:
        candidates = [c.get('image', ''), f"assets/{c['id']}-idle-unified-v03.webp"]
        art = next((p for p in candidates if p and not is_photo(p) and (src / p).is_file()), None)
        if (PORTRAIT_DIR / f"{c['id']}.webp").is_file():
            art = f"assets/portrait-art/{c['id']}.webp"
            report['newPortraits'].append(c['id'])
        if art:
            c['image'] = art
            c['portrait'] = {'image': art, 'alt': c['title'] + ' · 角色插画', 'kind': '角色插画', 'caption': c['title']}
            if c['id'] == 'jinyinerlao' and art.startswith('assets/portrait-art/'):
                c['portrait'].update(alt='金银二老 · 情节意象', kind='情节意象', caption='以毒虫与两道身影，表现这场来袭。')
            report['illustratedCharacters'].append(c['id'])
        else:
            c.pop('image', None)
            c.pop('portrait', None)
            report['nameplateCharacters'].append({'id': c['id'], 'name': c['title']})
        # Keep costume facts; the release renderer displays these without photos.
        for costume in c.get('costumes', []):
            for key in ('image', 'alt', 'caption', 'sourceNote'):
                costume.pop(key, None)

    def walk(value):
        if isinstance(value, list):
            for item in value:
                walk(item)
        elif isinstance(value, dict):
            if isinstance(value.get('text'), str):
                value['text'] = value['text'].replace('原剧截图就在下方。', '可以在场景中查看这一刻。')
            if 'sources' in value:
                value['sources'] = [s for s in value['sources'] if not any(word in s.get('label', '') for word in ('剧照来源', '照片来源'))]
            if 'referencePhotos' in value:
                value.pop('referencePhotos')
                scene = SCENES.get(value.get('id'))
                if scene:
                    image = 'assets/' + scene + '.webp'
                    assert (src / image).is_file(), image
                    value['illustrations'] = [{'image': image, 'name': value.get('title', ''), 'caption': '故事场景插画'}]
                    report['illustratedStories'].append(value['id'])
            for item in value.values():
                walk(item)
    walk(data)
    # Fail closed if a new photographic field is added upstream.
    assert not is_photo(json.dumps(data, ensure_ascii=False)), 'Unmapped photographic data reference'
    report['removedPhotoAssets'] = sorted(str(p.relative_to(src)) for p in (src / 'assets').rglob('*') if p.is_file() and is_photo(p))
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return data


def prepare_js(text):
    text = text.replace('故事·剧照', '故事详情')
    start = text.find('function costumesHTML(')
    end = text.find('function sceneContextHTML(', start)
    if start >= 0:
        assert end > start
        text = text[:start] + '''function costumesHTML(item){
 if(!item.costumes?.length)return '';
 return `<section class="costume-gallery"><h3>衣着与配饰</h3>${item.costumes.map(c=>`<article class="costume-entry"><h4>${escape(c.title)}</h4><dl>${c.details.map(d=>`<div><dt>${escape(d.label)}</dt><dd>${escape(d.text)}</dd></div>`).join('')}</dl></article>`).join('')}</section>`;
}
''' + text[end:]
    start = text.find('function referencePhotosHTML(')
    end = text.find('\nfunction ', start + 1)
    if start >= 0:
        assert end > start
        text = text[:start] + '''function referencePhotosHTML(item){return item.illustrations?.length?`<section class="memory-reference-gallery"><h3>故事画面</h3>${item.illustrations.map(p=>`<figure><img src="${escape(p.image)}" alt="${escape(p.name)} · 场景插画" loading="lazy"><figcaption>${escape(p.caption)}</figcaption></figure>`).join('')}</section>`:'';}
''' + text[end:]
    start = text.find('function heartvoicesDetail(')
    end = text.find('\nfunction ', start + 1)
    if start >= 0:
        assert end > start
        text = text[:start] + '''function heartvoicesDetail(item){return `<article class="sheet-body story-reading-pilot"><header class="story-reading-header"><span class="eyebrow">大堂往事 · 第61集</span><h2 id="panel-title">${escape(item.title)}</h2><p class="lead">${escape(item.summary)}</p></header>${referencePhotosHTML(item)}<div class="story-reading-body">${sections(item)}${relatedHTML(item)}${sourcesHTML(item)}</div></article>`;}
''' + text[end:]
    # Illustration captions must not imply photographic provenance.
    import re
    text = re.sub(r'<a class="portrait-source".*?</a>', '', text)
    return text
