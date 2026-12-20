#!/usr/bin/env python3
"""V361: writes /privacy/ /terms/ /shipping/ (Arabic + English, no build step needed after). Run: python3 tools/legal_pages.py
Owner rule: never name the hosting/data companies in these texts."""
import os, html
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = lambda t: '<bdi dir="ltr">%s</bdi>' % t
MAIL = '<a href="mailto:info@petrapowerstore.com" dir="ltr">info@petrapowerstore.com</a>'
UL = lambda *x: '<ul>' + ''.join('<li>%s</li>' % i for i in x) + '</ul>'
NAMES = {'privacy': ('سياسة الخصوصية', 'Privacy Policy'), 'terms': ('شروط الاستخدام', 'Terms of Use'), 'shipping': ('الشحن والاستبدال', 'Shipping & Replacement')}
RET_AR = 'إذا وصلك المنتج تالفاً، فأبلغنا خلال <b>48 ساعة</b> من الاستلام مع صورة للمنتج، و<b>نستبدله وتكاليف الشحن علينا</b>. وإذا لم يعد المنتج متوفراً، نعيد لك ثمنه، أو تختار منتجاً آخر وتدفع فرق السعر إن وُجد.'
RET_EN = 'If your product arrives damaged, tell us within <b>48 hours</b> of receiving it and send a photo. <b>We will replace it and cover the shipping cost</b>. If the product is no longer available, we refund its price, or you can choose another product and pay the price difference, if any.'
P = {
'privacy': {
 'ar': ('نطلب منك فقط ما نحتاجه لتجهيز طلبك والتواصل معك. <b>لا نبيع بياناتك</b>، ولا نطلب بطاقة بنكية داخل المتجر.', [
  ('ما البيانات التي نجمعها؟', UL('<b>عند الطلب:</b> الاسم ورقم الهاتف، واسم الشركة والملاحظات إن كتبتها، والمنتجات المطلوبة.', '<b>عند متابعة العروض:</b> الاسم ورقم الهاتف والفرع.', '<b>عند التقييم:</b> الاسم والتقييم وما تكتبه.', '<b>إحصاءات الزيارة:</b> رقم عشوائي لجهازك، والمنتجات والأقسام التي فتحتها، ومن أين وصلت إلينا، بدون اسمك.')),
  ('لماذا نستخدمها؟', 'لتجهيز طلبك وعرض السعر والتواصل معك، وإرسال العروض إن طلبتها، وتحسين المتجر.'),
  ('ما الذي يبقى على جهازك؟', 'السلة والمفضلة واللغة تُحفظ على جهازك. وعند البحث بصورة، تُحلَّل الصورة على جهازك ولا تُحفظ لدينا. أما البحث الصوتي فتعالجه خدمة الصوت في متصفحك.'),
  ('مع من نشاركها؟', 'لا نشارك بياناتك إلا مع مزوّدي الخدمات التقنية اللازمة لعمل المتجر، مثل حفظ البيانات والاستضافة، أو إذا طلبها القانون. وعند إرسال الطلب تنتقل المحادثة إلى واتساب وتخضع لسياسته.'),
  ('كيف نحميها وكم نحتفظ بها؟', 'الاتصال بالمتجر مشفّر، ولا يطّلع على بيانات الزبائن إلا المخوّلون من فريقنا. نحتفظ بها ما دمنا نحتاجها لخدمتك أو للمحاسبة.'),
  ('ما حقوقك؟', 'يمكنك إيقاف العروض في أي وقت، وطلب الاطلاع على بياناتك أو تصحيحها أو حذفها. وقد نحتفظ بالفواتير لحاجات المحاسبة.'),
  ('كيف تتواصل معنا؟', MAIL + ' أو عبر واتساب من قسم «تواصل معنا» في المتجر.'),
  ('تعديل السياسة', 'قد نحدّث هذه السياسة، ويظهر تاريخ آخر تحديث في أعلى الصفحة.')]),
 'en': ('We only ask for what we need to prepare your order and contact you. <b>We do not sell your data</b>, and we never ask for a bank card in the store.', [
  ('What data do we collect?', UL('<b>When you order:</b> your name and phone number, your company name and notes if you add them, and the products you request.', '<b>When you follow our offers:</b> your name, phone number and branch.', '<b>When you leave a review:</b> your name, rating and what you write.', '<b>Visit statistics:</b> a random number for your device, the products and sections you open, and how you reached us, without your name.')),
  ('Why do we use it?', 'To prepare your order and quotation, contact you, send offers if you asked for them, and improve the store.'),
  ('What stays on your device?', 'Your cart, favourites and language are saved on your device. When you search by photo, the photo is analysed on your device and we do not keep it. Voice search is handled by the speech service in your browser.'),
  ('Who do we share it with?', 'We only share your data with the technical service providers needed to run the store, such as data storage and hosting, or when the law requires it. When you send an order, the conversation moves to WhatsApp and follows its policy.'),
  ('How do we protect it, and for how long do we keep it?', 'The connection to the store is encrypted, and only authorised members of our team can see customer data. We keep it for as long as we need it to serve you or for accounting.'),
  ('What are your rights?', 'You can stop offers at any time, and ask to see, correct or delete your data. We may keep invoices for accounting.'),
  ('How can you contact us?', MAIL + ' or on WhatsApp from the “Contact us” section of the store.'),
  ('Changes to this policy', 'We may update this policy. The date of the last update is shown at the top of the page.')])},
'terms': {
 'ar': ('باستخدامك متجر ' + B('Petra Power Energy') + ' فأنت توافق على هذه الشروط.', [
  ('الطلب والتأكيد', 'إرسال الطلب لا يعني إتمام البيع. يصبح الطلب مؤكداً بعد أن نراجعه ونؤكد لك السعر والتوفر عبر واتساب.'),
  ('الأسعار', 'الأسعار بالدولار الأميركي ولا تشمل الشحن، وقد تتغير قبل تأكيد الطلب. السعر النهائي هو السعر الذي نؤكده لك.'),
  ('الصور والمواصفات', 'نحرص على دقة الصور والمواصفات، وقد يختلف الشكل قليلاً حسب دفعة التصنيع. إذا كانت إحدى المواصفات أساسية لعملك فاسألنا قبل الطلب.'),
  ('الشحن والمنتج التالف', 'الشحن داخل لبنان وداخل سوريا. ' + RET_AR),
  ('السلامة والتركيب', 'المنتجات الكهربائية يجب أن يختارها ويركّبها كهربائي مختص. لا نتحمل الأضرار الناتجة عن تركيب خاطئ أو استخدام خارج المواصفات.'),
  ('المحتوى والعلامات', 'شعار ' + B('Petra Power Energy') + ' وتصاميمه ملك لنا. وأسماء الشركات المصنّعة وعلاماتها ملك لأصحابها.'),
  ('تعديل الشروط', 'قد نحدّث هذه الشروط، ويظهر تاريخ آخر تحديث في أعلى الصفحة.')]),
 'en': ('By using the Petra Power Energy store, you agree to these terms.', [
  ('Orders and confirmation', 'Sending an order does not complete the sale. The order is confirmed after we review it and confirm the price and availability with you on WhatsApp.'),
  ('Prices', 'Prices are in US dollars and do not include shipping. They may change before the order is confirmed. The final price is the one we confirm to you.'),
  ('Photos and specifications', 'We take care to keep photos and specifications accurate. The appearance may vary slightly between production batches. If a specification is critical for your work, ask us before ordering.'),
  ('Shipping and damaged products', 'We ship within Lebanon and within Syria. ' + RET_EN),
  ('Safety and installation', 'Electrical products must be selected and installed by a qualified electrician. We are not responsible for damage caused by incorrect installation or use outside the specifications.'),
  ('Content and trademarks', 'The Petra Power Energy logo and designs belong to us. Manufacturers’ names and trademarks belong to their owners.'),
  ('Changes to these terms', 'We may update these terms. The date of the last update is shown at the top of the page.')])},
'shipping': {
 'ar': ('نشحن داخل لبنان وداخل سوريا. وإذا وصلك المنتج تالفاً، <b>نستبدله والشحن علينا</b>.', [
  ('تكلفة الشحن', UL('داخل لبنان: <b>' + B('$2 – $10') + '</b>', 'داخل سوريا: <b>' + B('$2 – $10') + '</b>') + '<p>تُحدَّد التكلفة حسب المنطقة وتُؤكَّد قبل الإرسال.</p>'),
  ('إذا وصل المنتج تالفاً', RET_AR),
  ('كيف تبلغنا؟', 'أرسل لنا رقم الطلب وصورة المنتج عبر واتساب من قسم «تواصل معنا» في المتجر.')]),
 'en': ('We ship within Lebanon and within Syria. If your product arrives damaged, <b>we replace it and cover the shipping</b>.', [
  ('Shipping cost', UL('Within Lebanon: <b>$2 – $10</b>', 'Within Syria: <b>$2 – $10</b>') + '<p>The cost depends on your area and is confirmed before dispatch.</p>'),
  ('If the product arrives damaged', RET_EN),
  ('How do you tell us?', 'Send us your order number and a photo of the product on WhatsApp from the “Contact us” section of the store.')])}}
