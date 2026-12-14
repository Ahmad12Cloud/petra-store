/* V160: app page always revalidated. V149: hidden photo cache capped at 400 photos. Petra Admin service worker: app shell works offline, always fetches the newest code when online */
const V='pp112-admin-1',IMG='pp112-img';
const SHELL=['./','index.html','manifest.webmanifest','icon-192.png','icon-512.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>Promise.all(SHELL.map(u=>c.add(u).catch(()=>{})))).then(()=>self.skipWaiting()));});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('pp55-')||k.startsWith('pp56-')||k.startsWith('pp57-')||k.startsWith('pp58-')||k.startsWith('pp59-')||k.startsWith('pp60-')||k.startsWith('pp61-')||k.startsWith('pp62-')||k.startsWith('pp63-')||k.startsWith('pp64-')||k.startsWith('pp57-admin-')&&k!==V||k.startsWith('pp53-')).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));});
self.addEventListener('fetch',e=>{
  const r=e.request;if(r.method!=='GET')return;
  const u=new URL(r.url);
  if(u.origin===location.origin){
    const fresh=(r.mode==='navigate'||/\.(html|webmanifest)$|\/$/.test(u.pathname))?fetch(r.url,{cache:'no-cache',credentials:'same-origin'}):fetch(r); // V160: always revalidate the app page (no 10-min stale copy)
    e.respondWith(fresh.then(res=>{if(res.ok){const c=res.clone();caches.open(V).then(ca=>ca.put(r,c));}return res;}).catch(()=>caches.match(r).then(m=>m||caches.match('index.html'))));
  }else if(u.hostname.endsWith('.supabase.co')&&u.pathname.startsWith('/storage/v1/object/public/')){
    e.respondWith(caches.match(r).then(m=>m||fetch(r).then(res=>{if(res.ok){const c=res.clone();caches.open(IMG).then(ca=>ca.put(r,c).then(()=>ca.keys()).then(ks=>{const extra=ks.length-400;for(let i=0;i<extra;i++)ca.delete(ks[i]);}));}return res;})));
  }
});
/* V329: installation reminders — push from pp-push; buttons ⏰ ½ ساعة / ✅ تم التركيب work from the notification bar */
const PPF='https://akkshuvvgjqkattbxvvk.supabase.co/functions/v1/pp-push';
self.addEventListener('push',e=>{let d={};try{d=e.data?e.data.json():{}}catch(_){d={title:'Petra Quotes',body:e.data?e.data.text():''}}
  const o={body:d.body||'',icon:'/q/icon-192.png',badge:'/q/icon-192.png',dir:'rtl',lang:'ar',data:d,tag:d.id?'inst-'+d.id:'pp-test',renotify:true,requireInteraction:d.t==='inst',vibrate:[200,100,200]};
  if(d.t==='inst')o.actions=[{action:'snz30',title:'⏰ بعد ½ ساعة'},{action:'done',title:'✅ تم التركيب'}];
  e.waitUntil(self.registration.showNotification(d.title||'Petra Quotes',o));});
self.addEventListener('notificationclick',e=>{const d=e.notification.data||{};e.notification.close();
  if(d.t==='inst'&&(e.action==='snz30'||e.action==='done')){e.waitUntil(fetch(PPF,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({mode:'act',id:d.id,tok:d.tok,act:e.action})}).catch(()=>{}));return;}
  /* V335: tapping the notification opens the 🔧 tab on that appointment */
  const id=d.t==='inst'?d.id:'';e.waitUntil(self.clients.matchAll({type:'window',includeUncontrolled:true}).then(cs=>{cs.forEach(c=>{try{c.postMessage({pp335:'ins',id})}catch(_){}});const top=cs.find(x=>x.url.includes('/q/'))||cs.find(x=>x.url.includes('/admin/'));if(top&&top.focus)return top.focus();return self.clients.openWindow('/q/'+(id?'#ins='+id:''));}));});
self.addEventListener('message',e=>{if(e.data&&e.data.pp335==='local')self.registration.showNotification('🔔 Petra Quotes',{body:'تجربة من التلفون نفسه ✓',icon:'/q/icon-192.png',tag:'pp-local',dir:'rtl',lang:'ar',vibrate:[200,100,200]});});
