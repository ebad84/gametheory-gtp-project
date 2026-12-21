from playwright.sync_api import sync_playwright
CSS = """
@page { size: A4; margin: 0 }
:root{--e900:#022c22;--e800:#064e3b;--e700:#047857;--e600:#059669;--e500:#10b981;--e300:#6ee7b7;--e100:#d1fae5;--e50:#ecfdf5;--ink:#0f2f26;--gold:#d4a72c}
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body{font-family:'DejaVu Sans',sans-serif;direction:rtl;color:var(--ink);font-size:11.2pt;line-height:1.95}
.page{width:210mm;height:297mm;position:relative;overflow:hidden;page-break-after:always;background:#fff;padding:20mm 18mm 18mm}
.page:last-child{page-break-after:auto}
.hdr{position:absolute;top:0;right:0;left:0;height:12mm;background:linear-gradient(90deg,var(--e800),var(--e600));color:#d1fae5;font-size:8.5pt;display:flex;justify-content:space-between;align-items:center;padding:0 18mm}
.tight{font-size:10pt;line-height:1.72}.tight h1{margin:2mm 0 2mm}.tight h2{margin:3mm 0 1.5mm}.tight .f{margin:2mm 0;padding:2mm}.tight .card,.tight .note,.tight .ok{font-size:9.6pt}
.ftr{position:absolute;bottom:7mm;right:18mm;left:18mm;display:flex;justify-content:space-between;color:var(--e700);font-size:8.5pt;border-top:1.2px solid var(--e100);padding-top:2mm}
h1{font-size:21pt;color:var(--e800);margin:4mm 0 3mm;line-height:1.5;border-right:5px solid var(--e500);padding-right:4mm}
h2{font-size:14pt;color:var(--e700);margin:5mm 0 2mm}
p{margin:1.5mm 0 2.5mm;text-align:justify}
.cover{padding:0;background:radial-gradient(circle at 80% 15%,#10b98155 0,transparent 45%),radial-gradient(circle at 10% 90%,#6ee7b744 0,transparent 40%),linear-gradient(160deg,var(--e900) 0%,var(--e800) 55%,#047857 100%);color:#ecfdf5}
.cover .ring{position:absolute;border:2px solid #6ee7b744;border-radius:50%}
.cover .tag{position:absolute;top:30mm;right:22mm;background:#10b98133;border:1px solid #6ee7b788;color:#a7f3d0;padding:2mm 6mm;border-radius:20px;font-size:10pt}
.cover .t{position:absolute;top:80mm;right:22mm;left:22mm}
.cover .t h1{color:#fff;border:none;padding:0;font-size:33pt;line-height:1.55;margin:0 0 6mm}
.cover .t .sub{font-size:14pt;color:#a7f3d0;line-height:1.9}
.cover .bar{width:42mm;height:4px;background:var(--gold);margin:7mm 0;border-radius:3px}
.cover .meta{position:absolute;bottom:22mm;right:22mm;left:22mm;display:flex;gap:6mm}
.cover .meta div{flex:1;background:#ffffff14;border:1px solid #6ee7b755;border-radius:10px;padding:4mm;text-align:center;font-size:10pt;color:#d1fae5}
.cover .meta b{display:block;font-size:19pt;color:#fff}
.cards{display:flex;gap:4mm;margin:3mm 0}
.card{flex:1;background:var(--e50);border:1px solid var(--e100);border-top:4px solid var(--e500);border-radius:8px;padding:3.5mm 4mm;font-size:10.3pt;line-height:1.85}
.card h3{margin:0 0 1.5mm;color:var(--e700);font-size:12pt}
.note{background:#fffbeb;border-right:5px solid var(--gold);padding:3mm 4mm;border-radius:6px;font-size:10.3pt;margin:3mm 0}
.ok{background:var(--e50);border-right:5px solid var(--e600);padding:3mm 4mm;border-radius:6px;font-size:10.3pt;margin:3mm 0}
table{width:100%;border-collapse:collapse;margin:3mm 0;font-size:10pt}
th{background:var(--e700);color:#fff;padding:2mm 2.5mm;font-weight:700}
td{padding:1.8mm 2.5mm;border-bottom:1px solid var(--e100);text-align:center}
tr:nth-child(even) td{background:var(--e50)}
tr.hl td{background:#a7f3d0;font-weight:700}
.l{direction:ltr;unicode-bidi:isolate;display:inline-block;font-family:'DejaVu Sans Mono','DejaVu Sans',monospace;font-size:9.6pt;background:#ecfdf5;border:1px solid #a7f3d0;border-radius:4px;padding:0 1.6mm;line-height:1.5}
.f{direction:ltr;text-align:center;font-size:12.5pt;background:var(--e50);border:1.5px solid var(--e500);border-radius:8px;padding:3mm;margin:3mm 0;font-family:'DejaVu Sans Mono','DejaVu Sans',monospace;color:var(--e800)}
ul{margin:1mm 0 2mm;padding-right:6mm} li{margin:.6mm 0}
.steps{display:flex;gap:2.5mm;margin:3mm 0}
.step{flex:1;text-align:center;background:linear-gradient(180deg,var(--e600),var(--e800));color:#fff;border-radius:10px;padding:3mm 1.5mm;font-size:9.4pt;line-height:1.7}
.step b{display:block;font-size:15pt;color:#a7f3d0}
.big{display:flex;gap:4mm;margin:3mm 0}
.kpi{flex:1;text-align:center;background:var(--e800);color:#d1fae5;border-radius:10px;padding:3.5mm 2mm;font-size:9.4pt;line-height:1.6}
.kpi b{display:block;font-size:20pt;color:#6ee7b7}
img.fig{display:block;margin:2mm auto;border-radius:8px;border:1px solid var(--e100)}
"""
def page(n, title, body, sec="", cls=""):
    return f'<div class="page {cls}"><div class="hdr"><span>{sec}</span><span>پروژه نظریه بازی‌ها و تحلیل گراف</span></div>{body}<div class="ftr"><span>OASIS · Brain Network Games</span><span>{n}</span></div></div>'

