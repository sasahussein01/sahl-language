"""إنشاء مشاريع سهل جديدة (sahlc new) ومعرض مكونات (sahlc gallery).

لو فيه مجلد templates/<template>/ جنب المترجم بيتنسخ مع استبدال
{{name}} و{{package}}، وأي ملف ناقص من الهيكل الأساسي بيتكمل من هنا.
"""
import json
import os
import re
import shutil

from .errors import SahlError
from .project import REPO_ROOT, WORKFLOW_YML, slugify

TEMPLATES = ("app", "expenses", "todo", "calculator", "browser", "chat", "media")

_VARIANTS = {
    "app": {
        "title": "تطبيقي", "theme": "sage", "permissions": ["اهتزاز"],
        "home": '''    بطاقة {
        عنوان "أهلا بيك"
        وصف "ده مشروع سهل متعدد الملفات: شاشات ومكونات وخدمات ونماذج."
        زر "ابدأ" ايقونة "play_arrow" {
            تنبيه "يلا بينا"
            اهتز(30)
        }
    }''',
    },
    "expenses": {
        "title": "مصروفاتي", "theme": "sage", "permissions": ["اهتزاز", "اشعارات"],
        "home": '''    متغير الاجمالي = رقم(اقرا_قيمة("الاجمالي", "0"))
    بطاقة {
        عنوان "مصروفاتي"
        متغير عرض_الاجمالي = نص_عرض(نص(الاجمالي) + " جنيه")
        متغير حقل_المبلغ = حقل_ادخال("المبلغ بالجنيه")
        صف {
            شريحة "أكل" ايقونة "favorite" { تنبيه "فئة: أكل" }
            شريحة "مواصلات" ايقونة "directions_car" { تنبيه "فئة: مواصلات" }
        }
        زر "ضيف مصروف" ايقونة "add" {
            الاجمالي += رقم(قيمة_الحقل(حقل_المبلغ))
            احفظ_قيمة("الاجمالي", نص(الاجمالي))
            حدث(عرض_الاجمالي, نص(الاجمالي) + " جنيه")
            اهتز(40)
        }
    }''',
    },
    "todo": {
        "title": "مهامي", "theme": "ocean", "permissions": ["اهتزاز"],
        "home": '''    متغير مهام = ["أتعلم سهل", "أبني أول تطبيق"]
    بطاقة {
        عنوان "مهامي"
        بحث "دور على مهمة"
        قائمة {
            عنصر_قائمة "أتعلم سهل" ايقونة "school" { تنبيه "مهمة: أتعلم سهل" }
            عنصر_قائمة "أبني أول تطبيق" ايقونة "apps" { تنبيه "مهمة: أبني أول تطبيق" }
        }
        زر "مهمة جديدة" ايقونة "add" {
            ضيف(مهام, "مهمة جديدة")
            تنبيه "اتضافت مهمة، العدد: " + نص(طول(مهام))
        }
    }''',
    },
    "calculator": {
        "title": "حاسبة", "theme": "sand", "permissions": [],
        "home": '''    متغير النتيجة = 0
    بطاقة {
        عنوان "حاسبة سهل"
        متغير عرض_النتيجة = نص_عرض("0")
        صف {
            زر "7" { النتيجة = النتيجة * 10 + 7 حدث(عرض_النتيجة, نص(النتيجة)) }
            زر "8" { النتيجة = النتيجة * 10 + 8 حدث(عرض_النتيجة, نص(النتيجة)) }
            زر "9" { النتيجة = النتيجة * 10 + 9 حدث(عرض_النتيجة, نص(النتيجة)) }
        }
        صف {
            زر "امسح" ايقونة "delete" { النتيجة = 0 حدث(عرض_النتيجة, "0") }
            زر "النتيجة" ايقونة "check" { تنبيه "النتيجة: " + نص(النتيجة) }
        }
    }''',
    },
    "browser": {
        "title": "متصفحي", "theme": "calm-light", "permissions": ["انترنت"],
        "home": '''    متغير المتصفح = متصفح("https://duckduckgo.com")
    صف {
        زر "مفضلة" ايقونة "favorite" {
            ضيف_مفضلة(المتصفح, عنوان_الصفحة(المتصفح), رابط_الحالي(المتصفح))
            تنبيه "اتضافت للمفضلة"
        }
        زر "تبويب" ايقونة "add" { تبويب_جديد(المتصفح, "https://example.com") }
        زر "سجل" ايقونة "history" { تنبيه نص(طول(سجل_المتصفح(المتصفح))) + " صفحة في السجل" }
    }
    صف {
        زر "متخفي" ايقونة "security" { تبويب_متخفي(المتصفح, "https://duckduckgo.com") }
        زر "بحث في الصفحة" ايقونة "search" { ابحث_في_الصفحة(المتصفح, "") }
        زر "تنزيلات" ايقونة "download" { افتح_التنزيلات(المتصفح) }
    }''',
    },
    "chat": {
        "title": "محادثة", "theme": "calm-light", "permissions": ["اهتزاز"],
        "home": '''    متغير الشات = شاشة_محادثة("مساعد", "سريع")
    اقتراحات_محادثة(الشات, ["أهلا", "اعملي خطة"])
    عند_ارسال(الشات, دالة(رسالة) {
        اضف_رسالة(الشات, "مساعد", "وصلتني رسالتك: " + رسالة)
    })''',
    },
    "media": {
        "title": "وسائط", "theme": "calm-light", "permissions": ["انترنت"],
        "home": '''    بطاقة {
        عنوان "وسائط ورسوم"
        متغير رسم = رسم_بياني("أعمدة", [10, 25, 15, 40])
        صف {
            زر "كاميرا" ايقونة "photo" { افتح_كاميرا() }
            زر "ملف" ايقونة "folder" { اختر_ملف("*/*") }
            زر "خريطة" ايقونة "place" { افتح_خرائط(30.0444, 31.2357, "القاهرة") }
        }
    }''',
    },
}


