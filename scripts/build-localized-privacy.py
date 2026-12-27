"""Generate localized, nonindexable policy and consent disclosures; source is reviewed text below."""
from pathlib import Path
import re,sys
ROOT=Path(__file__).resolve().parents[1]
# A separate policy page and consent text in each translation. The Russian source
# remains available via the explicit link; translations do not purport to apply foreign law.
TEXT={
'en': {
 'titles':('Data processing policy','Consent to optional website analytics'),
 'home':'Home','settings':'Analytics and cookie settings','date':'Updated 27 December 2026',
 'policy':[
 ('Controller and scope','Fatima Salamudinovna Rustamova, court lawyer and representative, Moscow and Moscow Region, operates this Russian-law website. For personal-data requests: <a href="mailto:missis.sergeewna2016@yandex.ru">missis.sergeewna2016@yandex.ru</a>, <a href="tel:+79099282398">+7 (909) 928-23-98</a>.'),
 ('Website and communications','The server may process IP address, request time, requested page, browser/device and technical security logs to deliver and protect the website. If you contact the lawyer by telephone or MAX, she may receive your name, contact details and information you voluntarily provide, to reply, agree and perform legal services and comply with law. Please do not send passports, health, children’s data, or sensitive case documents through public channels without agreeing a secure method. No client database or case documents are published through this site.'),
 ('Legal grounds and recipients','Processing depends on the applicable grounds under Federal Law No. 152-FZ of 27 July 2006, including consent, contract, statutory obligations and permitted interests. The site uses Russian hosting REG.RU. Courts, competent public authorities and other authorized recipients receive data only on applicable legal grounds. The operator limits data and access to what is needed and implements access and security measures. Data are retained as needed for the purpose, contractual obligations, legal requirements or protection of rights, then blocked, deleted or destroyed as applicable.'),
 ('Your rights','You may ask about processing, seek correction, blocking or deletion where legally justified, withdraw consent, and complain to Roskomnadzor or a court. Write to the operator at the address above. Withdrawal does not retrospectively make prior processing unlawful or automatically erase data already sent to a service.'),
 ('Languages and third parties','The site’s English, Chinese and Arabic pages concern Russian law. Language choice does not transmit information to a translation provider. No Google Analytics or foreign analytics provider is installed. Telephone and MAX are independent communication channels: following their links does not send an application automatically. Their respective rules apply to actual communications.')],
 'analytics':[
 ('Purpose and service','Analytics is optional, separate from contacting the lawyer or concluding a contract. By selecting “Allow analytics”, I permit Fatima Salamudinovna Rustamova and Yandex LLC (119021 Moscow, Russia, 16 Lev Tolstoy Street), provider of Yandex Metrica counter 113668938, to process website visit data to measure traffic, sources, page usefulness and clicks on telephone and MAX.'),
 ('Data and operations','The service may process IP address, browser/visit identifiers and cookies, device/browser characteristics, language, approximate region, page addresses without query/fragment, referrer, visit times and explicit telephone/MAX click events. This includes automated collection, recording, storage, organization, retrieval, use, analysis and transfer to the named service, as well as blocking, deletion and destruction when applicable. Session replay, click maps and automatic link tracking are disabled on translated pages. No legal message, document, call content, name, telephone number or email is sent as an analytics event parameter. A click is not a call or submitted message.'),
 ('Choice, duration and withdrawal','The analytics tag is not loaded until you actively consent; silence, scrolling and continued reading are not consent. Choose “Continue without analytics” to read and contact the lawyer without tracking. An affirmative consent is valid in this browser for up to 180 days or until withdrawal. A refusal or withdrawal record remains until the browser’s site data are cleared; a new explicit consent overrides the earlier refusal only for the chosen mode. Consent given on Russian pages or under the earlier pilot does not authorize this translated-page mode (localized-contact-v2). You can withdraw at any time using Analytics and cookie settings. A refusal or withdrawal stops ongoing collection across all open language pages in the same browser until you explicitly consent again to the relevant mode. If storage is unavailable, the choice applies to the current page; no analytics with JavaScript disabled.'),
 ('Cookies and previously transferred data','After consent, Yandex may set _ym cookies. Withdrawal removes accessible analytics cookies and local parameters on this site; it does not automatically erase earlier data received by Yandex, and cookies on other domains may need browser controls. Contact the operator for access/deletion requests. See <a href="https://yandex.ru/support/metrica/ru/general/cookie-usage" target="_blank" rel="noopener noreferrer">Yandex cookie documentation</a> and <a href="https://yandex.ru/legal/confidential/" target="_blank" rel="noopener noreferrer">Yandex privacy policy</a>.')]
 },
'zh': {
 'titles':('个人数据处理政策','可选网站分析处理同意书'),
 'home':'首页','settings':'分析与 Cookie 设置','date':'更新于 2026 年 12 月 27 日',
 'policy':[
 ('数据控制者及范围','法蒂玛·萨拉穆季诺芙娜·鲁斯塔莫娃，莫斯科及莫斯科州的诉讼律师和法庭代理人，是本俄罗斯法律网站的经营者。个人数据相关请求：<a href="mailto:missis.sergeewna2016@yandex.ru">missis.sergeewna2016@yandex.ru</a>，<a href="tel:+79099282398">+7 (909) 928-23-98</a>。'),
 ('网站与通信','服务器可能处理 IP 地址、请求时间、请求页面、浏览器或设备信息及技术安全日志，以提供并保护网站。如您通过电话或 MAX 主动联系律师，律师可能收到您的姓名、联系方式和您自愿提供的信息，用于答复、商定及履行法律服务、遵守法律。未经事先约定安全方式，请勿通过公开渠道发送护照、健康信息、未成年人信息或敏感案件材料。网站不公开当事人数据库或案件材料。'),
 ('法律依据、接收方和保存','根据适用的俄罗斯 2006 年 7 月 27 日第 152-FZ 号联邦法律，以同意、合同、法定义务或允许的合法利益等为依据进行处理。网站使用俄罗斯 REG.RU 托管服务。只有具备合法依据时，才向法院、主管国家机关及其他获授权的接收方提供数据。经营者限制处理范围和访问权限，并采取安全措施。根据处理目的、合同义务、法律要求或权利保护需要保存数据，随后依法封锁、删除或销毁。'),
 ('您的权利','您可查询处理情况，在依法具备条件时要求更正、封锁或删除数据，撤回同意，并向俄罗斯联邦通信、信息技术和大众传媒监督局（Roskomnadzor）或法院投诉。请使用上述邮箱联系经营者。撤回不会使此前的合法处理追溯无效，也不会自动删除已向服务商提供的数据。'),
 ('语言及其他渠道','英语、中文和阿拉伯语页面仅介绍俄罗斯法律。选择语言不会向翻译服务商发送个人数据。未安装 Google Analytics 或其他外国分析服务。电话和 MAX 为独立通信渠道，点击链接不会自动发送申请；实际通信适用相关渠道的规则。')],
 'analytics':[
 ('目的及服务商','网站分析为可选功能，与联系律师或订立合同相互独立。选择“允许分析”即表示我允许法蒂玛·萨拉穆季诺芙娜·鲁斯塔莫娃及 Yandex Metrica 计数器 113668938 的服务商 Yandex 有限责任公司（俄罗斯莫斯科列夫·托尔斯泰街 16 号，119021）为统计访问量、访问来源、页面实用性和电话及 MAX 链接点击而处理网站访问数据。'),
 ('数据与处理操作','可能处理 IP 地址、浏览器和访问标识符、Cookie、设备和浏览器特征、语言、大致地区、去除查询参数及片段的页面地址、来源、访问时间和明确的电话及 MAX 点击事件。处理操作包括自动收集、记录、存储、整理、提取、使用、分析、向指定服务商传输，以及在适用时封锁、删除和销毁。译文页面关闭会话回放、点击热图及自动链接跟踪。不将法律咨询内容、文件、通话内容、姓名、电话号码或邮箱作为分析事件参数传输。点击不等于已通话或已发送消息。'),
 ('选择、期限和撤回','仅在您主动同意后加载分析代码；沉默、滚动或继续阅读不视为同意。选择“不使用分析继续”仍可阅读和联系律师。明确同意在当前浏览器有效期最长 180 天或直至撤回。拒绝或撤回记录保留至清除网站浏览器数据；新的明确同意仅在所选择的模式中覆盖先前的拒绝。俄语页面或旧试点中的同意不会授权本译文模式（localized-contact-v2）。您可随时通过“分析与 Cookie 设置”撤回同意；任一语言页面拒绝或撤回后，同一浏览器所有打开的语言页面停止继续收集，直至您再次明确同意相关模式。若存储不可用，选择仅适用于当前页面。关闭 JavaScript 时不启动分析。'),
 ('Cookie 和已传输数据','同意后 Yandex 可能设置 _ym Cookie。撤回会删除本网站可访问的分析 Cookie 及本地参数，但不会自动删除 Yandex 已收到的数据；其他域名的 Cookie 可能需要使用浏览器设置删除。访问或删除请求请联系经营者。参见 <a href="https://yandex.ru/support/metrica/ru/general/cookie-usage" target="_blank" rel="noopener noreferrer">Yandex Cookie 文档</a> 和 <a href="https://yandex.ru/legal/confidential/" target="_blank" rel="noopener noreferrer">Yandex 隐私政策</a>。')]
 },
'ar': {
 'titles':('سياسة معالجة البيانات الشخصية','الموافقة على تحليلات الموقع الاختيارية'),
 'home':'الصفحة الرئيسية','settings':'إعدادات التحليلات وملفات تعريف الارتباط','date':'تم التحديث في 27 ديسمبر 2026',
 'policy':[
 ('المشغلة والنطاق','فاطمة سلامودينوفنا روستاموفا، محامية وممثلة قضائية في موسكو ومقاطعة موسكو، هي مشغلة هذا الموقع المعني بالقانون الروسي. لطلبات البيانات الشخصية: <a href="mailto:missis.sergeewna2016@yandex.ru" dir="ltr">missis.sergeewna2016@yandex.ru</a>، <a href="tel:+79099282398" dir="ltr">+7 (909) 928-23-98</a>.'),
 ('الموقع والاتصالات','قد يعالج الخادم عنوان IP ووقت الطلب والصفحة المطلوبة ومعلومات المتصفح والجهاز وسجلات الأمان التقنية لتقديم الموقع وحمايته. عند التواصل مع المحامية عبر الهاتف أو MAX، قد تتلقى الاسم وبيانات الاتصال والمعلومات المقدمة طوعاً للرد والاتفاق على الخدمات القانونية وتنفيذها والامتثال للقانون. لا ترسل جوازات السفر أو معلومات الصحة أو الأطفال أو وثائق القضايا الحساسة عبر القنوات العامة دون الاتفاق مسبقاً على وسيلة آمنة. لا ينشر الموقع قواعد بيانات العملاء أو وثائق قضاياهم.'),
 ('الأساس القانوني والمستلمون والحفظ','تعتمد المعالجة على الأسس المطبقة بموجب القانون الاتحادي الروسي رقم 152-FZ المؤرخ 27 يوليو 2006، ومنها الموافقة والعقد والالتزامات القانونية والمصالح المسموح بها. يستعمل الموقع الاستضافة الروسية REG.RU. لا تقدم البيانات إلى المحاكم أو السلطات المختصة أو المستلمين المخولين الآخرين إلا على أساس قانوني. تحدد المشغلة البيانات وصلاحيات الوصول وتطبق تدابير الأمان. تحفظ البيانات بحسب الغرض والالتزامات التعاقدية والمتطلبات القانونية أو حماية الحقوق ثم تحجب أو تحذف أو تتلف وفقاً للقانون.'),
 ('حقوقك','يحق لك طلب معلومات عن المعالجة وتصحيح البيانات أو حجبها أو حذفها عندما يتوافر أساس قانوني، وسحب الموافقة وتقديم شكوى إلى Roskomnadzor أو المحكمة. راسل المشغلة على العنوان أعلاه. لا يجعل السحب المعالجة السابقة المشروعة غير قانونية بأثر رجعي ولا يحذف تلقائياً البيانات التي وصلت إلى مقدم الخدمة.'),
 ('اللغات والقنوات الأخرى','تتناول الصفحات الإنجليزية والصينية والعربية القانون الروسي. لا يؤدي اختيار اللغة إلى نقل البيانات إلى خدمة ترجمة. لا يستعمل الموقع Google Analytics أو مزود تحليلات أجنبياً آخر. الهاتف وMAX قناتان مستقلتان؛ فتح الروابط لا يرسل طلباً تلقائياً، وتطبق قواعد القناة على الاتصال الفعلي.')],
 'analytics':[
 ('الغرض والخدمة','التحليلات اختيارية ومنفصلة عن التواصل مع المحامية أو إبرام عقد. بالنقر على «السماح بالتحليلات» أوافق على أن تعالج فاطمة سلامودينوفنا روستاموفا وشركة Yandex ذ.م.م. (119021، روسيا، موسكو، شارع ليف تولستوي 16)، مزود عداد Yandex Metrica رقم 113668938، بيانات الزيارة لقياس الزيارات ومصادرها وفائدة الصفحات والنقر على الهاتف وMAX.'),
 ('البيانات والإجراءات','قد تعالج الخدمة عنوان IP ومعرفات المتصفح والزيارة وملفات تعريف الارتباط وخصائص الجهاز والمتصفح واللغة والمنطقة التقريبية وعناوين الصفحات دون معاملات الاستعلام أو الأجزاء المرجعية ومرجع الزيارة وتوقيتها وأحداث النقر الصريحة على الهاتف وMAX. تشمل العمليات الجمع والتسجيل والتخزين والتنظيم والاستخراج والاستعمال والتحليل والنقل إلى المزود المذكور، والحجب والحذف والإتلاف عند الاقتضاء. تسجيل الجلسات وخرائط النقر والتتبع التلقائي للروابط معطلة في الصفحات المترجمة. لا ينقل محتوى الطلبات القانونية أو المستندات أو المحادثات أو الاسم أو رقم الهاتف أو البريد الإلكتروني كمعامل تحليلي. النقر لا يعني إجراء مكالمة أو إرسال رسالة.'),
 ('الاختيار والمدة والسحب','لا يحمل رمز التحليلات إلا بعد موافقتك الصريحة؛ الصمت أو استمرار القراءة ليس موافقة. يتيح اختيار «المتابعة دون تحليلات» القراءة والتواصل دون متابعة تحليلية. تسري الموافقة الصريحة في المتصفح لمدة تصل إلى 180 يوماً أو حتى السحب. يبقى سجل الرفض أو السحب إلى أن تمحى بيانات الموقع من المتصفح؛ وتتجاوز الموافقة الصريحة الجديدة الرفض السابق في الوضع المختار فقط. لا تعد الموافقة في الصفحة الروسية أو التجربة السابقة إذناً للوضع المترجم الجديد (localized-contact-v2). يمكن سحب الموافقة في أي وقت عبر إعدادات التحليلات وملفات تعريف الارتباط. يؤدي الرفض أو السحب في أي لغة إلى وقف الجمع المستمر في جميع الصفحات اللغوية المفتوحة في المتصفح نفسه إلى أن توافق صراحة مرة أخرى على الوضع المعني. عند تعذر التخزين ينطبق الاختيار على الصفحة الحالية فقط. لا تعمل التحليلات إذا عطل JavaScript.'),
 ('ملفات تعريف الارتباط والبيانات السابقة','بعد الموافقة قد تضع Yandex ملفات _ym. يزيل السحب ملفات تعريف الارتباط ومعلمات التحليلات المحلية المتاحة للموقع، لكنه لا يحذف تلقائياً البيانات التي وصلت إلى Yandex؛ قد يلزم حذف ملفات النطاقات الأخرى من إعدادات المتصفح. تواصل مع المشغلة لطلبات الوصول أو الحذف. راجع <a href="https://yandex.ru/support/metrica/ru/general/cookie-usage" target="_blank" rel="noopener noreferrer">وثائق Yandex لملفات تعريف الارتباط</a> و<a href="https://yandex.ru/legal/confidential/" target="_blank" rel="noopener noreferrer">سياسة خصوصية Yandex</a>.')]
 }
}
def sections(items):return ''.join(f'<section><h2>{head}</h2><p>{body}</p></section>' for head,body in items)
def render(lang,kind):
    t=TEXT[lang]; privacy=kind=='privacy-policy'; title=t['titles'][0 if privacy else 1]
    d='rtl' if lang=='ar' else 'ltr'
    source=(ROOT/lang/'index.html').read_text(encoding='utf-8')
    sig=re.search(r'<!-- Owner signature: start -->.*?<!-- Owner signature: end -->',source,re.S).group(0)
    full='/privacy-policy.html#security' if privacy else '/analytics-consent.html#localized-pilot'
    sibling='analytics-consent' if privacy else 'privacy-policy'
    body=sections(t['policy'])+'<section id="analytics"><h2>'+t['titles'][1]+'</h2>'+sections(t['analytics'])+'</section>' if privacy else sections(t['analytics'])
    alt={
        'en':('Illustrative privacy document and data-protection symbol','Illustrative controls for optional web analytics consent'),
        'zh':('隐私文件与数据保护符号示意','可选网站分析同意设置示意'),
        'ar':('رمز توضيحي لوثيقة الخصوصية وحماية البيانات','عناصر تحكم توضيحية للموافقة على تحليلات الموقع الاختيارية'),
    }[lang][0 if privacy else 1]
    figure=f'<figure class="thematic-illustration" style="margin:20px auto;max-width:380px"><img src="/assets/section-{kind}.svg" width="1200" height="630" alt="{alt}" loading="lazy" decoding="async" style="display:block;width:100%;max-width:100%;height:auto;border-radius:12px"></figure>'
    return f'<!doctype html>\n<html lang="{lang}" dir="{d}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,follow"><title>{title}</title><link rel="stylesheet" href="/assets/owner-site-consistency.css"><style>body{{margin:0 auto;padding:24px;max-width:900px;background:#fbf9f5;color:#28231f;font:16px/1.7 system-ui,sans-serif}}a{{color:#704e28}}footer{{border-top:1px solid #c9ab7f;margin-top:30px;padding:20px 0}}h1,h2{{line-height:1.3}}section{{margin-block:1.2rem}}</style></head><body><main><p><a href="/{lang}/">{t["home"]}</a></p><h1>{title}</h1><p>{t["date"]}</p>{figure}{body}<p><a href="/{lang}/{sibling}.html">{t["titles"][1 if privacy else 0]}</a> · <a href="{full}" lang="ru">Русский текст</a></p><section id="settings"><h2>{t["settings"]}</h2><p data-analytics-status></p></section></main><footer><a href="/{lang}/">{t["home"]}</a>{sig}</footer></body></html>\n'
def main():
    check='--check' in sys.argv
    # Compare source text with generated analytics block removed, using the installer
    import importlib.util
    spec=importlib.util.spec_from_file_location('install_analytics',ROOT/'scripts/install-analytics.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    for lang in TEXT:
        for kind in ('privacy-policy','analytics-consent'):
            path=ROOT/lang/(kind+'.html')
            text=module.transform(render(lang,kind),f'{lang}/{kind}.html')
            if check:
                assert path.read_text(encoding='utf-8')==text, f'Disclosure needs regeneration: {path}'
            else:path.write_text(text,encoding='utf-8')
if __name__=='__main__':main()