cover = '''<div class="page cover">
<div class="ring" style="width:170mm;height:170mm;left:-60mm;top:-50mm"></div>
<div class="ring" style="width:120mm;height:120mm;left:110mm;bottom:-40mm"></div>
<div class="tag">پروژه پایانی · نظریه بازی‌ها و تحلیل گراف</div>
<div class="t"><h1>شبکه‌های مغزی<br>و تعادل نش</h1><div class="bar"></div>
<div class="sub">از داده‌های MRI مطالعه OASIS تا گراف همبستگی و بازی هماهنگی شبکه‌ای؛ شرح کامل کار، نتایج و یک مثال متفاوت از مثال استاد</div></div>
<div class="meta"><div><b>۱۶۸</b>ناحیه مغزی (گره)</div><div><b>۴۲۴</b>سوژه MRI</div><div><b>۲</b>فاز + ویدیو</div><div><b>۳</b>سطح استراتژی</div></div>
</div>'''

p2 = page(2,"","""
<h1>پروژه دقیقاً چیست؟</h1>
<p>درس «نظریه بازی‌ها و تحلیل گراف» از ما می‌خواهد داده‌های عددی MRI را به یک <b>گراف</b> تبدیل کنیم و روی آن یک <b>بازی نظریه‌ای</b> تعریف و تحلیل کنیم. نیازی به تصاویر خام نیست؛ فقط فایل‌های آماری FreeSurfer کافی است.</p>
<div class="steps">
<div class="step"><b>۱</b>فاز اول<br>استخراج ویژگی<br>و ساخت گراف</div>
<div class="step"><b>۲</b>فاز دوم<br>بازی روی گراف<br>ماتریس پرداخت و نش</div>
<div class="step"><b>۳</b>ویدیو<br>حداکثر ۳۰ دقیقه<br>با توضیح منطق</div>
<div class="step"><b>۴</b>تحویل<br>یک فایل ZIP<br>code + outputs + video</div>
</div>
<h2>بارم‌بندی (مجموع ۷ نمره)</h2>
<table><tr><th>بخش</th><th>شرح</th><th>نمره</th></tr>
<tr><td>فاز ۱</td><td>انتخاب داده، تعریف گره/یال، استدلال و خلاقیت</td><td>۱٫۵</td></tr>
<tr><td>فاز ۱</td><td>صحت پیاده‌سازی، رسم گراف، فایل همسایگی</td><td>۰٫۷۵</td></tr>
<tr><td>فاز ۲</td><td>تعریف کامل ۴ مؤلفه بازی</td><td>۱٫۵</td></tr>
<tr><td>فاز ۲</td><td>ماتریس پرداخت و تعادل نش</td><td>۱٫۰</td></tr>
<tr><td>فاز ۲</td><td>کد پایتون و خروجی JSON/CSV</td><td>۰٫۷۵</td></tr>
<tr><td>ویدیو</td><td>توضیح کامل و واضح، کمتر از ۳۰ دقیقه</td><td>۱٫۵</td></tr></table>
<div class="note"><b>هشدار استاد:</b> مثال پایه (۴ ناحیه، ۲ بازیکن، همبستگی ساختگی ۰٫۹۹) فقط برای فهمیدن روند است. تحویل عین آن <b>نمره خلاقیت را صفر</b> می‌کند. پیشنهاد خودشان: مقیاس بزرگ‌تر (حداقل ۳۰ تا ۱۴۸ ناحیه)، بازی چندنفره یا غیرخطی و توجیه بالینی.</div>
<h2>مثال استاد در یک نگاه</h2>
<div class="cards"><div class="card"><h3>گراف</h3>هیپوکامپ چپ/راست، آمیگدال چپ و تالاموس چپ؛ یال با <span class="l">|r| ≥ 0.90</span>. تالاموس منزوی است.</div>
<div class="card"><h3>بازی</h3>۲ بازیکن (دو هیپوکامپ)، استراتژی H/L، مطلوبیت <span class="l">U = r·I(s1=s2)</span> و دو تعادل (H,H) و (L,L).</div></div>
""","مقدمه")

