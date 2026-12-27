const {test} = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');
const code = fs.readFileSync(path.join(__dirname,'../analytics-consent.js'),'utf8');
const KEY='rustamova_localized_analytics_consent_v2';
const OLD_RU='rustamova_analytics_consent_v1';
const RU='rustamova_ru_analytics_consent_v2';
const OLD='rustamova_localized_analytics_consent_v1';
const REVOKE='rustamova_analytics_revoke_v2';
const valid = choice => JSON.stringify({choice,version:'localized-contact-v2',time:Date.now()});

function page(saved,blocked=false,lang='en',shared=null) {
  const data=shared || (saved===undefined ? {} : {[KEY]:saved});
  const storage = new Proxy(data,{get(object,key){
    if(key==='getItem') return name => object[name] ?? null;
    if(key==='setItem') return (name,value) => {object[name]=value;};
    if(key==='removeItem') return name => {delete object[name];};
    return object[key];
  }});
  const listeners = {}, windowListeners = {}, cookies = new Map([['_ym_uid','visitor']]);
  function element() {
    return {hidden:false,attrs:{},events:{},setAttribute(k,v){this.attrs[k]=v;},
      addEventListener(k,fn){this.events[k]=fn;},focus(){},
      querySelector(s){return s.includes('accept')?accept:reject;}};
  }
  const accept=element(),reject=element(),status=element(),panels=[];
  const bootstrap={src:'/analytics-consent.js',parentNode:{insertBefore(script){document.scripts.push(script);}}};
  const document={documentElement:{lang},readyState:'complete',referrer:'https://example.org/path?private=secret',
    scripts:[bootstrap],body:{appendChild(node){panels.push(node);}},
    createElement:element,getElementsByTagName:()=>[bootstrap],
    addEventListener(name,handler){listeners[name]=handler;},
    querySelectorAll(selector){return selector==='[data-analytics-status]'?[status]:[];}};
  Object.defineProperty(document,'cookie',{get:()=>Array.from(cookies,([k,v])=>`${k}=${v}`).join('; '),
    set(value){const name=value.split('=')[0];if(value.includes('Max-Age=0'))cookies.delete(name);}});
  const window={location:{href:'https://site.example/article.html?private=secret#private',hostname:'site.example',pathname:'/article.html'},
    addEventListener(name,handler){windowListeners[name]=handler;}};
  for(const name of ['localStorage','sessionStorage']) Object.defineProperty(window,name,{get(){
    if(blocked)throw Error('Storage blocked');return storage;
  }});
  const context={window,document,URL,Date,console};
  vm.runInNewContext(code,context);
  return {window,document,data,panels,status,cookies,
    accept:()=>accept.events.click(),reject:()=>reject.events.click(),
    clickLink(href){const link={href,getAttribute:()=>href};listeners.click({target:{closest(selector){
      return selector==='a[href]'?link:null;
    }}});},storageEvent:(key=KEY)=>windowListeners.storage({key}),
    calls:()=>window.ym?Array.from(window.ym.a||[],x=>Array.from(x)):[]};
}

for(const lang of ['en','zh','ar']){
test(lang+' opt-in, no external tag before consent, no replay after',()=>{
 const p=page(undefined,false,lang);assert.equal(p.window.ym,undefined);assert.equal(p.document.scripts.length,1);
 assert.match(p.panels[0].innerHTML,new RegExp('/'+lang+'/privacy-policy.html'));
 p.clickLink('tel:+79099282398');assert.equal(p.window.ym,undefined);
 p.accept();const init=p.calls().find(x=>x[1]==='init');assert.equal(init[0],113668938);
 for(const key of ['webvisor','clickmap','trackLinks'])assert.equal(init[2][key],false);
 assert.equal(init[2].url,'https://site.example/article.html');assert.equal(init[2].referrer,'https://example.org/path');
 p.clickLink('tel:+79099282398');p.clickLink('https://max.ru/u/public');p.clickLink('mailto:example@example.com');
 assert.deepEqual(p.calls().filter(x=>x[1]==='reachGoal').map(x=>x[2]),['contact_phone','contact_max']);
});
test(lang+' reject persists, no tag, no tracking, storage unavailable works',()=>{
 const p=page(undefined,false,lang);p.reject();assert.equal(p.window.ym,undefined);
 assert.equal(JSON.parse(p.data[REVOKE]).choice,'rejected');assert.equal(page(p.data[KEY],false,lang).window.ym,undefined);
 const b=page(undefined,true,lang);b.reject();b.accept();assert.equal(b.document.scripts.length,2);b.reject();assert.equal(b.window.rustamovaAnalyticsConsent.isAllowed(),false);
});
test(lang+' prior accepted RU and old pilot do not grant current localized consent',()=>{
 const old={choice:'accepted',time:Date.now()-100,version:'ru-webvisor-v2'};
 const p=page(undefined,false,lang,{[RU]:JSON.stringify(old),[OLD_RU]:JSON.stringify({...old,version:'2026-10-18-webvisor'}),[OLD]:JSON.stringify({...old,version:'localized-contact-pilot-v1'})});
 assert.equal(p.window.ym,undefined);assert.equal(p.panels[0].hidden,false);p.accept();assert.equal(p.document.scripts.length,2);
});
test(lang+' legacy refusal persists and old localized accepted cannot override a newer refusal',()=>{
 const t=Date.now()-100;
 const p=page(undefined,false,lang,{[RU]:JSON.stringify({choice:'rejected',time:t,version:'ru-webvisor-v2'}),[KEY]:JSON.stringify({choice:'accepted',time:t-100,version:'localized-contact-v2'})});
 assert.equal(p.window.ym,undefined);assert.equal(p.panels[0].hidden,true);p.accept();assert.equal(p.document.scripts.length,2);
});
test(lang+' expired/wrong consent not loaded',()=>{
 for(const bad of ['bad',JSON.stringify({choice:'accepted',time:1,version:'localized-contact-v2'}),JSON.stringify({choice:'accepted',time:Date.now()-1,version:'localized-contact-pilot-v1'})]){
   const p=page(bad,false,lang);assert.equal(p.window.ym,undefined);assert.equal(p.panels[0].hidden,false);
 }
});
}
test('cross-language withdrawal stops RU and localized, requires explicit fresh consent for each',()=>{
 const t=Date.now()-1000;
 const shared={[RU]:JSON.stringify({choice:'accepted',version:'ru-webvisor-v2',time:t}),[KEY]:JSON.stringify({choice:'accepted',version:'localized-contact-v2',time:t})};
 const ru=page(undefined,false,'ru',shared),en=page(undefined,false,'en',shared),ar=page(undefined,false,'ar',shared);
 assert.equal(ru.calls().find(x=>x[1]==='init')[2].webvisor,true);assert.equal(en.calls().find(x=>x[1]==='init')[2].webvisor,false);
 en.reject();ru.storageEvent(REVOKE);ar.storageEvent(REVOKE);
 for(const p of [ru,en,ar])assert.equal(p.window.rustamovaAnalyticsConsent.isAllowed(),false);
 assert.equal(page(undefined,false,'zh',shared).window.ym,undefined);
 ar.accept();ru.storageEvent(KEY);assert.equal(ru.window.rustamovaAnalyticsConsent.isAllowed(),false);assert.equal(ar.window.rustamovaAnalyticsConsent.isAllowed(),true);
});

