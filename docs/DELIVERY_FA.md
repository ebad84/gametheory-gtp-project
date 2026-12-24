# راهنمای تحویل نهایی

- **دانشجو:** محمدرضا عباداله — `40323115132`
- **درس:** نظریه بازی‌ها و تحلیل گراف
- **عنوان:** شبکه‌های مغزی و تعادل نش: از داده‌های MRI مطالعه OASIS تا گراف همبستگی و بازی شکار گوزن
- **مخزن گیت‌هاب:** <https://github.com/ebad84/gametheory-gtp-project>
- **نام فایل تحویلی:** `GTP_Ebadollah_40323115132.zip`

---

## ۱. ساختار دقیق فایل تحویلی

طبق صورت پروژه، ZIP تحویلی فقط این سه مورد را دارد و یک پوشه ریشه هم‌نام فایل ZIP دارد:

```
GTP_Ebadollah_40323115132/
├── code/
│   ├── common.py        # پارسر فایل‌های FreeSurfer و توابع مشترک
│   ├── phase1.py        # فاز ۱: ساخت گراف Control و Impaired
│   └── phase2.py        # فاز ۲: بازی شکار گوزن، ماتریس پرداخت، تعادل نش، آزمون جایگشت
├── outputs/
│   ├── graph.png                       # خروجی اصلی فاز ۱ (گراف Control)
│   ├── graph_neighbors.txt             # خروجی اصلی فاز ۱ (لیست همسایگی، ۱۶۸ خط)
│   ├── payoff_matrix.csv               # خروجی اصلی فاز ۲ (ماتریس ۲×۲ زوج هیپوکامپ)
│   ├── game_output.json                # خروجی اصلی فاز ۲ (تعریف بازی، تعادل‌ها، آزمون جایگشت)
│   ├── graph_impaired.png              # گراف گروه Impaired
│   ├── graph_neighbors_impaired.txt    # لیست همسایگی گروه Impaired
│   ├── graph_edges.csv                 # یال‌های هر دو گراف با r و q
│   ├── graph_stats.json                # آمار کامل گراف‌ها و آتروفی
│   ├── node_atrophy.csv                # اندازه اثر آتروفی هر ناحیه
│   ├── payoff_matrix_limbic4.csv       # جدول ۱۶ پروفایل زیربازی ۴ نفره لیمبیک
│   ├── equilibria_summary.csv          # خلاصه تعادل‌های شبکه
│   ├── node_coalition.csv              # عضویت هر ناحیه در بزرگ‌ترین ائتلاف Stag
│   ├── coalition_sweep.csv             # جاروب η (سود امن) و آستانه باور p*
│   └── stag_hunt_summary.png           # نمودار خلاصه نتایج فاز ۲
└── video.mp4                           # ویدیوی توضیح کامل (ضبط توسط دانشجو، حداکثر ۳۰ دقیقه)
```

### چه چیزهایی عمداً داخل ZIP تحویلی نیست؟
- `data/` — داده خام OASIS (حجم زیاد؛ در مخزن هم gitignore است). برای اجرای دوباره، `OASIS4students.zip` را در `data/` باز کنید.
- `.git/` و `docs/` و `PLAN.md` و `README.md` و گزارش PDF — جزء موارد خواسته‌شده نیستند و در مخزن گیت‌هاب می‌مانند.
- خروجی‌های `baseline_*` و مثال‌های جانبی (`examples5`, `hardware_examples`, `toy_example`) — در مخزن هستند ولی برای تمیز ماندن ZIP تحویلی حذف شده‌اند.
- `feature_table.csv` — طبق صورت پروژه «صرفاً مقدمه ساخت گراف» است و نیاز به تحویل ندارد.

---

## ۲. چک‌لیست نمره‌دهی

| بخش | نمره | مدرک در تحویل |
|---|---|---|
| فاز ۱: انتخاب داده، گره/یال، استدلال و خلاقیت | ۱.۵ | `code/phase1.py`، `README.md`، ویدیو (توضیح ۱۶۸ گره، residualسازی، FDR، دو گراف) |
| فاز ۱: صحت پیاده‌سازی، رسم گراف، فایل همسایگی | ۰.۷۵ | `outputs/graph.png`، `outputs/graph_neighbors.txt`، `graph_stats.json` |
| فاز ۲: تعریف کامل ۴ مؤلفه بازی | ۱.۵ | `code/phase2.py`، بخش `game_definition` در `game_output.json`، ویدیو |
| فاز ۲: ماتریس پرداخت و تعادل نش | ۱.۰ | `outputs/payoff_matrix.csv`، `payoff_matrix_limbic4.csv`، `equilibria_summary.csv` |
| فاز ۲: کد و خروجی ساختاریافته | ۰.۷۵ | `code/phase2.py`، `game_output.json`، فایل‌های CSV |
| ویدیو (کمتر از ۳۰ دقیقه) | ۱.۵ | `video.mp4` (اسکریپت: `docs/video_script.md`) |

---

## ۳. مراحل ساخت و تحویل

1. **ضبط ویدیو:** `video.mp4` را با راهنمای `docs/video_script.md` ضبط کنید و در ریشه پروژه بگذارید.
2. **ساخت ZIP:** در ریشه پروژه این دستور را بزنید:
   ```bash
   python scripts/build_submission.py
   ```
   اسکریپت اول همه فایل‌های لازم را بررسی می‌کند (وجود، حجم، ۱۶۸ خط بودن `graph_neighbors.txt`، ۸ ردیف بودن `payoff_matrix.csv`، کلیدهای `game_output.json`)، بعد ZIP را با SHA256 می‌سازد.
3. **پیش‌بررسی بدون ویدیو (اختیاری):**
   ```bash
   python scripts/build_submission.py --check-only
   python scripts/build_submission.py --allow-missing-video --output preview.zip
   ```
4. **push به گیت‌هاب:** مخزن محلی از قبل با remote زیر تنظیم شده است:
   ```bash
   git push -u origin main
   ```
   اگر از قبل ریپو `gametheory-gtp-project` را در حساب `ebad84` ساخته‌اید، همین کافی است. توکن (PAT) را در چت یا فایل‌ها قرار ندهید.
5. **بارگذاری ZIP:** فایل `GTP_Ebadollah_40323115132.zip` را در سامانه تحویل آپلود کنید.

---

## ۴. نکات قبل از تحویل

- نام فایل نهایی باید دقیقاً `GTP_Ebadollah_40323115132.zip` باشد.
- ویدیو حداکثر ۳۰ دقیقه، با صدای واضح و بدون نیاز به نمایش چهره؛ باید منطق کار و کد را توضیح دهد، نه فقط خروجی را نشان دهد.
- ویدیو را در ریشه پروژه با نام دقیق `video.mp4` بگذارید تا اسکریپت آن را داخل ZIP ببرد.
- اگر خواستید ویدیو در گیت‌هاب هم نرود، `video.mp4` در `.gitignore` هست؛ فایل روی دیسک شما محفوظ است و اسکریپت ساخت ZIP آن را پیدا می‌کند.
- `data/` را هرگز داخل گیت یا ZIP تحویلی قرار ندهید.
