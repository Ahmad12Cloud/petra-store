# Builds the three animated diagrams (01 On-Grid, 02 Off-Grid in place of genset, 03 Hybrid) + their phase configs.
# Everything uses data-* attributes (no ids) so several diagrams can live in one sheet.
import json

def panels(x, y):
    return (f'<g transform="translate({x},{y})"><polygon points="10,0 88,0 80,40 0,40" fill="#1e4e8c" stroke="#0d2c55" stroke-width="1.5"/>'
            '<g stroke="#7fb0e6" stroke-width="1"><line x1="29" y1="0" x2="21" y2="40"/><line x1="49" y1="0" x2="41" y2="40"/><line x1="69" y1="0" x2="61" y2="40"/><line x1="5" y1="20" x2="84" y2="20"/></g>'
            '<line x1="40" y1="40" x2="40" y2="50" stroke="#555" stroke-width="2"/>'
            '<text x="44" y="62" text-anchor="middle" font-size="10" font-weight="800" fill="#1a1a1a">ألواح شمسية</text></g>')

def inverter(x, y, w, h, l1, l2, dark=False, l3=''):
    bg, st, t1, t2, scr = ('#111', '#f2a516', '#f2b632', '#fff', '#ffca28') if dark else ('#f4f6f8', '#90a4ae', '#1a1a1a', '#455a64', '#4dd0e1')
    s = (f'<g transform="translate({x},{y})"><rect width="{w}" height="{h}" rx="8" fill="{bg}" stroke="{st}" stroke-width="{2 if dark else 1.6}"/>'
         f'<rect x="10" y="8" width="{w-20}" height="14" rx="3" fill="#263238"/><rect x="13" y="11" width="{(w-20)//2}" height="8" rx="1" fill="{scr}"/>'
         f'<circle cx="{w-16}" cy="15" r="2.5" fill="#66bb6a"/>'
         f'<text x="{w/2}" y="38" text-anchor="middle" font-size="10" font-weight="800" fill="{t1}" font-family="Arial">{l1}</text>'
         f'<text x="{w/2}" y="51" text-anchor="middle" font-size="8.5" font-weight="700" fill="{t2}" font-family="Arial">{l2}</text>')
    if l3:
        s += f'<text x="{w/2}" y="{h-7}" text-anchor="middle" font-size="7" fill="#bbb" font-family="Arial">{l3}</text>'
    return s + '</g>'

def board(x, y):
    return (f'<g transform="translate({x},{y})"><rect width="64" height="68" rx="6" fill="#eceff1" stroke="#78909c" stroke-width="1.6"/>'
            '<rect x="8" y="10" width="48" height="22" rx="2" fill="#fff" stroke="#b0bec5"/>'
            '<g fill="#37474f"><rect x="11" y="13" width="7" height="16" rx="1"/><rect x="21" y="13" width="7" height="16" rx="1"/><rect x="31" y="13" width="7" height="16" rx="1"/><rect x="41" y="13" width="7" height="16" rx="1"/></g>'
            '<text x="32" y="48" text-anchor="middle" font-size="9.5" font-weight="800" fill="#1a1a1a">لوحة</text>'
            '<text x="32" y="60" text-anchor="middle" font-size="9.5" font-weight="800" fill="#1a1a1a">التوزيع</text></g>')

def factory(x, y, label_dx=100):
    return (f'<g transform="translate({x},{y})"><path d="M0 70 V30 L22 18 V30 L44 18 V30 L66 18 V8 H78 V70 Z" fill="#2e7d32" opacity=".9"/>'
            '<g fill="#c8e6c9"><rect x="8" y="42" width="10" height="10"/><rect x="26" y="42" width="10" height="10"/><rect x="44" y="42" width="10" height="10"/><rect x="62" y="42" width="10" height="10"/></g>'
            f'<text x="{label_dx}" y="56" text-anchor="middle" font-size="10" font-weight="800" fill="#1a1a1a">الأحمال</text></g>')

def battery(x, y):
    return (f'<g transform="translate({x},{y})"><rect width="76" height="96" rx="7" fill="#eceff1" stroke="#78909c" stroke-width="1.6"/>'
            '<g fill="#fff" stroke="#b0bec5"><rect x="8" y="8" width="60" height="18" rx="3"/><rect x="8" y="30" width="60" height="18" rx="3"/><rect x="8" y="52" width="60" height="18" rx="3"/></g>'
            '<g fill="#66bb6a"><circle cx="58" cy="17" r="2.5"/><circle cx="58" cy="39" r="2.5"/><circle cx="58" cy="61" r="2.5"/></g>'
            '<rect x="8" y="76" width="60" height="10" rx="3" fill="#fff" stroke="#90a4ae"/>'
            '<rect data-lvl="1" x="9" y="77" width="30" height="8" rx="2" fill="#43a047"/>'
            '<text data-blbl="1" x="38" y="112" text-anchor="middle" font-size="9.5" font-weight="800" fill="#1a1a1a">بطاريات تخزين</text>'
            '<text data-pct="1" x="38" y="2" text-anchor="middle" font-size="9" font-weight="800" fill="#2e7d32" font-family="Arial">50%</text></g>')

def genset(x, y, key='gen', label='المولد'):
    return (f'<g data-dim="{key}" transform="translate({x},{y})" style="transition:opacity .5s"><rect width="92" height="50" rx="6" fill="#cfd8dc" stroke="#78909c" stroke-width="1.6"/>'
            '<g stroke="#90a4ae" stroke-width="2"><line x1="10" y1="12" x2="10" y2="38"/><line x1="16" y1="12" x2="16" y2="38"/><line x1="22" y1="12" x2="22" y2="38"/></g>'
            f'<rect x="32" y="9" width="54" height="16" rx="3" fill="#fff" stroke="#b0bec5"/>'
            f'<text x="59" y="21" text-anchor="middle" font-size="8.5" font-weight="800" fill="#455a64">{label}</text>'
            '<circle cx="16" cy="54" r="5" fill="#455a64"/><circle cx="76" cy="54" r="5" fill="#455a64"/></g>')

def pylon(x, y):
    return (f'<g transform="translate({x},{y})" stroke="#5c6bc0" stroke-width="2" fill="none" stroke-linejoin="round">'
            '<path d="M14 0 L4 40 M14 0 L24 40 M2 10 H26 M5 20 H23 M8 10 L20 20 M20 10 L8 20 M7 28 L21 28"/></g>'
            f'<text x="{x+14}" y="{y+52}" text-anchor="middle" font-size="8.5" font-weight="800" fill="#3949ab">أو الشبكة</text>')

def badge(key, x, y, w=60):
    """status pill (text + colour set per phase); hidden when the phase gives no value"""
    return (f'<g data-bd="{key}" style="transition:opacity .3s"><rect x="{x}" y="{y}" width="{w}" height="15" rx="7.5" fill="#c62828"/>'
            f'<text x="{x+w/2}" y="{y+11}" text-anchor="middle" font-size="8.5" font-weight="800" fill="#fff">-</text></g>')

