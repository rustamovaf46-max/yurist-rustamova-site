const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {classify,draft,topics,messages}=require('../assets/intake-assistant.js');
const examples=[
['Нужен юрист по квартире','topic','housing'],['Взыскать алименты','topic','family'],['Наследство','topic','inheritance'],['Наследственное дело в Москве','topic','inheritance'],['Наследственные споры','topic','inheritance'],['Следственный комитет','criminal'],['Следователь','criminal'],['Подозреваемый','criminal'],['Наследственный спор, заявление в следственный комитет','ambiguous_criminal'],['Защита обвиняемого в наследственном споре','criminal'],['Арбитражный спор','topic','arbitration'],['Межевание земельного участка','topic','land'],['Пенсионный спор','topic','pension'],['Выплаты военнослужащим','topic','military'],['Апелляция','topic','appeal'],['Трудовой спор','topic','general'],['Сколько стоит?','price'],['Заседание завтра','urgent'],['Гарантия выигрыша','guaranteed'],['Бесплатная консультация','free'],['Защита обвиняемого','criminal'],['Паспорт','privacy'],['1234567890','privacy'],['<img src=x onerror=alert(1)>','privacy'],['a@b.ru','privacy'],['Загрузить документы','docs'],['Позвонить','contact'],['Кто вы','scope'],['Какие услуги оказываете?','scope'],['Какие услуги вы предоставляете?','scope'],['Какие услуги?','scope'],['Какие у вас услуги?','scope'],['Какие юридические услуги оказываете?','scope'],['Какие правовые услуги?','scope'],['Что входит в ваши услуги?','scope'],['Перечень услуг','scope'],['Список услуг!','scope'],['Где ваш офис?','office'],['Чем помочь с алиментами в Москве?','topic','family'],['Юрист по земле в Москве','topic','land'],['Консультация по пенсии','topic','pension'],['Хочу заказать пиццу','unknown'],['Спор о наследстве и участке','unknown']
];
for(const [query,id,topic] of examples) test(query,()=>{const r=classify(query);assert.equal(r.id,id);if(topic)assert.equal(r.topic,topic);});
test('draft contains only known labels, not arbitrary supplied text',()=>{assert.match(draft('housing','pending'),/Жилищные споры.*Дело уже рассматривается/);assert.doesNotMatch(draft('<img>','pass123'),/img|pass123/);});
test('service links resolve, and disclaimer remains explicit',()=>{for(const t of topics)assert.ok(fs.existsSync('.'+t.path.split('#')[0]),t.path);assert.match(messages.criminal,/не осуществляет защиту/);assert.match(messages.guaranteed,/не гарантируется/);assert.match(messages.scope,/Статус адвоката на сайте не заявлен/);});
test('no text networking APIs or browser persistence writes',()=>{const s=fs.readFileSync('assets/intake-assistant.js','utf8');assert.doesNotMatch(s,/\b(fetch|XMLHttpRequest|sendBeacon|WebSocket)\s*\(|localStorage\.setItem|sessionStorage|document\.cookie|innerHTML\s*=/);assert.match(s,/input\.value=''/);});
test('interaction gate and reset in simulated DOM, analytics opt-in only',()=>{
  const vm=require('node:vm');
  const code=fs.readFileSync('assets/intake-assistant.js','utf8');
  let active=null,accepted=false,goals=[],clicks=[],windowEvents={};
  const elements=[];
  class El{
    constructor(tag){this.tagName=tag;this.children=[];this.handlers={};this.attrs={};this.textContent='';this.className='';this.value='';this.isConnected=true;elements.push(this);}
    append(...nodes){this.children.push(...nodes);}
    replaceChildren(...nodes){this.children=nodes;}
    setAttribute(k,v){this.attrs[k]=v;}
    addEventListener(k,f){(this.handlers[k]??=[]).push(f);}
    dispatch(k,e={}){for(const f of this.handlers[k]||[])f(e);}
    click(){this.dispatch('click');}
    focus(){active=this;}
    insertAdjacentElement(_,e){this.append(e);}
  }
  class Dialog extends El{
    constructor(){super('dialog');this.open=false;}
    showModal(){this.open=true;}
    close(){this.open=false;this.dispatch('close');}
  }
  const anchor=new El('div'),body=new El('body');
  const sandbox={document:{body,createElement:t=>t==='dialog'?new Dialog():new El(t),querySelector:()=>anchor,getElementById:()=>null,get activeElement(){return active;}},HTMLDialogElement:Dialog,
  location:{pathname:'/'},window:{rustamovaAnalyticsConsent:{isAllowed:()=>accepted},addEventListener:(k,f)=>{windowEvents[k]=f;},ym:(...a)=>goals.push(a),localStorage:{getItem:k=>JSON.stringify({choice:accepted?'accepted':'rejected',version:'2026-10-18-webvisor',time:Date.now()})}},
  navigator:{clipboard:{writeText:async()=>{}}}};
  vm.runInNewContext(code,sandbox);
  const dialog=elements.find(e=>e.tagName==='dialog');
  const start=elements.find(e=>e.className==='intake-start');
  const q=elements.find(e=>e.id==='intake-query');assert.match(q.className,/ym-disable-keys/);
  const answer=elements.find(e=>e.className==='intake-answer');
  const choices=elements.find(e=>e.className==='intake-choices');
  const extras=elements.find(e=>e.className==='intake-extras');
  const bottom=elements.find(e=>e.className==='intake-bottom');
  const hasMax=()=>extras.children.some(e=>e.attrs.href&&e.attrs.href.startsWith('https://max.ru/'));
  const button=(root,text)=>{const b=root.children.find(e=>e.textContent===text);assert.ok(b,text);return b;};
  const query=t=>{q.value=t;q.dispatch('keydown',{key:'Enter',preventDefault(){}});assert.equal(q.value,'');};
  start.focus();start.click();assert.equal(dialog.open,true);assert.equal(goals.length,0);
  query('Защита обвиняемого');assert.match(answer.textContent,/не осуществляет/);
  button(bottom,'Обсудить представительство').click();assert.match(answer.textContent,/не осуществляет/);assert.equal(hasMax(),false);
  button(choices,'Это другое, не уголовная защита').click();button(choices,'Пенсионные').click();button(choices,'Дело в суде').click();assert.match(answer.textContent,/50 000/);assert.equal(hasMax(),false);
  button(choices,'Пока только узнаю').click();assert.equal(hasMax(),false);assert.match(answer.textContent,/Никакой заявки не создано/);
  accepted=true;button(bottom,'Обсудить представительство').click();button(choices,'Да, готов(а) обсудить от 50 000 ₽ за инстанцию').click();assert.equal(hasMax(),true);
  assert.ok(extras.children.some(e=>e.className==='intake-draft'&&/Пенсионные споры.*Дело уже рассматривается/.test(e.textContent)));
  query('a@b.ru');assert.match(answer.textContent,/не вводите/);assert.equal(hasMax(),false);
  assert.deepEqual(goals,[[113668938,'reachGoal','assistant_qualified']]);
  dialog.close();assert.equal(active,start);assert.equal(q.value,'');assert.equal(answer.textContent,'');
  start.click();assert.match(answer.textContent,/Здравствуйте/);assert.equal(hasMax(),false);
  assert.deepEqual(goals,[[113668938,'reachGoal','assistant_qualified'],[113668938,'reachGoal','assistant_open']]);
  q.value='неотправленный текст';windowEvents.pagehide();assert.equal(dialog.open,false);assert.equal(q.value,'');assert.equal(answer.textContent,'');start.click();assert.equal(goals.length,2,'Goals counted once per page, not per repeated opening');
});