CSS = '''*{box-sizing:border-box}body{margin:0;background:#fff;color:#1c1c1e;font:16px/1.8 system-ui,-apple-system,"Segoe UI",Tahoma,Arial,sans-serif}html[lang=en] .ar,html[lang=ar] .en{display:none}
header{background:#111;border-bottom:3px solid #C9971F;color:#fff}.in{max-width:720px;margin:auto;padding:0 20px}header .in{display:flex;align-items:center;gap:12px;min-height:72px}header img{height:48px;width:auto}header b{flex:1;font-size:16px;letter-spacing:.3px}
header button,header a.x{background:none;border:1px solid #5a4a22;border-radius:10px;color:#F2B632;min-width:44px;height:44px;padding:0 11px;font:inherit;font-size:15px;font-weight:700;cursor:pointer;text-decoration:none;display:grid;place-items:center}
h1{font-size:26px;line-height:1.4;margin:22px 0 2px}.d{color:#6b6b70;font-size:14px;margin:0 0 14px}.k{background:#FFF8E6;border:1px solid #EBD28C;border-radius:14px;padding:13px 16px}h2{font-size:18px;line-height:1.5;margin:22px 0 5px;display:flex;gap:10px;align-items:center}h2 i{font:700 14px Arial;background:#8a6410;color:#fff;border-radius:50%;flex:0 0 27px;height:27px;display:grid;place-items:center}
p{margin:0}ul{margin:0;padding-inline-start:20px}li::marker{color:#C9971F}main a{color:#8a6410}footer{border-top:1px solid #ddd;margin:28px 0 34px;padding-top:8px;display:flex;flex-wrap:wrap;justify-content:center;align-items:center;font-size:13.5px;color:#6b6b70}footer a{color:#8a6410;white-space:nowrap;padding:11px 5px;text-decoration:none;font-weight:600}footer a[aria-current]{color:#6b6b70}'''
JS = '''var L=/[?&]lang=en/.test(location.search)?'en':'ar';function S(l){L=l;var d=document.documentElement;d.lang=l;d.dir=l=='en'?'ltr':'rtl';document.title=T[l]+' | Petra Power Energy';document.getElementById('lg').textContent=l=='en'?'ع':'EN';document.querySelectorAll('footer a').forEach(function(a){a.href=a.href.split('?')[0]+(l=='en'?'?lang=en':'')})}
S(L);document.getElementById('lg').onclick=function(){S(L=='en'?'ar':'en');history.replaceState(null,'',L=='en'?'?lang=en':location.pathname)};
document.getElementById('x').onclick=function(e){if(/\\/shop\\//.test(document.referrer)&&history.length>1){e.preventDefault();history.back()}};'''
def body(k, l):
    key, secs = P[k][l]; i = l == 'en'
    o = '<section class="%s"%s><h1>%s</h1><p class="d">%s</p><div class="k">%s</div>' % (l, ' dir="ltr" lang="en"' if i else ' dir="rtl" lang="ar"', NAMES[k][i], 'Last updated: 20 December 2026' if i else 'آخر تحديث: 20 ديسمبر 2026', key)
    for n, (h, t) in enumerate(secs, 1):
        o += '<h2><i>%d</i>%s</h2>%s' % (n, h, t if t.startswith('<ul') else '<p>%s</p>' % t)
    return o + '<footer>' + ' · '.join('<a href="/%s/"%s>%s</a>' % (q, ' aria-current="page"' if q == k else '', NAMES[q][i].replace('&', '&amp;')) for q in NAMES) + '</footer></section>'
