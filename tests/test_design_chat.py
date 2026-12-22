#!/usr/bin/env python3
# اختبارات محرك التصميم المخصص ومكونات المحادثة (0.5)
import io, json, os, sys, tempfile, zipfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.project import generate_app_icon, load_config, _project_assets
from sahl_lang.scaffolder import create_project

passed = failed = 0

def check(name, fn):
    global passed, failed
    try:
        fn(); passed += 1; print(f"  ✓ {name}")
    except Exception as e:
        failed += 1; print(f"  ✗ {name}: {e}")

def run(code):
    out = io.StringIO()
    Interpreter(out=out).run(code)
    return out.getvalue()

CHAT = '''
تطبيق "نور" {
    وضع_غامر()
    خط_مخصص("fonts/kufi.ttf")
    توكن_تصميم("gradient_a", "#0F766E")
    صفحة "المحادثة" {
        متغير شات = شاشة_محادثة("نور", "نور سريع")
        اقتراحات_محادثة(شات, ["سلام", "خطة مذاكرة"])
        عند_ارسال(شات, دالة(نص) {
            مؤشر_كتابة(شات, صح)
            اضف_رسالة(شات, "ذكاء", "رد على: " + نص)
        })
        عند_زر_محادثة(شات, "نموذج", دالة() {
            منتقي_خيارات("اختر", ["سريع|فوري|مجاني"], "سريع", دالة(اسم) {
                عين_نموذج(شات, اسم)
            })
        })
    }
    صفحة "الإعدادات" {
        مجموعة "المظهر" {
            عنوان "داخل مجموعة"
        }
        زجاجية { وصف "زجاج" }
        متدرجة { عنوان "تدرج" }
        متغير مجموعة1 = مجموعة_اعدادات("حول")
        صف_اعداد(مجموعة1, "عن التطبيق", "info", "1.0", دالة() { })
        صف_مفتاح(مجموعة1, "الاهتزاز", "vibration", صح, دالة(ق) { })
        صورة("images/hero.jpg", 160)
        ايقونة_ملف("icons/app-icon.png", 32)
        شكل("دائرة", 56, "#0F766E")
        شعار_متدرج("ن", 64)
        متغير شبكة1 = شبكة(2)
        متغير مطلق1 = مطلق(200)
    }
}
'''

check("محادثة وتصميم بيشتغلوا بالمفسر", lambda: (
    "مجموعة: المظهر" in run(CHAT) or (_ for _ in ()).throw(AssertionError(run(CHAT)))))

def _codegen():
    java, name, _ = transpile(CHAT)
    for needle in ("SahlChat.chatScreen", "SahlChat.onSend", "SahlDesign.optionPicker",
                   "SahlDesign.group", "SahlDesign.glass", "SahlDesign.gradientCard",
                   "SahlDesign.image", "SahlDesign.loadFont", "SahlUI.setToken",
                   "SahlUI.immersive"):
        assert needle in java, needle
check("المترجم بيولد مكونات التصميم والمحادثة", _codegen)

def _nested_lambda():
    java, _, _ = transpile(
        'متغير ف = دالة(أ) { رجع دالة(ب) { رجع أ + ب } }\nاطبع ف(1)(2)')
    assert "__args" in java
check("دوال مجهولة متداخلة من غير تعارض args", _nested_lambda)

def _scaffold_assets():
    with tempfile.TemporaryDirectory() as td:
        dest = create_project("myapp", "app", td)
        for rel in ("assets/images/README.md", "assets/icons/README.md",
                    "assets/fonts/README.md", "assets/lottie/README.md"):
            assert os.path.isfile(os.path.join(dest, rel)), rel
        cfg = load_config(dest)
        assert cfg.icon and cfg.assets == "assets"
check("قالب المشروع فيه مجلدات أصول وأيقونة", _scaffold_assets)

def _icon_and_assets():
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "assets", "fonts"))
        os.makedirs(os.path.join(td, "assets", "images"))
        open(os.path.join(td, "assets", "fonts", "k.ttf"), "wb").write(b"font")
        open(os.path.join(td, "assets", "images", "h.jpg"), "wb").write(b"img")
        cfg_path = os.path.join(td, "sahl.json")
        json.dump({"name": "نور", "package": "com.mostafa.noor",
                   "icon": {"letter": "ن", "gradient": ["#0F766E", "#F59E0B"]}},
                  open(cfg_path, "w", encoding="utf-8"), ensure_ascii=False)
        cfg = load_config(td)
        assets = _project_assets(td, cfg)
        assert {arc for _f, arc in assets} == {
            "assets/fonts/k.ttf", "assets/images/h.jpg"}, assets
        res = os.path.join(td, "res", "drawable")
        os.makedirs(res)
        ref = generate_app_icon(td, cfg, res)
        assert ref == "@mipmap/ic_launcher", ref
        assert os.path.isfile(os.path.join(
            td, "res", "mipmap-xxxhdpi", "ic_launcher.png"))
        assert os.path.isfile(os.path.join(
            td, "res", "mipmap-anydpi-v26", "ic_launcher.xml"))
check("توليد أيقونة تطبيق + جمع أصول المشروع", _icon_and_assets)

def _ai_chat_example():
    root = os.path.join(os.path.dirname(__file__), "..", "examples", "ai-chat")
    for rel in ("sahl.json", "src/main.sahl", "src/screens/chat.sahl",
                "src/screens/history.sahl", "src/screens/settings.sahl",
                "src/services/brain.sahl", "assets/fonts/plex.ttf",
                "assets/images/hero.jpg", "assets/icons/app-icon.png"):
        assert os.path.isfile(os.path.join(root, rel)), rel
    out = run(open(os.path.join(root, "tests", "test_brain.sahl"),
                   encoding="utf-8").read().replace(
                       'استورد "../src/services/brain.sahl"',
                       'استورد "' + os.path.join(
                           root, "src", "services", "brain.sahl") + '"'))
    assert "425" in out, out
check("مثال نور متعدد الملفات وعقله المحلي", _ai_chat_example)

def _calm_libs():
    out = run('استورد تصميم\nاستورد محادثة\nاطبع مسافة_تصميم(4)\n'
              'اطبع حجم_خط("عنوان")\nاطبع لون_هادي("خلفية", صح)\n'
              'اطبع عنوان_محادثة("خطة مذاكرة")\n'
              'اطبع كلمات_مفتاحية("عايز خطة مذاكرة للرياضيات")')
    for needle in ("16", "18", "#101010", "خطة مذاكرة", "للرياضيات"):
        assert needle in out, out
    java, _, _ = transpile('استورد تصميم\nمتغير س = مسافة_تصميم(4)\n'
                           'متغير ل = لون_هادي("نص")')
    assert "SahlRT.designSpace" in java and "SahlRT.calmColor" in java
check("مكتبات تصميم ومحادثة هادئة 0.6", _calm_libs)

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
