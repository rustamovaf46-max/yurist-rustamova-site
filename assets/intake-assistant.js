/* Сценарный помощник сайта. Без API, cookies, хранения и передачи текста. */
(function () {
  'use strict';
  const base = '/predstavitelstvo-v-sude-moskva.html';
  const topics = [
    {id:'housing', label:'Жилищные', name:'Жилищные споры', path:'/zhilishchnye-spory-yurist-moskva.html', rx:/жилищ|квартир|выселен|вселен|сособствен|пропис|жкх/},
    {id:'family', label:'Семейные', name:'Семейные споры', path:'/semeynye-spory-yurist-moskva.html', rx:/семейн|алимент|развод|супруг|опек|родительск|реб[её]н|дет[еи]/},
    {id:'inheritance', label:'Наследство', name:'Наследственные споры', path:'/nasledstvennye-spory-yurist-moskva.html', rx:/наслед|завещан/},
    {id:'arbitration', label:'Арбитражные', name:'Арбитражные споры', path:'/arbitrazhnye-spory-yurist-moskva.html', rx:/арбитраж|подряд|поставк|контрагент|неустойк|предпринимател|ооо/},
    {id:'land', label:'Земельные', name:'Земельные споры', path:'/zemelnye-spory-yurist-moskva.html', rx:/земел|земл|участок|участк|межеван|кадастр|забор|самовольн/},
    {id:'pension', label:'Пенсионные', name:'Пенсионные споры', path:'/pensionnye-spory-sfr-sud-moskva.html', rx:/пенси|сфр|страховой стаж|пфр/},
    {id:'military', label:'Военные и выплаты', name:'Военные споры и выплаты', path:'/voennye-spory-vyplaty-semyam-moskva.html', rx:/военн|военнослуж|мобилиз|сво(?:\s|$)|боев.*выплат/},
    {id:'appeal', label:'Апелляция / кассация', name:'Апелляция или кассация', path:base+'#apellyaciya-i-kassaciya', rx:/апелляц|кассац|обжал|жалоб.*решен/},
    {id:'general', label:'Другое дело', name:'Другое судебное дело', path:base, rx:/трудов|увольнен|заработн.*плат|иск|суд|договор|долг|взыскан/}
  ];
  const stages = [
    {id:'before', label:'До подачи иска', text:'Иск ещё не подан'},
    {id:'pending', label:'Дело в суде', text:'Дело уже рассматривается'},
    {id:'decision', label:'Есть решение', text:'Уже есть судебный акт'},
    {id:'unsure', label:'Не уверен(а)', text:'Стадию нужно уточнить'}
  ];
  const price = 'Судебное представительство — от 50 000 ₽ за одну инстанцию. Точный объём и цена согласовываются после изучения материалов; расходы могут оплачиваться отдельно.';
  const messages = {
    privacy:'Пожалуйста, не вводите в помощник ФИО, паспортные данные, номера дел, адреса, телефоны, медицинские сведения и документы. Опишите только направление и стадию дела. Введённый текст очищен.',
    criminal:'Фатима Рустамова не осуществляет защиту подозреваемых или обвиняемых по уголовным делам. По вопросам другой процессуальной роли или гражданско-правового характера можно уточнить возможность представительства лично.',
    ambiguous_criminal:'В вопросе упомянуты гражданские и уголовные обстоятельства. Помощник не определяет процессуальную роль. Фатима Рустамова не осуществляет защиту подозреваемых и обвиняемых по уголовным делам. Если вы ищете полное представительство именно по отдельному гражданскому спору, можно выбрать его направление.',
    urgent:'Если заседание или иной срок приближается, при необходимости срочно обсудите полное представительство с юристом через доступный канал связи. Помощник не принимает поручения, не рассчитывает сроки и не гарантирует, что юрист сможет вступить в дело вовремя.',
    guaranteed:'Результат судебного дела не гарантируется. Решение принимает суд на основании обстоятельств, норм права и доказательств. Оценку перспектив проводит юрист после изучения материалов.',
    free:'Помощник бесплатно объясняет порядок обращения, но индивидуальная юридическая консультация не оказывается в этом чате. Фатима принимает поручения на полное судебное представительство; возможность безвозмездной помощи уточняется отдельно.',
    price,
    docs:'Для первого разговора достаточно темы спора, стадии и ближайшего срока без личных данных. Не загружайте сюда документы. Состав материалов и безопасный способ их передачи определит юрист после личного контакта.',
    scope:'Фатима Рустамова — судебный юрист, судебный представитель. Статус адвоката на сайте не заявлен. Основное направление — полное судебное представительство по гражданским и арбитражным делам, в Москве и Московской области. Отдельная пересылка документов и наблюдение за делом не являются услугой.',
    office:'Московский офис: Москва, Измайловское шоссе, д. 71, корп. В, стр. 7, офис 37. Приём по предварительной записи. Место и время встречи согласовываются заранее.',
    contact:'Выберите удобный способ связи. Помощник сам не отправляет сообщения, не создаёт заявки и не обещает срок ответа юриста.',
    unknown:'Я могу сразу объяснить направления работы, стоимость и порядок обращения, но не умею оценивать обстоятельства конкретного дела. Выберите тему ниже или свяжитесь с юристом.'
  };
  function classify(value) {
    const s = String(value || '').slice(0,240).toLowerCase().replace(/ё/g,'е');
    if (!s.trim()) return {id:'unknown'};
    if (/^(?:(?:где|какой)\s+(?:ваш\s+)?)?(?:офис|адрес офиса|ваш офис)\??$/.test(s.trim())) return {id:'office'};
    if (/<[^>]*>|javascript:|https?:|@|\d(?:[\s()+-]*\d){6,}|паспорт|снилс|инн(?:\s|$|:)|адрес|номер дела|медицин|диагноз|\+7\b/.test(s)) return {id:'privacy'};
    if (/уголов|обвиняем|подозреваем|(?:^|[^а-я])следственн|(?:^|[^а-я])следовател|ук\s*рф|задержан/.test(s)) {
      // Не смешиваем «наследственное» и «следственное» и не определяем
      // уголовно-процессуальный статус человека по словам о гражданском споре.
      const explicitDefense=/(?:защит|адвокат).*(?:обвиняем|подозреваем)|(?:обвиняем|подозреваем).*(?:защит|адвокат)/.test(s);
      if(!explicitDefense && topics.some(t=>t.id!=='general' && t.id!=='appeal' && t.rx.test(s))) return {id:'ambiguous_criminal'};
      return {id:'criminal'};
    }
    if (/завтра|сегодня|срочн|послезавтра|через\s+\d+\s*(?:час|дн|минут)|пропуск.*срок|истекает.*срок|срок.*истекает/.test(s)) return {id:'urgent'};
    if (/гарант|выигра|сто процент|точно.*побед|100\s*%/.test(s)) return {id:'guaranteed'};
    if (/бесплат|pro\s*bono|про\s*боно/.test(s)) return {id:'free'};
    if (/стоимост|сколько.*стоит|цен[ауе]|тариф|оплат|прайс|гонорар|рубл/.test(s)) return {id:'price'};
    if (/документ|загруз|прикреп|файл|присла|отправ.*материал/.test(s)) return {id:'docs'};
    if (/позвон|контакт|телефон|мессендж|почт[ауе]|\bmax\b|связаться|записаться/.test(s)) return {id:'contact'};
    const matches = topics.filter(t=>t.rx.test(s));
    const specific = matches.filter(t=>t.id!=='general');
    if(specific.length>1) return {id:'unknown'};
    if(specific.length===1) return {id:'topic',topic:specific[0].id};
    if (/адвокат|консультац|регион|город|москв|представител|работаете|кто вы|географ/.test(s)) return {id:'scope'};
    if (/^(?:какие\s+(?:у\s+вас\s+)?(?:(?:юридические|правовые|судебные)\s+)?услуги(?:\s+(?:вы\s+)?(?:оказываете|предоставляете))?|что\s+входит\s+в\s+ваши\s+услуги|(?:перечень|список)\s+услуг)[?!.]*$/.test(s.trim())) return {id:'scope'};
    if(matches.length) return {id:'topic',topic:matches[0].id};
    return {id:'unknown'};
  }
  function draft(topicId, stageId) {
    const topic = topics.find(x=>x.id===topicId);
    const stage = stages.find(x=>x.id===stageId);
    return 'Здравствуйте! Хотел(а) бы обсудить возможность полного судебного представительства.'+
      (topic?' Направление: '+topic.name+'.':'')+(stage?' '+stage.text+'.':'')+
      ' Подскажите, пожалуйста, как согласовать дальнейшие действия и условия.';
  }
  if(typeof module==='object' && module.exports) module.exports={classify,draft,topics,stages,messages};
  if(typeof document==='undefined') return;
  if(document.getElementById('intake-assistant-dialog')) return;
  const anchor = document.querySelector('.hero-mini') || document.querySelector('main .highlight') || document.querySelector('main article.content .lead, main article.content .intro');
  if(!anchor || typeof HTMLDialogElement==='undefined' || typeof HTMLDialogElement.prototype.showModal!=='function') return;
  const MAX='https://max.ru/u/f9LHodD0cOJXOThelfL4zEZsDHL2apF2b_WxxjVt948nXhHX6XZt-opsspM';
  const E=(tag,cls,txt)=>{const e=document.createElement(tag); if(cls)e.className=cls;if(txt)e.textContent=txt;return e;};
  const link=(text,href)=>{const a=E('a','intake-link',text);a.setAttribute('href',href);if(href===MAX){a.target='_blank';a.rel='noopener noreferrer';}return a;};
  const button=(text,action,cls)=>{const b=E('button',cls||'intake-choice',text);b.type='button';b.addEventListener('click',action);return b;};
  // Фиксированные обезличенные метки только при действующем согласии сайта.
  const emittedGoals=new Set();
  function goal(id) {
    if(!['assistant_open','assistant_qualified','assistant_contact'].includes(id))return;
    if(typeof window.ym!=='function'||emittedGoals.has(id))return;
    try {
      const c=JSON.parse(window.localStorage.getItem('rustamova_analytics_consent_v1'));
      if(c&&c.choice==='accepted'&&c.version==='2026-10-18-webvisor'&&typeof c.time==='number'&&c.time<=Date.now()&&Date.now()-c.time<180*86400000) {window.ym(113668938,'reachGoal',id);emittedGoals.add(id);}
    }catch(_){}
  }
  const launcher=E('div','intake-launcher');
  const dialog=E('dialog','intake-dialog ym-hide-content');
  dialog.id='intake-assistant-dialog';dialog.setAttribute('aria-labelledby','intake-title');
  const header=E('div','intake-head');
  const heading=E('h2','', 'Цифровой помощник сайта');heading.id='intake-title';
  const close=button('Закрыть',()=>dialog.close(),'intake-close');
  header.append(heading,close);
  const note=E('p','intake-note','Автоматический сценарный диалог, работает круглосуточно. Не консультация юриста. Ввод не отправляется и не сохраняется. Не вводите личные данные и документы.');
  const answer=E('div','intake-answer');
  answer.setAttribute('role','status');answer.setAttribute('aria-live','polite');answer.setAttribute('aria-atomic','true');
  const choices=E('div','intake-choices');
  const extras=E('div','intake-extras');
  const form=E('div','intake-form ym-hide-content');
  const label=E('label','intake-label','Короткий вопрос без личных данных');label.htmlFor='intake-query';
  const input=E('input','intake-input ym-disable-keys');input.id='intake-query';input.type='text';input.maxLength=240;
  input.autocomplete='off';input.spellcheck=false;input.setAttribute('autocorrect','off');input.setAttribute('autocapitalize','off');input.setAttribute('aria-describedby','intake-input-hint');input.placeholder='Например: сколько стоит?';
  const hint=E('small','intake-hint','До 240 символов. Не указывайте данные клиента и детали дела.');hint.id='intake-input-hint';
  const submit=E('button','intake-submit','Спросить');submit.type='button';
  form.append(label,input,hint,submit);
  const bottom=E('div','intake-bottom');
  const privacy=link('Политика обработки данных','/privacy-policy.html');
  const contactsBtn=button('Обсудить представительство',showQualification);
  const reset=button('Начать заново',home);
  bottom.append(contactsBtn,reset,privacy);
  dialog.append(header,note,answer,choices,extras,form,bottom);
  let topicId=null,stageId=null,trigger=null,qualified=false,criminal=false;
  function show(msg) {answer.textContent=msg;choices.replaceChildren();extras.replaceChildren();}
  function options(list) {for(const [text,fn] of list) choices.append(button(text,fn));}
  function topicMenu() {return topics.map(t=>[t.label,()=>chooseTopic(t.id)]);}
  function home() {
    topicId=null;stageId=null;qualified=false;criminal=false;input.value='';
    show('Здравствуйте! Я цифровой помощник сайта Фатимы Рустамовой. Подскажу услуги, условия и способ связи. Какой у вас вопрос?');
    options([['Стоимость',()=>reply('price')],['Направления работы',()=>{show('Выберите направление спора.');options(topicMenu());}],['Срок или заседание скоро',()=>reply('urgent')],['Порядок обращения',()=>reply('scope')]]);
    const match=topics.find(t=>t.id!=='general'&&t.path===location.pathname);
    if(match) choices.append(button('Обсудить '+match.name.toLowerCase(),()=>chooseTopic(match.id)));
  }
  function chooseTopic(id) {
    const t=topics.find(x=>x.id===id);if(!t||criminal)return;
    topicId=id;stageId=null;qualified=false;
    show(t.name+'. Фатима рассматривает обращения на полное судебное представительство, а не определяет перспективы дела в этом диалоге. На какой стадии ваше дело?');
    extras.append(link('Подробнее об услуге',t.path));
    options(stages.map(s=>[s.label,()=>{stageId=s.id;showQualification();}]));
  }
  function contactLinks() {
    const links=[link('Позвонить +7 909 928-23-98','tel:+79099282398'),link('Открыть MAX',MAX)];
    for(const a of links){a.addEventListener('click',()=>goal('assistant_contact'));extras.append(a);}
  }
  function showQualification() {
    input.value='';qualified=false;
    if(criminal){show(messages.criminal);options([['Это другое, не уголовная защита',()=>{criminal=false;show('Выберите направление спора.');options(topicMenu());}],['Начать заново',home]]);return;}
    if(!topicId){show('Для начала выберите направление вашего спора.');options(topicMenu());return;}
    if(!stageId){chooseTopic(topicId);return;}
    show(price+' Вы готовы обсудить именно полное платное представительство на этих условиях?');
    options([['Да, готов(а) обсудить от 50 000 ₽ за инстанцию',()=>{qualified=true;goal('assistant_qualified');showContacts();}],['Пока только узнаю',()=>{qualified=false;show('Понимаю. Вы можете изучить описания услуг, судебную практику и условия на сайте. Никакой заявки не создано.');extras.append(link('Судебная практика и образцы','/sudebnaya-praktika-i-obraztsy.html'));options([['Выбрать направление',()=>{show('Выберите направление спора.');options(topicMenu());}],['Посмотреть стоимость',()=>reply('price')]]);}]]);
  }
  function showContacts() {
    if(!qualified){showQualification();return;}
    input.value='';
    show(messages.contact);
    if(topicId||stageId){
      const summary=E('p','intake-draft',draft(topicId,stageId));extras.append(summary);
      extras.append(button('Копировать текст обращения',async()=>{
        try{await navigator.clipboard.writeText(summary.textContent);answer.textContent='Шаблон скопирован. Откройте удобный канал и отправьте его сами.';}
        catch(_){answer.textContent='Выделите и скопируйте шаблон вручную. Ничего не отправлено.';}
      }));
    }
    contactLinks();
    options([['Уточнить стоимость',()=>reply('price')],['Изменить направление',()=>{show('Выберите направление спора.');options(topicMenu());}]]);
  }
  function reply(id) {
    qualified=false;
    if(criminal&&id!=='criminal'&&id!=='ambiguous_criminal'&&id!=='privacy'){showQualification();return;}
    if(id==='contact'){showQualification();return;}
    show(messages[id]||messages.unknown);
    if(id==='price')extras.append(link('Подробные условия стоимости','/stoimost-sudebnogo-predstavitelstva-moskva.html'));
    if(id==='scope')extras.append(link('Как устроено представительство',base));
    if(id==='office')extras.append(link('Адрес и контакты','/kontakty.html#moscow-office'));
    
    if(id==='criminal'||id==='ambiguous_criminal'){qualified=false;criminal=true;topicId=null;stageId=null;options([['Это другое, не уголовная защита',()=>{criminal=false;show('Выберите направление спора.');options(topicMenu());}],['Начать заново',home]]);}
    else if(id==='unknown'||id==='scope'||id==='privacy')options(topicMenu());
    else if(id!=='criminal')options([['Выбрать направление',()=>{show('Выберите направление спора.');options(topicMenu());}],['Продолжить к условиям',showQualification]]);
  }
  function ask(){
    const result=classify(input.value);
    input.value='';
    if(result.id==='topic'){if(criminal)showQualification();else chooseTopic(result.topic);}else reply(result.id);
  }
  submit.addEventListener('click',ask);
  input.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();ask();}});
  const start=button('Задать вопрос помощнику',()=>{
    trigger=document.activeElement;home();dialog.showModal();close.focus();goal('assistant_open');
  },'intake-start');
  start.setAttribute('aria-haspopup','dialog');start.setAttribute('aria-controls',dialog.id);
  launcher.append(start,E('span','intake-caption','Мгновенные ответы об услугах и условиях'));
  anchor.insertAdjacentElement('afterend',launcher);document.body.append(dialog);
  dialog.addEventListener('close',()=>{input.value='';topicId=null;stageId=null;qualified=false;criminal=false;answer.textContent='';choices.replaceChildren();extras.replaceChildren();if(trigger&&trigger.isConnected)trigger.focus();trigger=null;});
  window.addEventListener('pagehide',()=>{input.value='';topicId=null;stageId=null;qualified=false;criminal=false;answer.textContent='';choices.replaceChildren();extras.replaceChildren();if(dialog.open)dialog.close();});
})();
