/* ===== V280: invoices (owner) + store orders as drafts + maintenance mode ===== */
(function(){
  const $e=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const m2=x=>Number(x||0).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});
  const isMgr=()=>{try{return !!MANAGER}catch(_){return false}};
  const own=()=>{try{return isMgr()&&pp250Own()}catch(_){return false}};
  const sess=()=>{try{return !!ppSession}catch(_){return false}};
  const SB=()=>PP_SB_URL, KEY=()=>PP_SB_KEY;
  async function anonRpc(fn,arg,ms){const c=new AbortController();const t=setTimeout(()=>c.abort(),ms||8000);try{const r=await fetch(SB()+'/rest/v1/rpc/'+fn,{method:'POST',signal:c.signal,headers:{apikey:KEY(),Authorization:'Bearer '+KEY(),'Content-Type':'application/json'},body:JSON.stringify(arg||{})});if(!r.ok)throw Error(r.status);return await r.json();}finally{clearTimeout(t)}}
  async function api(path,opts){await ppEnsureToken();const o=opts||{};o.headers={'Content-Type':'application/json',...(o.headers||{})};const r=await ppFetch(path,o);const t=await r.text();return t?JSON.parse(t):null;}
  const rpc=(fn,arg)=>api('/rest/v1/rpc/'+fn,{method:'POST',body:JSON.stringify(arg||{})});
  const waOpen=(w,phone,text)=>{const u='https://wa.me/'+String(phone||'').replace(/[^0-9]/g,'')+'?text='+encodeURIComponent(text);if(w&&!w.closed){w.location.href=u}else{location.href=u}};

  /* ---------- 1) customer store: details box in the cart + every order is issued as an invoice (V281) ---------- */
  if(!isMgr()){
    let lastLines=null,lastNote='';
    const CK='pp281-cust';
    const getC=()=>{try{return JSON.parse(localStorage.getItem(CK)||'null')||{}}catch(_){return {}}};
    const setC=c=>{try{localStorage.setItem(CK,JSON.stringify(c))}catch(_){}};
    const FLAG={'961':'<svg width="28" height="19" viewBox="0 0 30 20"><rect width="30" height="20" fill="#fff"/><rect width="30" height="5" fill="#e11"/><rect y="15" width="30" height="5" fill="#e11"/><path d="M15 6l3.6 7.4h-7.2z" fill="#0a8a3a"/><rect x="14.3" y="13" width="1.4" height="2" fill="#0a8a3a"/></svg>',
      '963':'<svg width="28" height="19" viewBox="0 0 30 20"><rect width="30" height="20" fill="#000"/><rect width="30" height="13.33" fill="#fff"/><rect width="30" height="6.67" fill="#007a3d"/><g fill="#ce1126"><path d="M8 8.4l.5 1.5h1.6l-1.3 1 .5 1.5-1.3-.9-1.3.9.5-1.5-1.3-1h1.6z"/><path d="M15 8.4l.5 1.5h1.6l-1.3 1 .5 1.5-1.3-.9-1.3.9.5-1.5-1.3-1h1.6z"/><path d="M22 8.4l.5 1.5h1.6l-1.3 1 .5 1.5-1.3-.9-1.3.9.5-1.5-1.3-1h1.6z"/></g></svg>',
      '':'🌐'};
    const cssC=document.createElement('style');cssC.textContent=`.pp281{background:#fff;border:1.5px solid #e8b53a;border-radius:18px;padding:16px;margin:12px 0;text-align:start}
.pp281 h3{margin:0 0 4px;font-size:18px}.pp281 .h{color:#6a6a70;font-size:14px;margin:0 0 10px;line-height:1.6}
.pp281 label{display:block;font-size:14px;font-weight:800;margin:10px 0 5px}.pp281 label i{font-style:normal;color:#999;font-weight:400}
.pp281 input[type=text],.pp281 input[type=tel]{width:100%;box-sizing:border-box;border:1px solid #d8d8de;border-radius:12px;padding:12px 14px;font:inherit;font-size:16px;background:#fff;color:#222}
.pp281 .tel{display:flex;gap:8px;direction:ltr}.pp281 .cc{display:flex;align-items:center;gap:6px;border:1px solid #d8d8de;border-radius:12px;padding:0 8px;background:#f6f6f8}
.pp281 .cc select{border:0;background:none;font:inherit;font-weight:800;font-size:15px;color:#222;padding:10px 0}.pp281 .tel input{flex:1;min-width:0}
.pp281 .sm{font-size:12.5px;color:#777;margin-top:6px}.pp281 .chk{display:flex;gap:10px;align-items:flex-start;margin-top:14px;font-size:14px;line-height:1.6;font-weight:400}
.pp281 .chk input{width:20px;height:20px;flex:none;margin-top:3px;accent-color:#c9971f}.pp281 .bad{border-color:#d32f2f!important;background:#fff6f6!important}
.pp281 .prv{font-size:12px;color:#999;margin-top:10px}
#pp281-m{position:fixed;inset:0;z-index:2147482000;background:#0008;display:flex;align-items:flex-end;justify-content:center}#pp281-m .bx{background:#f9f6ef;width:100%;max-width:520px;border-radius:20px 20px 0 0;padding:14px 14px max(14px,env(safe-area-inset-bottom));max-height:92vh;overflow:auto}
#pp281-m .go{width:100%;border:0;border-radius:14px;background:#16161a;color:#fff;font:inherit;font-weight:800;font-size:17px;padding:15px;cursor:pointer}#pp281-m .no{width:100%;border:0;background:none;color:#666;font:inherit;padding:12px;cursor:pointer}`;
    document.head.appendChild(cssC);
    function boxHtml(){const c=getC();const cc=c.cc!=null?c.cc:'961';
      return `<div class="pp281" id="pp281-box"><h3>${T('بياناتك لإرسال الفاتورة','Your details for the invoice')}</h3><p class="h">${T('نرجو كتابة الاسم ورقم الموبايل (واتساب) لنرسل لك الفاتورة وتأكيد الطلب.','Please enter your name and mobile (WhatsApp) number so we can send you the invoice and order confirmation.')}</p>
<label>${T('الاسم الكامل','Full name')} *</label><input type="text" id="pp281-n" autocomplete="name" maxlength="80" value="${esc(c.n||'')}">
<label>${T('اسم الشركة / المؤسسة','Company')} <i>(${T('اختياري','optional')})</i></label><input type="text" id="pp281-co" autocomplete="organization" maxlength="100" placeholder="${T('مثال: مؤسسة النور للكهرباء','e.g. Al-Nour Electric')}" value="${esc(c.co||'')}">
<label>${T('رقم الموبايل (واتساب)','Mobile (WhatsApp)')} *</label><div class="tel"><div class="cc"><span id="pp281-fl">${FLAG[cc]||FLAG['']}</span><select id="pp281-cc" aria-label="${T('رمز البلد','Country code')}"><option value="961">+961</option><option value="963">+963</option><option value="">${T('أخرى +','Other +')}</option></select></div><input type="tel" id="pp281-p" inputmode="tel" autocomplete="tel-national" maxlength="20" placeholder="${cc==='963'?'9xx xxx xxx':cc?'70 123 456':'+…'}" value="${esc(c.p||'')}"></div>
<div class="sm">${T('الرمز بيتعبّى تلقائياً حسب الفرع — ويمكن تغييره.','Country code is filled by branch — you can change it.')}</div>
<label class="chk"><input type="checkbox" id="pp281-o" ${c.o?'checked':''}><span>${T('أرغب باستلام العروض والخصومات على واتساب','I want to receive offers and discounts on WhatsApp')} <span style="color:#999">(${T('اختياري','optional')})</span></span></label>
<div class="prv">🔒 ${T('بياناتك بتنحفظ على جهازك للطلب الجاي، وما منشاركها مع أي جهة.','Your details are saved on this device for next time and never shared.')}</div></div>`;}
    function wire(root,branch){const s=root.querySelector('#pp281-cc');if(!s)return;const c=getC();s.value=c.cc!=null?c.cc:(branch==='SY'?'963':'961');const upd=()=>{root.querySelector('#pp281-fl').innerHTML=FLAG[s.value]||FLAG[''];root.querySelector('#pp281-p').placeholder=s.value==='963'?'9xx xxx xxx':s.value?'70 123 456':'+…';};s.onchange=()=>{c.cc=s.value;upd();};upd();
      root.querySelectorAll('input').forEach(i=>i.addEventListener('input',()=>{i.classList.remove('bad');save(root,false);}));}
    function save(root,strict){
      const g=id=>root.querySelector(id);const n=g('#pp281-n').value.trim(),co=g('#pp281-co').value.trim(),cc=g('#pp281-cc').value,p=g('#pp281-p').value.trim(),o=g('#pp281-o').checked;
      setC({n,co,cc,p,o});
      let d=p.replace(/\D/g,'');if(cc){d=d.replace(/^0+/,'');if(d.startsWith(cc)&&d.length>cc.length+6)d=d.slice(cc.length);d=cc+d;}
      const okN=n.length>=2,okP=d.length>=(cc==='963'?12:cc==='961'?10:8)&&d.length<=15;
      if(strict){g('#pp281-n').classList.toggle('bad',!okN);g('#pp281-p').classList.toggle('bad',!okP);if(!okN||!okP){(okN?g('#pp281-p'):g('#pp281-n')).focus();note(T('نرجو كتابة الاسم ورقم الموبايل بشكل صحيح','Please enter your name and a valid mobile number'));return null;}}
      return {name:n,company:co,phone:'+'+d,offers:o};
    }
    /* cart: put the box above the notes */
    const origDraw=drawCart;
    drawCart=function(){const r=origDraw.apply(this,arguments);try{const nb=document.querySelector('#view .pp64-notebox');if(nb&&!document.getElementById('pp281-box')){nb.insertAdjacentHTML('beforebegin',boxHtml());wire(document.getElementById('pp281-box'),'');}}catch(err){console.error(err)}return r;};
    /* sending from a product page (no box on screen): ask in a sheet */
    function ask(branch,go){
      document.getElementById('pp281-m')?.remove();const m=document.createElement('div');m.id='pp281-m';
      m.innerHTML=`<div class="bx">${boxHtml()}<button class="go" type="button">${T('إرسال الطلب','Send order')}</button><button class="no" type="button">${T('رجوع','Back')}</button></div>`;
      document.body.appendChild(m);wire(m,branch);
      m.querySelector('.no').onclick=()=>m.remove();m.addEventListener('click',e=>{if(e.target===m)m.remove();});
      m.querySelector('.go').onclick=()=>{const c=save(m,true);if(!c)return;m.remove();go(c);};
    }
    const origText=ppOrderTextFor;
    ppOrderTextFor=function(lines,n){try{lastLines=(lines||[]).filter(l=>l&&l.p).map(l=>({id:String(l.p.id),qty:Number(l.qty)||1,size:l.size||''}));lastNote=String(n||'');}catch(_){lastLines=null}return origText.apply(this,arguments);};
    async function place(phone,text,branch,lines,note,c){
      const w=window.open('about:blank','_blank');
      let r=null;try{r=await anonRpc('pp_place_order',{p_branch:branch,p_lines:lines,p_note:note||'',p_name:c.name,p_company:c.company||'',p_phone:c.phone,p_offers:!!c.offers},5000)}catch(_){}
      let msg;
      if(r&&r.no){
        msg=`🧾 ${T('طلب فاتورة جديد — يرجى المراجعة','New invoice request — please review')}\n${T('الزبون','Customer')}: ${c.name}${c.company?'\n'+T('الشركة','Company')+': '+c.company:''}\n${T('الهاتف','Phone')}: ${c.phone}\n${T('رقم الطلب','Order No.')}: ${r.no}\n${T('القيمة','Total')}: $${m2(r.total)}${note?'\n'+T('ملاحظة','Note')+': '+note:''}${r.code?'\nhttps://petrapowerstore.com/i/?'+r.code:''}`;
      }else{msg=text+'\n\n'+T('الاسم','Name')+': '+c.name+(c.company?' — '+c.company:'')+'\n'+T('الموبايل','Mobile')+': '+c.phone;}
      waOpen(w,phone,msg);
    }
    function send(phoneRaw,text,branch){
      if(!text)return;const phone=String(phoneRaw||'').replace(/[^0-9]/g,'');
      if(!phone){try{copyText(text)}catch(_){}note(T('رقم واتساب غير مضبوط. تم نسخ النص.','WhatsApp number missing. Order copied.'));return;}
      const br=branch||(phone.startsWith('963')?'SY':'LB');
      const lines=lastLines,nt=lastNote;lastLines=null;
      if(!lines||!lines.length){try{pp88Save()}catch(_){}waOpen(null,phone,text);return;}
      const box=document.getElementById('pp281-box');
      if(box&&box.offsetParent!==null){const c=save(box,true);if(!c)return;try{pp88Save()}catch(_){}place(phone,text,br,lines,nt,c);return;}
      ask(br,c=>{try{pp88Save()}catch(_){}place(phone,text,br,lines,nt,c);});
    }
    ppSendWA=function(branch,text){send(state.settings[branch==='SY'?'phoneSY':'phoneLB']||'',text,branch==='SY'?'SY':'LB');};
    ppSendPhone=function(phoneRaw,text){send(phoneRaw,text,null);};
  }

  /* ---------- 2) maintenance page for customers ---------- */
  const LOGO='/brand/petra-logo-flat.png';
  const WA_SVG='<svg viewBox="0 0 32 32" width="30" height="30"><circle cx="16" cy="16" r="16" fill="#25d366"/><path fill="#fff" d="M16 6.5a9.4 9.4 0 0 0-8.1 14.2L6.6 25.4l4.8-1.3A9.4 9.4 0 1 0 16 6.5zm0 17.2a7.8 7.8 0 0 1-4-1.1l-.3-.2-2.8.8.8-2.8-.2-.3A7.8 7.8 0 1 1 16 23.7zm4.3-5.8c-.2-.1-1.4-.7-1.6-.8s-.4-.1-.5.1l-.7.9c-.1.2-.3.2-.5.1a6.4 6.4 0 0 1-3.2-2.8c-.2-.4.2-.4.7-1.3.1-.2 0-.3 0-.4l-.7-1.7c-.2-.5-.4-.4-.5-.4h-.5a.9.9 0 0 0-.7.3 2.8 2.8 0 0 0-.9 2.1 4.9 4.9 0 0 0 1 2.6 11.2 11.2 0 0 0 4.3 3.8c1.6.7 2.2.7 3 .6a2.6 2.6 0 0 0 1.7-1.2 2.1 2.1 0 0 0 .1-1.2c0-.1-.2-.2-.4-.3z"/></svg>';
  function etaText(m){
    if(!m.eta||m.eta==='none'||!m.until)return'';
    const left=new Date(m.until)-Date.now();if(left<=0)return T('قريباً جداً','Very soon');
    const h=Math.ceil(left/36e5);if(h>48&&m.eta!=='date')return T('خلال '+Math.ceil(h/24)+' أيام','within '+Math.ceil(h/24)+' days');
    if(m.eta==='date'){const d=new Date(m.until);return T('بتاريخ ','On ')+d.toLocaleDateString('en-GB');}
    return h<=1?T('خلال ساعة','within an hour'):T('خلال '+h+' ساعة','within '+h+' hours');
  }
  function showMaint(m){
    if(document.getElementById('pp280-maint'))return;
    const st=document.createElement('style');st.textContent=`#pp280-maint{position:fixed;inset:0;z-index:2147483000;background:linear-gradient(#fffdf8,#f8f2e4);overflow:auto;font-family:inherit;direction:rtl;text-align:center}
#pp280-maint .in{max-width:460px;margin:0 auto;padding:48px 22px 28px;min-height:100%;display:flex;flex-direction:column;box-sizing:border-box}
#pp280-maint img.lg{width:170px;height:auto;margin:0 auto 22px}
#pp280-maint h1{font-size:25px;font-weight:800;color:#16161a;margin:0 0 12px;line-height:1.5}
#pp280-maint p.t{color:#55565c;font-size:16px;line-height:1.9;margin:0 0 20px;white-space:pre-line}
#pp280-maint .eta{border:1px solid #ead9a8;background:#fff;border-radius:16px;padding:12px 16px;color:#a8791a;font-weight:800;font-size:16px;margin:0 auto 14px;display:inline-block}
#pp280-maint .bar{height:7px;background:#ececec;border-radius:9px;overflow:hidden;width:80%;margin:0 auto 30px;direction:ltr}#pp280-maint .bar i{display:block;height:100%;background:#c9971f;border-radius:9px;margin-left:auto}
#pp280-maint h2{font-size:18px;font-weight:800;margin:6px 0 16px;color:#16161a}
#pp280-maint a.wa{display:flex;align-items:center;justify-content:center;gap:14px;background:#f0f0f3;border:1px solid #dcdce2;border-radius:16px;padding:14px;margin:0 0 12px;color:#111;text-decoration:none;font-weight:800;font-size:19px}
#pp280-maint .ft{margin-top:auto;padding-top:26px;color:#9a9aa2;font-size:13px}`;
    document.head.appendChild(st);
    const msg=String(m.msg||'').trim();let h1=T('نعمل على تجهيز تجربة أفضل لك','We are preparing a better experience for you'),body=T('المتجر قيد التحديث حالياً، وسيعود قريباً.\nشكراً لصبركم.','The store is being updated and will be back soon.\nThank you for your patience.');
    if(msg){const ls=msg.split('\n');h1=ls.shift().replace(/[.。]$/,'');body=ls.join('\n')||'';}
    const e=etaText(m);let pct=0;if(e&&m.from&&m.until){pct=Math.max(5,Math.min(95,(Date.now()-new Date(m.from))/(new Date(m.until)-new Date(m.from))*100));}
    const lb=String(state.settings.phoneLB||'').replace(/[^0-9]/g,''),sy=String(state.settings.phoneSY||'').replace(/[^0-9]/g,'');
    const d=document.createElement('div');d.id='pp280-maint';d.setAttribute('role','dialog');
    d.innerHTML=`<div class="in"><img class="lg" src="${LOGO}" alt="Petra Power Energy"><h1>${$e(h1)}</h1><p class="t">${$e(body)}</p>${e?`<div><div class="eta">⏳ ${T('العودة المتوقعة','Expected back')}: ${$e(e)}</div></div><div class="bar"><i style="width:${pct}%"></i></div>`:''}${m.wa!==false&&(lb||sy)?`<h2>${T('للاستفسارات والطلبات، تواصل معنا','For enquiries and orders, contact us')}</h2>${lb?`<a class="wa" href="https://wa.me/${lb}" target="_blank" rel="noopener">${WA_SVG}<span>${T('لبنان','Lebanon')}</span></a>`:''}${sy?`<a class="wa" href="https://wa.me/${sy}" target="_blank" rel="noopener">${WA_SVG}<span>${T('سوريا','Syria')}</span></a>`:''}`:''}<div class="ft">Petra Power Energy</div></div>`;
    document.body.appendChild(d);document.documentElement.style.overflow='hidden';
  }
  async function checkMaint(){
    if(isMgr()||sess())return;
    try{const r=await fetch(SB()+'/rest/v1/pp_site_flags?select=maintenance&id=eq.1',{headers:{apikey:KEY(),Authorization:'Bearer '+KEY()},cache:'no-store'});const j=await r.json();const m=j&&j[0]&&j[0].maintenance;
      if(m&&m.on)showMaint(m);else{document.getElementById('pp280-maint')?.remove();document.documentElement.style.overflow='';}}catch(_){}
  }
  if(!isMgr()){checkMaint();setInterval(checkMaint,5*60*1000);}

  /* ---------- 3) owner screens (Petra Admin only) ---------- */
  if(!isMgr())return;
  const css=document.createElement('style');css.textContent=`
#pp280{position:fixed;inset:0;z-index:100000;background:#fffdf8;direction:rtl;display:flex;flex-direction:column;font-family:inherit;color:#16161a}
#pp280 .hd{background:#13213f;color:#fff;display:flex;align-items:center;gap:10px;padding:12px 14px;padding-top:max(12px,env(safe-area-inset-top))}
#pp280 .hd b{font-size:17px;flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}#pp280 .hd img{height:34px}#pp280 .hd .lk{background:#2a2410;color:#e8b53a;border-radius:12px;padding:3px 10px;font-size:12px;font-weight:700}
#pp280 .hd button{background:none;border:0;color:#fff;font-size:22px;padding:4px 8px;cursor:pointer}
#pp280 .tabs{display:flex;background:#fff;border-bottom:1px solid #eee}#pp280 .tabs button{flex:1;background:none;border:0;padding:14px 4px;font:inherit;font-weight:800;font-size:15px;color:#666;border-bottom:3px solid transparent;cursor:pointer}
#pp280 .tabs button.on{color:#16161a;border-color:#e8b53a}#pp280 .bd{background:#d32f2f;color:#fff;border-radius:10px;padding:0 7px;font-size:12px;margin-inline-start:5px}
#pp280 .sc{flex:1;overflow:auto;padding:12px 12px 100px}
#pp280 .cd{background:#fff;border:1px solid #ece6d6;border-radius:16px;padding:14px;margin-bottom:10px}
#pp280 .row{display:flex;align-items:center;gap:8px}#pp280 .sp{flex:1}
#pp280 .mu{color:#888;font-size:13px}#pp280 .pill{background:#fff3cf;color:#a8791a;border-radius:10px;padding:3px 10px;font-size:12px;font-weight:800}
#pp280 .btn,#pp280-pop .btn{border:0!important;border-radius:12px!important;padding:11px 16px;font:inherit;font-weight:800;cursor:pointer;background:#13213f!important;color:#fff!important;box-shadow:none}
#pp280 .btn.y{background:#e8b53a!important;color:#13213f!important}#pp280 .btn.o,#pp280-pop .btn.o{background:#fff!important;color:#13213f!important;border:1.5px solid #13213f!important}#pp280 .btn.r{background:#fff!important;color:#c62828!important;border:1.5px solid #e9b4b4!important}#pp280 .btn.fab{color:#e8b53a!important}
#pp280 .fab{position:absolute;bottom:max(18px,env(safe-area-inset-bottom));left:18px;box-shadow:0 6px 18px #0003;border-radius:30px;padding:14px 22px;color:#e8b53a}
#pp280 input,#pp280 select,#pp280 textarea{font:inherit;border:1px solid #ddd;border-radius:10px;padding:8px 10px;background:#fff;box-sizing:border-box}
#pp280 .it{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:10px 0;border-bottom:1px solid #f0ece2}#pp280 .it .nm{flex:1 1 calc(100% - 70px)!important}#pp280 .it input:first-of-type{margin-inline-start:62px}
#pp280 .it img{width:54px;height:54px;object-fit:contain;background:#13213f;border-radius:8px;padding:3px;flex:none}
#pp280 .it .nm{flex:1;min-width:0}#pp280 .it .nm b{display:block;font-size:14px}#pp280 .it .nm span{font-size:11px;color:#888;direction:ltr;display:block;text-align:right;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#pp280 .it input{width:58px;text-align:center;direction:ltr;padding:7px 4px}#pp280 .it input.pr{width:70px}
#pp280 .ic{background:#fff6dc;border:0;border-radius:10px;padding:7px 8px;cursor:pointer;font-size:15px}
#pp280 .tot{background:#13213f;color:#fff;border-radius:16px;padding:16px;display:flex;font-weight:800;font-size:18px;margin:10px 0}#pp280 .tot b{color:#e8b53a;margin-inline-start:auto;font-size:22px;direction:ltr}
#pp280 .grid2{display:grid;grid-template-columns:1fr 1fr;gap:8px}
#pp280 .bal{font-size:30px;font-weight:800;direction:ltr;text-align:center}#pp280 .neg{color:#c62828}#pp280 .pos{color:#2e7d32}
#pp280 .tg{display:inline-flex;border:1px solid #ddd;border-radius:12px;overflow:hidden}#pp280 .tg button{border:0;background:#fff;padding:7px 12px;font:inherit;font-weight:700;cursor:pointer}#pp280 .tg button.on{background:#13213f;color:#fff}
#pp280-pop{position:fixed;inset:0;z-index:100001;background:#0008;display:flex;align-items:flex-end;justify-content:center;direction:rtl}
#pp280-pop .bx{background:#fff;width:100%;max-width:560px;border-radius:20px 20px 0 0;padding:16px;max-height:85vh;overflow:auto;padding-bottom:max(16px,env(safe-area-inset-bottom))}
#pp280-pop h3{margin:0 0 4px;font-size:18px}#pp280-pop .ln{display:flex;gap:8px;padding:10px 6px;border-bottom:1px solid #f2f2f2;align-items:center}#pp280-pop .ln.f{background:#fff8e1;border-radius:8px}
#pp280-pop input,#pp280-pop select,#pp280-pop textarea{font:inherit;border:1px solid #ddd;border-radius:10px;padding:10px;width:100%;box-sizing:border-box;margin:5px 0}
#pp280-pop .btn{border:0;border-radius:12px;padding:12px 16px;font:inherit;font-weight:800;cursor:pointer;background:#13213f;color:#fff}#pp280-pop .btn.o{background:#fff;color:#13213f;border:1.5px solid #13213f}
#pp280-pop .pick{cursor:pointer}#pp280-pop .pick:hover{background:#fafafa}
#pp280 .chip{border:1px solid #ddd;background:#fff;border-radius:20px;padding:8px 14px;font:inherit;cursor:pointer;margin:3px}#pp280 .chip.on{background:#c9971f;color:#fff;border-color:#c9971f}
#pp280 .sw{width:52px;height:30px;border-radius:15px;border:0;position:relative;cursor:pointer;background:#ccc;flex:none}#pp280 .sw i{position:absolute;top:3px;right:3px;width:24px;height:24px;border-radius:50%;background:#fff;transition:.2s}
#pp280 .sw.on{background:#2e7d32}#pp280 .sw.on i{right:25px}#pp280 .sw.red{background:#d32f2f}
#pp280 table.lg{width:100%;border-collapse:collapse;font-size:12px}#pp280 table.lg th{color:#888;font-weight:600;padding:6px 3px;border-bottom:1px solid #e4dfd2;text-align:right}#pp280 table.lg td{padding:8px 3px;border-bottom:1px solid #f0ede4;text-align:right;vertical-align:top}#pp280 table.lg .n{direction:ltr;text-align:left;font-weight:700;white-space:nowrap}#pp280 table.lg .dr{color:#b3261e}#pp280 table.lg .cr{color:#2e7d32}#pp280 table.lg tr.t td{font-weight:800;font-size:13px;border:0;padding-top:10px}
#pp280 .ctabs{display:flex;border:1px solid #d6d1c4;border-radius:12px;overflow:hidden;background:#fff;margin:10px 0}#pp280 .ctabs button{flex:1;border:0!important;border-radius:0!important;padding:10px 0!important;font-size:13px!important;font-weight:600!important;background:#fff!important;color:#15233f!important}#pp280 .ctabs button.on{background:#15233f!important;color:#fff!important}
#pp280 .adj input{width:84px;text-align:center;direction:ltr}
#pp280 .sg .chip{border-radius:12px;padding:9px 4px;margin:0;font-weight:700;color:#15233f;border:1.5px solid #d6d1c4}#pp280 .sg .chip.on{background:#15233f;color:#fff;border-color:#15233f}`;
  document.head.appendChild(css);

  const S={ctab:'stmt',tab:'new',drafts:[],sent:[],customers:[],payments:[],cur:null,cust:null};
  const BRN={LB:'لبنان – بيروت',SY:'سوريا – دمشق'};
  const ago=t=>{const s=(Date.now()-new Date(t))/1000;if(s<3600)return 'منذ '+Math.max(1,Math.round(s/60))+' دقيقة';if(s<86400)return 'منذ '+Math.round(s/3600)+' ساعة';return new Date(t).toLocaleDateString('en-GB');};
  const custOf=id=>S.customers.find(c=>c.id===id);
  const balOf=id=>S.sent.filter(i=>i.customer_id===id&&i.kind==='invoice').reduce((a,i)=>a+Number(i.total),0)-S.payments.filter(p=>p.customer_id===id).reduce((a,p)=>a+Number(p.amount),0);
  const sum=items=>Math.round((items||[]).reduce((a,x)=>a+Number(x.qty||0)*Number(x.price||0),0)*100)/100;
  /* V285: discount + TVA are per invoice (never stored on the customer). adj={dt:'pct'|'amt',dv,vat} */
  const adjOf=v=>{const a=(v&&v.adj)||{};return {dt:a.dt==='amt'?'amt':'pct',dv:Math.max(0,Number(a.dv)||0),vat:Math.max(0,Math.min(100,Number(a.vat)||0))};};
  function calc(v){const sub=sum(v.items),a=adjOf(v);let disc=0;if(a.dv>0)disc=a.dt==='pct'?Math.round(sub*Math.min(a.dv,100))/100:Math.min(Math.round(a.dv*100)/100,sub);disc=Math.round(disc*100)/100;const after=Math.round((sub-disc)*100)/100;const vat=a.vat>0?Math.round(Math.round(after*a.vat)/100*100)/100:0;return {sub,disc,after,vat,total:Math.round((after+vat)*100)/100};}
  const signOf=v=>(v&&(v.sign==='ibrahim'||v.sign==='both'))?v.sign:'ahmad';
  const adjRow=v=>{const a=adjOf(v);return (a.dv>0||a.vat>0)?{dt:a.dt,dv:a.dv,vat:a.vat}:{};};
  function pop(html){closePop();const d=document.createElement('div');d.id='pp280-pop';d.innerHTML=`<div class="bx">${html}</div>`;d.addEventListener('click',e=>{if(e.target===d)closePop()});document.body.appendChild(d);return d;}
  function closePop(){document.getElementById('pp280-pop')?.remove();}

  async function load(){
    const [inv,cus,pay]=await Promise.all([
      api('/rest/v1/pp_invoices?select=*&status=neq.void&order=created_at.desc&limit=1000'),
      api('/rest/v1/pp_customers?select=*&order=name.asc'),
      api('/rest/v1/pp_payments?select=*&order=paid_on.desc')]);
    S.drafts=inv.filter(i=>i.status==='draft');S.sent=inv.filter(i=>i.status==='sent');S.customers=cus;S.payments=pay;
  }
  function shell(title,body,back){
    let el=document.getElementById('pp280');if(!el){el=document.createElement('div');el.id='pp280';document.body.appendChild(el);document.documentElement.style.overflow='hidden';}
    el.innerHTML=`<div class="hd">${back?`<button data-x="back" aria-label="رجوع">→</button>`:`<img src="${LOGO}" alt="">`}<b>${title}</b><span class="lk">🔒 للمالك</span><button data-x="close" aria-label="إغلاق">✕</button></div>${body}`;
    return el;
  }
  function close(){document.getElementById('pp280')?.remove();closePop();document.documentElement.style.overflow='';}

  /* list screen */
  function home(){
    const nD=S.drafts.length;
    let list='';
    if(S.tab==='new'){
      list=S.drafts.map(i=>{const c=custOf(i.customer_id);return `<div class="cd"><div class="row"><b style="font-size:17px">${$e(c?c.name:(i.source==='store'?'طلب من المتجر':'مسودة'))}</b><span class="sp"></span><span class="pill">${i.source==='store'?'طلب متجر':'مسودة'}</span></div><div class="mu" style="margin:6px 0 10px">${(i.items||[]).length} بنود · ${BRN[i.branch]} · ${ago(i.created_at)}${i.order_no?` · <span dir="ltr">${i.order_no}</span>`:''}</div><div class="row"><b style="font-size:20px;direction:ltr">$${m2(i.total)}</b><span class="sp"></span><button class="btn y" data-x="open" data-id="${i.id}">راجع وأرسل ←</button></div></div>`}).join('')||'<div class="mu" style="text-align:center;padding:30px">ما في طلبات جديدة.</div>';
      list+='<div class="mu" style="text-align:center;margin-top:8px">طلبات الزبائن من المتجر بتوصل هون لحالها، محسوبة وجاهزة.</div>';
    }else if(S.tab==='inv'){
      list=S.sent.map(i=>{const c=custOf(i.customer_id);return `<div class="cd pick" data-x="sentinv" data-id="${i.id}"><div class="row"><b dir="ltr">${$e(i.number)}</b><span class="mu">${i.kind==='quote'?' · عرض سعر':''}</span><span class="sp"></span><b dir="ltr">$${m2(i.total)}</b></div><div class="mu">${$e(c?c.name:'—')} · ${new Date(i.sent_at).toLocaleDateString('en-GB')}</div></div>`}).join('')||'<div class="mu" style="text-align:center;padding:30px">ما في فواتير بعد.</div>';
    }else{
      list=`<input id="pp280-cq" placeholder="🔍 بحث بالاسم أو الرقم" style="width:100%;margin-bottom:10px"><div id="pp280-cl"></div><button class="btn o" data-x="newcust" style="width:100%">＋ زبون جديد</button>`;
    }
    const el=shell('الفواتير',`<div class="tabs"><button data-x="tab" data-t="new" class="${S.tab==='new'?'on':''}">طلبات جديدة${nD?`<span class="bd">${nD}</span>`:''}</button><button data-x="tab" data-t="inv" class="${S.tab==='inv'?'on':''}">الفواتير</button><button data-x="tab" data-t="cus" class="${S.tab==='cus'?'on':''}">الزبائن</button></div><div class="sc">${list}</div><button class="btn fab" data-x="newinv">＋ فاتورة جديدة</button>`);
    if(S.tab==='cus'){const q=el.querySelector('#pp280-cq');const draw=()=>{const s=q.value.trim().toLowerCase();el.querySelector('#pp280-cl').innerHTML=S.customers.filter(c=>!s||(c.name+' '+(c.phone||'')).toLowerCase().includes(s)).map(c=>{const b=balOf(c.id);return `<div class="cd pick" data-x="cust" data-id="${c.id}"><div class="row"><b>${$e(c.name)}</b><span class="sp"></span><b dir="ltr" class="${b>0.004?'neg':''}">$${m2(b)}</b></div><div class="mu">${c.company?$e(c.company)+' · ':''}<span dir="ltr">${$e(c.phone||'')}</span> · ${BRN[c.branch]}${c.offers?' · 📣 عروض':''}${c.source==='store'?' · من المتجر':''}</div></div>`}).join('')||'<div class="mu" style="text-align:center;padding:20px">ما في زبائن.</div>';};q.oninput=draw;draw();}
  }
  async function openHome(){shell('الفواتير','<div class="sc"><div class="mu" style="text-align:center;padding:40px">جاري التحميل…</div></div>');try{await load();home();}catch(err){shell('الفواتير',`<div class="sc"><div class="cd">تعذّر التحميل: ${$e(err.message)}<br><br>تأكد إنك داخل بحساب المالك.</div></div>`);}}

  /* product helpers */
  function prodItem(p,size){
    const full=String(p.nameAr||p.nameEn||'');const nm=full.split(' – ')[0];let spec=full.slice(nm.length+3).trim();
    if(size&&spec)spec=spec.replace(/\d+(\.\d+)?A\s*-\s*\d+(\.\d+)?A/,size);
    const sp=p.sizePrices&&size&&p.sizePrices[size]!=null?Number(p.sizePrices[size]):Number(p.price||0);
    return {product_id:String(p.id),code:p.productCode||p.sku||'',name:nm,spec:[spec,[p.brand,p.model].filter(Boolean).join(' '),p.productCode].filter(Boolean).join(' · '),size:size||null,img:(p.images||[])[1]||(p.images||[])[0]||'',qty:1,price:sp};
  }
  const storePrice=it=>{const p=(state.products||[]).find(x=>String(x.id)===String(it.product_id));if(!p)return null;return p.sizePrices&&it.size&&p.sizePrices[it.size]!=null?Number(p.sizePrices[it.size]):Number(p.price||0);};

  /* review / edit screen */
  function review(){
    const v=S.cur,c=custOf(v.customer_id);v.fx=v.fx||{show:false};
    const cur=v.branch==='SY'?'SYP':'LBP';const A=adjOf(v),K=calc(v),SG=signOf(v);
    const items=(v.items||[]).map((it,k)=>`<div class="it"><img src="${$e(it.img)}" alt="" onerror="this.style.visibility='hidden'"><div class="nm"><b>${$e(it.name)}${it.size?` · <span dir="ltr">${$e(it.size)}</span>`:''}</b><span>${$e(it.code||'')}</span></div><input type="number" inputmode="numeric" min="1" value="${it.qty}" data-k="${k}" data-f="qty" aria-label="الكمية"><input class="pr" type="number" inputmode="decimal" step="0.01" value="${it.price}" data-k="${k}" data-f="price" aria-label="السعر"><button class="ic" data-x="hist" data-k="${k}" title="آخر سعر">🕘</button><button class="ic" data-x="rm" data-k="${k}" title="حذف" style="background:#fdecec">✕</button></div>`).join('');
    shell(v.number?'فاتورة '+v.number:(v.order_no?'طلب '+v.order_no:'فاتورة جديدة'),`<div class="sc">
<div class="cd pick" data-x="pickcust"><div class="row"><b style="font-size:17px">${c?$e(c.name):'👤 اختر الزبون'}</b><span class="sp"></span><span class="mu" dir="ltr">${c?$e(c.phone||''):''}</span></div><div class="row mu" style="margin-top:6px"><span>${BRN[v.branch]}</span><span class="sp"></span><span class="tg"><button data-x="kind" data-v="invoice" class="${v.kind!=='quote'?'on':''}">فاتورة</button><button data-x="kind" data-v="quote" class="${v.kind==='quote'?'on':''}">عرض سعر</button></span></div>${!c?'<div class="mu" style="margin-top:6px;color:#c62828">لازم تختار أو تضيف الزبون قبل الإرسال.</div>':''}</div>
<div class="cd" style="padding:4px 12px">${items||'<div class="mu" style="padding:14px;text-align:center">ما في بنود.</div>'}<button class="btn o" data-x="additem" style="width:100%;margin:10px 0">＋ إضافة بند</button></div>
<div class="cd"><div class="row"><span>إظهار ما يعادل ${v.branch==='SY'?'بالليرة السورية':'بالليرة اللبنانية'}</span><span class="sp"></span><button class="sw ${v.fx.show?'on':''}" data-x="fx" aria-label="إظهار"><i></i></button></div>${v.fx.show?`<div class="row" style="margin-top:10px"><span class="mu">سعر الصرف اليوم: 1 USD =</span><input id="pp280-rate" type="number" inputmode="numeric" value="${v.fx.rate||''}" style="width:110px;direction:ltr"><span class="mu">${cur}</span></div>${localStorage.getItem('pp280-rate-'+v.branch)?`<div class="mu" style="margin-top:4px">آخر سعر كتبته: ${$e(localStorage.getItem('pp280-rate-'+v.branch))}</div>`:''}`:''}</div>
<div class="cd adj" id="pp285-box"><div class="row"><span>المجموع</span><span class="sp"></span><b id="pp285-sub" dir="ltr">$${m2(K.sub)}</b></div>
<div class="row" style="margin-top:10px"><div><span>🏷️ حسم على الفاتورة</span><div class="mu">اختياري · ما بينحفظ على الزبون</div></div><span class="sp"></span><span class="tg"><button data-x="dt" data-v="pct" class="${A.dt==='pct'?'on':''}">%</button><button data-x="dt" data-v="amt" class="${A.dt==='amt'?'on':''}">$</button></span><input id="pp285-dv" type="number" inputmode="decimal" min="0" step="0.01" value="${A.dv||''}" placeholder="0" aria-label="الحسم"></div>
<div class="row" style="margin-top:6px"><span class="mu">قيمة الحسم</span><span class="sp"></span><b id="pp285-disc" class="neg" dir="ltr">${K.disc>0?'−$'+m2(K.disc):'—'}</b></div>
<div class="row" style="margin-top:10px"><div><span>TVA %</span><div class="mu">اكتب النسبة · فاضي = ما بيظهر بالفاتورة</div></div><span class="sp"></span><input id="pp285-vat" type="number" inputmode="decimal" min="0" max="100" step="0.01" value="${A.vat||''}" placeholder="0" aria-label="TVA"></div>
<div class="row" style="margin-top:6px"><span class="mu">قيمة TVA</span><span class="sp"></span><b id="pp285-vatv" dir="ltr">${K.vat>0?'+$'+m2(K.vat):'—'}</b></div></div>
<div class="cd"><div style="font-weight:700;font-size:15px">✍️ التوقيع على الفاتورة</div><div class="mu">مين بيظهر توقيعه تحت الفاتورة</div><div class="sg" style="display:flex;gap:8px;margin-top:10px">${[['ahmad','أحمد'],['ibrahim','إبراهيم'],['both','الاثنين']].map(([k,l])=>`<button class="chip ${SG===k?'on':''}" data-x="sign" data-v="${k}" style="flex:1">${l}</button>`).join('')}</div></div>
<div class="tot"><span>الإجمالي</span><b id="pp285-tot">$${m2(K.total)}</b></div>
<div class="grid2"><button class="btn o" data-x="preview">👁 معاينة PDF</button><button class="btn" data-x="send">${v.status==='sent'?'✅ حفظ وإعادة إرسال':'✅ موافق وإرسال'}</button></div>
${v.status==='sent'?`<div class="mu" style="margin-top:8px;text-align:center">بيضل نفس الرقم <b dir="ltr">${$e(v.number)}</b> ونفس الرابط — الزبون بيشوف النسخة المعدّلة.</div>`:`<div class="grid2" style="margin-top:8px"><button class="btn o" data-x="save">💾 حفظ مسودة</button>${v.id?'<button class="btn r" data-x="del">🗑️ حذف المسودة</button>':'<span></span>'}</div>`}
<div class="mu" style="margin-top:12px;text-align:center">الحسم وTVA بيبينوا للزبون كسطر مستقل بس إذا كتبت رقم. وما بينحفظوا على الزبون.</div></div>`,true);
  }
  function readInputs(){const el=document.getElementById('pp280');if(!el||!S.cur)return;el.querySelectorAll('.it input').forEach(i=>{const it=S.cur.items[+i.dataset.k];if(!it)return;const n=Number(i.value);it[i.dataset.f]=i.dataset.f==='qty'?Math.max(1,Math.round(n||1)):Math.max(0,Math.round((n||0)*100)/100);});const r=el.querySelector('#pp280-rate');if(r&&S.cur.fx){S.cur.fx.rate=Number(r.value)||0;}const dv=el.querySelector('#pp285-dv'),vt=el.querySelector('#pp285-vat');if(dv||vt){const a=adjOf(S.cur);if(dv)a.dv=Math.max(0,Number(dv.value)||0);if(vt)a.vat=Math.max(0,Math.min(100,Number(vt.value)||0));S.cur.adj=a;}}
  function refreshTot(){readInputs();const K=calc(S.cur),g=id=>document.getElementById(id);if(!g('pp285-tot'))return;g('pp285-sub').textContent='$'+m2(K.sub);g('pp285-disc').textContent=K.disc>0?'−$'+m2(K.disc):'—';g('pp285-vatv').textContent=K.vat>0?'+$'+m2(K.vat):'—';g('pp285-tot').textContent='$'+m2(K.total);}
  document.addEventListener('input',e=>{if(e.target.closest&&e.target.closest('#pp280 .it, #pp285-box'))refreshTot();},true);
  async function saveCur(){
    readInputs();const v=S.cur;const row={branch:v.branch,kind:v.kind||'invoice',customer_id:v.customer_id||null,items:v.items||[],total:calc(v).total,adj:adjRow(v),sign:signOf(v),fx:v.fx||{show:false},note:v.note||''};
    if(v.fx&&v.fx.show&&v.fx.rate)localStorage.setItem('pp280-rate-'+v.branch,String(v.fx.rate));
    if(v.id){await api('/rest/v1/pp_invoices?id=eq.'+v.id,{method:'PATCH',headers:{Prefer:'return=representation'},body:JSON.stringify(row)});}
    else{const r=await api('/rest/v1/pp_invoices',{method:'POST',headers:{Prefer:'return=representation'},body:JSON.stringify({...row,status:'draft',source:'admin'})});v.id=r[0].id;v.token=r[0].token;v.code=r[0].code;v.created_at=r[0].created_at;}
    v.total=row.total;v.adj=row.adj;
  }
  function previewData(v){const c=custOf(v.customer_id);return {number:v.number||'— مسودة —',kind:v.kind,branch:v.branch,order_no:v.order_no,customer:c?c.name:'—',phone:c?c.phone:'',date:new Date().toLocaleDateString('en-GB'),items:v.items,total:calc(v).total,adj:adjRow(v),sign:signOf(v),fx:v.fx};}

  /* customer picker / new customer */
  function pickCustomer(onPick,branch){
    const d=pop(`<h3>اختر الزبون</h3><input id="pp280-pq" placeholder="🔍 الاسم أو الرقم"><div id="pp280-pl"></div><button class="btn o" data-y="new" style="width:100%;margin-top:10px">＋ زبون جديد</button>`);
    const q=d.querySelector('#pp280-pq');const draw=()=>{const s=q.value.trim().toLowerCase();d.querySelector('#pp280-pl').innerHTML=S.customers.filter(c=>!s||(c.name+' '+(c.phone||'')).toLowerCase().includes(s)).map(c=>`<div class="ln pick" data-y="c" data-id="${c.id}"><b class="sp" style="flex:1">${$e(c.name)}</b><span class="mu" dir="ltr">${$e(c.phone||'')}</span></div>`).join('')||'<div class="mu" style="padding:12px">ما في نتائج.</div>';};q.oninput=draw;draw();
    d.addEventListener('click',e=>{const t=e.target.closest('[data-y]');if(!t)return;if(t.dataset.y==='c'){closePop();onPick(custOf(t.dataset.id));}if(t.dataset.y==='new')editCustomer(null,onPick,branch);});
  }
  function editCustomer(c,after,branch){
    const d=pop(`<h3>${c?'تعديل الزبون':'زبون جديد'}</h3><input id="f-n" placeholder="الاسم / الشركة" value="${$e(c?c.name:'')}"><input id="f-p" placeholder="رقم الواتساب مع رمز الدولة +961…" dir="ltr" value="${$e(c?c.phone:'')}"><select id="f-b"><option value="LB">لبنان – بيروت</option><option value="SY">سوريا – دمشق</option></select><textarea id="f-t" placeholder="ملاحظات (اختياري)">${$e(c?c.notes||'':'')}</textarea><div class="row" style="display:flex;gap:8px;margin-top:8px"><button class="btn" data-y="ok" style="flex:1">💾 حفظ</button><button class="btn o" data-y="no" style="flex:1">إلغاء</button></div>`);
    d.querySelector('#f-b').value=c?c.branch:(branch||'LB');
    d.addEventListener('click',async e=>{const t=e.target.closest('[data-y]');if(!t)return;if(t.dataset.y==='no'){closePop();return;}
      const row={name:d.querySelector('#f-n').value.trim(),phone:d.querySelector('#f-p').value.trim(),branch:d.querySelector('#f-b').value,notes:d.querySelector('#f-t').value.trim()};
      if(!row.name){note('اكتب اسم الزبون');return;}
      try{let r;if(c){r=await api('/rest/v1/pp_customers?id=eq.'+c.id,{method:'PATCH',headers:{Prefer:'return=representation'},body:JSON.stringify(row)});Object.assign(c,r[0]);}else{r=await api('/rest/v1/pp_customers',{method:'POST',headers:{Prefer:'return=representation'},body:JSON.stringify(row)});S.customers.push(r[0]);S.customers.sort((a,b)=>a.name.localeCompare(b.name));}
        closePop();note('تم الحفظ ✓');after&&after(c||r[0]);}catch(err){note('ما انحفظ: '+err.message);}});
  }
  function setCustomer(c){
    const v=S.cur;if(!c)return;v.customer_id=c.id;v.branch=c.branch||v.branch;
    review();
  }
  /* last price popup (like F1) */
  function history(k){
    readInputs();const v=S.cur,it=v.items[k];const c=custOf(v.customer_id);
    const rows=[];for(const i of S.sent){if(i.id===v.id||i.kind!=='invoice')continue;if(v.customer_id&&i.customer_id!==v.customer_id)continue;for(const x of (i.items||[]))if(String(x.product_id)===String(it.product_id)&&(x.size||'')===(it.size||'')){rows.push({p:x.price,n:i.number,d:i.sent_at});break;}if(rows.length>=3)break;}
    const sp=storePrice(it);
    const d=pop(`<h3>${$e(it.name)} · <span dir="ltr">${$e(it.code||'')}</span></h3><div class="mu" style="margin-bottom:8px">${c?'آخر أسعار فواتيرك لـ «'+$e(c.name)+'»':'آخر أسعار فواتيرك (اختر زبون لتشوف أسعاره هو)'}</div>${rows.map((r,j)=>`<div class="ln ${j===0?'f':''}"><span style="width:70px">${j===0?'آخر سعر':'قبلها'}</span><b dir="ltr" style="width:80px">$${m2(r.p)}</b><span class="mu" dir="ltr" style="flex:1;text-align:left">${$e(r.n)} · ${new Date(r.d).toLocaleDateString('en-GB')}</span></div>`).join('')||'<div class="mu" style="padding:10px">ما في سعر سابق لهالزبون.</div>'}<div class="mu" style="margin:10px 0">سعر المتجر اليوم: <b dir="ltr">${sp!=null?'$'+m2(sp):'—'}</b></div><div style="display:flex;gap:8px">${rows[0]?`<button class="btn" data-y="use" data-p="${rows[0].p}" style="flex:1">استعمل $${m2(rows[0].p)}</button>`:''}${sp!=null?`<button class="btn o" data-y="use" data-p="${sp}" style="flex:1">سعر المتجر</button>`:''}<button class="btn o" data-y="no" style="flex:1">إلغاء</button></div>`);
    d.addEventListener('click',e=>{const t=e.target.closest('[data-y]');if(!t)return;if(t.dataset.y==='use'){it.price=Number(t.dataset.p);closePop();review();}else closePop();});
  }
  /* add item */
  function addItem(){
    readInputs();
    const d=pop(`<h3>إضافة بند</h3><input id="pp280-aq" placeholder="🔍 الكود PP-0004 أو الاسم"><div id="pp280-al"></div>`);
    const q=d.querySelector('#pp280-aq');const draw=()=>{const s=q.value.trim().toLowerCase();const ps=(state.products||[]).filter(p=>p.active!==false&&!p.demoOnly&&(!s||((p.productCode||'')+' '+(p.sku||'')+' '+(p.nameAr||'')+' '+(p.nameEn||'')).toLowerCase().includes(s))).slice(0,40);
      d.querySelector('#pp280-al').innerHTML=ps.map(p=>{const sizes=p.sizePrices?Object.keys(p.sizePrices):[];const opts=sizes.length?sizes:[''];return opts.map(sz=>`<div class="ln pick" data-y="add" data-id="${$e(p.id)}" data-s="${$e(sz)}"><img src="${$e((p.images||[])[1]||(p.images||[])[0]||'')}" style="width:40px;height:40px;object-fit:contain" alt=""><span style="flex:1"><b>${$e(String(p.nameAr||'').split(' – ')[0])}</b>${sz?` · <b dir="ltr">${$e(sz)}</b>`:''}<br><span class="mu" dir="ltr">${$e(p.productCode||'')}</span></span><b dir="ltr">$${m2(sz?p.sizePrices[sz]:p.price)}</b></div>`).join('')}).join('')||'<div class="mu" style="padding:12px">ما في نتائج.</div>';};
    q.oninput=draw;draw();setTimeout(()=>q.focus(),50);
    d.addEventListener('click',e=>{const t=e.target.closest('[data-y="add"]');if(!t)return;const p=state.products.find(x=>String(x.id)===t.dataset.id);if(!p)return;const it=prodItem(p,t.dataset.s);S.cur.items.push(it);closePop();review();});
  }
  /* approve & send */
  async function approveSend(){
    readInputs();const v=S.cur,c=custOf(v.customer_id);const resend=v.status==='sent';
    if(!c){note('اختر الزبون أول');return;}if(!(v.items||[]).length){note('ما في بنود');return;}
    if(!c.phone){note('الزبون ما عنده رقم واتساب — عدّل الزبون وزيد رقمه');return;}
    const w=window.open('about:blank','_blank');
    try{await saveCur();const n=await rpc('pp_invoice_send',{p_id:v.id});v.number=n;v.status='sent';
      const txt=`مرحباً \u2068${c.name}\u2069،\n${v.kind==='quote'?'عرض السعر':'فاتورتكم'}${resend?' المعدّلة':''} من \u2066Petra\u00A0Power\u00A0Energy\u2069\n${v.kind==='quote'?'رقم العرض':'رقم الفاتورة'}: \u2066${n}\u2069\nالقيمة: \u2066$${m2(calc(v).total)}\u2069\nhttps://petrapowerstore.com/i/?${v.code}`;
      waOpen(w,c.phone,txt);note('انبعتت ✓');await load();S.tab='inv';home();}
    catch(err){try{w&&w.close()}catch(_){}note('ما انبعتت: '+err.message);}
  }
  /* sent invoice actions */
  function sentInvoice(id){
    const i=S.sent.find(x=>x.id===id);if(!i)return;const c=custOf(i.customer_id);const url='https://petrapowerstore.com/i/?'+i.code;
    const d=pop(`<h3 dir="ltr" style="text-align:right">${$e(i.number)}</h3><div class="mu">${$e(c?c.name:'')} · $${m2(i.total)} · ${new Date(i.sent_at).toLocaleDateString('en-GB')}</div><div style="display:grid;gap:8px;margin-top:12px"><button class="btn" data-y="pdf">📄 فتح الفاتورة / PDF</button><button class="btn o" data-y="edit">✏️ تعديل الفاتورة (سعر / حسم / بنود)</button><button class="btn o" data-y="wa">💬 إعادة إرسال واتساب</button><button class="btn o" data-y="void" style="color:#c62828;border-color:#e9b4b4">✖ إلغاء الفاتورة</button></div>`);
    d.addEventListener('click',async e=>{const t=e.target.closest('[data-y]');if(!t)return;
      if(t.dataset.y==='pdf'){window.open(url,'_blank');}
      if(t.dataset.y==='edit'){closePop();S.cur=JSON.parse(JSON.stringify(i));review();return;}
      if(t.dataset.y==='wa'&&c){waOpen(window.open('about:blank','_blank'),c.phone,`مرحباً \u2068${c.name}\u2069،\n${i.kind==='quote'?'عرض السعر':'فاتورتكم'} من \u2066Petra\u00A0Power\u00A0Energy\u2069\n${i.kind==='quote'?'رقم العرض':'رقم الفاتورة'}: \u2066${i.number}\u2069\nالقيمة: \u2066$${m2(i.total)}\u2069\nhttps://petrapowerstore.com/i/?${i.code}`);}
      if(t.dataset.y==='void'){if(!confirm('أكيد بدك تلغي الفاتورة '+i.number+'؟ بتنشال من كشف الحساب.'))return;try{await api('/rest/v1/pp_invoices?id=eq.'+i.id,{method:'PATCH',body:JSON.stringify({status:'void'})});closePop();await load();home();note('انلغت');}catch(err){note(err.message)}}});
  }
  /* customer page */
  function customerPage(id){
    const c=custOf(id);if(!c)return;S.cust=c;const b=balOf(id);
    const inv=S.sent.filter(i=>i.customer_id===id&&i.kind==='invoice');const pays=S.payments.filter(p=>p.customer_id===id);
    const last=inv[0];const tab=S.ctab||'stmt';
    let body='';
    if(tab==='stmt'){
      /* accounting ledger: debit = invoices, credit = payments, running balance */
      const ev=[...inv.map(i=>({t:i.sent_at,d:i.sent_at,h:`<span dir="ltr">${$e(i.number)}</span>`,dr:Number(i.total),cr:0})),...pays.map(p=>({t:p.created_at,d:p.paid_on||p.created_at,h:'دفعة'+(p.note?' · '+$e(p.note):''),dr:0,cr:Number(p.amount),pid:p.id}))].sort((x,y)=>new Date(x.t)-new Date(y.t));
      let bal=0,td=0,tc=0;
      const rows=ev.map(r=>{bal+=r.dr-r.cr;td+=r.dr;tc+=r.cr;return `<tr><td>${new Date(r.d).toLocaleDateString('en-GB',{day:'2-digit',month:'2-digit'})}</td><td>${r.h}</td><td class="n dr">${r.dr?m2(r.dr):''}</td><td class="n cr">${r.cr?m2(r.cr):''}</td><td class="n">${m2(bal)}</td>${r.pid?`<td><button class="ic" data-x="delpay" data-id="${r.pid}" style="background:#fdecec;width:26px;height:26px">✕</button></td>`:'<td></td>'}</tr>`;}).join('');
      body=`<div class="cd">${ev.length?`<table class="lg"><tr><th>التاريخ</th><th>البيان</th><th>مدين</th><th>دائن</th><th>الرصيد</th><th></th></tr>${rows}<tr class="t"><td colspan="2">الرصيد الحالي</td><td class="n dr">${m2(td)}</td><td class="n cr">${m2(tc)}</td><td class="n">${m2(bal)}</td><td></td></tr></table>`:'<div class="mu" style="text-align:center;padding:14px">ما في حركات.</div>'}</div><div class="mu" style="text-align:center">مدين = فواتير · دائن = دفعات (عروض الأسعار ما بتدخل بالحساب)</div>`;
    }else{
      /* items sold to this customer, with the last price (owner only) */
      const map=new Map();
      for(const i of inv){for(const x of (i.items||[])){const k=(x.product_id||x.name)+'|'+(x.size||'');if(!map.has(k))map.set(k,{it:x,h:[]});map.get(k).h.push({p:Number(x.price),n:i.number,d:i.sent_at,q:x.qty});}}
      const list=[...map.values()].sort((x,y)=>new Date(y.h[0].d)-new Date(x.h[0].d));
      body=`<div class="mu" style="text-align:center;margin-bottom:8px">🔒 للمالك فقط — ما بيظهر للزبون</div><div class="cd">${list.map(({it,h})=>{const sp=storePrice(it);return `<div style="padding:10px 0;border-bottom:1px solid #f0ede4"><b>${$e(it.name)}${it.size?` · <span dir="ltr">${$e(it.size)}</span>`:''}</b> <span class="mu" dir="ltr">${$e(it.code||'')}</span><div class="row" style="margin-top:4px"><span>آخر سعر بعته: <b dir="ltr">$${m2(h[0].p)}</b>${h[0].q>1?` <span class="mu">× ${h[0].q}</span>`:''}</span><span class="sp"></span><span class="mu" dir="ltr">${$e(h[0].n)} · ${new Date(h[0].d).toLocaleDateString('en-GB')}</span></div>${h[1]?`<div class="row mu"><span>قبلها: <span dir="ltr">$${m2(h[1].p)}</span></span><span class="sp"></span><span dir="ltr">${$e(h[1].n)} · ${new Date(h[1].d).toLocaleDateString('en-GB')}</span></div>`:''}${sp!=null&&Math.abs(sp-h[0].p)>0.004?`<div class="mu">سعر المتجر اليوم: <span dir="ltr">$${m2(sp)}</span></div>`:''}</div>`;}).join('')||'<div class="mu" style="text-align:center;padding:14px">ما بعت له أصناف بعد.</div>'}</div>`;
    }
    shell($e(c.name),`<div class="sc"><div class="cd" style="text-align:center"><div class="mu">الباقي عليه</div><div class="bal ${b>0.004?'neg':''}">$${m2(b)}</div><div class="mu">${last?'آخر فاتورة: <span dir="ltr">'+$e(last.number)+'</span> · '+new Date(last.sent_at).toLocaleDateString('en-GB'):'ما في فواتير بعد'}</div><div class="mu" style="margin-top:4px">${c.company?$e(c.company)+' · ':''}<span dir="ltr">${$e(c.phone||'')}</span> · ${BRN[c.branch]}${c.offers?' · 📣 مشترك بالعروض':''}</div></div>
<div class="grid2"><button class="btn" data-x="pay">💵 تسجيل دفعة</button><button class="btn o" data-x="stmt">📄 كشف حساب</button></div>
<div class="grid2" style="margin-top:8px"><button class="btn o" data-x="stmtwa">💬 الكشف واتساب</button><button class="btn o" data-x="editcust">✏️ تعديل الزبون</button></div>
<div class="ctabs"><button data-x="ctab" data-t="stmt" class="${tab==='stmt'?'on':''}">كشف الحساب</button><button data-x="ctab" data-t="items" class="${tab==='items'?'on':''}">الأصناف وأسعارها</button></div>
${body}
<button class="btn y" data-x="invfor" style="width:100%;margin-top:6px">＋ فاتورة جديدة لهالزبون</button></div>`,true);
  }
  function addPayment(c){
    const today=new Date().toISOString().slice(0,10);
    const d=pop(`<h3>تسجيل دفعة · ${$e(c.name)}</h3><input id="f-a" type="number" inputmode="decimal" step="0.01" placeholder="المبلغ بالدولار $" dir="ltr"><input id="f-d" type="date" value="${today}"><input id="f-n" placeholder="ملاحظة (نقدي، تحويل…)"><div style="display:flex;gap:8px;margin-top:8px"><button class="btn" data-y="ok" style="flex:1">💾 حفظ</button><button class="btn o" data-y="no" style="flex:1">إلغاء</button></div>`);
    d.addEventListener('click',async e=>{const t=e.target.closest('[data-y]');if(!t)return;if(t.dataset.y==='no'){closePop();return;}
      const a=Math.round(Number(d.querySelector('#f-a').value)*100)/100;if(!(a>0)){note('اكتب المبلغ');return;}
      try{await api('/rest/v1/pp_payments',{method:'POST',body:JSON.stringify({customer_id:c.id,amount:a,paid_on:d.querySelector('#f-d').value||today,note:d.querySelector('#f-n').value.trim()})});closePop();await load();customerPage(c.id);note('انسجلت الدفعة ✓');}catch(err){note('ما انحفظت: '+err.message);}});
  }
  function newInvoice(c){S.cur={kind:'invoice',branch:(c&&c.branch)||'LB',customer_id:c?c.id:null,items:[],fx:{show:false},status:'draft'};review();}

  /* clicks */
  document.addEventListener('click',async e=>{
    const t=e.target.closest('#pp280 [data-x]');if(!t)return;e.preventDefault();const x=t.dataset.x;
    try{
      if(x==='close')close();
      else if(x==='back'){readInputs();S.cur=null;S.cust=null;await load();home();}
      else if(x==='tab'){S.tab=t.dataset.t;home();}
      else if(x==='open'){const i=S.drafts.find(d=>d.id===t.dataset.id);S.cur=JSON.parse(JSON.stringify(i));review();}
      else if(x==='newinv')newInvoice(null);
      else if(x==='invfor')newInvoice(S.cust);
      else if(x==='sentinv')sentInvoice(t.dataset.id);
      else if(x==='cust'){S.ctab='stmt';customerPage(t.dataset.id);}
      else if(x==='newcust')editCustomer(null,()=>home());
      else if(x==='editcust')editCustomer(S.cust,c=>customerPage(c.id));
      else if(x==='pay')addPayment(S.cust);
      else if(x==='delpay'){if(!confirm('حذف هالدفعة؟'))return;await api('/rest/v1/pp_payments?id=eq.'+t.dataset.id,{method:'DELETE'});await load();customerPage(S.cust.id);}
      else if(x==='stmt')window.open('/i/?s='+S.cust.code,'_blank');
      else if(x==='stmtwa'){const c=S.cust;if(!c.phone){note('ما في رقم للزبون');return;}waOpen(window.open('about:blank','_blank'),c.phone,`مرحباً، هذا كشف حسابكم لدى Petra Power Energy — الرصيد المستحق $${m2(balOf(c.id))}\nhttps://petrapowerstore.com/i/?s=${c.code}`);}
      else if(x==='pickcust'){readInputs();pickCustomer(setCustomer,S.cur.branch);}
      else if(x==='sign'){readInputs();S.cur.sign=t.dataset.v;review();}
      else if(x==='dt'){readInputs();const a=adjOf(S.cur);a.dt=t.dataset.v;S.cur.adj=a;review();}
      else if(x==='ctab'){S.ctab=t.dataset.t;customerPage(S.cust.id);}
      else if(x==='kind'){readInputs();S.cur.kind=t.dataset.v;review();}
      else if(x==='fx'){readInputs();S.cur.fx=S.cur.fx||{};S.cur.fx.show=!S.cur.fx.show;if(S.cur.fx.show&&!S.cur.fx.rate)S.cur.fx.rate=Number(localStorage.getItem('pp280-rate-'+S.cur.branch))||0;review();}
      else if(x==='hist')history(+t.dataset.k);
      else if(x==='rm'){readInputs();S.cur.items.splice(+t.dataset.k,1);review();}
      else if(x==='additem')addItem();
      else if(x==='preview'){readInputs();localStorage.setItem('pp280-preview',JSON.stringify(previewData(S.cur)));window.open('/i/?preview=1','_blank');}
      else if(x==='save'){await saveCur();note('انحفظت المسودة ✓');await load();review();}
      else if(x==='del'){if(!confirm('حذف هالمسودة؟'))return;await api('/rest/v1/pp_invoices?id=eq.'+S.cur.id,{method:'DELETE'});S.cur=null;await load();home();note('انحذفت');}
      else if(x==='send')approveSend();
      else if(x==='m-on'){M.on=!M.on;maintPanel();}
      else if(x==='m-wa'){M.wa=!M.wa;maintPanel();}
      else if(x==='m-eta'){M.eta=t.dataset.v;if(M.eta==='date'){const v=prompt('تاريخ العودة (مثال 2026-12-20)','');if(v&&!isNaN(new Date(v)))M.until=new Date(v+'T12:00:00').toISOString();else M.eta='none';}maintPanel();}
      else if(x==='m-save')saveMaint();
    }catch(err){note('صار خطأ: '+err.message);}
  },true);

  /* maintenance panel (owner) */
  let M={on:false,eta:'none',msg:'',wa:true};
  function maintPanel(){
    const ta=document.getElementById('pp280-mmsg');if(ta)M.msg=ta.value;
    const chips=[['none','بلا وقت'],['1','ساعة'],['6','6 ساعات'],['24','24 ساعة'],['date','تاريخ…']].map(([k,l])=>`<button class="chip ${M.eta===k?'on':''}" data-x="m-eta" data-v="${k}">${l}</button>`).join('');
    shell('حالة المتجر',`<div class="sc"><div class="cd"><div class="row"><b style="font-size:17px">ظهور المتجر للزبائن</b><span class="sp"></span><button class="sw ${M.on?'red':'on'}" data-x="m-on" aria-label="ظهور المتجر"><i style="${M.on?'right:3px':''}"></i></button></div><div class="row" style="margin-top:10px"><span class="mu">الحالة الآن</span><span class="sp"></span><b style="color:${M.on?'#c62828':'#2e7d32'}">${M.on?'🔴 مخفي · وضع التحديث':'🟢 ظاهر للزبائن'}</b></div></div>
<div class="cd"><b>العودة المتوقعة (اختياري)</b><div style="margin-top:8px">${chips}</div>${M.eta==='date'&&M.until?`<div class="mu">التاريخ: ${new Date(M.until).toLocaleDateString('en-GB')}</div>`:''}</div>
<div class="cd"><b>الرسالة للزبون ✎</b><textarea id="pp280-mmsg" rows="3" style="width:100%;margin:8px 0" placeholder="نعمل على تجهيز تجربة أفضل لك.\nالمتجر قيد التحديث حالياً، وسيعود قريباً.">${$e(M.msg||'')}</textarea><div class="mu" style="margin-bottom:8px">السطر الأول عنوان، والباقي تحته. فاضي = النص الافتراضي.</div><div class="row"><span>إظهار أزرار الواتساب</span><span class="sp"></span><button class="sw ${M.wa!==false?'on':''}" data-x="m-wa"><i></i></button></div></div>
<div class="cd" style="background:#eef7ee;border-color:#cfe6cf;color:#2e6b2e">✅ إنت والموظفين بتضلّوا تشوفوا المتجر وتشتغلوا عليه عادي. الزبائن بس بيشوفوا صفحة التحديث. صفحات جوجل بتضل شغالة.</div>
<button class="btn y" data-x="m-save" style="width:100%;padding:15px;font-size:17px">💾 حفظ</button></div>`);
  }
  async function openMaint(){shell('حالة المتجر','<div class="sc"><div class="mu" style="text-align:center;padding:40px">جاري التحميل…</div></div>');try{const r=await api('/rest/v1/pp_site_flags?select=maintenance&id=eq.1');M=Object.assign({on:false,eta:'none',msg:'',wa:true},(r&&r[0]&&r[0].maintenance)||{});maintPanel();}catch(err){shell('حالة المتجر',`<div class="sc"><div class="cd">تعذّر التحميل: ${$e(err.message)}</div></div>`);}}
  async function saveMaint(){
    const ta=document.getElementById('pp280-mmsg');if(ta)M.msg=ta.value.trim();
    const now=new Date();if(M.on&&/^\d+$/.test(M.eta)){M.from=now.toISOString();M.until=new Date(now.getTime()+Number(M.eta)*36e5).toISOString();}else if(M.eta==='none'){delete M.until;delete M.from;}else if(M.eta==='date'){M.from=now.toISOString();}
    if(M.on&&!confirm('أكيد بدك تخفي المتجر عن الزبائن؟ رح يشوفوا صفحة «قيد التحديث».'))return;
    try{await api('/rest/v1/pp_site_flags?id=eq.1',{method:'PATCH',body:JSON.stringify({maintenance:M,updated_at:now.toISOString()})});note(M.on?'🔴 المتجر مخفي عن الزبائن':'🟢 المتجر ظاهر للزبائن');maintPanel();}catch(err){note('ما انحفظ: '+err.message);}
  }

  /* link from the order page: /admin/#pp280=<invoice id> opens it for review */
  (function(){const m=/^#pp280=([0-9a-f-]{36})$/.exec(location.hash||'');if(!m)return;let n=0;
    const tryOpen=async()=>{if(!(own()&&sess())){if(++n<40)return setTimeout(tryOpen,500);note('سجّل دخول المالك لتفتح الطلب');return;}
      try{history.replaceState(null,'',location.pathname+location.search)}catch(_){}
      try{await load();const i=S.drafts.find(d=>d.id===m[1])||S.sent.find(d=>d.id===m[1]);if(!i){note('الطلب مش موجود');return;}S.cur=JSON.parse(JSON.stringify(i));review();}catch(err){note(err.message)}};
    setTimeout(tryOpen,800);})();

  /* menu buttons (owner only) */
  new MutationObserver(()=>{const l=document.querySelector('#v12-menu .v12-menu-list');if(!l||l.querySelector('[data-pp280]')||!own())return;
    l.insertAdjacentHTML('beforeend','<button type="button" data-pp280="inv">🧾 الفواتير 🔒</button><button type="button" data-pp280="maint">🛠️ حالة المتجر (ظهور / تحديث) 🔒</button>');}).observe(document.body,{childList:true,subtree:true});
  document.addEventListener('click',e=>{const t=e.target.closest('[data-pp280]');if(!t)return;e.preventDefault();e.stopImmediatePropagation();try{setMenu(false)}catch(_){}
    if(!own()){note('للمالك فقط');return;}if(!sess()){note('سجّل دخول المالك أول');return;}
    t.dataset.pp280==='inv'?(S.tab='new',openHome()):openMaint();},true);
})();