p3 = page(3,"","""
<h1>داده‌ها: داخل زیپ چه بود؟</h1>
<div class="big"><div class="kpi"><b>۴۲۴</b>پوشه سوژه</div><div class="kpi"><b>۱۹</b>اسکن تکراری MR2 (حذف شد)</div><div class="kpi"><b>۲۲۵</b>سوژه دارای CDR<br>(Control ۱۳۲ + Impaired ۹۳)</div></div>
<ul>
<li>هر سوژه: <span class="l">aseg.stats</span> (۴۸ ساختار زیرقشری و عمومی) و <span class="l">aparc.stats</span> (اطلس ۳۴ ناحیه) و <span class="l">aparc.a2005s.stats</span> (اطلس ریزتر با ۷۷ ناحیه در هر نیمکره).</li>
<li>برچسب بیماری: ستون <span class="l">CDR</span> فایل <span class="l">oasis_cross-sectional.csv</span>؛ ۲۰۱ سوژه (عمدتاً جوان) CDR ندارند و فقط در بررسی‌های عمومی کاربرد دارند.</li>
<li>فایل xlsx در واقع جدول <b>reliability</b> (۲۰ اسکن تکراری) بود، نه برچسب بیماری؛ این را در ویدیو باید مستند کنیم.</li>
<li>در اطلس ریزتر دو ناحیه برای چند سوژه موجود نبود (<span class="l">S_subcentral_ant</span> برای ۱۵ نفر و <span class="l">S_paracentral</span> برای ۲ نفر)؛ با همبستگی «جفت‌کامل» مدیریت شد.</li></ul>
<h2>گروه‌بندی بالینی</h2>
<table><tr><th>گروه</th><th>معیار</th><th>تعداد (پس از حذف MR2)</th></tr>
<tr><td>Control</td><td><span class="l">CDR = 0</span></td><td>۱۳۲</td></tr>
<tr><td>Impaired</td><td><span class="l">CDR ≥ 0.5</span></td><td>۹۳</td></tr>
<tr><td>بدون برچسب</td><td>CDR خالی</td><td>کنار گذاشته شد</td></tr></table>
<div class="ok"><b>چرا MR2 حذف شد؟</b> هر فایل MR2 اسکن دوباره‌ی همان فرد است؛ نگه‌داشتنش استقلال نمونه‌ها را خراب می‌کند و همبستگی‌ها را بیش‌ازحد بالا می‌برد.</div>
<h2>چرا اطلس ریزتر؟</h2>
<p>مثال استاد فقط ۴ ناحیه داشت. ما از اطلس <span class="l">a2005s</span> حدود <b>۱۵۴ ناحیه قشری</b> گرفتیم و <b>۱۴ ساختار زیرقشری</b> (تالاموس، کودیت، پوتامن، پالیدوم، هیپوکامپ، آمیگدال و آکومبنس در دو نیمکره) را اضافه کردیم؛ در مجموع <b>۱۶۸ گره</b>.</p>
""","داده")

