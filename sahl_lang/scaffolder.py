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

TEMPLATES = ("app", "expenses", "todo", "calculator")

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
}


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