AGENTS_MD = """# دليل الوكلاء — مشروع سهل

أي وكيل ذكاء اصطناعي يشتغل على المشروع ده يتبع القواعد دي حرفياً:

## قواعد إلزامية
1. المشروع كله بلغة سهل بس. ممنوع كتابة Java أو Kotlin أو أي لغة تانية
   في كود التطبيق. المترجم بيولد Java في `build/` لوحده — متلمسوش.
2. المشروع شجرة ملفات ومجلدات كاملة، مش ملف واحد أبداً:
   `src/main.sahl` نقطة الدخول الوحيدة (كتلة تطبيق)، والشاشات في
   `src/screens/`، والمكونات في `src/components/`، والمنطق في
   `src/services/`، والبيانات في `src/models/`، والسمة في `src/themes/`.
   الملفات المستوردة مفيهاش كتلة تطبيق.
3. متطلبش موافقة على تشغيل المترجم أو بناء APK — دي أوامر عادية آمنة
   في المشروع. شغلها على طول وبلغ بالنتيجة.
4. قبل التسليم شغل أمر واحد: `python3 sahlc.py all . -o app.apk`
   (doctor + check + build). لو فشل، صلح الخطأ وكرر، متسلمش مكسور.
5. الأصول في `assets/{images,icons,fonts,lottie}` وأيقونة التطبيق
   `assets/icons/app-icon.png` أو إعداد `icon` في `sahl.json`.
6. التصميم هادي احترافي: سمة calm-light/calm-dark، أيقونات Material
   رسمية، ممنوع إيموجي في الواجهة.

## أوامر
- مشروع جديد: `python3 sahlc.py new <name> --template app|browser|chat|media|expenses|todo|calculator`
- فحص الشجرة: `python3 sahlc.py doctor .`
- فحص دلالي: `python3 sahlc.py check .`
- تشغيل بالمفسر: `python3 sahlc.py run .`
- بناء APK: `python3 sahlc.py build . -o app.apk`
- الكل بأمر واحد: `python3 sahlc.py all . -o app.apk`

## مكونات جاهزة (متخترعش بدائل)
- متصفح كامل: `متغير م = متصفح("https://example.com")` ثم
  `افتح_في_المتصفح/رجوع_متصفح/تبويب_جديد/سجل_المتصفح/ضيف_مفضلة/نزل_رابط/اضافة_متصفح`
- محادثة: `شاشة_محادثة` + `عند_ارسال` + `اضف_رسالة`
- محرر/ترمينال: `محرر_كود` + `ترمينال` + `نفذ_امر`
- ميديا: `فيديو` + `شغل_صوت` + `خريطة` + `رسم_بياني` + `افتح_كاميرا` + `اختر_ملف`
- صفحات/تنقل/حوارات/شيتات/قوائم/بحث/إعدادات مجمعة — كلها في اللغة.
التوثيق الكامل: `docs/` في ريبو سهل و`SPEC.md`.
"""