def sky(x=330, y=18):
    return (f'<g data-sky="sun" style="transition:opacity .5s"><circle cx="{x}" cy="{y}" r="11" fill="#ffc531"/><g stroke="#ffc531" stroke-width="2.5" stroke-linecap="round">'
            f'<line x1="{x}" y1="{y-17}" x2="{x}" y2="{y-21}"/><line x1="{x-17}" y1="{y}" x2="{x-21}" y2="{y}"/><line x1="{x-12}" y1="{y-12}" x2="{x-15}" y2="{y-15}"/><line x1="{x-12}" y1="{y+12}" x2="{x-15}" y2="{y+15}"/></g></g>'
            f'<g data-sky="cloud" opacity="0" style="transition:opacity .5s"><ellipse cx="{x-8}" cy="{y+2}" rx="17" ry="9" fill="#b0bec5"/><ellipse cx="{x+3}" cy="{y-5}" rx="10" ry="8" fill="#b0bec5"/></g>'
            f'<g data-sky="moon" opacity="0" style="transition:opacity .5s"><circle cx="{x}" cy="{y-1}" r="10" fill="#5c6bc0"/><circle cx="{x+5}" cy="{y-5}" r="9" fill="#fff"/></g>')

def path(k, d, grey=False):
    return f'<path class="p4b" d="{d}"/>', f'<path class="p4f{" g" if grey else ""}" data-k="{k}" d="{d}"/>'

def svg(h, paths, body):
    base = ''.join(p[0] for p in paths); fl = ''.join(p[1] for p in paths)
    return f'<svg viewBox="0 0 360 {h}" xmlns="http://www.w3.org/2000/svg" role="img">{base}{fl}{body}</svg>'

# ---------- 02: Off-Grid in place of the genset (existing V254 drawing, same coordinates) ----------
def sim_off():
    P = [path('pv', 'M262 62 H214'), path('og', 'M150 62 H72 V128'), path('ld', 'M72 196 V232'),
         path('ob', 'M160 166 H112'), path('bt', 'M262 166 H236'), path('gn', 'M198 252 V202', True)]
    body = (sky() + panels(262, 38) + inverter(150, 30, 64, 64, 'ON-GRID', 'INVERTER') + board(40, 128) + factory(22, 232)
            + inverter(160, 130, 76, 72, 'OFF-GRID', 'INVERTER', True, 'Grid-Forming') + battery(262, 124)
            + genset(152, 252) + badge('gen', 192, 282, 38) + badge('off', 166, 113, 64) + badge('bat', 270, 241, 60))
    return svg(330, P, body)

CFG_OFF = [
    {'f': {'pv': 'on', 'og': 'on', 'ld': 'on', 'ob': 'on rev', 'bt': 'on rev'}, 'sky': 'sun', 'dim': {'gen': .6}, 'bd': {'gen': ['مطفأ', '#c62828'], 'bat': ['تُشحن', '#2e7d32']}, 'lvl': [40, 80],
     'cap': '☀️ النهار — الشمس قوية', 'sub': 'الألواح تغذّي الأحمال عبر إنفرتر On-Grid، والفائض يشحن البطاريات عبر نظام Off-Grid. المولد مطفأ.'},
    {'sky': 'cloud', 'cyc': {'from': 60, 'low': 25, 'high': 100,
       'dis': {'f': {'pv': 'on slow', 'og': 'on slow', 'ld': 'on', 'ob': 'on', 'bt': 'on'}, 'dim': {'gen': .6}, 'bd': {'gen': ['مطفأ', '#c62828'], 'off': ['يستلم الحمل', '#e08a00'], 'bat': ['تغذّي', '#e08a00']}},
       'chg': {'f': {'pv': 'on slow', 'og': 'on slow', 'ld': 'on', 'ob': 'on', 'gn': 'on', 'bt': 'on rev'}, 'dim': {'gen': 1}, 'bd': {'gen': ['يعمل', '#2e7d32'], 'bat': ['تُشحن', '#2e7d32']}}},
     'cap': '⛅ غيوم — يتدخّل نظام Off-Grid ويستلم الحمل', 'sub': 'الألواح ما زالت تنتج وإنفرتر On-Grid يعمل، والبطاريات تكمّل النقص. عند 25% يشتغل المولد تلقائياً ويشحن البطاريات، وعند 100% ينطفئ.'},
    {'sky': 'moon', 'cyc': {'from': 60, 'low': 25, 'high': 100,
       'dis': {'f': {'ld': 'on', 'ob': 'on', 'bt': 'on'}, 'dim': {'gen': .6}, 'bd': {'gen': ['مطفأ', '#c62828'], 'off': ['يستلم الحمل', '#e08a00'], 'bat': ['تغذّي', '#e08a00']}},
       'chg': {'f': {'ld': 'on', 'ob': 'on', 'gn': 'on', 'bt': 'on rev'}, 'dim': {'gen': 1}, 'bd': {'gen': ['يعمل', '#2e7d32'], 'bat': ['تُشحن', '#2e7d32']}}},
     'cap': '🌙 الليل — المولد يشتغل وينطفئ تلقائياً', 'sub': 'البطاريات تغذّي الأحمال. عند 25% يشتغل المولد: يغذّي الأحمال ويشحن البطاريات، وعند 100% ينطفئ وتعود البطاريات للتغذية. النِّسَب قابلة للضبط حسب المشروع.'},
]

# ---------- 01: On-Grid with grid or genset (+ Fuel Saver) ----------
def gauge(x, y):
    return (f'<g transform="translate({x},{y})"><text x="46" y="-4" text-anchor="middle" font-size="8.5" font-weight="800" fill="#455a64">حمل المولد / الشبكة</text>'
            '<rect x="0" y="0" width="92" height="10" rx="5" fill="#fff" stroke="#90a4ae"/>'
            '<rect data-gauge="1" x="1" y="1" width="27" height="8" rx="4" fill="#5c6bc0" style="transition:width 1.2s"/></g>')

def sim_on():
    P = [path('pv', 'M262 62 H214'), path('og', 'M150 62 H72 V128'), path('ld', 'M72 196 V232'),
         path('src', 'M198 230 V166 H112', True)]
    fsc = ('<g transform="translate(250,128)"><rect width="88" height="34" rx="7" fill="#fff8e6" stroke="#f2a516" stroke-width="1.6"/>'
           '<text x="44" y="15" text-anchor="middle" font-size="9" font-weight="800" fill="#111" font-family="Arial">FUEL SAVER</text>'
           '<text x="44" y="27" text-anchor="middle" font-size="8" font-weight="700" fill="#7a5a10">وحدة التحكم</text></g>'
           '<path d="M294 128 V104 H182 V94" fill="none" stroke="#f2a516" stroke-width="1.4" stroke-dasharray="3 3"/>'
           '<text x="238" y="100" text-anchor="middle" font-size="7.5" fill="#9a7a2a">أوامر تحكم</text>')
    body = (sky() + panels(262, 38) + inverter(150, 30, 64, 64, 'ON-GRID', 'INVERTER') + board(40, 128) + factory(22, 232)
            + fsc + genset(152, 230, 'gen', 'المولد') + pylon(258, 232) + gauge(152, 312) + badge('inv', 152, 13, 64) + badge('gen', 192, 260, 38))
    return svg(330, P, body)

