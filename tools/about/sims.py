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
    all('[data-gauge]').forEach(e=>e.setAttribute('width',(Math.max(.02,p.g||0)*90).toFixed(1)));};
  const say=(t,c)=>{if(!st)return;st.textContent=t;st.className='p4s '+c;};
  const ctrl=()=>{box.querySelector('.p4d').innerHTML='<button type="button" data-p4a="p" aria-label="السابق">R</button>'.replace('R',PP254R)+C.map((_,j)=>'<button type="button" class="dt'+(j===k?' a':'')+'" data-p4i="'+j+'" aria-label="المرحلة '+(j+1)+'"><i></i></button>').join('')+'<button type="button" data-p4a="n" aria-label="التالي">L</button>'.replace('L',PP254L);};
  const cyc=(c,t)=>{let v=c.from,m='dis';apply(c.dis);setLvl(v);
    const step=()=>{if(!alive(t))return;
      if(m==='dis'){v-=1;setLvl(v);if(v<=c.low){m='chg';apply(c.chg);say('⚡ البطارية '+iso(c.low)+' — يشتغل المولد تلقائياً','ev');setTimeout(step,1400);return;}say('🔋 '+iso(v)+' ↓ البطاريات تغذّي الأحمال','dn');setTimeout(step,80);}
      else{v+=1;setLvl(v);if(v>=c.high){m='dis';apply(c.dis);say('✅ البطارية '+iso(c.high)+' — ينطفئ المولد تلقائياً','ev');setTimeout(step,1600);return;}say('🔌 '+iso(v)+' ↑ المولد يشحن البطاريات','up');setTimeout(step,45);}};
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
    return 'const PP254=' + json.dumps(fix({'on': CFG_ON, 'off': CFG_OFF, 'hy': CFG_HY}), ensure_ascii=False) + ';const PP254R='+json.dumps(ARR_R)+',PP254L='+json.dumps(ARR_L)+';\n'