def _files(name, package, template):
    v = _VARIANTS[template]
    title = name
    config = {
        "name": title, "package": package, "entry": "src/main.sahl",
        "version": "1.0.0", "permissions": v["permissions"], "theme": v["theme"],
        "hot_reload": {"enabled": True, "watch": ["src"], "debounce_ms": 300},
        "integrations": [],
        "assets": "assets",
        "icon": {"letter": title[:1], "gradient": ["#0F766E", "#F59E0B"]},
    }
    return {
        "sahl.json": json.dumps(config, ensure_ascii=False, indent=2) + "\n",
        "README.md": f"""# {title}

تطبيق أندرويد مكتوب بلغة سهل (قالب: {template}).

## تشغيل وبناء
- تشغيل بالمفسر: `python3 sahlc.py run .`
- فحص دلالي: `python3 sahlc.py check .`
- معاينة حية (بيانات): `python3 sahlc.py preview .`
- بناء APK: `python3 sahlc.py build . -o app.apk`
- هيكل المشروع: `python3 sahlc.py tree .`

الإعدادات في `sahl.json` (الاسم، الحزمة، السمة، الصلاحيات، hot_reload).
نقطة الدخول `src/main.sahl` وبتستورد الشاشات والمكونات من `src/`.
""",
        ".gitignore": "build/\ndist/\n*.apk\n__pycache__/\n",
        "AGENTS.md": AGENTS_MD,
        "build/README.md": "# مجلد البناء\n\nالمترجم بيولد هنا Java وAPK وتقارير. متعدلش فيه يدوياً.\n",
        "design/tokens.json": json.dumps(
            {"theme": v["theme"], "radius": 20, "spacing": 16},
            ensure_ascii=False, indent=2) + "\n",
        "src/main.sahl": f'''# {title} — نقطة الدخول (الملف الوحيد اللي فيه كتلة تطبيق)
استورد "themes/theme.sahl"
استورد "services/storage.sahl"
استورد "models/item.sahl"
استورد "components/header.sahl"
استورد "screens/home.sahl"
استورد "screens/settings.sahl"

تطبيق "{title}" {{
    صفحة "الرئيسية" ايقونة "home" {{
        ترويسة()
        شاشة_الرئيسية()
    }}
    صفحة "الإعدادات" ايقونة "settings" {{
        شاشة_الإعدادات()
    }}
    شريط_تنقل {{
        عنصر_تنقل "الرئيسية" ايقونة "home"
        عنصر_تنقل "الإعدادات" ايقونة "settings"
    }}
}}
''',
        "src/screens/home.sahl": f'''# شاشة الرئيسية — دالة مكون بتتنادى من main.sahl
دالة شاشة_الرئيسية() {{
{v["home"]}
}}
''',
        "src/screens/settings.sahl": '''# شاشة الإعدادات
دالة شاشة_الإعدادات() {
    بطاقة {
        عنوان "الإعدادات"
        متغير مفتاح_التنبيهات = مفتاح("التنبيهات")
        فاصل
        عنصر_قائمة "عن التطبيق" ايقونة "info" {
            حوار "عن التطبيق" "اتعمل بلغة سهل — عربي مصري بيبني أندرويد حقيقي." {
                زر "تمام" { }
            }
        }
        زر "ارجع للرئيسية" ايقونة "home" { تنقل "الرئيسية" }
    }
}
''',
        "src/components/header.sahl": f'''# مكون ترويسة قابل لإعادة الاستخدام
دالة ترويسة() {{
    حرك "ظهور" {{
        بروفايل "{title}" "تطبيق سهل"
        شارة "جديد"
    }}
}}
''',
        "src/components/empty_state.sahl": '''# مكون حالة فارغة
دالة حالة_فارغة(رسالة) {
    بطاقة {
        عنوان "مفيش حاجة هنا لسه"
        وصف رسالة
    }
}
''',
        "src/services/storage.sahl": '''# خدمة حفظ على الهاتف (مفاتيح موحدة للمشروع كله)
دالة احفظ_قيمة(مفتاح، قيمة) {
    احفظ("app_" + مفتاح، قيمة)
}

دالة اقرا_قيمة(مفتاح، افتراضي) {
    رجع اقرا("app_" + مفتاح, افتراضي)
}
''',
        "src/models/item.sahl": '''# نموذج بيانات أساسي
صنف عنصر {
    متغير الاسم = ""
    متغير القيمة = 0
    دالة انشئ(اسم، قيمة) {
        نفسه.الاسم = اسم
        نفسه.القيمة = قيمة
    }
    دالة ملخص() {
        رجع نفسه.الاسم + ": " + نص(نفسه.القيمة)
    }
}
''',
        "src/themes/theme.sahl": f'''# سمة المشروع: ألوان هادية احترافية (من غير نيون)
سمة "{v["theme"]}"
متغير لون_اساسي = "#2F6B45"
متغير لون_خلفية = "#F5F8F4"
متغير لون_نص = "#181D18"
''',
        "assets/README.md": "# الأصول\n\n- `images/` صور التطبيق: `صورة(\"images/hero.png\", 180)`\n- `icons/` أيقونات PNG وأيقونة التطبيق `app-icon.png`\n- `fonts/` خطوط TTF/OTF: `خط_مخصص(\"fonts/kufi.ttf\")`\n- `lottie/` ملفات حركة JSON\nكلها بتدخل الـAPK تلقائياً وقت البناء. أيقونة التطبيق من `icon` في sahl.json (صورة أو حرف+تدرج).\n",
        "assets/images/README.md": "# صور\nحط PNG/JPG هنا واستخدمها بـ `صورة(\"images/hero.png\", 180)`.\n",
        "assets/icons/README.md": "# أيقونات\nحط PNG هنا، و`app-icon.png` هي أيقونة التطبيق. `ايقونة_ملف(\"icons/star.png\", 28)`.\n",
        "assets/fonts/README.md": "# خطوط\nحط TTF/OTF هنا وحمّلها بـ `خط_مخصص(\"fonts/kufi.ttf\")`.\n",
        "assets/lottie/README.md": "# Lottie\nملفات JSON للحركة.\n",
        "assets/icon.svg": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 108 108">'
                           '<rect width="108" height="108" rx="24" fill="#2F6B45"/>'
                           '<circle cx="54" cy="54" r="30" fill="#D5ECDC"/></svg>\n',
        "tests/README.md": "# الاختبارات\n\nشغل اختبار الدخان: `python3 sahlc.py run tests/smoke.sahl`\n",
        "tests/smoke.sahl": '''# اختبار دخان: النموذج والخدمة بيشتغلوا
استورد "../src/models/item.sahl"
متغير تجربة = عنصر("مصروف", 50)
اطبع تجربة.ملخص()
''',
        "docs/README.md": f"# توثيق {title}\n\n- `architecture.md`: هيكل المشروع وطبقاته.\n",
        "docs/architecture.md": """# المعمارية

- `src/main.sahl`: نقطة الدخول الوحيدة (كتلة تطبيق + صفحات + شريط تنقل).
- `src/screens/`: دوال مكونات الشاشات.
- `src/components/`: مكونات واجهة قابلة لإعادة الاستخدام.
- `src/services/`: منطق وحفظ بيانات.
- `src/models/`: أصناف البيانات.
- `src/themes/`: السمة والألوان.
الملفات المستوردة مفيهاش كتلة تطبيق؛ بتتعرف دوال/أصناف/متغيرات بس.
""",
        "config/README.md": "# الإعدادات\n\nالإعداد الأساسي في `sahl.json` في جذر المشروع. "
                            "`app.example.json` مثال لبيئات مختلفة.\n",
        "config/app.example.json": json.dumps(
            {"name": title, "theme": v["theme"], "hot_reload": True},
            ensure_ascii=False, indent=2) + "\n",
        ".github/workflows/build.yml": WORKFLOW_YML.replace("{target}", "."),
    }


