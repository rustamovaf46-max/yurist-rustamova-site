"""Install one local opt-in Yandex Metrica runtime on Russian and translated HTML."""
from pathlib import Path
import hashlib
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
LANGS=('en','zh','ar')
LABELS={'ru':('Настройки аналитики и cookie','Политика обработки персональных данных','Согласие на аналитику'),
        'en':('Analytics and cookie settings','Data processing policy','Analytics consent'),
        'zh':('分析与 Cookie 设置','个人数据处理政策','分析同意书'),
        'ar':('إعدادات التحليلات وملفات تعريف الارتباط','سياسة معالجة البيانات الشخصية','الموافقة على التحليلات')}
ASSET_DIR=ROOT/'assets'
JS=ROOT/'analytics-consent.js'
CSS=ROOT/'analytics-consent.css'
def asset_name(source):
    return f'analytics-consent-v2.{source.suffix.lstrip(".")}'
def asset_href(source):
    return f'/assets/{asset_name(source)}?v='+hashlib.sha256(source.read_bytes()).hexdigest()[:12]
def generated_assets():
    return [(ASSET_DIR/asset_name(source),source.read_bytes()) for source in (JS,CSS)]
def block():
    return ('<!-- Analytics consent start -->\n'
            f'<link rel="stylesheet" id="analytics-consent-style" href="{asset_href(CSS)}">\n'
            f'<script defer id="analytics-consent-script" src="{asset_href(JS)}" data-metrika-id="113668938"></script>\n'
            '<!-- Analytics consent end -->\n')
def eligible(p):
    if p.name.startswith(('yandex_','google')): return False
    if re.fullmatch(r'zen_([A-Za-z0-9]{64})\.html',p.name): return False
    return True
def pages():
    return sorted([p for p in ROOT.glob('*.html') if eligible(p)]+
                  [p for lang in LANGS for p in (ROOT/lang).glob('*.html') if eligible(p)])
def translated_links(page,lang):
    prefix='/'+lang
    labels=LABELS[lang]
    # Replace old disclosures that explicitly lead to RU-only policy/consent.
    # Preserve links to other substantive RU sections (security, copyright).
    def sub(match):
        full, target=match.group(0),match.group(1)
        if 'data-original-policy' in full: return full
        if target.startswith('privacy-policy'):
            return f'<a href="{prefix}/privacy-policy.html{"#analytics" if target.endswith("#analytics") else ""}">{labels[1]}</a>'
        return f'<a href="{prefix}/analytics-consent.html">{labels[2]}</a>'
    return re.sub(r'<a\b[^>]*\bhref="(?:/|\.\./)?(privacy-policy\.html(?:#analytics)?|analytics-consent\.html)"[^>]*>[^<]*</a>',sub,page,flags=re.I)
def transform(old,name):
    lang=name.split('/')[0] if '/' in name else 'ru'
    if lang not in LABELS: raise ValueError(f'Unsupported language: {name}')
    new=re.sub(r'<!-- (?:Analytics consent|Localized analytics pilot) start -->.*?<!-- (?:Analytics consent|Localized analytics pilot) end -->\n?','',old,flags=re.S)
    # Legacy external tags (from early deployment) are replaced with versioned assets.
    new=re.sub(r'<link rel="stylesheet" href="/analytics-consent\.css\?[^"]*">\s*<script defer src="/analytics-consent\.js\?[^"]*" data-metrika-id="113668938"></script>\s*','',new)
    new=re.sub(r'<!-- Analytics preferences start -->.*?<!-- Analytics preferences end -->','',new,flags=re.S)
    # Avoid duplicate settings while keeping non-settings disclosure links.
    new=re.sub(r'<(?:div|p)\b[^>]*class="analytics-preferences"[^>]*>\s*<(?:a|button)\b[^>]*data-analytics-settings[^>]*>[^<]*</(?:a|button)>\s*</(?:div|p)>','',new,flags=re.I)
    new=re.sub(r'<(?:a|button)\b[^>]*data-analytics-settings[^>]*>[^<]*</(?:a|button)>','',new,flags=re.I)
    if lang!='ru':
        new=translated_links(new,lang)
    prefix='' if lang=='ru' else '/'+lang
    extra='' if lang=='ru' else f' · <a href="{prefix}/privacy-policy.html">{LABELS[lang][1]}</a> · <a href="{prefix}/analytics-consent.html">{LABELS[lang][2]}</a> · <a href="/privacy-policy.html" lang="ru" data-original-policy>Русский текст</a>'
    preference=f'<!-- Analytics preferences start --><div class="analytics-preferences"><a href="{prefix}/analytics-consent.html#settings" data-analytics-settings>{LABELS[lang][0]}</a>{extra}</div><!-- Analytics preferences end -->'
    if '<!-- Owner identity layout: start -->' in new:
        new=new.replace('<!-- Owner identity layout: start -->',block()+'<!-- Owner identity layout: start -->',1)
    else:
        new,count=re.subn(r'</head\s*>',lambda _:block()+'</head>',new,count=1,flags=re.I)
        if count!=1: raise ValueError(f'Missing head: {name}')
    if '<!-- Owner signature: start -->' in new:
        new=new.replace('<!-- Owner signature: start -->',preference+'<!-- Owner signature: start -->',1)
    else:
        new,count=re.subn(r'</footer\s*>',lambda _:preference+'</footer>',new,count=1,flags=re.I)
        if count!=1: raise ValueError(f'Missing footer: {name}')
    return new

def main():
    check='--check' in sys.argv
    missing=[]
    for p,value in generated_assets():
        if not p.exists() or p.read_bytes()!=value:
            missing.append(p.relative_to(ROOT).as_posix())
            if not check:p.write_bytes(value)
    for p in pages():
        name=p.relative_to(ROOT).as_posix()
        old=p.read_text(encoding='utf-8')
        new=transform(old,name)
        if new!=old:
            missing.append(name)
            if not check:p.write_text(new,encoding='utf-8')
    if check and missing: raise SystemExit('Consent installation required: '+', '.join(missing))
    print(('Require update: ' if check else 'Updated: ')+str(len(missing)))
if __name__=='__main__':main()
