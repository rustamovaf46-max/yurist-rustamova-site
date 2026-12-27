/* Яндекс.Метрика 113668938: загрузка только после отдельного согласия. */
(function () {
  'use strict';
  if (window.rustamovaAnalyticsConsent) return;
  var COUNTER = 113668938;
  var LANG = (document.documentElement && document.documentElement.lang || 'ru').toLowerCase().split('-')[0];
  if (!['ru','en','zh','ar'].includes(LANG)) LANG='ru';
  var LOCALIZED = LANG !== 'ru';
  var OLD_RU_KEY='rustamova_analytics_consent_v1';
  var RU_KEY='rustamova_ru_analytics_consent_v2';
  var OLD_LOCAL_KEY='rustamova_localized_analytics_consent_v1';
  var LOCAL_KEY='rustamova_localized_analytics_consent_v2';
  var REVOKE='rustamova_analytics_revoke_v2';
  var VERSION = LOCALIZED ? 'localized-contact-v2' : 'ru-webvisor-v2';
  var KEY = LOCALIZED ? LOCAL_KEY : RU_KEY;
  var UI={
    en:['Analytics settings','Optional website analytics','If you consent, Yandex Metrica measures visits and clicks on telephone and MAX links. Session replay, click maps and automatic link tracking are off. See the','consent text','privacy policy','Allow analytics','Continue without analytics','Analytics is on.','Analytics is off.'],
    zh:['分析设置','可选网站分析','如您同意，Yandex Metrica 将统计访问及电话和 MAX 链接点击。会话回放、点击热图及自动链接跟踪已关闭。请阅读','同意书','隐私政策','允许分析','不使用分析继续','分析已开启。','分析已关闭。'],
    ar:['إعدادات التحليلات','تحليلات الموقع الاختيارية','إذا وافقت، تقيس ياندكس متريكا الزيارات والنقرات على روابط الهاتف وMAX. تسجيل الجلسات وخرائط النقر والتتبع التلقائي للروابط معطّلة. اقرأ','نص الموافقة','سياسة الخصوصية','السماح بالتحليلات','المتابعة دون تحليلات','التحليلات مفعّلة.','التحليلات معطّلة.']
  };
  var LIFETIME = 180 * 24 * 60 * 60 * 1000;
  var started = false;
  var ephemeral = null;
  var choice = readChoice();
  var panel;

  function readStored(key) {
    try {
      var value=JSON.parse(window.localStorage.getItem(key));
      return value && typeof value.time === 'number' && value.time>=0 && value.time<=Date.now()+1 ? value : null;
    } catch (_) { return null; }
  }

  function lastRejection() {
    var last=-1;
    [RU_KEY,OLD_RU_KEY,OLD_LOCAL_KEY,LOCAL_KEY,REVOKE].forEach(function(key){
      var value=readStored(key);
      if (value && value.choice==='rejected') last=Math.max(last,value.time);
    });
    return last;
  }

  function lastStoredTime() {
    var latest=-1;
    [RU_KEY,OLD_RU_KEY,OLD_LOCAL_KEY,LOCAL_KEY,REVOKE].forEach(function(key){var r=readStored(key);if(r) latest=Math.max(latest,r.time);});
    return latest;
  }

  function readChoice() {
    var value=ephemeral || readStored(KEY);
    var rejection=lastRejection();
    if (value && value.version===VERSION && value.choice==='accepted' &&
        Date.now()-value.time<LIFETIME && value.time>rejection) return 'accepted';
    // An earlier refusal is not converted into consent by migration or language navigation.
    if (rejection>=0 || (value && value.choice==='rejected')) return 'rejected';
    return null;
  }

  function statusText(value) {
    if (LOCALIZED) return UI[LANG][value==='accepted'?7:8];
    return value==='accepted' ? 'Аналитика и Вебвизор включены.' : 'Аналитика и Вебвизор выключены.';
  }

  function pageUrl(value) {
    try {
      var url = new URL(value);
      return /^https?:$/.test(url.protocol) ? url.origin + url.pathname : '';
    } catch (_) { return ''; }
  }

  function start() {
    if (started || choice !== 'accepted') return;
    started = true;
    // Официальный загрузчик Яндекса выполняется только после согласия.
    (function(m,e,t,r,i,k,a){
      m[i]=m[i]||function(){(m[i].a=m[i].a||[]).push(arguments)};
      m[i].l=1*new Date();
      for (var j=0;j<document.scripts.length;j++) {if(document.scripts[j].src===r) return;}
      k=e.createElement(t);a=e.getElementsByTagName(t)[0];k.async=1;k.src=r;
      k.id='rustamova-metrika-tag';a.parentNode.insertBefore(k,a);
    })(window,document,'script','https://mc.yandex.ru/metrika/tag.js?id=113668938','ym');
    window.ym(COUNTER,'init',{
      ssr:true,clickmap:!LOCALIZED,webvisor:!LOCALIZED,trackLinks:!LOCALIZED,accurateTrackBounce:true,
      referrer:pageUrl(document.referrer),url:pageUrl(window.location.href)
    });
  }

  function removeMetrikaStorage() {
    var domains = ['', window.location.hostname, '.' + window.location.hostname];
    var paths = ['/'];
    var parts = window.location.pathname.split('/');
    for (var p=1;p<parts.length;p++) paths.push(parts.slice(0,p+1).join('/') || '/');
    document.cookie.split(';').forEach(function (cookie) {
      var name = cookie.trim().split('=')[0];
      if (!/^_ym/.test(name)) return;
      domains.forEach(function (domain) {
        paths.forEach(function (path) {
          document.cookie = name + '=; Max-Age=0; path=' + path +
            (domain ? '; domain=' + domain : '') + '; SameSite=Lax';
        });
      });
    });
    ['localStorage', 'sessionStorage'].forEach(function (storageName) {
      try {
        var storage = window[storageName];
        Object.keys(storage).forEach(function (name) {
          if (/^_ym/.test(name)) storage.removeItem(name);
        });
      } catch (_) { /* Хранилище может быть отключено браузером. */ }
    });
  }

  function stop(forceClear) {
    var wasStarted=started;
    if (started && typeof window.ym === 'function') {
      // Не оставляем отложенный init, если отказ дан до загрузки tag.js.
      if (Array.isArray(window.ym.a)) window.ym.a.length = 0;
      window.ym(COUNTER,'destruct');
    }
    started = false;
    if(wasStarted || forceClear) removeMetrikaStorage();
  }

  function choose(value) {
    choice = value;
    var time=value==='accepted'?Math.max(Date.now(),lastRejection()+1):Math.max(Date.now(),lastStoredTime());
    var record={choice:value,time:time,version:VERSION};
    try {
      window.localStorage.setItem(KEY,JSON.stringify(record));
      if (value==='rejected') {
        // Old tabs still open from before this release only listen to their legacy keys.
        // Write refusals, never acceptances, to both compatibility modes.
        window.localStorage.setItem(RU_KEY,JSON.stringify({choice:'rejected',time:time,version:'ru-webvisor-v2'}));
        window.localStorage.setItem(OLD_RU_KEY,JSON.stringify({choice:'rejected',time:time,version:'2026-10-18-webvisor'}));
        window.localStorage.setItem(OLD_LOCAL_KEY,JSON.stringify({choice:'rejected',time:time,version:'localized-contact-pilot-v1'}));
        window.localStorage.setItem(REVOKE,JSON.stringify({choice:'rejected',time:time,version:'site-wide-v2'}));
      }
      ephemeral=null;
    } catch (_) { ephemeral=record; } /* Без хранилища действует только эта страница. */
    if (value === 'accepted') start(); else stop(true);
    panel.hidden = true;
    document.querySelectorAll('[data-analytics-status]').forEach(function (node) {
      node.textContent = statusText(value);
    });
  }

  function refreshChoice() {
    var actual=readChoice();
    if (actual===choice) return;
    choice=actual;
    if (choice==='accepted') start(); else stop();
    if(panel) panel.hidden=choice!==null;
    document.querySelectorAll('[data-analytics-status]').forEach(function(node){node.textContent=statusText(choice);});
  }
  function isAllowed() { refreshChoice(); return choice==='accepted' && started; }
  function show() {
    panel.hidden = false;
    panel.querySelector('[data-analytics-reject]').focus();
  }

  function init() {
    panel = document.createElement('section');
    panel.className = 'analytics-consent ym-hide-content';
    panel.setAttribute('role','region');
    panel.setAttribute('aria-label','Настройки аналитики и Вебвизора');
    panel.innerHTML = '<p><strong>Аналитика сайта и Вебвизор</strong></p>' +
      '<p>Яндекс Метрика использует cookie и записывает действия на страницах: клики, прокрутку и движения указателя. Нажимая «Разрешить», вы даёте <a href="/analytics-consent.html">отдельное согласие</a> на такую обработку данных. <a href="/privacy-policy.html#analytics">Политика обработки данных</a>.</p>' +
      '<div class="analytics-consent__actions"><button type="button" data-analytics-accept>Разрешить</button>' +
      '<button type="button" data-analytics-reject>Без аналитики</button></div>';
    if (LOCALIZED) {
      var q=UI[LANG], prefix='/'+LANG+'/';
      panel.setAttribute('dir',LANG==='ar'?'rtl':'ltr');
      panel.setAttribute('aria-label',q[0]);
      panel.innerHTML='<p><strong>'+q[1]+'</strong></p><p>'+q[2]+' <a href="'+prefix+'analytics-consent.html">'+q[3]+'</a> · <a href="'+prefix+'privacy-policy.html">'+q[4]+'</a>.</p><div class="analytics-consent__actions"><button type="button" data-analytics-accept>'+q[5]+'</button><button type="button" data-analytics-reject>'+q[6]+'</button></div>';
    }
    panel.hidden = choice !== null;
    document.body.appendChild(panel);
    panel.querySelector('[data-analytics-accept]').addEventListener('click',function(){choose('accepted');});
    panel.querySelector('[data-analytics-reject]').addEventListener('click',function(){choose('rejected');});
    document.addEventListener('click',function(event){
      var target = event.target;
      if (!target || typeof target.closest !== 'function') return;
      if (target.closest('[data-analytics-settings]')) { event.preventDefault(); show(); return; }
      if (!isAllowed() || typeof window.ym !== 'function') return;
      var link = target.closest('a[href]');
      if (!link) return;
      if (/^tel:/i.test(link.getAttribute('href'))) window.ym(COUNTER,'reachGoal','contact_phone');
      else if (/^https:\/\/(www\.)?max\.ru\//i.test(link.href)) window.ym(COUNTER,'reachGoal','contact_max');
    });
    // Отзыв в другой вкладке останавливает сбор и в уже открытой странице.
    window.addEventListener('storage',function(event){
      if (![RU_KEY,OLD_RU_KEY,OLD_LOCAL_KEY,LOCAL_KEY,REVOKE,null].includes(event.key)) return;
      refreshChoice();
    });
    document.addEventListener('visibilitychange',refreshChoice);
    if(typeof window.setInterval==='function') window.setInterval(refreshChoice,60000);
    // Never-started refused pages must not remove cookies of another mode consented later.
    if (choice === 'accepted') start();
    document.querySelectorAll('[data-analytics-status]').forEach(function(node){
      node.textContent = statusText(choice);
    });
  }
  window.rustamovaAnalyticsConsent = {open:show,isAllowed:isAllowed};
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded',init,{once:true});
  else init();
})();