CFG_ON = [
    {'f': {'pv': 'on', 'og': 'on', 'ld': 'on', 'src': 'on slow'}, 'sky': 'sun', 'g': .3, 'bd': {'gen': ['يعمل', '#2e7d32']},
     'cap': '☀️ النهار — الشمس تشيل الجزء الأكبر', 'sub': 'إنفرتر On-Grid يغذّي الأحمال من الألواح، ونظام Fuel Saver يُبقي المولد على حدّ أدنى آمن من حمله.'},
    {'f': {'pv': 'on slow', 'og': 'on slow', 'ld': 'on', 'src': 'on'}, 'sky': 'cloud', 'g': .7, 'bd': {'gen': ['يعمل', '#2e7d32']},
     'cap': '⛅ غيوم — المولد أو الشبكة يكمّل النقص', 'sub': 'ينخفض إنتاج الألواح، فيرفع المولد أو الشبكة مساهمته تلقائياً دون انقطاع عن الأحمال.'},
    {'f': {'ld': 'on', 'src': 'on'}, 'sky': 'moon', 'g': 1, 'bd': {'gen': ['يعمل', '#2e7d32']},
     'cap': '🌙 الليل — لا إنتاج شمسي', 'sub': 'المولد أو الشبكة يغذّي كامل الأحمال حتى صباح اليوم التالي.'},
    {'f': {}, 'sky': 'sun', 'g': 0, 'dim': {'gen': .5}, 'bd': {'gen': ['متوقف', '#c62828'], 'inv': ['توقف آمن', '#c62828']},
     'cap': '⚠️ انقطاع الشبكة أو توقف المولد', 'sub': 'يتوقف إنفرتر On-Grid تلقائياً حتى مع وجود الشمس (Anti-Islanding)، لأنه يحتاج إلى مرجع ليعمل. لذلك لا يغذّي هذا النظام وحده وقت الانقطاع.'},
]

# ---------- 03: Hybrid ----------
def sim_hy():
    P = [path('pv', 'M262 62 H220 V110'), path('ld', 'M150 150 H72 V232'), path('bt', 'M262 172 H226'),
         path('gr', 'M198 252 V196', True)]
    body = (sky() + panels(262, 38) + inverter(150, 110, 76, 86, 'HYBRID', 'INVERTER', True, 'PV + Battery + Grid') + factory(22, 232)
            + battery(262, 124) + genset(152, 252, 'gen', 'المولد') + pylon(258, 254) + badge('gen', 192, 282, 38) + badge('bat', 270, 241, 60))
    return svg(330, P, body)

CFG_HY = [
    {'f': {'pv': 'on', 'ld': 'on', 'bt': 'on rev'}, 'sky': 'sun', 'dim': {'gen': .6}, 'bd': {'gen': ['احتياط', '#78909c'], 'bat': ['تُشحن', '#2e7d32']}, 'lvl': [40, 80],
     'cap': '☀️ النهار — الشمس تغذّي وتشحن', 'sub': 'الإنفرتر الهجين يغذّي الأحمال من الألواح، ويخزّن الفائض في البطاريات بدل هدره.'},
    {'sky': 'cloud', 'cyc': {'from': 60, 'low': 25, 'high': 100,
       'dis': {'f': {'pv': 'on slow', 'ld': 'on', 'bt': 'on'}, 'dim': {'gen': .6}, 'bd': {'gen': ['احتياط', '#78909c'], 'bat': ['تدعم الحمل', '#e08a00']}},
       'chg': {'f': {'pv': 'on slow', 'ld': 'on', 'gr': 'on', 'bt': 'on rev'}, 'dim': {'gen': 1}, 'bd': {'gen': ['يعمل', '#2e7d32'], 'bat': ['تُشحن', '#2e7d32']}}},
     'cap': '⛅ غيوم — البطاريات تتدخّل وتدعم الحمل', 'sub': 'الألواح تنتج أقل والبطاريات تكمّل النقص. عند 25% يشتغل المولد أو الشبكة تلقائياً ويشحن البطاريات، وعند 100% يتوقف.'},
    {'sky': 'moon', 'cyc': {'from': 60, 'low': 25, 'high': 100,
       'dis': {'f': {'ld': 'on', 'bt': 'on'}, 'dim': {'gen': .6}, 'bd': {'gen': ['احتياط', '#78909c'], 'bat': ['تغذّي', '#e08a00']}},
       'chg': {'f': {'ld': 'on', 'gr': 'on', 'bt': 'on rev'}, 'dim': {'gen': 1}, 'bd': {'gen': ['يعمل', '#2e7d32'], 'bat': ['تُشحن', '#2e7d32']}}},
     'cap': '🌙 الليل — تشغيل وإطفاء تلقائي', 'sub': 'البطاريات تغذّي الأحمال. عند 25% يشتغل المولد أو الشبكة: يغذّي ويشحن، وعند 100% يتوقف وتعود البطاريات للتغذية. النِّسَب قابلة للضبط حسب المشروع.'},
]

