/* V400: visit counter for the Google pages (/, /p/, /c/): where the visitor came from + country by time zone. No name, no phone, no IP. Same rules as the shop. */
(function(){'use strict';
function pp400Off(){try{if(localStorage.getItem('pp400-own')==='1')return true;}catch(_){}
  if(/[?&]notrack=1/.test(location.search))return true;
  return !!navigator.webdriver||/bot|crawl|spider|slurp|headless|lighthouse|pagespeed|externalhit|preview|inspectiontool|python|curl/i.test(navigator.userAgent||'');}
function pp400Cc(){let z='';try{z=Intl.DateTimeFormat().resolvedOptions().timeZone||''}catch(_){}
  const m={'Asia/Beirut':'LB','Asia/Damascus':'SY','Asia/Baghdad':'IQ','Asia/Amman':'JO','Asia/Riyadh':'SA','Asia/Dubai':'AE','Asia/Kuwait':'KW','Asia/Qatar':'QA','Asia/Bahrain':'BH','Asia/Muscat':'OM','Africa/Cairo':'EG','Europe/Istanbul':'TR','Asia/Istanbul':'TR'};
  return m[z]||(/^Europe\//.test(z)?'EU':/^America\//.test(z)?'AM':/^Africa\//.test(z)?'AF':'XX');}
function pp400From(app){
  const Q=new URLSearchParams(location.search),s=String(Q.get('src')||'').toLowerCase().replace(/[^a-z0-9_-]/g,'').slice(0,24),ua=navigator.userAgent||'',r=String(document.referrer||'').toLowerCase();
  const A={facebook:'fb',insta:'ig',instagram:'ig',whatsapp:'wa',tt:'tiktok',youtube:'yt',telegram:'tg',maps:'gmaps'};let f='';
  if(s&&s!=='link')f=A[s]||s;
  else if(/FBAN|FBAV|FB_IAB|FBIOS/i.test(ua)||Q.has('fbclid')&&!/instagram/.test(r))f='fb';
  else if(/Instagram/i.test(ua))f='ig';else if(/WhatsApp/i.test(ua))f='wa';else if(/TikTok|musical_ly|Bytedance/i.test(ua))f='tiktok';
  else if(Q.has('gclid'))f='google';
  else if(r){let h='';try{h=new URL(r).hostname.replace(/^www\./,'')||r}catch(_){h=r}
    if(h&&h!==location.hostname.replace(/^www\./,''))f=/facebook|(^|\.)fb\./.test(h)?'fb':/instagram/.test(h)?'ig':/whatsapp|wa\.me/.test(h)?'wa':/tiktok/.test(h)?'tiktok':/youtu/.test(h)?'yt':/telegram|(^|\.)t\.me/.test(h)?'tg':/google/.test(h)?'google':/bing|duckduckgo|yahoo|yandex|ecosia/.test(h)?'search':h.replace(/[^a-z0-9.-]/g,'').slice(0,24);}
  if(!f&&Q.get('ref')==='s')f='share';
  try{if(f){localStorage.setItem('pp400-fr',JSON.stringify({f,t:Date.now()}));return f;}const o=JSON.parse(localStorage.getItem('pp400-fr')||'null');if(o&&o.f&&Date.now()-o.t<18e5)return o.f;}catch(_){}
  return f||(app?'app':'direct');}
try{if(pp400Off())return;
  var app=false;try{app=matchMedia('(display-mode: standalone)').matches}catch(_){}
  var d='';try{d=localStorage.getItem('pp150-dev')||''}catch(_){}
  if(!/^[a-z0-9]{10,40}$/.test(d)){d=((window.crypto&&crypto.randomUUID)?crypto.randomUUID().replace(/-/g,''):Math.random().toString(36).slice(2)+Date.now().toString(36)+Math.random().toString(36).slice(2)).slice(0,32);try{localStorage.setItem('pp150-dev',d)}catch(_){}}
  var fr=pp400From(app),cc=pp400Cc(),me=document.currentScript||document.querySelector('script[data-pp400]'),pid=me&&me.dataset.p||'',U='https://akkshuvvgjqkattbxvvk.supabase.co/rest/v1/pp_ev',K='eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImFra3NodXZ2Z2pxa2F0dGJ4dnZrIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTQzMDMzMjIsImV4cCI6MjEwOTg3OTMyMn0.mRU2COguUl0VVsxjG-oZjZnBxOhFyAmXfHe79D6ZA7s';
  var log=function(k,o){var b=Object.assign({dev:d,kind:k,mode:app?'app':'browser',fr:fr,cc:cc},o||{});fetch(U,{method:'POST',keepalive:true,headers:{apikey:K,Authorization:'Bearer '+K,'Content-Type':'application/json',Prefer:'return=minimal'},body:JSON.stringify(b)}).catch(function(){});};
  var last=0;try{last=Number(localStorage.getItem('pp150-lv')||0)}catch(_){}
  if(Date.now()-last>18e5){try{localStorage.setItem('pp150-lv',String(Date.now()))}catch(_){}log('visit');}
  if(pid)log('view',{pid:pid});
}catch(_){}})();