def create_project(name, template="app", parent="."):
    """ينشئ مشروع سهل متعدد المجلدات ويرجع مساره."""
    if template not in TEMPLATES:
        raise SahlError(f"قالب مش معروف: «{template}» — المتاح: {', '.join(TEMPLATES)}")
    if not name or "/" in name or "\\" in name:
        raise SahlError("اسم المشروع لازم يكون اسم مجلد واحد")
    dest = os.path.join(parent, name)
    if os.path.exists(dest) and os.listdir(dest):
        raise SahlError(f"المجلد موجود ومش فاضي: {dest}")
    slug = slugify(name, fallback="")
    package = f"com.mostafa.{slug.replace('-', '')}" if slug else "com.mostafa.sahlapp"
    files = _files(name, package, template)
    template_dir = os.path.join(REPO_ROOT, "templates", template)
    if os.path.isdir(template_dir):
        for dirpath, _dirs, filenames in os.walk(template_dir):
            for fn in filenames:
                full = os.path.join(dirpath, fn)
                rel = os.path.relpath(full, template_dir)
                if rel == os.path.join("tests", "test_main.sahl"):
                    continue  # اختبار القالب الداخلي؛ المشروع الجديد له smoke.sahl
                try:
                    text = open(full, encoding="utf-8").read()
                except UnicodeDecodeError:
                    target = os.path.join(dest, rel)
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    shutil.copy(full, target)
                    continue
                # الهيكل الأساسي متعدد الصفحات من هنا يكسب؛ القالب يضيف
                # ملفاته الإضافية بس (design/ وassets/ وdocs/ أغنى).
                if rel not in files:
                    files[rel] = (text.replace("{{name}}", name)
                                  .replace("{{package}}", package)
                                  .replace("{{template}}", template))
    for rel, content in files.items():
        target = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            f.write(content)
    return os.path.abspath(dest)