p4 = page(4,"","""
<h1>فاز ۱: ساخت گراف</h1>
<div class="steps">
<div class="step"><b>۱</b>پارس فایل‌ها<br>و ادغام برچسب‌ها</div>
<div class="step"><b>۲</b>حذف اثر سن،<br>جنس، eTIV</div>
<div class="step"><b>۳</b>همبستگی<br>پیرسون جفتی</div>
<div class="step"><b>۴</b>FDR و آستانه<br>بر اساس چگالی</div>
<div class="step"><b>۵</b>گراف، تصویر<br>و فایل همسایگی</div></div>
<h2>تصمیم‌های خلاقانه</h2>
<ul>
<li><b>ویژگی گره:</b> حجم ماده خاکستری هر ناحیه (برای زیرقشر: حجم ساختار).</li>
<li><b>residualسازی:</b> قبل از همبستگی، اثر سن، سن²، جنس و اندازه سر (eTIV) را برداشتیم؛ وگرنه همبستگی‌ها فقط اثر «بزرگی سر» و «پیری» بودند.</li>
<li><b>یال علامت‌دار و وزن‌دار:</b> علامت همبستگی نگه داشته شد (هم‌تغییری یا جبران).</li>
<li><b>آستانه:</b> به‌جای عدد ثابت ۰٫۹۰، یال‌های معنادار (<span class="l">q &lt; 0.05</span> با FDR) و ۸٪ برتر از نظر <span class="l">|r|</span> نگه داشته شد.</li>
<li><b>دو گراف:</b> Control و Impaired، تا بتوان مقایسه بالینی کرد.</li></ul>
<table><tr><th>شاخص</th><th>Control</th><th>Impaired</th></tr>
<tr><td>تعداد سوژه</td><td>۱۳۲</td><td>۹۳</td></tr>
<tr><td>تعداد یال</td><td>۱۱۲۲</td><td>۱۱۲۲</td></tr>
<tr><td>آستانه <span class="l">|r|</span> معادل</td><td>۰٫۲۶۷</td><td>۰٫۳۲۷</td></tr>
<tr><td>گره ایزوله</td><td>۳</td><td>۳</td></tr>
<tr><td>میانگین درجه</td><td>۱۳٫۴</td><td>۱۳٫۴</td></tr>
<tr><td>خوشه‌بندی</td><td>۰٫۳۱۴</td><td>۰٫۳۲۲</td></tr>
<tr><td>یال مشترک بین دو گراف</td><td colspan="2">۳۴۳ (ژاکارد ۰٫۱۸)</td></tr></table>
<div class="note"><b>صداقت علمی:</b> فقط ۲ یال از ۱۱۲۲ یال منفی است؛ پس «علامت‌دار بودن» در داده اثر کمی دارد و در ویدیو نباید بزرگش کنیم. همچنین آستانه Impaired بزرگ‌تر شد چون نمونه کوچک‌تر است و همبستگی‌های نویزی بزرگ‌تر دیده می‌شوند.</div>
""","فاز اول")

p5 = page(5,"","""
<h1>گراف نهایی و فایل همسایگی</h1>
<img class="fig" src="graph.png" style="width:122mm">
<p style="font-size:9.8pt;text-align:center">گراف گروه Control؛ گره‌ها روی حلقه بر اساس لوب/ساختار رنگ شده‌اند، اندازه گره متناسب با درجه است. یال سبز یعنی همبستگی مثبت.</p>
<h2>نمونه فایل همسایگی (<span class="l">graph_neighbors.txt</span>)</h2>
<div class="f" style="font-size:9pt;text-align:left">lh_G_cingulate-Isthmus: lh_S_calcarine, rh_G_cingulate-Isthmus, rh_S_parieto_occipital<br>lh_G_subcallosal: no neighbor<br>Left-Hippocampus: ... ( ۱۶۸ خط، هر گره یک خط )</div>
<div class="ok"><b>بیشترین atrophy (اندازه اثر Cohen's d بین Control و Impaired):</b> هیپوکامپ راست ۰٫۹۳، آمیگدال راست ۰٫۹۲، هیپوکامپ چپ ۰٫۸۶، پاراهیپوکامپ راست ۰٫۸۶، آمیگدال چپ ۰٫۸۴؛ دقیقاً همان نواحی که در آلزایمر زودتر آسیب می‌بینند.</div>
""","فاز اول","tight")