ENGINE = r'''function pp254Run(root){if(!root)return;root.querySelectorAll('[data-pp254]').forEach(box=>{const C=(typeof PP254==='object'&&PP254[box.dataset.pp254])||null;if(!C)return;let k=0,tok=0;
  const all=s=>box.querySelectorAll(s),iso=v=>'⁦'+Math.round(v)+'%⁩',alive=t=>t===tok&&document.body.contains(box);
  const lv=box.querySelector('[data-lvl]'),pc=box.querySelector('[data-pct]'),st=box.querySelector('.p4s');
  const setLvl=v=>{if(lv)lv.setAttribute('width',(v/100*58).toFixed(1));if(pc)pc.textContent=Math.round(v)+'%';};
  const apply=p=>{all('.p4f').forEach(e=>{const c=(p.f||{})[e.dataset.k];e.setAttribute('class','p4f'+(e.classList.contains('g')?' g':'')+(c?' '+c:''));});
    all('[data-dim]').forEach(e=>e.style.opacity=(p.dim&&p.dim[e.dataset.dim]!=null)?p.dim[e.dataset.dim]:1);
    all('[data-bd]').forEach(e=>{const v=p.bd&&p.bd[e.dataset.bd];e.style.opacity=v?1:0;if(v){e.querySelector('text').textContent=v[0];e.querySelector('rect').setAttribute('fill',v[1]);}});
    all('[data-gauge]').forEach(e=>{const g=(p.g&&typeof p.g==='object')?(p.g[e.dataset.gk]||0):(p.g||0);e.setAttribute('width',(Math.max(.02,g)*(+e.dataset.gw||90)).toFixed(1));});};
  const say=(t,c)=>{if(!st)return;st.textContent=t;st.className='p4s '+c;};
  const ctrl=()=>{box.querySelector('.p4d').innerHTML='<button type="button" data-p4a="p" aria-label="السابق">R</button>'.replace('R',PP254R)+C.map((_,j)=>'<button type="button" class="dt'+(j===k?' a':'')+'" data-p4i="'+j+'" aria-label="المرحلة '+(j+1)+'"><i></i></button>').join('')+'<button type="button" data-p4a="n" aria-label="التالي">L</button>'.replace('L',PP254L);};
  const cyc=(c,t)=>{let v=c.from,m='dis';apply(c.dis);setLvl(v);
    const step=()=>{if(!alive(t))return;
      if(m==='dis'){v-=1;setLvl(v);if(v<=c.low){m='chg';apply(c.chg);say('⚡ البطارية '+iso(c.low)+' — '+(c.tOn||'يشتغل المولد تلقائياً'),'ev');setTimeout(step,1400);return;}say('🔋 '+iso(v)+' ↓ البطاريات تغذّي الأحمال','dn');setTimeout(step,80);}
      else{v+=1;setLvl(v);if(v>=c.high){m='dis';apply(c.dis);say('✅ البطارية '+iso(c.high)+' — '+(c.tOff||'ينطفئ المولد تلقائياً'),'ev');setTimeout(step,1600);return;}say('🔌 '+iso(v)+' ↑ '+(c.tChg||'المولد يشحن البطاريات'),'up');setTimeout(step,45);}};
    say('🔋 '+iso(v)+' ↓ البطاريات تغذّي الأحمال','dn');setTimeout(step,600);};
  const show=i=>{k=i;const t=++tok,p=C[i];box.className='p4 k'+(i%4);
    all('[data-sky]').forEach(e=>e.style.opacity=e.dataset.sky===p.sky?1:0);
    box.querySelector('.p4c').innerHTML=esc(p.cap)+'<small>'+esc(p.sub)+'</small>';ctrl();
    if(st)st.style.display=p.cyc?'':'none';
    if(p.cyc){cyc(p.cyc,t);return;}
    apply(p);if(p.lvl){const a=p.lvl[0],b=p.lvl[1],t0=performance.now();(function an(n){if(!alive(t))return;const q=Math.min(1,(n-t0)/3500);setLvl(a+(b-a)*q);if(q<1)requestAnimationFrame(an);})(t0);}};
  box.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('[data-p4a],[data-p4i]');if(!b||!box.contains(b))return;e.preventDefault();
    if(b.dataset.p4i!=null){show(+b.dataset.p4i);return;}
    show(b.dataset.p4a==='n'?(k+1)%C.length:(k-1+C.length)%C.length);});
  show(0);});}
'''

def block(key, svgtxt, title='كيف تمشي الكهرباء؟', tag='<span class="b2">محاكاة</span>'):
    return (f'<div class="p4" data-pp254="{key}"><div class="p4t">{tag}<b>{title}</b></div>{svgtxt}'
            '<div class="p4s" style="display:none"></div><div class="p4c"></div><div class="p4d"></div></div>')

ARR_R = '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M6 3l5 5-5 5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>'
ARR_L = '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M10 3L5 8l5 5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>'

def cfg_js():
    import re
    fix=lambda o: re.sub(r'(\d+%)','\u2066\\1\u2069',re.sub(r'(?<=[A-Za-z])-(?=[A-Za-z])','\u2011',o)) if isinstance(o,str) else ([fix(x) for x in o] if isinstance(o,list) else ({k:fix(v) for k,v in o.items()} if isinstance(o,dict) else o))
    return 'const PP254=' + json.dumps(fix({'on': CFG_ON, 'off': CFG_OFF, 'hy': CFG_HY, 'fs': CFG_FS, 'fh': CFG_FH}), ensure_ascii=False) + ';const PP254R='+json.dumps(ARR_R)+',PP254L='+json.dumps(ARR_L)+';\n'


# ---------- Fuel Saver card (V262): 3 gensets 100/300/500 kVA ----------
# Engineering basis (PF 0.8): 100 kVA = 80 kW, 300 kVA = 240 kW, 500 kVA = 400 kW -> 720 kW total.
# Minimum ~30% of each genset's rating = 24 + 72 + 120 = 216 kW. Example plant load = 540 kW (< 720 kW).
# Gensets share load in proportion to rating, so all three always sit at the same percentage.
GENS = [('g1', 100, 128), ('g2', 300, 206), ('g3', 500, 284)]   # key, kVA, x

def gen_small(x, y, key, kva):
    return (f'<g data-dim="{key}" transform="translate({x},{y})" style="transition:opacity .5s"><rect width="70" height="44" rx="6" fill="#cfd8dc" stroke="#78909c" stroke-width="1.6"/>'
            '<g stroke="#90a4ae" stroke-width="2"><line x1="8" y1="10" x2="8" y2="34"/><line x1="13" y1="10" x2="13" y2="34"/></g>'
            '<rect x="20" y="7" width="45" height="15" rx="3" fill="#fff" stroke="#b0bec5"/>'
            f'<text x="42.5" y="18" text-anchor="middle" font-size="8.5" font-weight="800" fill="#263238" font-family="Arial" direction="ltr">{kva} kVA</text>'
            '<text x="42.5" y="34" text-anchor="middle" font-size="7.5" font-weight="700" fill="#455a64">مولد</text>'
            '<circle cx="12" cy="48" r="4.5" fill="#455a64"/><circle cx="58" cy="48" r="4.5" fill="#455a64"/></g>')

def gen_gauge(x, y, key=''):
    return (f'<g transform="translate({x},{y})"><rect width="70" height="8" rx="4" fill="#fff" stroke="#90a4ae"/>'
            f'<rect data-gauge="1" data-gk="{key}" data-gw="68" x="1" y="1" width="20" height="6" rx="3" fill="#5c6bc0" style="transition:width 1.2s"/>'
            '<line x1="21.4" y1="-2" x2="21.4" y2="10" stroke="#c62828" stroke-width="1.2"/></g>')

def fs_box(x, y, w=104):
    return (f'<g transform="translate({x},{y})"><rect width="{w}" height="34" rx="7" fill="#111" stroke="#f2a516" stroke-width="1.8"/>'
            f'<text x="{w/2}" y="15" text-anchor="middle" font-size="9.5" font-weight="800" fill="#f2b632" font-family="Arial">FUEL SAVER</text>'
            f'<text x="{w/2}" y="27" text-anchor="middle" font-size="8" font-weight="700" fill="#fff">وحدة التحكم</text></g>')

def load_lbl(x, y):
    return f'<text x="{x}" y="{y}" text-anchor="middle" font-size="10" font-weight="800" fill="#1a1a1a">الأحمال</text>'


