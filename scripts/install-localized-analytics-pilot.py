"""Install opt-in, no-session-replay Metrica on the six localized pilot pages."""
import json,re,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
check='--check' in sys.argv
def read(path):
    return (root/path).read_text(encoding='utf-8')
langs={
'en': ['Analytics settings', 'Optional website analytics', 'If you allow it, Yandex Metrica sets cookies and measures page visits and clicks on the phone and MAX links. Session recordings are off on this page. You can withdraw consent at any time using Analytics settings.', 'Allow analytics', 'Continue without analytics', 'Analytics is on.', 'Analytics is off.', 'Full consent text (Russian)'],
'ar': ['إعدادات التحليلات', 'تحليلات الموقع الاختيارية', 'إذا وافقت، تستخدم خدمة ياندكس متريكا ملفات تعريف الارتباط لقياس زيارات الصفحات والنقر على رابطَي الهاتف وMAX. تسجيل الجلسات معطّل في هذه الصفحة. يمكنك سحب موافقتك في أي وقت من إعدادات التحليلات.', 'السماح بالتحليلات', 'المتابعة دون تحليلات', 'التحليلات مفعّلة.', 'التحليلات معطّلة.', 'نص الموافقة الكامل (بالروسية)']
}
paths={'en':['opredelenie-mesta-zhitelstva-rebenka-cherez-sud','alimenty-v-tverdoy-denezhnoy-summe','obyazatelnaya-dolya-v-nasledstve','semeynye-spory-yurist-moskva','nasledstvennye-spory-yurist-moskva'],'ar':['voennye-spory-vyplaty-semyam-moskva']}
base=read('analytics-consent.js')
base=base.replace("var VERSION = '2026-10-18-webvisor'","var VERSION = 'localized-contact-pilot-v1'").replace("var KEY = 'rustamova_analytics_consent_v1';","var KEY = 'rustamova_localized_analytics_consent_v1';\n  var LEGACY = 'rustamova_analytics_consent_v1';")
base=base.replace("var choice = readChoice();","var choice = readChoice() || priorReject();")
base=base.replace("  function readChoice() {","  function priorReject() {\n    try {\n      var old = JSON.parse(window.localStorage.getItem(LEGACY));\n      if (old && old.choice === 'rejected') return 'rejected';\n    } catch (_) {}\n    return null;\n  }\n\n  function readChoice() {")
base=base.replace("clickmap:true,webvisor:true,trackLinks:true","clickmap:false,webvisor:false,trackLinks:false")
base=base.replace("if (event.key !== KEY && event.key !== null) return;\n      choice = readChoice();","if (event.key === LEGACY && priorReject()) { choose('rejected'); return; }\n      if (event.key !== KEY && event.key !== null) return;\n      choice = readChoice() || priorReject();")
css=read('analytics-consent.css')
for lang,slugs in paths.items():
    label,title,body,yes,no,on,off,policy=langs[lang]
    js=base.replace("'Аналитика и Вебвизор включены.'",json.dumps(on,ensure_ascii=False)).replace("'Аналитика и Вебвизор выключены.'",json.dumps(off,ensure_ascii=False)).replace("'Настройки аналитики и Вебвизора'",json.dumps(label,ensure_ascii=False))
    ui=f'<p><strong>{title}</strong></p><p>{body} <a href="/analytics-consent.html#localized-pilot" lang="ru">{policy}</a>.</p><div class="analytics-consent__actions"><button type="button" data-analytics-accept>{yes}</button><button type="button" data-analytics-reject>{no}</button></div>'
    js,n=re.subn(r"    panel\.innerHTML = .*?;\n    panel\.hidden",lambda _: "    panel.innerHTML = "+json.dumps(ui,ensure_ascii=False)+";\n    panel.hidden",js,flags=re.S)
    assert n==1 and 'webvisor:false' in js
    js=js.replace("    panel.setAttribute('role','region');",f"    panel.setAttribute('role','region');\n    panel.setAttribute('dir','{'rtl' if lang=='ar' else 'ltr'}');")
    block='<!-- Localized analytics pilot start -->\n<style id="analytics-consent-style">'+css+'</style>\n<script id="analytics-consent-script">'+js+'</script>\n<!-- Localized analytics pilot end -->\n'
    preference=f'<div class="analytics-preferences"><button type="button" data-analytics-settings>{label}</button></div>'
    for slug in slugs:
        target=root/lang/(slug+'.html')
        old=target.read_text(encoding='utf-8')
        page=re.sub(r'<!-- Localized analytics pilot start -->.*?<!-- Localized analytics pilot end -->\n?', '', old, count=1, flags=re.S)
        assert '113668938' not in page, f'Unexpected existing counter: {target}'
        page,n=re.subn(r'</head\s*>',lambda _:block+'</head>',page,count=1,flags=re.I)
        assert n==1
        if not re.search(r'<button[^>]+data-analytics-settings',page):
            page,n=re.subn(r'</footer\s*>',lambda _:preference+'</footer>',page,count=1,flags=re.I)
            if not n:
                page,n=re.subn(r'</body\s*>',lambda _:preference+'</body>',page,count=1,flags=re.I)
            assert n==1
        if check:
            assert page==old, f'Pilot requires regeneration: {target}'
        elif page!=old:
            target.write_text(page,encoding='utf-8')