p6 = page(6,"","""
<h1>فاز ۲: چهار مؤلفه بازی</h1>
<div class="cards"><div class="card"><h3>۱. بازیکنان</h3>هر یک از ۱۶۸ گره گراف یک بازیکن است. همسایه‌های هر بازیکن همان یال‌های گراف فاز اول‌اند.</div>
<div class="card"><h3>۲. استراتژی‌ها</h3>سطح یکپارچگی/فعالیت ناحیه: <span class="l">Low=0</span>، <span class="l">Mid=1</span>، <span class="l">High=2</span>.</div></div>
<div class="cards"><div class="card"><h3>۳. پیامدها</h3>هر پروفایل <span class="l">s=(s1,…,sN)</span> یک پیامد است: پرداخت هر ناحیه، مقدار پتانسیل و سهم نواحی در هر سطح.</div>
<div class="card"><h3>۴. مطلوبیت</h3>ترکیب «هماهنگی با همسایه‌ها» و «هزینه متابولیک» (فرمول پایین).</div></div>
<h2>فرمول مطلوبیت</h2>
<div class="f">u_i(s) = λ · Σ_j w_ij · κ(s_i, s_j) + b·s_i − c_i·s_i²<br><span style="font-size:10.5pt">κ(a,b) = 1 − (a−b)² / 4</span></div>
<ul>
<li><span class="l">w_ij</span>: وزن علامت‌دار یال (همبستگی)؛ مثبت = پاداش هماهنگی، منفی = پاداش ناهماهنگی.</li>
<li><span class="l">κ</span>: شباهت دو سطح؛ ۱ اگر برابر، ۰٫۷۵ اگر یک پله فاصله، ۰ اگر دو پله.</li>
<li><span class="l">b·s_i</span>: سود ذاتی فعالیت؛ <span class="l">c_i·s_i²</span>: هزینه غیرخطی.</li>
<li>هزینه: <span class="l">c_i = c0 + α·max(d_i, 0)</span> که <span class="l">d_i</span> اندازه اثر atrophy ناحیه است؛ نواحی آسیب‌پذیر هزینه بیشتری دارند.</li>
<li>پارامترهای اصلی: <span class="l">λ=0.30</span>، <span class="l">b=1</span>، <span class="l">c0=0.15</span>، <span class="l">α=0.6</span>.</li></ul>
<div class="ok"><b>بازی پتانسیل:</b> چون κ و وزن‌ها متقارن‌اند، تابع <span class="l">Φ(s) = λΣ_{i&lt;j} w_ij κ + Σ_i (b s_i − c_i s_i²)</span> پتانسیل دقیق است. نتیجه: <b>تعادل نش خالص حتماً وجود دارد</b> و best-response همگرا می‌شود. خطای عددی تست اتحاد پتانسیل حدود <span class="l">5e-14</span> بود.</div>
<h2>روش یافتن تعادل</h2>
<ul><li>روی کل گراف: best-response ناهمزمان از ۳۰۰ شروع تصادفی و ۲۰ ترتیب به‌روزرسانی؛ هر تعادل با بررسی انحراف یک‌جانبه تأیید شد.</li>
<li>روی زیربازی کوچک: شمارش کامل همه پروفایل‌ها و support enumeration برای تعادل مختلط.</li></ul>
""","فاز دوم","tight")