# ---- 3D-look devices modelled on the owner's real panel photo (V262) ----
def inv3d(x, y, label='ON-GRID INVERTER'):
    """off-white string inverter (like the real one): front + side + top faces, dark LED window, cable glands"""
    return (f'<g transform="translate({x},{y})">'
            f'<text x="30" y="-4" text-anchor="middle" font-size="8" font-weight="800" fill="#1a1a1a" font-family="Arial" direction="ltr">{label}</text>'
            '<path d="M4 2 L12 -3 H66 L58 2 Z" fill="#f4f1ea" stroke="#b9b3a6" stroke-width=".8"/>'
            '<path d="M58 2 L66 -3 V40 L58 45 Z" fill="#cfc8ba" stroke="#b9b3a6" stroke-width=".8"/>'
            '<rect x="4" y="2" width="54" height="43" rx="5" fill="#ebe7de" stroke="#a9a294" stroke-width="1"/>'
            '<rect x="21" y="18" width="20" height="9" rx="4.5" fill="#263238"/><g fill="#66bb6a"><circle cx="26" cy="22.5" r="1.1"/><circle cx="30" cy="22.5" r="1.1"/><circle cx="34" cy="22.5" r="1.1"/></g>'
            '<circle cx="48" cy="10" r="4" fill="none" stroke="#b08a4a" stroke-width="1.2"/>'
            '<g fill="#9e9e9e"><circle cx="9" cy="5" r=".9"/><circle cx="53" cy="5" r=".9"/><circle cx="9" cy="42" r=".9"/><circle cx="53" cy="42" r=".9"/></g>'
            '<g stroke="#cfcfcf" stroke-width="2.2" stroke-linecap="round"><line x1="12" y1="45" x2="12" y2="50"/><line x1="17" y1="45" x2="17" y2="50"/><line x1="27" y1="45" x2="27" y2="50"/><line x1="32" y1="45" x2="32" y2="50"/><line x1="42" y1="45" x2="42" y2="50"/><line x1="47" y1="45" x2="47" y2="50"/></g></g>')

def panel3d(x, y, w=44, h=56, label='FUEL SAVER'):
    """control cabinet like the real Fuel Saver panel: 2 meters, 4 pilot lights + selectors, HMI screen, gold logo"""
    d = 7
    lights = ''.join(f'<circle cx="{w*(.3+.13*i):.1f}" cy="9" r="1.9" fill="{c}"/><circle cx="{w*(.3+.13*i):.1f}" cy="14" r="1.4" fill="#263238"/>'
                     for i, c in enumerate(['#e53935', '#fb8c00', '#1e88e5', '#43a047']))
    return (f'<g transform="translate({x},{y})">'
            f'<text x="{w/2+3}" y="-{d+3}" text-anchor="middle" font-size="8" font-weight="800" fill="#7a5a10" font-family="Arial" direction="ltr">{label}</text>'
            f'<path d="M0 0 L{d} -{d} H{w+d} L{w} 0 Z" fill="#f1f1f1" stroke="#a8a8a8" stroke-width=".8"/>'
            f'<path d="M{w} 0 L{w+d} -{d} V{h-d} L{w} {h} Z" fill="#c7c7c7" stroke="#a8a8a8" stroke-width=".8"/>'
            f'<rect width="{w}" height="{h}" rx="2" fill="#e6e6e3" stroke="#9e9e9e" stroke-width="1"/>'
            f'<rect x="3" y="4" width="7" height="8" rx="1" fill="#37474f"/><rect x="4.2" y="5.2" width="4.6" height="4" fill="#cfd8dc"/>'
            f'<rect x="{w-10}" y="4" width="7" height="8" rx="1" fill="#37474f"/><rect x="{w-8.8}" y="5.2" width="4.6" height="4" fill="#cfd8dc"/>'
            + lights +
            f'<rect x="{w/2-10}" y="19" width="20" height="12" rx="1.5" fill="#455a64"/><rect x="{w/2-8.5}" y="20.5" width="17" height="9" fill="#80deea"/>'
            f'<circle cx="{w/2}" cy="41" r="5.5" fill="none" stroke="#b08a4a" stroke-width="1.4"/><text x="{w/2}" y="43.2" text-anchor="middle" font-size="5.5" font-weight="800" fill="#b08a4a" font-family="Arial">PE</text>'
            f'<rect x="{w/2-3}" y="{h-7}" width="6" height="4" fill="#8d6e3a" opacity=".7"/></g>')


def panels3d(x, y, label='ألواح شمسية', gid='pp262pg'):
    """mono PV array like the owner's real roofs: two tilted rows, silver frames, half-cut cell grid, soft glare"""
    def mod(mx, my, w, h):
        cols = ''.join(f'<line x1="{mx+w*i/6:.1f}" y1="{my}" x2="{mx+w*i/6:.1f}" y2="{my+h}"/>' for i in range(1, 6))
        rows = ''.join(f'<line x1="{mx}" y1="{my+h*j/4:.1f}" x2="{mx+w}" y2="{my+h*j/4:.1f}"/>' for j in (1, 3))
        return (f'<rect x="{mx}" y="{my}" width="{w}" height="{h}" fill="#34406a"/>'
                f'<g stroke="#8fa3c8" stroke-width=".35" opacity=".8">{cols}{rows}</g>'
                f'<line x1="{mx}" y1="{my+h/2}" x2="{mx+w}" y2="{my+h/2}" stroke="#c9d4e6" stroke-width=".7"/>'
                f'<rect x="{mx}" y="{my}" width="{w}" height="{h}" fill="url(#{gid})"/>'
                f'<rect x="{mx}" y="{my}" width="{w}" height="{h}" fill="none" stroke="#dfe5ec" stroke-width="1.1"/>')
    return (f'<g transform="translate({x},{y})"><defs><linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1">'
            '<stop offset="0" stop-color="#fff" stop-opacity=".28"/><stop offset=".45" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff" stop-opacity=".08"/></linearGradient></defs>'
            '<g transform="skewX(-18)">' + mod(12, 0, 38, 18) + mod(52, 0, 38, 18) + '</g>'
            '<path d="M6 19.5 H88" stroke="#7d8794" stroke-width="1.4"/>'
            '<g transform="skewX(-18)">' + mod(14, 22, 40, 19) + mod(56, 22, 40, 19) + '</g>'
            '<path d="M7 42 H92" stroke="#7d8794" stroke-width="1.6"/><g stroke="#9aa3ad" stroke-width="1.4"><line x1="22" y1="42" x2="22" y2="49"/><line x1="76" y1="42" x2="76" y2="49"/></g>'
            + (f'<text x="46" y="62" text-anchor="middle" font-size="10" font-weight="800" fill="#1a1a1a">{label}</text>' if label else '') + '</g>')

def sync_lbl(x, y):
    return (f'<text x="{x}" y="{y}" text-anchor="middle" font-size="7.5" font-weight="800" fill="#455a64">دمج المولدات بالتزامن</text>'
            f'<text x="{x}" y="{y+9}" text-anchor="middle" font-size="7.5" font-weight="700" fill="#455a64" font-family="Arial" direction="ltr">Synchronization</text>')

