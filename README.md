# 🎮 هتشتغل ولا لأ؟ (CanItRun)

أداة سطح مكتب بواجهة ويب محلية داكنة باللهجة المصرية: بتفحص جهازك تلقائياً، وتقولك اللعبة هتشتغل ولا لأ، بالفريمات المتوقعة وأفضل الإعدادات.
أي لعبة مش متخزنة محلياً بتدوّر عليها في Steam ثم GOG (وRAWG لو ضفت مفتاح مجاني من الإعدادات)، ولو ملقتهاش تقدر تلصق متطلباتها من أي متجر (Epic/Xbox/Ubisoft…) وتتحلل وتتحفظ.

💬 سيرفر الديسكورد: https://discord.gg/G2mC7qGNpk

## المميزات
- فحص الجهاز: الموديل، المعالج، الرامات، كارت الشاشة، التخزين
- قايمة ألعاب جاهزة + بحث حر + بحث أونلاين تلقائي مع كاش (30 يوم)
- 4 حالات أساسية (🟢🟡🟠🔴) + تنبيهات تتجمع (🔵🟣🟤⚪🟡➕🟠➕)
- مكتشف الخنقة، زرار تجهيز الجهاز، كارت مشاركة PNG، رابط الديسكورد

## تشغيل من الكود
```bash
pip install -r requirements.txt
python main.py
python -m unittest discover -s tests   # اختبارات
```

## بناء ملف exe
على ويندوز: دوس دبل كليك على `build.bat` ← الناتج `dist\CanItRun.zip` (فولدر مضغوط + SHA256). فك الضغط وشغّل `CanItRun.exe` من جواه. بنبنيه كفولدر مش ملف واحد وبمعلومات إصدار، لأن ده بيقلل الإنذارات الكاذبة.

## الرفع على GitHub + موقع التحميل
```bash
git init
git add .
git commit -m "CanItRun v1.0.0"
git branch -M main
git remote add origin https://github.com/USERNAME/CanItRun.git
git push -u origin main

# إصدار: بيبني الـ exe تلقائياً ويرفعه في Releases
git tag v1.0.0
git push origin v1.0.0
```
1. على GitHub: **Settings ← Pages ← Source: Deploy from a branch ← main / docs**.
2. الموقع هيبقى على `https://USERNAME.github.io/CanItRun/` وزرار التحميل بيجيب آخر Release لوحده.
3. لو الموقع على دومين تاني، غيّر `YOUR_GITHUB_USERNAME` في `docs/index.html`.

## ملاحظات
- النتائج تقديرية (مقارنة قوة المكونات بالمتطلبات) مش قياس فعلي.
- الـ exe مش موقّع رقمياً، فويندوز ممكن يطلّع SmartScreen: More info ← Run anyway.
- لإضافة أيقونة: حط `assets/icon.ico` وهتتاخد في `build.bat`.
- الترخيص: MIT