p7 = page(7,"","""
<h1>نتایج روی کل گراف</h1>
<p>سناریو چهارگانه: گراف (Control/Impaired) × هزینه (یکنواخت/براساس atrophy). شروع از حالت سالم «همه High» و رسیدن به تعادل با best-response.</p>
<table><tr><th>گراف</th><th>هزینه</th><th>High</th><th>Mid</th><th>ذاتاً آسیب‌پذیر</th><th>نجات با همسایه</th><th>فروپاشیده</th></tr>
<tr><td>Control</td><td>یکنواخت</td><td>۱۰۰٪</td><td>۰</td><td>۰</td><td>۰</td><td>۰</td></tr>
<tr><td>Impaired</td><td>یکنواخت</td><td>۱۰۰٪</td><td>۰</td><td>۰</td><td>۰</td><td>۰</td></tr>
<tr class="hl"><td>Control</td><td>atrophy</td><td>۷۵٫۶٪</td><td>۲۴٫۴٪</td><td>۷۱</td><td>۳۰</td><td>۴۱</td></tr>
<tr class="hl"><td>Impaired</td><td>atrophy</td><td>۷۳٫۲٪</td><td>۲۶٫۸٪</td><td>۷۱</td><td>۲۶</td><td>۴۵</td></tr></table>
<img class="fig" src="resilience_curve.png" style="width:128mm">
<p style="font-size:9.8pt;text-align:center">پایداری حالت High در برابر قدرت جفت‌شدگی λ</p>
<div class="cards"><div class="card"><h3>نقطه چرخش جفت‌شدگی</h3>حداقل λ برای ماندن ۷۵٪ نواحی روی <span class="l">High</span>: <span class="l">Control ≈ 0.30</span> و <span class="l">Impaired ≈ 0.35</span>؛ یعنی گراف بیمار جفت‌شدگی بیشتری می‌خواهد.</div>
<div class="card"><h3>تفسیر بالینی</h3>نواحی با atrophy زیاد (هیپوکامپ، آمیگدال، پاراهیپوکامپ) تنها پایدار نمی‌مانند؛ بقایشان به همسایه‌ها وابسته است.</div></div>
<div class="note"><b>هشدار:</b> تفاوت Control و Impaired کوچک است و به λ و نرمال‌سازی وزن‌ها حساس است (منحنی‌ها یکدیگر را قطع می‌کنند). با وزن‌های خام، گروه Impaired به‌خاطر <span class="l">|r|</span> بزرگ‌تر در نمونه کوچک‌تر حتی «مقاوم‌تر» دیده می‌شود. پس این بخش یک <b>مدل‌سازی</b> است، نه مدرک بالینی.</div>
""","فاز دوم")