def sim_fs():
    gy = 236
    P = [path('pv', 'M262 62 H214'), path('og', 'M150 62 H72 V128'), path('ld', 'M72 196 V236')] + \
        [path(k, f'M{x+35} {gy} V222 H130 V170 H104', True) for k, _, x in GENS]
    ctl = ('<path d="M196 160 H168 V96" fill="none" stroke="#f2a516" stroke-width="1.4" stroke-dasharray="3 3"/>'
           '<text x="136" y="116" text-anchor="middle" font-size="7.5" font-weight="700" fill="#9a7a2a">أوامر</text><text x="136" y="125" text-anchor="middle" font-size="7.5" font-weight="700" fill="#9a7a2a">للإنفرترات</text>'
           '<path d="M232 188 V222" fill="none" stroke="#f2a516" stroke-width="1.4" stroke-dasharray="3 3"/>'
           '<text x="270" y="200" text-anchor="middle" font-size="7.5" font-weight="700" fill="#9a7a2a">قياس وتحكّم بالمولد</text>')
    body = (sky() + panels(262, 38) + inv3d(152, 40) + board(40, 128)
            + factory_plain(22, 236) + load_lbl(61, 322) + panel3d(196, 132) + ctl
            + ''.join(gen_small(x, gy, k, kva) + gen_gauge(x, gy + 58, k) for k, kva, x in GENS)
            + badge('pv', 72, 42, 76) + badge('ld', 78, 204, 46)
            + ''.join(badge(k, x + 3, gy + 70, 64) for k, _, x in GENS))
    return svg(330, P, body)

def factory_plain(x, y):
    return (f'<g transform="translate({x},{y})"><path d="M0 70 V30 L22 18 V30 L44 18 V30 L66 18 V8 H78 V70 Z" fill="#2e7d32" opacity=".9"/>'
            '<g fill="#c8e6c9"><rect x="8" y="42" width="10" height="10"/><rect x="26" y="42" width="10" height="10"/><rect x="44" y="42" width="10" height="10"/><rect x="62" y="42" width="10" height="10"/></g></g>')

KW = {k: kva * 0.8 for k, kva, _ in GENS}          # 80 / 240 / 400 kW
_OFFB = ['مطفأ', '#c62828']

def _one(gk, gen_kw, pv, load, pv_lbl=None, sky_='sun', slow=False):
    """only ONE genset runs (chosen by the controller); the others are off"""
    pct = round(gen_kw / KW[gk] * 100)
    f = {'ld': 'on', gk: 'on'}
    if pv: f.update(pv='on slow' if slow else 'on', og='on slow' if slow else 'on')
    bd = {k: ([f'{round(gen_kw)} kW · {pct}%', '#2e7d32'] if k == gk else _OFFB) for k, _, _ in GENS}
    bd['ld'] = [f'{load} kW', '#37474f']
    if pv: bd['pv'] = [pv_lbl or f'{pv} kW', '#e08a00']
    assert abs(gen_kw + pv - load) < .5 and gen_kw <= KW[gk]
    return {'f': f, 'sky': sky_, 'g': {gk: gen_kw / KW[gk]}, 'dim': {k: .5 for k, _, _ in GENS if k != gk}, 'bd': bd}

CFG_FS = [
    dict(_one('g3', 120, 200, 320), cap='☀️ النهار — مولد 500 kVA فقط على 30%',
         sub='حمل المصنع 320 kW. يختار الكنترول أصغر مولد يقدر يشيل كامل الحمل وحده، وهو هنا مولد 500 kVA، أي حوالي 400 kW، ويُبقيه على 30% من قدرته، أي 120 kW، ويعطي أمراً للإنفرترات لتغطي الباقي 200 kW. المولدان الآخران مطفآن.'),
    dict(_one('g2', 72, 108, 180), cap='📉 خفّ الحمل — يتبدّل إلى مولد 300 kVA',
         sub='نزل الحمل إلى 180 kW. يشغّل الكنترول مولد 300 kVA أولاً، ثم ينقل الحمل إليه ويُطفئ مولد 500 kVA، ويخفّض إنتاج الإنفرترات إلى 108 kW حتى يبقى المولد على 30% من قدرته. ويتم التبديل حسب تصميم المشروع: بتحويل سريع خلال جزء من الثانية، أو بالتزامن (Synchronization) دون أي انقطاع.'),
    dict(_one('g1', 24, 36, 60), cap='📉 حمل صغير — يكفي مولد 100 kVA',
         sub='نزل الحمل إلى 60 kW. يشتغل مولد 100 kVA وحده على 30%، أي 24 kW، ويخفّض الكنترول إنتاج الإنفرترات إلى 36 kW. كلما خفّ الحمل ينتقل إلى مولد أصغر، فيقلّ استهلاك الوقود.'),
    dict(_one('g3', 220, 100, 320, sky_='cloud', slow=True), cap='⛅ غيوم — المولد يكمّل الفرق تلقائياً',
         sub='الحمل 320 kW ونزل إنتاج الألواح إلى 100 kW، فيرفع مولد 500 kVA مساهمته تلقائياً إلى 220 kW، أي 55% من قدرته.'),
    dict(_one('g3', 320, 0, 320, sky_='moon'), cap='🌙 الليل — المولد يشيل كامل الحمل',
         sub='لا إنتاج شمسي، فيغذّي مولد 500 kVA كامل الحمل 320 kW، أي 80% من قدرته. وإذا كان حمل الليل أقل، يشتغل بدلاً منه المولد الأصغر المناسب.'),
]
for _c in CFG_FS:            # the night phase has no PV badge
    _c['bd'].pop('pv', None) if not _c['f'].get('pv') else None

# Hybrid: Off-Grid (grid-forming) + batteries added; gensets connect on the Off-Grid generator input.
def sim_fh():
    gy = 270
    P = [path('pv', 'M262 62 H214'), path('og', 'M150 62 H72 V128'), path('ld', 'M72 196 V250'),
         path('ob', 'M160 164 H104'), path('bt', 'M262 164 H236'),
         ] + [path(k, f'M{x+35} {gy} V258 H198 V200', True) for k, _, x in GENS]
    body = (sky() + panels(262, 38) + inv3d(152, 40) + board(40, 128)
            + factory_plain(22, 250) + load_lbl(61, 336)
            + inverter(160, 128, 76, 72, 'OFF-GRID', 'INVERTER', True, 'Grid-Forming') + battery(262, 118)
            + panel3d(116, 216, 36, 46) + '<path d="M159 236 H198" stroke="#f2a516" stroke-width="1.4" stroke-dasharray="3 3"/>'
            + ''.join(gen_small(x, gy, k, kva) for k, kva, x in GENS)
            + badge('off', 166, 111, 64) + badge('bat', 270, 236, 60)
            + ''.join(badge(k, x + 10, gy + 58, 50) for k, _, x in GENS))
    return svg(345, P, body)