test('migration writes legacy refusal schemas for old tabs and never copies a localized acceptance into RU',()=>{
 const t=Date.now()-200;
 const shared={[RU]:JSON.stringify({choice:'accepted',version:'ru-webvisor-v2',time:t}),
 [OLD]:JSON.stringify({choice:'accepted',version:'localized-contact-pilot-v1',time:t})};
 const p=page(undefined,false,'en',shared);
 p.reject();
 assert.equal(JSON.parse(shared[RU]).choice,'rejected');assert.equal(JSON.parse(shared[RU]).version,'ru-webvisor-v2');
 assert.equal(JSON.parse(shared[OLD_RU]).choice,'rejected');assert.equal(JSON.parse(shared[OLD_RU]).version,'2026-10-18-webvisor');
 assert.equal(JSON.parse(shared[OLD]).choice,'rejected');assert.equal(JSON.parse(shared[OLD]).version,'localized-contact-pilot-v1');
 assert.equal(JSON.parse(shared[REVOKE]).choice,'rejected');
 p.accept();assert.equal(JSON.parse(shared[RU]).choice,'rejected');assert.equal(JSON.parse(shared[OLD_RU]).choice,'rejected');assert.equal(JSON.parse(shared[OLD]).choice,'rejected');
});
test('refused never-started translated page leaves newer RU mode cookies alone, actual reject clears them',()=>{
 const t=Date.now()-1000;
 const shared={[RU]:JSON.stringify({choice:'accepted',version:'ru-webvisor-v2',time:t+100}),
 [KEY]:JSON.stringify({choice:'rejected',version:'localized-contact-v2',time:t}),
 [REVOKE]:JSON.stringify({choice:'rejected',version:'site-wide-v2',time:t})};
 const ru=page(undefined,false,'ru',shared),zh=page(undefined,false,'zh',shared);
 assert.equal(ru.window.rustamovaAnalyticsConsent.isAllowed(),true);
 assert.equal(zh.window.rustamovaAnalyticsConsent.isAllowed(),false);
 assert.equal(zh.cookies.has('_ym_uid'),true);
 zh.reject();assert.equal(zh.cookies.has('_ym_uid'),false);
 ru.storageEvent(RU);assert.equal(ru.window.rustamovaAnalyticsConsent.isAllowed(),false);
});

test('RU v2 requires fresh consent; accepting does not write legacy RU key and cannot restart old translated tabs',()=>{
 const t=Date.now()-1000;
 const shared={[OLD_RU]:JSON.stringify({choice:'accepted',version:'2026-10-18-webvisor',time:t})};
 const p=page(undefined,false,'ru',shared);
 assert.equal(p.window.ym,undefined);assert.equal(p.panels[0].hidden,false);
 p.accept();assert.equal(p.window.rustamovaAnalyticsConsent.isAllowed(),true);
 assert.equal(JSON.parse(shared[RU]).version,'ru-webvisor-v2');
 assert.equal(JSON.parse(shared[OLD_RU]).time,t);
 p.reject();assert.equal(JSON.parse(shared[OLD_RU]).choice,'rejected');
 const oldRejection=shared[OLD_RU];p.accept();
 assert.equal(shared[OLD_RU],oldRejection,'legacy open translation remains refused');
 assert.equal(JSON.parse(shared[RU]).choice,'accepted');
});