p8 = page(8,"","""
<h1>مثال متفاوت از مثال استاد</h1>
<p>یک زیربازی ۳ نفره با <b>همبستگی‌های واقعی</b> گروه Control: هیپوکامپ چپ (HL)، هیپوکامپ راست (HR) و پوتامن چپ (P). اسکریپت: <span class="l">code/toy_example.py</span>.</p>
<table><tr><th></th><th>مثال استاد</th><th>مثال ما</th></tr>
<tr><td>همبستگی</td><td>ساختگی (۰٫۹۹)</td><td>واقعی (۰٫۷۵ و ۰٫۳۱ و ۰٫۳۲)</td></tr>
<tr><td>بازیکنان</td><td>۲</td><td>۳</td></tr>
<tr><td>استراتژی</td><td>H / L</td><td>Low / Mid / High (۲۷ پروفایل)</td></tr>
<tr><td>مطلوبیت</td><td>r·I(s1=s2)</td><td>غیرخطی با هزینه atrophy</td></tr>
<tr><td>تعادل نش</td><td>۲ تعادل متقارن</td><td>۳ تعادل با پرداخت‌های متفاوت</td></tr></table>
<h2>ورودی‌ها</h2>
<ul><li>وزن‌ها: <span class="l">HL–HR = 0.752</span> ، <span class="l">HL–P = 0.306</span> ، <span class="l">HR–P = 0.318</span></li>
<li>اندازه اثر atrophy: <span class="l">0.864 , 0.930 , 0.397</span> ⇐ هزینه <span class="l">c = 0.669 , 0.708 , 0.388</span></li>
<li>پارامترها: <span class="l">b = 1</span> و <span class="l">λ = 6</span> (هر بازیکن فقط ۲ همسایه دارد؛ پس λ بزرگ‌تر انتخاب شد).</li>
<li>اگر هر ناحیه تنها بود، ترجیح هر سه Mid بود.</li></ul>
<div class="ok"><b>محاسبه دستی:</b> HL در (M,M,M): <span class="l">6·(0.752+0.306) + 1 − 0.669 ≈ 6.68</span>. انحراف به High: <span class="l">6·1.058·0.75 + 2 − 2.676 ≈ 4.09</span>؛ به Low: <span class="l">≈ 4.76</span>. هر دو بدتر ⇒ (M,M,M) تعادل نش است.</div>
<h2>نتیجه شمارش کامل ۲۷ پروفایل</h2>
<table><tr><th>تعادل نش</th><th>uHL</th><th>uHR</th><th>uP</th><th>پتانسیل</th></tr>
<tr><td>(Low, Low, Low)</td><td>۶٫۳۵</td><td>۶٫۴۲</td><td>۳٫۷۴</td><td>۸٫۲۶</td></tr>
<tr class="hl"><td>(Mid, Mid, Mid)</td><td>۶٫۶۸</td><td>۶٫۷۱</td><td>۴٫۳۵</td><td>۹٫۴۹</td></tr>
<tr><td>(High, High, High)</td><td>۵٫۶۸</td><td>۵٫۵۹</td><td>۴٫۱۹</td><td>۷٫۲۰</td></tr></table>
<h2>ماتریس پرداخت بازی دو نفره القاشده (HL × HR، پوتامن روی High)</h2>
<table dir="ltr"><tr><th>HL ↓ / HR →</th><th>Low</th><th>Mid</th><th>High</th></tr>
<tr><td><b>Low</b></td><td>(4.51 , 4.51)</td><td>(3.39 , 5.11)</td><td>(0 , 1.07)</td></tr>
<tr><td><b>Mid</b></td><td>(5.09 , 3.39)</td><td style="background:#a7f3d0;font-weight:700">(6.22 , 6.24)</td><td>(5.09 , 4.46)</td></tr>
<tr><td><b>High</b></td><td>(1.16 , 0)</td><td>(4.55 , 5.11)</td><td style="background:#a7f3d0;font-weight:700">(5.68 , 5.59)</td></tr></table>
<p style="font-size:9.6pt">خانه‌های سبز = تعادل نش خالص: <span class="l">(Mid, Mid)</span> و <span class="l">(High, High)</span>.</p>
""","مثال متفاوت","tight")

p9 = page(9,"","""
<h1>تفسیر مثال و بررسی صحت</h1>
<div class="cards"><div class="card"><h3>شبکه تعادل می‌سازد</h3>بدون شبکه (<span class="l">λ=0</span>) فقط یک تعادل (M,M,M) داریم؛ با شبکه سه تعادل خودتقویت‌شونده پیدا می‌شود.</div>
<div class="card"><h3>تعادل برتر</h3>(M,M,M) هم پتانسیل بیشینه دارد و هم برای هر سه بازیکن بهتر از دو تعادل دیگر است.</div>
<div class="card"><h3>تله هماهنگی</h3>(H,H,H) تعادل است ولی پرداخت کمتری دارد؛ چون اگر همه High باشند هیچ‌کس تنها پایین نمی‌آید.</div></div>
<ul><li>بازی دو نفره القاشده (HL × HR با پوتامن روی High): تعادل‌های خالص <b>(Mid,Mid)</b> و <b>(High,High)</b>.</li>
<li>حوضه جذب (۵۴۰ اجرای best-response): <b>MMM</b> در ۳۳۹ مورد، <b>LLL</b> در ۱۴۱ و <b>HHH</b> در ۶۰ مورد.</li></ul>
<h2>چگونه مطمئن شدیم درست است؟</h2>
<div class="steps">
<div class="step"><b>✓</b>تست برداری‌شده<br>انحراف یک‌جانبه</div>
<div class="step"><b>✓</b>حلقه ساده<br>مستقل از کد اصلی</div>
<div class="step"><b>✓</b>best-response از<br>همه ۲۷ شروع</div>
<div class="step"><b>✓</b>اتحاد پتانسیل<br>خطا ≈ ۵e-۱۴</div></div>
<h2>محدودیت‌ها و نکات صادقانه</h2>
<ul>
<li>همبستگی ساختاری (بین افراد) به معنی ارتباط عملکردی مستقیم مغز نیست؛ این شبکه «هم‌تغییری ساختاری» است.</li>
<li>سطوح Low/Mid/High یک انتزاع مدل‌سازی‌اند، نه سطح فعالیت اندازه‌گیری‌شده.</li>
<li>تفاوت Control/Impaired در گراف کامل کوچک و حساس به پارامتر و نرمال‌سازی است.</li>
<li>تنها ۲ یال منفی در گراف وجود دارد؛ بنابراین بخش «رقابت» عملاً کم‌اثر است.</li>
<li>تعداد گروه Impaired (۹۳ نفر) برای ۱۶۸ گره نسبتاً کم است؛ همبستگی‌ها نویزی‌اند.</li></ul>
<div class="ok"><b>پیشنهاد برای ویدیو:</b> ابتدا مثال ۳ نفره را برای شهود بگو، سپس به گراف کامل برو و در پایان محدودیت‌ها را صریح بیان کن؛ این کار هم نمره توضیح را بالا می‌برد هم صادقانه است.</div>
""","نتیجه‌گیری")