_off = {k: ['مطفأ', '#c62828'] for k, _, _ in GENS}; _run = dict(_off, g3=['يعمل', '#2e7d32'])
_dim = {k: .5 for k, _, _ in GENS}
_T = {'tOn': 'يشغّل الكنترول المولد المناسب', 'tOff': 'يُطفئ الكنترول المولد', 'tChg': 'المولد يغذّي ويشحن البطاريات'}
CFG_FH = [
    {'f': {'pv': 'on', 'og': 'on', 'ld': 'on', 'ob': 'on rev', 'bt': 'on rev'}, 'sky': 'sun', 'dim': _dim,
     'bd': dict(_off, off=['يُنشئ الشبكة', '#e08a00'], bat=['تُشحن', '#2e7d32']), 'lvl': [40, 80],
     'cap': '☀️ النهار — كل المولدات مطفأة', 'sub': 'نظام Off-Grid مع البطاريات يصبح مصدر الكهرباء الأساسي داخل المنشأة (Grid-Forming) بدل المولدات، فتستمر إنفرترات On-Grid بالعمل عليه بالتنسيق معه. الألواح تغذّي الأحمال والفائض يشحن البطاريات.'},
    dict({'sky': 'cloud', 'cyc': dict(_T, **{'from': 60, 'low': 25, 'high': 100,
       'dis': {'f': {'pv': 'on slow', 'og': 'on slow', 'ld': 'on', 'ob': 'on', 'bt': 'on'}, 'dim': _dim, 'bd': dict(_off, off=['يستلم الحمل', '#e08a00'], bat=['تغذّي', '#e08a00'])},
       'chg': {'f': {'pv': 'on slow', 'og': 'on slow', 'ld': 'on', 'ob': 'on', 'bt': 'on rev', 'g3': 'on'}, 'dim': {'g1': .5, 'g2': .5}, 'bd': dict(_run, bat=['تُشحن', '#2e7d32'])}}),
     'cap': '⛅ غيوم — البطاريات تكمّل، والمولد عند الحاجة', 'sub': 'البطاريات تكمّل النقص من الطاقة الشمسية. وعند انخفاض شحنها إلى 25% يشغّل الكنترول مولداً واحداً يناسب الحمل والشحن، هنا 500 kVA: يغذّي الأحمال ويشحن البطاريات، ويُبقيه Fuel Saver فوق حدّه الأدنى. وعند اكتمال الشحن 100% ينطفئ.'}),
    {'sky': 'moon', 'cyc': dict(_T, **{'from': 60, 'low': 25, 'high': 100,
       'dis': {'f': {'ld': 'on', 'ob': 'on', 'bt': 'on'}, 'dim': _dim, 'bd': dict(_off, off=['يستلم الحمل', '#e08a00'], bat=['تغذّي', '#e08a00'])},
       'chg': {'f': {'ld': 'on', 'ob': 'on', 'bt': 'on rev', 'g3': 'on'}, 'dim': {'g1': .5, 'g2': .5}, 'bd': dict(_run, bat=['تُشحن', '#2e7d32'])}}),
     'cap': '🌙 الليل — تشغيل وإطفاء تلقائي للمولد', 'sub': 'البطاريات تغذّي الأحمال. عند 25% يشغّل الكنترول المولد المناسب: يغذّي ويشحن، وعند 100% ينطفئ وتعود البطاريات للتغذية. النِّسَب قابلة للضبط حسب المشروع.'},
]

def _kw(o):
    """wrap «N kW» (and «N kW · M%») in LTR isolates so they don't flip inside Arabic text"""
    import re
    if isinstance(o, str):
        return re.sub(r'(\d+ kVA|\d+ kW(?: · \d+%)?)', '⁦\\1⁩', o)
    if isinstance(o, list): return [_kw(x) for x in o]
    if isinstance(o, dict): return {k: _kw(v) for k, v in o.items()}
    return o
CFG_FS = _kw(CFG_FS); CFG_FH = _kw(CFG_FH)


# ---------- V262: Fuel Saver service card (same style as the solar card pp256) ----------
def _cgen(x, y, sc):
    return (f'<g transform="translate({x},{y}) scale({sc})"><rect width="44" height="26" rx="3" fill="#455a64" stroke="#90a4ae" stroke-width="1"/><rect x="18" y="5" width="22" height="7" rx="1.5" fill="#cfd8dc"/>'
            '<g stroke="#90a4ae" stroke-width="1.4"><line x1="5" y1="6" x2="5" y2="20"/><line x1="9" y1="6" x2="9" y2="20"/><line x1="13" y1="6" x2="13" y2="20"/></g>'
            '<circle cx="8" cy="28" r="2.6" fill="#263238"/><circle cx="36" cy="28" r="2.6" fill="#263238"/><circle cx="39" cy="17" r="1.6" fill="#66bb6a"/></g>')

FUEL_CARD = ('<div class="pp252c pp256h" role="button" tabindex="0" data-pp252i="fuel">'
    '<svg class="pp256bg" viewBox="0 0 200 140" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><defs>'
    '<linearGradient id="pp262sk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a1206"/><stop offset=".6" stop-color="#3a2508"/><stop offset="1" stop-color="#5a3a0c"/></linearGradient>'
    '<radialGradient id="pp262gl" cx=".85" cy=".12" r=".55"><stop offset="0" stop-color="#ffcf5a" stop-opacity=".85"/><stop offset="1" stop-color="#ffcf5a" stop-opacity="0"/></radialGradient></defs>'
    '<rect width="200" height="140" fill="url(#pp262sk)"/><rect width="200" height="140" fill="url(#pp262gl)"/><circle cx="168" cy="24" r="9" fill="#ffd54f"/>'
    + '<g opacity=".5"><g transform="translate(34,38) scale(1.05)">' + panel3d(0, 0, 44, 56, '') + '</g>'
    + '<g transform="translate(92,52) scale(.85)">' + inv3d(0, 0, '') + '</g>'
    + '<path d="M90 84 H82" stroke="#f2a516" stroke-width="1.2" stroke-dasharray="2 2"/></g>'
    + '<path d="M0 134 H200" stroke="#f2a516" stroke-width="1.2" stroke-dasharray="1.5 5" opacity=".8"/></svg>'
    '<span class="pp256l"><svg viewBox="0 0 24 24" width="10" height="10" aria-hidden="true" style="vertical-align:-1px;margin-inline-end:4px"><path d="M7 4l13 8-13 8z" fill="#fff"/></svg>شرح تفاعلي</span><span class="pp256in"><span class="pp256ti">Fuel Saver</span>'
    '<span class="pp253t">تحكّم ذكي بالمولدات</span><span class="pp256k">مولداتك شغّالة على كامل الحمل؟</span>'
    '<span class="pp256p"><i>▶</i>شاهد كيف يعمل</span></span></div>')

def _b(t):  # LTR isolate for numbers/units inside Arabic HTML
    return f'<bdi dir="ltr">{t}</bdi>'