for k in P:
    import json
    d = {'privacy': 'سياسة الخصوصية في متجر Petra Power Energy: ما البيانات التي نجمعها ولماذا وما حقوقك.', 'terms': 'شروط استخدام متجر Petra Power Energy: الطلب والأسعار والشحن والسلامة.', 'shipping': 'الشحن داخل لبنان وسوريا واستبدال المنتج التالف في متجر Petra Power Energy.'}[k]
    out = ('<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%s | Petra Power Energy</title><meta name="description" content="%s"><link rel="canonical" href="https://petrapowerstore.com/%s/"><link rel="icon" href="/icon-192.png"><meta name="theme-color" content="#111111"><style>%s</style></head><body><header><div class="in"><img src="/brand/petra-emblem-flat.png" alt="" width="50" height="48"><b dir="ltr">PETRA POWER ENERGY</b><button id="lg" type="button" aria-label="English / العربية">EN</button><a class="x" id="x" href="/shop/" aria-label="إغلاق · Close">✕</a></div></header><main class="in">%s%s</main><script>var T=%s;%s</script></body></html>'
           % (NAMES[k][0], d, k, CSS, body(k, 'ar'), body(k, 'en'), json.dumps({'ar': NAMES[k][0], 'en': NAMES[k][1]}, ensure_ascii=False), JS))
    os.makedirs(os.path.join(ROOT, k), exist_ok=True); open(os.path.join(ROOT, k, 'index.html'), 'w', encoding='utf-8').write(out)