p10 = page(10,"","""
<h1>فایل‌ها، گیت و کارهای باقی‌مانده</h1>
<h2>ساختار مخزن</h2>
<div class="f" style="text-align:left;font-size:9.6pt;line-height:1.7">gtp-project/<br>├── PLAN.md · README.md · requirements.txt<br>├── code/ common.py · phase1.py · phase2.py · toy_example.py<br>├── outputs/ graph.png · graph_neighbors.txt · payoff_matrix.csv<br>│            game_output.json · equilibria_*.csv · resilience_curve.png<br>└── docs/ EXPLANATION.md</div>
<h2>اجرای پروژه</h2>
<div class="f" style="text-align:left;font-size:10pt">pip install -r requirements.txt<br>python code/phase1.py &amp;&amp; python code/phase2.py<br>python code/toy_example.py</div>
<h2>انتشار روی گیت‌هاب</h2>
<div class="f" style="text-align:left;font-size:10pt">git remote set-url origin https://github.com/ebad84/&lt;repo&gt;.git<br>git push -u origin main</div>
<h2>چک‌لیست تحویل</h2>
<table><tr><th>مورد</th><th>وضعیت</th></tr>
<tr><td>فاز ۱: کد، گراف، فایل همسایگی</td><td>✓ انجام شد</td></tr>
<tr><td>فاز ۲: بازی، ماتریس پرداخت، تعادل نش، JSON/CSV</td><td>✓ انجام شد</td></tr>
<tr><td>مثال متفاوت با داده واقعی</td><td>✓ انجام شد</td></tr>
<tr><td>اسکریپت ویدیو (زمان‌بندی‌شده)</td><td>در انتظار</td></tr>
<tr><td>ضبط <span class="l">video.mp4</span></td><td>توسط خودت</td></tr>
<tr><td>ساخت <span class="l">GTP_Lastname_StudentNumber.zip</span></td><td>نیازمند نام و شماره دانشجویی</td></tr>
<tr><td>push به گیت‌هاب</td><td>توسط خودت (دسترسی شبکه ندارم)</td></tr></table>
<div class="note"><b>نکته امنیتی:</b> توکن دسترسی گیت‌هاب (PAT) را در چت یا فایل‌ها قرار نده؛ فقط روی کامپیوتر خودت برای push استفاده کن.</div>
""","جمع‌بندی","tight")

html = f'<html lang="fa" dir="rtl"><head><meta charset="utf-8"><style>{CSS}</style></head><body>{cover}{p2}{p3}{p4}{p5}{p6}{p7}{p8}{p9}{p10}</body></html>'
open('report.html','w').write(html)
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(); pg.goto('file:///home/claude/pdf/report.html'); pg.wait_for_timeout(500)
    over = pg.evaluate("[...document.querySelectorAll('.page')].map((e,i)=>[i+1, e.scrollHeight>e.clientHeight+1, e.scrollHeight-e.clientHeight])")
    print(over)
    pg.pdf(path='GTP_Project_Report.pdf', format='A4', print_background=True, prefer_css_page_size=True)
    b.close()