def fuel_html():
    B = _b
    return (
    '<div class="q">هل تعلم أنه يمكنك تشغيل منشأتك بالطاقة الشمسية والمولد الكهربائي معاً، دون أن يتحمّل المولد كامل الأحمال الكهربائية؟</div>'
    '<p>في الأنظمة التقليدية، عندما يعمل المولد لتغذية منشأة صناعية أو تجارية، فإنه يتحمّل كامل الأحمال، حتى في الأوقات التي تستطيع فيها الطاقة الشمسية المساهمة في تغطية احتياجات المنشأة.</p>'
    f'<p>هنا تأتي أهمية تقنية Fuel Saver Controller التي نقدّمها في {B("PETRA POWER ENERGY")}.</p>'
    '<h3>كيف تعمل هذه التقنية؟</h3>'
    '<p>نقوم بدمج إنفرترات طاقة شمسية بنظام <bdi>On-Grid</bdi> تدعم التحكم بالقدرة مع المولد الكهربائي، ونضيف نظام Fuel Saver Controller ليكون حلقة التحكم والتنسيق بينهما.</p>'
    f'<p>يقيس نظام التحكم حمل المولد لحظة بلحظة، ويضبط إنتاج الإنفرترات بحيث يبقى المولد عند حدّ أدنى آمن من قدرته (عادةً حوالي {B("30%")}، ويُضبط حسب نوع المولد وتوصيات الشركة المصنّعة)، حتى لا يتضرّر المحرّك من العمل على حمل منخفض جداً، بينما تغطي الطاقة الشمسية بقية الأحمال من الإنتاج المتاح.</p>'
    f'<p>كما يمنع النظام رجوع الطاقة من الإنفرترات إلى المولد {B("(Reverse Power)")}، لأنه قد يضرّ المولد ويؤثّر على استقرار المنظومة.</p>'
    '<h3>إذا كان لديك أكثر من مولد</h3>'
    f'<p>يختار الكنترول أصغر مولد يقدر يشيل كامل حمل المنشأة وحده، ثم يُبقيه على حوالي {B("30%")} من قدرته، وتغطي الطاقة الشمسية الباقي. وكلما خفّ الحمل، ينتقل إلى مولد أصغر فيقلّ استهلاك الوقود. ويتم التبديل حسب تصميم المشروع: بتحويل سريع خلال جزء من الثانية، أو بالتزامن {B("(Synchronization)")} دون أي انقطاع.</p>'
    + block('fs', sim_fs()) +
    '<h3>مثال عملي يوضّح الفكرة</h3>'
    f'<div class="ex">لنفترض أن لديك مصنعاً بحمل {B("320 kW")}، ومولداً بقدرة {B("500 kVA")} (حوالي {B("400 kW")})، ومنظومة طاقة شمسية بقدرة كافية. خلال ساعات النهار، وعندما يكون الإنتاج الشمسي كافياً:'
    f'<div class="bx"><div class="g"><b dir="ltr">120 kW</b><small>المولد الكهربائي<br>({B("30%")} من قدرة المولد)</small></div><div class="s"><b dir="ltr">200 kW</b><small>الطاقة الشمسية</small></div></div></div>'
    f'<p>وإذا كان لديك عدة مولدات، يختار النظام أصغر مولد يكفي الحمل: مثلاً عند حمل {B("180 kW")} ينتقل إلى مولد {B("300 kVA")}، وعند {B("60 kW")} إلى مولد {B("100 kVA")}.</p>'
    '<p>وعندما ينخفض الإنتاج الشمسي، كما في الغيوم أو آخر النهار، يتولّى المولد تلقائياً تغطية الفرق دون انقطاع عن الأحمال.</p>'
    '<h3>إطفاء المولد خلال النهار: دمج نظام <bdi>Off-Grid</bdi></h3>'
    f'<p>إذا كنت ترغب بإطفاء المولد بالكامل خلال النهار، نضيف إلى المنظومة نظام طاقة شمسية من نوع <bdi>Off-Grid</bdi> مع بطاريات تخزين {B("(Battery Storage)")}، بقدرة تُصمَّم حسب أحمال المنشأة وتيارات إقلاع المحركات.</p>'
    f'<p>يعمل نظام <bdi>Off-Grid</bdi> كمصدر رئيسي يُنشئ الشبكة الكهربائية {B("(Grid-Forming)")} داخل المنشأة بدلاً من المولد، فتستمر إنفرترات <bdi>On-Grid</bdi> بالعمل عليه بالتنسيق معه. وبذلك يصبح تشغيل المنشأة من الطاقة الشمسية خلال النهار، عند توفّر إنتاج شمسي كافٍ، بينما يبقى المولد مطفأً.</p>'
    + block('fh', sim_fh(), 'مع <bdi>Off-Grid</bdi> والبطاريات') +
    f'<p>وتُستخدم البطاريات لتثبيت المنظومة وتغطية تقلّبات الإنتاج الشمسي. وعند انخفاض شحن البطاريات إلى حدّ معيّن (مثلاً {B("25%")})، يشغّل النظام تلقائياً مولداً واحداً مناسباً يغذّي الأحمال ويشحن البطاريات، ثم يُطفئه عند اكتمال الشحن ({B("100%")}). والنِّسَب قابلة للضبط حسب المشروع.</p>'
    '<h3>ما الذي يحققه لك نظام Fuel Saver Controller؟</h3><ul>'
    '<li>تقليل استهلاك الديزل من خلال تخفيض الطاقة التي ينتجها المولد (تُحسب نسبة التوفير الفعلية حسب دراسة كل منشأة).</li>'
    '<li>تخفيف الحمل عن المولد مع الحفاظ على حدّ أدنى آمن لتشغيله.</li>'
    '<li>إدارة ذكية للطاقة بين المولد والطاقة الشمسية.</li>'
    f'<li>إمكانية ربط عدة مولدات بقدرات مختلفة (مثل {B("100")} و{B("300")} و{B("500 kVA")}): يشغّل النظام مولداً واحداً فقط في كل وقت، يختاره حسب حمل المنشأة ويُطفئ الباقي، فيعمل دائماً أصغر مولد يكفي الحمل.</li>'
    '<li>مع إضافة نظام <bdi>Off-Grid</bdi> والبطاريات: إطفاء المولد خلال النهار عند توفّر إنتاج شمسي كافٍ، وتقليل ساعات تشغيله وتكاليف صيانته من زيوت وفلاتر.</li>'
    '<li>إمكانية التشغيل التلقائي أو التحكم اليدوي بالمولدات حسب تصميم لوحة التحكم.</li></ul>'
    f'<h3>لماذا {B("PETRA POWER ENERGY")}؟</h3>'
    '<p>نحن لا نكتفي بتركيب إنفرترات وألواح شمسية، بل نصمّم وننفّذ أنظمة تحكم متخصصة تربط مصادر الطاقة المختلفة ضمن منظومة واحدة، بعد دراسة الأحمال وقدرات المولدات وإنتاج الطاقة الشمسية وطريقة التشغيل المناسبة لكل منشأة.</p>'
    '<div class="q">لا تجعل مولدك يتحمّل كامل استهلاك منشأتك، عندما تستطيع الاستفادة من الطاقة الشمسية لتشارك في تغذية أحمالك وتخفيف تكاليف التشغيل.</div>'
    '<div class="end"><b dir="ltr">PETRA POWER ENERGY</b><span>حلول هندسية متقدمة لإدارة الطاقة وتوفير الوقود.</span></div>')