def gallery_source():
    """مصدر سهل يعرض كل المكونات (sahlc gallery)."""
    return '''# معرض مكونات سهل — كل عناصر الواجهة والتنقل والحوارات
سمة "sage"

تطبيق "معرض المكونات" {
    درج {
        بروفايل "مصطفى" "مطور سهل"
        عنصر_قائمة "الرئيسية" ايقونة "home" { تنقل "الرئيسية" }
        عنصر_قائمة "المكونات" ايقونة "apps" { تنقل "المكونات" }
    }
    صفحة "الرئيسية" ايقونة "home" {
        حرك "ظهور" {
            بطاقة {
                بروفايل "أهلا بيك" "معرض مكونات سهل الهادي"
                شارة "جديد"
                بحث "دور على مكون"
                صف {
                    شريحة "الكل" ايقونة "apps" { تنبيه "الكل" }
                    شريحة "المفضلة" ايقونة "favorite" { تنبيه "المفضلة" }
                }
                فاصل
                قائمة {
                    عنصر_قائمة "عنصر قائمة" ايقونة "list" { تنبيه "اتضغط عنصر" }
                    عنصر_قائمة "عنصر تاني" ايقونة "star" { تنقل "المكونات" }
                }
                زر "شوف المكونات" ايقونة "arrow_forward" { تنقل "المكونات" }
            }
        }
    }
    صفحة "المكونات" ايقونة "apps" {
        تبويبات {
            عنصر_تنقل "الرئيسية" ايقونة "home"
            عنصر_تنقل "المكونات" ايقونة "apps"
        }
        بطاقة {
            عنوان "حوارات وتنبيهات"
            زر "حوار" ايقونة "info" {
                حوار "عنوان الحوار" "نص الحوار بأسلوب Material هادي." {
                    زر "تمام" { تنبيه "تمام" }
                    زر "إلغاء" { }
                }
            }
            زر "تأكيد" ايقونة "check" {
                تأكيد "متأكد؟" "الإجراء ده مش هيتلغي." {
                    زر "أيوه" { تنبيه "اتأكد" }
                    زر "لا" { }
                }
            }
            زر "تنبيه" ايقونة "notifications" { تنبيه "ده تنبيه سريع" }
            شيت "خيارات إضافية" {
                عنصر_قائمة "مشاركة" ايقونة "share" { شارك("معرض سهل") }
                عنصر_قائمة "حذف" ايقونة "delete" { تنبيه "اتحذف" }
            }
            متغير مفتاح_تجربة = مفتاح("مفتاح إعدادات")
            متغير شريط = شريط_تقدم(70)
            مجموعة "تصميم مخصص" {
                وصف "مجموعة إعدادات مجمعة"
            }
            زجاجية { وصف "بطاقة زجاجية" }
            متدرجة { عنوان "بطاقة متدرجة" }
            شكل("تدرج", 56, "#0F766E")
            شعار_متدرج("س", 64)
            زر "منتقي خيارات" ايقونة "tune" {
                منتقي_خيارات("اختر", ["سريع|فوري|مجاني"], "سريع", دالة(اسم) {
                    تنبيه اسم
                })
            }
            زر "ارجع" ايقونة "arrow_back" { ارجع }
        }
    }
    شريط_تنقل {
        عنصر_تنقل "الرئيسية" ايقونة "home"
        عنصر_تنقل "المكونات" ايقونة "apps"
    }
}
'''
