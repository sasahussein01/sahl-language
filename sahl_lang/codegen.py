"""مولد كود Java/Android من AST سهل (يستخدم com.sahl.runtime)."""
import hashlib
import json
import re

from .errors import SahlError, did_you_mean, suggest_name
from .lexer import tokenize
from .parser import Parser
from .ast_utils import (COLLECTION_BUILTINS, COLLECTION_METHODS,
                        body_is_generator, child_blocks,
                        is_const_decl, split_type, stmt_exprs, stmt_extras,
                        stmt_line, union_parts, walk_exprs, walk_stmts)
from .semantic import _ConstFrame
from .semantic import check as semantic_check
from .wave11_lang import WAVE11_ARITY, WAVE11_CONTAINER
from .wave11_android import WAVE11_ANDROID_ARITY
from .wave12_lang import WAVE12_ARITY
from .wave12_android import WAVE12_ANDROID_ARITY
from .wave13_design import WAVE13_ARITY, WAVE13_CONTAINER
from .wave15_ui import WAVE15_ARITY, WAVE15_CONTAINER
from .wave16_data import WAVE16_ARITY
from .wave18_android import WAVE18_ARITY
from .wave20_libs import WAVE20_ARITY
from .wave21_media import WAVE21_ARITY, WAVE21_CONTAINER
from .wave22_security import WAVE22_ARITY
from .wave23_ai_web import WAVE23_ARITY
from .wave26_adaptive import WAVE26_ARITY
from .wave27_arch import WAVE27_ARITY
from .wave37_design import WAVE37_ARITY, WAVE37_CONTAINER
from .wave38_android import WAVE38_ARITY, WAVE38_CONTAINER
from .wave39_android import WAVE39_ARITY, WAVE39_CONTAINER
from .wave40_android import WAVE40_ARITY, WAVE40_CONTAINER
from .wave41_android import WAVE41_ARITY, WAVE41_CONTAINER
from .wave42_android import WAVE42_ARITY, WAVE42_CONTAINER
from .wave43_android import WAVE43_ARITY, WAVE43_CONTAINER
from .wave_s import WAVE_S_ARITY, WAVE_S_CONTAINER
from .wave_e import WAVE_E_ARITY, WAVE_E_CONTAINER
from .wave_g import WAVE_G_ARITY, WAVE_G_CONTAINER
from .wave_j import WAVE_J_ARITY, WAVE_J_CONTAINER
from .wave_p import WAVE_P_ARITY, WAVE_P_CONTAINER
from .wave_v import WAVE_V_ARITY, WAVE_V_CONTAINER
from .wave_y import WAVE_Y_ARITY, WAVE_Y_CONTAINER
from .wave_ab_android import WAVE_AB_ARITY, WAVE_AB_CONTAINER
from .wave_ae_android import WAVE_AE_ARITY, WAVE_AE_CONTAINER
from .wave_ah_android import WAVE_AH_ARITY, WAVE_AH_CONTAINER
from .wave_ak_android import WAVE_AK_ARITY, WAVE_AK_CONTAINER
from .wave_an_android import WAVE_AN_ARITY, WAVE_AN_CONTAINER
from .wave_aq_android import WAVE_AQ_ARITY, WAVE_AQ_CONTAINER
from .wave_at_android import WAVE_AT_ARITY, WAVE_AT_CONTAINER
from .wave_aw_android import WAVE_AW_ARITY, WAVE_AW_CONTAINER
from .wave_az_android import WAVE_AZ_ARITY, WAVE_AZ_CONTAINER
from .wave_bc_android import WAVE_BC_ARITY, WAVE_BC_CONTAINER
from .wave_bf_android import WAVE_BF_ARITY, WAVE_BF_CONTAINER
from .wave_bk_android import WAVE_BK_ARITY, WAVE_BK_CONTAINER
from .wave_bn_android import WAVE_BN_ARITY, WAVE_BN_CONTAINER
from .wave_bs_android import WAVE_BS_ARITY, WAVE_BS_CONTAINER
from .wave_bx_android import WAVE_BX_ARITY, WAVE_BX_CONTAINER
from .wave_cf_android import WAVE_CF_ARITY, WAVE_CF_CONTAINER
from .wave_cp_android import WAVE_CP_ARITY, WAVE_CP_CONTAINER
from .wave_ct_android import WAVE_CT_ARITY, WAVE_CT_CONTAINER
from .wave_cz_android import WAVE_CZ_ARITY, WAVE_CZ_CONTAINER
from .wave_df_android import WAVE_DF_ARITY, WAVE_DF_CONTAINER
from .wave_dj_android import WAVE_DJ_ARITY, WAVE_DJ_CONTAINER
from .wave_do_android import WAVE_DO_ARITY, WAVE_DO_CONTAINER
from .wave_dt_android import WAVE_DT_ARITY, WAVE_DT_CONTAINER
from .wave_dy_android import WAVE_DY_ARITY, WAVE_DY_CONTAINER
from .wave_ed_android import WAVE_ED_ARITY, WAVE_ED_CONTAINER
from .wave_ej_android import WAVE_EJ_ARITY, WAVE_EJ_CONTAINER


BUILTINS = {
    "طول": "SahlRT.len", "len": "SahlRT.len",
    "ضيف": "SahlRT.append", "append": "SahlRT.append",
    "نص": "SahlRT.text", "str": "SahlRT.text",
    "رقم": "SahlRT.num", "num": "SahlRT.num",
    "نوع": "__sahlTypeOf", "type": "__sahlTypeOf",
    "مدى": "SahlRT.range", "range": "SahlRT.range",
    "طقم": "SahlRT.setOf", "set": "SahlRT.setOf",
    "قائمة": "SahlRT.listOf", "list": "SahlRT.listOf",
    "اطبع": "SahlRT.print",
    "نص_عرض": None,      # handled: needs container
    "حدث": "SahlUI.setText",
    "حقل_ادخال": None,   # handled: needs container
    "قيمة_الحقل": "SahlUI.inputValue",
    "عين_قيمة_حقل": "SahlUI.setInputValue",
    "set_input_value": "SahlUI.setInputValue",
    "اهتز": "SahlRT.vibrate",
    "اشعار": "SahlRT.notify",
    "معلومات_الجهاز": "SahlRT.deviceInfo",
    "اطلب_اذن": "SahlRT.requestPermission",
    "احفظ": "SahlRT.save",
    "اقرا": "SahlRT.load",
    "شارك": "SahlRT.share",
    "افتح_رابط": "SahlRT.openUrl",
    "الان": "SahlRT.now",
    "تاريخ": "SahlRT.date", "سنة": "SahlRT.year",
    "شهر": "SahlRT.month", "يوم": "SahlRT.day",
    # مكتبة قياسية (استورد رياضيات/نصوص/قوائم/وقت)
    "جذر": "SahlRT.sqrt", "قوة": "SahlRT.pow", "مطلق": "SahlRT.abs",
    "ارضية": "SahlRT.floor", "سقف": "SahlRT.ceil", "تقريب": "SahlRT.round",
    "اكبر": "SahlRT.max", "اصغر": "SahlRT.min", "عشوائي": "SahlRT.random",
    # موجة 40: مثلثات/لوغاريتمات — نفس دلالات المفسر ورسائله
    "جيب": "SahlRT.sin", "جيب_تمام": "SahlRT.cos", "ظل": "SahlRT.tan",
    "قوس_جيب": "SahlRT.asin", "قوس_جيب_تمام": "SahlRT.acos",
    "قوس_ظل": "SahlRT.atan", "قوس_ظل2": "SahlRT.atan2",
    "جيب_زائدي": "SahlRT.sinh", "جيب_تمام_زائدي": "SahlRT.cosh",
    "ظل_زائدي": "SahlRT.tanh",
    "لوغاريتم": "SahlRT.log", "لوغاريتم10": "SahlRT.log10",
    "لوغاريتم2": "SahlRT.log2", "اسي": "SahlRT.exp",
    "أسي": "SahlRT.exp", "جذر_تكعيبي": "SahlRT.cbrt",
    "وتر": "SahlRT.hypot", "حول_لدرجات": "SahlRT.toDegrees",
    "حول_لراديان": "SahlRT.toRadians",
    "قسم": "SahlRT.split", "وصل": "SahlRT.join",
    "كبير": "SahlRT.upper", "صغير": "SahlRT.lower", "قص": "SahlRT.trim",
    "يحتوي": "SahlRT.containsText", "استبدل": "SahlRT.replace",
    "يبدأ_ب": "SahlRT.startsWith", "ينتهي_ب": "SahlRT.endsWith",
    "رتب": "SahlRT.sort", "اعكس": "SahlRT.reverse",
    "مجموع": "SahlRT.sum", "متوسط": "SahlRT.avg",
    "اول": "SahlRT.first", "اخر": "SahlRT.last",
    "شيل": "SahlRT.removeValue", "فيه": "SahlRT.containsItem",
    "بعد": "SahlRT.after", "خلفية": "SahlRT.background",
    "عين_تقدم": "SahlUI.setProgress", "قيمة_المفتاح": "SahlUI.toggleValue",
    "عين_قيمة_مفتاح": "SahlUI.setToggleValue",
    # تكاملات (integrations): شبكة/طقس/حساسات/قاعدة بيانات
    "اجلب_رابط": "SahlRT.fetchUrl", "fetch": "SahlRT.fetchUrl",
    "طقس": "SahlRT.weather", "weather": "SahlRT.weather",
    "حساسات": "SahlRT.sensor", "sensors": "SahlRT.sensor",
    "احفظ_في_قاعدة": "SahlRT.dbSave", "اقرا_من_قاعدة": "SahlRT.dbLoad",
    "شريط_تقدم": None,   # handled: needs container
    "مفتاح": None,        # handled: needs container
    # محرر وترمينال وسمة (SahlDev)
    "محرر_كود": None,     # handled: needs container
    "ترمينال": None,      # handled: needs container
    "نص_المحرر": "SahlDev.editorText",
    "عين_نص_المحرر": "SahlDev.setEditorText",
    "خط_المحرر": "SahlDev.editorFontSize",
    "ارقام_الاسطر": "SahlDev.editorLineNumbers",
    "نفذ_امر": "SahlDev.execCommand",
    "مسح_الترمينال": "SahlDev.clearTerminal",
    "اطبع_ترمينال": "SahlDev.terminalPrint",
    "شغل_كود_سهل": "SahlDev.runSahlCode",
    "بدل_السمة": "SahlDev.switchTheme",
    "السمة_الحالية": "SahlDev.currentTheme",
    # استوديو wave7: إكمال/تشخيص/شجرة مشروع/جيت/تصدير/تبويبات ترمينال
    "شجرة_مشروع": None,   # handled: needs container
    "اظهر_الاكمال": "SahlDev.showCompletion",
    "اكمال_تلقائي": "SahlDev.setCompletionEnabled",
    "تشخيص_تلقائي": "SahlDev.setDiagnosticsEnabled",
    "تشخيص_المحرر": "SahlDev.editorDiagnostics",
    "خط_وجه_المحرر": "SahlDev.editorFontFamily",
    "احفظ_في_المشروع": "SahlDev.saveToProject",
    "الملف_المفتوح": "SahlDev.currentProjectFile",
    "حالة_جيت": "SahlDev.gitStatus",
    "هيئ_جيت": "SahlDev.gitInit",
    "لقطة_جيت": "SahlDev.gitSnapshot",
    "صدر_لبناء_جيت_هاب": "SahlDev.exportForGitHub",
    "تبويب_ترمينال_جديد": "SahlDev.newTerminalTab",
    "عدد_تبويبات_الترمينال": "SahlDev.terminalTabCount",
    # تصميم مخصص ومحادثة (0.5)
    "توكن_تصميم": "SahlUI.setToken", "design_token": "SahlUI.setToken",
    "وضع_غامر": "SahlUI.immersive", "حشوة_صفحة": "SahlUI.pagePadding",
    "خط_مخصص": "SahlDesign.loadFont", "نوع_خط": "SahlDesign.fontStyle",
    "صورة": None, "ايقونة_ملف": None, "شكل": None, "شعار_متدرج": None,
    "شبكة": None, "مطلق": None,
    "وضع_مطلق": "SahlDesign.placeAbsolute", "وزن": "SahlDesign.weight",
    "خصص": "SahlDesign.style", "حرك_عنصر": "SahlDesign.animateView",
    "صف_اعداد": "SahlDesign.settingRow",
    "صف_مفتاح": "SahlDesign.settingToggle",
    "منتقي_خيارات": "SahlDesign.optionPicker",
    "شاشة_محادثة": None, "مجموعة_اعدادات": None,
    "عند_ارسال": "SahlChat.onSend",
    "عند_زر_محادثة": "SahlChat.onButton",
    "اضف_رسالة": "SahlChat.addMessage",
    "مؤشر_كتابة": "SahlChat.typing",
    "اقتراحات_محادثة": "SahlChat.suggestions",
    "عين_نموذج": "SahlChat.setModel",
    "امسح_محادثة": "SahlChat.clearChat",
    # مكتبات تصميم ومحادثة (0.6)
    "مسافة_تصميم": "SahlRT.designSpace", "حجم_خط": "SahlRT.designFontSize",
    "لون_هادي": "SahlRT.calmColor", "عنوان_محادثة": "SahlRT.chatTitle",
    "كلمات_مفتاحية": "SahlRT.keywords",
    # متصفح وويب (0.7) — SahlWeb
    "متصفح": None, "عارض_ويب": None, "webview": None, "browser": None,
    "بطاقة_ويب": None, "web_card": None,  # ويب مدمج (SahlWeb.webCard)
    "جسر_ويب": "SahlWeb.webBridge", "web_bridge": "SahlWeb.webBridge",
    "اقفل_جسر_ويب": "SahlWeb.removeWebBridge",
    "remove_web_bridge": "SahlWeb.removeWebBridge",
    "حالة_بطاقة_ويب": "SahlWeb.webCardState",
    "web_card_state": "SahlWeb.webCardState",
    # جيكو (GeckoView): جسر مولّد com.sahl.deps.SahlGecko بيُزرع بس
    # لما تبعية org.mozilla.geckoview مربوطة فعلاً (شوف project.py)
    "متصفح_جيكو": None, "geckoview": None,
    "متصفح_جيكو_متخفي": None, "gecko_private": None,
    "افتح_في_جيكو": "com.sahl.deps.SahlGecko.load",
    "رجوع_جيكو": "com.sahl.deps.SahlGecko.back",
    "تقدم_جيكو": "com.sahl.deps.SahlGecko.forward",
    "حدث_جيكو": "com.sahl.deps.SahlGecko.reload",
    "سطح_مكتب_جيكو": "com.sahl.deps.SahlGecko.setDesktop",
    "ثبت_اضافة_جيكو": "com.sahl.deps.SahlGecko.installExtension",
    "install_gecko_extension": "com.sahl.deps.SahlGecko.installExtension",
    "اضافات_جيكو": "com.sahl.deps.SahlGecko.listExtensions",
    "بروكسي_جيكو": "com.sahl.deps.SahlGecko.setProxy",
    # جسور AndroidX (wave5): بتُزرع بس لما تبعياتها مربوطة فعلاً
    # (شوف androidx_bridges.py) — من غيرها خطأ عربي واضح وقت البناء
    "كاميرا_احترافية": None, "camerax": None,
    "التقط_صورة": "com.sahl.deps.SahlCameraX.capture",
    "capture_photo": "com.sahl.deps.SahlCameraX.capture",
    "بدل_كاميرا": "com.sahl.deps.SahlCameraX.switchLens",
    "switch_camera": "com.sahl.deps.SahlCameraX.switchLens",
    "كشاف_كاميرا": "com.sahl.deps.SahlCameraX.torch",
    "camera_torch": "com.sahl.deps.SahlCameraX.torch",
    "اقفل_كاميرا": "com.sahl.deps.SahlCameraX.close",
    "close_camera": "com.sahl.deps.SahlCameraX.close",
    "مشغل_احترافي": None, "media3_player": None,
    "شغل_مشغل": "com.sahl.deps.SahlMedia3.play",
    "play_player": "com.sahl.deps.SahlMedia3.play",
    "اوقف_مشغل": "com.sahl.deps.SahlMedia3.pause",
    "pause_player": "com.sahl.deps.SahlMedia3.pause",
    "حمل_مشغل": "com.sahl.deps.SahlMedia3.load",
    "load_player": "com.sahl.deps.SahlMedia3.load",
    "قدم_مشغل": "com.sahl.deps.SahlMedia3.seek",
    "seek_player": "com.sahl.deps.SahlMedia3.seek",
    "موضع_مشغل": "com.sahl.deps.SahlMedia3.position",
    "player_position": "com.sahl.deps.SahlMedia3.position",
    "مدة_مشغل": "com.sahl.deps.SahlMedia3.duration",
    "player_duration": "com.sahl.deps.SahlMedia3.duration",
    "سرعة_مشغل": "com.sahl.deps.SahlMedia3.rate",
    "player_rate": "com.sahl.deps.SahlMedia3.rate",
    "اقفل_مشغل": "com.sahl.deps.SahlMedia3.release",
    "release_player": "com.sahl.deps.SahlMedia3.release",
    "قاعدة_روم": "com.sahl.deps.SahlRoom.open",
    "room_db": "com.sahl.deps.SahlRoom.open",
    "روم_احفظ": "com.sahl.deps.SahlRoom.put",
    "room_put": "com.sahl.deps.SahlRoom.put",
    "روم_اقرا": "com.sahl.deps.SahlRoom.get",
    "room_get": "com.sahl.deps.SahlRoom.get",
    "روم_امسح": "com.sahl.deps.SahlRoom.remove",
    "room_remove": "com.sahl.deps.SahlRoom.remove",
    "روم_الكل": "com.sahl.deps.SahlRoom.all",
    "room_all": "com.sahl.deps.SahlRoom.all",
    "اقفل_روم": "com.sahl.deps.SahlRoom.close",
    "close_room": "com.sahl.deps.SahlRoom.close",
    "عمل_وورك": "com.sahl.deps.SahlWork.enqueue",
    "enqueue_work": "com.sahl.deps.SahlWork.enqueue",
    "عمل_وورك_دوري": "com.sahl.deps.SahlWork.periodic",
    "periodic_workmanager": "com.sahl.deps.SahlWork.periodic",
    "الغ_وورك": "com.sahl.deps.SahlWork.cancel",
    "cancel_workmanager": "com.sahl.deps.SahlWork.cancel",
    "افتح_في_المتصفح": "SahlWeb.load", "web_load": "SahlWeb.load",
    "رجوع_متصفح": "SahlWeb.back", "تقدم_متصفح": "SahlWeb.forward",
    "حدث_المتصفح": "SahlWeb.reload", "اوقف_المتصفح": "SahlWeb.stop",
    "رابط_الحالي": "SahlWeb.currentUrl", "عنوان_الصفحة": "SahlWeb.currentTitle",
    "تبويب_جديد": "SahlWeb.newTab", "new_tab": "SahlWeb.newTab",
    "تبويب_متخفي": "SahlWeb.newIncognitoTab",
    "incognito_tab": "SahlWeb.newIncognitoTab",
    "هل_متخفي": "SahlWeb.isIncognito",
    "اقفل_المتخفي": "SahlWeb.closeIncognito",
    "close_incognito": "SahlWeb.closeIncognito",
    "اقفل_تبويب": "SahlWeb.closeTab",
    "بدل_تبويب": "SahlWeb.switchTab", "عدد_التبويبات": "SahlWeb.tabCount",
    "مجموعة_تبويب": "SahlWeb.setTabGroup", "tab_group": "SahlWeb.setTabGroup",
    "انقل_تبويب_لمجموعة": "SahlWeb.moveTabToGroup",
    "مجموعة_التبويب_الحالي": "SahlWeb.currentTabGroup",
    "مجموعات_التبويبات": "SahlWeb.tabGroups",
    "tab_groups": "SahlWeb.tabGroups",
    "اقفل_مجموعة": "SahlWeb.closeGroup",
    "close_tab_group": "SahlWeb.closeGroup",
    "سجل_المتصفح": "SahlWeb.history", "امسح_السجل": "SahlWeb.clearHistory",
    "ابحث_في_السجل": "SahlWeb.searchHistory",
    "search_history": "SahlWeb.searchHistory",
    "ضيف_مفضلة": "SahlWeb.addBookmark", "المفضلة": "SahlWeb.bookmarks",
    "ضيف_مفضلة_في_مجلد": "SahlWeb.addBookmarkToFolder",
    "مجلدات_المفضلة": "SahlWeb.bookmarkFolders",
    "bookmark_folders": "SahlWeb.bookmarkFolders",
    "مفضلة_مجلد": "SahlWeb.bookmarksInFolder",
    "bookmarks_in_folder": "SahlWeb.bookmarksInFolder",
    "امسح_مجلد_مفضلة": "SahlWeb.clearBookmarkFolder",
    "نزل_رابط": "SahlWeb.downloadUrl",
    "download_url": "SahlWeb.downloadUrl",
    "التنزيلات": "SahlWeb.downloads", "downloads": "SahlWeb.downloads",
    "امسح_التنزيلات": "SahlWeb.clearDownloads",
    "افتح_التنزيلات": "SahlWeb.openDownloads",
    "open_downloads": "SahlWeb.openDownloads",
    "اعداد_متصفح": "SahlWeb.setting",
    "وضع_سطح_المكتب": "SahlWeb.setDesktop",
    "desktop_mode": "SahlWeb.setDesktop",
    "هل_سطح_مكتب": "SahlWeb.isDesktop",
    "ابحث_في_الصفحة": "SahlWeb.findInPage",
    "التالي_في_الصفحة": "SahlWeb.findNextForward",
    "السابق_في_الصفحة": "SahlWeb.findNextBack",
    "اقفل_بحث_الصفحة": "SahlWeb.closeFind",
    "اعداد_بروكسي": "SahlWeb.setProxy", "set_proxy": "SahlWeb.setProxy",
    "امسح_بروكسي": "SahlWeb.clearProxy", "البروكسي": "SahlWeb.proxy",
    "هل_متصل": "SahlWeb.isOnline", "متصل_بالشبكة": "SahlWeb.isOnline",
    "is_online": "SahlWeb.isOnline",
    "في_بي_ان_شغال": "SahlWeb.vpnActive", "vpn_active": "SahlWeb.vpnActive",
    "لعبة_اوفلاين": "SahlWeb.offlineGame",
    "offline_game": "SahlWeb.offlineGame",
    "امسح_بيانات_المتصفح": "SahlWeb.clearData",
    "عند_تحميل_صفحة": "SahlWeb.onPage",
    "اضافة_متصفح": "SahlWeb.addExtension",
    "بدل_اضافة": "SahlWeb.toggleExtension", "اضافات_المتصفح": "SahlWeb.extensions",
    "شغل_جافاسكربت": "SahlWeb.runJs",
    # ميديا وخرائط وكاميرا وملفات وحساسات ورسوم (0.7) — SahlMedia
    "فيديو": None, "video": None, "خريطة": None, "map": None,
    "رسم_بياني": None, "chart": None,
    # محرك ألعاب 2D (wave6) — SahlGame: لوحة SurfaceView + حلقة 60fps
    "لوحة_لعبة": None, "game_canvas": None,
    "منظر_ثلاثي": None, "view_3d": None, "scene_3d": None,
    "شغل_فيديو": "SahlMedia.playVideo", "اوقف_فيديو": "SahlMedia.pauseVideo",
    "شغل_صوت": "SahlMedia.playAudio", "اوقف_صوت": "SahlMedia.stopAudio",
    "افتح_خرائط": "SahlMedia.openMaps", "اتجاهات": "SahlMedia.directions",
    "افتح_كاميرا": "SahlMedia.openCamera",
    "اختر_ملف": "SahlMedia.pickFile", "اختر_صورة": "SahlMedia.pickImage",
    "شارك_ملف": "SahlMedia.shareFile",
    "عند_حساس": "SahlMedia.onSensor", "اوقف_حساس": "SahlMedia.stopSensor",
    "اشعار_بعد": "SahlMedia.scheduleNotify",
    "حدث_رسم": "SahlMedia.setChartValues",
    "بطارية": "SahlMedia.battery", "انسخ": "SahlMedia.clipboard",
    "اتصل": "SahlMedia.dial", "ابعت_رسالة": "SahlMedia.sendSms",
    "ابعت_ايميل": "SahlMedia.sendEmail",
    # حالة تفاعلية وتنقل ووصول وألوان نظام (1.0) — أغلبها بفحص عدد قيم تحت
    "قيمة_الحالة": "SahlUI.stateValue",
    "عين_الحالة": "SahlUI.setState",
    "عند_تغير_الحالة": "SahlUI.onStateChange",
    "الغ_اشتراك_الحالة": "SahlUI.offStateChange",
    "إعادة_بناء": "SahlUI.rebuildAll", "اعادة_بناء": "SahlUI.rebuildAll",
    "حدث_منطقة": "SahlUI.rebuildRegion",
    "حدث_قائمة_معاد_تدويرها": "SahlUI.updateRecyclingList",
    "عند_ضغط_عنصر": "SahlUI.onRecyclingItemClick",
    "تنقل_بدون_رجوع": "SahlUI.navigateReplace",
    "ارجع_لـ": "SahlUI.backTo",
    "الصفحة_الحالية": "SahlUI.currentPageName",
    "عمق_التنقل": "SahlUI.navDepth",
    "امسح_مكدس_التنقل": "SahlUI.clearNavStack",
    "عرف_مسار": "SahlUI.defineRoute", "define_route": "SahlUI.defineRoute",
    "تنقل_مع": "SahlUI.navigateWith", "navigate_with": "SahlUI.navigateWith",
    "معاملات_التنقل": "SahlUI.navArgs", "nav_args": "SahlUI.navArgs",
    "معامل_تنقل": "SahlUI.navArg", "nav_arg": "SahlUI.navArg",
    "وصف_وصول": "SahlUI.describe",
    "عنوان_وصول": "SahlUI.accessibilityHeading",
    "يدعم_ألوان_النظام": "SahlUI.supportsDynamicColor",
    "يدعم_الوان_النظام": "SahlUI.supportsDynamicColor",
    "بدل_الوضع_الليلي": "SahlUI.toggleDarkMode",
    "الوضع_الداكن": "SahlUI.isDarkMode",
    # تزامن منظم (1.0 wave2) — مساعدات مولدة جوه MainActivity
    "قناة": "__sahlChannel", "channel": "__sahlChannel",
    "مولد": "__sahlGeneratorOf", "generator": "__sahlGeneratorOf",
    "هل_مولد": "__sahlIsGenerator", "is_generator": "__sahlIsGenerator",
    "مولد_غير_متزامن": "__sahlAsyncGeneratorOf",
    "async_generator": "__sahlAsyncGeneratorOf",
    "هل_مولد_غير_متزامن": "__sahlIsAsyncGenerator",
    "is_async_generator": "__sahlIsAsyncGenerator",
    "تدفق": "__sahlFlow", "flow": "__sahlFlow",
    "تدفق_من": "__sahlFlowOf", "flow_of": "__sahlFlowOf",
    "مهمة": "__sahlTaskOf", "task": "__sahlTaskOf",
    "ابث": "__sahlEmit", "emit": "__sahlEmit",
    "نام": "__sahlSleep", "sleep": "__sahlSleep",
    "نقطة_الغاء": "__sahlCheckpoint", "checkpoint": "__sahlCheckpoint",
    "الغاء_مهمة": "__sahlCancel", "انتظر_مهمة": "__sahlAwait",
    "انتظر_الكل": "__sahlAwaitAll", "await_all": "__sahlAwaitAll",
    "سباق_مهام": "__sahlRace", "race_tasks": "__sahlRace",
    # مكتبة قياسية 1.0 (استورد جيسون/تعبيرات/تشفير/وقت/شبكة) — SahlStd
    "حلل_جيسون": "SahlStd.jsonParse", "json_parse": "SahlStd.jsonParse", "من_جيسون": "SahlStd.jsonParse",
    "الى_جيسون": "SahlStd.jsonStringify", "json_stringify": "SahlStd.jsonStringify",
    "هل_جيسون": "SahlStd.jsonIs", "is_json": "SahlStd.jsonIs",
    "قيمة_جيسون": "SahlStd.jsonGet", "json_get": "SahlStd.jsonGet",
    "ابحث_بنمط": "SahlStd.regexSearch", "regex_search": "SahlStd.regexSearch",
    "طابق_نمط": "SahlStd.regexMatch", "regex_match": "SahlStd.regexMatch",
    "كل_المطابقات": "SahlStd.regexFindall", "regex_findall": "SahlStd.regexFindall",
    "استبدل_بنمط": "SahlStd.regexReplace", "regex_replace": "SahlStd.regexReplace",
    "قسم_بنمط": "SahlStd.regexSplit", "regex_split": "SahlStd.regexSplit",
    "بصمة": "SahlStd.hashText", "hash_text": "SahlStd.hashText",
    "توقيع": "SahlStd.hmacSign", "hmac_sign": "SahlStd.hmacSign",
    "قارن_بصمة": "SahlStd.hashEquals", "hash_equals": "SahlStd.hashEquals",
    "الى_اساس64": "SahlStd.base64Encode", "base64_encode": "SahlStd.base64Encode",
    "من_اساس64": "SahlStd.base64Decode", "base64_decode": "SahlStd.base64Decode",
    "رمز_عشوائي": "SahlStd.randomToken", "random_token": "SahlStd.randomToken",
    "معرف_فريد": "SahlStd.uuid", "uuid": "SahlStd.uuid",
    "ساعة": "SahlStd.hour", "hour": "SahlStd.hour",
    "دقيقة": "SahlStd.minute", "minute": "SahlStd.minute",
    "ثانية": "SahlStd.second", "second": "SahlStd.second",
    "طابع_زمني": "SahlStd.timestamp", "timestamp": "SahlStd.timestamp",
    "تاريخ_من_طابع": "SahlStd.fromTimestamp", "from_timestamp": "SahlStd.fromTimestamp",
    "نسق_طابع": "SahlStd.formatTimestamp", "format_timestamp": "SahlStd.formatTimestamp",
    "حلل_تاريخ": "SahlStd.parseDate", "parse_date": "SahlStd.parseDate",
    "اضف_ثواني": "SahlStd.addSeconds", "add_seconds": "SahlStd.addSeconds",
    "اضف_ايام_لطابع": "SahlStd.addDays", "add_days": "SahlStd.addDays",
    "فرق_طابعين": "SahlStd.timestampDiff", "timestamp_diff": "SahlStd.timestampDiff",
    "طلب_ويب": "SahlStd.httpRequest", "http_request": "SahlStd.httpRequest",
    "اجلب_جيسون": "SahlStd.httpGetJson", "http_get_json": "SahlStd.httpGetJson",
    "ارسل_جيسون": "SahlStd.httpPostJson", "http_post_json": "SahlStd.httpPostJson",
    "حلل_رابط": "SahlStd.parseUrl", "parse_url": "SahlStd.parseUrl",
    "ابن_رابط": "SahlStd.buildUrl", "build_url": "SahlStd.buildUrl",
    "سلسلة_استعلام": "SahlStd.queryString", "query_string": "SahlStd.queryString",
    "شفر_رابط": "SahlStd.urlEncode", "url_encode": "SahlStd.urlEncode",
    "فك_رابط": "SahlStd.urlDecode", "url_decode": "SahlStd.urlDecode",
    # مكتبة wave7: تقويم/ملفات/بيانات/صور/PDF/حقن/حالة — SahlStd
    "اسم_الشهر": "SahlStd.monthName", "month_name": "SahlStd.monthName",
    "يوم_الاسبوع_عربي": "SahlStd.weekdayName", "weekday_name": "SahlStd.weekdayName",
    "تاريخ_عربي": "SahlStd.arabicDate", "arabic_date": "SahlStd.arabicDate",
    "وقت_عربي": "SahlStd.arabicTime", "arabic_time": "SahlStd.arabicTime",
    "تقويم_شهر": "SahlStd.monthCalendar", "month_calendar": "SahlStd.monthCalendar",
    "ايام_في_الشهر": "SahlStd.daysInMonth", "days_in_month": "SahlStd.daysInMonth",
    "هل_سنة_كبيسة": "SahlStd.isLeapYear", "is_leap_year": "SahlStd.isLeapYear",
    "اضف_شهور": "SahlStd.addMonths", "add_months": "SahlStd.addMonths",
    "اضف_سنين": "SahlStd.addYears", "add_years": "SahlStd.addYears",
    "بداية_اليوم": "SahlStd.startOfDay", "start_of_day": "SahlStd.startOfDay",
    "فرق_ايام_بين": "SahlStd.daysBetween", "days_between": "SahlStd.daysBetween",
    "حساب_العمر": "SahlStd.ageFrom", "age_from": "SahlStd.ageFrom",
    "تنسيق_مدة": "SahlStd.formatDuration", "format_duration": "SahlStd.formatDuration",
    "مدة_عربية": "SahlStd.arabicDuration", "arabic_duration": "SahlStd.arabicDuration",
    "اكتب_ملف": "SahlStd.writeFile", "write_file": "SahlStd.writeFile",
    "اقرا_ملف": "SahlStd.readFile", "read_file": "SahlStd.readFile",
    "ضيف_لملف": "SahlStd.appendFile", "append_file": "SahlStd.appendFile",
    "هل_ملف_موجود": "SahlStd.fileExists", "file_exists": "SahlStd.fileExists",
    "امسح_ملف": "SahlStd.deleteFile", "delete_file": "SahlStd.deleteFile",
    "قائمة_ملفات": "SahlStd.listFiles", "list_files": "SahlStd.listFiles",
    "بيانات_ملف": "SahlStd.fileInfo", "file_info": "SahlStd.fileInfo",
    "انشئ_مجلد": "SahlStd.makeDir", "make_dir": "SahlStd.makeDir",
    "انسخ_ملف": "SahlStd.copyFile", "copy_file": "SahlStd.copyFile",
    "انقل_ملف": "SahlStd.moveFile", "move_file": "SahlStd.moveFile",
    "اقرا_ملف_ثنائي": "SahlStd.readFileBase64", "read_file_base64": "SahlStd.readFileBase64",
    "اكتب_ملف_ثنائي": "SahlStd.writeFileBase64", "write_file_base64": "SahlStd.writeFileBase64",
    "مجلد_الملفات": "SahlStd.filesDir", "files_dir": "SahlStd.filesDir",
    "حلل_csv": "SahlStd.parseCsv", "parse_csv": "SahlStd.parseCsv",
    "الى_csv": "SahlStd.toCsv", "to_csv": "SahlStd.toCsv",
    "حلل_xml": "SahlStd.parseXml", "parse_xml": "SahlStd.parseXml",
    "الى_xml": "SahlStd.toXml", "to_xml": "SahlStd.toXml",
    "اضغط_ملفات": "SahlStd.zipFiles", "zip_files": "SahlStd.zipFiles",
    "فك_ضغط": "SahlStd.unzipFiles", "unzip_files": "SahlStd.unzipFiles",
    "قائمة_مضغوط": "SahlStd.zipList", "zip_list": "SahlStd.zipList",
    "اقرا_من_مضغوط": "SahlStd.zipRead", "zip_read": "SahlStd.zipRead",
    "بيانات_رسم": "SahlStd.chartData", "chart_data": "SahlStd.chartData",
    "معلومات_صورة": "SahlStd.imageInfo", "image_info": "SahlStd.imageInfo",
    "غير_حجم_صورة": "SahlStd.resizeImage", "resize_image": "SahlStd.resizeImage",
    "قص_صورة": "SahlStd.cropImage", "crop_image": "SahlStd.cropImage",
    "صورة_مصغرة": "SahlStd.thumbnailImage", "thumbnail_image": "SahlStd.thumbnailImage",
    "دور_صورة": "SahlStd.rotateImage", "rotate_image": "SahlStd.rotateImage",
    "انشئ_pdf": "SahlStd.createPdf", "create_pdf": "SahlStd.createPdf",
    "سجل_خدمة": "SahlStd.registerService", "register_service": "SahlStd.registerService",
    "احصل_خدمة": "SahlStd.getService", "get_service": "SahlStd.getService",
    "هل_خدمة": "SahlStd.hasService", "has_service": "SahlStd.hasService",
    "امسح_خدمة": "SahlStd.removeService", "remove_service": "SahlStd.removeService",
    "امسح_الخدمات": "SahlStd.clearServices", "clear_services": "SahlStd.clearServices",
    "خدمات_مسجلة": "SahlStd.listServices", "list_services": "SahlStd.listServices",
    "انشئ_مخزن": "SahlStd.createStore", "create_store": "SahlStd.createStore",
    "قيمة_مخزن": "SahlStd.storeGet", "store_get": "SahlStd.storeGet",
    "عين_مخزن": "SahlStd.storeSet", "store_set": "SahlStd.storeSet",
    "حدث_مخزن": "SahlStd.storeUpdate", "store_update": "SahlStd.storeUpdate",
    "اشترك_مخزن": "SahlStd.storeSubscribe", "store_subscribe": "SahlStd.storeSubscribe",
    "الغ_اشتراك_مخزن": "SahlStd.storeUnsubscribe", "store_unsubscribe": "SahlStd.storeUnsubscribe",
    "حالة_مخزن": "SahlStd.storeState", "store_state": "SahlStd.storeState",
    "صفر_مخزن": "SahlStd.storeReset", "store_reset": "SahlStd.storeReset",
    # wave8: انعكاس/تسلسل/تحقق + نتيجة/اختبار/مناطق زمنية
    "أعضاء_صنف": "__sahlClassMembers",
    "class_members": "__sahlClassMembers",
    "دوال_صنف": "__sahlClassMethods",
    "class_methods": "__sahlClassMethods",
    "حقول_صنف": "__sahlClassFields",
    "class_fields": "__sahlClassFields",
    "معلومات_صنف": "__sahlClassInfo",
    "class_info": "__sahlClassInfo",
    "هل_عنده_عضو": "__sahlHasMember",
    "has_member": "__sahlHasMember",
    "احصل_عضو": "__sahlGetMemberByName",
    "get_member": "__sahlGetMemberByName",
    "عين_عضو": "__sahlSetMemberByName",
    "set_member": "__sahlSetMemberByName",
    "نادي_عضو": "__sahlCallMemberByName",
    "call_member": "__sahlCallMemberByName",
    "الى_قاموس": "__sahlToDict",
    "to_dict": "__sahlToDict",
    "من_قاموس": "__sahlFromDict",
    "from_dict": "__sahlFromDict",
    "الى_جيسون_صنف": "__sahlToJsonClass",
    "to_json_class": "__sahlToJsonClass",
    "من_جيسون_صنف": "__sahlFromJsonClass",
    "from_json_class": "__sahlFromJsonClass",
    "أخطاء_تحقق": "__sahlValidationErrors",
    "validation_errors": "__sahlValidationErrors",
    "هل_صالح": "__sahlIsValid",
    "is_valid": "__sahlIsValid",
    "تحقق_من": "__sahlValidateInstance",
    "validate": "__sahlValidateInstance",
    "نتيجة_نجاح": "SahlStd.resultOk",
    "result_ok": "SahlStd.resultOk", "ok_result": "SahlStd.resultOk",
    "نتيجة_فشل": "SahlStd.resultErr",
    "result_err": "SahlStd.resultErr", "err_result": "SahlStd.resultErr",
    "هل_ناجحة": "SahlStd.resultIsOk",
    "is_ok": "SahlStd.resultIsOk",
    "هل_فاشلة": "SahlStd.resultIsErr",
    "is_err": "SahlStd.resultIsErr",
    "قيمة_نتيجة": "SahlStd.resultValue",
    "result_value": "SahlStd.resultValue",
    "خطأ_نتيجة": "SahlStd.resultError",
    "result_error": "SahlStd.resultError",
    "حول_نتيجة": "SahlStd.resultMap",
    "result_map": "SahlStd.resultMap",
    "اربط_نتيجة": "SahlStd.resultBind",
    "result_bind": "SahlStd.resultBind",
    "نتيجة_او": "SahlStd.resultOr",
    "result_or": "SahlStd.resultOr",
    "فك_نتيجة": "SahlStd.resultUnwrap",
    "result_unwrap": "SahlStd.resultUnwrap",
    "حاول_نتيجة": "SahlStd.resultTry",
    "result_try": "SahlStd.resultTry",
    "منطقة_زمنية_الحالية": "SahlStd.currentTimezone",
    "current_timezone": "SahlStd.currentTimezone",
    "وقت_في_منطقة": "SahlStd.timeInZone",
    "time_in_zone": "SahlStd.timeInZone",
    "الان_في_منطقة": "SahlStd.nowInZone",
    "now_in_zone": "SahlStd.nowInZone",
    "نسق_في_منطقة": "SahlStd.formatInZone",
    "format_in_zone": "SahlStd.formatInZone",
    "حلل_تاريخ_في_منطقة": "SahlStd.parseDateInZone",
    "parse_date_in_zone": "SahlStd.parseDateInZone",
    "فرق_منطقة": "SahlStd.zoneOffset",
    "zone_offset": "SahlStd.zoneOffset",
    "مناطق_زمنية": "SahlStd.timezones",
    "timezones": "SahlStd.timezones",
    "تأكد": "SahlStd.assertTrue",
    "assert_true": "SahlStd.assertTrue",
    "assert": "SahlStd.assertTrue",
    "تأكد_يساوي": "SahlStd.assertEqual",
    "assert_equal": "SahlStd.assertEqual",
    "تأكد_مش_يساوي": "SahlStd.assertNotEqual",
    "assert_not_equal": "SahlStd.assertNotEqual",
    "تأكد_قريب": "SahlStd.assertClose",
    "assert_close": "SahlStd.assertClose",
    "تأكد_يحتوي": "SahlStd.assertContains",
    "assert_contains": "SahlStd.assertContains",
    "تأكد_يرمي": "SahlStd.assertThrows",
    "assert_throws": "SahlStd.assertThrows",
    "اختبار": "SahlStd.testCase",
    "test_case": "SahlStd.testCase",
    "ملخص_اختبارات": "SahlStd.testSummary",
    "test_summary": "SahlStd.testSummary",
    "صفر_اختبارات": "SahlStd.resetTests",
    "reset_tests": "SahlStd.resetTests",
}

# دوال واجهة 1.0 بعدد قيم مضبوط: الاسم -> (أقل، أكثر، Java)
UI_ARITY = {
    "تفاعلي": (0, 1, "SahlUI.state"),
    "عداد_حالة": (0, 1, "SahlUI.state"), "state": (0, 1, "SahlUI.state"),
    "قيمة_الحالة": (1, 1, "SahlUI.stateValue"),
    "عين_الحالة": (2, 2, "SahlUI.setState"),
    "زود_الحالة": (1, 2, "SahlUI.incState"),
    "عند_تغير_الحالة": (2, 2, "SahlUI.onStateChange"),
    "الغ_اشتراك_الحالة": (2, 2, "SahlUI.offStateChange"),
    "إعادة_بناء": (0, 0, "SahlUI.rebuildAll"),
    "اعادة_بناء": (0, 0, "SahlUI.rebuildAll"),
    "حدث_منطقة": (1, 1, "SahlUI.rebuildRegion"),
    "حدث_قائمة_معاد_تدويرها": (2, 2, "SahlUI.updateRecyclingList"),
    "عند_ضغط_عنصر": (2, 2, "SahlUI.onRecyclingItemClick"),
    "تنقل_بدون_رجوع": (1, 1, "SahlUI.navigateReplace"),
    "ارجع_لـ": (1, 1, "SahlUI.backTo"),
    "الصفحة_الحالية": (0, 0, "SahlUI.currentPageName"),
    "عمق_التنقل": (0, 0, "SahlUI.navDepth"),
    "امسح_مكدس_التنقل": (0, 0, "SahlUI.clearNavStack"),
    "عرف_مسار": (2, 2, "SahlUI.defineRoute"), "define_route": (2, 2, "SahlUI.defineRoute"),
    "تنقل_مع": (1, 2, "SahlUI.navigateWith"), "navigate_with": (1, 2, "SahlUI.navigateWith"),
    "معاملات_التنقل": (0, 0, "SahlUI.navArgs"), "nav_args": (0, 0, "SahlUI.navArgs"),
    "معامل_تنقل": (1, 2, "SahlUI.navArg"), "nav_arg": (1, 2, "SahlUI.navArg"),
    "وصف_وصول": (2, 2, "SahlUI.describe"),
    "عنوان_وصول": (1, 1, "SahlUI.accessibilityHeading"),
    "يدعم_ألوان_النظام": (0, 0, "SahlUI.supportsDynamicColor"),
    "يدعم_الوان_النظام": (0, 0, "SahlUI.supportsDynamicColor"),
    "بدل_الوضع_الليلي": (0, 0, "SahlUI.toggleDarkMode"),
    "الوضع_الداكن": (0, 0, "SahlUI.isDarkMode"),
}

# دوال مكتبة 1.0 بعدد قيم مضبوط (نفس حدود المفسر في stdlib_registry)
STD_ARITY = {
    # موجة 40: مثلثات/لوغاريتمات رياضيات (نفس حدود المفسر)
    "جيب": (1, 1, "SahlRT.sin"), "جيب_تمام": (1, 1, "SahlRT.cos"),
    "ظل": (1, 1, "SahlRT.tan"), "قوس_جيب": (1, 1, "SahlRT.asin"),
    "قوس_جيب_تمام": (1, 1, "SahlRT.acos"),
    "قوس_ظل": (1, 1, "SahlRT.atan"), "قوس_ظل2": (2, 2, "SahlRT.atan2"),
    "جيب_زائدي": (1, 1, "SahlRT.sinh"),
    "جيب_تمام_زائدي": (1, 1, "SahlRT.cosh"),
    "ظل_زائدي": (1, 1, "SahlRT.tanh"),
    "لوغاريتم": (1, 2, "SahlRT.log"),
    "لوغاريتم10": (1, 1, "SahlRT.log10"),
    "لوغاريتم2": (1, 1, "SahlRT.log2"),
    "اسي": (1, 1, "SahlRT.exp"), "أسي": (1, 1, "SahlRT.exp"),
    "جذر_تكعيبي": (1, 1, "SahlRT.cbrt"), "وتر": (2, 2, "SahlRT.hypot"),
    "حول_لدرجات": (1, 1, "SahlRT.toDegrees"),
    "حول_لراديان": (1, 1, "SahlRT.toRadians"),
    "حلل_جيسون": (1, 1, "SahlStd.jsonParse"), "json_parse": (1, 1, "SahlStd.jsonParse"), "من_جيسون": (1, 1, "SahlStd.jsonParse"),
    "الى_جيسون": (1, 2, "__sahlToJsonClass"), "json_stringify": (1, 2, "SahlStd.jsonStringify"),
    "هل_جيسون": (1, 1, "SahlStd.jsonIs"), "is_json": (1, 1, "SahlStd.jsonIs"),
    "قيمة_جيسون": (2, 3, "SahlStd.jsonGet"), "json_get": (2, 3, "SahlStd.jsonGet"),
    "ابحث_بنمط": (2, 2, "SahlStd.regexSearch"), "regex_search": (2, 2, "SahlStd.regexSearch"),
    "طابق_نمط": (2, 2, "SahlStd.regexMatch"), "regex_match": (2, 2, "SahlStd.regexMatch"),
    "كل_المطابقات": (2, 2, "SahlStd.regexFindall"), "regex_findall": (2, 2, "SahlStd.regexFindall"),
    "استبدل_بنمط": (3, 4, "SahlStd.regexReplace"), "regex_replace": (3, 4, "SahlStd.regexReplace"),
    "قسم_بنمط": (2, 2, "SahlStd.regexSplit"), "regex_split": (2, 2, "SahlStd.regexSplit"),
    "بصمة": (1, 2, "SahlStd.hashText"), "hash_text": (1, 2, "SahlStd.hashText"),
    "توقيع": (2, 2, "SahlStd.hmacSign"), "hmac_sign": (2, 2, "SahlStd.hmacSign"),
    "قارن_بصمة": (2, 2, "SahlStd.hashEquals"), "hash_equals": (2, 2, "SahlStd.hashEquals"),
    "الى_اساس64": (1, 1, "SahlStd.base64Encode"), "base64_encode": (1, 1, "SahlStd.base64Encode"),
    "من_اساس64": (1, 1, "SahlStd.base64Decode"), "base64_decode": (1, 1, "SahlStd.base64Decode"),
    "رمز_عشوائي": (0, 1, "SahlStd.randomToken"), "random_token": (0, 1, "SahlStd.randomToken"),
    "معرف_فريد": (0, 0, "SahlStd.uuid"), "uuid": (0, 0, "SahlStd.uuid"),
    "ساعة": (0, 0, "SahlStd.hour"), "hour": (0, 0, "SahlStd.hour"),
    "دقيقة": (0, 0, "SahlStd.minute"), "minute": (0, 0, "SahlStd.minute"),
    "ثانية": (0, 0, "SahlStd.second"), "second": (0, 0, "SahlStd.second"),
    "طابع_زمني": (0, 0, "SahlStd.timestamp"), "timestamp": (0, 0, "SahlStd.timestamp"),
    "تاريخ_من_طابع": (1, 1, "SahlStd.fromTimestamp"), "from_timestamp": (1, 1, "SahlStd.fromTimestamp"),
    "نسق_طابع": (1, 2, "SahlStd.formatTimestamp"), "format_timestamp": (1, 2, "SahlStd.formatTimestamp"),
    "حلل_تاريخ": (1, 2, "SahlStd.parseDate"), "parse_date": (1, 2, "SahlStd.parseDate"),
    "اضف_ثواني": (2, 2, "SahlStd.addSeconds"), "add_seconds": (2, 2, "SahlStd.addSeconds"),
    "اضف_ايام_لطابع": (2, 2, "SahlStd.addDays"), "add_days": (2, 2, "SahlStd.addDays"),
    "فرق_طابعين": (2, 2, "SahlStd.timestampDiff"), "timestamp_diff": (2, 2, "SahlStd.timestampDiff"),
    "طلب_ويب": (2, 4, "SahlStd.httpRequest"), "http_request": (2, 4, "SahlStd.httpRequest"),
    "اجلب_جيسون": (1, 2, "SahlStd.httpGetJson"), "http_get_json": (1, 2, "SahlStd.httpGetJson"),
    "ارسل_جيسون": (2, 3, "SahlStd.httpPostJson"), "http_post_json": (2, 3, "SahlStd.httpPostJson"),
    "حلل_رابط": (1, 1, "SahlStd.parseUrl"), "parse_url": (1, 1, "SahlStd.parseUrl"),
    "ابن_رابط": (1, 2, "SahlStd.buildUrl"), "build_url": (1, 2, "SahlStd.buildUrl"),
    "سلسلة_استعلام": (1, 1, "SahlStd.queryString"), "query_string": (1, 1, "SahlStd.queryString"),
    "شفر_رابط": (1, 1, "SahlStd.urlEncode"), "url_encode": (1, 1, "SahlStd.urlEncode"),
    "فك_رابط": (1, 1, "SahlStd.urlDecode"), "url_decode": (1, 1, "SahlStd.urlDecode"),
    # wave7 (نفس حدود المفسر في stdlib_wave7)
    "اسم_الشهر": (1, 1, "SahlStd.monthName"), "month_name": (1, 1, "SahlStd.monthName"),
    "يوم_الاسبوع_عربي": (0, 1, "SahlStd.weekdayName"), "weekday_name": (0, 1, "SahlStd.weekdayName"),
    "تاريخ_عربي": (0, 1, "SahlStd.arabicDate"), "arabic_date": (0, 1, "SahlStd.arabicDate"),
    "وقت_عربي": (0, 1, "SahlStd.arabicTime"), "arabic_time": (0, 1, "SahlStd.arabicTime"),
    "تقويم_شهر": (2, 2, "SahlStd.monthCalendar"), "month_calendar": (2, 2, "SahlStd.monthCalendar"),
    "ايام_في_الشهر": (2, 2, "SahlStd.daysInMonth"), "days_in_month": (2, 2, "SahlStd.daysInMonth"),
    "هل_سنة_كبيسة": (1, 1, "SahlStd.isLeapYear"), "is_leap_year": (1, 1, "SahlStd.isLeapYear"),
    "اضف_شهور": (2, 2, "SahlStd.addMonths"), "add_months": (2, 2, "SahlStd.addMonths"),
    "اضف_سنين": (2, 2, "SahlStd.addYears"), "add_years": (2, 2, "SahlStd.addYears"),
    "بداية_اليوم": (0, 1, "SahlStd.startOfDay"), "start_of_day": (0, 1, "SahlStd.startOfDay"),
    "فرق_ايام_بين": (2, 2, "SahlStd.daysBetween"), "days_between": (2, 2, "SahlStd.daysBetween"),
    "حساب_العمر": (1, 2, "SahlStd.ageFrom"), "age_from": (1, 2, "SahlStd.ageFrom"),
    "تنسيق_مدة": (1, 1, "SahlStd.formatDuration"), "format_duration": (1, 1, "SahlStd.formatDuration"),
    "مدة_عربية": (1, 1, "SahlStd.arabicDuration"), "arabic_duration": (1, 1, "SahlStd.arabicDuration"),
    "اكتب_ملف": (2, 2, "SahlStd.writeFile"), "write_file": (2, 2, "SahlStd.writeFile"),
    "اقرا_ملف": (1, 2, "SahlStd.readFile"), "read_file": (1, 2, "SahlStd.readFile"),
    "ضيف_لملف": (2, 2, "SahlStd.appendFile"), "append_file": (2, 2, "SahlStd.appendFile"),
    "هل_ملف_موجود": (1, 1, "SahlStd.fileExists"), "file_exists": (1, 1, "SahlStd.fileExists"),
    "امسح_ملف": (1, 1, "SahlStd.deleteFile"), "delete_file": (1, 1, "SahlStd.deleteFile"),
    "قائمة_ملفات": (0, 1, "SahlStd.listFiles"), "list_files": (0, 1, "SahlStd.listFiles"),
    "بيانات_ملف": (1, 1, "SahlStd.fileInfo"), "file_info": (1, 1, "SahlStd.fileInfo"),
    "انشئ_مجلد": (1, 1, "SahlStd.makeDir"), "make_dir": (1, 1, "SahlStd.makeDir"),
    "انسخ_ملف": (2, 2, "SahlStd.copyFile"), "copy_file": (2, 2, "SahlStd.copyFile"),
    "انقل_ملف": (2, 2, "SahlStd.moveFile"), "move_file": (2, 2, "SahlStd.moveFile"),
    "اقرا_ملف_ثنائي": (1, 1, "SahlStd.readFileBase64"), "read_file_base64": (1, 1, "SahlStd.readFileBase64"),
    "اكتب_ملف_ثنائي": (2, 2, "SahlStd.writeFileBase64"), "write_file_base64": (2, 2, "SahlStd.writeFileBase64"),
    "مجلد_الملفات": (0, 0, "SahlStd.filesDir"), "files_dir": (0, 0, "SahlStd.filesDir"),
    "حلل_csv": (1, 2, "SahlStd.parseCsv"), "parse_csv": (1, 2, "SahlStd.parseCsv"),
    "الى_csv": (1, 2, "SahlStd.toCsv"), "to_csv": (1, 2, "SahlStd.toCsv"),
    "حلل_xml": (1, 1, "SahlStd.parseXml"), "parse_xml": (1, 1, "SahlStd.parseXml"),
    "الى_xml": (1, 1, "SahlStd.toXml"), "to_xml": (1, 1, "SahlStd.toXml"),
    "اضغط_ملفات": (2, 2, "SahlStd.zipFiles"), "zip_files": (2, 2, "SahlStd.zipFiles"),
    "فك_ضغط": (1, 2, "SahlStd.unzipFiles"), "unzip_files": (1, 2, "SahlStd.unzipFiles"),
    "قائمة_مضغوط": (1, 1, "SahlStd.zipList"), "zip_list": (1, 1, "SahlStd.zipList"),
    "اقرا_من_مضغوط": (2, 2, "SahlStd.zipRead"), "zip_read": (2, 2, "SahlStd.zipRead"),
    "بيانات_رسم": (1, 2, "SahlStd.chartData"), "chart_data": (1, 2, "SahlStd.chartData"),
    "معلومات_صورة": (1, 1, "SahlStd.imageInfo"), "image_info": (1, 1, "SahlStd.imageInfo"),
    "غير_حجم_صورة": (4, 4, "SahlStd.resizeImage"), "resize_image": (4, 4, "SahlStd.resizeImage"),
    "قص_صورة": (6, 6, "SahlStd.cropImage"), "crop_image": (6, 6, "SahlStd.cropImage"),
    "صورة_مصغرة": (3, 3, "SahlStd.thumbnailImage"), "thumbnail_image": (3, 3, "SahlStd.thumbnailImage"),
    "دور_صورة": (3, 3, "SahlStd.rotateImage"), "rotate_image": (3, 3, "SahlStd.rotateImage"),
    "انشئ_pdf": (3, 3, "SahlStd.createPdf"), "create_pdf": (3, 3, "SahlStd.createPdf"),
    "سجل_خدمة": (2, 3, "SahlStd.registerService"), "register_service": (2, 3, "SahlStd.registerService"),
    "احصل_خدمة": (1, 1, "SahlStd.getService"), "get_service": (1, 1, "SahlStd.getService"),
    "هل_خدمة": (1, 1, "SahlStd.hasService"), "has_service": (1, 1, "SahlStd.hasService"),
    "امسح_خدمة": (1, 1, "SahlStd.removeService"), "remove_service": (1, 1, "SahlStd.removeService"),
    "امسح_الخدمات": (0, 0, "SahlStd.clearServices"), "clear_services": (0, 0, "SahlStd.clearServices"),
    "خدمات_مسجلة": (0, 0, "SahlStd.listServices"), "list_services": (0, 0, "SahlStd.listServices"),
    "انشئ_مخزن": (0, 1, "SahlStd.createStore"), "create_store": (0, 1, "SahlStd.createStore"),
    "قيمة_مخزن": (2, 3, "SahlStd.storeGet"), "store_get": (2, 3, "SahlStd.storeGet"),
    "عين_مخزن": (3, 3, "SahlStd.storeSet"), "store_set": (3, 3, "SahlStd.storeSet"),
    "حدث_مخزن": (2, 2, "SahlStd.storeUpdate"), "store_update": (2, 2, "SahlStd.storeUpdate"),
    "اشترك_مخزن": (2, 2, "SahlStd.storeSubscribe"), "store_subscribe": (2, 2, "SahlStd.storeSubscribe"),
    "الغ_اشتراك_مخزن": (2, 2, "SahlStd.storeUnsubscribe"), "store_unsubscribe": (2, 2, "SahlStd.storeUnsubscribe"),
    "حالة_مخزن": (1, 1, "SahlStd.storeState"), "store_state": (1, 1, "SahlStd.storeState"),
    "صفر_مخزن": (1, 1, "SahlStd.storeReset"), "store_reset": (1, 1, "SahlStd.storeReset"),
    "حدث_رسم": (2, 3, "SahlMedia.setChartValues"),
    # ناتيف JNI + تخزين آمن (1.0)
    "ناتيف": (1, 7, "SahlNative.call"), "native_call": (1, 7, "SahlNative.call"),
    "مكتبة_ناتيف": (0, 0, "SahlNative.libraryName"),
    "native_library": (0, 0, "SahlNative.libraryName"),
    "هل_ناتيف_محمل": (0, 0, "SahlNative.loaded"),
    "native_loaded": (0, 0, "SahlNative.loaded"),
    "دوال_ناتيف": (0, 0, "SahlNative.functions"),
    "native_functions": (0, 0, "SahlNative.functions"),
    "معلومات_ناتيف": (0, 0, "SahlNative.info"),
    "native_info": (0, 0, "SahlNative.info"),
    "احفظ_آمن": (2, 2, "SahlSecure.save"), "secure_save": (2, 2, "SahlSecure.save"),
    "اقرا_آمن": (1, 2, "SahlSecure.load"), "secure_load": (1, 2, "SahlSecure.load"),
    "امسح_آمن": (1, 1, "SahlSecure.remove"), "secure_remove": (1, 1, "SahlSecure.remove"),
    # ذكاء اصطناعي + مقبس ويب (wave5) — SahlAI
    "اعداد_ذكاء": (0, 1, "SahlAI.aiConfig"), "ai_config": (0, 1, "SahlAI.aiConfig"),
    "محادثة_ذكاء": (1, 2, "SahlAI.aiChat"), "ai_chat": (1, 2, "SahlAI.aiChat"),
    "محادثة_ذكاء_متدفقة": (2, 3, "SahlAI.aiChatStream"),
    "ai_chat_stream": (2, 3, "SahlAI.aiChatStream"),
    "هل_ذكاء_جاهز": (0, 1, "SahlAI.aiReady"), "ai_ready": (0, 1, "SahlAI.aiReady"),
    "مقبس_ويب": (1, 3, "SahlAI.websocket"), "websocket": (1, 3, "SahlAI.websocket"),
    "ابعت_مقبس": (2, 2, "SahlAI.websocketSend"),
    "websocket_send": (2, 2, "SahlAI.websocketSend"),
    "استقبل_مقبس": (1, 2, "SahlAI.websocketReceive"),
    "websocket_receive": (1, 2, "SahlAI.websocketReceive"),
    "اقفل_مقبس": (1, 1, "SahlAI.websocketClose"),
    "websocket_close": (1, 1, "SahlAI.websocketClose"),
    "حالة_مقبس": (1, 1, "SahlAI.websocketStatus"),
    "websocket_status": (1, 1, "SahlAI.websocketStatus"),
    # wave8
    "أعضاء_صنف": (1, 1, "__sahlClassMembers"),
    "class_members": (1, 1, "__sahlClassMembers"),
    "دوال_صنف": (1, 1, "__sahlClassMethods"),
    "class_methods": (1, 1, "__sahlClassMethods"),
    "حقول_صنف": (1, 1, "__sahlClassFields"),
    "class_fields": (1, 1, "__sahlClassFields"),
    "معلومات_صنف": (1, 1, "__sahlClassInfo"),
    "class_info": (1, 1, "__sahlClassInfo"),
    "هل_عنده_عضو": (2, 2, "__sahlHasMember"),
    "has_member": (2, 2, "__sahlHasMember"),
    "احصل_عضو": (2, 2, "__sahlGetMemberByName"),
    "get_member": (2, 2, "__sahlGetMemberByName"),
    "عين_عضو": (3, 3, "__sahlSetMemberByName"),
    "set_member": (3, 3, "__sahlSetMemberByName"),
    "نادي_عضو": (2, 3, "__sahlCallMemberByName"),
    "call_member": (2, 3, "__sahlCallMemberByName"),
    "الى_قاموس": (1, 1, "__sahlToDict"),
    "to_dict": (1, 1, "__sahlToDict"),
    "من_قاموس": (2, 3, "__sahlFromDict"),
    "from_dict": (2, 3, "__sahlFromDict"),
    "الى_جيسون_صنف": (1, 2, "__sahlToJsonClass"),
    "to_json_class": (1, 2, "__sahlToJsonClass"),
    "من_جيسون_صنف": (2, 3, "__sahlFromJsonClass"),
    "from_json_class": (2, 3, "__sahlFromJsonClass"),
    "أخطاء_تحقق": (1, 1, "__sahlValidationErrors"),
    "validation_errors": (1, 1, "__sahlValidationErrors"),
    "هل_صالح": (1, 1, "__sahlIsValid"),
    "is_valid": (1, 1, "__sahlIsValid"),
    "تحقق_من": (1, 1, "__sahlValidateInstance"),
    "validate": (1, 1, "__sahlValidateInstance"),
    "نتيجة_نجاح": (0, 1, "SahlStd.resultOk"),
    "result_ok": (0, 1, "SahlStd.resultOk"),
    "ok_result": (0, 1, "SahlStd.resultOk"),
    "نتيجة_فشل": (1, 1, "SahlStd.resultErr"),
    "result_err": (1, 1, "SahlStd.resultErr"),
    "err_result": (1, 1, "SahlStd.resultErr"),
    "هل_ناجحة": (1, 1, "SahlStd.resultIsOk"),
    "is_ok": (1, 1, "SahlStd.resultIsOk"),
    "هل_فاشلة": (1, 1, "SahlStd.resultIsErr"),
    "is_err": (1, 1, "SahlStd.resultIsErr"),
    "قيمة_نتيجة": (1, 2, "SahlStd.resultValue"),
    "result_value": (1, 2, "SahlStd.resultValue"),
    "خطأ_نتيجة": (1, 1, "SahlStd.resultError"),
    "result_error": (1, 1, "SahlStd.resultError"),
    "حول_نتيجة": (2, 2, "SahlStd.resultMap"),
    "result_map": (2, 2, "SahlStd.resultMap"),
    "اربط_نتيجة": (2, 2, "SahlStd.resultBind"),
    "result_bind": (2, 2, "SahlStd.resultBind"),
    "نتيجة_او": (2, 2, "SahlStd.resultOr"),
    "result_or": (2, 2, "SahlStd.resultOr"),
    "فك_نتيجة": (1, 2, "SahlStd.resultUnwrap"),
    "result_unwrap": (1, 2, "SahlStd.resultUnwrap"),
    "حاول_نتيجة": (1, 1, "SahlStd.resultTry"),
    "result_try": (1, 1, "SahlStd.resultTry"),
    "منطقة_زمنية_الحالية": (0, 0, "SahlStd.currentTimezone"),
    "current_timezone": (0, 0, "SahlStd.currentTimezone"),
    "وقت_في_منطقة": (2, 2, "SahlStd.timeInZone"),
    "time_in_zone": (2, 2, "SahlStd.timeInZone"),
    "الان_في_منطقة": (1, 1, "SahlStd.nowInZone"),
    "now_in_zone": (1, 1, "SahlStd.nowInZone"),
    "نسق_في_منطقة": (2, 3, "SahlStd.formatInZone"),
    "format_in_zone": (2, 3, "SahlStd.formatInZone"),
    "حلل_تاريخ_في_منطقة": (2, 3, "SahlStd.parseDateInZone"),
    "parse_date_in_zone": (2, 3, "SahlStd.parseDateInZone"),
    "فرق_منطقة": (1, 2, "SahlStd.zoneOffset"),
    "zone_offset": (1, 2, "SahlStd.zoneOffset"),
    "مناطق_زمنية": (0, 0, "SahlStd.timezones"),
    "timezones": (0, 0, "SahlStd.timezones"),
    "تأكد": (1, 2, "SahlStd.assertTrue"),
    "assert_true": (1, 2, "SahlStd.assertTrue"),
    "assert": (1, 2, "SahlStd.assertTrue"),
    "تأكد_يساوي": (2, 3, "SahlStd.assertEqual"),
    "assert_equal": (2, 3, "SahlStd.assertEqual"),
    "تأكد_مش_يساوي": (2, 3, "SahlStd.assertNotEqual"),
    "assert_not_equal": (2, 3, "SahlStd.assertNotEqual"),
    "تأكد_قريب": (2, 3, "SahlStd.assertClose"),
    "assert_close": (2, 3, "SahlStd.assertClose"),
    "تأكد_يحتوي": (2, 3, "SahlStd.assertContains"),
    "assert_contains": (2, 3, "SahlStd.assertContains"),
    "تأكد_يرمي": (1, 2, "SahlStd.assertThrows"),
    "assert_throws": (1, 2, "SahlStd.assertThrows"),
    "اختبار": (2, 2, "SahlStd.testCase"),
    "test_case": (2, 2, "SahlStd.testCase"),
    "ملخص_اختبارات": (0, 0, "SahlStd.testSummary"),
    "test_summary": (0, 0, "SahlStd.testSummary"),
    "صفر_اختبارات": (0, 0, "SahlStd.resetTests"),
    "reset_tests": (0, 0, "SahlStd.resetTests"),
}
WAVE8_HELPERS_JAVA = '    // ---------- مساعدات wave8: انعكاس/تسلسل/تحقق ----------\n    private static final java.util.Map<String, java.util.Map<String, Object>>\n            __sahlClassMeta = new java.util.LinkedHashMap<>();\n    private static final java.util.Map<Class<?>, String> __sahlJavaClassNames =\n            new java.util.HashMap<>();\n\n    @SuppressWarnings("unchecked")\n    private static Object __sahlRegisterClassMeta(Object metaObj) {\n        java.util.Map<String, Object> meta =\n                (java.util.Map<String, Object>) metaObj;\n        String name = String.valueOf(meta.get("الاسم"));\n        __sahlClassMeta.put(name, meta);\n        if (meta.get("javaClass") instanceof Class) {\n            __sahlJavaClassNames.put((Class<?>) meta.get("javaClass"), name);\n        }\n        // قواعد @تحقق غلط بتترفض عند تسجيل الصنف (زي المفسر عند التعريف)\n        for (Object fObj : __sahlMetaList(meta, "fields")) {\n            java.util.Map<String, Object> field =\n                    (java.util.Map<String, Object>) fObj;\n            SahlStd.validationRules(field.get("annotations"));\n        }\n        return meta;\n    }\n\n    @SuppressWarnings("unchecked")\n    private static java.util.List<Object> __sahlMetaList(\n            java.util.Map<String, Object> meta, String key) {\n        Object v = meta.get(key);\n        return v instanceof java.util.List\n                ? (java.util.List<Object>) v : new java.util.ArrayList<>();\n    }\n\n    @SuppressWarnings("unchecked")\n    private static java.util.Map<String, Object> __sahlMetaOf(Object target) {\n        if (target instanceof String) {\n            java.util.Map<String, Object> meta =\n                    __sahlClassMeta.get((String) target);\n            if (meta == null)\n                throw new RuntimeException("مفيش صنف اسمه «" + target\n                        + "» — عرفه قبل الانعكاس عليه");\n            return meta;\n        }\n        if (target instanceof Class) {\n            String name = __sahlJavaClassNames.get((Class<?>) target);\n            if (name != null) return __sahlClassMeta.get(name);\n        }\n        if (target != null) {\n            Class<?> cls = target.getClass();\n            while (cls != null) {\n                String name = __sahlJavaClassNames.get(cls);\n                if (name != null) return __sahlClassMeta.get(name);\n                cls = cls.getSuperclass();\n            }\n        }\n        throw new RuntimeException("الهدف لازم يكون صنف أو نسخة أو اسم صنف، جاله «"\n                + SahlRT.typeOf(target) + "»");\n    }\n\n    private static java.util.List<java.util.Map<String, Object>>\n            __sahlMetaChain(java.util.Map<String, Object> meta) {\n        // الأب الأول، والابن يغلب عند تكرار الاسم\n        java.util.List<java.util.Map<String, Object>> chain =\n                new java.util.ArrayList<>();\n        java.util.Set<String> seen = new java.util.HashSet<>();\n        java.util.Map<String, Object> cur = meta;\n        while (cur != null && seen.add(String.valueOf(cur.get("الاسم")))) {\n            chain.add(0, cur);\n            Object parent = cur.get("parent");\n            cur = parent instanceof String\n                    ? __sahlClassMeta.get((String) parent) : null;\n        }\n        return chain;\n    }\n\n    @SuppressWarnings("unchecked")\n    private static java.util.List<Object> __sahlAllFieldMeta(\n            java.util.Map<String, Object> meta) {\n        java.util.Map<String, Object> merged = new java.util.LinkedHashMap<>();\n        for (java.util.Map<String, Object> owner : __sahlMetaChain(meta)) {\n            for (Object fObj : __sahlMetaList(owner, "fields")) {\n                java.util.Map<String, Object> field =\n                        (java.util.Map<String, Object>) fObj;\n                merged.put(String.valueOf(field.get("الاسم")), field);\n            }\n        }\n        return new java.util.ArrayList<>(merged.values());\n    }\n\n    @SuppressWarnings("unchecked")\n    private static java.util.List<Object> __sahlAllMethodMeta(\n            java.util.Map<String, Object> meta) {\n        java.util.Map<String, Object> merged = new java.util.LinkedHashMap<>();\n        // الواجهات الأول عشان تنفيذ الصنف يغلب الافتراضي\n        java.util.List<java.util.Map<String, Object>> sources =\n                new java.util.ArrayList<>();\n        for (Object ifaceName : __sahlMetaList(meta, "interfaces")) {\n            java.util.Map<String, Object> iface =\n                    __sahlClassMeta.get(String.valueOf(ifaceName));\n            if (iface != null) sources.add(iface);\n        }\n        sources.addAll(__sahlMetaChain(meta));\n        for (java.util.Map<String, Object> owner : sources) {\n            for (Object mObj : __sahlMetaList(owner, "methods")) {\n                java.util.Map<String, Object> method =\n                        (java.util.Map<String, Object>) mObj;\n                merged.put(String.valueOf(method.get("الاسم")), method);\n            }\n        }\n        return new java.util.ArrayList<>(merged.values());\n    }\n\n    private static java.util.Map<String, Object> __sahlPublicFieldMeta(\n            java.util.Map<String, Object> field) {\n        java.util.Map<String, Object> out = new java.util.LinkedHashMap<>();\n        out.put("الاسم", field.get("الاسم"));\n        out.put("name", field.get("الاسم"));\n        out.put("النوع", "حقل");\n        out.put("kind", "field");\n        out.put("المالك", field.get("owner"));\n        out.put("owner", field.get("owner"));\n        out.put("النوع_المعلن", field.get("type"));\n        out.put("type", field.get("type"));\n        out.put("ثابت", field.get("const"));\n        out.put("const", field.get("const"));\n        out.put("ليه_افتراضي", field.get("hasDefault"));\n        out.put("has_default", field.get("hasDefault"));\n        out.put("تعليقات", field.get("annotations"));\n        out.put("annotations", field.get("annotations"));\n        return out;\n    }\n\n    private static java.util.Map<String, Object> __sahlPublicMethodMeta(\n            java.util.Map<String, Object> method) {\n        java.util.Map<String, Object> out = new java.util.LinkedHashMap<>();\n        out.put("الاسم", method.get("الاسم"));\n        out.put("name", method.get("الاسم"));\n        out.put("النوع", "دالة");\n        out.put("kind", "method");\n        out.put("المالك", method.get("owner"));\n        out.put("owner", method.get("owner"));\n        out.put("معاملات", method.get("params"));\n        out.put("params", method.get("params"));\n        out.put("أنواع_المعاملات", method.get("paramTypes"));\n        out.put("نوع_الرجوع", method.get("returnType"));\n        out.put("مجرد", method.get("abstract"));\n        out.put("abstract", method.get("abstract"));\n        out.put("مشترك", method.get("static"));\n        out.put("static", method.get("static"));\n        out.put("غير_متزامن", method.get("async"));\n        out.put("تعليقات", method.get("annotations"));\n        out.put("annotations", method.get("annotations"));\n        return out;\n    }\n\n    @SuppressWarnings("unchecked")\n    private static Object __sahlClassFields(Object target) {\n        java.util.List<Object> out = new java.util.ArrayList<>();\n        for (Object fObj : __sahlAllFieldMeta(__sahlMetaOf(target)))\n            out.add(__sahlPublicFieldMeta(\n                    (java.util.Map<String, Object>) fObj));\n        return out;\n    }\n\n    @SuppressWarnings("unchecked")\n    private static Object __sahlClassMethods(Object target) {\n        java.util.List<Object> out = new java.util.ArrayList<>();\n        for (Object mObj : __sahlAllMethodMeta(__sahlMetaOf(target)))\n            out.add(__sahlPublicMethodMeta(\n                    (java.util.Map<String, Object>) mObj));\n        return out;\n    }\n\n    @SuppressWarnings("unchecked")\n    private static Object __sahlClassMembers(Object target) {\n        java.util.Map<String, Object> meta = __sahlMetaOf(target);\n        java.util.List<Object> out = new java.util.ArrayList<>();\n        out.addAll((java.util.List<Object>) __sahlClassFields(target));\n        out.addAll((java.util.List<Object>) __sahlClassMethods(target));\n        for (Object nested : __sahlMetaList(meta, "nested")) {\n            java.util.Map<String, Object> entry =\n                    new java.util.LinkedHashMap<>();\n            entry.put("الاسم", nested);\n            entry.put("name", nested);\n            entry.put("النوع", "صنف_متداخل");\n            entry.put("kind", "nested_class");\n            entry.put("المالك", meta.get("الاسم"));\n            entry.put("owner", meta.get("الاسم"));\n            java.util.Map<String, Object> child =\n                    __sahlClassMeta.get(String.valueOf(nested));\n            entry.put("تعليقات", child != null\n                    ? child.get("annotations") : new java.util.ArrayList<>());\n            out.add(entry);\n        }\n        for (Object member : __sahlMetaList(meta, "enumMembers")) {\n            java.util.Map<String, Object> entry =\n                    new java.util.LinkedHashMap<>();\n            entry.put("الاسم", member);\n            entry.put("name", member);\n            entry.put("النوع", "عضو_تعداد");\n            entry.put("kind", "enum_member");\n            entry.put("المالك", meta.get("الاسم"));\n            entry.put("owner", meta.get("الاسم"));\n            entry.put("تعليقات", new java.util.ArrayList<>());\n            out.add(entry);\n        }\n        for (Object cObj : __sahlMetaList(meta, "constants")) {\n            java.util.Map<String, Object> constant =\n                    (java.util.Map<String, Object>) cObj;\n            java.util.Map<String, Object> entry =\n                    new java.util.LinkedHashMap<>();\n            entry.put("الاسم", constant.get("الاسم"));\n            entry.put("name", constant.get("الاسم"));\n            entry.put("النوع", "ثابت");\n            entry.put("kind", "constant");\n            entry.put("المالك", meta.get("الاسم"));\n            entry.put("owner", meta.get("الاسم"));\n            entry.put("تعليقات", new java.util.ArrayList<>());\n            out.add(entry);\n        }\n        return out;\n    }\n\n    @SuppressWarnings("unchecked")\n    private static Object __sahlClassInfo(Object target) {\n        java.util.Map<String, Object> meta = __sahlMetaOf(target);\n        String kind = String.valueOf(meta.get("kind"));\n        String kindAr = kind.equals("data") ? "صنف_بيانات"\n                : kind.equals("interface") ? "واجهة"\n                : kind.equals("enum") ? "تعداد" : "صنف";\n        java.util.List<Object> fieldNames = new java.util.ArrayList<>();\n        for (Object fObj : __sahlAllFieldMeta(meta))\n            fieldNames.add(((java.util.Map<String, Object>) fObj).get("الاسم"));\n        java.util.List<Object> methodNames = new java.util.ArrayList<>();\n        for (Object mObj : __sahlAllMethodMeta(meta))\n            methodNames.add(((java.util.Map<String, Object>) mObj).get("الاسم"));\n        java.util.Map<String, Object> out = new java.util.LinkedHashMap<>();\n        out.put("الاسم", meta.get("الاسم"));\n        out.put("name", meta.get("الاسم"));\n        out.put("النوع", kindAr);\n        out.put("kind", kind);\n        out.put("الأب", meta.get("parent"));\n        out.put("parent", meta.get("parent"));\n        out.put("الواجهات", meta.get("interfaces"));\n        out.put("interfaces", meta.get("interfaces"));\n        out.put("مختوم", meta.get("sealed"));\n        out.put("sealed", meta.get("sealed"));\n        out.put("مجرد", meta.get("abstract"));\n        out.put("abstract", meta.get("abstract"));\n        out.put("معاملات_النوع", meta.get("typeParams"));\n        out.put("حقول", fieldNames);\n        out.put("fields", fieldNames);\n        out.put("دوال", methodNames);\n        out.put("methods", methodNames);\n        java.util.List<Object> staticNames = new java.util.ArrayList<>();\n        for (java.util.Map<String, Object> owner : __sahlMetaChain(meta))\n            for (Object sf : __sahlMetaList(owner, "staticFields"))\n                if (!staticNames.contains(sf)) staticNames.add(sf);\n        for (Object mObj : __sahlAllMethodMeta(meta)) {\n            java.util.Map<String, Object> mm =\n                    (java.util.Map<String, Object>) mObj;\n            if (Boolean.TRUE.equals(mm.get("static"))\n                    && !staticNames.contains(mm.get("الاسم")))\n                staticNames.add(mm.get("الاسم"));\n        }\n        out.put("مشتركة", staticNames);\n        out.put("static_members", staticNames);\n        out.put("متداخلة", meta.get("nested"));\n        out.put("nested", meta.get("nested"));\n        out.put("أعضاء_تعداد", meta.get("enumMembers"));\n        out.put("تعليقات", meta.get("annotations"));\n        out.put("annotations", meta.get("annotations"));\n        return out;\n    }\n\n    @SuppressWarnings("unchecked")\n    private static boolean __sahlHasMember(Object target, Object name) {\n        for (Object mObj : (java.util.List<Object>)\n                __sahlClassMembers(target)) {\n            if (SahlRT.eq(((java.util.Map<String, Object>) mObj).get("الاسم"),\n                    name)) return true;\n        }\n        return false;\n    }\n\n    @SuppressWarnings("unchecked")\n    private static java.util.Map<String, Object> __sahlFieldMetaByName(\n            java.util.Map<String, Object> meta, String name) {\n        for (Object fObj : __sahlAllFieldMeta(meta)) {\n            java.util.Map<String, Object> field =\n                    (java.util.Map<String, Object>) fObj;\n            if (name.equals(field.get("الاسم"))) return field;\n        }\n        return null;\n    }\n\n    @SuppressWarnings("unchecked")\n    private static java.util.Map<String, Object> __sahlMethodMetaByName(\n            java.util.Map<String, Object> meta, String name) {\n        for (Object mObj : __sahlAllMethodMeta(meta)) {\n            java.util.Map<String, Object> method =\n                    (java.util.Map<String, Object>) mObj;\n            if (name.equals(method.get("الاسم"))) return method;\n        }\n        return null;\n    }\n\n    private static Object __sahlValidateFieldValue(Object instance,\n                                                   String fieldName,\n                                                   Object value) {\n        java.util.Map<String, Object> meta;\n        try {\n            meta = __sahlMetaOf(instance);\n        } catch (RuntimeException e) {\n            return value;\n        }\n        java.util.Map<String, Object> field =\n                __sahlFieldMetaByName(meta, fieldName);\n        if (field == null) return value;\n        return SahlStd.validateValue(value, fieldName,\n                field.get("annotations"));\n    }\n\n    private static Object __sahlGetMemberByName(Object instance, Object nameObj) {\n        String name = SahlRT.text(nameObj);\n        java.util.Map<String, Object> meta = __sahlMetaOf(instance);\n        java.util.Map<String, Object> field =\n                __sahlFieldMetaByName(meta, name);\n        if (field != null) {\n            try {\n                java.lang.reflect.Field f = instance.getClass()\n                        .getDeclaredField(String.valueOf(field.get("java")));\n                f.setAccessible(true);\n                return f.get(instance);\n            } catch (Exception e) {\n                // حقل موروث: دور في الأسلاف\n                Class<?> cls = instance.getClass().getSuperclass();\n                while (cls != null) {\n                    try {\n                        java.lang.reflect.Field f = cls.getDeclaredField(\n                                String.valueOf(field.get("java")));\n                        f.setAccessible(true);\n                        return f.get(instance);\n                    } catch (Exception ignored) {\n                        cls = cls.getSuperclass();\n                    }\n                }\n                throw new RuntimeException("مش قادر أقرا الحقل «" + name + "»");\n            }\n        }\n        java.util.Map<String, Object> method =\n                __sahlMethodMetaByName(meta, name);\n        if (method != null) {\n            String javaName = String.valueOf(method.get("java"));\n            return (SahlRT.SahlFn) (args) ->\n                    __sahlCallMethod(instance, javaName, args);\n        }\n        throw new RuntimeException("الصنف «" + meta.get("الاسم")\n                + "» مفيهوش «" + name + "»");\n    }\n\n    private static Object __sahlSetMemberByName(Object instance, Object nameObj,\n                                                Object value) {\n        String name = SahlRT.text(nameObj);\n        java.util.Map<String, Object> meta = __sahlMetaOf(instance);\n        java.util.Map<String, Object> field =\n                __sahlFieldMetaByName(meta, name);\n        if (field == null)\n            throw new RuntimeException("الصنف «" + meta.get("الاسم")\n                    + "» مفيهوش حقل «" + name + "»");\n        if (Boolean.TRUE.equals(field.get("const")))\n            throw new RuntimeException("«" + name + "» ثابت في «"\n                    + meta.get("الاسم") + "» ماينفعش يتغير");\n        Object checked = value;\n        if (field.get("type") instanceof String)\n            checked = __sahlCheckType(checked,\n                    String.valueOf(field.get("type")));\n        checked = SahlStd.validateValue(checked, name,\n                field.get("annotations"));\n        __sahlSetJavaField(instance, String.valueOf(field.get("java")),\n                checked);\n        return checked;\n    }\n\n    private static void __sahlSetJavaField(Object instance, String javaName,\n                                           Object value) {\n        Class<?> cls = instance.getClass();\n        while (cls != null) {\n            try {\n                java.lang.reflect.Field f = cls.getDeclaredField(javaName);\n                f.setAccessible(true);\n                f.set(instance, value);\n                return;\n            } catch (NoSuchFieldException e) {\n                cls = cls.getSuperclass();\n            } catch (Exception e) {\n                throw new RuntimeException("مش قادر أعين الحقل: "\n                        + e.getMessage());\n            }\n        }\n        throw new RuntimeException("مش قادر أعين الحقل «" + javaName + "»");\n    }\n\n    private static Object __sahlSetValidated(Object target, Object key,\n                                             Object value) {\n        if (target != null && key instanceof String\n                && !(target instanceof java.util.Map)\n                && !(target instanceof java.util.List)\n                && !(target instanceof String)) {\n            try {\n                java.util.Map<String, Object> meta = __sahlMetaOf(target);\n                if (__sahlFieldMetaByName(meta, (String) key) != null)\n                    return __sahlSetMemberByName(target, key, value);\n            } catch (RuntimeException e) {\n                if (e.getMessage() != null\n                        && (e.getMessage().startsWith("تحقق فشل")\n                                || e.getMessage().startsWith("النوع غلط")\n                                || e.getMessage().contains("ثابت في")))\n                    throw e;\n            }\n        }\n        SahlRT.set(target, key, value);\n        return value;\n    }\n\n    private static Object __sahlCallMemberByName(Object instance,\n                                                 Object nameObj,\n                                                 Object... rest) {\n        String name = SahlRT.text(nameObj);\n        java.util.Map<String, Object> meta = __sahlMetaOf(instance);\n        java.util.Map<String, Object> method =\n                __sahlMethodMetaByName(meta, name);\n        if (method == null)\n            throw new RuntimeException("الصنف «" + meta.get("الاسم")\n                    + "» مفيهوش دالة «" + name + "»");\n        Object[] callArgs = new Object[0];\n        if (rest.length > 0 && rest[0] != null) {\n            if (!(rest[0] instanceof java.util.List))\n                throw new RuntimeException("«نادي_عضو» القيم لازم تكون قائمة: "\n                        + "نادي_عضو(نسخة، \\"دالة\\"، [قيم])");\n            callArgs = ((java.util.List<?>) rest[0]).toArray();\n        }\n        return __sahlCallMethod(instance,\n                String.valueOf(method.get("java")), callArgs);\n    }\n\n    @SuppressWarnings("unchecked")\n    private static Object __sahlValidationErrors(Object instance) {\n        java.util.Map<String, Object> meta = __sahlMetaOf(instance);\n        java.util.List<Object> errors = new java.util.ArrayList<>();\n        for (Object fObj : __sahlAllFieldMeta(meta)) {\n            java.util.Map<String, Object> field =\n                    (java.util.Map<String, Object>) fObj;\n            Object value = __sahlGetMemberByName(instance, field.get("الاسم"));\n            errors.addAll(SahlStd.validationErrors(value,\n                    String.valueOf(field.get("الاسم")),\n                    field.get("annotations")));\n        }\n        return errors;\n    }\n\n    private static Object __sahlIsValid(Object instance) {\n        return ((java.util.List<?>) __sahlValidationErrors(instance)).isEmpty();\n    }\n\n    private static Object __sahlValidateInstance(Object instance) {\n        java.util.List<?> errors =\n                (java.util.List<?>) __sahlValidationErrors(instance);\n        if (!errors.isEmpty()) {\n            StringBuilder sb = new StringBuilder("تحقق فشل: ");\n            for (int i = 0; i < errors.size(); i++) {\n                if (i > 0) sb.append("؛ ");\n                sb.append(errors.get(i));\n            }\n            throw new RuntimeException(sb.toString());\n        }\n        return instance;\n    }\n\n    // ----- تسلسل تلقائي -----\n    private static Object __sahlToDict(Object value) {\n        return __sahlToDictInner(value,\n                java.util.Collections.newSetFromMap(\n                        new java.util.IdentityHashMap<>()));\n    }\n\n    @SuppressWarnings("unchecked")\n    private static Object __sahlToDictInner(Object value,\n                                            java.util.Set<Object> seen) {\n        if (value == null || value instanceof Boolean\n                || value instanceof Number || value instanceof String)\n            return value;\n        if (!seen.add(value))\n            throw new RuntimeException(\n                    "قيمة بتشير لنفسها ماينفعش تتسلسل لقاموس/جيسون");\n        try {\n            if (SahlStd.isResultValue(value)) {\n                java.util.Map<String, Object> r =\n                        (java.util.Map<String, Object>) value;\n                boolean ok = Boolean.TRUE.equals(r.get("ناجح"));\n                java.util.Map<String, Object> out =\n                        new java.util.LinkedHashMap<>();\n                out.put("ناجح", ok);\n                out.put(ok ? "القيمة" : "الخطأ", __sahlToDictInner(\n                        r.get(ok ? "القيمة" : "الخطأ"), seen));\n                return out;\n            }\n            if (value instanceof java.util.List) {\n                java.util.List<Object> out = new java.util.ArrayList<>();\n                for (Object item : (java.util.List<?>) value)\n                    out.add(__sahlToDictInner(item, seen));\n                return out;\n            }\n            if (value instanceof java.util.Map) {\n                java.util.Map<String, Object> out =\n                        new java.util.LinkedHashMap<>();\n                for (java.util.Map.Entry<?, ?> e\n                        : ((java.util.Map<?, ?>) value).entrySet()) {\n                    String key = SahlRT.text(e.getKey());\n                    if (key.startsWith("__")) continue;\n                    out.put(key, __sahlToDictInner(e.getValue(), seen));\n                }\n                return out;\n            }\n            if (value instanceof Enum) {\n                try {\n                    return value.getClass().getField("__sahlName").get(value);\n                } catch (Exception ignored) {\n                    return ((Enum<?>) value).name();\n                }\n            }\n            java.util.Map<String, Object> meta = __sahlMetaOf(value);\n            java.util.Map<String, Object> out =\n                    new java.util.LinkedHashMap<>();\n            for (Object fObj : __sahlAllFieldMeta(meta)) {\n                java.util.Map<String, Object> field =\n                        (java.util.Map<String, Object>) fObj;\n                out.put(String.valueOf(field.get("الاسم")),\n                        __sahlToDictInner(__sahlGetMemberByName(\n                                value, field.get("الاسم")), seen));\n            }\n            return out;\n        } finally {\n            seen.remove(value);\n        }\n    }\n\n    private static Object __sahlToJsonClass(Object value, Object... rest) {\n        boolean pretty = rest.length > 0 && SahlRT.truthy(rest[0]);\n        return SahlStd.jsonStringify(__sahlToDict(value), pretty);\n    }\n\n    private static Object __sahlConvertValue(Object value, String hint,\n                                             String path, boolean strict) {\n        if (hint == null) return value;\n        String base = __sahlTypeBase(hint);\n        boolean nullable = hint.trim().endsWith("؟")\n                || hint.trim().endsWith("?");\n        if (value == null) {\n            if (nullable || base.equals("اي") || base.equals("أي")\n                    || base.equals("عنصر") || base.equals("any")\n                    || base.equals("فاضي")) return null;\n            throw new RuntimeException("«" + path + "» مستني «" + hint\n                    + "» بس جاله فاضي في القاموس");\n        }\n        if (base.equals("اي") || base.equals("أي") || base.equals("عنصر")\n                || base.equals("any")) return value;\n        if (base.equals("نتيجة") || base.equals("result")) {\n            Object result;\n            if (SahlStd.isResultValue(value)) {\n                result = value;\n            } else if (value instanceof java.util.Map\n                    && ((java.util.Map<?, ?>) value).containsKey("ناجح")) {\n                java.util.Map<?, ?> map = (java.util.Map<?, ?>) value;\n                result = SahlRT.truthy(map.get("ناجح"))\n                        ? SahlStd.resultOk(map.get("القيمة"))\n                        : SahlStd.resultErr(map.get("الخطأ"));\n            } else {\n                throw new RuntimeException("«" + path\n                        + "» مستني نتيجة (قاموس ناجح/قيمة) بس جاله «"\n                        + SahlRT.text(value) + "»");\n            }\n            String arg = __sahlTypeArg(hint, 0);\n            if (arg != null && Boolean.TRUE.equals(\n                    ((java.util.Map<?, ?>) result).get("ناجح"))) {\n                return SahlStd.resultOk(__sahlConvertValue(\n                        ((java.util.Map<?, ?>) result).get("القيمة"),\n                        arg, path, strict));\n            }\n            return result;\n        }\n        if (base.equals("رقم") || base.equals("number")) {\n            if (!(value instanceof Number) || value instanceof Boolean)\n                throw new RuntimeException("«" + path + "» مستني «" + hint\n                        + "» بس جاله «" + SahlRT.typeOf(value) + "» في القاموس");\n            return value;\n        }\n        if (base.equals("نص") || base.equals("string")) {\n            if (!(value instanceof String))\n                throw new RuntimeException("«" + path + "» مستني «" + hint\n                        + "» بس جاله «" + SahlRT.typeOf(value) + "» في القاموس");\n            return value;\n        }\n        if (base.equals("منطقي") || base.equals("bool")) {\n            if (!(value instanceof Boolean))\n                throw new RuntimeException("«" + path + "» مستني «" + hint\n                        + "» بس جاله «" + SahlRT.typeOf(value) + "» في القاموس");\n            return value;\n        }\n        if (base.equals("قائمة") || base.equals("list")) {\n            if (!(value instanceof java.util.List))\n                throw new RuntimeException("«" + path\n                        + "» مستني قائمة بس جاله «" + SahlRT.typeOf(value)\n                        + "» في القاموس");\n            String arg = __sahlTypeArg(hint, 0);\n            java.util.List<Object> out = new java.util.ArrayList<>();\n            int i = 0;\n            for (Object item : (java.util.List<?>) value) {\n                out.add(arg != null ? __sahlConvertValue(\n                        item, arg, path + "[" + i + "]", strict) : item);\n                i++;\n            }\n            return out;\n        }\n        if (base.equals("قاموس") || base.equals("dict")) {\n            if (!(value instanceof java.util.Map))\n                throw new RuntimeException("«" + path\n                        + "» مستني قاموس بس جاله «" + SahlRT.typeOf(value)\n                        + "» في القاموس");\n            String arg = __sahlTypeArg(hint, 1);\n            java.util.Map<String, Object> out =\n                    new java.util.LinkedHashMap<>();\n            for (java.util.Map.Entry<?, ?> e\n                    : ((java.util.Map<?, ?>) value).entrySet()) {\n                out.put(SahlRT.text(e.getKey()), arg != null\n                        ? __sahlConvertValue(e.getValue(), arg,\n                                path + "." + e.getKey(), strict)\n                        : e.getValue());\n            }\n            return out;\n        }\n        java.util.Map<String, Object> meta = __sahlClassMeta.get(base);\n        if (meta != null) {\n            if ("enum".equals(meta.get("kind"))) {\n                Class<?> javaClass = (Class<?>) meta.get("javaClass");\n                Object[] constants = javaClass.getEnumConstants();\n                if (constants != null) {\n                    for (Object constant : constants) {\n                        try {\n                            Object memberName = javaClass\n                                    .getField("__sahlName").get(constant);\n                            Object memberValue = javaClass\n                                    .getField("__sahlValue").get(constant);\n                            if (SahlRT.eq(memberName, value)\n                                    || SahlRT.eq(memberValue, value))\n                                return constant;\n                        } catch (Exception ignored) { }\n                    }\n                }\n                throw new RuntimeException("«" + path\n                        + "» مستني عضو من التعداد «" + base + "» بس جاله «"\n                        + SahlRT.text(value) + "»");\n            }\n            if (value instanceof java.util.Map)\n                return __sahlFromDictMeta(meta, value, strict, path);\n            Class<?> javaClass = (Class<?>) meta.get("javaClass");\n            if (javaClass != null && javaClass.isInstance(value))\n                return value;\n            throw new RuntimeException("«" + path + "» مستني «" + base\n                    + "» (قاموس حقوله) بس جاله «" + SahlRT.typeOf(value)\n                    + "» في القاموس");\n        }\n        return value;\n    }\n\n    @SuppressWarnings("unchecked")\n    private static Object __sahlFromDictMeta(\n            java.util.Map<String, Object> meta, Object data,\n            boolean strict, String path) {\n        String kind = String.valueOf(meta.get("kind"));\n        if (kind.equals("interface") || kind.equals("enum"))\n            throw new RuntimeException("من_قاموس بيشتغل على صنف_بيانات/صنف، مش "\n                    + (kind.equals("interface") ? "واجهة" : "تعداد")\n                    + " «" + meta.get("الاسم") + "»");\n        if (Boolean.TRUE.equals(meta.get("sealed"))\n                || Boolean.TRUE.equals(meta.get("abstract")))\n            throw new RuntimeException("«" + meta.get("الاسم") + "» "\n                    + (Boolean.TRUE.equals(meta.get("sealed"))\n                            ? "مختوم" : "مجرد")\n                    + " ماينفعش يتبني من قاموس مباشرة — استخدم صنف ابن خرساني");\n        if (!(data instanceof java.util.Map))\n            throw new RuntimeException("من_قاموس مستني قاموس حقول «"\n                    + meta.get("الاسم") + "»، جاله «"\n                    + SahlRT.typeOf(data) + "»");\n        java.util.Map<String, Object> map =\n                (java.util.Map<String, Object>) data;\n        java.util.List<Object> fields = __sahlAllFieldMeta(meta);\n        java.util.Set<String> names = new java.util.HashSet<>();\n        for (Object fObj : fields)\n            names.add(String.valueOf(\n                    ((java.util.Map<String, Object>) fObj).get("الاسم")));\n        if (strict) {\n            java.util.List<String> unknown = new java.util.ArrayList<>();\n            for (String key : map.keySet())\n                if (!names.contains(key)) unknown.add(key);\n            if (!unknown.isEmpty())\n                throw new RuntimeException("مفاتيح مش معروفة في قاموس «"\n                        + meta.get("الاسم") + "»: "\n                        + String.join("، ", unknown) + " — الحقول: "\n                        + String.join("، ", names)\n                        + " (ابعت غلط كقيمة تالتة للتجاهل)");\n        }\n        java.util.List<Object> values = new java.util.ArrayList<>();\n        for (Object fObj : fields) {\n            java.util.Map<String, Object> field =\n                    (java.util.Map<String, Object>) fObj;\n            String fname = String.valueOf(field.get("الاسم"));\n            Object value;\n            if (map.containsKey(fname)) {\n                String type = field.get("type") instanceof String\n                        ? (String) field.get("type") : null;\n                value = __sahlConvertValue(map.get(fname), type,\n                        path + "." + fname, strict);\n            } else if (Boolean.TRUE.equals(field.get("hasDefault"))) {\n                Object defaultFn = field.get("defaultFn");\n                value = defaultFn != null\n                        ? SahlRT.callFn(defaultFn) : null;\n            } else {\n                throw new RuntimeException("حقل إجباري ناقص في قاموس «"\n                        + meta.get("الاسم") + "»: «" + fname + "»");\n            }\n            if (field.get("type") instanceof String)\n                value = __sahlCheckType(value,\n                        String.valueOf(field.get("type")));\n            value = SahlStd.validateValue(value, fname,\n                    field.get("annotations"));\n            values.add(value);\n        }\n        Class<?> javaClass = (Class<?> ) meta.get("javaClass");\n        Object instance;\n        try {\n            if (kind.equals("data")) {\n                Class<?>[] types = new Class<?>[values.size()];\n                java.util.Arrays.fill(types, Object.class);\n                instance = javaClass.getDeclaredConstructor(types)\n                        .newInstance(values.toArray());\n            } else {\n                // صنف عادي: منشئ من غير معاملات أو بمعاملات بعدد الحقول\n                java.lang.reflect.Constructor<?> ctor = null;\n                for (java.lang.reflect.Constructor<?> candidate\n                        : javaClass.getDeclaredConstructors()) {\n                    if (candidate.getParameterCount() == 0\n                            || candidate.getParameterCount() == values.size()) {\n                        ctor = candidate;\n                        break;\n                    }\n                }\n                if (ctor == null)\n                    throw new RuntimeException("من_قاموس في APK لصنف عادي «"\n                            + meta.get("الاسم")\n                            + "» محتاج انشئ من غير معاملات أو بمعاملات "\n                            + "بعدد حقوله — صنف_بيانات بيشتغل دايماً");\n                ctor.setAccessible(true);\n                instance = ctor.getParameterCount() == 0\n                        ? ctor.newInstance()\n                        : ctor.newInstance(values.toArray());\n                for (int i = 0; i < fields.size(); i++) {\n                    java.util.Map<String, Object> field =\n                            (java.util.Map<String, Object>) fields.get(i);\n                    __sahlSetJavaField(instance,\n                            String.valueOf(field.get("java")), values.get(i));\n                }\n            }\n        } catch (java.lang.reflect.InvocationTargetException e) {\n            Throwable cause = e.getCause() != null ? e.getCause() : e;\n            if (cause instanceof RuntimeException)\n                throw (RuntimeException) cause;\n            throw new RuntimeException(String.valueOf(cause.getMessage()));\n        } catch (RuntimeException e) {\n            throw e;\n        } catch (Exception e) {\n            throw new RuntimeException("مش قادر أبني «" + meta.get("الاسم")\n                    + "» من قاموس: " + e.getMessage());\n        }\n        return instance;\n    }\n\n    private static Object __sahlFromDict(Object target, Object data,\n                                        Object... rest) {\n        boolean strict = rest.length == 0 || SahlRT.truthy(rest[0]);\n        java.util.Map<String, Object> meta = __sahlMetaOf(target);\n        return __sahlFromDictMeta(meta, data, strict,\n                String.valueOf(meta.get("الاسم")));\n    }\n\n    private static Object __sahlFromJsonClass(Object target, Object text,\n                                              Object... rest) {\n        if (!(text instanceof String))\n            throw new RuntimeException("«من_جيسون_صنف» مستنية نص جيسون");\n        Object data = SahlStd.jsonParse(text);\n        boolean strict = rest.length == 0 || SahlRT.truthy(rest[0]);\n        java.util.Map<String, Object> meta = __sahlMetaOf(target);\n        return __sahlFromDictMeta(meta, data, strict,\n                String.valueOf(meta.get("الاسم")));\n    }\n\n'

# معاملات wave8 المسماة (نفس أسماء المفسر)
WAVE8_PARAMS = {
    "أعضاء_صنف": ["هدف"], "class_members": ["target"],
    "دوال_صنف": ["هدف"], "class_methods": ["target"],
    "حقول_صنف": ["هدف"], "class_fields": ["target"],
    "معلومات_صنف": ["هدف"], "class_info": ["target"],
    "هل_عنده_عضو": ["هدف", "اسم"], "has_member": ["target", "name"],
    "احصل_عضو": ["نسخة", "اسم"], "get_member": ["instance", "name"],
    "عين_عضو": ["نسخة", "اسم", "قيمة"],
    "set_member": ["instance", "name", "value"],
    "نادي_عضو": ["نسخة", "اسم", "قيم"],
    "call_member": ["instance", "name", "args"],
    "الى_قاموس": ["قيمة"], "to_dict": ["value"],
    "من_قاموس": ["صنف", "بيانات", "صارم"],
    "from_dict": ["cls", "data", "strict"],
    "الى_جيسون_صنف": ["قيمة", "جميل"], "to_json_class": ["value", "pretty"],
    "من_جيسون_صنف": ["صنف", "نص", "صارم"],
    "from_json_class": ["cls", "text", "strict"],
    "أخطاء_تحقق": ["نسخة"], "validation_errors": ["instance"],
    "هل_صالح": ["نسخة"], "is_valid": ["instance"],
    "تحقق_من": ["نسخة"], "validate": ["instance"],
    "نتيجة_نجاح": ["قيمة"], "result_ok": ["value"], "ok_result": ["value"],
    "نتيجة_فشل": ["خطأ"], "result_err": ["error"], "err_result": ["error"],
    "هل_ناجحة": ["نتيجة"], "is_ok": ["result"],
    "هل_فاشلة": ["نتيجة"], "is_err": ["result"],
    "قيمة_نتيجة": ["نتيجة", "بديل"], "result_value": ["result", "default"],
    "خطأ_نتيجة": ["نتيجة"], "result_error": ["result"],
    "حول_نتيجة": ["نتيجة", "دالة"], "result_map": ["result", "fn"],
    "اربط_نتيجة": ["نتيجة", "دالة"], "result_bind": ["result", "fn"],
    "نتيجة_او": ["نتيجة", "بديل"], "result_or": ["result", "default"],
    "فك_نتيجة": ["نتيجة", "رسالة"], "result_unwrap": ["result", "message"],
    "حاول_نتيجة": ["دالة"], "result_try": ["fn"],
    "منطقة_زمنية_الحالية": [], "current_timezone": [],
    "وقت_في_منطقة": ["طابع", "منطقة"], "time_in_zone": ["timestamp", "zone"],
    "الان_في_منطقة": ["منطقة"], "now_in_zone": ["zone"],
    "نسق_في_منطقة": ["طابع", "منطقة", "صيغة"],
    "format_in_zone": ["timestamp", "zone", "pattern"],
    "حلل_تاريخ_في_منطقة": ["نص", "منطقة", "صيغة"],
    "parse_date_in_zone": ["text", "zone", "pattern"],
    "فرق_منطقة": ["منطقة", "طابع"], "zone_offset": ["zone", "timestamp"],
    "مناطق_زمنية": [], "timezones": [],
    "تأكد": ["شرط", "رسالة"], "assert_true": ["condition", "message"],
    "assert": ["condition", "message"],
    "تأكد_يساوي": ["فعلي", "متوقع", "رسالة"],
    "assert_equal": ["actual", "expected", "message"],
    "تأكد_مش_يساوي": ["فعلي", "متوقع", "رسالة"],
    "assert_not_equal": ["actual", "expected", "message"],
    "تأكد_قريب": ["فعلي", "متوقع", "سماحية"],
    "assert_close": ["actual", "expected", "tolerance"],
    "تأكد_يحتوي": ["مجموعة", "عنصر", "رسالة"],
    "assert_contains": ["collection", "item", "message"],
    "تأكد_يرمي": ["دالة", "جزء"], "assert_throws": ["fn", "part"],
    "اختبار": ["اسم", "دالة"], "test_case": ["name", "fn"],
    "ملخص_اختبارات": [], "test_summary": [],
    "صفر_اختبارات": [], "reset_tests": [],
}
# أول قيمة فيها ممكن تكون اسم صنف كقيمة (بيتحول لنص في Java)
WAVE8_CLASS_TARGET = {
    "أعضاء_صنف", "class_members", "دوال_صنف", "class_methods",
    "حقول_صنف", "class_fields", "معلومات_صنف", "class_info",
    "هل_عنده_عضو", "has_member", "من_قاموس", "from_dict",
    "من_جيسون_صنف", "from_json_class",
}


# دوال أندرويد متقدمة (wave4) بعدد قيم مضبوط — SahlAndroid
ANDROID_ARITY = {
    "خدمة_خلفية": (0, 3, "SahlAndroid.foregroundService"),
    "foreground_service": (0, 3, "SahlAndroid.foregroundService"),
    "اوقف_خدمة_خلفية": (0, 0, "SahlAndroid.stopForegroundService"),
    "اوقف_الخدمة": (0, 0, "SahlAndroid.stopForegroundService"),
    "خدمة_شغالة": (0, 0, "SahlAndroid.foregroundRunning"),
    "عمل_مجدول": (1, 5, "SahlAndroid.scheduleWork"),
    "schedule_work": (1, 5, "SahlAndroid.scheduleWork"),
    "عمل_دوري": (2, 5, "SahlAndroid.periodicWork"),
    "periodic_work": (2, 5, "SahlAndroid.periodicWork"),
    "الغ_عمل": (1, 1, "SahlAndroid.cancelWork"),
    "اعمال_مجدولة": (0, 0, "SahlAndroid.scheduledWork"),
    "اشعار_غني": (1, 3, "SahlAndroid.richNotify"),
    "rich_notify": (1, 3, "SahlAndroid.richNotify"),
    "الغ_اشعار": (1, 1, "SahlAndroid.cancelNotify"),
    "عند_اجراء_اشعار": (1, 1, "SahlAndroid.onNotifyAction"),
    "عند_رابط": (1, 1, "SahlAndroid.onDeepLink"),
    "on_deep_link": (1, 1, "SahlAndroid.onDeepLink"),
    "رابط_عميق": (1, 4, "SahlAndroid.deepLink"),
    "deep_link": (1, 4, "SahlAndroid.deepLink"),
    "رابط_الوارد": (0, 0, "SahlAndroid.incomingLink"),
    "عند_مشاركة": (1, 1, "SahlAndroid.onShare"),
    "on_share": (1, 1, "SahlAndroid.onShare"),
    "مشاركة_واردة": (0, 0, "SahlAndroid.incomingShare"),
    "حدث_ويدجت": (1, 2, "SahlAndroid.updateWidget"),
    "update_widget": (1, 2, "SahlAndroid.updateWidget"),
    "بصمة_حيوية": (0, 3, "SahlAndroid.biometric"),
    "biometric": (0, 3, "SahlAndroid.biometric"),
    "بصمة_متاحة": (0, 0, "SahlAndroid.biometricAvailable"),
    "حالة_البصمة": (0, 0, "SahlAndroid.biometricStatus"),
    "انسخ": (1, 2, "SahlAndroid.copy"),
    "الصق": (0, 0, "SahlAndroid.paste"),
    "paste": (0, 0, "SahlAndroid.paste"),
    "حافظة": (0, 0, "SahlAndroid.paste"),
    "فيه_حافظة": (0, 0, "SahlAndroid.hasClipboard"),
    "اختر_ملف": (0, 2, "SahlAndroid.pickFile"),
    "اختر_ملفات": (0, 2, "SahlAndroid.pickFiles"),
    "اختر_صورة": (0, 1, "SahlAndroid.pickImage"),
    "انشئ_ملف": (1, 4, "SahlAndroid.createFile"),
    "احفظ_ملف_باسم": (1, 4, "SahlAndroid.createFile"),
    "اقرا_ملف_رابط": (1, 2, "SahlAndroid.readUri"),
    "اكتب_ملف_رابط": (2, 2, "SahlAndroid.writeUri"),
    "معلومات_ملف": (1, 1, "SahlAndroid.fileInfo"),
    "اذن_ملف_دائم": (1, 1, "SahlAndroid.persistUri"),
    "شارك_ملف": (1, 2, "SahlAndroid.shareFile"),
    # موقع GPS حقيقي + ترجمة (موجة 6) — SahlLocation/SahlI18n
    "موقعي": (1, 2, "SahlLocation.myLocation"),
    "my_location": (1, 2, "SahlLocation.myLocation"),
    "تابع_موقعي": (1, 2, "SahlLocation.watchLocation"),
    "watch_location": (1, 2, "SahlLocation.watchLocation"),
    "اوقف_الموقع": (0, 0, "SahlLocation.stopLocation"),
    "stop_location": (0, 0, "SahlLocation.stopLocation"),
    "اذن_الموقع": (0, 0, "SahlLocation.locationPermission"),
    "location_permission": (0, 0, "SahlLocation.locationPermission"),
    "مركز_خريطة": (3, 4, "SahlMedia.recenterMap"),
    "recenter_map": (3, 4, "SahlMedia.recenterMap"),
    "ترجمة": (1, 2, "SahlI18n.tr"),
    "translate": (1, 2, "SahlI18n.tr"),
    "بدل_اللغة": (1, 1, "SahlI18n.setLocale"),
    "set_locale": (1, 1, "SahlI18n.setLocale"),
    "اللغة_الحالية": (0, 0, "SahlI18n.locale"),
    "current_locale": (0, 0, "SahlI18n.locale"),
}

# موجة 1.1 أندرويد متقدم (VPN/عمل محفوظ/فوترة/نداء ثنائي)
ANDROID_ARITY.update(WAVE11_ANDROID_ARITY)
ANDROID_ARITY.update(WAVE12_ANDROID_ARITY)
ANDROID_ARITY.update(WAVE12_ARITY)
ANDROID_ARITY.update(WAVE16_ARITY)
ANDROID_ARITY.update(WAVE18_ARITY)
ANDROID_ARITY.update(WAVE20_ARITY)
ANDROID_ARITY.update(WAVE21_ARITY)
ANDROID_ARITY.update(WAVE22_ARITY)
ANDROID_ARITY.update(WAVE23_ARITY)
ANDROID_ARITY.update(WAVE26_ARITY)
ANDROID_ARITY.update(WAVE27_ARITY)
ANDROID_ARITY.update(WAVE37_ARITY)
ANDROID_ARITY.update(WAVE38_ARITY)
ANDROID_ARITY.update(WAVE39_ARITY)
ANDROID_ARITY.update(WAVE40_ARITY)
ANDROID_ARITY.update(WAVE41_ARITY)
ANDROID_ARITY.update(WAVE42_ARITY)
ANDROID_ARITY.update(WAVE43_ARITY)
ANDROID_ARITY.update(WAVE_S_ARITY)
ANDROID_ARITY.update(WAVE_E_ARITY)
ANDROID_ARITY.update(WAVE_G_ARITY)
ANDROID_ARITY.update(WAVE_J_ARITY)
ANDROID_ARITY.update(WAVE_P_ARITY)
ANDROID_ARITY.update(WAVE_V_ARITY)
ANDROID_ARITY.update(WAVE_Y_ARITY)
ANDROID_ARITY.update(WAVE_AB_ARITY)
ANDROID_ARITY.update(WAVE_AE_ARITY)
ANDROID_ARITY.update(WAVE_AH_ARITY)
ANDROID_ARITY.update(WAVE_AK_ARITY)
ANDROID_ARITY.update(WAVE_AN_ARITY)
ANDROID_ARITY.update(WAVE_AQ_ARITY)
ANDROID_ARITY.update(WAVE_AT_ARITY)
ANDROID_ARITY.update(WAVE_AW_ARITY)
ANDROID_ARITY.update(WAVE_AZ_ARITY)
ANDROID_ARITY.update(WAVE_BC_ARITY)
ANDROID_ARITY.update(WAVE_BF_ARITY)
ANDROID_ARITY.update(WAVE_BK_ARITY)
ANDROID_ARITY.update(WAVE_BN_ARITY)
ANDROID_ARITY.update(WAVE_BS_ARITY)
ANDROID_ARITY.update(WAVE_BX_ARITY)
ANDROID_ARITY.update(WAVE_CF_ARITY)
ANDROID_ARITY.update(WAVE_CP_ARITY)
ANDROID_ARITY.update(WAVE_CT_ARITY)
ANDROID_ARITY.update(WAVE_CZ_ARITY)
ANDROID_ARITY.update(WAVE_DF_ARITY)
ANDROID_ARITY.update(WAVE_DJ_ARITY)
ANDROID_ARITY.update(WAVE_DO_ARITY)
ANDROID_ARITY.update(WAVE_DT_ARITY)
ANDROID_ARITY.update(WAVE_DY_ARITY)
ANDROID_ARITY.update(WAVE_ED_ARITY)
ANDROID_ARITY.update(WAVE_EJ_ARITY)


# دوال محرك الألعاب 2D (wave6) بعدد قيم مضبوط — SahlGame
GAME_ARITY = {
    "عند_رسم": (2, 2, "SahlGame.onDraw"),
    "on_game_draw": (2, 2, "SahlGame.onDraw"),
    "عند_لمس": (2, 2, "SahlGame.onTouch"),
    "on_game_touch": (2, 2, "SahlGame.onTouch"),
    "رسم_خلفية": (0, 1, "SahlGame.drawBackground"),
    "draw_background": (0, 1, "SahlGame.drawBackground"),
    "مسح_لوحة": (0, 1, "SahlGame.drawBackground"),
    "رسم_دائرة": (3, 4, "SahlGame.drawCircle"),
    "draw_circle": (3, 4, "SahlGame.drawCircle"),
    "رسم_حلقة": (3, 5, "SahlGame.drawRing"),
    "draw_ring": (3, 5, "SahlGame.drawRing"),
    "رسم_مستطيل": (4, 6, "SahlGame.drawRect"),
    "draw_rect": (4, 6, "SahlGame.drawRect"),
    "رسم_خط": (4, 6, "SahlGame.drawLine"),
    "draw_line": (4, 6, "SahlGame.drawLine"),
    "رسم_نص": (3, 5, "SahlGame.drawText"),
    "draw_text": (3, 5, "SahlGame.drawText"),
    "رسم_نجمة": (3, 5, "SahlGame.drawStar"),
    "draw_star": (3, 5, "SahlGame.drawStar"),
    "رسم_مثلث": (3, 4, "SahlGame.drawTriangle"),
    "draw_triangle": (3, 4, "SahlGame.drawTriangle"),
    "رسم_شكل": (4, 5, "SahlGame.drawShape"),
    "draw_shape": (4, 5, "SahlGame.drawShape"),
    "رسم_صورة": (3, 5, "SahlGame.drawImage"),
    "draw_sprite": (3, 5, "SahlGame.drawImage"),
    "حمل_صورة_لعبة": (2, 2, "SahlGame.loadSprite"),
    "load_sprite": (2, 2, "SahlGame.loadSprite"),
    "اوقف_لعبة": (1, 1, "SahlGame.pause"),
    "pause_game": (1, 1, "SahlGame.pause"),
    "شغل_لعبة": (1, 1, "SahlGame.resume"),
    "استأنف_لعبة": (1, 1, "SahlGame.resume"),
    "resume_game": (1, 1, "SahlGame.resume"),
    "هل_لعبة_شغالة": (1, 1, "SahlGame.isRunning"),
    "game_running": (1, 1, "SahlGame.isRunning"),
    "هل_لعبة_موقوفة": (1, 1, "SahlGame.isPaused"),
    "game_paused": (1, 1, "SahlGame.isPaused"),
    "اقفل_لعبة": (1, 1, "SahlGame.close"),
    "close_game": (1, 1, "SahlGame.close"),
    "عرض_لوحة": (1, 1, "SahlGame.width"),
    "board_width": (1, 1, "SahlGame.width"),
    "ارتفاع_لوحة": (1, 1, "SahlGame.height"),
    "board_height": (1, 1, "SahlGame.height"),
    "معدل_اطارات": (1, 1, "SahlGame.fps"),
    "معدل_إطارات": (1, 1, "SahlGame.fps"),
    "game_fps": (1, 1, "SahlGame.fps"),
    "خطوة_لعبة": (1, 2, "SahlGame.step"),
    "game_step": (1, 2, "SahlGame.step"),
    "محاكاة_لمس": (3, 4, "SahlGame.simulateTouch"),
    "simulate_touch": (3, 4, "SahlGame.simulateTouch"),
    "صوت_لعبة": (0, 2, "SahlGame.beep"),
    "صفارة_لعبة": (0, 2, "SahlGame.beep"),
    "game_beep": (0, 2, "SahlGame.beep"),
    "تصادم_دائرتين": (6, 6, "SahlGame.circlesCollide"),
    "circles_collide": (6, 6, "SahlGame.circlesCollide"),
    "تصادم_مستطيلين": (8, 8, "SahlGame.rectsCollide"),
    "rects_collide": (8, 8, "SahlGame.rectsCollide"),
    "نقطة_داخل_مستطيل": (6, 6, "SahlGame.pointInRect"),
    "point_in_rect": (6, 6, "SahlGame.pointInRect"),
    "نقطة_داخل_دائرة": (5, 5, "SahlGame.pointInCircle"),
    "point_in_circle": (5, 5, "SahlGame.pointInCircle"),
    "مسافة_بين": (4, 4, "SahlGame.distance"),
    "distance_between": (4, 4, "SahlGame.distance"),
}

PERMISSION_MAP = {
    "اهتزاز": "android.permission.VIBRATE", "vibration": "android.permission.VIBRATE",
    "اشعارات": "android.permission.POST_NOTIFICATIONS",
    "إشعارات": "android.permission.POST_NOTIFICATIONS",
    "notifications": "android.permission.POST_NOTIFICATIONS",
    "انترنت": "android.permission.INTERNET", "internet": "android.permission.INTERNET",
    "حالة_شبكة": "android.permission.ACCESS_NETWORK_STATE",
    "network_state": "android.permission.ACCESS_NETWORK_STATE",
    "كاميرا": "android.permission.CAMERA", "camera": "android.permission.CAMERA",
    "موقع": "android.permission.ACCESS_FINE_LOCATION", "location": "android.permission.ACCESS_FINE_LOCATION",
    "موقع_تقريبي": "android.permission.ACCESS_COARSE_LOCATION",
    "location_coarse": "android.permission.ACCESS_COARSE_LOCATION",
    "ميكروفون": "android.permission.RECORD_AUDIO", "microphone": "android.permission.RECORD_AUDIO",
    "جهات": "android.permission.READ_CONTACTS", "contacts": "android.permission.READ_CONTACTS",
    "صور": "android.permission.READ_MEDIA_IMAGES", "photos": "android.permission.READ_MEDIA_IMAGES",
    "بصمة": "android.permission.USE_BIOMETRIC", "biometric": "android.permission.USE_BIOMETRIC",
    "خدمة_أمامية": "android.permission.FOREGROUND_SERVICE",
    "تشغيل_تلقائي": "android.permission.RECEIVE_BOOT_COMPLETED",
    "فيديو_وسائط": "android.permission.READ_MEDIA_VIDEO",
    "media_video": "android.permission.READ_MEDIA_VIDEO",
    "صوت_وسائط": "android.permission.READ_MEDIA_AUDIO",
    "media_audio": "android.permission.READ_MEDIA_AUDIO",
    "بلوتوث": "android.permission.BLUETOOTH_CONNECT",
    "bluetooth_connect": "android.permission.BLUETOOTH_CONNECT",
    "قفل_استيقاظ": "android.permission.WAKE_LOCK",
    "wake_lock": "android.permission.WAKE_LOCK",
    "منبه_دقيق": "android.permission.SCHEDULE_EXACT_ALARM",
    "exact_alarm": "android.permission.SCHEDULE_EXACT_ALARM",
    "موقع_دقيق": "android.permission.ACCESS_FINE_LOCATION",
    "fine_location": "android.permission.ACCESS_FINE_LOCATION",
}


# أسماء ماينفعش تطلع زي ما هي في Java المولدة (موجة D):
# كلمات Java المحجوزة وحرفياتها و_، وكلمات سياقية، وأسماء
# أنواع java.lang/runtime اللي الكود المولد بيستخدمها من غير
# تأهيل (حقل اسمه String بيظلل النوع)، وطرق Activity/Object
# اللي دالة مستخدم بنفس الاسم والتوقيع هتصادم معاها، ومعاملات
# هيكل MainActivity (متغير savedInstanceState كان بيكتب في
# معامل onCreate نفسه). أي اسم من دول بيتهشش زي العربي.
_JAVA_RESERVED = frozenset("""
abstract assert boolean break byte case catch char class const
continue default do double else enum extends final finally float
for goto if implements import instanceof int interface long native
new package private protected public return short static strictfp
super switch synchronized this throw throws transient try void
volatile while true false null var yield record sealed permits _
String Object Integer Long Double Boolean Float Character Byte Short
Number Math System Class Enum Iterable Comparable CharSequence
RuntimeException Exception Throwable Thread StringBuilder StringBuffer
MainActivity Bundle Intent View Context Activity
onCreate onPause onResume onDestroy onNewIntent onBackPressed
onActivityResult onRequestPermissionsResult onSaveInstanceState
onRestoreInstanceState onStart onStop onRestart onConfigurationChanged
toString equals hashCode clone finalize getClass notify notifyAll wait
savedInstanceState
""".split())

_PERMISSION_RE = re.compile(
    r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+$")


def validate_permission(perm, line=None):
    """اسم صلاحية أندرويد صالح شكلياً ولا خطأ عربي (موجة D).

    قبل كده أي نص من «صلاحية "..."» أو sahl.json كان بيعدي
    لمانيفست XML من غير تحقق ولا هروب، فنص فيه علامة تنصيص
    يقدر يحقن عناصر مانيفست إضافية (صلاحيات/مكونات مصدرة)."""
    if not isinstance(perm, str) or not _PERMISSION_RE.match(perm):
        raise SahlError(
            f"اسم صلاحية غلط: «{perm}» — اكتب اسم معروف زي «انترنت» "
            f"أو اسم أندرويد كامل زي android.permission.INTERNET", line)
    return perm


def java_ident(name, taken, used=None, reserved=()):
    """اسم سهل -> اسم Java مستقر وفريد داخل نفس التوليدة.

    العربي بيتهشش v_<md5[:6]> زي قبل كده، بس (موجة D):
    - التصادم بيتحل بتمديد الهاش (6 أرقام hex = 24 بت بس،
      واسمين عربيين بيتصادموا فعلاً في حدود آلاف الأسماء،
      ومتغير ASCII اسمه v_89b21e كان بيصادم عربي مهشش لنفسه
      فيطلع حقلين بنفس الاسم وقيم بتتكتب فوق بعض).
    - ASCII المحجوز في Java أو المصادم لاسم مولد بيتهشش.
    - كل اسم (ASCII كمان) بيتسجل في taken/used عشان اللي
      ييجي بعده يشوفه. used مجموعة الأسماء المأخوذة فعلاً
      (Codegen بيمررها عشان مايبقاش البحث O(n^2))."""
    if name in taken:
        return taken[name]
    if used is None:
        used = set(taken.values())
    blocked = used | set(reserved)
    if re.fullmatch(r"[A-Za-z_$][A-Za-z0-9_$]*", name) and \
            name not in _JAVA_RESERVED and \
            not name.startswith("__sahl") and name not in blocked:
        candidate = name
    else:
        digest = hashlib.md5(name.encode("utf-8")).hexdigest()
        candidate = None
        for width in (6, 10, 16, 32):
            cand = "v_" + digest[:width]
            if cand not in blocked:
                candidate = cand
                break
        if candidate is None:
            suffix = 2
            while f"v_{digest}_{suffix}" in blocked:
                suffix += 1
            candidate = f"v_{digest}_{suffix}"
    taken[name] = candidate
    used.add(candidate)
    return candidate


def java_string(s):
    text = json.dumps(s, ensure_ascii=False)
    # بدائل وحيدة (surrogates) من عقد مبنية برمجياً/إعدادات:
    # json بيطلعها خام فكتابة ملف Java بـUTF-8 بتقع. هروب
    # \uXXXX صالح في Java وبيحافظ على نفس وحدات UTF-16.
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        text = "".join(
            f"\\u{ord(ch):04x}" if 0xD800 <= ord(ch) <= 0xDFFF else ch
            for ch in text)
    return text


class Codegen:
    def __init__(self, package="com.mostafa.sahlapp", theme=None):
        self.package = package
        self.theme = theme  # من sahl.json؛ سمة في الكود تتغلب عليه
        self.idents = {}
        self._ident_used = set()  # أسماء Java المأخوذة (لمنع التصادم)
        self._generated_names = set()  # أسماء fresh() المولدة
        self.fields = []          # top-level variables -> Activity fields
        self._declared_anywhere = None  # أسماء معلنة في أي حتة (موجة BD)
        self.methods = []         # generated Java methods
        self.permissions = []
        self.app_name = "تطبيق سهل"
        self.counter = 0
        self.locals_stack = []    # sets of local names (inside functions/loops)
        self.classes = {}         # صنف name -> {fields, methods, java}
        self.class_java = []      # generated inner class code
        self.var_types = {}       # variable name -> class name (for obj.field)
        self.fn_vars = set()      # variables holding a lambda value
        self.promoted_stack = []  # locals captured by callbacks -> fields
        self.class_field_sink = None  # promoted names inside a class method
        self.aliases = {}         # اسم_نوع -> نوع
        self.functions = {}       # اسم دالة -> عقدة fun (عام/غير متزامن)
        self.var_hints = {}       # اسم متغير -> تلميح نوع معلن
        self.return_type_stack = []  # نوع رجوع الدالة الحالية
        self.current_class = None    # info الصنف اللي بنولد دواله دلوقتي
        self.current_bindings = {}   # معاملات نوع الصنف الحالي -> مواضعها
        self.extensions = []         # عقد دوال امتداد (1.0)
        self.extension_java = {}     # id(عقدة) -> اسم دالة Java
        self.annotations_registry = {}  # اسم تعريف -> [(تعليق، قيم، مسماة)]
        self.var_annotations = {}  # متغير -> تعليقات @تحقق
        self.fn_var_params = {}      # متغير لامبدا -> عقدة اللامبدا
        self.extension_receiver = None  # نوع مستقبل الامتداد الحالي
        self.scope_stack = []  # أسماء متغيرات Java لنطاقات متزامنة مفتوحة
        self.const_frames = []  # نطاقات ثابت أثناء التوليد (زي الدلالة)
        self.deferred_level = 0  # جوه دالة/لامبدا/زر مؤجل التنفيذ؟
        self.const_obj_types = {}  # متغير -> صنف (لفحص حقول ثابت)
        self.string_vars = set()  # متغيرات معروفة نص (لتحسين التجميع)
        self.global_string_vars = set()
        self.active_string_builders = {}  # id(جملة تجميع) -> (متغير، باني)
        self.ident_scopes = []  # إعادة تسمية متغيرات مظللة في كتل Java
        self.cell_scopes = []  # [{اسم: حامل Object[]}] التقاط لكل لفة
        # دوال داخلية بنفس الاسم في نطاقات مختلفة (موجة 19): كل
        # تعريف ليه اسم Java فريد وإطار نطاق بيحسم النداء للأقرب،
        # بدل سجل عالمي بالاسم كان بيحكم بتوقيع أول تعريف وبيولد
        # طرق Java مكررة.
        self.fn_scopes = []  # [{اسم: (عقدة fun، اسم Java)}]
        self.fn_java_names = {}  # id(عقدة) -> اسم Java
        self.generated_fn_names = set()
        self.cls_scopes = []  # [{اسم: info}] أصناف داخلية بنفس الاسم
        self.class_infos = {}  # id(عقدة صنف) -> info
        self.all_class_infos = []  # [(اسم، info)] بترتيب التعريف
        self.used_class_java = set()

    def _member_ident(self, name):
        """اسم حقل/طريقة/صنف في Java — دايماً الاسم القياسي."""
        return java_ident(name, self.idents, self._ident_used,
                          self._generated_names)

    def ident(self, name):
        """اسم متغير في Java مع احترام التظليل في الكتل الداخلية.

        Java مايسمحش بإعادة تعريف متغير محلي في كتلة داخلية، فالمتغير
        المظلل بياخد اسم فريد في نطاقه، والمراجع جواه بتروح له.
        الملتقط (promoted) حقل في النشاط/الصنف باسمه القياسي.
        """
        for frame in reversed(self.ident_scopes):
            if name in frame:
                return frame[name]
        holder = self._cell_holder(name)
        if holder is not None:
            return f"{holder}[0]"
        if self._is_promoted(name):
            return self._member_ident(name)
        return self._member_ident(name)

    def _cell_holder(self, name):
        for frame in reversed(self.cell_scopes):
            if name in frame:
                return frame[name]
        return None

    def _direct_var_refs(self, stmts):
        """أسماء متغيرات مقروءة بتنفيذ مباشر (من غير نزول لامبدا/دالة/
        صنف — دول التقاط مؤجل والحامل بيخدمهم)."""
        refs = set()

        def visit_expr(node):
            if not isinstance(node, tuple) or not node:
                return
            if node[0] == "var":
                refs.add(node[1])
                return
            if node[0] in ("lambda", "scope_expr"):
                return
            for part in node[1:]:
                if isinstance(part, tuple):
                    visit_expr(part)
                elif isinstance(part, list):
                    for item in part:
                        if isinstance(item, tuple):
                            visit_expr(item)
                elif isinstance(part, dict):
                    for value in part.values():
                        if isinstance(value, tuple):
                            visit_expr(value)

        def visit_stmt(stmt):
            if stmt[0] in ("fun", "class"):
                return
            for expr in stmt_exprs(stmt):
                visit_expr(expr)
            if stmt[0] == "assign" and stmt[1][0] == "var":
                refs.add(stmt[1][1])
            for block in child_blocks(stmt):
                for sub in block:
                    visit_stmt(sub)

        for stmt in stmts:
            visit_stmt(stmt)
        return refs

    def _loop_cells(self, body, loop_var=None):
        """متغيرات حلقة ملتقطة لازم خلية جديدة كل لفة (موجة 19).

        الملتقط (promoted) كان حقلاً مشتركاً: دوال مجهولة اتعملت في
        لفات مختلفة كلها شافت قيمة آخر لفة (333 بدل 123) والمفسر
        بيدي كل لفة نطاقها. الخلية Object[] بتتولد أول كل لفة
        واللامبدا بتلتقط الحامل نفسه. الشروط: متغير الحلقة نفسه،
        أو تعريف مباشر في جسم الحلقة، ومفيش قراءة مباشرة للاسم
        قبل تعريفه في الجسم (دي قراءة للخارجي المظلل)."""
        cells = {}
        if loop_var and self._is_promoted(loop_var):
            cells[loop_var] = self.fresh("__cap")
        if not cells and not any(
                stmt[0] in ("let", "let_multi") for stmt in body):
            return cells
        refs_before = set()
        for stmt in body:
            names = []
            if stmt[0] == "let":
                names = [stmt[1]]
            elif stmt[0] == "let_multi":
                names = [t[0] for t in stmt[2] if t[0]]
            for name in names:
                if name not in cells and name not in refs_before \
                        and self._is_promoted(name):
                    cells[name] = self.fresh("__cap")
            refs_before |= self._direct_var_refs([stmt])
        return cells

    def _declare_ident(self, name):
        """اسم Java لتعريف محلي جديد، مع إعادة تسمية لو بيظلل اسم ظاهر."""
        if not self.locals_stack or self._is_promoted(name):
            return self.ident(name)
        if self.is_local(name) or any(
                name in frame for frame in self.ident_scopes):
            renamed = self.fresh(self._member_ident(name) + "__s")
            if not self.ident_scopes:
                self.ident_scopes.append({})
            self.ident_scopes[-1][name] = renamed
            return renamed
        return self._member_ident(name)

    def _shadow_frame(self, names):
        """إطار إعادة تسمية لروابط (معامل/حلقة/ربط) بتظلل أسماء ظاهرة."""
        frame = {}
        for name in names:
            if not self._is_promoted(name) and (
                    self.is_local(name) or any(
                        name in scope for scope in self.ident_scopes)):
                frame[name] = self.fresh(
                    self._member_ident(name) + "__s")
        return frame

    def is_local(self, name):
        return any(name in s for s in self.locals_stack)

    # ---------- أسماء معروفة (موجة BD) ----------
    # قبل كده قراءة/تعيين متغير مش معرف أصلاً كانت بتولد Java
    # بيرجع لاسم v_<hash> مش معلن، فالبناء يقع عند javac برسالة
    # إنجليزية غامضة بدل خطأ عربي. دلوقتي الاسم اللي مش معلن في
    # أي حتة في البرنامج (ولا مدمج/حقل صنف حالي) خطأ ترجمة عربي.
    # الحد الصريح: ده مش فحص نطاق كامل — اسم معلن في نطاق تاني
    # (معامل دالة تانية مثلاً) ممكن يعدي هنا ويقع عند javac؛
    # فحص النطاق الدقيق مكانه semantic/review (M010 تحذير).
    def _collect_declared_anywhere(self, ast):
        names = set()
        stack = [ast]
        while stack:
            node = stack.pop()
            if isinstance(node, list):
                stack.extend(node)
            elif isinstance(node, dict):
                stack.extend(node.values())
            elif isinstance(node, tuple) and node:
                kind = node[0]
                if kind in ("let", "fun", "class", "type_alias") \
                        and len(node) > 1 and isinstance(node[1], str):
                    names.add(node[1])
                if kind == "fun" and len(node) > 2 \
                        and isinstance(node[2], (list, tuple)):
                    names.update(p for p in node[2]
                                 if isinstance(p, str))
                if kind == "lambda" and len(node) > 1 \
                        and isinstance(node[1], (list, tuple)):
                    names.update(p for p in node[1]
                                 if isinstance(p, str))
                if kind in ("for_in", "for_range") and len(node) > 1 \
                        and isinstance(node[1], str):
                    names.add(node[1])
                if kind == "try" and len(node) > 2 \
                        and isinstance(node[2], str):
                    names.add(node[2])
                if kind == "let_multi" and len(node) > 2:
                    for target in node[2] or []:
                        if target and isinstance(target[0], str):
                            names.add(target[0])
                if kind == "var" and len(node) == 2 \
                        and isinstance(node[1], str):
                    names.add(node[1])  # ربط نمط طابق/تفكيك
                stack.extend(node[1:])
        return names

    def _is_known_name(self, name):
        if self._declared_anywhere is None:
            return True  # توليد جزئي من غير generate كامل
        if name in ("نفسه", "this", "الأب", "فوق", "super", "_",
                    "باي", "أويلر"):
            return True
        if self.is_local(name) or name in self.fields \
                or name in self.fn_vars or name in self.functions \
                or name in self.classes \
                or name in self._declared_anywhere:
            return True
        if any(name in frame for frame in self.ident_scopes):
            return True
        if self._cell_holder(name) is not None \
                or self._is_promoted(name):
            return True
        if self.current_class is not None:
            try:
                if any(f[0] == name
                       for f in self._all_fields(self.current_class)):
                    return True
            except Exception:
                pass
            for key in ("static_fields", "static_consts",
                        "const_fields"):
                vals = self.current_class.get(key) or ()
                if name in vals or any(
                        isinstance(v, (list, tuple)) and v
                        and v[0] == name for v in vals):
                    return True
        return False

    def _check_known_name(self, name, line, assign=False):
        if self._is_known_name(name):
            return
        known = (self._declared_anywhere or set()) | set(self.functions) \
            | set(self.classes) | set(BUILTINS)
        suggestion = suggest_name(name, known)
        hint = f" — قصدك «{suggestion}»؟" if suggestion else ""
        if assign:
            raise SahlError(
                f"المتغير «{name}» مش معرف{hint}، عرفه بـ "
                f"«متغير {name} = ...» الأول", line)
        raise SahlError(f"المتغير «{name}» مش معرف{hint}", line)

    def _builtin_value_java(self, name, container, line):
        """دالة مدمجة كقيمة (متغير د = طول): لفها SahlFn لو عدد
        قيمها مضبوط ومعروف، وإلا خطأ عربي صريح بدل Java مكسور.
        يرجع None لو الاسم مش مدمج أصلاً."""
        core = {"طول": (1, "SahlRT.len"), "len": (1, "SahlRT.len"),
                "نص": (1, "SahlRT.text"), "str": (1, "SahlRT.text"),
                "رقم": (1, "SahlRT.num"), "num": (1, "SahlRT.num"),
                "نوع": (1, "__sahlTypeOf"), "type": (1, "__sahlTypeOf"),
                "جذر": (1, "SahlRT.sqrt"), "مطلق": (1, "SahlRT.abs"),
                "ارضية": (1, "SahlRT.floor"), "سقف": (1, "SahlRT.ceil"),
                "تقريب": (1, "SahlRT.round"),
                "قوة": (2, "SahlRT.pow")}
        if name in core:
            count, java_fn = core[name]
            params = [f"قيمة{i + 1}" for i in range(count)]
            return self._callable_value_java(
                f"{java_fn}({{args}})", params, {}, {}, container,
                owner=name)
        tables = [STD_ARITY, UI_ARITY, ANDROID_ARITY, GAME_ARITY]
        tables += [v for k, v in globals().items()
                   if k.endswith("_ARITY") and isinstance(v, dict)]
        for table in tables:
            entry = table.get(name)
            if entry and len(entry) == 3 and entry[0] == entry[1] \
                    and isinstance(entry[2], str):
                params = [f"قيمة{i + 1}" for i in range(entry[0])]
                return self._callable_value_java(
                    f"{entry[2]}({{args}})", params, {}, {}, container,
                    owner=name)
        if name in BUILTINS or any(name in t for t in tables) \
                or name in COLLECTION_BUILTINS:
            raise SahlError(
                f"الدالة المدمجة «{name}» ماينفعش تتاخد كقيمة في "
                f"الـAPK (عدد قيمها متغير أو محتاجة حاوية واجهة) — "
                f"ناديها مباشرة أو لفها: متغير د = دالة(س) "
                f"{{ رجع {name}(س) }}", line)
        return None

    def fresh(self, prefix):
        # اسم مولد مايصادمش اسم مستخدم اتسجل قبله (متغير card1
        # مع حاوية card مولدة) ولا اسم مولد تاني (موجة D)
        while True:
            self.counter += 1
            candidate = f"{prefix}{self.counter}"
            if candidate not in self._ident_used and \
                    candidate not in self._generated_names:
                self._generated_names.add(candidate)
                return candidate

    # ---------- ثابت: فرض أثناء التوليد (حتى من غير فحص دلالي قبله) ----------
    def _const_lookup(self, name):
        for frame in reversed(self.const_frames):
            if name in frame.declared:
                return frame.declared[name]
            if self.deferred_level > frame.level \
                    and name in frame.all_decls:
                return frame.all_decls[name]
        return None

    def _const_declare(self, name, is_const, line):
        if not self.const_frames:
            return
        frame = self.const_frames[-1]
        if name in frame.declared and (frame.declared[name] or is_const):
            raise SahlError(
                f"«{name}» معرف قبل كده في نفس النطاق"
                + (" وهو ثابت ماينفعش يتعاد تعريفه"
                   if frame.declared[name]
                   else " — الثابت ماينفعش يعيد تعريف اسم موجود"), line)
        frame.declared[name] = is_const

    def _assign_pattern_lines(self, pattern, source, container,
                              indent, line):
        """أسطر Java لتفكيك تعيين (موجة M): نفس دلالات المفسر —
        القيمة في مؤقت، فك بنفس SahlRT.destructureList/requireMap
        بتاعة let_multi، وكل الأهداف تتعين بعد جمع القيم (تبديل
        آمن). النمط المتداخل بياخد مؤقته الخاص."""
        pad = "    " * indent
        _tag, pattern_kind, items, _line = pattern
        temp = self.fresh("__patternValue")
        lines = [f"{pad}Object {temp} = {source};"]
        if pattern_kind == "list":
            rest_index = next(
                (i for i, t in enumerate(items) if t[2]), -1)
            items_var = self.fresh("__patternItems")
            lines.append(
                f"{pad}java.util.List<Object> {items_var} = "
                f"SahlRT.destructureList({temp}, {len(items)}, "
                f"{rest_index});")
            sources = [f"{items_var}.get({i})"
                       for i in range(len(items))]
        else:
            lines.append(f"{pad}SahlRT.requireMap({temp});")
            used = [t[1] for t in items if not t[2]]
            sources = []
            for _target, key, is_rest in items:
                if is_rest:
                    keys = ", ".join(java_string(k) for k in used)
                    sources.append(
                        f"SahlRT.dictRest({temp}"
                        f"{', ' + keys if keys else ''})")
                else:
                    # SahlRT.get بيرمي على مفتاح مفقود زي المفسر
                    sources.append(
                        f"SahlRT.get({temp}, {java_string(key)})")
        # جمع كل القيم في مؤقتات قبل أي تعيين (تبديل آمن حتى
        # لو هدف بيقرا من نفس القائمة/القاموس المفكك)
        temps = []
        for source_expr in sources:
            holder = self.fresh("__patternItem")
            lines.append(f"{pad}Object {holder} = {source_expr};")
            temps.append(holder)
        for (target, _key, _rest), holder in zip(items, temps):
            if target is None:
                continue
            if target[0] == "ptarget":
                lines += self._assign_pattern_lines(
                    target, holder, container, indent, line)
            else:
                lines += self.stmt(
                    ("assign", target, "=", ("__raw", holder), line),
                    container, indent)
        return lines

    def _check_const_assign(self, target, line):
        if target[0] == "var":
            if self._const_lookup(target[1]):
                raise SahlError(
                    f"«{target[1]}» ثابت ماينفعش يتغير — عرفه بـ "
                    f"«متغير» لو عايز تغير قيمته", line)
            return
        if target[0] in ("index", "safe_index") \
                and target[2][0] == "str":
            obj, key = target[1], target[2][1]
            owner = None
            if obj[0] == "var" and obj[1] in ("نفسه", "this", "الأب",
                                              "فوق", "super"):
                if self.current_class is not None:
                    owner = next(
                        (n for n, info in self.classes.items()
                         if info is self.current_class), None)
            elif obj[0] == "var" and obj[1] in self.classes:
                owner = obj[1]
            elif obj[0] == "var":
                owner = self.var_types.get(obj[1]) or \
                    self.const_obj_types.get(obj[1])
            if owner and key in self._const_fields_of(owner):
                raise SahlError(
                    f"الحقل «{key}» ثابت في «{owner}» ماينفعش يتغير "
                    f"— عرفه بـ «متغير» لو عايز تغيره", line)

    def _const_fields_of(self, name, seen=None):
        seen = seen or set()
        if name in seen or name not in self.classes:
            return set()
        seen.add(name)
        info = self.classes[name]
        out = set(info.get("const_fields", ()))
        out |= set(info.get("static_consts", ()))
        if info["kind"] == "interface":
            out |= {m[1] for m in info["constants"]}
        if info.get("parent"):
            out |= self._const_fields_of(info["parent"], seen)
        for iface in info.get("interfaces", []):
            out |= self._const_fields_of(iface, seen)
        return out

    def _is_string_expr(self, node):
        if not isinstance(node, tuple) or not node:
            return False
        if node[0] in ("str", "interp"):
            return True
        if node[0] == "var":
            return node[1] in self.string_vars
        if node[0] == "bin" and node[1] == "+":
            return self._is_string_expr(node[2]) or \
                self._is_string_expr(node[3])
        if node[0] == "ternary":
            return self._is_string_expr(node[2]) and \
                self._is_string_expr(node[3])
        if node[0] == "elvis":
            return self._is_string_expr(node[2]) and (
                self._is_string_expr(node[1]) or node[1][0] == "null")
        if node[0] in ("slice", "safe_slice"):
            return self._is_string_expr(node[1])
        if node[0] == "call" and node[1][0] == "var" \
                and node[1][1] in ("نص", "str"):
            return True
        return False

    def _note_string_var(self, name, value_node, type_hint=None):
        base = split_type(self.resolve_hint(type_hint))[0] \
            if type_hint else None
        if base in ("نص", "string") or (
                value_node is not None
                and self._is_string_expr(value_node)):
            self.string_vars.add(name)
        elif value_node is not None:
            self.string_vars.discard(name)

    # ---------- تحسين تجميع النصوص في الحلقات (StringBuilder) ----------
    @staticmethod
    def _accumulation_parts(stmt):
        """«س += أ» أو «س = س + أ + ب» -> [أ، ب]، وغير كده None."""
        if stmt[0] != "assign" or stmt[1][0] != "var":
            return None
        _kind, target, op, value, _line = stmt
        if op == "+=":
            return [value]
        if op != "=":
            return None
        parts = []
        node = value
        while node[0] == "bin" and node[1] == "+":
            parts.append(node[3])
            node = node[2]
        if parts and node[0] == "var" and node[1] == target[1]:
            return list(reversed(parts))
        return None

    def _append_java(self, part, container):
        if part[0] == "str":
            return self.expr(part, container)
        return f"SahlRT.text({self.expr(part, container)})"

    def _string_proof(self, node, assigned, has_call):
        """دليل إن التعبير نص فعلاً وقت الحلقة (مش مجرد تتبع قديم)."""
        if not isinstance(node, tuple) or not node:
            return False
        if node[0] in ("str", "interp"):
            return True
        if node[0] == "var":
            return node[1] in self.string_vars \
                and node[1] not in assigned \
                and ((self.is_local(node[1])
                      and not self._is_promoted(node[1]))
                     or not has_call)
        if node[0] == "bin" and node[1] == "+":
            return self._string_proof(node[2], assigned, has_call) or \
                self._string_proof(node[3], assigned, has_call)
        if node[0] == "ternary":
            return self._string_proof(node[2], assigned, has_call) and \
                self._string_proof(node[3], assigned, has_call)
        if node[0] == "elvis":
            return self._string_proof(node[2], assigned, has_call) and (
                self._string_proof(node[1], assigned, has_call)
                or node[1][0] == "null")
        if node[0] == "slice":
            return self._string_proof(node[1], assigned, has_call)
        return False

    def _string_accumulators(self, body, header_exprs, loop_var=None,
                             channel=False):
        """متغيرات نصية بتتجمع في أعلى جسم الحلقة وينفع تتحول لباني.

        التحويل آمن بس لو المتغير مايتقراش ولا يتكتب في أي حتة تانية
        في الحلقة (القيمة هتفضل جوه الباني لحد آخر الحلقة)، وأجزاء
        التجميع نفسها من غير نداءات ممكن تقرا القيمة القديمة.
        """
        declared, assigned = set(), set()
        if loop_var:
            declared.add(loop_var)
            assigned.add(loop_var)
        has_call = False
        for stmt in walk_stmts(body):
            kind = stmt[0]
            if kind in ("let", "fun", "class", "type_alias",
                        "for_range", "for_in"):
                declared.add(stmt[1])
                assigned.add(stmt[1])
            if kind == "fun":
                declared.update(stmt[2])
                assigned.update(stmt[2])
            if kind == "try" and stmt[2]:
                declared.add(stmt[2])
                assigned.add(stmt[2])
            if kind == "match":
                for patterns, _guard, _body in stmt[2]:
                    for pattern in patterns:
                        if pattern[0] == "var":
                            declared.add(pattern[1])
                            assigned.add(pattern[1])
                        elif pattern[0] == "type" and pattern[2] != "_":
                            declared.add(pattern[2])
                            assigned.add(pattern[2])
            if kind == "assign" and stmt[1][0] == "var":
                assigned.add(stmt[1][1])
            for expr in stmt_exprs(stmt):
                for sub in walk_exprs(expr):
                    if sub[0] in ("call", "safe_call", "await", "launch",
                                  "cancel_expr"):
                        has_call = True
                    if sub[0] == "lambda":
                        declared.update(sub[1])
                        assigned.update(sub[1])
        header_has_call = any(
            sub[0] in ("call", "safe_call", "await", "launch",
                       "cancel_expr", "lambda")
            for expr in header_exprs if expr is not None
            for sub in walk_exprs(expr))
        groups = {}
        for stmt in body:
            parts = self._accumulation_parts(stmt)
            if parts is not None:
                groups.setdefault(stmt[1][1], []).append((stmt, parts))
        candidates = []
        for var, items in groups.items():
            if var == loop_var or var in declared \
                    or var in self.functions or var in self.classes \
                    or var in BUILTINS or var in self.var_types:
                continue
            hint = self.var_hints.get(var)
            if hint:
                base = split_type(self.resolve_hint(hint))[0]
                if base not in ("نص", "string", "اي", "أي", "عنصر",
                                "any"):
                    continue
            local = self.is_local(var) and not self._is_promoted(var)
            if not local and var not in self.fields \
                    and var not in self.global_string_vars \
                    and var not in self.var_hints \
                    and self._const_lookup(var) is None:
                continue
            if not local and (has_call or header_has_call or channel):
                continue
            var_string = var in self.string_vars
            ok = True
            for _stmt, parts in items:
                for part in parts:
                    if any(sub[0] in ("call", "safe_call", "await",
                                      "launch", "lambda", "match_expr",
                                      "scope_expr", "cancel_expr")
                           or (sub[0] == "var" and sub[1] == var)
                           for sub in walk_exprs(part)):
                        ok = False
                if not var_string and not any(
                        self._string_proof(part, assigned, has_call)
                        for part in parts):
                    ok = False
            if not ok:
                continue
            if any(sub[0] == "var" and sub[1] == var
                   for expr in header_exprs if expr is not None
                   for sub in walk_exprs(expr)):
                continue
            candidate_ids = {id(stmt) for stmt, _parts in items}
            referenced_elsewhere = False
            for stmt in body:
                if id(stmt) in candidate_ids:
                    continue
                for inner in walk_stmts([stmt]):
                    for expr in stmt_exprs(inner):
                        if any(sub[0] == "var" and sub[1] == var
                               for sub in walk_exprs(expr)):
                            referenced_elsewhere = True
            if referenced_elsewhere:
                continue
            candidates.append((var, items))
        return candidates

    def _with_string_builders(self, body, header_exprs, indent, make_loop,
                              loop_var=None, channel=False):
        """يلف الحلقة بـ StringBuilder لكل متغير تجميع نصي آمن.

        التفريغ في finally (break/return/throw بيوصلوا القيمة)، وبعلم
        «اتلمس» عشان حلقة صفر لفات ماتغيرش قيمة المتغير ولا نوعها.
        """
        candidates = self._string_accumulators(
            body, header_exprs, loop_var=loop_var, channel=channel)
        if not candidates:
            return make_loop(indent)
        pad = "    " * indent
        builders = []
        for var, items in candidates:
            builder = self.fresh("__sb")
            flag = self.fresh("__sbTouched")
            builders.append((var, builder, flag))
            for stmt, _parts in items:
                self.active_string_builders[id(stmt)] = (var, builder, flag)
        lines = [f"{pad}{{"]
        for var, builder, flag in builders:
            lines.append(
                f"{pad}    StringBuilder {builder} = new StringBuilder("
                f"SahlRT.text({self.ident(var)})); // تجميع {var}")
            lines.append(f"{pad}    boolean {flag} = false;")
        lines.append(f"{pad}    try {{")
        try:
            lines += make_loop(indent + 2)
        finally:
            for _var, items in candidates:
                for stmt, _parts in items:
                    self.active_string_builders.pop(id(stmt), None)
        lines.append(f"{pad}    }} finally {{")
        for var, builder, flag in builders:
            lines.append(
                f"{pad}        if ({flag}) "
                f"{self.ident(var)} = {builder}.toString();")
        lines.append(f"{pad}    }}")
        lines.append(f"{pad}}}")
        return lines

    # ---------- أنواع (0.7): اسم_نوع/قابل للفراغ/عام/أصناف ----------
    def resolve_hint(self, hint, bindings=None):
        if not hint:
            return hint
        parts, nullable = union_parts(hint)
        if parts:
            resolved = [self.resolve_hint(part, bindings) or part
                        for part in parts]
            return "|".join(resolved) + ("؟" if nullable else "")
        bindings = bindings or {}
        for _ in range(20):
            base, args, nullable = split_type(hint)
            if base in bindings and bindings[base] and not args:
                bound = bindings[base]
                hint = bound + ("؟" if nullable and not bound.endswith("؟") else "")
                continue
            if base in self.aliases:
                target = self.aliases[base]
                hint = target + ("؟" if nullable and not target.endswith("؟") else "")
                continue
            if args:
                resolved = [self.resolve_hint(a, bindings) or a for a in args]
                hint = f"{base}<{'، '.join(resolved)}>" + ("؟" if nullable else "")
            return hint
        return hint

    def check_expr(self, value_java, hint, bindings=None):
        """يلف تعبير Java بفحص نوع وقت التشغيل لو التلميح محتاج."""
        if not hint:
            return value_java
        resolved = self.resolve_hint(hint, bindings)
        parts, _nullable = union_parts(resolved)
        if parts:
            if all(part.rstrip("؟") in ("اي", "أي", "عنصر", "any")
                   for part in parts):
                return value_java
            return f"__sahlCheckType({value_java}, {java_string(resolved)})"
        base, args, nullable = split_type(resolved)
        if base in ("اي", "أي", "عنصر", "any"):
            return value_java
        if bindings and base in bindings and not bindings[base]:
            return value_java  # معامل نوع مش مربوط: محو
        if not args and not nullable and base in ("رقم", "نص", "منطقي", "قائمة", "قاموس"):
            return f"SahlRT.checkType({value_java}, {java_string(base)})"
        checked = f"__sahlCheckType({value_java}, {java_string(resolved)})"
        info = self.classes.get(base)
        if info is not None and args and info.get("type_variance"):
            spec = ",".join(info["type_variance"].get(p, "")
                            for p in info["type_params"])
            return (f"__sahlCheckVariance({checked}, "
                    f"{java_string(resolved)}, {java_string(spec)})")
        return checked

    def _infer_bindings(self, type_params, param_types, params, arg_nodes):
        bindings = {p: None for p in type_params}
        literal = {"num": "رقم", "str": "نص", "bool": "منطقي",
                   "list": "قائمة", "dict": "قاموس"}
        for pname, arg in zip(params, arg_nodes):
            hint = param_types.get(pname)
            if hint and arg[0] in literal:
                base, _a, _n = split_type(hint)
                if base in bindings and bindings[base] is None:
                    bindings[base] = literal[arg[0]]
        return bindings

    # ---------- معاملات مسماة/افتراضية (1.0) ----------
    @staticmethod
    def _subst_params(node, bound_nodes):
        """يبدل متغيرات المعاملات في قيمة افتراضية بعقد القيم المربوطة."""
        if isinstance(node, tuple):
            if node and node[0] == "var" and node[1] in bound_nodes:
                return bound_nodes[node[1]]
            if node and node[0] == "lambda":
                return node  # معاملات اللامبدا بتحجب اللي بره
            return tuple(Codegen._subst_params(p, bound_nodes) for p in node)
        if isinstance(node, list):
            return [Codegen._subst_params(p, bound_nodes) for p in node]
        if isinstance(node, dict):
            return {k: Codegen._subst_params(v, bound_nodes)
                    for k, v in node.items()}
        return node

    def _bind_call_nodes(self, owner, params, defaults, args, kwargs, line,
                         variadic=None, kwargs_param=None,
                         keyword_only=()):
        """يرجع عقد القيم بترتيب المعاملات (مسماة/افتراضية محلولة).

        variadic: ...باقي الزيادة بتتجمع عقدة قائمة، والمسمى بقائمة
        كاملة مقبول. keyword_only: مسماة بس ماينفعش موضعية.
        kwargs_param: **خيارات بيجمع المسماة الزيادة عقدة قاموس.
        زي المفسر بالظبط.
        """
        defaults = defaults or {}
        kwargs = kwargs or {}
        keyword_only = list(keyword_only or ())
        if any(a[0] == "spread" for a in args):
            raise SahlError(
                f"انتشار (...قائمة) في نداء «{owner}» مش مدعوم في "
                f"المحول هنا — ابعت القيم واحدة واحدة أو خزن الدالة "
                f"في متغير وناديها", line)
        fixed = [p for p in params
                 if p != variadic and p != kwargs_param
                 and p not in keyword_only]
        if variadic and variadic in kwargs and len(args) > len(fixed):
            raise SahlError(
                f"المعامل «{variadic}» في «{owner}» اتبعت مرتين", line)
        if not variadic and len(args) > len(fixed):
            extra = (f" — والمعاملات المسماة بس "
                     f"({'، '.join(keyword_only)}) لازم تتبعت بالاسم"
                     if keyword_only else "")
            raise SahlError(
                f"«{owner}» بياخد {len(fixed)} قيمة موضعية، "
                f"جاله {len(args)}{extra}", line)
        bound = {}
        for pname, arg in zip(fixed, args):
            bound[pname] = arg
        if variadic and variadic not in kwargs:
            bound[variadic] = ("list", list(args[len(fixed):]), line)
        extra_kwargs = []
        for kname, arg in kwargs.items():
            if kname == kwargs_param or kname not in params:
                if kwargs_param:
                    extra_kwargs.append((("str", kname, line), arg))
                    continue
                raise SahlError(
                    f"«{owner}» مفيهوش معامل اسمه «{kname}» — المعاملات: "
                    f"{'، '.join(params) or 'ولا حاجة'}", line)
            if kname in bound:
                raise SahlError(
                    f"المعامل «{kname}» في «{owner}» اتبعت مرتين", line)
            bound[kname] = arg
        if kwargs_param:
            bound[kwargs_param] = ("dict", extra_kwargs, line)
        for pname in params:
            if pname not in bound:
                if pname in defaults:
                    bound[pname] = self._subst_params(defaults[pname], bound)
                else:
                    hint = (f" (دي مسماة بس: {pname} = ...)"
                            if pname in keyword_only else "")
                    raise SahlError(
                        f"«{owner}» ناقصه قيمة المعامل «{pname}»{hint}",
                        line)
        return [bound[p] for p in params]

    def _bound_java(self, owner, params, defaults, args, kwargs, line,
                    container, param_types=None, bindings=None,
                    variadic=None, kwargs_param=None, keyword_only=()):
        nodes = self._bind_call_nodes(
            owner, params, defaults, args, kwargs, line,
            variadic=variadic, kwargs_param=kwargs_param,
            keyword_only=keyword_only)
        out = []
        for pname, node in zip(params, nodes):
            hint = (param_types or {}).get(pname)
            out.append(self.check_expr(self.expr(node, container), hint,
                                       bindings))
        return out

    def _method_decl(self, name, receiver_hint=None):
        """عقدة دالة عضو بالاسم (من صنف المستقبل لو معروف، وإلا بحث عام)."""
        infos = []
        if receiver_hint and receiver_hint in self.classes:
            infos.append(self.classes[receiver_hint])
            infos += self._ancestor_infos(self.classes[receiver_hint])
        else:
            infos = list(self.classes.values())
        found = []
        for info in infos:
            for method in info["methods"]:
                if method[1] == name:
                    found.append(method)
        if receiver_hint:
            return found[0] if found else None
        return found[0] if len(found) == 1 else None

    def _extension_decl(self, name, receiver_hint=None):
        candidates = [e for e in self.extensions if e[1] == name]
        if not candidates:
            return None
        if receiver_hint:
            for ext in candidates:
                receiver = stmt_extras(ext).get("receiver_type", "")
                base, _a, _n = split_type(self.resolve_hint(receiver))
                if base == receiver_hint:
                    return ext
        return candidates[0] if len(candidates) == 1 else candidates[0]

    def _receiver_hint(self, obj_node):
        """اسم نوع المستقبل لو معروف من تلميح/حرفي/نفسه."""
        if obj_node[0] == "var":
            if obj_node[1] in self.var_types:
                return self.var_types[obj_node[1]]
            if obj_node[1] in self.var_hints:
                base, _a, _n = split_type(
                    self.resolve_hint(self.var_hints[obj_node[1]]))
                return base
            if obj_node[1] in ("نفسه", "this"):
                if self.extension_receiver:
                    base, _a, _n = split_type(
                        self.resolve_hint(self.extension_receiver))
                    return base
                if self.current_class is not None:
                    for cname, info in self.classes.items():
                        if info is self.current_class:
                            return cname
        if obj_node[0] in ("slice", "safe_slice"):
            return self._receiver_hint(obj_node[1])
        if obj_node[0] == "ternary":
            then_hint = self._receiver_hint(obj_node[2])
            return then_hint if then_hint == self._receiver_hint(
                obj_node[3]) else None
        return {"str": "نص", "interp": "نص", "num": "رقم", "bool": "منطقي",
                "list": "قائمة", "dict": "قاموس", "range": "مدى",
                "set": "طقم"}.get(obj_node[0])

    # متغيرات محلية بتتلقط جوه زر/حوار/دالة مجهولة لازم تبقى حقول Java
    # (اللامبدا في Java مابتقبلش متغير محلي بيتغير)
    def _captured_locals(self, params, body):
        declared = set(params)
        referenced = set()

        def visit_expr(expr, in_callback):
            for node in walk_exprs(expr):
                if node[0] == "var" and in_callback:
                    referenced.add(node[1])
                if node[0] == "launch":
                    # اطلق بيشتغل في خيط تاني: أي متغير محلي جواه ملتقط
                    for sub in walk_exprs(node[1]):
                        if sub[0] == "var":
                            referenced.add(sub[1])
                if node[0] == "lambda":
                    declared.update(node[1])
                    visit_block(node[2], True)
                if (node[0] == "bin" and node[1] in ("and", "or")) \
                        or node[0] == "elvis":
                    # يمين و/أو/إلفيس بيتلف في لامبدا Java عشان
                    # الشمال يتقيم مرة واحدة: أي محلي جواه ملتقط
                    # ولازم يترقى لحقل لو بيتغير
                    right = node[3] if node[0] == "bin" else node[2]
                    for sub in walk_exprs(right):
                        if sub[0] == "var":
                            referenced.add(sub[1])

        def visit_block(stmts, in_callback):
            for stmt in stmts:
                kind = stmt[0]
                if kind == "let":
                    declared.add(stmt[1])
                if kind == "let_multi":
                    declared.update(t[0] for t in stmt[2] if t[0])
                if kind in ("for_range", "for_in"):
                    declared.add(stmt[1])
                if kind == "fun":
                    if stmt[3]:
                        visit_block(stmt[3], True)  # دالة داخلية = سياق التقاط
                    continue
                if kind == "match":
                    for patterns, _guard, _body in stmt[2]:
                        for pattern in patterns:
                            if pattern[0] == "var":
                                declared.add(pattern[1])
                            elif pattern[0] == "type":
                                declared.add(pattern[2])
                if kind == "class":
                    continue
                for expr in stmt_exprs(stmt):
                    visit_expr(expr, in_callback)
                for block in child_blocks(stmt):
                    visit_block(block, in_callback or kind in
                                ("button", "chip", "listitem", "dialog", "confirm"))

        visit_block(body, False)
        return declared & referenced

    def _is_promoted(self, name):
        return any(name in s for s in self.promoted_stack)

    def _resolve_cls(self, name):
        for frame in reversed(self.cls_scopes):
            if name in frame:
                return frame[name]
        return None

    def _resolve_fn(self, name):
        for frame in reversed(self.fn_scopes):
            if name in frame:
                return frame[name]
        return None

    def _fn_java_name(self, stmt):
        java = self.fn_java_names.get(id(stmt))
        if java is None:
            canonical = self._member_ident(stmt[1])
            if canonical in self.generated_fn_names:
                java = self.fresh(canonical + "__fn")
            else:
                java = canonical
            self.fn_java_names[id(stmt)] = java
            self.generated_fn_names.add(java)
        return java

    @staticmethod
    def _always_exits(stmt):
        """هل الجملة دي بتخرج دايماً (رجع/ارمي/اقطع/كمل) ومفيش سقوط
        بعدها؟ javac بيرفض أي كود بعد خروج مؤكد (unreachable)، فالتحليل
        ده بيمنع توليد return null أو جمل ميتة بعدها."""
        kind = stmt[0]
        if kind in ("return", "throw", "break", "continue"):
            return True
        if kind == "if":
            return (bool(stmt[3])
                    and Codegen._block_always_exits(stmt[2])
                    and Codegen._block_always_exits(stmt[3]))
        if kind == "match":
            for patterns, guard, body in stmt[2]:
                if not Codegen._block_always_exits(body):
                    return False
                if guard is None and any(
                        pattern[0] in ("wildcard", "var")
                        for pattern in patterns):
                    return True  # حالة شاملة: اللي بعدها ميت أصلاً
            return False
        if kind == "try":
            _, body, _catch_name, catch_body, finally_body, _ = stmt
            if finally_body and Codegen._block_always_exits(finally_body):
                return True
            return (Codegen._block_always_exits(body)
                    and (catch_body is None
                         or Codegen._block_always_exits(catch_body)))
        if kind in ("card", "row", "column", "animated", "page", "drawer"):
            return any(isinstance(part, list)
                       and Codegen._block_always_exits(part)
                       for part in stmt[1:])
        return False

    @staticmethod
    def _block_always_exits(body):
        return any(Codegen._always_exits(stmt) for stmt in body or ())

    @staticmethod
    def _needs_return(body):
        return not Codegen._block_always_exits(body)

    # ---------- expressions ----------
    def expr(self, node, container="root"):
        kind = node[0]
        if kind == "__raw":  # داخلي: تعبير Java جاهز (مؤقتات تفكيك/تبديل)
            return node[1]
        if kind == "num":
            v = node[1]
            if isinstance(v, int):
                # بره مدى long (زي -9223372036854775808 اللي بييجي
                # نفي لرقم أكبر من Long.MAX): حرفي long كان بيكسر
                # javac. نموذج أرقام Java أصلاً double/long، فالرقم
                # بيطلع double بنفس تمثيل وقت التشغيل (حد موثق).
                if -9223372036854775808 <= v <= 9223372036854775807:
                    return f"{v}L"
                return repr(float(v))
            return repr(v)
        if kind == "str":
            return java_string(node[1])
        if kind == "bool":
            return "true" if node[1] else "false"
        if kind == "null":
            return "null"
        if kind == "interp":
            parts = [java_string(p) if isinstance(p, str)
                     else f"SahlRT.text({self.expr(p, container)})"
                     for p in node[1]]
            return "(" + " + ".join(parts or ['""']) + ")"
        if kind == "elvis":
            left = self.expr(node[1], container)
            right = self.expr(node[2], container)
            # الشمال بيتقيم مرة واحدة بس (قبل كده نداء دالة كان
            # بيتنادى مرتين) — لفه في Function زي مستقبل الطريقة.
            var = self.fresh("__elvis")
            return (f"((java.util.function.Function<Object, Object>) "
                    f"({var}) -> {var} != null ? {var} : (Object) "
                    f"({right})).apply((Object) ({left}))")
        if kind == "ternary":
            # شرط ? أ : ب — Java ternary بيقيم الفرع المختار بس
            return (f"(SahlRT.truthy({self.expr(node[1], container)}) ? "
                    f"{self.expr(node[2], container)} : "
                    f"{self.expr(node[3], container)})")
        if kind in ("slice", "safe_slice"):
            bounds = ", ".join(
                self.expr(part, container) if part is not None else "null"
                for part in node[2:5])
            fn = "safeSlice" if kind == "safe_slice" else "slice"
            return f"SahlRT.{fn}({self.expr(node[1], container)}, {bounds})"
        if kind == "range":
            step = self.expr(node[4], container) if node[4] is not None \
                else "null"
            return (f"__sahlRange({self.expr(node[1], container)}, "
                    f"{self.expr(node[2], container)}, "
                    f"{'true' if node[3] else 'false'}, {step})")
        if kind == "match_expr":
            return self._match_expr_java(node, container)
        if kind == "safe_index":
            obj, key = node[1], node[2]
            if key[0] == "str":
                # خاصية امتداد/عملية مجموعة على مستقبل ممكن يبقى فاضي
                ext = self._extension_decl(key[1], self._receiver_hint(obj))
                if ext is not None and stmt_extras(ext).get(
                        "extension_property"):
                    recv = self.expr(obj, container)
                    return (f"({recv} == null ? null : "
                            f"{self._extension_call_java(ext, obj, [], {}, node[3], container)})")
                return (f"__sahlSafeGet({self.expr(obj, container)}, "
                        f"{java_string(self._member_ident(key[1]))}, "
                        f"{java_string(key[1])})")
            return (f"__sahlSafeIndex({self.expr(obj, container)}, "
                    f"{self.expr(key, container)})")
        if kind == "var":
            if node[1] in ("نفسه", "this"):
                return "__sahlSelf" if self.extension_receiver else "this"
            if node[1] in ("باي", "أويلر") \
                    and not self.is_local(node[1]) \
                    and node[1] not in self.fields \
                    and node[1] not in self.functions:
                # ثابتا رياضيات (موجة 40 + BP) — متغير/حقل/دالة
                # بنفس الاسم بيظلل الثابت زي المفسر، عشان مفيش
                # برنامج قديم يتكسر (باي كانت دايماً Math.PI حتى
                # لو المستخدم عرفها بنفسه — فجوة تفاضلية)
                return "Math.PI" if node[1] == "باي" else "Math.E"
            # دالة/صنف كقيمة (متغير د = ضعف): الاسم المجرد مش قيمة
            # Java صالحة، فبنلفه في SahlFn بيمرر المعاملات (مع
            # الافتراضيات) — زي المفسر اللي بيرجع الدالة نفسها.
            # متغير محلي/حقل بنفس الاسم بيظلل التعريف.
            if not self.is_local(node[1]) \
                    and node[1] not in self.fields \
                    and node[1] not in self.fn_vars:
                resolved_fn = self._resolve_fn(node[1])
                if resolved_fn is not None or node[1] in self.functions:
                    if resolved_fn is not None:
                        stmt, java_name = resolved_fn
                    else:
                        stmt = self.functions[node[1]]
                        java_name = self._member_ident(node[1])
                    extras = stmt_extras(stmt)
                    return self._callable_value_java(
                        f"{java_name}({{args}})",
                        stmt[2], extras.get("param_defaults", {}),
                        extras.get("param_types", {}), container,
                        variadic=extras.get("variadic"), owner=node[1],
                        kwargs_param=extras.get("kwargs_param"),
                        keyword_only=extras.get("keyword_only", ()))
                info = self._resolve_cls(node[1]) or \
                    self.classes.get(node[1])
                if info is not None and info["kind"] in ("class", "data"):
                    if info["kind"] == "data":
                        fields = self._all_fields(info)
                        params = [f[0] for f in fields]
                        defaults = {f[0]: f[1] for f in fields
                                    if f[1] is not None}
                        param_types = {f[0]: f[2] for f in fields}
                    else:
                        init = self._init_method(info)
                        params = init[2] if init else []
                        defaults = stmt_extras(init).get(
                            "param_defaults", {}) if init else {}
                        param_types = stmt_extras(init).get(
                            "param_types", {}) if init else {}
                    _init = self._init_method(info) \
                        if info["kind"] != "data" else None
                    return self._callable_value_java(
                        f"new {info['java']}({{args}})",
                        params, defaults, param_types, container,
                        variadic=(stmt_extras(_init).get("variadic")
                                  if _init is not None else None),
                        owner=node[1],
                        kwargs_param=(stmt_extras(_init).get(
                            "kwargs_param") if _init is not None else None),
                        keyword_only=(stmt_extras(_init).get(
                            "keyword_only", ())
                            if _init is not None else ()))
                # دالة مدمجة كقيمة (موجة BD): متغير د = طول
                builtin_value = self._builtin_value_java(
                    node[1], container,
                    node[2] if len(node) > 2 else None)
                if builtin_value is not None:
                    return builtin_value
            self._check_known_name(
                node[1], node[2] if len(node) > 2 else None)
            return self.ident(node[1])
        if kind == "yield":
            _, value, _line, delegate = node
            hints = getattr(self, "_yield_hints", [])
            if not hints:
                raise SahlError(
                    "«ولد» لازم تكون جوه دالة مولدة", _line)
            hint = hints[-1]
            hint_java = java_string(hint) if hint else "null"
            if delegate:
                return (f"__sahlYieldFrom("
                        f"{self.expr(value, container)}, {hint_java})")
            value_java = (self.expr(value, container)
                          if value is not None else "null")
            return f"__sahlYieldChecked({value_java}, {hint_java})"
        if kind == "lambda":
            _, params, body = node[:3]
            extras = stmt_extras(node)
            is_gen = body_is_generator(body)
            gen_hint = None
            if is_gen and extras.get("return_type"):
                _base, _args, _n = split_type(
                    self.resolve_hint(extras["return_type"]))
                _wanted = (("مولد_غير_متزامن", "async_generator")
                           if extras.get("is_async")
                           else ("مولد", "generator"))
                if _base not in _wanted:
                    raise SahlError(
                        "الدالة المولدة نوع رجوعها لازم يكون "
                        f"{_wanted[0]}<نوع_القيم>", node[3])
                gen_hint = _args[0] if _args else None
            if not is_gen and extras.get("return_type") and \
                    split_type(self.resolve_hint(
                        extras["return_type"]))[0] in (
                        "مولد", "generator", "مولد_غير_متزامن",
                        "async_generator"):
                raise SahlError(
                    "الدالة المجهولة نوع رجوعها مولد بس جسمها "
                    "مفيهوش ولد", node[3])
            promoted = self._captured_locals(params, body)
            gen_cells = {}
            if is_gen:
                for _n in list(params) + [q for q in promoted
                                          if q not in params]:
                    gen_cells[_n] = self.fresh("__genCell")
            else:
                for name in promoted:
                    if name not in self.fields:
                        self.fields.append(name)
            self.ident_scopes.append(self._shadow_frame(
                [p for p in params if p not in promoted]))
            self.locals_stack.append(set(params))
            self.promoted_stack.append(promoted)
            # معامل بنفس اسم خلية حلقة بيظللها جوه اللامبدا
            saved_cells = self.cell_scopes
            if is_gen:
                self.cell_scopes = list(self.cell_scopes) + [gen_cells]
            if params and self.cell_scopes:
                self.cell_scopes = [
                    {n: h for n, h in frame.items() if n not in params}
                    for frame in self.cell_scopes]
                if is_gen:
                    self.cell_scopes.append(gen_cells)
            saved_scopes = self.scope_stack
            self.scope_stack = []
            self.return_type_stack.append((
                None if is_gen else extras.get("return_type"),
                extras.get("type_params", []),
                extras.get("type_bounds", {})))
            if not hasattr(self, "_yield_hints"):
                self._yield_hints = []
            if is_gen:
                self._yield_hints.append(gen_hint)
            saved_strings = self.string_vars
            self.string_vars = (set(saved_strings) - set(params)) | {
                p for p, hint in extras.get("param_types", {}).items()
                if split_type(self.resolve_hint(hint))[0]
                in ("نص", "string")}
            saved_var_types = dict(self.var_types)
            saved_var_hints = dict(self.var_hints)
            saved_fn_vars = set(self.fn_vars)
            saved_fn_var_params = dict(self.fn_var_params)
            for pname, hint in extras.get("param_types", {}).items():
                self.var_hints[pname] = hint
            self.deferred_level += 1
            try:
                body_lines = self.block(
                    body, container, 3,
                    seed={p: False for p in params})
            finally:
                self.deferred_level -= 1
                if is_gen:
                    self._yield_hints.pop()
            self.scope_stack = saved_scopes
            self.return_type_stack.pop()
            self.promoted_stack.pop()
            self.locals_stack.pop()
            args_name = self.fresh("__args")
            binds = []
            for i, p in enumerate(params):
                hint = extras.get("param_types", {}).get(p)
                if p == extras.get("variadic"):
                    # نداء معروف بيبعت القائمة مربوطة في موضعها؛
                    # نداء ديناميكي خام الزيادة من الموضع ده لآخره
                    raw = (f"({args_name}.length > {i} && "
                           f"{args_name}[{i}] instanceof "
                           f"SahlRT.BoundValue ? ((SahlRT.BoundValue) "
                           f"{args_name}[{i}]).value : "
                           f"SahlRT.listFrom({args_name}, {i}))")
                    value = self.check_expr(raw, hint)
                    if is_gen:
                        binds.append(f"                Object[] {gen_cells[p]} = {{{value}}}; // خلية {p}")
                    elif p in promoted:
                        binds.append(f"                {self.ident(p)} = {value}; // {p}")
                    else:
                        binds.append(f"                Object {self.ident(p)} = {value}; // {p}")
                    continue
                elif p == extras.get("kwargs_param"):
                    raw = (f"({args_name}.length > {i} && "
                           f"{args_name}[{i}] instanceof "
                           f"SahlRT.BoundValue ? ((SahlRT.BoundValue) "
                           f"{args_name}[{i}]).value : SahlRT.map())")
                    value = self.check_expr(raw, hint)
                    if is_gen:
                        binds.append(f"                Object[] {gen_cells[p]} = {{{value}}}; // خلية {p}")
                    elif p in promoted:
                        binds.append(f"                {self.ident(p)} = {value}; // {p}")
                    else:
                        binds.append(f"                Object {self.ident(p)} = {value}; // {p}")
                    continue
                raw = f"{args_name}[{i}]"
                if p in extras.get("param_defaults", {}):
                    self.deferred_level += 1
                    try:
                        default_java = self.expr(
                            extras["param_defaults"][p], container)
                    finally:
                        self.deferred_level -= 1
                    raw = (f"({args_name}.length > {i} ? {args_name}[{i}] "
                           f": {default_java})")
                value = self.check_expr(raw, hint)
                if is_gen:
                    binds.append(f"                Object[] {gen_cells[p]} = {{{value}}}; // خلية {p}")
                elif p in promoted:
                    binds.append(f"                {self.ident(p)} = {value}; // {p}")
                else:
                    binds.append(f"                Object {self.ident(p)} = {value}; // {p}")
            self.ident_scopes.pop()
            self.cell_scopes = saved_cells
            self.string_vars = saved_strings
            self.var_types = saved_var_types
            self.var_hints = saved_var_hints
            self.fn_vars = saved_fn_vars
            self.fn_var_params = saved_fn_var_params
            if is_gen:
                holder_lines = [
                    f"                Object[] {gen_cells[q]} = {{null}}; // خلية {q}"
                    for q in gen_cells if q not in params]
                inner = "\n".join(
                    binds + holder_lines
                    + ["                return "
                       + ("__sahlAsyncGenerator("
                          if extras.get("is_async")
                          else "__sahlGenerator(")
                       + java_string("مولد")
                       + ", (SahlRT.SahlFn) (__genArgs) -> {"]
                    + body_lines + ["                });"])
                fn_java = (f"(SahlRT.SahlFn) ({args_name}) -> {{\n"
                           + inner + "\n            }")
                return fn_java
            inner = "\n".join(binds + body_lines)
            tail = "\n                return null;" if self._needs_return(body) else ""
            fn_java = f"(SahlRT.SahlFn) ({args_name}) -> {{\n" + inner + tail + "\n            }"
            if extras.get("is_async"):
                # موجة EN: غير_متزامن مهمة منظمة زي المفسر (بتتسجل
                # في النطاق المحيط وابن للمهمة الحالية) مش supplyAsync
                # منفصلة بتهرب من النطاق والإلغاء؛ والإطلاق عند
                # النداء مش عند التعريف (قبل كده الجسم كان بيشتغل
                # لحظة تعريف اللامبدا والقيمة مستقبل مش دالة)
                return ("(SahlRT.SahlFn) (__asyncCallArgs) -> "
                        "__sahlLaunchFuture((SahlRT.SahlFn) "
                        "(__asyncArgs) -> SahlRT.callFn("
                        + fn_java + ", __asyncCallArgs))")
            return fn_java
        if kind == "await":
            return f"__sahlAwait({self.expr(node[1], container)})"
        if kind == "launch":
            operand = node[1]
            if operand[0] == "lambda":
                return f"__sahlLaunch({self.expr(operand, container)})"
            if operand[0] == "var" and operand[1] in self.functions:
                call = self._function_call_java(
                    operand[1], [], None, container, {}, node[2])
                return (f"__sahlLaunch((SahlRT.SahlFn) (__launchArgs) -> "
                        f"{{ return {call}; }})")
            inner = self.expr(operand, container)
            if operand[0] == "call":
                return (f"__sahlLaunch((SahlRT.SahlFn) (__launchArgs) -> "
                        f"{{ return {inner}; }})")
            return (f"__sahlLaunch((SahlRT.SahlFn) (__launchArgs) -> "
                    f"{{ return __sahlCallValue({inner}); }})")
        if kind == "cancel_expr":
            if node[1] is None:
                return "__sahlCancelCurrent()"
            return f"__sahlCancel({self.expr(node[1], container)})"
        if kind == "scope_expr":
            return self._scope_expr_java(node, container)
        if kind == "list":
            if any(x[0] == "spread" for x in node[1]):
                inner = ", ".join(
                    f"SahlRT.spread({self.expr(x[1], container)})"
                    if x[0] == "spread" else self.expr(x, container)
                    for x in node[1])
                return f"SahlRT.listSpread({inner})"
            inner = ", ".join(self.expr(x, container) for x in node[1])
            return f"SahlRT.list({inner})"
        if kind == "set":
            if any(x[0] == "spread" for x in node[1]):
                inner = ", ".join(
                    f"SahlRT.spread({self.expr(x[1], container)})"
                    if x[0] == "spread" else self.expr(x, container)
                    for x in node[1])
                return f"SahlRT.setOf(SahlRT.listSpread({inner}))"
            inner = ", ".join(self.expr(x, container) for x in node[1])
            return f"SahlRT.setLiteral({inner})"
        if kind == "dict":
            if any(k[0] == "spread" for k, _v in node[1]):
                parts = []
                for k, v in node[1]:
                    if k[0] == "spread":
                        parts.append(
                            f"SahlRT.spreadMap({self.expr(k[1], container)}), null")
                    else:
                        parts.append(
                            f"{self.expr(k, container)}, "
                            f"{self.expr(v, container)}")
                return f"SahlRT.mapSpread({', '.join(parts)})"
            inner = ", ".join(
                f"{self.expr(k, container)}, {self.expr(v, container)}" for k, v in node[1])
            return f"SahlRT.map({inner})"
        if kind == "index":
            obj, key = node[1], node[2]
            if key[0] == "str" and key[1] in (
                    "منتهية", "انتهت", "ملغاة", "مقفولة", "سعة", "طول",
                    "done", "isDone", "isCancelled", "closed", "capacity",
                    "length") \
                    and self._receiver_hint(obj) not in self.classes:
                return (f"__sahlMemberGet({self.expr(obj, container)}, "
                        f"{java_string(self._member_ident(key[1]))}, "
                        f"{java_string(key[1])})")
            if key[0] == "str":
                # صنف متداخل: نتيجة.نجاح (كقيمة صنف)
                if obj[0] == "var" and obj[1] in self.classes and \
                        key[1] in self.classes:
                    return self.classes[key[1]]["java"] + ".class"
                if obj[0] == "var" and obj[1] in self.classes and \
                        not self.is_local(obj[1]):
                    _info = self.classes[obj[1]]
                    _sf = self._static_field_decl(_info, key[1])
                    if _sf is not None:
                        return (f"{_sf[0]['java']}."
                                f"{self._member_ident(key[1])}")
                    _sm = self._static_method_decl(_info, key[1])
                    if _sm is not None:
                        _owner, _method = _sm
                        _mex = stmt_extras(_method)
                        return self._callable_value_java(
                            f"{_owner['java']}."
                            f"{self._member_ident(key[1])}({{args}})",
                            _method[2], _mex.get("param_defaults", {}),
                            _mex.get("param_types", {}), container,
                            variadic=_mex.get("variadic"), owner=key[1],
                            kwargs_param=_mex.get("kwargs_param"),
                            keyword_only=_mex.get("keyword_only", ()))
                hint = self._receiver_hint(obj)
                own_method = self._method_decl(key[1], hint) if hint else None
                own_field = False
                if hint in self.classes:
                    own_field = any(f[0] == key[1] for f in
                                    self._all_fields(self.classes[hint]))
                ext = self._extension_decl(key[1], hint)
                if ext is not None and not own_method and not own_field:
                    if stmt_extras(ext).get("extension_property"):
                        return self._extension_call_java(
                            ext, obj, [], {}, node[3], container)
                    recv = self.expr(obj, container)
                    dispatcher = self._extension_dispatcher_name(key[1])
                    return (f"(SahlRT.SahlFn) (__extArgs) -> "
                            f"{dispatcher}({recv}, __extArgs)")
                if key[1] in self._SET_METHODS and not own_method \
                        and not own_field and hint not in self.classes:
                    recv = self.expr(obj, container)
                    return (f"__sahlSetMemberValue({recv}, "
                            f"{java_string(self._member_ident(key[1]))}, "
                            f"{java_string(key[1])})")
                if key[1] in COLLECTION_METHODS and not own_method \
                        and not own_field and hint not in self.classes:
                    # المفسر: مفتاح قاموس/حقل نسخة بنفس اسم عملية
                    # مجموعة بيكسب العملية (قاموس["عدد"] قيمة مش
                    # دالة عد). النوع مش معروف هنا، فالحسم وقت
                    # التشغيل في __sahlCollMember.
                    recv = self.expr(obj, container)
                    op = COLLECTION_METHODS[key[1]]
                    return (f"__sahlCollMember({recv}, "
                            f"{java_string(self._member_ident(key[1]))}, "
                            f"{java_string(key[1])}, {java_string(op)})")
            if key[0] == "str" and own_method is not None \
                    and not own_field and hint in self.classes:
                # طريقة كقيمة على مستقبل معروف النوع: SahlFn مربوط
                # بالنسخة (تتقيم مرة واحدة) وبيملأ الافتراضيات —
                # قبل كده كان بيطلع ((Cls) س).طريقة من غير أقواس
                # وjavac يفشل. الحقل بنفس الاسم بيكسب الطريقة.
                mex = stmt_extras(own_method)
                mangled = self._member_ident(key[1])
                if key[1] in ("انشئ", "بناء"):
                    owner = self._init_owner(hint, key[1])
                    if owner is not None:
                        mangled = self._init_ident(owner, key[1])
                if obj[0] == "var" and obj[1] in ("نفسه", "this"):
                    template = f"this.{mangled}({{args}})"
                    return self._callable_value_java(
                        template, own_method[2],
                        mex.get("param_defaults", {}),
                        mex.get("param_types", {}), container,
                        variadic=mex.get("variadic"), owner=key[1],
                        kwargs_param=mex.get("kwargs_param"),
                        keyword_only=mex.get("keyword_only", ()))
                if obj[0] == "var" and obj[1] in ("الأب", "فوق", "super"):
                    template = f"super.{mangled}({{args}})"
                    return self._callable_value_java(
                        template, own_method[2],
                        mex.get("param_defaults", {}),
                        mex.get("param_types", {}), container,
                        variadic=mex.get("variadic"), owner=key[1],
                        kwargs_param=mex.get("kwargs_param"),
                        keyword_only=mex.get("keyword_only", ()))
                cls = self.classes[hint]["java"]
                recv_var = self.fresh("__recv")
                inner = self._callable_value_java(
                    f"(({cls}) {recv_var}).{mangled}({{args}})",
                    own_method[2], mex.get("param_defaults", {}),
                    mex.get("param_types", {}), container,
                    variadic=mex.get("variadic"), owner=key[1])
                return (f"((java.util.function.Function<Object, Object>) "
                        f"({recv_var}) -> {inner})"
                        f".apply({self.expr(obj, container)})")
            if obj[0] == "var" and key[0] == "str":
                if obj[1] in ("الأب", "فوق", "super"):
                    parent = (self.classes.get(
                        self.current_class.get("parent") or "")
                        if self.current_class else None)
                    if parent is not None and not any(
                            f[0] == key[1]
                            for f in self._all_fields(parent)):
                        return (f"__sahlGetMember(this, "
                                f"{java_string(self._member_ident(key[1]))}, "
                                f"{java_string(key[1])})")
                    return f"super.{self._member_ident(key[1])}"
                if obj[1] in ("نفسه", "this"):
                    if self.extension_receiver:
                        hint = self._receiver_hint(obj)
                        if hint in self.classes:
                            cls = self.classes[hint]["java"]
                            return f"(({cls}) __sahlSelf).{self._member_ident(key[1])}"
                        return (f"__sahlGetMember(__sahlSelf, "
                                f"{java_string(self._member_ident(key[1]))}, "
                                f"{java_string(key[1])})")
                    if self.current_class is not None and \
                            self.current_class["kind"] == "enum":
                        member = {"الاسم": "__sahlName", "name": "__sahlName",
                                  "القيمة": "__sahlValue",
                                  "value": "__sahlValue"}.get(key[1])
                        if member:
                            return f"this.{member}"
                        if key[1] in ("الترتيب", "ordinal"):
                            return "((long) this.ordinal())"
                    if self.current_class is not None and not any(
                            f[0] == key[1] for f in
                            self._all_fields(self.current_class)):
                        return (f"__sahlGetMember(this, "
                                f"{java_string(self._member_ident(key[1]))}, "
                                f"{java_string(key[1])})")
                    return f"this.{self._member_ident(key[1])}"
                if obj[1] in self.classes:
                    info = self.classes[obj[1]]
                    if info["kind"] in ("enum", "interface"):
                        return f"{info['java']}.{self._member_ident(key[1])}"
                if obj[1] in self.var_types:
                    info = self.classes[self.var_types[obj[1]]]
                    cls = info["java"]
                    is_enum = info["kind"] == "enum"
                    if is_enum and key[1] in ("الترتيب", "ordinal"):
                        return f"((long) (({cls}) {self.ident(obj[1])}).ordinal())"
                    # حقل مش معلن على نوع معروف: وصول مباشر كان
                    # بيكسر javac بدل خطأ عربي وقت التشغيل (أو سمة
                    # ديناميكية اتعينت قبل كده) — الحسم العام تحت
                    if is_enum or any(f[0] == key[1] for f in
                                      self._all_fields(info)) or \
                            self._static_field_decl(info, key[1]):
                        member = {"الاسم": "__sahlName", "name": "__sahlName",
                                  "القيمة": "__sahlValue", "value": "__sahlValue"}.get(
                                      key[1], self._member_ident(key[1])) if is_enum \
                            else self._member_ident(key[1])
                        return f"(({cls}) {self.ident(obj[1])}).{member}"
            if key[0] == "str":
                # وصول بنقطة (س.حقل): المستقبل ممكن يكون نسخة صنف
                # جاية من دالة/قائمة من غير نوع معروف للمترجم
                # (زي مقطع_عند(0).اسم_المقطع في مثال الموسيقى)،
                # أو قاموس. __sahlGetMember بيغطي الاتنين: قاموس/
                # قائمة/نص عبر SahlRT.get، ونسخة صنف عبر انعكاس
                # على الحقل المموه. SahlRT.get لوحده كان بيرمي
                # «مفيش عنصر» على أي نسخة صنف (كراش موسيقى wave7).
                return (f"__sahlGetMember({self.expr(obj, container)}, "
                        f"{java_string(self._member_ident(key[1]))}, "
                        f"{java_string(key[1])})")
            return f"SahlRT.get({self.expr(obj, container)}, {self.expr(key, container)})"
        if kind == "incdec":
            _, target, delta, prefix, line = node
            self._check_const_assign(target, line)
            delta_java = f"{delta}L"
            if target[0] == "var":
                ident = self.ident(target[1])
                updated = f"SahlRT.inc({ident}, {delta_java})"
                if target[1] in self.var_hints:
                    updated = self.check_expr(
                        updated, self.var_hints[target[1]])
                if prefix:
                    return f"({ident} = {updated})"
                # القيمة القديمة: الجديد ناقص الدلتا (تعيين Java
                # تعبير بيرجع الجديد) — من غير تقييم الهدف مرتين
                return (f"SahlRT.incBack({ident} = {updated}, "
                        f"{delta_java})")
            if target[1][0] == "var" and target[2][0] == "str" \
                    and target[1][1] in self.classes \
                    and not self.is_local(target[1][1]):
                _sf = self._static_field_decl(
                    self.classes[target[1][1]], target[2][1])
                if _sf is not None:
                    _ref = (f"{_sf[0]['java']}."
                            f"{self._member_ident(target[2][1])}")
                    _upd = f"SahlRT.inc({_ref}, {delta_java})"
                    if prefix:
                        return f"({_ref} = {_upd})"
                    return (f"SahlRT.incBack({_ref} = {_upd}, "
                            f"{delta_java})")
            obj = self.expr(target[1], container)
            if target[2][0] == "str":
                key_java = java_string(self._member_ident(target[2][1]))
                name_java = java_string(target[2][1])
            else:
                key_java = self.expr(target[2], container)
                name_java = "null"
            safe = "true" if target[0] == "safe_index" else "false"
            return (f"__sahlIncDec({obj}, {key_java}, {name_java}, "
                    f"{delta_java}, {'true' if prefix else 'false'}, "
                    f"{safe})")
        if kind == "unary":
            _, op, sub, _ = node
            if op == "-":
                return f"SahlRT.neg({self.expr(sub, container)})"
            if op == "~":
                return f"SahlRT.bitNot({self.expr(sub, container)})"
            return f"(!SahlRT.truthy({self.expr(sub, container)}))"
        if kind == "bin":
            _, op, left, right, _ = node
            l, r = self.expr(left, container), self.expr(right, container)
            if op == "in":
                return f"__sahlContains({r}, {l})"
            if op == "notin":
                return f"(!__sahlContains({r}, {l}))"
            if op in ("and", "or"):
                # دلالة قيمة زي المفسر: 5 و 3 = 3، 0 أو "بديل" =
                # "بديل" (قبل كده Java كانت بترجع منطقي). الشمال
                # بيتقيم مرة واحدة واليمين بس لو لازم (قصر دائرة).
                var = self.fresh("__logic")
                cond = f"SahlRT.truthy({var})" if op == "and" \
                    else f"!SahlRT.truthy({var})"
                return (f"((java.util.function.Function<Object, Object>) "
                        f"({var}) -> {cond} ? (Object) ({r}) : {var})"
                        f".apply((Object) ({l}))")
            return {
                "+": f"SahlRT.add({l}, {r})",
                "-": f"SahlRT.sub({l}, {r})",
                "*": f"SahlRT.mul({l}, {r})",
                "**": f"SahlRT.pow({l}, {r})",
                "/": f"SahlRT.div({l}, {r})",
                "//": f"SahlRT.idiv({l}, {r})",
                "%": f"SahlRT.mod({l}, {r})",
                "==": f"SahlRT.eq({l}, {r})",
                "!=": f"(!SahlRT.eq({l}, {r}))",
                "<": f"SahlRT.cmpOp({l}, {r}, \"<\")",
                ">": f"SahlRT.cmpOp({l}, {r}, \">\")",
                "<=": f"SahlRT.cmpOp({l}, {r}, \"<=\")",
                ">=": f"SahlRT.cmpOp({l}, {r}, \">=\")",
                "&": f"SahlRT.bitAnd({l}, {r})",
                "|": f"SahlRT.bitOr({l}, {r})",
                "^": f"SahlRT.bitXor({l}, {r})",
                "<<": f"SahlRT.shiftLeft({l}, {r})",
                ">>": f"SahlRT.shiftRight({l}, {r})",
            }[op]
        if kind in ("call", "safe_call"):
            _, callee, args, line = node[:4]
            type_args = node[4] if len(node) > 4 else None
            kwargs = node[5] if len(node) > 5 and isinstance(node[5], dict) else {}
            if kind == "safe_call" and callee[0] == "safe_index" \
                    and callee[2][0] == "str":
                recv = self.expr(callee[1], container)
                inner = self._method_call_java(
                    callee[1], callee[2][1], args, kwargs, line, container)
                return f"({recv} == null ? null : {inner})"
            if any(a[0] == "spread" for a in args):
                if kind == "safe_call" and callee[0] == "safe_index" \
                        and callee[2][0] == "str":
                    recv = self.expr(callee[1], container)
                    var = self.fresh("__safeRecv")
                    inner_callee = ("safe_index", ("__raw", var),
                                    callee[2], callee[3])
                    inner = self._spread_call_java(
                        inner_callee, args, kwargs, line, container)
                    return (f"((java.util.function.Function<Object, "
                            f"Object>) ({var}) -> {var} == null ? null "
                            f": {inner}).apply((Object) ({recv}))")
                return self._spread_call_java(
                    callee, args, kwargs, line, container,
                    safe=(kind == "safe_call"))
            if kind == "safe_call":
                fn_java = self.expr(callee, container)
                if kwargs:
                    raise SahlError(
                        "النداء الآمن بمعاملات مسماة محتاج دالة معروفة", line)
                extra = "".join(f", {self.expr(a, container)}" for a in args)
                return (f"({fn_java} == null ? null : "
                        f"SahlRT.callFn({fn_java}{extra}))")
            arg_str = ", ".join(self.expr(a, container) for a in args)
            if callee[0] == "var":
                name = callee[1]
                if name in ("الأب", "فوق", "super"):
                    # نداء بناء الأب بيتحول لـ super(...) في مولد الصنف
                    return "null /* الأب(...) */"
                if name in ("من_نوع", "is_type"):
                    bound = self._bind_call_nodes(
                        name, ["قيمة", "نوع"], {}, args, kwargs, line)
                    hint_node = bound[1]
                    if hint_node[0] == "str":
                        hint = self.resolve_hint(hint_node[1])
                    elif hint_node[0] == "var" and hint_node[1] in self.classes:
                        hint = hint_node[1]
                    elif hint_node[0] == "index" and hint_node[2][0] == "str" \
                            and hint_node[2][1] in self.classes:
                        hint = hint_node[2][1]
                    else:
                        return (f"__sahlIsType({self.expr(bound[0], container)}, "
                                f"SahlRT.text({self.expr(hint_node, container)}))")
                    return (f"__sahlIsType({self.expr(bound[0], container)}, "
                            f"{java_string(hint)})")
                if name in ("تعليقات", "annotations"):
                    bound = self._bind_call_nodes(
                        name, ["هدف"], {}, args, kwargs, line)
                    target = bound[0]
                    if target[0] == "str":
                        return f"__sahlAnnotations({java_string(target[1])})"
                    if target[0] == "var" and target[1] in \
                            self.annotations_registry:
                        return f"__sahlAnnotations({java_string(target[1])})"
                    return f"__sahlAnnotationsOf({self.expr(target, container)})"
                if name in ("عنده_تعليق", "has_annotation"):
                    bound = self._bind_call_nodes(
                        name, ["هدف", "اسم"], {}, args, kwargs, line)
                    target, wanted = bound
                    wanted_java = self.expr(wanted, container)
                    if target[0] == "str":
                        return (f"__sahlHasAnnotationNamed("
                                f"{java_string(target[1])}, {wanted_java})")
                    if target[0] == "var" and target[1] in \
                            self.annotations_registry:
                        return (f"__sahlHasAnnotationNamed("
                                f"{java_string(target[1])}, {wanted_java})")
                    return (f"__sahlHasAnnotationValue("
                            f"{self.expr(target, container)}, {wanted_java})")
                if name in COLLECTION_BUILTINS and name not in self.functions \
                        and name not in self.classes:
                    second = "تنازلي" if COLLECTION_BUILTINS[name] == \
                        "sorted" else "ابتدائية"
                    params = ["مجموعة", "دالة", second]
                    defaults = {"دالة": ("null", line),
                                second: ("null", line)}
                    nodes = self._bind_call_nodes(name, params, defaults,
                                                  args, kwargs, line)
                    while len(nodes) > 1 and nodes[-1][0] == "null" \
                            and params[len(nodes) - 1] not in kwargs:
                        nodes.pop()
                    parts = ", ".join(self.expr(a, container) for a in nodes)
                    return (f"__sahlColl({self.expr(nodes[0], container)}, "
                            f"{java_string(COLLECTION_BUILTINS[name])}"
                            f"{', ' + ', '.join(self.expr(a, container) for a in nodes[1:]) if len(nodes) > 1 else ''})")
                if kwargs and name not in self.classes \
                        and name not in self.functions \
                        and name not in self.fn_vars \
                        and name not in ("قناة", "channel", "تدفق", "flow",
                                         "نام", "sleep", "ابث", "emit",
                                         "من_نوع", "is_type", "تعليقات",
                                         "annotations", "عنده_تعليق",
                                         "has_annotation") \
                        and name not in WAVE8_PARAMS:
                    raise SahlError(
                        f"الدالة «{name}» مابتاخدش معاملات مسماة", line)
                if name == "نص_عرض":
                    return f"SahlUI.textView({container}, {arg_str or chr(34) + chr(34)})"
                if name == "حقل_ادخال":
                    return f"SahlUI.input({container}, {arg_str or chr(34) + chr(34)})"
                if name in ("حقل_سري", "secret_input"):
                    return f"SahlUI.secretInput({container}, {arg_str or chr(34) + chr(34)})"
                if name == "شريط_تقدم":
                    return f"SahlUI.progress({container}, {arg_str or '0L'})"
                if name == "مفتاح":
                    return f"SahlUI.toggle({container}, {arg_str or chr(34) + chr(34)})"
                if name in ("بحث", "search"):
                    return f"SahlUI.search({container}, {arg_str or chr(34) + chr(34)})"
                if name == "محرر_كود":
                    return f"SahlDev.editor({container}, {arg_str or chr(34) + chr(34)})"
                if name == "ترمينال":
                    return f"SahlDev.terminal({container})"
                if name == "شجرة_مشروع":
                    return f"SahlDev.projectTree({container}, {arg_str})"
                if name in ("صورة", "image"):
                    return f"SahlDesign.image({container}, {arg_str})"
                if name in ("ايقونة_ملف", "icon_file"):
                    return f"SahlDesign.iconFile({container}, {arg_str})"
                if name in ("شكل", "shape"):
                    return f"SahlDesign.shape({container}, {arg_str})"
                if name in ("شعار_متدرج", "logo"):
                    return f"SahlDesign.logoMark({container}, {arg_str})"
                if name in ("شبكة", "grid"):
                    return f"SahlDesign.grid({container}, {arg_str or '2L'})"
                if name in ("مطلق", "absolute"):
                    return f"SahlDesign.absolute({container}, {arg_str or '220L'})"
                if name in ("مجموعة_اعدادات", "settings_group"):
                    return f"SahlDesign.group({container}, {arg_str or chr(34) + chr(34)})"
                # موجة 15 واجهة غنية: مكونات حاوية (نماذج/حالات/قوائم)
                if name in WAVE15_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE15_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة 37 أندرويد وتصميم: منتقيات ومكونات هادية (حاوية)
                if name in WAVE37_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE37_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة 38 أندرويد وتصميم: منتقيات ومكونات تفاعلية (حاوية)
                if name in WAVE38_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE38_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة 39 أندرويد وتصميم: زجاج تفاعلي ومكونات حية (حاوية)
                if name in WAVE39_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE39_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة 40 أندرويد وتصميم: رسوم متقدمة وتقويم وكانبان (حاوية)
                if name in WAVE40_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE40_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة 41 أندرويد وتصميم: رسوم ومنتقيات وزجاج ووسائط (حاوية)
                if name in WAVE41_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE41_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة 42 أندرويد وتصميم: رسوم وحقول وزجاج وويب (حاوية)
                if name in WAVE42_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE42_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة 43 أندرويد وتصميم: رسوم ومنتقيات وزجاج (حاوية)
                if name in WAVE43_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE43_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة S أندرويد وتصميم: رسوم ومنتقيات وزجاج (حاوية)
                if name in WAVE_S_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_S_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة E ألعاب/وسائط/ذكاء/ويب (حاوية)
                if name in WAVE_E_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_E_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة G صحة/مال/دراسة/سفر (حاوية)
                if name in WAVE_G_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_G_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة J بيت/تسوق/مجتمع/عمل (حاوية)
                if name in WAVE_J_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_J_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة P تدفق/قراءة/تنظيم (حاوية)
                if name in WAVE_P_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_P_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة V أندرويد وتصميم: رسوم ومنتقيات وحقول وزجاج (حاوية)
                if name in WAVE_V_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_V_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة Y أندرويد وتصميم: رسوم ومنتقيات وزجاج ولوحات (حاوية)
                if name in WAVE_Y_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_Y_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة AB أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_AB_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_AB_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة AE أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_AE_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_AE_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة AH أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_AH_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_AH_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة AK أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_AK_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_AK_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة AN أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_AN_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_AN_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة AQ أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_AQ_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_AQ_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة AT أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_AT_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_AT_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة AW أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_AW_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_AW_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة AZ أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_AZ_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_AZ_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة BC أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_BC_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_BC_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة BF أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_BF_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_BF_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة BK أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_BK_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_BK_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة BN أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_BN_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_BN_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة BS أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_BS_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_BS_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة BX أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_BX_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_BX_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة CF أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_CF_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_CF_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة CP أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_CP_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_CP_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة CT أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_CT_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_CT_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة CZ أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_CZ_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_CZ_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة DF أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_DF_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_DF_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة DJ أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_DJ_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_DJ_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة DO أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_DO_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_DO_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة DT أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_DT_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_DT_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة DY أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_DY_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_DY_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة ED أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_ED_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_ED_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة EJ أندرويد وتصميم: رسوم ومنتقيات ولوحات (حاوية)
                if name in WAVE_EJ_CONTAINER and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    java_fn = WAVE_EJ_CONTAINER[name]
                    return (f"{java_fn}({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                # موجة 13 تصميم: أزرار/بطاقات متدرجة وزجاجية (حاوية)
                if name in ("زر_متدرج", "gradient_button"):
                    return f"SahlDesign.gradientButton({container}, {arg_str})"
                if name in ("زر_زجاجي", "glass_button"):
                    return f"SahlDesign.glassButton({container}, {arg_str})"
                if name in ("بطاقة_متدرجة", "gradient_card_fn"):
                    return (f"SahlDesign.gradientCard({container}"
                            f"{', ' + arg_str if arg_str else ', null'})")
                if name in ("بطاقة_زجاجية", "liquid_glass_card"):
                    return (f"SahlDesign.liquidGlass({container}"
                            f"{', ' + arg_str if arg_str else ', null'})")
                if name in ("شاشة_محادثة", "chat_screen"):
                    return f"SahlChat.chatScreen({container}, {arg_str})"
                if name in ("متصفح", "عارض_ويب", "webview", "browser"):
                    return f"SahlWeb.browser({container}, {arg_str or chr(34) + chr(34)})"
                if name in ("بطاقة_ويب", "web_card"):
                    if not 1 <= len(args) <= 2:
                        raise SahlError(
                            "بطاقة_ويب بتاخد رابط وخيارات اختيارية: "
                            "بطاقة_ويب(\"https://example.com\") أو "
                            "بطاقة_ويب(رابط، {\"ارتفاع\": 320، "
                            "\"داكن\": \"تلقائي\"})", line)
                    opts = (self.expr(args[1], container)
                            if len(args) == 2 else "null")
                    return (f"SahlWeb.webCard({container}, "
                            f"{self.expr(args[0], container)}, {opts})")
                if name in ("متصفح_جيكو", "geckoview"):
                    return (f"com.sahl.deps.SahlGecko.browser({container}, "
                            f"{arg_str or chr(34) + chr(34)})")
                if name in ("متصفح_جيكو_متخفي", "gecko_private"):
                    return (f"com.sahl.deps.SahlGecko.browserPrivate("
                            f"{container}, {arg_str or chr(34) + chr(34)})")
                if name in ("كاميرا_احترافية", "camerax"):
                    return (f"com.sahl.deps.SahlCameraX.camera({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                if name in ("مشغل_احترافي", "media3_player"):
                    return (f"com.sahl.deps.SahlMedia3.player({container}, "
                            f"{arg_str or chr(34) + chr(34)})")
                if name in ("فيديو", "video"):
                    return f"SahlMedia.video({container}, {arg_str})"
                if name in ("خريطة", "map"):
                    return f"SahlMedia.map({container}, {arg_str})"
                if name in ("رسم_بياني", "chart"):
                    if not 2 <= len(args) <= 4:
                        raise SahlError(
                            "رسم_بياني بياخد نوع وقيم وتسميات وعنوان "
                            "اختياريين: رسم_بياني(\"دائري\"، [1، 2]، "
                            "[\"أ\"، \"ب\"]، \"عنوان\")", line)
                    return f"SahlMedia.chart({container}, {arg_str})"
                if name in ("لوحة_لعبة", "game_canvas"):
                    if len(args) > 2:
                        raise SahlError(
                            "لوحة_لعبة بتاخد ارتفاع ولون خلفية اختياريين: "
                            "لوحة_لعبة(440) أو لوحة_لعبة(440, \"#0E1B16\")",
                            line)
                    return (f"SahlGame.gameCanvas({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                if name in WAVE21_CONTAINER:
                    if len(args) > 2:
                        raise SahlError(
                            "عرض_ثلاثي_حقيقي بياخد ارتفاع ولون اختياريين: "
                            "عرض_ثلاثي_حقيقي(280) أو "
                            "عرض_ثلاثي_حقيقي(280, \"#256B57\")",
                            line)
                    return (f"SahlWave21.glView({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                if name in WAVE11_CONTAINER:
                    if len(args) > 2:
                        raise SahlError(
                            "منظر_ثلاثي بياخد ارتفاع وشكل اختياريين: "
                            "منظر_ثلاثي(280) أو منظر_ثلاثي(280, \"منشور\")",
                            line)
                    return (f"SahlWave11Lang.view3d({container}"
                            f"{', ' + arg_str if arg_str else ''})")
                if name in ("منطقة_تفاعلية", "reactive_region"):
                    if len(args) != 1:
                        raise SahlError(
                            "منطقة_تفاعلية بتاخد دالة بناء واحدة: "
                            "منطقة_تفاعلية(دالة() { ... })")
                    if args[0][0] in ("num", "str", "bool", "list", "dict", "null"):
                        raise SahlError(
                            "منطقة_تفاعلية محتاجة دالة بناء، مش قيمة ثابتة: "
                            "منطقة_تفاعلية(دالة() { ... })")
                    builder = self.expr(args[0], "SahlUI.currentRoot()")
                    return f"SahlUI.reactiveRegion({container}, {builder})"
                if name in ("قائمة_معاد_تدويرها", "recycling_list"):
                    if len(args) not in (2, 3):
                        raise SahlError(
                            "قائمة_معاد_تدويرها بتاخد عناصر ودالة صف "
                            "(وارتفاع اختياري): قائمة_معاد_تدويرها(عناصر, "
                            "دالة(عنصر, موضع) { ... })")
                    if args[1][0] in ("num", "str", "bool", "list", "dict", "null"):
                        raise SahlError(
                            "قائمة_معاد_تدويرها محتاجة دالة صف: "
                            "دالة(عنصر, موضع) { ... }")
                    items = self.expr(args[0], container)
                    builder = self.expr(args[1], "SahlUI.currentRoot()")
                    height = self.expr(args[2], container) if len(args) == 3 else "null"
                    return (f"SahlUI.recyclingList({container}, {items}, "
                            f"{builder}, {height})")
                if name == "بصمة" and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    # بصمة(نص) هاش تشفير (قديم)؛ بصمة(عنوان، دالة)
                    # أو بصمة() بصمة حيوية — التمييز بنوع القيمة
                    if len(args) > 3:
                        raise SahlError(
                            "الدالة «بصمة» بتاخد لحد 3 قيم، جالها "
                            f"{len(args)}", line)
                    return f"SahlAndroid.biometricOrHash({arg_str})"
                if name in WAVE15_ARITY and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    lo, hi, java_fn = WAVE15_ARITY[name]
                    if not lo <= len(args) <= hi:
                        want = str(lo) if lo == hi else f"{lo}..{hi}"
                        raise SahlError(
                            f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(args)}",
                            line)
                    return f"{java_fn}({arg_str})"
                if name in WAVE13_ARITY and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    lo, hi, java_fn = WAVE13_ARITY[name]
                    if not lo <= len(args) <= hi:
                        want = str(lo) if lo == hi else f"{lo}..{hi}"
                        raise SahlError(
                            f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(args)}",
                            line)
                    return f"{java_fn}({arg_str})"
                if name in WAVE11_ARITY and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    lo, hi, java_fn = WAVE11_ARITY[name]
                    if not lo <= len(args) <= hi:
                        want = str(lo) if lo == hi else f"{lo}..{hi}"
                        raise SahlError(
                            f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(args)}",
                            line)
                    return f"{java_fn}({arg_str})"
                if name in GAME_ARITY and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    lo, hi, java_fn = GAME_ARITY[name]
                    if not lo <= len(args) <= hi:
                        want = str(lo) if lo == hi else f"{lo}..{hi}"
                        raise SahlError(
                            f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(args)}",
                            line)
                    if name in ("عند_رسم", "on_game_draw", "عند_لمس",
                                "on_game_touch") and len(args) == 2 \
                            and args[1][0] in ("num", "str", "bool",
                                               "list", "dict", "null"):
                        raise SahlError(
                            f"«{name}» محتاجة دالة رد: "
                            f"{name}(لوحة، دالة(...) {{ ... }})", line)
                    return f"{java_fn}({arg_str})"
                if name in ANDROID_ARITY and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    lo, hi, java_fn = ANDROID_ARITY[name]
                    if not lo <= len(args) <= hi:
                        want = str(lo) if lo == hi else f"{lo}..{hi}"
                        raise SahlError(
                            f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(args)}",
                            line)
                    if name in ("عند_رابط", "on_deep_link", "عند_مشاركة",
                                "on_share", "عند_اجراء_اشعار", "موقعي",
                                "my_location", "تابع_موقعي",
                                "watch_location") and args \
                            and args[0][0] in ("num", "str", "bool",
                                               "list", "dict", "null"):
                        raise SahlError(
                            f"«{name}» محتاجة دالة رد: "
                            f"{name}(دالة(بيانات) {{ ... }})", line)
                    return f"{java_fn}({arg_str})"
                if name in WAVE8_PARAMS and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    params = WAVE8_PARAMS[name]
                    defaults = {p: ("null", line)
                                for p in params[STD_ARITY[name][0]:]}
                    if name in ("نتيجة_نجاح", "result_ok", "ok_result"):
                        defaults = {params[0]: ("null", line)}
                    nodes = self._bind_call_nodes(
                        name, params, defaults, args, kwargs, line)
                    while len(nodes) > 1 and nodes[-1][0] == "null" \
                            and params[len(nodes) - 1] not in kwargs:
                        nodes.pop()
                    parts = []
                    for idx, node in enumerate(nodes):
                        if idx == 0 and name in WAVE8_CLASS_TARGET \
                                and node[0] == "var" \
                                and node[1] in self.classes:
                            parts.append(java_string(node[1]))
                        else:
                            parts.append(self.expr(node, container))
                    return f"{STD_ARITY[name][2]}({', '.join(parts)})"
                if name in STD_ARITY and name not in self.functions \
                        and name not in self.classes \
                        and name not in self.fn_vars:
                    lo, hi, java_fn = STD_ARITY[name]
                    if not lo <= len(args) <= hi:
                        want = str(lo) if lo == hi else f"{lo}..{hi}"
                        raise SahlError(
                            f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(args)}")
                    return f"{java_fn}({arg_str})"
                if name in UI_ARITY:
                    lo, hi, java_fn = UI_ARITY[name]
                    if not lo <= len(args) <= hi:
                        want = str(lo) if lo == hi else f"{lo}..{hi}"
                        raise SahlError(
                            f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(args)}")
                    parts = [self.expr(a, container) for a in args]
                    if name in ("تفاعلي", "state") and not parts:
                        parts = ["null"]
                    if name == "عداد_حالة" and not parts:
                        parts = ["0L"]
                    if name == "زود_الحالة" and len(parts) == 1:
                        parts.append("1L")
                    return f"{java_fn}({', '.join(parts)})"
                if name in self.classes and not self.is_local(name) \
                        and name not in self.fields:
                    return self._construct_java(name, args, type_args,
                                                container, kwargs, line)
                if (name in self.functions or self._resolve_fn(name)) \
                        and not self.is_local(name) \
                        and name not in self.fields:
                    return self._function_call_java(name, args, type_args,
                                                   container, kwargs, line)
                if name in BUILTINS and BUILTINS[name] \
                        and name not in self.fn_vars:
                    # عدد قيم المدمجات الأساسية ثابت: من غير فحص
                    # طول()/طول(1,2) كانت بتولد Java يقع عند javac
                    # بالإنجليزي بدل خطأ عربي (موجة BL)
                    _core_arity = {
                        "طول": (1, 1), "len": (1, 1), "نص": (1, 1),
                        "str": (1, 1), "رقم": (1, 1), "num": (1, 1),
                        "نوع": (1, 1), "type": (1, 1), "ضيف": (2, 2),
                        "append": (2, 2), "جذر": (1, 1), "قوة": (2, 2),
                        "مطلق": (1, 1), "ارضية": (1, 1), "سقف": (1, 1),
                        "تقريب": (1, 1), "قسم": (1, 2), "وصل": (1, 2),
                        "كبير": (1, 1), "صغير": (1, 1), "قص": (1, 1),
                        "يحتوي": (2, 2), "استبدل": (3, 3),
                        "يبدأ_ب": (2, 2), "ينتهي_ب": (2, 2),
                        "رتب": (1, 1), "اعكس": (1, 1), "مجموع": (1, 1),
                        "متوسط": (1, 1), "اول": (1, 1), "اخر": (1, 1),
                        "شيل": (2, 2), "فيه": (2, 2)}
                    if name in _core_arity and not kwargs:
                        lo, hi = _core_arity[name]
                        if not lo <= len(args) <= hi:
                            want = str(lo) if lo == hi else f"{lo}..{hi}"
                            raise SahlError(
                                f"الدالة «{name}» بتاخد {want} قيمة، "
                                f"جالها {len(args)}", line)
                    if kwargs:
                        conc_params = {"قناة": ["سعة"], "channel": ["capacity"],
                                       "تدفق": ["منتج"], "flow": ["producer"],
                                       "نام": ["ملي_ثانية"], "sleep": ["ms"],
                                       "ابث": ["قيمة"], "emit": ["value"]}
                        if name not in conc_params:
                            raise SahlError(
                                f"الدالة المدمجة «{name}» مابتاخدش معاملات مسماة",
                                line)
                        nodes = self._bind_call_nodes(
                            name, conc_params[name], {}, args, kwargs, line)
                        bound = ", ".join(self.expr(a, container)
                                          for a in nodes)
                        return f"{BUILTINS[name]}({bound})"
                    return f"{BUILTINS[name]}({arg_str})"
                if name in self.fn_vars:
                    if name in self.fn_var_params:
                        lam = self.fn_var_params[name]
                        return self._lambda_call_java(
                            self.ident(name), name, lam[1],
                            stmt_extras(lam).get("param_defaults", {}),
                            args, kwargs, line, container,
                            variadic=stmt_extras(lam).get("variadic"),
                            kwargs_param=stmt_extras(lam).get(
                                "kwargs_param"),
                            keyword_only=stmt_extras(lam).get(
                                "keyword_only", ()))
                    if kwargs:
                        raise SahlError(
                            f"مش عارف معاملات «{name}» عشان أربط المسماة",
                            line)
                    return f"SahlRT.callFn({self.ident(name)}, {arg_str})" \
                        if arg_str else f"SahlRT.callFn({self.ident(name)})"
                if kwargs:
                    raise SahlError(
                        f"مش عارف تعريف «{name}» عشان أربط معاملاته المسماة",
                        line)
                if not self.is_local(name) and name not in self.fn_vars:
                    known = (set(self.functions) | set(self.classes)
                             | set(BUILTINS) | set(COLLECTION_BUILTINS)
                             | set(UI_ARITY) | set(ANDROID_ARITY) | set(GAME_ARITY)
                             | set(WAVE11_ARITY) | set(WAVE13_ARITY)
                             | set(WAVE13_CONTAINER) | set(WAVE15_ARITY)
                             | set(WAVE15_CONTAINER) | set(WAVE37_ARITY)
                             | set(WAVE37_CONTAINER) | set(WAVE38_ARITY)
                             | set(WAVE38_CONTAINER) | set(WAVE39_ARITY)
                             | set(WAVE39_CONTAINER) | set(WAVE40_ARITY)
                             | set(WAVE40_CONTAINER) | set(WAVE41_ARITY)
                             | set(WAVE41_CONTAINER) | set(WAVE42_ARITY)
                             | set(WAVE42_CONTAINER) | set(WAVE43_ARITY)
                             | set(WAVE43_CONTAINER) | set(WAVE_S_ARITY)
                             | set(WAVE_S_CONTAINER) | set(WAVE_E_ARITY)
                             | set(WAVE_E_CONTAINER) | set(WAVE_G_ARITY)
                             | set(WAVE_G_CONTAINER) | set(WAVE_J_CONTAINER) | set(WAVE_P_ARITY)
                             | set(WAVE_P_CONTAINER) | set(WAVE_V_ARITY)
                             | set(WAVE_V_CONTAINER) | set(WAVE_Y_ARITY)
                             | set(WAVE_Y_CONTAINER) | set(WAVE_AB_ARITY)
                             | set(WAVE_AB_CONTAINER)
                             | set(WAVE_AE_ARITY)
                             | set(WAVE_AE_CONTAINER)
                             | set(WAVE_AH_ARITY)
                             | set(WAVE_AH_CONTAINER)
                             | set(WAVE_AK_ARITY)
                             | set(WAVE_AK_CONTAINER)
                             | set(WAVE_AN_ARITY)
                             | set(WAVE_AN_CONTAINER)
                             | set(WAVE_AQ_ARITY)
                             | set(WAVE_AQ_CONTAINER)
                             | set(WAVE_AT_ARITY)
                             | set(WAVE_AT_CONTAINER)
                             | set(WAVE_AW_ARITY)
                             | set(WAVE_AW_CONTAINER)
                             | set(WAVE_AZ_ARITY)
                             | set(WAVE_AZ_CONTAINER)
                             | set(WAVE_BC_ARITY)
                             | set(WAVE_BC_CONTAINER)
                             | set(WAVE_BF_ARITY)
                             | set(WAVE_BF_CONTAINER)
                             | set(WAVE_BK_ARITY)
                             | set(WAVE_BK_CONTAINER)
                             | set(WAVE_BN_ARITY)
                             | set(WAVE_BN_CONTAINER)
                             | set(WAVE_BS_ARITY)
                             | set(WAVE_BS_CONTAINER)
                             | set(WAVE_BX_ARITY)
                             | set(WAVE_BX_CONTAINER)
                             | set(WAVE_CF_ARITY)
                             | set(WAVE_CF_CONTAINER)
                             | set(WAVE_CP_ARITY)
                             | set(WAVE_CP_CONTAINER)
                             | set(WAVE_CT_ARITY)
                             | set(WAVE_CT_CONTAINER)
                             | set(WAVE_CZ_ARITY)
                             | set(WAVE_CZ_CONTAINER)
                             | set(WAVE_DF_ARITY)
                             | set(WAVE_DF_CONTAINER)
                             | set(WAVE_DJ_ARITY)
                             | set(WAVE_DJ_CONTAINER)
                             | set(WAVE_DO_ARITY)
                             | set(WAVE_DO_CONTAINER)
                             | set(WAVE_DT_ARITY)
                             | set(WAVE_DT_CONTAINER)
                             | set(WAVE_DY_ARITY)
                             | set(WAVE_DY_CONTAINER)
                             | set(WAVE_ED_ARITY)
                             | set(WAVE_ED_CONTAINER)
                             | set(WAVE_EJ_ARITY)
                             | set(WAVE_EJ_CONTAINER)
                             | self.fn_vars)
                    try:
                        from .stdlib_registry import make_modules
                        for module in make_modules().values():
                            known.update(module)
                    except Exception:
                        pass
                    if name not in known \
                            and not self._is_known_name(name):
                        # موجة BD: قبل كده الخطأ كان بيترمي بس لو فيه
                        # اقتراح قريب، واسم بعيد كان بيعدي لـJava
                        # مكسور يقع عند javac بالإنجليزي
                        suggestion = suggest_name(name, known)
                        hint = (f" — قصدك «{suggestion}»؟"
                                if suggestion else "")
                        raise SahlError(
                            f"الدالة «{name}» مش معرفة{hint}", line)
                    if name not in self.fields \
                            and not self._is_known_name(name):
                        # اسم معروف في مكتبة قياسية بس مش مربوط هنا
                        # (محتاج استورد) — Java مكسور قبل كده
                        raise SahlError(
                            f"الدالة «{name}» مش معرفة هنا — لو من "
                            f"مكتبة قياسية استوردها الأول "
                            f"(استورد رياضيات/نصوص/قوائم...)", line)
                # متغير محلي/حقل شايل قيمة قابلة للنداء (معامل،
                # عملية مجموعة، دالة كقيمة): نداؤه بـcallFn، مش
                # كأنه طريقة Java (كان بيطلع v_x(...) غير صالح)
                if self.is_local(name) or name in self.fields:
                    return f"SahlRT.callFn({self.ident(name)}, {arg_str})" \
                        if arg_str else f"SahlRT.callFn({self.ident(name)})"
                return f"{self.ident(name)}({arg_str})"
            if callee[0] in ("index", "safe_index"):
                obj, key = callee[1], callee[2]
                if key[0] == "str":
                    return self._method_call_java(obj, key[1], args, kwargs,
                                                  line, container)
                if kwargs:
                    raise SahlError("النداء بمعاملات مسماة محتاج دالة معروفة",
                                    line)
                extra = f", {arg_str}" if arg_str else ""
                return f"SahlRT.callFn({self.expr(callee, container)}{extra})"
            if callee[0] == "lambda":
                return self._lambda_call_java(
                    self.expr(callee, container), "مجهولة", callee[1],
                    stmt_extras(callee).get("param_defaults", {}),
                    args, kwargs, line, container,
                    variadic=stmt_extras(callee).get("variadic"),
                    kwargs_param=stmt_extras(callee).get("kwargs_param"),
                    keyword_only=stmt_extras(callee).get(
                        "keyword_only", ()))
            if kwargs:
                raise SahlError("النداء بمعاملات مسماة محتاج دالة معروفة", line)
            extra = f", {arg_str}" if arg_str else ""
            return f"SahlRT.callFn({self.expr(callee, container)}{extra})"
        raise SahlError(f"تعبير مش مدعوم في المحول: {kind}")

    def _spread_args_java(self, args, container):
        """قيم نداء فيها انتشار -> Object[] مسطح وقت التشغيل."""
        parts = []
        for a in args:
            if a[0] == "spread":
                parts.append(f"SahlRT.spread({self.expr(a[1], container)})")
            else:
                parts.append(self.expr(a, container))
        return f"SahlRT.spreadArgs({', '.join(parts)})"

    def _lambda_call_java(self, fn_java, owner, params, defaults, args,
                          kwargs, line, container, variadic=None,
                          kwargs_param=None, keyword_only=()):
        """نداء لامبدا معروف: القيم مربوطة بترتيب المعاملات
        (...باقي قائمة، **خيارات قاموس، مسماة بس بقيمتها) واللامبدا
        بتفكها بنفس الترتيب."""
        if any(a[0] == "spread" for a in args):
            if kwargs:
                raise SahlError(
                    "انتشار (...قائمة) مع معاملات مسماة في نفس النداء "
                    "مش مدعوم في المحول — المفسر بيدعمه، في APK ابعت "
                    "المسماة موضعية أو من غير انتشار", line)
            return (f"SahlRT.callFn({fn_java}, "
                    f"{self._spread_args_java(args, container)})")
        nodes = self._bind_call_nodes(
            owner, params, defaults, args, kwargs, line,
            variadic=variadic, kwargs_param=kwargs_param,
            keyword_only=keyword_only)
        parts = []
        for pname, node in zip(params, nodes):
            value = self.expr(node, container)
            if pname in (variadic, kwargs_param):
                value = f"SahlRT.boundValue({value})"
            parts.append(value)
        bound_str = ", ".join(parts)
        extra = f", {bound_str}" if bound_str else ""
        return f"SahlRT.callFn({fn_java}{extra})"

    def _spread_call_java(self, callee, args, kwargs, line, container,
                          safe=False):
        """نداء فيه انتشار ...قائمة (موجة 14) لدوال سهل/لامبدا/طرق.

        الدوال المدمجة بتوقيع Java ثابت ماينفعش تتفك وقت التشغيل،
        فدي خطأ ترجمة عربي صريح بدل كود مكسور (المفسر بيدعمها).
        """
        if kwargs:
            raise SahlError(
                "انتشار (...قائمة) مع معاملات مسماة في نفس النداء مش "
                "مدعوم في المحول — المفسر بيدعمه، في APK ابعت المسماة "
                "موضعية أو من غير انتشار", line)
        spread = self._spread_args_java(args, container)
        if callee[0] == "var":
            name = callee[1]
            if (name in self.functions or self._resolve_fn(name)) \
                    and not self.is_local(name) \
                    and name not in self.fields:
                fn_java = self.expr(callee, container)
                return f"SahlRT.callFn({fn_java}, {spread})"
            if name in self.classes and not self.is_local(name) \
                    and name not in self.fields:
                fn_java = self.expr(callee, container)
                return f"SahlRT.callFn({fn_java}, {spread})"
            if self.is_local(name) or name in self.fields \
                    or name in self.fn_vars:
                return f"SahlRT.callFn({self.ident(name)}, {spread})"
            raise SahlError(
                f"انتشار (...قائمة) في نداء الدالة المدمجة «{name}» مش "
                f"مدعوم في المحول — ابعت القيم واحدة واحدة (المفسر "
                f"بيدعم الانتشار هنا)", line)
        if callee[0] == "lambda":
            return f"SahlRT.callFn({self.expr(callee, container)}, {spread})"
        if callee[0] in ("index", "safe_index") and callee[2][0] == "str":
            obj, key = callee[1], callee[2][1]
            hint = self._receiver_hint(obj)
            decl = self._method_decl(
                key, hint if hint in self.classes else None)
            recv = self.expr(obj, container)
            if decl is not None and stmt_extras(decl).get("variadic"):
                _ex = stmt_extras(decl)
                fixed = len([q for q in decl[2]
                             if q != _ex.get("variadic")
                             and q != _ex.get("kwargs_param")
                             and q not in (_ex.get("keyword_only") or [])])
                return (f"__sahlCallMethod({recv}, "
                        f"{java_string(self._member_ident(key))}, "
                        f"__sahlPackVariadic({spread}, {fixed}))")
            if key in COLLECTION_METHODS and hint not in self.classes:
                return (f"__sahlCollCall({recv}, "
                        f"{java_string(self._member_ident(key))}, "
                        f"{java_string(key)}, "
                        f"{java_string(COLLECTION_METHODS[key])}, {spread})")
            return (f"__sahlCallMethod({recv}, "
                    f"{java_string(self._member_ident(key))}, {spread})")
        fn_java = self.expr(callee, container)
        if safe:
            return (f"({fn_java} == null ? null : "
                    f"SahlRT.callFn({fn_java}, {spread}))")
        return f"SahlRT.callFn({fn_java}, {spread})"

    def _extension_dispatcher_name(self, name):
        return f"__sahlExt_{self._member_ident(name)}"

    def _extension_java_name(self, ext):
        receiver = stmt_extras(ext).get("receiver_type", "")
        return "__sahlExtFn_" + self._member_ident(f"{receiver}_{ext[1]}")

    def _extension_call_java(self, ext, obj, args, kwargs, line, container):
        extras = stmt_extras(ext)
        bound = self._bound_java(ext[1], ext[2],
                                 extras.get("param_defaults", {}), args,
                                 kwargs, line, container,
                                 extras.get("param_types", {}),
                                 variadic=extras.get("variadic"),
                                 kwargs_param=extras.get("kwargs_param"),
                                 keyword_only=extras.get("keyword_only", ()))
        recv = self.expr(obj, container)
        dispatcher = self._extension_dispatcher_name(ext[1])
        extra = "".join(f", {b}" for b in bound)
        return f"{dispatcher}({recv}{extra})"

    _SET_METHODS = {
        "ضيف", "اضف", "أضف", "add", "احذف", "شيل", "discard",
        "remove", "امسح", "فرغ", "clear", "اتحاد", "union",
        "تقاطع", "intersection", "فرق", "difference",
        "فرق_متماثل", "symmetric_difference", "جزئي_من",
        "issubset", "يحتوي_الكل", "issuperset", "الى_قائمة",
        "to_list", "نسخة", "copy",
    }

    _CONCURRENCY_METHODS = {
        "ابعت", "ارسال", "استقبل", "حاول_ابعت", "حاول_استقبل", "اقفل",
        "اغلق", "اجمع", "اجمع_قائمة", "انتظر", "الغ", "الغاء", "ابث",
        "send", "receive", "trySend", "tryReceive", "close", "collect",
        "toList", "wait", "cancel", "emit", "حول", "صفي", "map", "filter",
        "التالي", "next", "خطوة", "step", "ارمي_في", "throw",
        "خد", "خذ", "take", "اسقط", "تخطى", "drop", "فريدة",
        "distinct", "unique", "الى_قائمة", "to_list",
    }

    def _call_ident(self, hint, key):
        if key in ("انشئ", "بناء") and hint in self.classes:
            owner = self._init_owner(hint, key)
            if owner is not None:
                return self._init_ident(owner, key)
        return self._member_ident(key)

    def _method_call_java(self, obj, key, args, kwargs, line, container):
        """نداء عضو: طريقة صنف/امتداد/مجموعة/متداخل، بمسماة وافتراضية."""
        if key in ("انسخ", "copy") and kwargs:
            # صنف_بيانات: ن.انسخ(ص = 9) — المسماة أسماء حقول
            hint = self._receiver_hint(obj)
            if hint is None or (hint in self.classes
                                and self.classes[hint]["kind"] == "data"):
                pairs = []
                if args:
                    if len(args) > 1:
                        raise SahlError(
                            "انسخ بتاخد قاموس تعديلات أو معاملات مسماة "
                            "بأسماء الحقول: ن.انسخ(ص = 9)", line)
                    pairs.append(
                        f"SahlRT.spreadMap({self.expr(args[0], container)}), null")
                for kname, kval in kwargs.items():
                    pairs.append(
                        f"{java_string(kname)}, "
                        f"{self.expr(kval, container)}")
                overrides = f"SahlRT.mapSpread({', '.join(pairs)})"
                recv = self.expr(obj, container)
                if hint in self.classes:
                    cls = self.classes[hint]["java"]
                    return (f"(({cls}) {recv})."
                            f"{self._member_ident('انسخ')}({overrides})")
                return (f"__sahlCallMethod({recv}, "
                        f"{java_string(self._member_ident('انسخ'))}, "
                        f"{overrides})")
        if key in self._CONCURRENCY_METHODS and not kwargs:
            hint = self._receiver_hint(obj)
            # حول/صفي على تدفق بيعدوا من طريق المجموعات تحت لو مش تدفق
            if hint not in self.classes or hint in (
                    "قناة", "تدفق", "مهمة", "مستقبل", "مولد",
                    "مولد_غير_متزامن", "channel", "flow", "task",
                    "future", "generator", "async_generator"):
                recv = self.expr(obj, container)
                extra = "".join(f", {self.expr(a, container)}" for a in args)
                return (f"__sahlMemberCall({recv}, {java_string(key)}"
                        f"{extra})")
        # بناء صنف متداخل: نتيجة.نجاح(...)
        if obj[0] == "var" and obj[1] in self.classes and key in self.classes:
            return self._construct_java(key, args, None, container, kwargs,
                                        line)
        if obj[0] == "var" and obj[1] in self.classes and \
                not self.is_local(obj[1]):
            _info = self.classes[obj[1]]
            _found = self._static_method_decl(_info, key)
            if _found is not None:
                _owner, _method = _found
                _extras = stmt_extras(_method)
                _bound = ", ".join(self._bound_java(
                    key, _method[2], _extras.get("param_defaults", {}),
                    args, kwargs, line, container,
                    _extras.get("param_types", {}),
                    variadic=_extras.get("variadic"),
                    kwargs_param=_extras.get("kwargs_param"),
                    keyword_only=_extras.get("keyword_only", ())))
                return (f"{_owner['java']}.{self._member_ident(key)}"
                        f"({_bound})")
            if _info["kind"] == "enum" and key in (
                    "كل_القيم", "values", "من_اسم", "valueOf"):
                _arg_str = ", ".join(self.expr(a, container) for a in args)
                return (f"{_info['java']}.{self._member_ident(key)}"
                        f"({_arg_str})")
        hint = self._receiver_hint(obj)
        decl = self._method_decl(key, hint if hint in self.classes else None)
        own_field = hint in self.classes and any(
            f[0] == key for f in self._all_fields(self.classes[hint]))

        def bound_str(method):
            if method is None:
                if kwargs:
                    raise SahlError(
                        f"مش عارف معاملات «{key}» عشان أربط المسماة", line)
                return ", ".join(self.expr(a, container) for a in args)
            extras = stmt_extras(method)
            return ", ".join(self._bound_java(
                key, method[2], extras.get("param_defaults", {}), args,
                kwargs, line, container, extras.get("param_types", {}),
                variadic=extras.get("variadic"),
                kwargs_param=extras.get("kwargs_param"),
                keyword_only=extras.get("keyword_only", ())))

        if obj[0] == "var" and obj[1] in ("الأب", "فوق", "super"):
            if self.current_class is not None and \
                    not self.current_class.get("parent"):
                for iname in self.current_class.get("interfaces", []):
                    iinfo = self.classes.get(iname)
                    if iinfo and any(m[1] == key for m in iinfo["methods"]):
                        return (f"{iinfo['java']}.super.{self._member_ident(key)}"
                                f"({bound_str(decl)})")
            parent_hint = (self.current_class.get("parent")
                           if self.current_class else None)
            return (f"super.{self._call_ident(parent_hint, key)}"
                    f"({bound_str(decl)})")
        if obj[0] == "var" and obj[1] in ("نفسه", "this"):
            if self.extension_receiver:
                if decl is not None and hint in self.classes:
                    cls = self.classes[hint]["java"]
                    return (f"(({cls}) __sahlSelf)."
                            f"{self._call_ident(hint, key)}"
                            f"({bound_str(decl)})")
                # امتداد/مجموعة على نفسه بيكمل تحت
            else:
                return (f"this.{self._call_ident(hint, key)}"
                        f"({bound_str(decl)})")
        if obj[0] == "var" and obj[1] in self.classes and \
                self.classes[obj[1]]["kind"] == "enum":
            return (f"{self.classes[obj[1]]['java']}.{self._member_ident(key)}"
                    f"({bound_str(decl)})")
        if decl is not None and (hint in self.classes or not kwargs
                                 or True) and hint in self.classes:
            recv = self.expr(obj, container)
            cls = self.classes[hint]["java"]
            if obj[0] == "var" and obj[1] in self.var_types:
                return (f"(({cls}) {self.ident(obj[1])})."
                        f"{self._call_ident(hint, key)}({bound_str(decl)})")
            return (f"(({cls}) {recv}).{self._call_ident(hint, key)}"
                    f"({bound_str(decl)})")
        if key in self._SET_METHODS and hint not in self.classes \
                and not own_field:
            if kwargs:
                raise SahlError(
                    f"طريقة الطقم «{key}» مابتاخدش معاملات مسماة", line)
            recv = self.expr(obj, container)
            extra = "".join(f", {self.expr(a, container)}" for a in args)
            return (f"__sahlSetMethodCall({recv}, "
                    f"{java_string(self._member_ident(key))}, "
                    f"{java_string(key)}{extra})")
        ext = self._extension_decl(key, hint)
        if ext is not None and not own_field:
            return self._extension_call_java(ext, obj, args, kwargs, line,
                                             container)
        if key in COLLECTION_METHODS and hint not in self.classes:
            second = "تنازلي" if COLLECTION_METHODS[key] == "sorted" \
                else "ابتدائية"
            params = ["دالة", second]
            defaults = {"دالة": ("null", line), second: ("null", line)}
            if kwargs:
                nodes = self._bind_call_nodes(key, params, defaults, args,
                                              kwargs, line)
                while len(nodes) > 1 and nodes[-1][0] == "null" \
                        and params[len(nodes) - 1] not in kwargs:
                    nodes.pop()
            else:
                nodes = args
            recv = self.expr(obj, container)
            extra = "".join(f", {self.expr(a, container)}" for a in nodes)
            return (f"__sahlCollCall({recv}, "
                    f"{java_string(self._member_ident(key))}, "
                    f"{java_string(key)}, "
                    f"{java_string(COLLECTION_METHODS[key])}{extra})")
        if decl is not None:
            # مستقبل مجهول النوع بس الطريقة معروفة: اربط الافتراضية وانعكس
            bound = bound_str(decl)
            extra = f", {bound}" if bound else ""
            return (f"__sahlCallMethod({self.expr(obj, container)}, "
                    f"{java_string(self._member_ident(key))}{extra})")
        if kwargs:
            raise SahlError(
                f"مش عارف معاملات «{key}» عشان أربط المسماة", line)
        arg_str = ", ".join(self.expr(a, container) for a in args)
        extra = f", {arg_str}" if arg_str else ""
        return (f"__sahlCallMethod({self.expr(obj, container)}, "
                f"{java_string(self._member_ident(key))}{extra})")

    def _scope_expr_java(self, node, container):
        """نطاق_متزامن كتعبير -> دالة Java مساعدة (رجع جواه = قيمة النطاق)."""
        _, body, line = node
        declared, captured = set(), []
        for stmt in walk_stmts(body):
            if stmt[0] == "let":
                declared.add(stmt[1])
            if stmt[0] in ("for_range", "for_in"):
                declared.add(stmt[1])
            for expr in stmt_exprs(stmt):
                for sub in walk_exprs(expr):
                    if sub[0] == "var" and sub[1] not in declared \
                            and sub[1] not in captured \
                            and sub[1] not in self.classes \
                            and sub[1] not in self.functions \
                            and sub[1] not in BUILTINS \
                            and sub[1] not in COLLECTION_BUILTINS \
                            and sub[1] not in ("نفسه", "this", "الأب", "فوق",
                                               "super", "باي"):
                        captured.append(sub[1])
        method_name = self.fresh("__sahlScopeExpr")
        call_args = ", ".join(self.ident(c) for c in captured)
        saved_locals, saved_promoted = self.locals_stack, self.promoted_stack
        saved_scopes = self.scope_stack
        saved_ident_scopes = self.ident_scopes
        saved_cells = self.cell_scopes
        self.locals_stack = [set(captured)]
        self.promoted_stack = []
        self.scope_stack = []
        self.ident_scopes = []
        self.cell_scopes = []
        lines = [f"    private Object {method_name}("
                 + ", ".join(f"Object {self._member_ident(c)}" for c in captured)
                 + f") {{ // نطاق_متزامن كتعبير (سطر {line})"]
        lines += self.stmt(("scope", body, line), "SahlUI.currentRoot()", 2)
        lines.append("        return null;")
        lines.append("    }")
        self.locals_stack, self.promoted_stack = saved_locals, saved_promoted
        self.scope_stack = saved_scopes
        self.ident_scopes = saved_ident_scopes
        self.cell_scopes = saved_cells
        self.methods.append("\n".join(lines))
        return f"{method_name}({call_args})"

    def _match_expr_java(self, node, container):
        """طابق كتعبير -> دالة Java مساعدة مولدة (ربطات وحالات كاملة)."""
        _, subject, cases, line = node
        binds = []
        for patterns, _guard, _result in cases:
            for pattern in patterns:
                if pattern[0] == "var" and pattern[1] not in binds:
                    binds.append(pattern[1])
                elif pattern[0] == "type" and pattern[2] != "_" \
                        and pattern[2] not in binds:
                    binds.append(pattern[2])
                elif pattern[0] == "list":
                    stack = list(pattern[1])
                    while stack:
                        sub = stack.pop()
                        if sub[0] == "var" and sub[1] not in binds:
                            binds.append(sub[1])
                        elif sub[0] == "type" and sub[2] != "_" \
                                and sub[2] not in binds:
                            binds.append(sub[2])
                        elif sub[0] == "list":
                            stack += sub[1]
        captured = []
        for _patterns, guard, result in cases:
            for expr in (guard, result):
                if expr is None:
                    continue
                for sub in walk_exprs(expr):
                    if sub[0] == "var" and sub[1] not in binds \
                            and sub[1] not in captured \
                            and sub[1] not in self.classes \
                            and sub[1] not in self.functions \
                            and sub[1] not in BUILTINS \
                            and sub[1] not in COLLECTION_BUILTINS \
                            and sub[1] not in ("نفسه", "this", "الأب", "فوق",
                                               "super", "باي"):
                        captured.append(sub[1])
        method_name = self.fresh("__sahlMatch")
        subject_java = self.expr(subject, container)
        uses_self = any(
            sub[0] == "var" and sub[1] in ("نفسه", "this")
            for _p, guard, result in cases
            for expr in (guard, result) if expr is not None
            for sub in walk_exprs(expr))
        call_args = [subject_java] + [self.ident(c) for c in captured]
        if uses_self:
            call_args.append("__sahlSelf" if self.extension_receiver
                             else "this")
        saved_locals = self.locals_stack
        saved_promoted = self.promoted_stack
        saved_receiver = self.extension_receiver
        saved_ident_scopes = self.ident_scopes
        saved_cells = self.cell_scopes
        self.locals_stack = [set(captured) | set(binds)]
        self.promoted_stack = []
        self.ident_scopes = []
        self.cell_scopes = []
        if uses_self:
            self.extension_receiver = self.extension_receiver or "اي"
        lines = [f"    private Object {method_name}(Object __matchSubject"
                 + "".join(f", Object {self._member_ident(c)}" for c in captured)
                 + (", Object __sahlSelf" if uses_self else "")
                 + ") { // طابق كتعبير"]
        for patterns, guard, result in cases:
            conds, case_binds = [], []
            for pattern in patterns:
                cond, pattern_binds = self._pattern_java(
                    "__matchSubject", pattern, "SahlUI.currentRoot()")
                conds.append(cond)
                if not case_binds:
                    case_binds = pattern_binds
            lines.append(f"        if ({' || '.join(conds)}) {{")
            self.ident_scopes.append(self._shadow_frame(
                [bname for bname, _value in case_binds]))
            for bname, value in case_binds:
                lines.append(
                    f"            Object {self.ident(bname)} = {value}; // {bname}")
            self.const_frames.append(_ConstFrame(
                [], self.deferred_level,
                {bname: False for bname, _value in case_binds}))
            try:
                if guard is not None:
                    lines.append(
                        f"            if (SahlRT.truthy("
                        f"{self.expr(guard, 'SahlUI.currentRoot()')})) {{")
                    lines.append(
                        f"                return {self.expr(result, 'SahlUI.currentRoot()')};")
                    lines.append("            }")
                else:
                    lines.append(
                        f"            return {self.expr(result, 'SahlUI.currentRoot()')};")
            finally:
                self.const_frames.pop()
                self.ident_scopes.pop()
            lines.append("        }")
        lines.append(
            '        throw new RuntimeException("طابق مالقاش حالة تناسب «" '
            '+ SahlRT.text(__matchSubject) + "»");')
        lines.append("    }")
        self.locals_stack = saved_locals
        self.promoted_stack = saved_promoted
        self.extension_receiver = saved_receiver
        self.ident_scopes = saved_ident_scopes
        self.cell_scopes = saved_cells
        self.methods.append("\n".join(lines))
        return f"{method_name}({', '.join(call_args)})"

    def _field_check(self, value_java, field_name):
        """فحص نوع حقل نفسه.حقل حسب إعلانه في الصنف الحالي/أبوه."""
        info = self.current_class
        if info is None:
            return value_java
        for fname, _default, ftype in self._all_fields(info):
            if fname == field_name:
                checked = value_java
                if ftype:
                    base, _a, _n = split_type(ftype)
                    if base in info["type_params"]:
                        idx = info["type_params"].index(base)
                        bound = info.get("type_bounds", {}).get(base, "اي")
                        checked = (f"__sahlCheckBound({value_java}, "
                                   f"this.__sahlTypeArgs, {idx}L, "
                                   f"{java_string(self.resolve_hint(bound))})")
                    else:
                        checked = self.check_expr(value_java, ftype)
                return (f"__sahlValidateFieldValue(this, "
                        f"{java_string(field_name)}, {checked})")
        return value_java

    def _init_method(self, info):
        for method in info["methods"]:
            if method[1] in ("انشئ", "بناء"):
                return method
        if info.get("parent") and info["parent"] in self.classes:
            return self._init_method(self.classes[info["parent"]])
        return None

    def _wrap_bound_checks(self, java, type_params, bounds, bindings):
        for param in type_params:
            bound = (bounds or {}).get(param)
            arg = bindings.get(param)
            if bound and arg:
                java = (f"__sahlCheckTypeArg({java}, {java_string(arg)}, "
                        f"{java_string(self.resolve_hint(bound))})")
        return java

    def _construct_java(self, name, args, type_args, container, kwargs=None,
                        line=None):
        info = self._resolve_cls(name) or self.classes[name]
        if info["kind"] == "data":
            fields = self._all_fields(info)
            params = [f[0] for f in fields]
            defaults = {f[0]: f[1] for f in fields if f[1] is not None}
            param_types = {f[0]: f[2] for f in fields}
        else:
            init = self._init_method(info)
            params = init[2] if init else []
            defaults = stmt_extras(init).get("param_defaults", {}) \
                if init else {}
            param_types = stmt_extras(init).get("param_types", {}) \
                if init else {}
        init_variadic = init_kwargs = None
        init_kwonly = ()
        if info["kind"] != "data":
            _init = self._init_method(info)
            if _init is not None:
                _iex = stmt_extras(_init)
                init_variadic = _iex.get("variadic")
                init_kwargs = _iex.get("kwargs_param")
                init_kwonly = _iex.get("keyword_only", ())
        nodes = self._bind_call_nodes(
            name, params, defaults, args, kwargs or {}, line,
            variadic=init_variadic, kwargs_param=init_kwargs,
            keyword_only=init_kwonly)
        bindings = self._infer_bindings(info["type_params"], param_types,
                                        params, nodes)
        if type_args:
            for param, arg in zip(info["type_params"], type_args):
                bindings[param] = self.resolve_hint(arg)
        check_bindings = dict(bindings)
        for param, bound in info.get("type_bounds", {}).items():
            if not check_bindings.get(param):
                check_bindings[param] = self.resolve_hint(bound)
        checked = [self.check_expr(self.expr(node, container),
                                   param_types.get(pname), check_bindings)
                   for pname, node in zip(params, nodes)]
        java = f"new {info['java']}({', '.join(checked)})"
        bound = [bindings.get(p) for p in info["type_params"]]
        if info["type_params"] and any(bound):
            bound_str = ", ".join(java_string(b or "اي") for b in bound)
            java = f"__sahlBindType({java}, {bound_str})"
        return self._wrap_bound_checks(java, info["type_params"],
                                       info.get("type_bounds", {}), bindings)

    def _callable_value_java(self, template, params, defaults,
                             param_types, container, variadic=None,
                             owner="الدالة", kwargs_param=None,
                             keyword_only=()):
        """دالة/صنف كقيمة: SahlFn بيمرر __fnArgs مع الافتراضيات.

        معامل ...باقي بيجمع الزيادة قائمة، والقيم الناقصة من غير
        افتراضية خطأ عربي بدل ArrayIndexOutOfBounds إنجليزي.
        """
        parts = []
        required = 0
        keyword_only = list(keyword_only or ())
        for i, pname in enumerate(params):
            if pname == variadic:
                raw = f"SahlRT.listFrom(__fnArgs, {i})"
            elif pname == kwargs_param:
                # نداء ديناميكي موضعي مفيهوش مسماة زيادة
                raw = "SahlRT.map()"
            elif pname in keyword_only:
                if pname in defaults:
                    raw = self.expr(defaults[pname], container)
                else:
                    raw = (f"SahlRT.kwOnlyMissing({java_string(owner)}, "
                           f"{java_string(pname)})")
            else:
                raw = f"__fnArgs[{i}]"
                if pname in defaults:
                    raw = (f"(__fnArgs.length > {i} ? __fnArgs[{i}] : "
                           f"{self.expr(defaults[pname], container)})")
                else:
                    required = i + 1
            parts.append(self.check_expr(raw, param_types.get(pname)))
        body = template.format(args=", ".join(parts))
        if required:
            return (f"(SahlRT.SahlFn) (__fnArgs) -> {{ "
                    f"if (__fnArgs.length < {required}) throw new "
                    f"RuntimeException({java_string(f'«{owner}» ناقصها قيم: محتاجة {required} على الأقل')}); "
                    f"return {body}; }}")
        return f"(SahlRT.SahlFn) (__fnArgs) -> {body}"

    def _function_call_java(self, name, args, type_args, container,
                            kwargs=None, line=None):
        resolved = self._resolve_fn(name)
        if resolved is not None:
            stmt, java_name = resolved
        else:
            stmt, java_name = self.functions[name], self._member_ident(name)
        extras = stmt_extras(stmt)
        nodes = self._bind_call_nodes(
            name, stmt[2], extras.get("param_defaults", {}), args,
            kwargs or {}, line, variadic=extras.get("variadic"),
            kwargs_param=extras.get("kwargs_param"),
            keyword_only=extras.get("keyword_only", ()))
        bindings = self._infer_bindings(extras.get("type_params", []),
                                        extras.get("param_types", {}),
                                        stmt[2], nodes)
        if type_args:
            for param, arg in zip(extras.get("type_params", []), type_args):
                bindings[param] = self.resolve_hint(arg)
        check_bindings = dict(bindings)
        for param, bound in extras.get("type_bounds", {}).items():
            if not check_bindings.get(param):
                check_bindings[param] = self.resolve_hint(bound)
        checked = [self.check_expr(
            self.expr(node, container),
            extras.get("param_types", {}).get(pname), check_bindings)
            for pname, node in zip(stmt[2], nodes)]
        java = f"{java_name}({', '.join(checked)})"
        if extras.get("return_type") and (
                not extras.get("is_async")
                or body_is_generator(stmt[3])):
            # غير_متزامن عادية بترجع مستقبل فمفيش فحص؛ مولدة
            # غير متزامنة بترجع المولد نفسه فبيتفحص نوعه
            java = self.check_expr(java, extras["return_type"], check_bindings)
        return self._wrap_bound_checks(java, extras.get("type_params", []),
                                       extras.get("type_bounds", {}), bindings)

    def _all_fields(self, info):
        """حقول الأب الأول (الابن يغلب) — [(اسم، افتراضي، نوع)]"""
        chain, cur = [], info
        while cur is not None:
            chain.append(cur)
            cur = self.classes.get(cur.get("parent")) if cur.get("parent") else None
        merged, order = {}, []
        for cls_info in reversed(chain):
            for field in cls_info["fields"]:
                if field[0] not in merged:
                    order.append(field[0])
                merged[field[0]] = field
        return [merged[n] for n in order]

    # ---------- statements ----------
    def block(self, stmts, container, indent, seed=None):
        lines = []
        pad = "    " * indent
        self.const_frames.append(
            _ConstFrame(stmts, self.deferred_level, seed))
        self.ident_scopes.append({})
        fn_frame = {}
        cls_frame = {}
        for _stmt in stmts:
            if _stmt[0] == "fun" and _stmt[3] is not None and \
                    not stmt_extras(_stmt).get("receiver_type"):
                fn_frame[_stmt[1]] = (_stmt, self._fn_java_name(_stmt))
            elif _stmt[0] == "class" and id(_stmt) in self.class_infos:
                cls_frame[_stmt[1]] = self.class_infos[id(_stmt)]
        self.fn_scopes.append(fn_frame)
        self.cls_scopes.append(cls_frame)
        try:
            dead = False
            for stmt in stmts:
                if dead:
                    # كود ميت بعد خروج مؤكد: javac بيرفضه لو اتولد.
                    # تعريفات دالة/صنف/نوع بتتعالج للتسجيل بس من غير سطور.
                    if stmt[0] in ("fun", "class", "type_alias"):
                        self.stmt(stmt, container, indent)
                    continue
                line = stmt_line(stmt)
                if line:
                    lines.append(f"{pad}// سطر {line}")
                lines.extend(self.stmt(stmt, container, indent))
                if self._always_exits(stmt):
                    dead = True
        finally:
            self.cls_scopes.pop()
            self.fn_scopes.pop()
            self.ident_scopes.pop()
            self.const_frames.pop()
        return lines

    def _deferred_block(self, stmts, container, indent, seed=None):
        """جسم مؤجل التنفيذ (زر/حوار): ثابت خارجي يتشاف بتعريفاته كلها."""
        self.deferred_level += 1
        try:
            return self.block(stmts, container, indent, seed=seed)
        finally:
            self.deferred_level -= 1

    def _container_lines(self, var, creation, body, pad, indent,
                         java_type="android.widget.LinearLayout",
                         finish=None):
        """كتلة حاوية مع دفعها على مكدس الحاويات عشان دوال المكونات تضيف جواها."""
        lines = [f"{pad}{{", f"{pad}    {java_type} {var} = {creation};",
                 f"{pad}    SahlUI.pushContainer({var});",
                 f"{pad}    try {{"]
        lines += self.block(body, var, indent + 2)
        if finish:
            lines.append(f"{pad}        {finish}")
        lines.append(f"{pad}    }} finally {{ SahlUI.popContainer(); }}")
        lines.append(f"{pad}}}")
        return lines

    def stmt(self, stmt, container, indent):
        pad = "    " * indent
        kind = stmt[0]
        if kind == "scope":
            var = self.fresh("__scope")
            err = self.fresh("__scopeErr")
            self.scope_stack.append(var)
            body = self.block(stmt[1], container, indent + 2)
            self.scope_stack.pop()
            # رجع/اقطع/كمل في آخر الجسم بيستنوا/يلغوا الأولاد قبلهم،
            # فانتظار إضافي بعدهم يبقى كود مش هيتوصل (javac بيرفضه)
            tail = [] if self._block_always_exits(stmt[1]) else [
                f"{pad}        __sahlScopeAwait({var});"]
            # if (true) عشان كود بعد نطاق آخره رجع يفضل قابل للوصول عند javac
            return [f"{pad}if (true) {{ // نطاق_متزامن (سطر {stmt[2]})",
                    f"{pad}    __SahlScope {var} = __sahlPushScope();",
                    f"{pad}    try {{"] + body + tail + [
                    f"{pad}    }} catch (RuntimeException {err}) {{",
                    f"{pad}        __sahlScopeCancelAwait({var});",
                    f"{pad}        throw {err};",
                    f"{pad}    }} finally {{ __sahlPopScope({var}); }}",
                    f"{pad}}}"]
        if kind == "cancel":
            if stmt[1] is None:
                return [f"{pad}__sahlCancelCurrent(); // الغاء"]
            return [f"{pad}__sahlCancel({self.expr(stmt[1], container)});"
                    f" // الغاء"]
        if kind == "let":
            _, name, value, _ = stmt[:4]
            type_hint = stmt[4] if len(stmt) > 4 else None
            if type_hint:
                self.var_hints[name] = type_hint
                base, _a, _n = split_type(self.resolve_hint(type_hint))
                if base in self.classes:
                    self.var_types[name] = base
            if value is not None and value[0] == "call" and value[1][0] == "var" \
                    and value[1][1] in self.classes:
                self.var_types[name] = value[1][1]
            if value is not None and value[0] == "index" and value[1][0] == "var" \
                    and value[1][1] in self.classes and \
                    self.classes[value[1][1]]["kind"] == "enum":
                self.var_types[name] = value[1][1]
            if value is not None and value[0] == "lambda":
                self.fn_vars.add(name)
                self.fn_var_params[name] = value
            if value is not None and value[0] == "call" \
                    and value[1][0] == "index" and value[1][2][0] == "str" \
                    and value[1][2][1] in self.classes:
                self.var_types[name] = value[1][2][1]
            val = self.expr(value, container) if value is not None else "null"
            if type_hint and value is not None:
                val = self.check_expr(val, type_hint)
            let_annotations = stmt_extras(stmt).get("annotations", [])
            if let_annotations:
                self.var_annotations[name] = let_annotations
                if value is not None:
                    val = (f"SahlStd.validateValue({val}, "
                           f"{java_string(name)}, "
                           f"{self._annotations_java(let_annotations, container)})")
            self._const_declare(name, is_const_decl(stmt), stmt[3])
            self._note_string_var(name, value, type_hint)
            lines = []
            if self.locals_stack and not self._is_promoted(name):
                # إعادة التسمية بعد تقييم القيمة: المهيئ بيشوف الاسم
                # الخارجي المظلل، والتعريف الجديد بيظلله بعدها
                jname = self._declare_ident(name)
                self.locals_stack[-1].add(name)
                final = "final " if is_const_decl(stmt) else ""
                lines.append(f"{pad}{final}Object {jname} = {val}; // {name}")
            else:
                if self.class_field_sink is not None and self._is_promoted(name):
                    if name not in self.class_field_sink:
                        self.class_field_sink.append(name)
                elif name not in self.fields and self._cell_holder(name) is None:
                    self.fields.append(name)
                lines.append(f"{pad}{self.ident(name)} = {val}; // {name}")
            lines += self._annotation_registration_lines(stmt, pad, container)
            return lines
        if kind == "let_multi":
            _, pattern_kind, targets, value, _line = stmt[:5]
            is_const = bool(stmt_extras(stmt).get("const"))
            temp = self.fresh("__destructure")
            lines = [f"{pad}Object {temp} = {self.expr(value, container)};"]
            if pattern_kind == "list":
                rest_index = next(
                    (i for i, t in enumerate(targets) if t[2]), -1)
                items = self.fresh("__destructureItems")
                lines.append(
                    f"{pad}java.util.List<Object> {items} = "
                    f"SahlRT.destructureList({temp}, {len(targets)}, "
                    f"{rest_index});")
                sources = [f"{items}.get({i})"
                           for i in range(len(targets))]
            else:
                lines.append(f"{pad}SahlRT.requireMap({temp});")
                used = [t[1] for t in targets if not t[2]]
                sources = []
                for name, key, is_rest in targets:
                    if is_rest:
                        keys = ", ".join(java_string(k) for k in used)
                        sources.append(
                            f"SahlRT.dictRest({temp}"
                            f"{', ' + keys if keys else ''})")
                    else:
                        sources.append(
                            f"SahlRT.get({temp}, {java_string(key)})")
            for (name, _key, _rest), source in zip(targets, sources):
                if name is None:
                    continue
                self._const_declare(name, is_const, stmt[4])
                if self.locals_stack and not self._is_promoted(name):
                    jname = self._declare_ident(name)
                    self.locals_stack[-1].add(name)
                    final = "final " if is_const else ""
                    lines.append(
                        f"{pad}{final}Object {jname} = {source}; // {name}")
                else:
                    if self.class_field_sink is not None and \
                            self._is_promoted(name):
                        if name not in self.class_field_sink:
                            self.class_field_sink.append(name)
                    elif name not in self.fields and self._cell_holder(name) is None:
                        self.fields.append(name)
                    lines.append(
                        f"{pad}{self.ident(name)} = {source}; // {name}")
            return lines
        if kind == "assign_multi":
            _, targets, values, _line = stmt
            lines, temps = [], []
            if len(values) == 1 and len(targets) > 1:
                temp = self.fresh("__destructure")
                items = self.fresh("__destructureItems")
                lines.append(
                    f"{pad}Object {temp} = "
                    f"{self.expr(values[0], container)};")
                lines.append(
                    f"{pad}java.util.List<Object> {items} = "
                    f"SahlRT.destructureList({temp}, {len(targets)}, -1);")
                temps = [f"{items}.get({i})" for i in range(len(targets))]
            else:
                for value in values:
                    temp = self.fresh("__multiValue")
                    lines.append(
                        f"{pad}Object {temp} = "
                        f"{self.expr(value, container)};")
                    temps.append(temp)
            for target, temp in zip(targets, temps):
                lines += self.stmt(
                    ("assign", target, "=", ("__raw", temp), stmt[3]),
                    container, indent)
            return lines
        if kind == "assign_chain":
            # موجة M: القيمة في مؤقت مرة واحدة ثم لكل هدف
            _, targets, value, _line = stmt
            temp = self.fresh("__chainValue")
            lines = [f"{pad}Object {temp} = "
                     f"{self.expr(value, container)};"]
            for target in targets:
                lines += self.stmt(
                    ("assign", target, "=", ("__raw", temp), stmt[3]),
                    container, indent)
            return lines
        if kind == "assign_pattern":
            return self._assign_pattern_lines(
                stmt[1], self.expr(stmt[2], container), container,
                indent, stmt[3])
        if kind == "print":
            args = ", ".join(self.expr(a, container) for a in stmt[1])
            return [f"{pad}SahlRT.print({args});"]
        if kind == "assign":
            _, target, op, value, _ = stmt
            self._check_const_assign(target, stmt[4])
            if id(stmt) in self.active_string_builders:
                # تجميع نص في حلقة: append على StringBuilder بدل نسخ
                # النص كله كل لفة (التحويل في _string_accumulators).
                # الأجزاء بتتقيم في مؤقتات الأول: لو جزء رمى خطأ،
                # المتغير يفضل زي ما كان قبل الجملة بالظبط.
                _var, builder, flag = self.active_string_builders[id(stmt)]
                lines = []
                appends = []
                for part in self._accumulation_parts(stmt):
                    if part[0] == "str":
                        appends.append(self._append_java(part, container))
                    else:
                        temp = self.fresh("__sbPart")
                        lines.append(
                            f"{pad}Object {temp} = "
                            f"{self.expr(part, container)};")
                        appends.append(f"SahlRT.text({temp})")
                lines.append(f"{pad}{flag} = true;")
                lines += [f"{pad}{builder}.append({append});"
                          for append in appends]
                return lines
            if op != "=" and target[0] in ("index", "safe_index"):
                # موجة EM (بند DW المؤجل): هدف المركب العام كان
                # بيتقيم مرتين في Java المولدة (قراءة وكتابة):
                # set(obj, key, add(get(obj, key), rhs)) فدالة
                # كائن/مفتاح بآثار جانبية بتتنادى مرتين وممكن
                # تقرا عنصر وتكتب غيره. المفسر (DW) بيقيم كائن،
                # مفتاح، قيمة حالية، يمين — مرة واحدة لكل واحد.
                # هنا نفس الترتيب بمؤقتات. المسارات الخاصة
                # (حقل ثابت/نوع معروف/نفسه/الأب) مستقبلها متغير
                # صِرف ومفتاحها حرفي، فمفيهاش أثر جانبي وبتفضل
                # زي ما هي تحت؛ ونفس الشيء لو الكائن والمفتاح
                # الاتنين صِرفين (متغير/حرفي).
                tobj0, tkey0 = target[1], target[2]
                _pure = ("var", "num", "str", "bool", "null")
                _special = target[0] == "index" and tkey0[0] == "str" \
                    and tobj0[0] == "var" and (
                        tobj0[1] in ("نفسه", "this", "الأب", "فوق",
                                     "super")
                        or (tobj0[1] in self.classes
                            and not self.is_local(tobj0[1])
                            and self._static_field_decl(
                                self.classes[tobj0[1]], tkey0[1]))
                        or (tobj0[1] in self.var_types and (
                            any(f[0] == tkey0[1] for f in
                                self._all_fields(self.classes[
                                    self.var_types[tobj0[1]]]))
                            or self._static_field_decl(
                                self.classes[
                                    self.var_types[tobj0[1]]],
                                tkey0[1]))))
                if not _special and not (
                        tobj0[0] in _pure and tkey0[0] in _pure):
                    lines = []
                    # المتغير الصِرف بيتلقط في مؤقت برضه: اليمين
                    # أو المفتاح ممكن يعيد تعيينه، والمفسر بيكتب
                    # في الكائن اللي اتقيم الأول مش الجديد.
                    # الحرفي بس اللي مايحتاجش لقط.
                    if tobj0[0] in ("num", "str", "bool", "null"):
                        obj_node, obj_java = tobj0, None
                    else:
                        obj_temp = self.fresh("__assignObj")
                        lines.append(
                            f"{pad}Object {obj_temp} = "
                            f"{self.expr(tobj0, container)};")
                        # تلميح نوع المستقبل يفضل زي الأصل عشان
                        # قراءة الحالي (امتداد/عملية مجموعة/طريقة)
                        # تختار نفس المسار اللي كانت هتختاره
                        _hint = self._receiver_hint(tobj0)
                        if _hint:
                            self.var_types[obj_temp] = _hint
                        self.fields.append(obj_temp)
                        # الاسم المولد محجوز في java_ident فكان
                        # هيتهشش بدل ما يرجع نفسه؛ تسجيله مؤقتاً
                        # بيخلي قراءة الحالي تستخدم المؤقت حرفياً
                        self.idents[obj_temp] = obj_temp
                        obj_node = ("var", obj_temp, stmt[4])
                        obj_java = obj_temp
                    if tkey0[0] in ("num", "str", "bool", "null"):
                        key_node, key_java = tkey0, None
                    else:
                        key_temp = self.fresh("__assignKey")
                        lines.append(
                            f"{pad}Object {key_temp} = "
                            f"{self.expr(tkey0, container)};")
                        key_node = ("__raw", key_temp)
                        key_java = key_temp
                    try:
                        cur = self.expr(
                            (target[0], obj_node, key_node, stmt[4]),
                            container)
                    finally:
                        if obj_java is not None:
                            self.fields.remove(obj_java)
                            self.var_types.pop(obj_java, None)
                            self.idents.pop(obj_java, None)
                    if obj_java is None:
                        obj_java = self.expr(tobj0, container)
                    if key_java is None and tkey0[0] != "str":
                        key_java = self.expr(tkey0, container)
                    fn = {"+": "add", "-": "sub", "*": "mul",
                          "/": "div", "**": "pow", "%": "mod",
                          "//": "idiv", "&": "bitAnd", "|": "bitOr",
                          "^": "bitXor", "<<": "shiftLeft",
                          ">>": "shiftRight"}[op[:-1]]
                    cur_temp = self.fresh("__assignCur")
                    lines.append(
                        f"{pad}Object {cur_temp} = {cur};")
                    val_temp = self.fresh("__assignVal")
                    lines.append(
                        f"{pad}Object {val_temp} = SahlRT.{fn}"
                        f"({cur_temp}, "
                        f"{self.expr(value, container)});")
                    if target[0] == "safe_index":
                        if tkey0[0] == "str":
                            lines.append(
                                f"{pad}__sahlSafeSet({obj_java}, "
                                f"{java_string(self._member_ident(tkey0[1]))}, "
                                f"{java_string(tkey0[1])}, {val_temp});")
                        else:
                            lines.append(
                                f"{pad}__sahlSafeSetIndex({obj_java}, "
                                f"{key_java}, {val_temp});")
                    elif tkey0[0] == "str":
                        lines.append(
                            f"{pad}__sahlSetMember({obj_java}, "
                            f"{java_string(self._member_ident(tkey0[1]))}, "
                            f"{java_string(tkey0[1])}, {val_temp});")
                    else:
                        lines.append(
                            f"{pad}SahlRT.set({obj_java}, {key_java}, "
                            f"{val_temp});")
                    return lines
            val = self.expr(value, container)
            if op != "=":
                cur = self.expr(target, container)
                fn = {"+": "add", "-": "sub", "*": "mul", "/": "div",
                      "**": "pow", "%": "mod", "//": "idiv",
                      "&": "bitAnd", "|": "bitOr", "^": "bitXor",
                      "<<": "shiftLeft", ">>": "shiftRight"}[op[:-1]]
                val = f"SahlRT.{fn}({cur}, {val})"
            if target[0] == "var":
                if op == "+=" and self._is_string_expr(value):
                    self.string_vars.add(target[1])
                elif op == "=":
                    self._note_string_var(target[1], value)
                elif op != "+=" or target[1] not in self.string_vars:
                    self.string_vars.discard(target[1])
            if target[0] == "var":
                if value[0] == "call" and value[1][0] == "var" and value[1][1] in self.classes:
                    self.var_types[target[1]] = value[1][1]
                if value[0] == "lambda":
                    self.fn_vars.add(target[1])
                    self.fn_var_params[target[1]] = value
                if target[1] in self.var_hints:
                    val = self.check_expr(val, self.var_hints[target[1]])
                if target[1] in self.var_annotations:
                    val = (f"SahlStd.validateValue({val}, "
                           f"{java_string(target[1])}, "
                           f"{self._annotations_java(self.var_annotations[target[1]], container)})")
                self._check_known_name(target[1], stmt[4], assign=True)
                return [f"{pad}{self.ident(target[1])} = {val};"]
            tobj, tkey = target[1], target[2]
            if target[0] == "safe_index":
                obj = self.expr(tobj, container)
                if tkey[0] == "str":
                    return [f"{pad}__sahlSafeSet({obj}, "
                            f"{java_string(self._member_ident(tkey[1]))}, "
                            f"{java_string(tkey[1])}, {val});"]
                return [f"{pad}__sahlSafeSetIndex({obj}, "
                        f"{self.expr(tkey, container)}, {val});"]
            if tkey[0] == "str" and tobj[0] == "var" \
                    and tobj[1] in self.classes \
                    and not self.is_local(tobj[1]) \
                    and self._static_field_decl(
                        self.classes[tobj[1]], tkey[1]):
                _owner, _field = self._static_field_decl(
                    self.classes[tobj[1]], tkey[1])
                if _field[2]:
                    val = self.check_expr(val, _field[2])
                return [f"{pad}{_owner['java']}."
                        f"{self._member_ident(tkey[1])} = {val};"]
            if tkey[0] == "str" and tobj[0] == "var" \
                    and tobj[1] in self.var_types and (
                        any(f[0] == tkey[1] for f in self._all_fields(
                            self.classes[self.var_types[tobj[1]]]))
                        or self._static_field_decl(
                            self.classes[self.var_types[tobj[1]]],
                            tkey[1])):
                info = self.classes[self.var_types[tobj[1]]]
                cls = info["java"]
                for fname, _d, ftype in self._all_fields(info):
                    if fname == tkey[1] and ftype:
                        base, _a, _n = split_type(ftype)
                        if base in info["type_params"]:
                            idx = info["type_params"].index(base)
                            bound = info.get("type_bounds", {}).get(base, "اي")
                            val = (f"__sahlCheckBound({val}, "
                                   f"(({cls}) {self.ident(tobj[1])}).__sahlTypeArgs, {idx}L, "
                                   f"{java_string(self.resolve_hint(bound))})")
                        else:
                            val = self.check_expr(val, ftype)
                _sf = self._static_field_decl(info, tkey[1])
                if _sf is not None and _sf[1][2]:
                    val = self.check_expr(val, _sf[1][2])
                val = (f"__sahlValidateFieldValue({self.ident(tobj[1])}, "
                       f"{java_string(tkey[1])}, {val})")
                return [f"{pad}(({cls}) {self.ident(tobj[1])}).{self._member_ident(tkey[1])} = {val};"]
            if tkey[0] == "str" and tobj[0] == "var" and tobj[1] in ("الأب", "فوق", "super"):
                parent = (self.classes.get(
                    self.current_class.get("parent") or "")
                    if self.current_class else None)
                if parent is not None and not any(
                        f[0] == tkey[1] for f in self._all_fields(parent)):
                    return [f"{pad}__sahlSetMember(this, "
                            f"{java_string(self._member_ident(tkey[1]))}, "
                            f"{java_string(tkey[1])}, {val});"]
                val = (f"__sahlValidateFieldValue(this, "
                       f"{java_string(tkey[1])}, {val})")
                return [f"{pad}super.{self._member_ident(tkey[1])} = {val};"]
            if tkey[0] == "str" and tobj[0] == "var" and tobj[1] in ("نفسه", "this"):
                if self.extension_receiver:
                    hint = self._receiver_hint(tobj)
                    if hint in self.classes:
                        cls = self.classes[hint]["java"]
                        return [f"{pad}(({cls}) __sahlSelf)."
                                f"{self._member_ident(tkey[1])} = {val};"]
                    return [f"{pad}__sahlSafeSet(__sahlSelf, "
                            f"{java_string(self._member_ident(tkey[1]))}, "
                            f"{java_string(tkey[1])}, {val});"]
                if self.current_class is not None and not any(
                        f[0] == tkey[1] for f in
                        self._all_fields(self.current_class)):
                    return [f"{pad}__sahlSetMember(this, "
                            f"{java_string(self._member_ident(tkey[1]))}, "
                            f"{java_string(tkey[1])}, {val});"]
                val = self._field_check(val, tkey[1])
                return [f"{pad}this.{self._member_ident(tkey[1])} = {val};"]
            obj = self.expr(tobj, container)
            if tkey[0] == "str":
                # تعيين بنقطة على مستقبل نوعه مش معروف (نسخة صنف
                # من دالة/قائمة أو قاموس): نفس إصلاح القراءة فوق،
                # SahlRT.set لوحده كان بيرفض نسخ الأصناف.
                return [f"{pad}__sahlSetMember({obj}, "
                        f"{java_string(self._member_ident(tkey[1]))}, "
                        f"{java_string(tkey[1])}, {val});"]
            key = self.expr(tkey, container)
            return [f"{pad}SahlRT.set({obj}, {key}, {val});"]
        if kind == "if":
            _, cond, then, otherwise, _ = stmt
            lines = [f"{pad}if (SahlRT.truthy({self.expr(cond, container)})) {{"]
            lines += self.block(then, container, indent + 1)
            if otherwise:
                lines.append(f"{pad}}} else {{")
                lines += self.block(otherwise, container, indent + 1)
            lines.append(f"{pad}}}")
            return lines
        if kind == "while":
            _, cond, body, _ = stmt

            def make_while(loop_indent):
                lpad = "    " * loop_indent
                lines = [
                    f"{lpad}while (SahlRT.truthy("
                    f"{self.expr(cond, container)})) {{",
                    f"{lpad}    __sahlCheckpoint();"]
                cells = self._loop_cells(body)
                self.cell_scopes.append(cells)
                try:
                    for cname, holder in cells.items():
                        lines.append(
                            f"{lpad}    Object[] {holder} = {{null}}; "
                            f"// خلية {cname} لكل لفة")
                    lines += self.block(body, container, loop_indent + 1)
                finally:
                    self.cell_scopes.pop()
                lines.append(f"{lpad}}}")
                return lines

            return self._with_string_builders(
                body, [cond], indent, make_while)
        if kind == "for_range":
            _, name, start, end, step, body, _ = stmt

            def make_for_range(loop_indent):
                lpad = "    " * loop_indent
                # الحدود والخطوة بتتقيم مرة واحدة زي المفسر، والاتجاه
                # الافتراضي نازل لو النهاية أصغر من البداية. العداد
                # منفصل عن متغير الحلقة: تعيينه جوه الجسم مايغيرش
                # تسلسل اللفات.
                start_temp = self.fresh("__forStart")
                end_temp = self.fresh("__forEnd")
                step_temp = self.fresh("__forStep")
                counter = self.fresh("__forI")
                lines = [
                    f"{lpad}Object {start_temp} = "
                    f"{self.expr(start, container)};",
                    f"{lpad}Object {end_temp} = "
                    f"{self.expr(end, container)};",
                    f"{lpad}if (!({start_temp} instanceof Number) || "
                    f"!({end_temp} instanceof Number)) throw new "
                    f"RuntimeException(\"«كرر من ... الى ...» بتاخد "
                    f"أرقام بس\");",
                    f"{lpad}Object {step_temp} = "
                    + (f"{self.expr(step, container)};" if step else
                       f"(SahlRT.cmp({end_temp}, {start_temp}) >= 0 "
                       f"? 1L : -1L);"),
                    f"{lpad}if (!({step_temp} instanceof Number)) throw "
                    f"new RuntimeException(\"خطوة الحلقة لازم تكون رقم\");",
                    f"{lpad}if (SahlRT.cmp({step_temp}, 0L) == 0) throw "
                    f"new RuntimeException(\"خطوة الحلقة ماينفعش تكون صفر\");",
                    f"{lpad}for (Object {counter} = {start_temp}; "
                    f"SahlRT.cmp({step_temp}, 0L) > 0 "
                    f"? SahlRT.cmp({counter}, {end_temp}) <= 0 "
                    f": SahlRT.cmp({counter}, {end_temp}) >= 0; "
                    f"{counter} = SahlRT.add({counter}, {step_temp})) {{"]
                self.ident_scopes.append(self._shadow_frame([name]))
                self.locals_stack.append({name})
                cells = self._loop_cells(body, name)
                self.cell_scopes.append(cells)
                try:
                    if name in cells:
                        lines.append(
                            f"{lpad}    Object[] {cells[name]} = "
                            f"{{{counter}}}; // خلية {name} لكل لفة")
                    else:
                        jname = self.ident(name)
                        decl = "" if self._is_promoted(name) else "Object "
                        lines.append(
                            f"{lpad}    {decl}{jname} = {counter}; // {name}")
                    for cname, holder in cells.items():
                        if cname != name:
                            lines.append(
                                f"{lpad}    Object[] {holder} = {{null}}; "
                                f"// خلية {cname} لكل لفة")
                    lines += self.block(
                        body, container, loop_indent + 1,
                        seed={name: False})
                    lines.append(f"{lpad}}}")
                    return lines
                finally:
                    self.cell_scopes.pop()
                    self.locals_stack.pop()
                    self.ident_scopes.pop()

            return self._with_string_builders(
                body, [start, end, step], indent, make_for_range,
                loop_var=name)
        if kind == "for_in":
            _, name, iterable, body, _ = stmt
            hint = self._receiver_hint(iterable)
            is_channel = hint in ("قناة", "channel") or (
                iterable[0] == "call" and iterable[1][0] == "var"
                and iterable[1][1] in ("قناة", "channel"))

            def make_for_in(loop_indent):
                lpad = "    " * loop_indent
                iter_java = self.expr(iterable, container)
                if is_channel:
                    chan = self.fresh("__chan")
                    item = self.fresh("__chanItem")
                    self.ident_scopes.append(self._shadow_frame([name]))
                    self.locals_stack.append({name})
                    cells = self._loop_cells(body, name)
                    self.cell_scopes.append(cells)
                    try:
                        if name in cells:
                            decl_line = (
                                f"{lpad}        Object[] {cells[name]} = "
                                f"{{{item}}}; // خلية {name} لكل لفة")
                        else:
                            jname = self.ident(name)
                            decl = "" if self._is_promoted(name) else "Object "
                            decl_line = (
                                f"{lpad}        {decl}{jname} = {item}; "
                                f"// {name}")
                        lines = [
                            f"{lpad}{{",
                            f"{lpad}    Object {chan} = {iter_java};",
                            f"{lpad}    while (true) {{",
                            f"{lpad}        Object {item} = "
                            f"__sahlChannelNext({chan});",
                            f"{lpad}        if ({item} == __SAHL_CLOSED) "
                            f"break;",
                            decl_line]
                        for cname, holder in cells.items():
                            if cname != name:
                                lines.append(
                                    f"{lpad}        Object[] {holder} = "
                                    f"{{null}}; // خلية {cname} لكل لفة")
                        lines += self.block(
                            body, container, loop_indent + 2,
                            seed={name: False})
                        lines += [f"{lpad}    }}", f"{lpad}}}"]
                        return lines
                    finally:
                        self.cell_scopes.pop()
                        self.locals_stack.pop()
                        self.ident_scopes.pop()
                if hint in ("تدفق", "flow") or (
                        iterable[0] == "call"
                        and iterable[1][0] == "var"
                        and iterable[1][1] in (
                            "تدفق", "flow", "تدفق_من", "flow_of")):
                    iter_java = f"__sahlFlowList({iter_java})"
                self.ident_scopes.append(self._shadow_frame([name]))
                self.locals_stack.append({name})
                cells = self._loop_cells(body, name)
                self.cell_scopes.append(cells)
                try:
                    if name in cells:
                        item = self.fresh("__item")
                        lines = [
                            f"{lpad}for (Object {item} : "
                            f"__sahlIterate({iter_java})) {{",
                            f"{lpad}    Object[] {cells[name]} = "
                            f"{{{item}}}; // خلية {name} لكل لفة"]
                    elif self._is_promoted(name):
                        jname = self.ident(name)
                        item = self.fresh("__item")
                        lines = [
                            f"{lpad}for (Object {item} : "
                            f"__sahlIterate({iter_java})) {{",
                            f"{lpad}    {jname} = {item};"]
                    else:
                        jname = self.ident(name)
                        lines = [
                            f"{lpad}for (Object {jname} : "
                            f"__sahlIterate({iter_java})) {{"]
                    for cname, holder in cells.items():
                        if cname != name:
                            lines.append(
                                f"{lpad}    Object[] {holder} = {{null}}; "
                                f"// خلية {cname} لكل لفة")
                    lines += self.block(
                        body, container, loop_indent + 1,
                        seed={name: False})
                    lines.append(f"{lpad}}}")
                    # خروج بدري (اقطع/رجع/خطأ) بيقفل المولد فاخيرا
                    # بتاعته تشتغل — زي المفسر بالظبط
                    src = self.fresh("__iterSrc")
                    wrapped = [f"{lpad}{{",
                               f"{lpad}    Object {src} = {iter_java};",
                               f"{lpad}    try {{"]
                    for _line in lines:
                        wrapped.append(_line.replace(
                            f"__sahlIterate({iter_java})",
                            f"__sahlIterate({src})"))
                    wrapped += [
                        f"{lpad}    }} finally {{",
                        f"{lpad}        __sahlCloseIfGenerator({src});",
                        f"{lpad}    }}",
                        f"{lpad}}}"]
                    return wrapped
                finally:
                    self.cell_scopes.pop()
                    self.locals_stack.pop()
                    self.ident_scopes.pop()

            return self._with_string_builders(
                body, [iterable], indent, make_for_in, loop_var=name,
                channel=is_channel)
        if kind == "fun":
            if not stmt_extras(stmt).get("receiver_type"):
                self._const_declare(stmt[1], False, stmt[4])
            if stmt[3] is None:
                return [f"{pad}// دالة مجردة {stmt[1]}"]
            promoted_sink = []
            method = self._method_java(
                stmt, 1, promoted_sink,
                name_override=self._fn_java_name(stmt))
            for pname in promoted_sink:
                if pname not in self.fields:
                    self.fields.append(pname)
            self.methods.append("\n".join(method))
            return self._annotation_registration_lines(stmt, pad, container)
        if kind == "type_alias":
            self._const_declare(stmt[1], False, stmt[3])
            self.aliases[stmt[1]] = stmt[2]
            return [f"{pad}// اسم_نوع {stmt[1]} = {stmt[2]}"]
        if kind == "match":
            return self._match_java(stmt, container, indent)
        if kind == "return":
            val = self.expr(stmt[1], container) if stmt[1] is not None else "null"
            if self.return_type_stack and self.return_type_stack[-1][0]:
                hint, type_params = self.return_type_stack[-1][:2]
                bounds = self.return_type_stack[-1][2] \
                    if len(self.return_type_stack[-1]) > 2 else {}
                bindings = {p: bounds.get(p) for p in type_params}
                val = self.check_expr(val, hint, bindings)
            if self.scope_stack:
                return [f"{pad}__sahlScopeAwait({self.scope_stack[-1]});",
                        f"{pad}return {val};"]
            return [f"{pad}return {val};"]
        if kind == "break":
            if self.scope_stack:
                return [f"{pad}__sahlScopeCancelAwait({self.scope_stack[-1]});",
                        f"{pad}break;"]
            return [f"{pad}break;"]
        if kind == "continue":
            if self.scope_stack:
                return [f"{pad}__sahlScopeCancelAwait({self.scope_stack[-1]});",
                        f"{pad}continue;"]
            return [f"{pad}continue;"]
        if kind == "expr":
            return [f"{pad}{self.expr(stmt[1], container)};"]
        if kind == "import":
            return [f"{pad}// استورد {stmt[1]}"]
        if kind == "throw":
            # القيمة بتتحفظ بنوعها (موجة 19): ارمي 42 وخطأ + 1 = 43
            # زي المفسر، مش نص "42" + 1. رسالة الاستثناء نص القيمة.
            return [f"{pad}throw new SahlRT.SahlThrow({self.expr(stmt[1], container)});"]
        if kind == "try":
            _, body, catch_name, catch_body, finally_body, _ = stmt
            lines = [f"{pad}try {{"]
            lines += self.block(body, container, indent + 1)
            if catch_body is not None:
                lines.append(f"{pad}}} catch (RuntimeException __err) {{")
                lines.append(f"{pad}    if (__err instanceof SahlRT.GeneratorClose || __err instanceof __SahlCancelled) throw __err;")
                if catch_name:
                    self.ident_scopes.append(
                        self._shadow_frame([catch_name]))
                    self.locals_stack.append({catch_name})
                    lines.append(f"{pad}    Object {self.ident(catch_name)} = __err instanceof SahlRT.SahlThrow ? ((SahlRT.SahlThrow) __err).value : __err instanceof SahlRT.GeneratorThrow ? ((SahlRT.GeneratorThrow) __err).value : __err.getMessage(); // {catch_name}")
                    lines += self.block(catch_body, container, indent + 1,
                                        seed={catch_name: False})
                    self.locals_stack.pop()
                    self.ident_scopes.pop()
                else:
                    lines += self.block(catch_body, container, indent + 1)
            if finally_body:
                # موجة EN: اخيرا بتشتغل من غير نقاط إلغاء (زي
                # finally_depth في المفسر) فـ نام/اطلق/انتظر جواها
                # مايتقطعوش بإلغاء المهمة اللي بيتنضف منها
                lines.append(f"{pad}}} finally {{")
                lines.append(f"{pad}    __sahlFinallyEnter();")
                lines.append(f"{pad}    try {{")
                lines += self.block(finally_body, container, indent + 2)
                lines.append(f"{pad}    }} finally {{ __sahlFinallyExit(); }}")
            lines.append(f"{pad}}}")
            return lines
        if kind == "class":
            # generated as inner class in generate()
            self._const_declare(stmt[1], False, stmt[3])
            return (self._annotation_registration_lines(stmt, pad, container)
                    + self._class_meta_registration_lines(stmt, pad, container))
        # ---- UI DSL ----
        if kind == "heading":
            return [f"{pad}SahlUI.title({container}, {self.expr(stmt[1], container)});"]
        if kind == "subtitle":
            return [f"{pad}SahlUI.subtitle({container}, {self.expr(stmt[1], container)});"]
        if kind == "spacer":
            return [f"{pad}SahlUI.spacer({container}, {self.expr(stmt[1], container)});"]
        if kind == "lottie":
            return [f"{pad}SahlUI.lottie({container}, {self.expr(stmt[1], container)});"]
        if kind == "permission":
            node = stmt[1]
            if node[0] == "str":
                perm = validate_permission(
                    PERMISSION_MAP.get(node[1], node[1]),
                    stmt[2] if len(stmt) > 2 else None)
                if perm not in self.permissions:
                    self.permissions.append(perm)
                # موقع دقيق بيعلن التقريبي معاه: أندرويد 12+ بيعرض
                # اختيار الدقة بس لو الاتنين معلنين في المانيفست
                if perm == "android.permission.ACCESS_FINE_LOCATION" \
                        and "android.permission.ACCESS_COARSE_LOCATION" \
                        not in self.permissions:
                    self.permissions.append(
                        "android.permission.ACCESS_COARSE_LOCATION")
            return []
        if kind in ("card", "row", "column"):
            var = self.fresh(kind)
            fn = {"card": "card", "row": "row", "column": "column"}[kind]
            return self._container_lines(
                var, f"SahlUI.{fn}({container})", stmt[1], pad, indent)
        if kind in ("grid", "absolute"):
            # موجة 1.1: شبكة 2 { أبناء } / مطلق 260 { أبناء }
            var = self.fresh(kind)
            default = "2L" if kind == "grid" else "220L"
            arg = self.expr(stmt[1], container) \
                if stmt[1] is not None else default
            gap = self.expr(stmt[2], container) \
                if stmt[2] is not None else "null"
            if kind == "grid":
                return self._container_lines(
                    var, f"SahlDesign.gridBlock({container}, {arg}, {gap})",
                    stmt[3], pad, indent,
                    java_type="android.widget.GridLayout",
                    finish=f"SahlDesign.finishGrid({var}, {arg}, {gap});")
            return self._container_lines(
                var, f"SahlDesign.absoluteBlock({container}, {arg})",
                stmt[3], pad, indent,
                java_type="android.widget.FrameLayout",
                finish=f"SahlDesign.finishAbsolute({var});")
        if kind == "button":
            _, label, icon, body, _ = stmt
            icon_java = self.expr(icon, container) if icon is not None else "null"
            lines = [f"{pad}SahlUI.button({container}, {self.expr(label, container)}, {icon_java}, () -> {{"]
            lines += self._deferred_block(body, container, indent + 1)
            lines.append(f"{pad}}});")
            return lines
        if kind == "theme":
            return [f"{pad}SahlUI.applyTheme({self._theme_arg(stmt[1], container)});"]
        if kind == "animate":
            var = self.fresh("anim")
            return self._container_lines(
                var, f"SahlUI.animated({container}, {self.expr(stmt[1], container)})",
                stmt[2], pad, indent)
        if kind == "page":
            _, name, icon, body, _ = stmt
            var = self.fresh("page")
            icon_java = self.expr(icon, container) if icon is not None else "null"
            return self._container_lines(
                var,
                f"SahlUI.page({container}, {self.expr(name, container)}, {icon_java})",
                body, pad, indent)
        if kind == "navigate":
            return [f"{pad}SahlUI.navigate({self.expr(stmt[1], container)});"]
        if kind == "back":
            return [f"{pad}SahlUI.back();"]
        if kind in ("bottomnav", "tabs"):
            items = [s for s in stmt[1] if s[0] == "navitem"]
            labels = ", ".join(self.expr(s[1], container) for s in items)
            icons = ", ".join(self.expr(s[2], container) if s[2] is not None
                              else "null" for s in items)
            fn = "bottomNav" if kind == "bottomnav" else "tabs"
            return [f"{pad}SahlUI.{fn}({container}, new Object[]{{{labels}}}, "
                    f"new Object[]{{{icons}}});"]
        if kind == "navitem":
            return [f"{pad}// عنصر تنقل: {stmt[1][1] if stmt[1][0] == 'str' else ''}"]
        if kind in ("glass", "gradientcard", "liquidglass"):
            var = self.fresh(kind)
            fn = {"glass": "glass", "gradientcard": "gradientCard",
                  "liquidglass": "liquidGlass"}[kind]
            spec = self.expr(stmt[1], container) \
                if stmt[1] is not None else "null"
            return self._container_lines(
                var, f"SahlDesign.{fn}({container}, {spec})",
                stmt[2], pad, indent)
        if kind == "group":
            var = self.fresh("group")
            title = self.expr(stmt[1], container) if stmt[1] is not None else '""'
            return self._container_lines(
                var, f"SahlDesign.group({container}, {title})", stmt[2], pad, indent)
        if kind in ("drawer", "listview"):
            var = self.fresh(kind)
            fn = "drawer" if kind == "drawer" else "listView"
            return self._container_lines(
                var, f"SahlUI.{fn}({container})", stmt[1], pad, indent)
        if kind in ("dialog", "confirm"):
            _, title, text, body, _ = stmt
            buttons = [s for s in body if s[0] == "button"]
            lines = self.block([s for s in body if s[0] != "button"], container, indent)
            labels = ", ".join(self.expr(b[1], container) for b in buttons)
            actions = []
            for b in buttons:
                inner = "\n".join(
                    self._deferred_block(b[3], container, indent + 2))
                actions.append(f"() -> {{\n{inner}\n{pad}    }}")
            fn = "dialog" if kind == "dialog" else "confirm"
            lines.append(
                f"{pad}SahlUI.{fn}({self.expr(title, container)}, "
                f"{self.expr(text, container)}, new Object[]{{{labels}}}, "
                f"new SahlUI.Click[]{{{', '.join(actions)}}});")
            return lines
        if kind == "sheet":
            var = self.fresh("sheet")
            return self._container_lines(
                var, f"SahlUI.sheet({container}, {self.expr(stmt[1], container)})",
                stmt[2], pad, indent)
        if kind == "toast":
            return [f"{pad}SahlUI.toast({self.expr(stmt[1], container)});"]
        if kind in ("listitem", "chip"):
            _, label, icon, body, _ = stmt
            icon_java = self.expr(icon, container) if icon is not None else "null"
            fn = "listItem" if kind == "listitem" else "chip"
            lines = [f"{pad}SahlUI.{fn}({container}, {self.expr(label, container)}, "
                     f"{icon_java}, () -> {{"]
            lines += self._deferred_block(body, container, indent + 1)
            lines.append(f"{pad}}});")
            return lines
        if kind == "search":
            return [f"{pad}SahlUI.search({container}, {self.expr(stmt[1], container)});"]
        if kind == "avatar":
            sub = self.expr(stmt[2], container) if stmt[2] is not None else "null"
            return [f"{pad}SahlUI.avatar({container}, {self.expr(stmt[1], container)}, {sub});"]
        if kind == "divider":
            return [f"{pad}SahlUI.divider({container});"]
        if kind == "badge":
            return [f"{pad}SahlUI.badge({container}, {self.expr(stmt[1], container)});"]
        if kind == "app":
            return self.block(stmt[2], container, indent)
        raise SahlError(f"جملة مش مدعومة في المحول: {kind}")

    def _method_java(self, stmt, indent, promoted_sink, prefix="private ",
                      body_override=None, name_override=None):
        """دالة/طريقة Java من عقدة fun — عامة/غير متزامنة/أنواع معاملات ورجوع."""
        _, name, params, body = stmt[:4]
        if body_override is not None:
            body = body_override
        extras = stmt_extras(stmt)
        if extras.get("is_static"):
            for _stmt in walk_stmts(body or []):
                for _expr in stmt_exprs(_stmt):
                    for _sub in walk_exprs(_expr):
                        if _sub[0] == "var" and _sub[1] in (
                                "نفسه", "this", "الأب", "فوق", "super"):
                            raise SahlError(
                                f"الدالة المشتركة «{name}» مفيهاش "
                                f"«نفسه» — هي بتشتغل على الصنف كله، "
                                f"مش نسخة. استخدم اسم الصنف للحقول "
                                f"المشتركة", stmt[4])
        pad = "    " * indent
        is_gen = body_is_generator(body)
        gen_hint = None
        if not is_gen and extras.get("return_type") and \
                split_type(self.resolve_hint(
                    extras["return_type"]))[0] in (
                    "مولد", "generator", "مولد_غير_متزامن",
                    "async_generator"):
            raise SahlError(
                f"الدالة «{name}» نوع رجوعها "
                f"«{extras['return_type']}» بس جسمها مفيهوش ولد",
                stmt[4])
        if is_gen:
            if name in ("انشئ", "بناء"):
                raise SahlError(
                    "دالة «انشئ» ماينفعش تولد (ولد) — البناء لازم "
                    "يخلص ويرجع نسخة", stmt[4])
            if extras.get("extension_property"):
                raise SahlError(
                    f"خاصية الامتداد «{name}» ماينفعش تولد", stmt[4])
            if extras.get("return_type"):
                _base, _args, _n = split_type(
                    self.resolve_hint(extras["return_type"]))
                _wanted = (("مولد_غير_متزامن", "async_generator")
                           if extras.get("is_async")
                           else ("مولد", "generator"))
                if _base not in _wanted:
                    raise SahlError(
                        f"الدالة المولدة «{name}» نوع رجوعها لازم "
                        f"يكون {_wanted[0]}<نوع_القيم>، مش "
                        f"«{extras['return_type']}»", stmt[4])
                gen_hint = _args[0] if _args else None
        promoted = self._captured_locals(params, body)
        gen_cells = {}
        if is_gen:
            for _n in list(params) + [q for q in promoted
                                      if q not in params]:
                gen_cells[_n] = self.fresh("__genCell")
        if extras.get("is_static") and promoted and not is_gen:
            raise SahlError(
                f"الدالة المشتركة «{name}» بتلتقط معامل بيتغير جوه "
                f"دالة مجهولة ({'، '.join(sorted(promoted))}) — ده "
                f"مش مدعوم في APK للمشتركة، خليه دالة عادية أو "
                f"متغيرش المعامل بعد الالتقاط", stmt[4])
        if not is_gen:
            for pname in promoted:
                if pname not in promoted_sink:
                    promoted_sink.append(pname)
        # دالة Java جديدة: نطاقات المحلي/الملتقط/إعادة التسمية بتاعة
        # اللي بره ماتتسربش جواها
        saved_locals = self.locals_stack
        saved_promoted = self.promoted_stack
        saved_ident_scopes = self.ident_scopes
        saved_cells = self.cell_scopes
        self.locals_stack = [set(params)]
        self.promoted_stack = [promoted]
        self.ident_scopes = []
        self.cell_scopes = [gen_cells] if is_gen else []
        saved_scopes = self.scope_stack
        self.scope_stack = []
        self.return_type_stack.append((
            None if is_gen else extras.get("return_type"),
            extras.get("type_params", []),
            extras.get("type_bounds", {})))
        if not hasattr(self, "_yield_hints"):
            self._yield_hints = []
        if is_gen:
            self._yield_hints.append(gen_hint)
        # أنواع المتغيرات المحلية ماتتسربش لدالة تانية: نفس الاسم
        # في دالتين ممكن يكون نسختين من صنفين مختلفين، والتسرب
        # كان بيطلع cast لصنف غلط (javac يفشل أو حقل غلط)
        saved_var_types = dict(self.var_types)
        saved_var_hints = dict(self.var_hints)
        saved_fn_vars = set(self.fn_vars)
        saved_fn_var_params = dict(self.fn_var_params)
        saved_var_annotations = dict(self.var_annotations)
        saved_const_obj_types = dict(self.const_obj_types)
        for pname, hint in extras.get("param_types", {}).items():
            self.var_hints[pname] = hint
        saved_receiver = self.extension_receiver
        if extras.get("receiver_type"):
            self.extension_receiver = extras["receiver_type"]
        saved_strings = self.string_vars
        self.string_vars = (
            (set(saved_strings) | self.global_string_vars) - set(params)
        ) | {p for p, hint in extras.get("param_types", {}).items()
             if split_type(self.resolve_hint(hint))[0] in ("نص", "string")}
        self.deferred_level += 1
        try:
            body_lines = self.block(
                body, "SahlUI.currentRoot()",
                indent + 2 if (extras.get("is_async") or is_gen)
                else indent + 1,
                seed={p: False for p in params})
        finally:
            self.deferred_level -= 1
            if is_gen:
                self._yield_hints.pop()
            self.string_vars = saved_strings
        self.scope_stack = saved_scopes
        self.extension_receiver = saved_receiver
        self.var_types = saved_var_types
        self.var_hints = saved_var_hints
        self.fn_vars = saved_fn_vars
        self.fn_var_params = saved_fn_var_params
        self.var_annotations = saved_var_annotations
        self.const_obj_types = saved_const_obj_types
        self.return_type_stack.pop()
        self.promoted_stack = saved_promoted
        self.locals_stack = saved_locals
        self.ident_scopes = saved_ident_scopes
        self.cell_scopes = saved_cells
        params_java = ", ".join(
            f"Object {self._member_ident(p)}"
            f"{'_arg' if p in promoted and not is_gen else ''}"
            for p in params)
        if extras.get("receiver_type"):
            method_name = self._extension_java_name(stmt)
            params_java = "Object __sahlSelf" + \
                (f", {params_java}" if params_java else "")
            label = f"امتداد {extras['receiver_type']}.{name}"
        else:
            method_name = name_override or self._member_ident(name)
            label = name
        method = [f"{pad}{prefix}Object {method_name}({params_java}) "
                  f"{{ // {label} (سطر {stmt[4]})"]
        if extras.get("receiver_type"):
            receiver = self.resolve_hint(extras["receiver_type"])
            base, _a, _n = split_type(receiver)
            if base not in ("اي", "أي", "عنصر", "any"):
                method.append(
                    f"{pad}    __sahlCheckType(__sahlSelf, "
                    f"{java_string(receiver)});")
        if not is_gen:
            method += [f"{pad}    {self._member_ident(p)} = {self._member_ident(p)}_arg; // {p}"
                       for p in params if p in promoted]
        for pname in params:
            hint = extras.get("param_types", {}).get(pname)
            if hint:
                checked = self.check_expr(
                    self._member_ident(pname), hint,
                    {p: extras.get("type_bounds", {}).get(p)
                     for p in extras.get("type_params", [])})
                if checked != self._member_ident(pname):
                    # فحص بس من غير إعادة تعيين (عشان التقاط اللامبدا في async)
                    method.append(f"{pad}    {checked};")
        if is_gen:
            # النداء بيرجع مولد كسول فوراً؛ الجسم مايشتغلش غير
            # مع أول سحبة على خيط المولد. الخلايا لكل نسخة مولد
            # لوحدها فمولدين متداخلين مايشاركوش معاملات/محليات.
            method.append(
                f"{pad}    return "
                + ("__sahlAsyncGenerator(" if extras.get("is_async")
                   else "__sahlGenerator(")
                + f"{java_string(name)}, (SahlRT.SahlFn) (__genArgs) -> {{")
            for _n, _holder in gen_cells.items():
                _init = (self._member_ident(_n) if _n in params
                         else "null")
                method.append(
                    f"{pad}        Object[] {_holder} = "
                    f"{{{_init}}}; // خلية {_n}")
            method += body_lines
            if self._needs_return(body):
                method.append(f"{pad}        return null;")
            method.append(f"{pad}    }});")
        elif extras.get("is_async"):
            # موجة EN: زي المفسر — النداء بيطلق مهمة منظمة
            # (نطاق محيط + أب) ويرجع مستقبلها
            method.append(f"{pad}    return __sahlLaunchFuture("
                          f"(SahlRT.SahlFn) (__asyncArgs) -> {{")
            method += body_lines
            if self._needs_return(body):
                method.append(f"{pad}        return null;")
            method.append(f"{pad}    }});")
        else:
            method += body_lines
            if self._needs_return(body):
                method.append(f"{pad}    return null;")
        method.append(f"{pad}}}")
        return method

    def _pattern_java(self, subject, pattern, container):
        """(شرط Java، [(اسم ربط، تعبير قيمة)]) لنمط طابق."""
        kind = pattern[0]
        if kind == "wildcard":
            return "true", []
        if kind == "var":
            return "true", [(pattern[1], subject)]
        if kind == "lit":
            return f"SahlRT.eq({subject}, {self.expr(pattern[1], container)})", []
        if kind == "range":
            lo = f"{pattern[1]}L" if isinstance(pattern[1], int) \
                else repr(pattern[1])
            hi = f"{pattern[2]}L" if isinstance(pattern[2], int) \
                else repr(pattern[2])
            hi_op = "<=" if pattern[3] else "<"
            return (f"({subject} instanceof Number && "
                    f"SahlRT.cmp({subject}, {lo}) >= 0 && "
                    f"SahlRT.cmp({subject}, {hi}) {hi_op} 0)"), []
        if kind == "enum":
            info = self.classes.get(pattern[1])
            if info is not None:
                return f"{subject} == {info['java']}.{self._member_ident(pattern[2])}", []
            return "false", []
        if kind == "type":
            resolved = self.resolve_hint(pattern[1])
            binds = [(pattern[2], subject)] if pattern[2] != "_" else []
            return f"__sahlIsType({subject}, {java_string(resolved)})", binds
        if kind == "list":
            conds = [f"{subject} instanceof java.util.List",
                     f"((java.util.List<?>) {subject}).size() == {len(pattern[1])}"]
            binds = []
            for i, sub in enumerate(pattern[1]):
                cond, sub_binds = self._pattern_java(
                    f"((java.util.List<?>) {subject}).get({i})", sub, container)
                if cond != "true":
                    conds.append(cond)
                binds += sub_binds
            return "(" + " && ".join(conds) + ")", binds
        return "false", []

    def _match_java(self, stmt, container, indent):
        pad = "    " * indent
        subject = self.fresh("__match")
        lines = [f"{pad}{{",
                 f"{pad}    Object {subject} = {self.expr(stmt[1], container)};"]
        cases = stmt[2]

        def gen_case(index, level):
            if index >= len(cases):
                return []
            patterns, guard, body = cases[index]
            ipad = "    " * level
            conds, binds = [], []
            for pattern in patterns:
                cond, pattern_binds = self._pattern_java(subject, pattern,
                                                         container)
                conds.append(cond)
                if not binds:
                    binds = pattern_binds
            out = [f"{ipad}if ({' || '.join(conds)}) {{"]
            self.ident_scopes.append(self._shadow_frame(
                [bname for bname, _value in binds]))
            if self.locals_stack:
                for bname, _value in binds:
                    self.locals_stack[-1].add(bname)
            out += [f"{ipad}    Object {self.ident(bname)} = {value}; // {bname}"
                    for bname, value in binds]
            self.const_frames.append(_ConstFrame(
                body, self.deferred_level,
                {bname: False for bname, _value in binds}))
            try:
                if guard is not None:
                    out.append(f"{ipad}    if (SahlRT.truthy("
                               f"{self.expr(guard, container)})) {{")
                    out += self.block(body, container, level + 2)
                    out.append(f"{ipad}    }} else {{")
                else:
                    out += self.block(body, container, level + 1)
            finally:
                self.const_frames.pop()
                self.ident_scopes.pop()
            if guard is not None:
                out += gen_case(index + 1, level + 2)
                out.append(f"{ipad}    }}")
            out.append(f"{ipad}}} else {{")
            # حالة شاملة من غير حارس: شرطها true حرفياً، والحالات اللي
            # بعدها ميتة في سهل وunreachable عند javac لو اتولدت
            unconditional = guard is None and any(
                pattern[0] in ("wildcard", "var") for pattern in patterns)
            if unconditional:
                # else دي مستحيلة في سهل، وthrow فيها بيخلي تحليل javac
                # يوافق إن مفيش سقوط بعد طابق شامل كل حالاته بتخرج
                out.append(f"{ipad}    throw new RuntimeException("
                           f"{java_string('طابق مالقاش حالة تناسب')});")
            else:
                out += gen_case(index + 1, level + 1)
            out.append(f"{ipad}}}")
            return out

        lines += gen_case(0, indent + 1)
        lines.append(f"{pad}}}")
        return lines

    def _theme_arg(self, expr, container):
        """سمة نصية/لون -> تعبير Java؛ قاموس ألوان -> نداء applyThemeColors."""
        if expr[0] == "dict":
            keys = {"accent": 0, "لون_اساسي": 0, "background": 1, "خلفية": 1,
                    "surface": 2, "سطح": 2, "text": 3, "نص": 3}
            args = ["null", "null", "null", "null"]
            for key, value in expr[1]:
                if key[0] == "str" and key[1] in keys:
                    args[keys[key[1]]] = self.expr(value, container)
            return "SahlUI.themeColors(" + ", ".join(args) + ")"
        return self.expr(expr, container)

    @staticmethod
    def _is_literal_node(node):
        if not isinstance(node, tuple) or not node:
            return False
        if node[0] in ("num", "str", "bool", "null"):
            return True
        if node[0] == "list":
            return all(Codegen._is_literal_node(x) for x in node[1])
        if node[0] == "dict":
            return all(Codegen._is_literal_node(k)
                       and Codegen._is_literal_node(v) for k, v in node[1])
        if node[0] == "unary" and node[1] == "-":
            return Codegen._is_literal_node(node[2])
        return False

    def _annotations_java(self, annotations, container):
        entries = []
        for name, arg_nodes, kwarg_nodes, _line in annotations:
            values = ", ".join(self.expr(a, container) for a in arg_nodes)
            named = ", ".join(
                f"{java_string(k)}, {self.expr(v, container)}"
                for k, v in kwarg_nodes.items())
            entries.append(
                f'SahlRT.map("الاسم", {java_string(name)}, '
                f'"القيم", SahlRT.list({values}), '
                f'"مسماة", SahlRT.map({named}), '
                f'"name", {java_string(name)}, '
                f'"values", SahlRT.list({values}))')
        return f"SahlRT.list({', '.join(entries)})"

    def _annotation_registration_lines(self, stmt, pad, container):
        """تسجيل تعليقات غير حرفية عند نقطة التعريف (الحرفية في أول onCreate)."""
        annotations = stmt_extras(stmt).get("annotations", [])
        if not annotations:
            return []
        literal = all(self._is_literal_node(a)
                      for _n, args, kwargs, _l in annotations
                      for a in list(args) + list(kwargs.values()))
        if literal:
            return []
        return [f"{pad}__sahlRegisterAnnotations({java_string(stmt[1])}, "
                f"{self._annotations_java(annotations, container)});"]

    def _static_safe_default(self, node, params=()):
        # افتراضية تنفع في تسجيل static: حرفيات ومعاملات سابقة بس
        if not isinstance(node, tuple) or not node:
            return False
        if node[0] in ("num", "str", "bool", "null"):
            return True
        if node[0] == "var":
            return node[1] in params
        if node[0] == "list":
            return all(self._static_safe_default(x, params)
                       for x in node[1])
        if node[0] == "dict":
            return all(self._static_safe_default(k, params)
                       and self._static_safe_default(v, params)
                       for k, v in node[1])
        if node[0] == "unary":
            return self._static_safe_default(node[2], params)
        if node[0] == "bin":
            return (self._static_safe_default(node[2], params)
                    and self._static_safe_default(node[3], params))
        return False

    def _class_meta_java(self, name, info, static_safe=False):
        """بيانات وصفية للصنف (انعكاس/تسلسل/تحقق wave8) كتعبير Java."""
        root = "SahlUI.currentRoot()"
        field_entries = []
        for fname, fdefault, ftype in info["fields"]:
            annotations = info.get("field_annotations", {}).get(fname, [])
            default_fn = "null"
            if fdefault is not None and not (
                    static_safe
                    and not self._static_safe_default(fdefault)):
                default_fn = ("(SahlRT.SahlFn) (__a) -> { return "
                              f"{self.expr(fdefault, root)}; }}")
            field_entries.append(
                f'SahlRT.map("الاسم", {java_string(fname)}, '
                f'"java", {java_string(self._member_ident(fname))}, '
                f'"type", {java_string(ftype) if ftype else "null"}, '
                f'"const", {str(fname in info.get("const_fields", ())).lower()}, '
                f'"hasDefault", {str(fdefault is not None).lower()}, '
                f'"defaultFn", {default_fn}, '
                f'"owner", {java_string(name)}, '
                f'"annotations", {self._annotations_java(annotations, root)})')
        method_entries = []
        for method in info["methods"]:
            mex = stmt_extras(method)
            param_types = mex.get("param_types", {})
            types_map = ", ".join(
                f"{java_string(p)}, {java_string(t)}"
                for p, t in param_types.items())
            method_java_name = (
                self._init_ident(info, method[1])
                if method[1] in ("انشئ", "بناء")
                and info["kind"] in ("class", "data")
                else self._member_ident(method[1]))
            # افتراضيات المعاملات للنداء الانعكاسي على مستقبل
            # مجهول النوع (جلب()[0].احسب() من غير معامل)
            defaults = mex.get("param_defaults", {})
            default_fns = []
            for idx, pname in enumerate(method[2]):
                dnode = defaults.get(pname)
                if dnode is None or (static_safe and not
                        self._static_safe_default(
                            dnode, method[2][:idx])):
                    default_fns.append("null")
                else:
                    binds = "".join(
                        f"Object {self._member_ident(prev)} = "
                        f"__a[{j}]; "
                        for j, prev in enumerate(method[2][:idx]))
                    default_fns.append(
                        "(SahlRT.SahlFn) (__a) -> { " + binds
                        + f"return {self.expr(dnode, root)}; }}")
            method_entries.append(
                f'SahlRT.map("الاسم", {java_string(method[1])}, '
                f'"java", {java_string(method_java_name)}, '
                f'"defaults", SahlRT.list('
                + ", ".join("(Object) null" if d == "null" else d
                            for d in default_fns) + '), '
                f'"params", SahlRT.list('
                + ", ".join(java_string(p) for p in method[2]) + '), '
                f'"paramTypes", SahlRT.map({types_map}), '
                f'"returnType", '
                f'{java_string(mex["return_type"]) if mex.get("return_type") else "null"}, '
                f'"abstract", {str(bool(mex.get("is_abstract"))).lower()}, '
                f'"static", {str(bool(mex.get("is_static"))).lower()}, '
                f'"async", {str(bool(mex.get("is_async"))).lower()}, '
                f'"generator", {str(body_is_generator(method[3])).lower()}, '
                f'"owner", {java_string(name)}, '
                f'"annotations", '
                f'{self._annotations_java(mex.get("annotations", []), root)})')
        constants = ", ".join(
            f'SahlRT.map("الاسم", {java_string(c[1])})'
            for c in info.get("constants", []))
        return (
            f'SahlRT.map("الاسم", {java_string(name)}, '
            f'"javaClass", {info["java"]}.class, '
            f'"kind", {java_string(info["kind"])}, '
            f'"parent", {java_string(info["parent"]) if info.get("parent") else "null"}, '
            f'"interfaces", SahlRT.list('
            + ", ".join(java_string(i) for i in info.get("interfaces", []))
            + '), '
            f'"sealed", {str(bool(info.get("is_sealed"))).lower()}, '
            f'"abstract", {str(bool(info.get("is_abstract"))).lower()}, '
            f'"typeParams", SahlRT.list('
            + ", ".join(java_string(t) for t in info.get("type_params", []))
            + '), '
            f'"fields", SahlRT.list({", ".join(field_entries)}), '
            f'"methods", SahlRT.list({", ".join(method_entries)}), '
            f'"nested", SahlRT.list('
            + ", ".join(java_string(n) for n in info.get("nested", []))
            + '), '
            f'"enumMembers", SahlRT.list('
            + ", ".join(java_string(m[0])
                        for m in info.get("enum_members", []))
            + '), '
            f'"constants", SahlRT.list({constants}), '
            f'"staticFields", SahlRT.list('
            + ", ".join(java_string(f[0])
                        for f in info.get("static_fields", []))
            + '), '
            f'"annotations", '
            f'{self._annotations_java(info.get("annotations", []), root)})')

    def _class_meta_registration_lines(self, stmt, pad, container):
        lines = []
        info = self.classes.get(stmt[1])
        if info is not None:
            lines.append(
                f"{pad}__sahlRegisterClassMeta("
                f"{self._class_meta_java(stmt[1], info)});")
        for member in stmt[2]:
            if member[0] == "class":
                lines += self._class_meta_registration_lines(
                    member, pad, container)
        return lines

    def _helpers_wave8_java(self):
        return WAVE8_HELPERS_JAVA


    def _ctor_validation_lines(self, info, field_names):
        """فرض @تحقق في المنشئ: الحرفي مضمّن، وغيره عبر البيانات الوصفية."""
        lines = []
        owners = [info] + self._ancestor_infos(info)
        for fname in field_names:
            annotations = []
            for owner in owners:
                if owner.get("field_annotations", {}).get(fname):
                    annotations = owner["field_annotations"][fname]
                    break
            if not annotations:
                continue
            literal = all(self._is_literal_node(x)
                          for _n, args, kwargs, _l in annotations
                          for x in list(args) + list(kwargs.values()))
            if literal:
                lines.append(
                    f"            SahlStd.validateValue("
                    f"this.{self._member_ident(fname)}, "
                    f"{java_string(fname)}, "
                    f"{self._annotations_java(annotations, 'SahlUI.currentRoot()')});")
            else:
                lines.append(
                    f"            __sahlValidateFieldValue(this, "
                    f"{java_string(fname)}, this.{self._member_ident(fname)});")
        return lines

    def _serialization_methods_java(self, info):
        defined = {m[1] for m in info["methods"]}
        lines = []
        if "الى_قاموس" not in defined:
            lines += [
                f"        public Object {self._member_ident('الى_قاموس')}() {{",
                "            return __sahlToDict(this);",
                "        }",
            ]
        if "الى_جيسون" not in defined:
            lines += [
                f"        public Object {self._member_ident('الى_جيسون')}() {{",
                "            return __sahlToJsonClass(this);",
                "        }",
                f"        public Object {self._member_ident('الى_جيسون')}(Object pretty) {{",
                "            return __sahlToJsonClass(this, pretty);",
                "        }",
            ]
        return lines

    def _register_classes(self, stmts):
        for stmt in stmts:
            if not isinstance(stmt, tuple) or not stmt or \
                    not isinstance(stmt[0], str):
                continue
            if stmt[0] == "class":
                _, name, body = stmt[:3]
                extras = stmt_extras(stmt)
                kind = extras.get("kind", "class")
                prefix = {"interface": "Iface_", "enum": "Enum_"}.get(kind, "Cls_")
                java_name = prefix + self._member_ident(name)
                if java_name in self.used_class_java:
                    java_name = self.fresh(java_name + "__cls")
                self.used_class_java.add(java_name)
                info = {
                    "fields": [(m[1], m[2], m[4] if len(m) > 4 else None)
                               for m in body if m[0] == "let"
                               and not stmt_extras(m).get("is_static")],
                    "static_fields": [
                        (m[1], m[2], m[4] if len(m) > 4 else None,
                         is_const_decl(m))
                        for m in body if m[0] == "let"
                        and stmt_extras(m).get("is_static")],
                    "methods": [m for m in body if m[0] == "fun"],
                    "java": java_name,
                    "kind": kind,
                    "parent": extras.get("parent"),
                    "parent_type_args": extras.get("parent_type_args", []),
                    "interfaces": extras.get("interfaces", []),
                    "type_params": extras.get("type_params", []),
                    "type_bounds": extras.get("type_bounds", {}),
                    "type_variance": extras.get("type_variance", {}),
                    "is_sealed": bool(extras.get("is_sealed")),
                    "permitted": extras.get("permitted", []),
                    "is_abstract": bool(extras.get("is_abstract")),
                    "enum_members": extras.get("enum_members", []),
                    "data_fields": extras.get("data_fields", []),
                    "constants": [m for m in body if m[0] == "let"
                                  and not stmt_extras(m).get("is_static")]
                    if kind == "interface" else [],
                    "const_fields": {m[1] for m in body
                                     if m[0] == "let" and is_const_decl(m)
                                     and not stmt_extras(m).get(
                                         "is_static")},
                    "static_consts": {m[1] for m in body
                                      if m[0] == "let" and is_const_decl(m)
                                      and stmt_extras(m).get("is_static")},
                    "field_annotations": {
                        m[1]: stmt_extras(m).get("annotations", [])
                        for m in body if m[0] == "let"},
                    "annotations": extras.get("annotations", []),
                    "nested": [m[1] for m in body if m[0] == "class"],
                    "line": stmt[3],
                }
                self.class_infos[id(stmt)] = info
                self.all_class_infos.append((name, info))
                self.classes.setdefault(name, info)
            elif stmt[0] == "type_alias":
                self.aliases[stmt[1]] = stmt[2]
            elif stmt[0] == "fun":
                if stmt_extras(stmt).get("receiver_type"):
                    if stmt not in self.extensions:
                        self.extensions.append(stmt)
                else:
                    self.functions.setdefault(stmt[1], stmt)
            if stmt[0] in ("let", "fun", "class") and \
                    stmt_extras(stmt).get("annotations"):
                self.annotations_registry.setdefault(stmt[1], []).extend(
                    stmt_extras(stmt)["annotations"])
            for part in stmt[1:]:
                if isinstance(part, list):
                    self._register_classes(part)

    def _static_field_decl(self, info, key):
        """(info المالك، حقل مشترك) أو None — الابن يحجب الأب."""
        for owner in [info] + self._ancestor_infos(info):
            for field in owner.get("static_fields", []):
                if field[0] == key:
                    return owner, field
        return None

    def _static_method_decl(self, info, key):
        for owner in [info] + self._ancestor_infos(info):
            for method in owner["methods"]:
                if method[1] == key and \
                        stmt_extras(method).get("is_static"):
                    return owner, method
        return None

    def _static_fields_java(self, info):
        lines = []
        previous_class = self.current_class
        self.current_class = info
        for fname, fvalue, ftype, is_const in info.get(
                "static_fields", []):
            val = self.expr(fvalue, "SahlUI.currentRoot()") \
                if fvalue is not None else "null"
            if ftype:
                val = self.check_expr(val, ftype)
            final = "final " if is_const else ""
            lines.append(
                f"        public static {final}Object "
                f"{self._member_ident(fname)} = {val}; // مشترك {fname}")
        self.current_class = previous_class
        return lines

    def _ancestor_infos(self, info):
        out, cur = [], info
        while cur.get("parent") and cur["parent"] in self.classes:
            cur = self.classes[cur["parent"]]
            out.append(cur)
        return out

    def _init_ident(self, info, mname="انشئ"):
        # انشئ طريقة افتراضية النداء من المنشئ كان بيروح لانشئ الابن
        # الفارغ بدل انشئ الأب (super(...) ماينفذش جسم الأب). اسم
        # فريد لكل صنف بيخلي النداء غير افتراضي فعلياً.
        return f"{self._member_ident(mname)}_{info['java']}"

    def _init_owner(self, hint, mname):
        info = self.classes.get(hint)
        while info is not None:
            if any(m[1] == mname for m in info["methods"]):
                return info
            info = self.classes.get(info.get("parent") or "")
        return None

    def _methods_java(self, info, extra_fields, default_prefix="public "):
        chunks = []
        previous_class = self.current_class
        self.current_class = info
        for method in info["methods"]:
            _, mname, mparams, mbody = method[:4]
            mex = stmt_extras(method)
            params_java = ", ".join(f"Object {self._member_ident(p)}" for p in mparams)
            if mbody is None or mex.get("is_abstract"):
                if info["kind"] == "interface":
                    chunks.append([f"        Object {self._member_ident(mname)}"
                                   f"({params_java}); // {mname}"])
                elif info["kind"] == "class":
                    chunks.append([f"        public abstract Object {self._member_ident(mname)}"
                                   f"({params_java}); // {mname}"])
                continue
            if mex.get("is_static"):
                if mbody is None:
                    raise SahlError(
                        f"الدالة المشتركة «{mname}» لازم يبقى ليها جسم",
                        method[4])
                prefix = ("static " if info["kind"] == "interface"
                          else "public static ")
            else:
                prefix = "default " if info["kind"] == "interface" \
                    else default_prefix
            body_override = None
            if mname in ("انشئ", "بناء") and info.get("parent"):
                body_override = [s for s in mbody if not (
                    s[0] == "expr" and s[1][0] == "call" and s[1][1][0] == "var"
                    and s[1][1][1] in ("الأب", "فوق", "super"))]
            self.class_field_sink = extra_fields
            name_override = None
            if mname in ("انشئ", "بناء") and info["kind"] in ("class", "data"):
                name_override = self._init_ident(info, mname)
            chunk = self._method_java(method, 2, extra_fields, prefix=prefix,
                                      body_override=body_override,
                                      name_override=name_override)
            self.class_field_sink = None
            chunks.append(chunk)
        self.current_class = previous_class
        return chunks

    def _class_java(self):
        chunks = []
        for name, info in self.all_class_infos:
            if info["kind"] == "interface":
                chunks.append(self._interface_java(name, info))
            elif info["kind"] == "enum":
                chunks.append(self._enum_java(name, info))
            elif info["kind"] == "data":
                chunks.append(self._data_java(name, info))
            else:
                chunks.append(self._plain_class_java(name, info))
        return "\n\n".join(chunks)

    def _interface_java(self, name, info):
        extends = ""
        parents = [self.classes[i]["java"] for i in info["interfaces"]
                   if i in self.classes]
        if parents:
            extends = " extends " + ", ".join(parents)
        lines = [f"    static interface {info['java']}{extends} {{ // واجهة {name}"]
        for const in info["constants"]:
            val = self.expr(const[2], "SahlUI.currentRoot()") \
                if const[2] is not None else "null"
            lines.append(f"        Object {self._member_ident(const[1])} = {val}; "
                         f"// {const[1]}")
        extra_fields = []
        for chunk in self._methods_java(info, extra_fields):
            lines += chunk
        lines.append("    }")
        return "\n".join(lines)

    def _enum_java(self, name, info):
        implements = ""
        ifaces = [self.classes[i]["java"] for i in info["interfaces"]
                  if i in self.classes]
        if ifaces:
            implements = " implements " + ", ".join(ifaces)
        lines = [f"    enum {info['java']}{implements} {{ // تعداد {name}"]
        members = []
        for ordinal, (mname, mvalue) in enumerate(info["enum_members"]):
            val = self.expr(mvalue, "SahlUI.currentRoot()") \
                if mvalue is not None else f"{ordinal}L"
            members.append(f"        {self._member_ident(mname)}("
                           f"{java_string(name + '.' + mname)}, "
                           f"{java_string(mname)}, {val})")
        lines.append(",\n".join(members) + ";")
        lines += [
            "        public final Object __sahlLabel;",
            "        public final Object __sahlName;",
            "        public final Object __sahlValue;",
            f"        {info['java']}(Object label, Object memberName, Object value) {{",
            "            this.__sahlLabel = label;",
            "            this.__sahlName = memberName;",
            "            this.__sahlValue = value;",
            "        }",
            "        public String toString() { return String.valueOf(__sahlLabel); }",
            f"        public static Object {self._member_ident('كل_القيم')}() {{",
            f"            java.util.List<Object> out = new java.util.ArrayList<>();",
            f"            for ({info['java']} v : values()) out.add(v);",
            "            return out;",
            "        }",
            f"        public static Object {self._member_ident('من_اسم')}(Object memberName) {{",
            f"            for ({info['java']} v : values())",
            "                if (SahlRT.eq(v.__sahlName, memberName)) return v;",
            "            throw new RuntimeException(\"عضو تعداد مش موجود: \" + memberName);",
            "        }",
        ]
        lines += self._static_fields_java(info)
        extra_fields = []
        for chunk in self._methods_java(info, extra_fields):
            lines += chunk
        lines.append("    }")
        return "\n".join(lines)

    def _super_call_java(self, info, own_init, forward_params):
        parent = self.classes.get(info["parent"]) if info.get("parent") else None
        if parent is None:
            return None
        if parent["kind"] == "data":
            parent_arity = len(self._all_fields(parent))
        else:
            parent_init = self._init_method(parent)
            parent_arity = len(parent_init[2]) if parent_init else 0
        if own_init is not None:
            for stmt in own_init[3] or []:
                if stmt[0] == "expr" and stmt[1][0] == "call" and \
                        stmt[1][1][0] == "var" and \
                        stmt[1][1][1] in ("الأب", "فوق", "super"):
                    call = stmt[1]
                    kwargs = call[5] if len(call) > 5 and \
                        isinstance(call[5], dict) else {}
                    if parent["kind"] == "data":
                        pfields = self._all_fields(parent)
                        params = [f[0] for f in pfields]
                        defaults = {f[0]: f[1] for f in pfields
                                    if f[1] is not None}
                    else:
                        parent_init = self._init_method(parent)
                        params = parent_init[2] if parent_init else []
                        defaults = stmt_extras(parent_init).get(
                            "param_defaults", {}) if parent_init else {}
                    _pex = stmt_extras(parent_init) \
                        if parent["kind"] != "data" \
                        and parent_init is not None else {}
                    nodes = self._bind_call_nodes(
                        "الأب", params, defaults, call[2], kwargs, call[3],
                        variadic=_pex.get("variadic"),
                        kwargs_param=_pex.get("kwargs_param"),
                        keyword_only=_pex.get("keyword_only", ()))
                    args = ", ".join(self.expr(a, "SahlUI.currentRoot()")
                                     for a in nodes)
                    return f"            super({args});"
            # مفيش نداء أب صريح: املأ افتراضيات الأب أو null
            if parent["kind"] != "data":
                parent_init = self._init_method(parent)
                if parent_init is not None:
                    defaults = stmt_extras(parent_init).get(
                        "param_defaults", {})
                    if all(p in defaults for p in parent_init[2]):
                        nodes = self._bind_call_nodes(
                            "الأب", parent_init[2], defaults, [], {},
                            own_init[4])
                        args = ", ".join(
                            self.expr(a, "SahlUI.currentRoot()") for a in nodes)
                        return f"            super({args});"
            return "            super(" + ", ".join(["null"] * parent_arity) + ");"
        if forward_params is not None:
            args = ", ".join(self._member_ident(p) for p in forward_params)
            return f"            super({args});"
        return "            super(" + ", ".join(["null"] * parent_arity) + ");"

    def _plain_class_java(self, name, info):
        java = info["java"]
        ancestors = self._ancestor_infos(info)
        ancestor_field_names = {f[0] for anc in ancestors for f in anc["fields"]}
        extra_fields = []
        method_chunks = self._methods_java(info, extra_fields)
        own_init = next((m for m in info["methods"]
                         if m[1] in ("انشئ", "بناء")), None)
        inherited_init = self._init_method(info) if own_init is None else None
        ctor_params = (own_init or inherited_init)[2] \
            if (own_init or inherited_init) else []
        decl = "abstract static class" if info["is_abstract"] \
            or info.get("is_sealed") else "static class"
        extends = ""
        if info.get("parent") and info["parent"] in self.classes:
            extends = f" extends {self.classes[info['parent']]['java']}"
        implements = ""
        ifaces = [self.classes[i]["java"] for i in info["interfaces"]
                  if i in self.classes]
        if ifaces:
            implements = " implements " + ", ".join(ifaces)
        lines = [f"    {decl} {java}{extends}{implements} {{ // صنف {name}"]
        lines += self._static_fields_java(info)
        for fname, _default, _ftype in info["fields"]:
            if fname not in ancestor_field_names:
                final = "final " if fname in info.get(
                    "const_fields", ()) else ""
                lines.append(
                    f"        {final}Object {self._member_ident(fname)}; // {fname}")
        if info["type_params"] and not any(a["type_params"] for a in ancestors):
            lines.append("        public Object __sahlTypeArgs;")
        field_names = {f[0] for f in self._all_fields(info)}
        for fname in extra_fields:
            if fname not in field_names:
                lines.append(f"        Object {self._member_ident(fname)}; // {fname} (ملتقط)")
        params_java = ", ".join(f"Object {self._member_ident(p)}" for p in ctor_params)
        lines.append(f"        {java}({params_java}) {{")
        super_call = self._super_call_java(
            info, own_init, ctor_params if own_init is None else None)
        if super_call:
            lines.append(super_call)
        previous_class = self.current_class
        self.current_class = info
        for fname, fvalue, _ftype in info["fields"]:
            val = self.expr(fvalue, "SahlUI.currentRoot()") \
                if fvalue is not None else "null"
            lines.append(f"            this.{self._member_ident(fname)} = {val};")
        self.current_class = previous_class
        if own_init:
            args = ", ".join(self._member_ident(p) for p in ctor_params)
            lines.append(f"            this.{self._init_ident(info, own_init[1])}({args});")
        lines += self._ctor_validation_lines(
            info, [f[0] for f in self._all_fields(info)])
        lines.append("        }")
        lines += self._serialization_methods_java(info)
        for chunk in method_chunks:
            lines += chunk
        lines.append("    }")
        return "\n".join(lines)

    def _data_java(self, name, info):
        java = info["java"]
        ancestors = self._ancestor_infos(info)
        ancestor_field_names = {f[0] for anc in ancestors for f in anc["fields"]}
        extra_fields = []
        method_chunks = self._methods_java(info, extra_fields)
        fields = self._all_fields(info)
        extends = ""
        if info.get("parent") and info["parent"] in self.classes:
            extends = f" extends {self.classes[info['parent']]['java']}"
        implements = ""
        ifaces = [self.classes[i]["java"] for i in info["interfaces"]
                  if i in self.classes]
        if ifaces:
            implements = " implements " + ", ".join(ifaces)
        lines = [f"    static class {java}{extends}{implements} "
                 f"{{ // صنف_بيانات {name}"]
        lines += self._static_fields_java(info)
        for fname, _default, _ftype in info["fields"]:
            if fname not in ancestor_field_names:
                lines.append(f"        Object {self._member_ident(fname)}; // {fname}")
        if info["type_params"] and not any(a["type_params"] for a in ancestors):
            lines.append("        public Object __sahlTypeArgs;")
        field_names = {f[0] for f in fields}
        for fname in extra_fields:
            if fname not in field_names:
                lines.append(f"        Object {self._member_ident(fname)}; // {fname} (ملتقط)")
        required = len([f for f in fields if f[1] is None])
        # منشئات بأعداد مختلفة عشان القيم الافتراضية
        for arity in range(required, len(fields)):
            params = ", ".join(f"Object {self._member_ident(f[0])}"
                               for f in fields[:arity])
            delegate = [self._member_ident(f[0]) for f in fields[:arity]]
            for fname, fdefault, _ftype in fields[arity:]:
                delegate.append(self.expr(fdefault, "SahlUI.currentRoot()")
                                if fdefault is not None else "null")
            lines.append(f"        {java}({params}) {{ "
                         f"this({', '.join(delegate)}); }}")
        params_java = ", ".join(f"Object {self._member_ident(f[0])}" for f in fields)
        lines.append(f"        {java}({params_java}) {{")
        super_call = self._super_call_java(info, None, None)
        if super_call:
            # أب البيانات بياخد حقوله الأولى من معاملاتنا
            parent = self.classes.get(info["parent"]) if info.get("parent") else None
            if parent is not None and parent["kind"] == "data":
                parent_fields = self._all_fields(parent)
                args = ", ".join(self._member_ident(f[0]) for f in parent_fields)
                super_call = f"            super({args});"
            lines.append(super_call)
        own_names = {f[0] for f in info["fields"]}
        for fname, _fdefault, ftype in fields:
            if fname in own_names and fname not in ancestor_field_names:
                val = self.check_expr(self._member_ident(fname), ftype,
                                      {p: None for p in info["type_params"]})
                lines.append(f"            this.{self._member_ident(fname)} = {val};")
        lines += self._ctor_validation_lines(
            info, [f[0] for f in info["fields"]
                   if f[0] not in ancestor_field_names])
        lines.append("        }")
        # مساواة/بصمة/نص/نسخ
        eq_parts = " && ".join(
            f"SahlRT.eq(this.{self._member_ident(f[0])}, other.{self._member_ident(f[0])})"
            for f in fields) or "true"
        lines += [
            "        public boolean equals(Object o) {",
            f"            if (!(o instanceof {java})) return false;",
            f"            {java} other = ({java}) o;",
            f"            return {eq_parts};",
            "        }",
            "        public int hashCode() {",
            "            int h = 17;",
        ]
        for fname, _d, _t in fields:
            lines.append(f"            h = 31 * h + java.util.Objects."
                         f"hashCode(this.{self._member_ident(fname)});")
        lines.append("            return h;")
        lines.append("        }")
        text_parts = " + ".join(
            [java_string(name + "(")] +
            [part for i, (fname, _d, _t) in enumerate(fields)
             for part in ([java_string("، ")] if i else []) +
             [java_string(fname + ": "),
              f"SahlRT.text(this.{self._member_ident(fname)})"]] +
            [java_string(")")])
        lines.append(f"        public String toString() {{ return {text_parts}; }}")
        all_args = ", ".join(f"this.{self._member_ident(f[0])}" for f in fields)
        lines += [
            f"        public Object {self._member_ident('انسخ')}() {{",
            f"            return new {java}({all_args});",
            "        }",
            f"        public Object {self._member_ident('انسخ')}(Object overrides) {{",
        ]
        field_list = "، ".join(f[0] for f in fields)
        lines += [
            "            if (overrides instanceof java.util.Map) {",
            "                for (Object __k : ((java.util.Map<?, ?>) overrides).keySet()) {",
            "                    boolean __known = false;",
        ]
        for fname, _d, _t in fields:
            lines.append(
                f"                    if ({java_string(fname)}.equals(__k)) __known = true;")
        lines += [
            "                    if (!__known) throw new RuntimeException(",
            f"                            \"مفيش حقل «\" + __k + \"» في «{name}» — الحقول: {field_list}\");",
            "                }",
            "            }",
        ]
        for fname, _d, _t in fields:
            lines.append(
                f"            Object {self._member_ident(fname)}_v = "
                f"(overrides instanceof java.util.Map && "
                f"((java.util.Map<?, ?>) overrides).containsKey({java_string(fname)})) "
                f"? ((java.util.Map<?, ?>) overrides).get({java_string(fname)}) "
                f": this.{self._member_ident(fname)};")
        copy_args = ", ".join(f"{self._member_ident(f[0])}_v" for f in fields)
        lines.append(f"            return new {java}({copy_args});")
        lines.append("        }")
        lines += self._serialization_methods_java(info)
        for chunk in method_chunks:
            lines += chunk
        lines.append("    }")
        return "\n".join(lines)

    def _setup_theme_arg(self, ast):
        """سمة الكود (مستوى أعلى أو جوه تطبيق) تتغلب على سمة sahl.json."""
        candidates = list(ast)
        for stmt in ast:
            if stmt[0] == "app":
                candidates += stmt[2]
        for stmt in candidates:
            if stmt[0] == "theme":
                return self._theme_arg(stmt[1], "root")
        if isinstance(self.theme, dict):
            keys = {"accent": 0, "لون_اساسي": 0, "background": 1, "خلفية": 1,
                    "surface": 2, "سطح": 2, "text": 3, "نص": 3}
            args = ["null"] * 4
            for key, value in self.theme.items():
                if key in keys:
                    args[keys[key]] = java_string(str(value))
            return "SahlUI.themeColors(" + ", ".join(args) + ")"
        if self.theme:
            return java_string(str(self.theme))
        return "null"

    def _helpers_java(self):
        """مساعدات أنواع/async تتولد جوه MainActivity (من غير لمس runtime)."""
        # صنف مستخدم بنفس اسم نوع مدمج (مهمة/قناة/تدفق...) كان بيولد
        # case مكررة في switch وjavac بيرفضها؛ الحل: نشيل اسم المدمج
        # من القالب وحالة الصنف تقبل الاتنين (اتحاد المعنيين)
        # كل تسميات case المدمجة في switch تحت (موجة 17: «عنصر» اسم
        # صنف في قالب app نفسه كان بيولد case مكررة وjavac يرفض)
        builtin_type_java = {
            "اي": "true", "أي": "true", "عنصر": "true", "any": "true",
            "مهمة": "(value instanceof __SahlTask || value instanceof "
                    "java.util.concurrent.CompletableFuture)",
            "task": "(value instanceof __SahlTask || value instanceof "
                    "java.util.concurrent.CompletableFuture)",
            "مستقبل": "(value instanceof __SahlTask || value instanceof "
                      "java.util.concurrent.CompletableFuture)",
            "future": "(value instanceof __SahlTask || value instanceof "
                      "java.util.concurrent.CompletableFuture)",
            "قناة": "value instanceof __SahlChannel",
            "channel": "value instanceof __SahlChannel",
            "تدفق": "value instanceof __SahlFlow",
            "flow": "value instanceof __SahlFlow",
            "مولد": "value instanceof SahlRT.Generator",
            "generator": "value instanceof SahlRT.Generator",
            "مولد_غير_متزامن":
                "value instanceof SahlRT.AsyncGenerator",
            "async_generator":
                "value instanceof SahlRT.AsyncGenerator",
            "رقم": "(value instanceof Number && "
                   "!(value instanceof Boolean))",
            "number": "(value instanceof Number && "
                      "!(value instanceof Boolean))",
            "نص": "value instanceof String",
            "string": "value instanceof String",
            "منطقي": "value instanceof Boolean",
            "bool": "value instanceof Boolean",
            "قائمة": "value instanceof java.util.List",
            "list": "value instanceof java.util.List",
            "قاموس": "value instanceof java.util.Map",
            "dict": "value instanceof java.util.Map",
            "طقم": "value instanceof java.util.Set",
            "set": "value instanceof java.util.Set",
            "نتيجة": "SahlStd.isResultValue(value)",
            "result": "SahlStd.isResultValue(value)",
        }
        cases, shadowed = [], []
        for name, info in self.classes.items():
            extra = ""
            if name in builtin_type_java:
                shadowed.append(name)
                extra = f' || {builtin_type_java[name]}'
            cases.append(f'            case {java_string(name)}: '
                         f'return value instanceof {info["java"]}{extra};')
        cases_java = "\n".join(cases)
        helpers = '''    // ---------- مساعدات سهل 0.7: أنواع/عام/غير متزامن ----------
    private static String __sahlTypeBase(String hint) {
        String h = hint.trim();
        if (h.endsWith("؟") || h.endsWith("?")) h = h.substring(0, h.length() - 1);
        int lt = h.indexOf('<');
        return (lt >= 0 ? h.substring(0, lt) : h).trim();
    }

    private static String __sahlTypeArg(String hint, int index) {
        int lt = hint.indexOf('<');
        int gt = hint.lastIndexOf('>');
        if (lt < 0 || gt <= lt) return null;
        String inner = hint.substring(lt + 1, gt);
        int depth = 0, start = 0, current = 0;
        for (int i = 0; i < inner.length(); i++) {
            char c = inner.charAt(i);
            if (c == '<') depth++;
            else if (c == '>') depth--;
            else if ((c == '،' || c == ',') && depth == 0) {
                if (current == index) return inner.substring(start, i).trim();
                current++;
                start = i + 1;
            }
        }
        return current == index ? inner.substring(start).trim() : null;
    }

    private static boolean __sahlIsType(Object value, String hint) {
        if (hint == null) return true;
        String h = hint.trim();
        // اتحاد رقم|نص؟: أي جزء يناسب يكفي (العمق عشان قائمة<رقم|نص>)
        {
            int depth = 0;
            java.util.List<String> parts = new java.util.ArrayList<>();
            StringBuilder cur = new StringBuilder();
            for (int i = 0; i < h.length(); i++) {
                char ch = h.charAt(i);
                if (ch == '<') depth++;
                else if (ch == '>') depth--;
                if (ch == '|' && depth == 0) {
                    parts.add(cur.toString().trim());
                    cur.setLength(0);
                } else {
                    cur.append(ch);
                }
            }
            if (!parts.isEmpty()) {
                parts.add(cur.toString().trim());
                boolean nullable = false;
                for (String part : parts) {
                    if (part.endsWith("؟") || part.endsWith("?")) {
                        nullable = true;
                    }
                }
                if (value == null) return nullable;
                for (String part : parts) {
                    String clean = part.replaceAll("[؟?]$", "");
                    if (__sahlIsType(value, clean)) return true;
                }
                return false;
            }
        }
        boolean nullable = h.endsWith("؟") || h.endsWith("?");
        String base = __sahlTypeBase(h);
        if (value == null) {
            return nullable || base.equals("اي") || base.equals("أي")
                    || base.equals("عنصر") || base.equals("any")
                    || base.equals("فاضي");
        }
        switch (base) {
            case "اي": case "أي": case "عنصر": case "any": return true;
            case "رقم": case "number":
                return value instanceof Number && !(value instanceof Boolean);
            case "نص": case "string": return value instanceof String;
            case "منطقي": case "bool": return value instanceof Boolean;
            case "قائمة": case "list": {
                if (!(value instanceof java.util.List)) return false;
                String arg = __sahlTypeArg(h, 0);
                if (arg == null) return true;
                for (Object item : (java.util.List<?>) value) {
                    if (!__sahlIsType(item, arg)) return false;
                }
                return true;
            }
            case "طقم": case "set": {
                if (!(value instanceof java.util.Set)) return false;
                String arg = __sahlTypeArg(h, 0);
                if (arg == null) return true;
                for (Object item : (java.util.Set<?>) value) {
                    if (!__sahlIsType(item, arg)) return false;
                }
                return true;
            }
            case "قاموس": case "dict": {
                if (!(value instanceof java.util.Map)) return false;
                String arg = __sahlTypeArg(h, 1);
                if (arg == null) return true;
                for (Object item : ((java.util.Map<?, ?>) value).values()) {
                    if (!__sahlIsType(item, arg)) return false;
                }
                return true;
            }
            case "مهمة": case "task": case "مستقبل": case "future":
                return value instanceof __SahlTask
                        || value instanceof java.util.concurrent.CompletableFuture;
            case "نتيجة": case "result": {
                if (!SahlStd.isResultValue(value)) return false;
                String arg = __sahlTypeArg(h, 0);
                if (arg == null) return true;
                java.util.Map<?, ?> r = (java.util.Map<?, ?>) value;
                return !Boolean.TRUE.equals(r.get("ناجح"))
                        || __sahlIsType(r.get("القيمة"), arg);
            }
            case "قناة": case "channel": return value instanceof __SahlChannel;
            case "تدفق": case "flow": return value instanceof __SahlFlow;
            case "مولد": case "generator":
                return value instanceof SahlRT.Generator;
            case "مولد_غير_متزامن": case "async_generator":
                return value instanceof SahlRT.AsyncGenerator;
__CASES__
            default: return true; // معامل نوع ممحو (erasure)
        }
    }

    private static Object __sahlCheckType(Object value, String hint) {
        if (!__sahlIsType(value, hint)) {
            throw new RuntimeException("النوع غلط: كنت مستني «" + hint
                    + "» بس جالي «" + SahlRT.typeOf(value) + "»");
        }
        return value;
    }

    private static Object __sahlBindType(Object instance, String... typeArgs) {
        try {
            java.lang.reflect.Field field =
                    instance.getClass().getField("__sahlTypeArgs");
            java.util.List<Object> bound = new java.util.ArrayList<>();
            for (String arg : typeArgs) bound.add(arg);
            field.set(instance, bound);
        } catch (Exception ignored) { }
        return instance;
    }

    private static Object __sahlCheckBound(Object value, Object typeArgs,
                                           Object index, String fallback) {
        if (typeArgs instanceof java.util.List) {
            int i = (int) SahlRT.num(index);
            java.util.List<?> bound = (java.util.List<?>) typeArgs;
            if (i < bound.size() && bound.get(i) != null) {
                return __sahlCheckType(value, String.valueOf(bound.get(i)));
            }
        }
        if (fallback != null && !fallback.equals("اي")) {
            return __sahlCheckType(value, fallback);
        }
        return value;
    }

    // طريقة صنف كقيمة (متغير د = س.احسب): المفسر بيرجع طريقة
    // مربوطة بالنسخة. هنا انعكاس على الطريقة المموهة ولفها في
    // SahlFn؛ المعاملات الناقصة بتتملى فاضي (الافتراضيات الحقيقية
    // بيحسمها codegen لما نوع المستقبل معروف).
    // ملء معاملات ناقصة بافتراضيات الطريقة من البيانات الوصفية
    // (نداء انعكاسي على مستقبل مجهول النوع)
    private static Object[] __sahlFillDefaults(Object target,
                                               String methodJava,
                                               Object[] args,
                                               int arity) {
        Object[] call = new Object[arity];
        for (int i = 0; i < arity; i++) {
            call[i] = i < args.length ? args[i] : null;
        }
        if (args.length >= arity) return call;
        try {
            java.util.Map<String, Object> meta = __sahlMetaOf(target);
            for (java.util.Map<String, Object> owner
                    : __sahlMetaChain(meta)) {
                for (Object mObj : __sahlMetaList(owner, "methods")) {
                    @SuppressWarnings("unchecked")
                    java.util.Map<String, Object> method =
                            (java.util.Map<String, Object>) mObj;
                    if (!methodJava.equals(method.get("java"))) continue;
                    java.util.List<Object> defaults =
                            __sahlMetaList(method, "defaults");
                    for (int i = args.length; i < arity
                            && i < defaults.size(); i++) {
                        Object fn = defaults.get(i);
                        if (fn instanceof SahlRT.SahlFn) {
                            call[i] = SahlRT.callFn(fn, call);
                        }
                    }
                    return call;
                }
            }
        } catch (Exception ignored) { }
        return call;
    }

    private static Object __sahlBoundMethodOrNull(Object target,
                                                  String field) {
        if (target == null || target instanceof java.util.Map
                || target instanceof java.util.List
                || target instanceof String) return null;
        for (Class<?> cls = target.getClass(); cls != null;
                cls = cls.getSuperclass()) {
            for (java.lang.reflect.Method m : cls.getDeclaredMethods()) {
                if (m.isSynthetic()) continue;
                if (!m.getName().equals(field)
                        && !m.getName().startsWith(field + "_Cls_"))
                    continue;
                m.setAccessible(true);
                final java.lang.reflect.Method method = m;
                final Object receiver = target;
                return (SahlRT.SahlFn) (__boundArgs) -> {
                    Object[] call = __sahlFillDefaults(
                            receiver, method.getName(), __boundArgs,
                            method.getParameterCount());
                    try {
                        return method.invoke(receiver, call);
                    } catch (java.lang.reflect.InvocationTargetException e) {
                        Throwable cause = e.getCause() != null
                                ? e.getCause() : e;
                        if (cause instanceof RuntimeException)
                            throw (RuntimeException) cause;
                        throw new RuntimeException(
                                String.valueOf(cause.getMessage()));
                    } catch (Exception e) {
                        throw new RuntimeException(
                                "مش قادر أنادي الدالة: " + e.getMessage());
                    }
                };
            }
        }
        return null;
    }

    private static Object __sahlGetMember(Object target, String field, String name) {
        if (target instanceof SahlRT.AsyncGenerator) {
            SahlRT.AsyncGenerator gen =
                    (SahlRT.AsyncGenerator) target;
            switch (name) {
                case "منتهي": case "منتهية": case "خلص":
                case "done": case "finished": case "بدأ":
                case "بدا": case "started": case "نتيجة":
                case "result": case "اسم": case "name":
                case "حالة": case "state":
                    return SahlRT.asyncGeneratorProperty(gen, name);
                default:
                    return (SahlRT.SahlFn) (__genArgs) ->
                            __sahlAsyncGenMethod(gen, name, __genArgs);
            }
        }
        if (target instanceof SahlRT.Generator) {
            SahlRT.Generator gen = (SahlRT.Generator) target;
            switch (name) {
                case "منتهي": case "منتهية": case "خلص":
                case "done": case "finished": case "بدأ":
                case "بدا": case "started": case "نتيجة":
                case "result": case "اسم": case "name":
                case "حالة": case "state":
                    return SahlRT.generatorProperty(gen, name);
                default:
                    return (SahlRT.SahlFn) (__genArgs) ->
                            __sahlGenMethod(gen, name, __genArgs);
            }
        }
        // مفتاح قاموس بيكسب «طول» زي المفسر: {"طول": 5}.طول == 5
        if (target instanceof java.util.Map
                && ((java.util.Map<?, ?>) target).containsKey(name)) {
            return ((java.util.Map<?, ?>) target).get(name);
        }
        if (name.equals("طول") || name.equals("length")) {
            if (target instanceof java.util.List
                    || target instanceof java.util.Map
                    || target instanceof java.util.Set
                    || target instanceof String) {
                return SahlRT.len(target);
            }
        }
        if (target instanceof java.util.Set) {
            return __sahlSetMemberValue(target, field, name);
        }
        if (target instanceof java.util.Map || target instanceof java.util.List
                || target instanceof String) {
            return SahlRT.get(target, name);
        }
        if (target == null) {
            throw new RuntimeException("مش قادر أوصل لـ «" + name + "» على قيمة فاضية");
        }
        // انعكاس على الحقل المموه، مع صعود سلسلة الوراثة (الحقل
        // الموروث معرّف في الصنف الأب) وsetAccessible زي __sahlSafeSet
        String wanted = field;
        if (name.equals("الاسم") || name.equals("name")) {
            wanted = "__sahlName";
        } else if (name.equals("القيمة") || name.equals("value")) {
            wanted = "__sahlValue";
        }
        for (Class<?> cls = target.getClass(); cls != null;
                cls = cls.getSuperclass()) {
            try {
                java.lang.reflect.Field f = cls.getDeclaredField(wanted);
                f.setAccessible(true);
                return f.get(target);
            } catch (Exception ignored) { }
            if (!wanted.equals(field)) {
                try {
                    java.lang.reflect.Field f = cls.getDeclaredField(field);
                    f.setAccessible(true);
                    return f.get(target);
                } catch (Exception ignored) { }
            }
        }
        if ((name.equals("الترتيب") || name.equals("ordinal"))
                && target instanceof Enum) {
            return (long) ((Enum<?>) target).ordinal();
        }
        if (SahlRT.dynHas(target, name)) return SahlRT.dynGet(target, name);
        Object bound = __sahlBoundMethodOrNull(target, field);
        if (bound != null) return bound;
        throw new RuntimeException("مفيش عضو «" + name + "» هنا");
    }

    private static Object __sahlSetMember(Object target, String field,
                                          String name, Object value) {
        if (target instanceof java.util.Map) {
            @SuppressWarnings("unchecked")
            java.util.Map<Object, Object> map =
                    (java.util.Map<Object, Object>) target;
            map.put(name, value);
            return value;
        }
        if (target instanceof java.util.List || target instanceof String) {
            SahlRT.set(target, name, value);
            return value;
        }
        if (target == null) {
            throw new RuntimeException("مش قادر أعين «" + name + "» على قيمة فاضية");
        }
        value = __sahlValidateFieldValue(target, name, value);
        for (Class<?> cls = target.getClass(); cls != null;
                cls = cls.getSuperclass()) {
            try {
                java.lang.reflect.Field f = cls.getDeclaredField(field);
                f.setAccessible(true);
                f.set(target, value);
                return value;
            } catch (Exception ignored) { }
        }
        // حقل مش معلن: سمة ديناميكية زي المفسر (ع.جديد = 5)
        return SahlRT.dynPut(target, name, value);
    }

    // ++/-- على عنصر/حقل: قراءة وتعديل وتعيين مرة واحدة
    private static Object __sahlIncDec(Object target, Object key,
                                       String name, Object delta,
                                       boolean prefix, boolean safe) {
        if (target == null) {
            if (safe) return null;
            throw new RuntimeException("مش قادر أوصل لعنصر على قيمة فاضية");
        }
        Object current = name != null
                ? __sahlGetMember(target, String.valueOf(key), name)
                : SahlRT.get(target, key);
        Object updated = SahlRT.inc(current, delta);
        if (name != null) {
            __sahlSetMember(target, String.valueOf(key), name, updated);
        } else {
            SahlRT.set(target, key, updated);
        }
        return prefix ? updated : current;
    }

    // تجميع زيادة نداء انتشار لمعامل ...باقي في طريقة معروفة
    private static Object[] __sahlPackVariadic(Object[] args, int fixed) {
        Object[] out = new Object[fixed + 1];
        for (int i = 0; i < fixed; i++) {
            out[i] = i < args.length ? args[i] : null;
        }
        java.util.List<Object> rest = new java.util.ArrayList<>();
        for (int i = fixed; i < args.length; i++) rest.add(args[i]);
        out[fixed] = rest;
        return out;
    }

    private static Object __sahlCallMethod(Object target, String method,
                                           Object... args) {
        if (target == null) {
            throw new RuntimeException("مش قادر أنادي دالة على قيمة فاضية");
        }
        Class<?>[] types = new Class<?>[args.length];
        java.util.Arrays.fill(types, Object.class);
        try {
            java.lang.reflect.Method m;
            try {
                m = target.getClass().getMethod(method, types);
                return m.invoke(target, args);
            } catch (NoSuchMethodException missing) {
                // انشئ باسم فريد لكل صنف، أو معاملات ناقصة
                // بافتراضيات: دور بالاسم/البادئة بأي عدد معاملات
                // يكفي، واملأ الناقص من البيانات الوصفية
                m = null;
                for (Class<?> cls = target.getClass(); cls != null;
                        cls = cls.getSuperclass()) {
                    for (java.lang.reflect.Method cand
                            : cls.getDeclaredMethods()) {
                        if ((cand.getName().equals(method)
                                || cand.getName().startsWith(
                                        method + "_Cls_"))
                                && cand.getParameterCount()
                                        >= args.length
                                && (m == null
                                    || cand.getParameterCount()
                                            < m.getParameterCount())) {
                            cand.setAccessible(true);
                            m = cand;
                        }
                    }
                    if (m != null) break;
                }
                if (m == null) throw missing;
                return m.invoke(target, __sahlFillDefaults(
                        target, m.getName(), args,
                        m.getParameterCount()));
            }
        } catch (java.lang.reflect.InvocationTargetException e) {
            Throwable cause = e.getCause() != null ? e.getCause() : e;
            if (cause instanceof RuntimeException) throw (RuntimeException) cause;
            throw new RuntimeException(String.valueOf(cause.getMessage()));
        } catch (Exception e) {
            throw new RuntimeException("مش قادر أنادي الدالة: " + e.getMessage());
        }
    }

    private static Object __sahlAwait(Object value) {
        if (value instanceof SahlRT.AsyncGenerator) {
            throw new RuntimeException(
                "«انتظر» مايستناش مولد غير متزامن نفسه — استنى "
                + "خطوته: انتظر م.التالي() أو انتظر م.الى_قائمة()");
        }
        if (value instanceof SahlRT.Generator) {
            throw new RuntimeException(
                "«انتظر» مايستناش مولد متزامن نفسه — اسحبه "
                + "بـ م.التالي() أو حوله بـ قائمة(م)، أو عرفه "
                + "غير_متزامن دالة لو عايز خطوات قابلة للانتظار");
        }
        if (value instanceof __SahlTask) {
            return ((__SahlTask) value).awaitValue();
        }
        if (value instanceof java.util.concurrent.CompletableFuture) {
            java.util.concurrent.CompletableFuture<?> future =
                    (java.util.concurrent.CompletableFuture<?>) value;
            // إغلاق مولد وهو منتظر: الغي المنتظر واقفل (اخيرا)؛
            // وإلغاء المنتظر نفسه بيلغي المستقبل (خطوة مولد
            // بتتقفل) زي مهمة المفسر — جوه اخيرا الانتظار بيكمل
            while (!future.isDone()) {
                SahlRT.Generator gen = SahlRT.currentGenerator();
                if (gen != null && gen.closeRequested()
                        && !__sahlInFinally()) {
                    future.cancel(true);
                    throw new SahlRT.GeneratorClose();
                }
                __SahlTask waiter = __sahlCurrentTask.get();
                if (waiter != null && waiter.cancelled
                        && !__sahlInFinally()) {
                    future.cancel(true);
                    throw new __SahlCancelled();
                }
                try { Thread.sleep(2); }
                catch (InterruptedException e) {
                    // المقاطعة من إلغاء المنتظر: الغي المستقبل
                    // نفسه قبل ما نرمي (خطوة مولد تتقفل واخيرا
                    // تشتغل) — checkpoint لوحده كان بيهرب بيه
                    __SahlTask interrupted = __sahlCurrentTask.get();
                    if (interrupted != null && interrupted.cancelled
                            && !__sahlInFinally()) {
                        future.cancel(true);
                        throw new __SahlCancelled();
                    }
                    __sahlCheckpoint();
                }
            }
            try {
                return future.join();
            } catch (java.util.concurrent.CompletionException e) {
                Throwable cause = e.getCause() != null ? e.getCause() : e;
                if (cause instanceof RuntimeException) throw (RuntimeException) cause;
                throw new RuntimeException(String.valueOf(cause.getMessage()));
            } catch (java.util.concurrent.CancellationException e) {
                throw new RuntimeException("المهمة اتلغت قبل ما تخلص");
            }
        }
        return value;
    }
'''.replace("__CASES__", cases_java)
        for name in shadowed:
            helpers = helpers.replace(f'case "{name}": ', "", 1)
        return helpers

    def _extension_dispatchers_java(self):
        """موزعات دوال الامتداد: اختيار حسب نوع المستقبل وقت التشغيل."""
        by_name = {}
        for ext in self.extensions:
            by_name.setdefault(ext[1], []).append(ext)
        chunks = []
        for name, exts in by_name.items():
            lines = [f"    private Object {self._extension_dispatcher_name(name)}"
                     f"(Object __recv, Object... __args) {{ // امتداد {name}"]
            for ext in exts:
                receiver = self.resolve_hint(
                    stmt_extras(ext).get("receiver_type", "اي"))
                call_args = ", ".join(
                    ["__recv"] + [f"__args[{i}]" for i in range(len(ext[2]))])
                lines.append(
                    f"        if (__sahlIsType(__recv, {java_string(receiver)})) "
                    f"return {self._extension_java_name(ext)}({call_args});")
            lines.append(
                f'        throw new RuntimeException("مفيش امتداد «{name}» '
                f'للنوع ده: " + SahlRT.typeOf(__recv));')
            lines.append("    }")
            chunks.append("\n".join(lines))
        return "\n\n".join(chunks)

    def _helpers_v10_java(self):
        """مساعدات 1.0: مدى/احتواء/آمن/مجموعات/تعليقات/حدود أنواع."""
        # خريطة أسلاف الأصناف لفحص حدود معاملات النوع بالاسم
        subtype_cases = []
        for name, info in self.classes.items():
            ancestors = [a_name for a_name, a_info in self.classes.items()
                         if a_info in self._ancestor_infos(info)]
            interfaces = []
            stack = list(info.get("interfaces", []))
            for anc in self._ancestor_infos(info):
                stack += anc.get("interfaces", [])
            while stack:
                iname = stack.pop()
                if iname in interfaces or iname not in self.classes:
                    continue
                interfaces.append(iname)
                stack += self.classes[iname].get("interfaces", [])
            supers = ancestors + interfaces
            if supers:
                checks = " || ".join(
                    f"bound.equals({java_string(s)})" for s in supers)
                subtype_cases.append(
                    f"            case {java_string(name)}: return {checks};")
        subtype_java = "\n".join(subtype_cases)
        # خريطة اسم صنف Java -> اسم تعريفه (لانعكاس التعليقات على نسخة)
        class_name_cases = []
        for name, info in self.classes.items():
            if name in self.annotations_registry:
                class_name_cases.append(
                    f"        if (value instanceof {info['java']}) "
                    f"return __sahlAnnotations({java_string(name)});")
        class_name_java = "\n".join(class_name_cases)
        return ('''
    // ---------- مساعدات سهل 1.0 ----------
    private static Object __sahlRange(Object start, Object end,
                                      boolean inclusive, Object step) {
        double s = SahlRT.num(start);
        double e = SahlRT.num(end);
        double st = step == null ? (e >= s ? 1 : -1) : SahlRT.num(step);
        if (st == 0) throw new RuntimeException("خطوة المدى ماينفعش تكون صفر");
        java.util.List<Object> out = new java.util.ArrayList<>();
        double v = s;
        while (st > 0 ? (inclusive ? v <= e : v < e)
                      : (inclusive ? v >= e : v > e)) {
            out.add(v == Math.floor(v) ? (Object) (long) v : (Object) v);
            if (out.size() > 1000000) {
                throw new RuntimeException("المدى كبير قوي (أكتر من مليون قيمة)");
            }
            v += st;
        }
        return out;
    }

    // طرق الطقم (موجة 30): المستقبل طقم فعلاً يروح SahlRT.setMethod،
    // غير كده نداء عضو عادي (قاموس/نسخة بنفس اسم الطريقة)
    private static Object __sahlSetMethodCall(Object receiver,
                                              String field, String name,
                                              Object... args) {
        if (receiver instanceof java.util.Set) {
            return SahlRT.setMethod(receiver, name, args);
        }
        return __sahlCallMethod(receiver, field, args);
    }

    private static Object __sahlSetMemberValue(Object receiver,
                                               String field, String name) {
        if (receiver instanceof java.util.Set) {
            if (name.equals("طول") || name.equals("length")) {
                return SahlRT.len(receiver);
            }
            return (SahlRT.SahlFn) (__setArgs) ->
                    SahlRT.setMethod(receiver, name, __setArgs);
        }
        return __sahlGetMember(receiver, field, name);
    }

    private static boolean __sahlContains(Object container, Object item) {
        if (container instanceof SahlRT.AsyncGenerator) {
            throw new RuntimeException(
                "«في» مابتشتغلش على مولد غير متزامن — استخدم "
                + "انتظر م.يوجد(دالة(س) { رجع س == قيمة }) أو كرر في");
        }
        if (container instanceof SahlRT.Generator) {
            SahlRT.Generator gen = (SahlRT.Generator) container;
            while (true) {
                SahlRT.Generator.Step step = gen.resume("next", null);
                if (step.done) return false;
                if (SahlRT.eq(step.value, item)) return true;
            }
        }
        if (container instanceof java.util.Set) {
            return SahlRT.setContains(container, item);
        }
        if (container instanceof java.util.List) {
            for (Object x : (java.util.List<?>) container) {
                if (SahlRT.eq(x, item)) return true;
            }
            return false;
        }
        if (container instanceof java.util.Map) {
            SahlRT.checkDictKey(item);
            return ((java.util.Map<?, ?>) container).containsKey(item);
        }
        if (container instanceof String) {
            return ((String) container).contains(SahlRT.text(item));
        }
        throw new RuntimeException("«في» بتشتغل على قائمة/مدى/قاموس/نص/طقم/مولد بس");
    }

    private static Object __sahlSafeGet(Object target, String field, String name) {
        if (target == null) return null;
        // __sahlGetMember بيحسم طول/مفتاح قاموس/حقل نسخة زي المفسر
        return __sahlGetMember(target, field, name);
    }

    private static Object __sahlSafeIndex(Object target, Object key) {
        if (target == null) return null;
        return SahlRT.get(target, key);
    }

    private static Object __sahlSafeSet(Object target, String field,
                                        String name, Object value) {
        if (target == null) return null;
        if (target instanceof java.util.Map) {
            @SuppressWarnings("unchecked")
            java.util.Map<Object, Object> map =
                    (java.util.Map<Object, Object>) target;
            map.put(name, value);
            return value;
        }
        value = __sahlValidateFieldValue(target, name, value);
        for (Class<?> cls = target.getClass(); cls != null;
                cls = cls.getSuperclass()) {
            try {
                java.lang.reflect.Field f = cls.getDeclaredField(field);
                f.setAccessible(true);
                f.set(target, value);
                return value;
            } catch (Exception ignored) { }
        }
        // حقل مش معلن: سمة ديناميكية زي المفسر (ع.جديد = 5)
        return SahlRT.dynPut(target, name, value);
    }

    private static Object __sahlSafeSetIndex(Object target, Object key,
                                             Object value) {
        if (target == null) return null;
        SahlRT.set(target, key, value);
        return value;
    }

    private static java.util.List<Object> __sahlItems(Object receiver) {
        java.util.List<Object> out = new java.util.ArrayList<>();
        if (receiver instanceof java.util.List) {
            out.addAll((java.util.List<Object>) receiver);
        } else if (receiver instanceof String) {
            String s = (String) receiver;
            // حروف بنقاط الترميز: الإيموجي عنصر واحد زي المفسر
            s.codePoints().forEach(cp -> out.add(
                    new String(Character.toChars(cp))));
        } else if (receiver instanceof java.util.Map) {
            out.addAll(((java.util.Map<Object, Object>) receiver).keySet());
        } else if (receiver instanceof java.util.Set) {
            out.addAll((java.util.Set<Object>) receiver);
        } else if (receiver instanceof SahlRT.AsyncGenerator) {
            throw new RuntimeException(
                    "عملية المجموعة دي محتاجة تجميع — على مولد "
                    + "غير متزامن استخدم انتظر م.الى_قائمة() الأول");
        } else if (receiver instanceof SahlRT.Generator) {
            out.addAll(((SahlRT.Generator) receiver).drain());
        } else {
            throw new RuntimeException(
                    "عملية المجموعة بتشتغل على قائمة أو مدى أو نص أو طقم أو مولد بس");
        }
        return out;
    }

    private static boolean __sahlCallable(Object value) {
        return value instanceof SahlRT.SahlFn;
    }

    // قيمة عضو اسمه زي عملية مجموعة (عدد/طول/مفاتيح...): مفتاح
    // قاموس أو حقل نسخة بنفس الاسم بيكسب العملية زي المفسر،
    // وطول من غير مفتاح/حقل بيرجع الطول نفسه مش دالة.
    private static Object __sahlCollMember(Object receiver, String field,
                                           String name, String op) {
        if (receiver instanceof java.util.Map
                && ((java.util.Map<?, ?>) receiver).containsKey(name)) {
            return ((java.util.Map<?, ?>) receiver).get(name);
        }
        if (receiver instanceof SahlRT.AsyncGenerator) {
            if (op.equals("length")) {
                throw new RuntimeException(
                    "المولد غير المتزامن طوله مش معروف قبل ما "
                    + "يخلص — حوله قائمة بـ انتظر م.الى_قائمة() "
                    + "لو متأكد إنه بيخلص");
            }
            return (SahlRT.SahlFn) (__collArgs) ->
                    __sahlColl(receiver, op, __collArgs);
        }
        if (receiver instanceof SahlRT.Generator) {
            if (op.equals("length")) {
                throw new RuntimeException(
                    "المولد الكسول طوله مش معروف قبل ما يخلص — "
                    + "حوله قائمة بـ قائمة(م) لو متأكد إنه بيخلص");
            }
            return (SahlRT.SahlFn) (__collArgs) ->
                    __sahlColl(receiver, op, __collArgs);
        }
        if (receiver != null
                && !(receiver instanceof java.util.Map)
                && !(receiver instanceof java.util.List)
                && !(receiver instanceof java.util.Set)
                && !(receiver instanceof String)) {
            for (Class<?> cls = receiver.getClass(); cls != null;
                    cls = cls.getSuperclass()) {
                try {
                    java.lang.reflect.Field f = cls.getDeclaredField(field);
                    f.setAccessible(true);
                    return f.get(receiver);
                } catch (Exception ignored) { }
            }
        }
        Object bound = __sahlBoundMethodOrNull(receiver, field);
        if (bound != null) return bound;
        if (op.equals("length")) return SahlRT.len(receiver);
        return (SahlRT.SahlFn) (__collArgs) ->
                __sahlColl(receiver, op, __collArgs);
    }

    // نداء عملية مجموعة بالاسم: مفتاح قاموس أو حقل نسخة بنفس
    // الاسم بيكسب العملية زي المفسر ({"مفاتيح": 16}.مفاتيح()
    // خطأ «مش دالة» مش قائمة المفاتيح)
    private static Object __sahlCollCall(Object receiver, String field,
                                         String name, String op,
                                         Object... args) {
        if (receiver instanceof java.util.Map
                && ((java.util.Map<?, ?>) receiver).containsKey(name)) {
            Object value = ((java.util.Map<?, ?>) receiver).get(name);
            if (value instanceof SahlRT.SahlFn)
                return SahlRT.callFn(value, args);
            throw new RuntimeException("ده مش دالة عشان تتنادى");
        }
        if (receiver instanceof SahlRT.AsyncGenerator) {
            return __sahlColl(receiver, op, args);
        }
        if (receiver instanceof SahlRT.Generator) {
            return __sahlColl(receiver, op, args);
        }
        if (receiver != null
                && !(receiver instanceof java.util.Map)
                && !(receiver instanceof java.util.List)
                && !(receiver instanceof java.util.Set)
                && !(receiver instanceof String)) {
            for (Class<?> cls = receiver.getClass(); cls != null;
                    cls = cls.getSuperclass()) {
                try {
                    java.lang.reflect.Field f =
                            cls.getDeclaredField(field);
                    f.setAccessible(true);
                    Object value = f.get(receiver);
                    if (value instanceof SahlRT.SahlFn)
                        return SahlRT.callFn(value, args);
                    throw new RuntimeException(
                            "ده مش دالة عشان تتنادى");
                } catch (NoSuchFieldException ignored) { }
                  catch (IllegalAccessException e) {
                    throw new RuntimeException(e.getMessage());
                }
            }
            Object bound = __sahlBoundMethodOrNull(receiver, field);
            if (bound != null) return SahlRT.callFn(bound, args);
        }
        return __sahlColl(receiver, op, args);
    }

    private static Object __sahlColl(Object receiver, String op, Object... args) {
        Object fn = args.length > 0 ? args[0] : null;
        if (receiver instanceof SahlRT.AsyncGenerator) {
            SahlRT.AsyncGenerator gen =
                    (SahlRT.AsyncGenerator) receiver;
            if (op.equals("length")) {
                throw new RuntimeException(
                    "المولد غير المتزامن طوله مش معروف قبل ما "
                    + "يخلص — حوله قائمة بـ انتظر م.الى_قائمة() "
                    + "لو متأكد إنه بيخلص");
            }
            if (op.equals("map") || op.equals("filter")
                    || op.equals("distinct")) {
                String arName = op.equals("map") ? "حول"
                        : op.equals("filter") ? "صفي" : "فريدة";
                return __sahlAsyncGenMethod(gen, arName, args);
            }
            if (op.equals("first") || op.equals("any")
                    || op.equals("all")) {
                return __sahlStepFuture(gen.submit(a -> {
                    while (true) {
                        SahlRT.Generator.Step step =
                                gen.core.resume("next", null);
                        if (step.done) {
                            if (op.equals("first")) {
                                throw new RuntimeException(
                                    "المجموعة فاضية، مفيهاش "
                                    + "أول عنصر");
                            }
                            return op.equals("all");
                        }
                        if (op.equals("first")) return step.value;
                        Object r = fn == null ? step.value
                                : __sahlAwait(
                                        SahlRT.callFn(fn, step.value));
                        if (op.equals("any") && SahlRT.truthy(r)) {
                            return true;
                        }
                        if (op.equals("all") && !SahlRT.truthy(r)) {
                            return false;
                        }
                    }
                }));
            }
            if (op.equals("contains")) {
                return __sahlContains(receiver, fn);
            }
            // باقي العمليات بتجمع الباقي جوه مهمة وبعدين نفس
            // دلالات القائمة
            return __sahlStepFuture(gen.submit(a -> __sahlColl(
                    gen.core.drain(), op, args)));
        }
        if (receiver instanceof SahlRT.Generator) {
            SahlRT.Generator gen = (SahlRT.Generator) receiver;
            if (op.equals("length")) {
                throw new RuntimeException(
                    "المولد الكسول طوله مش معروف قبل ما يخلص — "
                    + "حوله قائمة بـ قائمة(م) لو متأكد إنه بيخلص");
            }
            if (op.equals("map") || op.equals("filter")
                    || op.equals("distinct")) {
                String arName = op.equals("map") ? "حول"
                        : op.equals("filter") ? "صفي" : "فريدة";
                return __sahlGenMethod(gen, arName, args);
            }
            if (op.equals("first")) {
                SahlRT.Generator.Step step = gen.resume("next", null);
                if (step.done) {
                    throw new RuntimeException(
                        "المجموعة فاضية، مفيهاش أول عنصر");
                }
                return step.value;
            }
            if (op.equals("any") || op.equals("all")) {
                while (true) {
                    SahlRT.Generator.Step step =
                            gen.resume("next", null);
                    if (step.done) return op.equals("all");
                    Object r = fn == null ? step.value
                            : SahlRT.callFn(fn, step.value);
                    if (op.equals("any") && SahlRT.truthy(r)) {
                        return true;
                    }
                    if (op.equals("all") && !SahlRT.truthy(r)) {
                        return false;
                    }
                }
            }
            if (op.equals("contains")) {
                return __sahlContains(receiver, fn);
            }
        }
        if (op.equals("length")) return SahlRT.len(receiver);
        if (op.equals("keys")) {
            if (!(receiver instanceof java.util.Map)) {
                throw new RuntimeException("«مفاتيح» بتشتغل على قاموس بس");
            }
            return new java.util.ArrayList<>(
                    ((java.util.Map<?, ?>) receiver).keySet());
        }
        if (op.equals("values")) {
            if (!(receiver instanceof java.util.Map)) {
                throw new RuntimeException("«قيم» بتشتغل على قاموس بس");
            }
            return new java.util.ArrayList<>(
                    ((java.util.Map<?, ?>) receiver).values());
        }
        if (op.equals("upper") || op.equals("lower") || op.equals("trim")
                || op.equals("split") || op.equals("startsWith")
                || op.equals("endsWith") || op.equals("replace")) {
            if (!(receiver instanceof String)) {
                throw new RuntimeException("عملية النص بتشتغل على نص بس");
            }
            // تفويض لـSahlRT (موجة DD): النسخ المضمنة كانت من
            // غير سقف استبدل 10 مليون وtrim/split ASCII بس
            // وكبير/صغير بلغة الجهاز — دلوقتي مكان واحد.
            switch (op) {
                case "upper": return SahlRT.upper(receiver);
                case "lower": return SahlRT.lower(receiver);
                case "trim": return SahlRT.trim(receiver);
                case "split":
                    return args.length == 0 ? SahlRT.split(receiver)
                            : SahlRT.split(receiver, args[0]);
                case "startsWith":
                    return SahlRT.startsWith(receiver, fn);
                case "endsWith":
                    return SahlRT.endsWith(receiver, fn);
                default:
                    return SahlRT.replace(receiver, fn,
                            args.length > 1 ? args[1] : "");
            }
        }
        if (op.equals("contains")) return __sahlContains(receiver, fn);
        java.util.List<Object> items = __sahlItems(receiver);
        switch (op) {
            case "map": {
                java.util.List<Object> out = new java.util.ArrayList<>();
                for (Object item : items) out.add(SahlRT.callFn(fn, item));
                return out;
            }
            case "filter": {
                java.util.List<Object> out = new java.util.ArrayList<>();
                for (Object item : items) {
                    if (SahlRT.truthy(SahlRT.callFn(fn, item))) out.add(item);
                }
                return out;
            }
            case "forEach": {
                for (Object item : items) SahlRT.callFn(fn, item);
                return receiver;
            }
            case "reduce":
            case "fold": {
                Object func;
                Object acc;
                int start;
                if (args.length >= 2 && __sahlCallable(args[0])
                        && !__sahlCallable(args[1])) {
                    func = args[0]; acc = args[1]; start = 0;
                } else if (args.length >= 2) {
                    acc = args[0]; func = args[1]; start = 0;
                } else {
                    if (items.isEmpty()) {
                        throw new RuntimeException(
                            "«اختزل» على مجموعة فاضية محتاجة قيمة ابتدائية");
                    }
                    func = fn; acc = items.get(0); start = 1;
                }
                for (int i = start; i < items.size(); i++) {
                    acc = SahlRT.callFn(func, acc, items.get(i));
                }
                return acc;
            }
            case "any": {
                for (Object item : items) {
                    Object r = fn == null ? item : SahlRT.callFn(fn, item);
                    if (SahlRT.truthy(r)) return true;
                }
                return false;
            }
            case "all": {
                for (Object item : items) {
                    Object r = fn == null ? item : SahlRT.callFn(fn, item);
                    if (!SahlRT.truthy(r)) return false;
                }
                return true;
            }
            case "count": {
                if (fn == null) return (long) items.size();
                long n = 0;
                for (Object item : items) {
                    if (SahlRT.truthy(SahlRT.callFn(fn, item))) n++;
                }
                return n;
            }
            case "sorted": {
                // مرتبة(مفتاح، صح) تنازلي بالمفتاح؛ المفتاح بيتحسب مرة
                // لكل عنصر (decorate-sort) مش مع كل مقارنة، والتنازلي
                // بعكس المقارنة فالمتساويين يفضلوا بترتيبهم الأصلي.
                Object keyFn = null;
                Boolean reverse = null;
                for (Object arg : args) {
                    if (arg == null) continue;
                    if (arg instanceof Boolean) {
                        if (reverse != null) {
                            throw new RuntimeException(
                                "«مرتبة» بتاخد قيمة تنازلي واحدة بس: مرتبة(مفتاح، صح)");
                        }
                        reverse = (Boolean) arg;
                    } else if (__sahlCallable(arg)) {
                        if (keyFn != null) {
                            throw new RuntimeException(
                                "«مرتبة» بتاخد دالة مفتاح واحدة بس: مرتبة(مفتاح، صح)");
                        }
                        keyFn = arg;
                    } else {
                        throw new RuntimeException(
                            "«مرتبة» بتاخد دالة مفتاح و/أو صح للتنازلي: ق.مرتبة(مفتاح، صح)");
                    }
                }
                final boolean desc = Boolean.TRUE.equals(reverse);
                final Object sortKeyFn = keyFn;
                java.util.List<Object> keys = new java.util.ArrayList<>();
                for (Object item : items) {
                    keys.add(sortKeyFn == null ? item
                            : SahlRT.callFn(sortKeyFn, item));
                }
                java.util.List<Integer> order = new java.util.ArrayList<>();
                for (int i = 0; i < items.size(); i++) order.add(i);
                order.sort((a, b) -> desc
                        ? SahlRT.cmp(keys.get(b), keys.get(a))
                        : SahlRT.cmp(keys.get(a), keys.get(b)));
                java.util.List<Object> out = new java.util.ArrayList<>();
                for (int i : order) out.add(items.get(i));
                return out;
            }
            case "reversed": {
                java.util.List<Object> out = new java.util.ArrayList<>(items);
                java.util.Collections.reverse(out);
                return out;
            }
            case "distinct": {
                java.util.List<Object> out = new java.util.ArrayList<>();
                for (Object item : items) {
                    boolean seen = false;
                    for (Object x : out) {
                        if (SahlRT.eq(x, item)) { seen = true; break; }
                    }
                    if (!seen) out.add(item);
                }
                return out;
            }
            case "sum": return SahlRT.sum(items);
            case "avg": return SahlRT.avg(items);
            case "first": {
                if (items.isEmpty()) {
                    throw new RuntimeException("المجموعة فاضية، مفيهاش أول عنصر");
                }
                return items.get(0);
            }
            case "last": {
                if (items.isEmpty()) {
                    throw new RuntimeException("المجموعة فاضية، مفيهاش آخر عنصر");
                }
                return items.get(items.size() - 1);
            }
            case "join":
                // SahlRT.join بسقف 10 مليون (موجة DD): المضمن
                // كان بيوسع بلا حد زي استبدل قبل CH
                return fn == null ? SahlRT.join(items)
                        : SahlRT.join(items, fn);
            default:
                throw new RuntimeException("عملية مجموعة مش معروفة: " + op);
        }
    }

    private static final java.util.Map<String, Object> __sahlAnnotationsMap =
            new java.util.HashMap<>();

    private static Object __sahlRegisterAnnotations(String name, Object annots) {
        __sahlAnnotationsMap.put(name, annots);
        return annots;
    }

    private static Object __sahlAnnotations(String name) {
        Object annots = __sahlAnnotationsMap.get(name);
        return annots != null ? annots : new java.util.ArrayList<>();
    }

    private static Object __sahlAnnotationsOf(Object value) {
__CLASS_CASES__
        return new java.util.ArrayList<>();
    }

    private static boolean __sahlHasAnnotationNamed(String name, Object wanted) {
        Object annots = __sahlAnnotations(name);
        if (annots instanceof java.util.List) {
            for (Object entry : (java.util.List<?>) annots) {
                if (entry instanceof java.util.Map
                        && SahlRT.eq(((java.util.Map<?, ?>) entry).get("الاسم"),
                                     wanted)) {
                    return true;
                }
            }
        }
        return false;
    }

    private static boolean __sahlHasAnnotationValue(Object value, Object wanted) {
        Object annots = __sahlAnnotationsOf(value);
        if (annots instanceof java.util.List) {
            for (Object entry : (java.util.List<?>) annots) {
                if (entry instanceof java.util.Map
                        && SahlRT.eq(((java.util.Map<?, ?>) entry).get("الاسم"),
                                     wanted)) {
                    return true;
                }
            }
        }
        return false;
    }

    private static boolean __sahlIsSubtypeName(String arg, String bound) {
        String a = __sahlTypeBase(arg);
        String b = __sahlTypeBase(bound);
        if (b.equals("اي") || b.equals("أي") || b.equals("عنصر")
                || b.equals("any")) {
            return true;
        }
        if (a.equals("اي") || a.equals("أي") || a.equals("عنصر")
                || a.equals("any")) {
            return false;
        }
        if (a.equals(b)) return true;
        switch (a) {
__SUBTYPE_CASES__
            default: return false;
        }
    }

    private static Object __sahlCheckTypeArg(Object value, String arg,
                                             String bound) {
        if (!__sahlIsSubtypeName(arg, bound)) {
            throw new RuntimeException("معامل النوع لازم يرث «" + bound
                    + "» بس جاله «" + arg + "»");
        }
        return value;
    }
'''.replace("__SUBTYPE_CASES__", subtype_java)
          .replace("__CLASS_CASES__", class_name_java))


    def _helpers_generator_java(self):
        return r"""
    // ---------- مساعدات مولدات كسولة (موجة 31) ----------
    private static SahlRT.SahlFn __sahlGeneratorBody(
            SahlRT.SahlFn body) {
        // سياق المنشئ (مهمة/باعث) بيتنقل لخيط الجسم عند أول سحبة؛
        // الجسم نفسه مايشتغلش هنا خالص
        __SahlTask task = __sahlCurrentTask.get();
        java.util.ArrayDeque<Object> emitters =
                __sahlEmitterStack.get();
        java.util.ArrayDeque<Object> emitterCopy = emitters == null
                ? null : new java.util.ArrayDeque<>(emitters);
        // موجة EN (بند EG المؤجل): نطاقات المنشئ بتتنقل لخيط
        // الجسم زي المفسر، فـ اطلق/مهمة جوه مولد بيتسجلوا في
        // نطاق الإنشاء والنطاق يستناهم بدل الهروب منه
        java.util.ArrayDeque<__SahlScope> scopes =
                __sahlScopeStack.get();
        java.util.ArrayDeque<__SahlScope> scopeCopy = scopes == null
                ? null : new java.util.ArrayDeque<>(scopes);
        return args -> {
            __SahlTask prevTask = __sahlCurrentTask.get();
            java.util.ArrayDeque<Object> prevEmitters =
                    __sahlEmitterStack.get();
            java.util.ArrayDeque<__SahlScope> prevScopes =
                    __sahlScopeStack.get();
            Integer prevFinally = __sahlFinallyDepth.get();
            if (task == null) __sahlCurrentTask.remove();
            else __sahlCurrentTask.set(task);
            if (emitterCopy == null) __sahlEmitterStack.remove();
            else __sahlEmitterStack.set(
                    new java.util.ArrayDeque<>(emitterCopy));
            if (scopeCopy == null) __sahlScopeStack.remove();
            else __sahlScopeStack.set(
                    new java.util.ArrayDeque<>(scopeCopy));
            __sahlFinallyDepth.remove();
            try {
                return body.call();
            } finally {
                if (prevTask == null) __sahlCurrentTask.remove();
                else __sahlCurrentTask.set(prevTask);
                if (prevEmitters == null) __sahlEmitterStack.remove();
                else __sahlEmitterStack.set(prevEmitters);
                if (prevScopes == null) __sahlScopeStack.remove();
                else __sahlScopeStack.set(prevScopes);
                if (prevFinally == null) __sahlFinallyDepth.remove();
                else __sahlFinallyDepth.set(prevFinally);
            }
        };
    }

    private static Object __sahlGenerator(
            String name, SahlRT.SahlFn body) {
        return new SahlRT.Generator(
                name, __sahlGeneratorBody(body));
    }

    private static Object __sahlAsyncGenerator(
            String name, SahlRT.SahlFn body) {
        // نفس نقل سياق المنشئ، بس الخطوات مهام قابلة للانتظار
        return new SahlRT.AsyncGenerator(new SahlRT.Generator(
                name, __sahlGeneratorBody(body), true));
    }

    private static Object __sahlYieldChecked(Object value, String hint) {
        return SahlRT.yieldValue(hint == null ? value
                : __sahlCheckType(value, hint));
    }

    private static SahlRT.Generator.Step __sahlSubResume(
            Object source, String kind, Object payload) {
        if (source instanceof SahlRT.AsyncGenerator) {
            return ((SahlRT.AsyncGenerator) source)
                    .resumeLocked(kind, payload);
        }
        return ((SahlRT.Generator) source).resume(kind, payload);
    }

    private static void __sahlSubClose(Object source) {
        if (source instanceof SahlRT.AsyncGenerator) {
            ((SahlRT.AsyncGenerator) source).closeLocked();
        } else {
            ((SahlRT.Generator) source).close();
        }
    }

    /** ولد من: تفويض كسول مع تمرير ارسل/ارمي_في/اقفل للمولد الفرعي. */
    private static Object __sahlYieldFrom(Object source, String hint) {
        SahlRT.Generator outer = SahlRT.currentGenerator();
        if (outer == null) {
            throw new RuntimeException(
                "«ولد من» لازم تكون جوه دالة مولدة شغالة");
        }
        if (source instanceof SahlRT.AsyncGenerator
                && !outer.async) {
            throw new RuntimeException(
                "«ولد من» على مولد غير متزامن لازم تكون جوه دالة "
                + "غير_متزامن مولدة — المولد العادي مايقدرش يستنى "
                + "خطوات غير متزامنة");
        }
        if (source instanceof SahlRT.Generator
                || source instanceof SahlRT.AsyncGenerator) {
            // مصدر عادي أو غير متزامن (الخارجي غير متزامن): نفس
            // تمرير ارسل/ارمي_في/اقفل، والفرعي تحت قفل خطواته
            Object send = null;
            Object pendingThrow = null;
            boolean hasThrow = false;
            while (true) {
                SahlRT.Generator.Step step = hasThrow
                        ? __sahlSubResume(
                                source, "throw", pendingThrow)
                        : __sahlSubResume(source, "send", send);
                hasThrow = false;
                if (step.done) return step.value;
                try {
                    // قيمة مسك الخطأ من نفس نقطة الولد، فالقفل
                    // عندها بيقفل الفرعي برضه
                    send = __sahlYieldChecked(step.value, hint);
                } catch (SahlRT.GeneratorThrow thrown) {
                    pendingThrow = thrown.value;
                    hasThrow = true;
                } catch (SahlRT.GeneratorClose close) {
                    __sahlSubClose(source);
                    throw close;
                }
            }
        }
        if (source instanceof __SahlChannel) {
            while (true) {
                Object item = __sahlChannelNext(source);
                if (item == __SAHL_CLOSED) return null;
                __sahlYieldChecked(item, hint);
            }
        }
        if (source instanceof __SahlFlow) {
            ((__SahlFlow) source).collect(
                    (SahlRT.SahlFn) (__flowArgs) -> {
                        __sahlYieldChecked(__flowArgs[0], hint);
                        return null;
                    });
            return null;
        }
        java.util.List<Object> items;
        if (source instanceof java.util.List) {
            items = new java.util.ArrayList<>(
                    (java.util.List<?>) source);
        } else if (source instanceof java.util.Set) {
            items = new java.util.ArrayList<>(
                    (java.util.Set<?>) source);
        } else if (source instanceof java.util.Map) {
            items = new java.util.ArrayList<>(
                    ((java.util.Map<?, ?>) source).keySet());
        } else if (source instanceof String) {
            items = new java.util.ArrayList<>();
            ((String) source).codePoints().forEach(cp -> items.add(
                    new String(Character.toChars(cp))));
        } else {
            throw new RuntimeException(
                "«ولد من» بيشتغل على مولد أو قائمة أو مدى أو نص أو "
                + "قاموس أو طقم أو قناة أو تدفق، مش على «"
                + SahlRT.typeOf(source) + "»");
        }
        for (Object item : items) __sahlYieldChecked(item, hint);
        return null;
    }

    private static Object __sahlGenMethod(
            SahlRT.Generator gen, String name, Object... args) {
        switch (name) {
            case "حول": case "map": case "صفي": case "filter": {
                if (args.length != 1) {
                    throw new RuntimeException(
                        "«" + name + "» بتاخد دالة واحدة");
                }
                boolean isMap = name.equals("حول")
                        || name.equals("map");
                Object fn = args[0];
                return SahlRT.derivedGenerator(
                        name + "(" + gen.name + ")", gen, a -> {
                            while (true) {
                                SahlRT.Generator.Step step =
                                        gen.resume("next", null);
                                if (step.done) return null;
                                if (isMap) {
                                    SahlRT.yieldValue(
                                            SahlRT.callFn(fn, step.value));
                                } else if (SahlRT.truthy(
                                        SahlRT.callFn(fn, step.value))) {
                                    SahlRT.yieldValue(step.value);
                                }
                            }
                        });
            }
            case "فريدة": case "unique": case "distinct":
                return SahlRT.derivedGenerator(
                        name + "(" + gen.name + ")", gen, a -> {
                            java.util.List<Object> seen =
                                    new java.util.ArrayList<>();
                            while (true) {
                                SahlRT.Generator.Step step =
                                        gen.resume("next", null);
                                if (step.done) return null;
                                boolean dup = false;
                                for (Object x : seen) {
                                    if (SahlRT.eq(x, step.value)) {
                                        dup = true;
                                        break;
                                    }
                                }
                                if (!dup) {
                                    seen.add(step.value);
                                    SahlRT.yieldValue(step.value);
                                }
                            }
                        });
            default:
                return SahlRT.generatorMethod(gen, name, args);
        }
    }

    // طرق المولد غير المتزامن: الخطوات مستقبلات تتنتظر،
    // حول/صفي/فريدة/خد/اسقط كسولة، والباقي مهام (اول/يوجد/
    // الكل بتقف بدري). رد نداء غير متزامن بيتنتظر.
    private static Object __sahlAsyncGenMethod(
            SahlRT.AsyncGenerator gen, String name, Object... args) {
        switch (name) {
            case "التالي": case "next":
                if (args.length > 1) {
                    throw new RuntimeException(
                        "«التالي» بتاخد بديل اختياري واحد بس");
                }
                return __sahlStepFuture(gen.submit(a -> {
                    SahlRT.Generator.Step step =
                            gen.core.resume("next", null);
                    if (!step.done) return step.value;
                    if (args.length == 1) return args[0];
                    throw new RuntimeException(
                        "المولد غير المتزامن «" + gen.name()
                        + "» خلص ومفيهوش قيم تانية — استخدم "
                        + "خطوة() أو التالي(بديل) أو كرر في");
                }));
            case "خطوة": case "step":
                if (args.length != 0) {
                    throw new RuntimeException(
                        "«خطوة» مابتاخدش معاملات");
                }
                return __sahlStepFuture(gen.stepMap());
            case "ارسل": case "أرسل": case "ابعت": case "send":
                if (args.length < 1 || args.length > 2) {
                    throw new RuntimeException(
                        "«ارسل» بتاخد قيمة وبديل اختياري");
                }
                return __sahlStepFuture(gen.submit(a -> {
                    SahlRT.Generator.Step step =
                            gen.core.resume("send", args[0]);
                    if (!step.done) return step.value;
                    if (args.length == 2) return args[1];
                    throw new RuntimeException(
                        "المولد غير المتزامن «" + gen.name()
                        + "» خلص ومفيهوش قيم تانية");
                }));
            case "ارمي_في": case "ارمي": case "throw":
                if (args.length != 1) {
                    throw new RuntimeException(
                        "«ارمي_في» بتاخد قيمة واحدة");
                }
                return __sahlStepFuture(gen.throwValue(args[0]));
            case "اقفل": case "اغلق": case "أغلق": case "close":
                if (args.length != 0) {
                    throw new RuntimeException(
                        "«اقفل» مابتاخدش معاملات");
                }
                return __sahlStepFuture(gen.closeAsync());
            case "الى_قائمة": case "اجمع_قائمة": case "قائمة":
            case "to_list": case "toList":
                if (args.length != 0) {
                    throw new RuntimeException(
                        "«الى_قائمة» مابتاخدش معاملات");
                }
                return __sahlStepFuture(gen.drainAsync());
            case "اجمع": case "collect": {
                if (args.length != 1) {
                    throw new RuntimeException(
                        "«اجمع» بتاخد دالة واحدة");
                }
                Object fn = args[0];
                return __sahlStepFuture(gen.submit(a -> {
                    long count = 0;
                    while (true) {
                        SahlRT.Generator.Step step =
                                gen.core.resume("next", null);
                        if (step.done) return count;
                        count++;
                        __sahlAwait(SahlRT.callFn(fn, step.value));
                    }
                }));
            }
            case "خد": case "خذ": case "take":
                if (args.length != 1) {
                    throw new RuntimeException(
                        "«خد» بتاخد عدد واحد");
                }
                return gen.takeDrop("خد", args[0], true);
            case "اسقط": case "تخطى": case "drop":
                if (args.length != 1) {
                    throw new RuntimeException(
                        "«اسقط» بتاخد عدد واحد");
                }
                return gen.takeDrop("اسقط", args[0], false);
            case "حول": case "map": case "صفي": case "filter": {
                if (args.length != 1) {
                    throw new RuntimeException(
                        "«" + name + "» بتاخد دالة واحدة");
                }
                boolean isMap = name.equals("حول")
                        || name.equals("map");
                Object fn = args[0];
                return gen.derived(name + "(" + gen.name() + ")",
                        a -> {
                            while (true) {
                                SahlRT.Generator.Step step =
                                        gen.resumeLocked(
                                                "next", null);
                                if (step.done) return null;
                                if (isMap) {
                                    SahlRT.yieldValue(__sahlAwait(
                                            SahlRT.callFn(
                                                    fn, step.value)));
                                } else if (SahlRT.truthy(
                                        __sahlAwait(SahlRT.callFn(
                                                fn, step.value)))) {
                                    SahlRT.yieldValue(step.value);
                                }
                            }
                        });
            }
            case "فريدة": case "unique": case "distinct":
                return gen.derived(name + "(" + gen.name() + ")",
                        a -> {
                            java.util.List<Object> seen =
                                    new java.util.ArrayList<>();
                            while (true) {
                                SahlRT.Generator.Step step =
                                        gen.resumeLocked(
                                                "next", null);
                                if (step.done) return null;
                                boolean dup = false;
                                for (Object x : seen) {
                                    if (SahlRT.eq(x, step.value)) {
                                        dup = true;
                                        break;
                                    }
                                }
                                if (!dup) {
                                    seen.add(step.value);
                                    SahlRT.yieldValue(step.value);
                                }
                            }
                        });
            case "طول": case "length": case "size":
                throw new RuntimeException(
                    "المولد غير المتزامن طوله مش معروف قبل ما "
                    + "يخلص — اسحب بـ انتظر م.التالي() أو حوله "
                    + "قائمة بـ انتظر م.الى_قائمة() لو متأكد إنه "
                    + "بيخلص");
            default:
                throw new RuntimeException(
                    "المولد غير المتزامن مفيهوش «" + name
                    + "» — جرّب التالي/خطوة/ارسل/ارمي_في/اقفل/"
                    + "الى_قائمة/حول/صفي/خد/اسقط");
        }
    }

    private static Object __sahlIsGenerator(Object... args) {
        if (args.length != 1) {
            throw new RuntimeException("«هل_مولد» بتاخد قيمة واحدة");
        }
        return args[0] instanceof SahlRT.Generator;
    }

    private static Object __sahlGeneratorOf(Object... args) {
        if (args.length != 1) {
            throw new RuntimeException(
                "«مولد» بياخد مجموعة واحدة يحولها");
        }
        Object value = args[0];
        if (value instanceof SahlRT.AsyncGenerator) {
            throw new RuntimeException(
                "«مولد» مايحولش مولد غير متزامن لمولد عادي — "
                + "اسحب منه بـ انتظر م.التالي() أو كرر في");
        }
        if (value instanceof SahlRT.Generator) return value;
        if (value instanceof java.util.List
                || value instanceof java.util.Set
                || value instanceof java.util.Map
                || value instanceof String
                || value instanceof __SahlChannel
                || value instanceof __SahlFlow) {
            return __sahlGenerator("مولد",
                    a -> __sahlYieldFrom(value, null));
        }
        throw new RuntimeException(
            "«مولد» بيحول قائمة أو نص أو قاموس أو طقم أو مدى "
            + "أو قناة أو تدفق لمولد كسول، مش «"
            + SahlRT.typeOf(value) + "»");
    }

    private static Object __sahlIsAsyncGenerator(Object... args) {
        if (args.length != 1) {
            throw new RuntimeException(
                "«هل_مولد_غير_متزامن» بتاخد قيمة واحدة");
        }
        return args[0] instanceof SahlRT.AsyncGenerator;
    }

    private static Object __sahlAsyncGeneratorOf(Object... args) {
        if (args.length != 1) {
            throw new RuntimeException(
                "«مولد_غير_متزامن» بياخد مجموعة واحدة يحولها");
        }
        Object value = args[0];
        if (value instanceof SahlRT.AsyncGenerator) return value;
        if (value instanceof SahlRT.Generator
                || value instanceof java.util.List
                || value instanceof java.util.Set
                || value instanceof java.util.Map
                || value instanceof String
                || value instanceof __SahlChannel
                || value instanceof __SahlFlow) {
            return __sahlAsyncGenerator("مولد_غير_متزامن",
                    a -> __sahlYieldFrom(value, null));
        }
        throw new RuntimeException(
            "«مولد_غير_متزامن» بيحول قائمة أو نص أو قاموس أو "
            + "طقم أو مدى أو قناة أو تدفق أو مولد عادي لمولد "
            + "غير متزامن كسول، مش «"
            + SahlRT.typeOf(value) + "»");
    }

    private static void __sahlCloseIfGenerator(Object value) {
        if (value instanceof SahlRT.AsyncGenerator) {
            ((SahlRT.AsyncGenerator) value).closeLocked();
        } else if (value instanceof SahlRT.Generator) {
            ((SahlRT.Generator) value).close();
        }
    }

"""

    def _helpers_concurrency_java(self):
        """مساعدات التزامن المنظم: مهمة/نطاق/قناة/تدفق/إلغاء تعاوني."""
        return r"""
    // ---------- مساعدات سهل 1.0: تزامن منظم ----------
    static class __SahlCancelled extends RuntimeException {
        __SahlCancelled() { super("المهمة اتلغت"); }
    }

    private static final Object __SAHL_CLOSED = new Object();
    private static final ThreadLocal<__SahlTask> __sahlCurrentTask =
            new ThreadLocal<>();
    private static final ThreadLocal<java.util.ArrayDeque<__SahlScope>>
            __sahlScopeStack = new ThreadLocal<>();
    private static final ThreadLocal<java.util.ArrayDeque<Object>>
            __sahlEmitterStack = new ThreadLocal<>();
    private static final ThreadLocal<Integer> __sahlFinallyDepth =
            new ThreadLocal<>();

    private static void __sahlFinallyEnter() {
        Integer depth = __sahlFinallyDepth.get();
        __sahlFinallyDepth.set(depth == null ? 1 : depth + 1);
    }

    private static void __sahlFinallyExit() {
        Integer depth = __sahlFinallyDepth.get();
        if (depth == null || depth <= 1) __sahlFinallyDepth.remove();
        else __sahlFinallyDepth.set(depth - 1);
    }

    private static boolean __sahlInFinally() {
        Integer depth = __sahlFinallyDepth.get();
        return depth != null && depth > 0;
    }

    static class __SahlTask {
        java.util.concurrent.CompletableFuture<Object> future;
        volatile boolean cancelled;
        volatile Thread thread;
        // مستقبل دالة غير_متزامن/خطوة مولد: نوعه «مستقبل» زي
        // SahlFuture في المفسر، مش «مهمة»
        boolean isFuture;
        final java.util.Set<__SahlScope> activeScopes =
                java.util.Collections.synchronizedSet(
                        new java.util.HashSet<__SahlScope>());
        // موجة EN (بند EG المؤجل): مهام اتطلقت من جوه المهمة دي
        // (اطلق/مهمة/غير_متزامن/خطوة) — إلغاء الأب يوصلهم زي المفسر
        final java.util.Set<__SahlTask> children =
                java.util.Collections.synchronizedSet(
                        new java.util.HashSet<__SahlTask>());

        boolean cancel() {
            cancelled = true;
            for (__SahlScope scope :
                    new java.util.ArrayList<>(activeScopes)) {
                scope.cancelChildren();
            }
            for (__SahlTask child :
                    new java.util.ArrayList<>(children)) {
                child.cancel();
            }
            Thread t = thread;
            if (t != null) t.interrupt();
            return true;
        }

        Object awaitValue() {
            while (!future.isDone()) {
                SahlRT.Generator gen = SahlRT.currentGenerator();
                if (gen != null && gen.closeRequested()
                        && !__sahlInFinally()) {
                    cancel();
                    throw new SahlRT.GeneratorClose();
                }
                __SahlTask waiter = __sahlCurrentTask.get();
                if (waiter != null && waiter.cancelled
                        && !__sahlInFinally()) {
                    cancel();
                    throw new __SahlCancelled();
                }
                try { Thread.sleep(2); }
                catch (InterruptedException e) {
                    if (waiter != null && waiter.cancelled
                            && !__sahlInFinally()) {
                        cancel();
                        throw new __SahlCancelled();
                    }
                }
            }
            try {
                return future.join();
            } catch (java.util.concurrent.CompletionException e) {
                Throwable cause = e.getCause() != null ? e.getCause() : e;
                if (cause instanceof __SahlCancelled) {
                    __sahlCheckpoint();
                    throw new RuntimeException("المهمة اتلغت قبل ما تخلص");
                }
                if (cause instanceof RuntimeException) {
                    throw (RuntimeException) cause;
                }
                throw new RuntimeException(String.valueOf(cause.getMessage()));
            }
        }
    }

    static class __SahlScope {
        final java.util.List<__SahlTask> tasks =
                java.util.Collections.synchronizedList(
                        new java.util.ArrayList<__SahlTask>());
        volatile boolean cancelled;

        void register(__SahlTask task) {
            tasks.add(task);
            if (cancelled) task.cancel();
        }

        void cancelChildren() {
            cancelled = true;
            for (__SahlTask task : new java.util.ArrayList<>(tasks)) {
                task.cancel();
            }
        }
    }

    private static java.util.ArrayDeque<__SahlScope> __sahlScopes() {
        java.util.ArrayDeque<__SahlScope> stack = __sahlScopeStack.get();
        if (stack == null) {
            stack = new java.util.ArrayDeque<>();
            __sahlScopeStack.set(stack);
        }
        return stack;
    }

    private static __SahlScope __sahlPushScope() {
        __SahlScope scope = new __SahlScope();
        __sahlScopes().push(scope);
        __SahlTask task = __sahlCurrentTask.get();
        if (task != null) task.activeScopes.add(scope);
        return scope;
    }

    private static void __sahlPopScope(__SahlScope scope) {
        __sahlScopes().remove(scope);
        __SahlTask task = __sahlCurrentTask.get();
        if (task != null) task.activeScopes.remove(scope);
    }

    private static Object __sahlCheckpoint() {
        // جوه اخيرا مفيش نقاط إلغاء (finally_depth في المفسر):
        // التنضيف بيكمل (نام/اطلق/انتظر) بدل ما يتقطع
        if (__sahlInFinally()) return Boolean.TRUE;
        // إغلاق مولد مطلوب وهو شغال بيتحقن عند نقاط الفحص
        // (نام/قناة) فـ اخيرا تشتغل
        SahlRT.Generator gen = SahlRT.currentGenerator();
        if (gen != null && gen.closeRequested()) {
            throw new SahlRT.GeneratorClose();
        }
        __SahlTask task = __sahlCurrentTask.get();
        if (task != null && task.cancelled) throw new __SahlCancelled();
        return Boolean.TRUE;
    }

    private static Object __sahlLaunch(Object fn) {
        return __sahlLaunch(fn, false);
    }

    // مستقبل غير_متزامن/خطوة مولد غير متزامن: نفس المهمة
    // المنظمة بس نوعها «مستقبل» زي المفسر
    private static Object __sahlLaunchFuture(Object fn) {
        return __sahlLaunch(fn, true);
    }

    private static Object __sahlLaunch(Object fn, boolean isFuture) {
        __sahlCheckpoint();
        final __SahlTask task = new __SahlTask();
        task.isFuture = isFuture;
        // موجة EN (بند EG المؤجل): النطاقات المحيطة بمكان الإطلاق
        // والمهمة الأب بيتنقلوا لخيط الولد زي المفسر
        // (_launch_callable)، فالحفيد بيتسجل في نفس النطاق
        // والنطاق يستناه، وإلغاء الأب يوصل لأولاده. قبل كده
        // الخيط كان بيبدأ بمكدس نطاقات فاضي ومن غير أب فالحفيد
        // بيهرب من النطاق والابن بيكمل بعد إلغاء أبوه
        final __SahlTask parent = __sahlCurrentTask.get();
        final java.util.ArrayDeque<__SahlScope> parentScopes =
                new java.util.ArrayDeque<>(__sahlScopes());
        task.future = java.util.concurrent.CompletableFuture.supplyAsync(() -> {
            __sahlCurrentTask.set(task);
            __sahlScopeStack.set(
                    new java.util.ArrayDeque<>(parentScopes));
            __sahlEmitterStack.set(new java.util.ArrayDeque<Object>());
            __sahlFinallyDepth.remove();
            try {
                if (task.cancelled) throw new __SahlCancelled();
                Object result = SahlRT.callFn(fn);
                result = __sahlAwait(result);
                if (task.cancelled) throw new __SahlCancelled();
                return result;
            } finally {
                __sahlCurrentTask.remove();
                __sahlScopeStack.remove();
                __sahlEmitterStack.remove();
                __sahlFinallyDepth.remove();
            }
        }, runnable -> {
            Thread thread = new Thread(runnable, "sahl-task");
            thread.setDaemon(true);
            task.thread = thread;
            thread.start();
        });
        __SahlScope scope = parentScopes.peek();
        if (scope != null) scope.register(task);
        if (parent != null && parent != task) {
            parent.children.add(task);
            if (parent.cancelled) task.cancel();
        }
        return task;
    }

    // خطوة مولد غير متزامن اتقدمت خلاص لمستقبلها: لفها في مهمة
    // منظمة فتتسجل في النطاق المحيط وتبقى ابن للمهمة الحالية
    // (زي _submit في المفسر) بدل ما تهرب من الاتنين؛ إلغاء
    // اللفة بيلغي مستقبل الخطوة فالمولد يتقفل واخيرا تشتغل
    private static Object __sahlStepFuture(Object submitted) {
        return __sahlLaunchFuture((SahlRT.SahlFn) (__stepArgs) ->
                __sahlAwait(submitted));
    }

    private static Object __sahlTaskOf(Object fn, Object... args) {
        if (fn instanceof __SahlTask
                || fn instanceof java.util.concurrent.CompletableFuture) {
            return fn;
        }
        return __sahlLaunch((SahlRT.SahlFn) (__taskArgs) ->
                SahlRT.callFn(fn, args));
    }

    private static Object __sahlCallValue(Object value) {
        if (value instanceof SahlRT.SahlFn) return SahlRT.callFn(value);
        return __sahlAwait(value);
    }

    private static java.util.List<Object> __sahlTaskItems(
            Object[] args, String name) {
        java.util.List<Object> items = new java.util.ArrayList<>();
        if (args.length == 1 && args[0] instanceof java.util.List) {
            items.addAll((java.util.List<?>) args[0]);
        } else {
            for (Object arg : args) items.add(arg);
        }
        if (items.isEmpty()) {
            throw new RuntimeException(
                    "«" + name + "» محتاجة مهمة واحدة على الأقل: "
                    + name + "([مهمة1، مهمة2])");
        }
        return items;
    }

    private static boolean __sahlTaskDone(Object item) {
        if (item instanceof __SahlTask) {
            return ((__SahlTask) item).future.isDone();
        }
        if (item instanceof java.util.concurrent.CompletableFuture) {
            return ((java.util.concurrent.CompletableFuture<?>) item)
                    .isDone();
        }
        return true;
    }

    private static void __sahlCancelQuietly(Object item) {
        try { __sahlCancel(item); } catch (Throwable ignored) { }
    }

    // انتظر_الكل: النتائج بترتيب الإدخال، أول خطأ يلغي الباقي
    private static Object __sahlAwaitAll(Object... args) {
        java.util.List<Object> items = __sahlTaskItems(args, "انتظر_الكل");
        java.util.List<Object> results =
                new java.util.ArrayList<>(
                        java.util.Collections.nCopies(items.size(), null));
        java.util.List<Integer> pending = new java.util.ArrayList<>();
        for (int i = 0; i < items.size(); i++) pending.add(i);
        while (!pending.isEmpty()) {
            boolean progressed = false;
            for (Integer index : new java.util.ArrayList<>(pending)) {
                Object item = items.get(index);
                if (!__sahlTaskDone(item)) continue;
                try {
                    results.set(index, __sahlAwait(item));
                } catch (RuntimeException e) {
                    for (Integer other : pending) {
                        __sahlCancelQuietly(items.get(other));
                    }
                    throw e;
                }
                pending.remove(index);
                progressed = true;
            }
            if (!pending.isEmpty() && !progressed) {
                __SahlTask waiter = __sahlCurrentTask.get();
                if (waiter != null && waiter.cancelled
                        && !__sahlInFinally()) {
                    for (Integer other : pending) {
                        __sahlCancelQuietly(items.get(other));
                    }
                    throw new __SahlCancelled();
                }
                try { Thread.sleep(2); }
                catch (InterruptedException e) {
                    if (waiter != null && waiter.cancelled
                            && !__sahlInFinally()) {
                        throw new __SahlCancelled();
                    }
                }
            }
        }
        return results;
    }

    // سباق_مهام: أول نتيجة تخلص تكسب والباقي يتلغي
    private static Object __sahlRace(Object... args) {
        java.util.List<Object> items = __sahlTaskItems(args, "سباق_مهام");
        while (true) {
            for (Object item : items) {
                if (!__sahlTaskDone(item)) continue;
                try {
                    return __sahlAwait(item);
                } finally {
                    for (Object other : items) {
                        if (other != item) __sahlCancelQuietly(other);
                    }
                }
            }
            __SahlTask waiter = __sahlCurrentTask.get();
            if (waiter != null && waiter.cancelled
                    && !__sahlInFinally()) {
                for (Object other : items) __sahlCancelQuietly(other);
                throw new __SahlCancelled();
            }
            try { Thread.sleep(2); }
            catch (InterruptedException e) {
                if (waiter != null && waiter.cancelled
                        && !__sahlInFinally()) {
                    throw new __SahlCancelled();
                }
            }
        }
    }

    private static Object __sahlCancel(Object value) {
        if (value instanceof __SahlTask) return ((__SahlTask) value).cancel();
        if (value instanceof java.util.concurrent.CompletableFuture) {
            return ((java.util.concurrent.CompletableFuture<?>) value)
                    .cancel(true);
        }
        if (value instanceof __SahlChannel) {
            return ((__SahlChannel) value).close();
        }
        if (value instanceof SahlRT.AsyncGenerator) {
            // خطوة القفل مهمة منظمة زي المفسر: النطاق المحيط
            // يستنى اخيرا المولد تخلص
            __sahlStepFuture(((SahlRT.AsyncGenerator) value)
                    .closeAsync());
            return true;
        }
        throw new RuntimeException(
            "«الغاء» بياخد مهمة (أو قناة/مولد غير متزامن يقفله)");
    }

    private static Object __sahlCancelCurrent() {
        __SahlScope scope = __sahlScopes().peek();
        if (scope != null) {
            scope.cancelChildren();
            throw new __SahlCancelled();
        }
        __SahlTask task = __sahlCurrentTask.get();
        if (task != null) {
            task.cancel();
            throw new __SahlCancelled();
        }
        throw new RuntimeException(
                "«الغاء» من غير هدف لازم تكون جوه نطاق_متزامن أو مهمة شغالة");
    }

    private static Throwable __sahlTaskError(__SahlTask task) {
        if (!task.future.isDone()) return null;
        try {
            task.future.join();
            return null;
        } catch (java.util.concurrent.CompletionException e) {
            return e.getCause() != null ? e.getCause() : e;
        }
    }

    private static void __sahlScopeAwait(__SahlScope scope) {
        while (true) {
            java.util.List<__SahlTask> tasks =
                    new java.util.ArrayList<>(scope.tasks);
            boolean allDone = true;
            for (__SahlTask task : tasks) {
                if (!task.future.isDone()) allDone = false;
            }
            if (allDone) break;
            __SahlTask current = __sahlCurrentTask.get();
            if (current != null && current.cancelled
                    && !__sahlInFinally()) {
                scope.cancelChildren();
                for (__SahlTask task : tasks) {
                    try { task.future.join(); } catch (Throwable ignored) { }
                }
                throw new __SahlCancelled();
            }
            if (!scope.cancelled) {
                for (__SahlTask task : tasks) {
                    Throwable error = __sahlTaskError(task);
                    if (error != null
                            && !(error instanceof __SahlCancelled)) {
                        scope.cancelChildren();
                        break;
                    }
                }
            }
            try { Thread.sleep(2); }
            catch (InterruptedException e) {
                // مقاطعة إلغاء الحالي: اللفة الجاية بتلغي الأولاد
                // وتستناهم قبل ما ترمي، مش checkpoint يهرب بيهم
            }
        }
        for (__SahlTask task : new java.util.ArrayList<>(scope.tasks)) {
            Throwable error = __sahlTaskError(task);
            if (error != null && !(error instanceof __SahlCancelled)) {
                if (error instanceof RuntimeException) {
                    throw (RuntimeException) error;
                }
                throw new RuntimeException(String.valueOf(error.getMessage()));
            }
        }
    }

    private static void __sahlScopeCancelAwait(__SahlScope scope) {
        scope.cancelChildren();
        for (__SahlTask task : new java.util.ArrayList<>(scope.tasks)) {
            try { task.future.join(); } catch (Throwable ignored) { }
        }
    }

    private static Object __sahlSleep(Object ms) {
        double value = SahlRT.num(ms);
        if (value < 0) {
            throw new RuntimeException("«نام» بتاخد ملي ثانية (رقم صفر أو أكتر)");
        }
        long deadline = System.currentTimeMillis() + (long) value;
        while (System.currentTimeMillis() < deadline) {
            __sahlCheckpoint();
            try {
                Thread.sleep(Math.min(5,
                        Math.max(0, deadline - System.currentTimeMillis())));
            } catch (InterruptedException e) {
                __sahlCheckpoint();
            }
        }
        __sahlCheckpoint();
        return null;
    }

    static class __SahlChannel {
        final java.util.concurrent.LinkedBlockingQueue<Object> queue;
        final long capacity;
        volatile boolean closed;

        __SahlChannel(long capacity) {
            this.capacity = capacity;
            this.queue = capacity > 0
                    ? new java.util.concurrent.LinkedBlockingQueue<>(
                            (int) capacity)
                    : new java.util.concurrent.LinkedBlockingQueue<>();
        }

        Object send(Object value) {
            while (true) {
                if (closed) {
                    throw new RuntimeException(
                            "القناة مقفولة — ماينفعش تبعت عليها");
                }
                __sahlCheckpoint();
                try {
                    if (queue.offer(value, 5,
                            java.util.concurrent.TimeUnit.MILLISECONDS)) {
                        return value;
                    }
                } catch (InterruptedException e) {
                    __sahlCheckpoint();
                }
            }
        }

        boolean trySend(Object value) {
            if (closed) {
                throw new RuntimeException("القناة مقفولة — ماينفعش تبعت عليها");
            }
            return queue.offer(value);
        }

        Object receive() {
            Object value = next();
            return value == __SAHL_CLOSED ? null : value;
        }

        Object next() {
            while (true) {
                __sahlCheckpoint();
                try {
                    Object value = queue.poll(5,
                            java.util.concurrent.TimeUnit.MILLISECONDS);
                    if (value != null) return value;
                    if (closed && queue.isEmpty()) return __SAHL_CLOSED;
                } catch (InterruptedException e) {
                    __sahlCheckpoint();
                }
            }
        }

        Object tryReceive() { return queue.poll(); }

        boolean close() { closed = true; return true; }
    }

    private static Object __sahlChannel(Object... args) {
        long capacity = args.length > 0 && args[0] != null
                ? (long) SahlRT.num(args[0]) : 0;
        if (capacity < 0) {
            throw new RuntimeException("سعة القناة لازم تكون رقم صفر أو أكتر");
        }
        return new __SahlChannel(capacity);
    }

    private static Object __sahlChannelNext(Object channel) {
        return ((__SahlChannel) channel).next();
    }

    static class __SahlFlow {
        Object producer;
        java.util.List<Object> items;
        final java.util.List<Object[]> transforms =
                new java.util.ArrayList<>();

        __SahlFlow copy() {
            __SahlFlow flow = new __SahlFlow();
            flow.producer = producer;
            flow.items = items;
            flow.transforms.addAll(transforms);
            return flow;
        }

        Object deliver(Object value, Object collector) {
            for (Object[] transform : transforms) {
                __sahlCheckpoint();
                if ("map".equals(transform[0])) {
                    value = SahlRT.callFn(transform[1], value);
                } else if (!SahlRT.truthy(
                        SahlRT.callFn(transform[1], value))) {
                    return null;
                }
            }
            __sahlCheckpoint();
            if (collector != null) return SahlRT.callFn(collector, value);
            return null;
        }

        long collect(Object collector) {
            final long[] count = {0};
            Object counting = (SahlRT.SahlFn) (__collectArgs) -> {
                count[0]++;
                if (collector != null) {
                    return SahlRT.callFn(collector, __collectArgs[0]);
                }
                return null;
            };
            if (items != null) {
                for (Object item : new java.util.ArrayList<>(items)) {
                    __sahlCheckpoint();
                    deliver(item, counting);
                }
                return count[0];
            }
            if (producer == null) return 0;
            Object emitter = (SahlRT.SahlFn) (__emitArgs) ->
                    deliver(__emitArgs[0], counting);
            java.util.ArrayDeque<Object> stack = __sahlEmitterStack.get();
            if (stack == null) {
                stack = new java.util.ArrayDeque<>();
                __sahlEmitterStack.set(stack);
            }
            stack.push(emitter);
            try {
                Object result = SahlRT.callFn(producer, emitter);
                __sahlAwait(result);
            } finally {
                stack.pop();
            }
            return count[0];
        }
    }

    private static Object __sahlFlow(Object... args) {
        __SahlFlow flow = new __SahlFlow();
        if (args.length == 0 || args[0] == null) {
            flow.items = new java.util.ArrayList<>();
        } else if (args[0] instanceof java.util.List) {
            flow.items = new java.util.ArrayList<>(
                    (java.util.List<Object>) args[0]);
        } else if (args[0] instanceof SahlRT.SahlFn) {
            flow.producer = args[0];
        } else {
            throw new RuntimeException(
                    "«تدفق» بياخد دالة منتجة أو قائمة");
        }
        return flow;
    }

    private static Object __sahlFlowOf(Object... args) {
        __SahlFlow flow = new __SahlFlow();
        if (args.length == 1 && args[0] instanceof java.util.List) {
            flow.items = new java.util.ArrayList<>(
                    (java.util.List<Object>) args[0]);
        } else {
            flow.items = new java.util.ArrayList<>(
                    java.util.Arrays.asList(args));
        }
        return flow;
    }

    private static Object __sahlFlowList(Object value) {
        if (value instanceof java.util.List) return value;
        final java.util.List<Object> out = new java.util.ArrayList<>();
        ((__SahlFlow) value).collect((SahlRT.SahlFn) (__listArgs) -> {
            out.add(__listArgs[0]);
            return null;
        });
        return out;
    }

    private static Object __sahlEmit(Object value) {
        java.util.ArrayDeque<Object> stack = __sahlEmitterStack.get();
        if (stack == null || stack.isEmpty()) {
            throw new RuntimeException(
                    "«ابث» بتشتغل جوه منتج تدفق بس");
        }
        return SahlRT.callFn(stack.peek(), value);
    }

    // نوع() زي المفسر: نسخة الصنف باسم صنفها، والحالة/المهمة/
    // القناة/التدفق بأسمائها — مش «عنصر واجهة» لكل حاجة
    private static Object __sahlTypeOf(Object value) {
        if (value instanceof __SahlTask) {
            return ((__SahlTask) value).isFuture ? "مستقبل" : "مهمة";
        }
        if (value instanceof java.util.concurrent.CompletableFuture)
            return "مستقبل";
        if (value instanceof __SahlChannel) return "قناة";
        if (value instanceof __SahlFlow) return "تدفق";
        if (value instanceof SahlRT.AsyncGenerator)
            return "مولد_غير_متزامن";
        if (value instanceof SahlRT.Generator) return "مولد";
        if (value instanceof SahlUI.State) return "حالة";
        if (value instanceof SahlRT.SahlFn) return "دالة";
        if (value instanceof Class) return "صنف";
        if (value != null && !(value instanceof Number)
                && !(value instanceof String)
                && !(value instanceof Boolean)
                && !(value instanceof java.util.List)
                && !(value instanceof java.util.Set)
                && !(value instanceof java.util.Map)) {
            for (Class<?> cls = value.getClass(); cls != null;
                    cls = cls.getSuperclass()) {
                String name = __sahlJavaClassNames.get(cls);
                if (name != null) return name;
            }
        }
        return SahlRT.typeOf(value);
    }

    // كرر س في ق: قائمة/قاموس (مفاتيح)/نص/قناة/تدفق — القناة
    // بتتسحب كسولاً عنصر عنصر (تجميعها الأول يقفل مع سعة محدودة)
    private static Iterable<Object> __sahlIterate(Object value) {
        if (value instanceof __SahlChannel) {
            final Object channel = value;
            return () -> new java.util.Iterator<Object>() {
                private Object next = __sahlChannelNext(channel);
                public boolean hasNext() {
                    return next != __SAHL_CLOSED;
                }
                public Object next() {
                    Object current = next;
                    next = __sahlChannelNext(channel);
                    return current;
                }
            };
        }
        if (value instanceof __SahlFlow) {
            @SuppressWarnings("unchecked")
            java.util.List<Object> list =
                    (java.util.List<Object>) __sahlFlowList(value);
            return list;
        }
        if (value instanceof SahlRT.AsyncGenerator) {
            // كرر في = async-for: كل خطوة بتتنتظر تحت قفل
            // الخطوات، والخروج بدري بيقفل (finally بره)
            final SahlRT.AsyncGenerator gen =
                    (SahlRT.AsyncGenerator) value;
            return () -> new java.util.Iterator<Object>() {
                private SahlRT.Generator.Step step =
                        gen.resumeLocked("next", null);
                public boolean hasNext() { return !step.done; }
                public Object next() {
                    Object current = step.value;
                    step = gen.resumeLocked("next", null);
                    return current;
                }
            };
        }
        if (value instanceof SahlRT.Generator) {
            // سحب كسول عنصر عنصر — مايتجمعش الأول (مولد لا نهائي)
            final SahlRT.Generator gen = (SahlRT.Generator) value;
            return () -> new java.util.Iterator<Object>() {
                private SahlRT.Generator.Step step =
                        gen.resume("next", null);
                public boolean hasNext() { return !step.done; }
                public Object next() {
                    Object current = step.value;
                    step = gen.resume("next", null);
                    return current;
                }
            };
        }
        if (value instanceof java.util.Map) {
            return new java.util.ArrayList<>(
                    ((java.util.Map<?, ?>) value).keySet());
        }
        if (value instanceof String) {
            java.util.List<Object> chars = new java.util.ArrayList<>();
            ((String) value).codePoints().forEach(
                    cp -> chars.add(new String(Character.toChars(cp))));
            return chars;
        }
        if (value instanceof java.util.List) {
            // لقطة ثابتة زي المفسر: تعديل القائمة جوه الحلقة
            // مايغيرش اللفات ولا يوقع ConcurrentModification
            return new java.util.ArrayList<>((java.util.List<?>) value);
        }
        if (value instanceof java.util.Set) {
            return new java.util.ArrayList<>((java.util.Set<?>) value);
        }
        throw new RuntimeException(
                "«كرر» محتاجة قائمة أو قاموس أو نص أو طقم أو قناة أو تدفق أو مولد، جالها «"
                + SahlRT.typeOf(value) + "»");
    }

    private static Object __sahlMemberGet(Object target, String field,
                                          String name) {
        if (target instanceof SahlRT.AsyncGenerator) {
            return __sahlGetMember(target, field, name);
        }
        if (target instanceof SahlRT.Generator) {
            return __sahlGetMember(target, field, name);
        }
        if (target instanceof __SahlTask) {
            __SahlTask task = (__SahlTask) target;
            if (name.equals("منتهية") || name.equals("انتهت")
                    || name.equals("done") || name.equals("isDone")) {
                return task.future.isDone();
            }
            if (name.equals("ملغاة") || name.equals("isCancelled")) {
                return task.cancelled;
            }
        }
        if (target instanceof __SahlChannel) {
            __SahlChannel channel = (__SahlChannel) target;
            if (name.equals("مقفولة") || name.equals("closed")
                    || name.equals("isClosed")) return channel.closed;
            if (name.equals("سعة") || name.equals("capacity")) {
                return channel.capacity;
            }
            if (name.equals("طول") || name.equals("length")) {
                return (long) channel.queue.size();
            }
        }
        if (target instanceof java.util.concurrent.CompletableFuture) {
            // دالة غير_متزامن بترجع CompletableFuture مش __SahlTask:
            // منتهية/ملغاة لازم يشتغلوا عليها زي المهمة
            java.util.concurrent.CompletableFuture<?> future =
                    (java.util.concurrent.CompletableFuture<?>) target;
            if (name.equals("منتهية") || name.equals("انتهت")
                    || name.equals("done") || name.equals("isDone")) {
                return future.isDone();
            }
            if (name.equals("ملغاة") || name.equals("isCancelled")) {
                return future.isCancelled();
            }
        }
        // طول على قائمة/قاموس/نص/نسخة بحقل طول: الحسم العام
        return __sahlGetMember(target, field, name);
    }

    private static Object __sahlMemberCall(Object target, String name,
                                           Object... args) {
        if (target instanceof SahlRT.AsyncGenerator) {
            return __sahlAsyncGenMethod(
                    (SahlRT.AsyncGenerator) target, name, args);
        }
        if (target instanceof SahlRT.Generator) {
            return __sahlGenMethod(
                    (SahlRT.Generator) target, name, args);
        }
        if (target instanceof __SahlTask) {
            if (name.equals("انتظر") || name.equals("wait")
                    || name.equals("await")) return __sahlAwait(target);
            if (name.equals("الغ") || name.equals("الغاء")
                    || name.equals("cancel")) return __sahlCancel(target);
        }
        if (target instanceof java.util.concurrent.CompletableFuture) {
            if (name.equals("انتظر") || name.equals("wait")) {
                return __sahlAwait(target);
            }
            if (name.equals("الغ") || name.equals("الغاء")
                    || name.equals("cancel")) return __sahlCancel(target);
        }
        if (target instanceof __SahlChannel) {
            __SahlChannel channel = (__SahlChannel) target;
            if (name.equals("ابعت") || name.equals("ارسال")
                    || name.equals("send")) return channel.send(args[0]);
            if (name.equals("استقبل") || name.equals("receive")) {
                return channel.receive();
            }
            if (name.equals("حاول_ابعت") || name.equals("trySend")) {
                return channel.trySend(args[0]);
            }
            if (name.equals("حاول_استقبل") || name.equals("tryReceive")) {
                return channel.tryReceive();
            }
            if (name.equals("اقفل") || name.equals("اغلق")
                    || name.equals("close")) return channel.close();
        }
        if (target instanceof __SahlFlow) {
            __SahlFlow flow = (__SahlFlow) target;
            if (name.equals("اجمع") || name.equals("collect")) {
                return flow.collect(args[0]);
            }
            if (name.equals("اجمع_قائمة") || name.equals("toList")) {
                return __sahlFlowList(flow);
            }
            if (name.equals("حول") || name.equals("map")) {
                __SahlFlow copy = flow.copy();
                copy.transforms.add(new Object[]{"map", args[0]});
                return copy;
            }
            if (name.equals("صفي") || name.equals("filter")) {
                __SahlFlow copy = flow.copy();
                copy.transforms.add(new Object[]{"filter", args[0]});
                return copy;
            }
        }
        if (target instanceof SahlRT.SahlFn
                && (name.equals("ابث") || name.equals("emit")
                    || name.equals("ابعت") || name.equals("ارسال"))) {
            return SahlRT.callFn(target, args);
        }
        if (name.equals("حول") || name.equals("map")) {
            return __sahlColl(target, "map", args);
        }
        if (name.equals("صفي") || name.equals("filter")) {
            return __sahlColl(target, "filter", args);
        }
        if (name.equals("فريدة") || name.equals("distinct")
                || name.equals("unique")) {
            return __sahlColl(target, "distinct", args);
        }
        if (name.equals("الى_قائمة") || name.equals("to_list")
                || name.equals("toList")) {
            if (target instanceof java.util.Set) {
                return SahlRT.setMethod(target, name, args);
            }
            if (target instanceof java.util.List) {
                return new java.util.ArrayList<>(
                        (java.util.List<?>) target);
            }
        }
        return __sahlCallMethod(target, name, args);
    }

    private static Object __sahlCheckVariance(Object value, String hint,
                                              String spec) {
        if (value == null || spec == null || spec.isEmpty()) return value;
        try {
            java.lang.reflect.Field field =
                    value.getClass().getField("__sahlTypeArgs");
            Object bound = field.get(value);
            if (!(bound instanceof java.util.List)) return value;
            java.util.List<?> typeArgs = (java.util.List<?>) bound;
            String[] kinds = spec.split(",", -1);
            for (int i = 0; i < kinds.length && i < typeArgs.size(); i++) {
                if (kinds[i].isEmpty() || typeArgs.get(i) == null) continue;
                String want = __sahlTypeArg(hint, i);
                if (want == null) continue;
                String got = String.valueOf(typeArgs.get(i));
                boolean ok = kinds[i].equals("out")
                        ? __sahlIsSubtypeName(got, want)
                        : __sahlIsSubtypeName(want, got);
                if (!ok) {
                    throw new RuntimeException(
                            "تباين غلط: «" + got + "» ماينفعش مكان «"
                            + want + "» في «" + hint + "»");
                }
            }
        } catch (RuntimeException e) {
            throw e;
        } catch (Exception ignored) { }
        return value;
    }
"""

    def generate(self, source=None, stmts=None):
        """يولد MainActivity.java من مصدر أو AST مدمج (ملفات متعددة)."""
        ast = stmts if stmts is not None else Parser(tokenize(source)).parse()
        for stmt in ast:
            if stmt[0] == "app" and stmt[1][0] == "str":
                self.app_name = stmt[1][1]
                break
        self._register_classes(ast)
        self._declared_anywhere = self._collect_declared_anywhere(ast)
        # أسماء Java القياسية لدوال المستوى الأعلى/التطبيق أولاً،
        # عشان دالة داخلية بنفس الاسم تاخد اسم فريد مش العكس
        for _stmt in ast:
            _scope = _stmt[2] if _stmt[0] == "app" else [_stmt]
            for _decl in _scope:
                if _decl[0] == "fun" and _decl[3] is not None and \
                        not stmt_extras(_decl).get("receiver_type"):
                    self._fn_java_name(_decl)
        _web_names = {"متصفح", "عارض_ويب", "webview", "browser",
                      "بطاقة_ويب", "web_card", "جسر_ويب", "web_bridge",
                      "متصفح_جيكو", "geckoview", "متصفح_جيكو_متخفي",
                      "gecko_private", "هل_متصل", "متصل_بالشبكة",
                      "is_online", "في_بي_ان_شغال", "vpn_active",
                      "خريطة", "map",
                      "اجلب_رابط", "fetch", "طقس", "weather", "فيديو", "video",
                      "شغل_صوت", "نزل_رابط",
                      # مكتبة شبكة 1.0
                      "طلب_ويب", "http_request", "اجلب_جيسون", "http_get_json",
                      "طلب_ويب_بخيارات", "http_request_options",
                      "طلب_جيسون_كامل", "http_json_full",
                      "ارسل_جيسون", "http_post_json",
                      # ذكاء اصطناعي + مقبس ويب (wave5)
                      "محادثة_ذكاء", "ai_chat", "محادثة_ذكاء_متدفقة",
                      "ai_chat_stream", "مقبس_ويب", "websocket",
                      # موجة 23: أدوات/تضمين/نماذج ذكاء + ويب أعمق
                      "محادثة_ذكاء_بأدوات", "ai_chat_tools",
                      "تضمين_ذكاء", "ai_embed", "نماذج_ذكاء",
                      "ai_models", "نفذ_جافاسكربت", "eval_js",
                      "نص_الصفحة", "page_text", "وضع_قراءة",
                      "reader_mode", "اذونات_ويب", "web_permissions",
                      # مشغل_احترافي (Media3) بيبث من الشبكة غالباً
                      "مشغل_احترافي", "media3_player", "حمل_مشغل",
                      "load_player"}
        # صلاحيات جسور AndroidX من الاستخدام الفعلي
        _bridge_perms = {
            "كاميرا_احترافية": "android.permission.CAMERA",
            "camerax": "android.permission.CAMERA",
            "عمل_وورك": "android.permission.POST_NOTIFICATIONS",
            "enqueue_work": "android.permission.POST_NOTIFICATIONS",
            "عمل_وورك_دوري": "android.permission.POST_NOTIFICATIONS",
            "periodic_workmanager":
                "android.permission.POST_NOTIFICATIONS",
        }
        for _st in walk_stmts(ast):
            for _x in stmt_exprs(_st):
                for _e in walk_exprs(_x):
                    if _e[0] == "call" and _e[1][0] == "var" and _e[1][1] in _web_names:
                        if "android.permission.INTERNET" not in self.permissions:
                            self.permissions.append("android.permission.INTERNET")
                        # كشف الشبكة/الأوفلاين/VPN في المتصفح
                        if "android.permission.ACCESS_NETWORK_STATE" \
                                not in self.permissions:
                            self.permissions.append(
                                "android.permission.ACCESS_NETWORK_STATE")
                    if _e[0] == "call" and _e[1][0] == "var" \
                            and _e[1][1] in ("عارض_صورة_مكبر",
                                             "zoomable_image"):
                        if "android.permission.INTERNET" \
                                not in self.permissions:
                            self.permissions.append(
                                "android.permission.INTERNET")
                    if _e[0] == "call" and _e[1][0] == "var" \
                            and _e[1][1] in _bridge_perms:
                        _perm = _bridge_perms[_e[1][1]]
                        if _perm not in self.permissions:
                            self.permissions.append(_perm)
                    # موجة 23: اذونات_ويب بحرفي نوع + سماح صريح
                    # بيعلن إذن النظام المقابل بس (مش الكل)
                    if _e[0] == "call" and _e[1][0] == "var" \
                            and _e[1][1] in ("اذونات_ويب",
                                             "web_permissions") \
                            and len(_e[2]) > 2 \
                            and _e[2][1][0] == "str" \
                            and _e[2][2][0] == "bool" and _e[2][2][1]:
                        _kind = _e[2][1][1].strip().lower()
                        _perm = {
                            "كاميرا": "android.permission.CAMERA",
                            "camera": "android.permission.CAMERA",
                            "ميكروفون":
                                "android.permission.RECORD_AUDIO",
                            "microphone":
                                "android.permission.RECORD_AUDIO",
                            "mic": "android.permission.RECORD_AUDIO",
                            "موقع":
                                "android.permission.ACCESS_FINE_LOCATION",
                            "location":
                                "android.permission.ACCESS_FINE_LOCATION",
                            "geolocation":
                                "android.permission.ACCESS_FINE_LOCATION",
                        }.get(_kind)
                        if _perm and _perm not in self.permissions:
                            self.permissions.append(_perm)
        # موقع GPS (موجة 6): موقعي/تابع_موقعي بيعلنوا الدقيق
        # والتقريبي معاً (اختيار الدقة في أندرويد 12+) تلقائياً
        _location_names = {"موقعي", "my_location", "تابع_موقعي",
                           "watch_location"}
        for _st in walk_stmts(ast):
            for _x in stmt_exprs(_st):
                for _e in walk_exprs(_x):
                    if _e[0] == "call" and _e[1][0] == "var" \
                            and _e[1][1] in _location_names:
                        for _perm in (
                                "android.permission.ACCESS_FINE_LOCATION",
                                "android.permission.ACCESS_COARSE_LOCATION"):
                            if _perm not in self.permissions:
                                self.permissions.append(_perm)
        # صلاحيات مكونات أندرويد المتقدمة (wave4) من الاستخدام الفعلي
        from .android_plus import scan_program as _scan_android
        _android_scan = _scan_android(ast)
        from .android_plus import BUILTIN_PERMISSIONS as _BP
        for _used in sorted(_android_scan["used"]):
            for _perm in _BP.get(_used, []):
                if _perm not in self.permissions:
                    self.permissions.append(_perm)
        # موجة 18: صلاحيات حرفية في اطلب_صلاحيات/حالة_صلاحيات
        from .wave18_android import scan_wave18 as _scan18
        for _perm in _scan18(ast)["literal_permissions"]:
            if _perm not in self.permissions:
                self.permissions.append(_perm)
        theme_arg = self._setup_theme_arg(ast)
        # ثابت: حقل ثابت موروث مايتعرّفش تاني في الصنف الفرعي
        for _cname, _info in self.classes.items():
            _inherited = set()
            for _anc in self._ancestor_infos(_info):
                _inherited |= _anc.get("const_fields", set())
            _clash = _inherited & {f[0] for f in _info["fields"]}
            if _clash:
                raise SahlError(
                    f"الحقل «{sorted(_clash)[0]}» ثابت في الصنف الأب، "
                    f"ماينفعش يتعرف تاني في «{_cname}»",
                    _info.get("line"))
        # مسح مسبق: أنواع كائنات معروفة (لحقول ثابتة) ومتغيرات نصية
        # عالمية (لتحسين تجميع النصوص جوه الدوال)
        for _st in walk_stmts(ast):
            if _st[0] == "let":
                _hint = _st[4] if len(_st) > 4 else None
                if _hint:
                    _base = split_type(self.resolve_hint(_hint))[0]
                    if _base in self.classes:
                        self.const_obj_types[_st[1]] = _base
                _value = _st[2]
                if _value is not None and _value[0] == "call" \
                        and _value[1][0] == "var" \
                        and _value[1][1] in self.classes:
                    self.const_obj_types[_st[1]] = _value[1][1]
        for _st in ast:
            _scope = _st[2] if _st[0] == "app" else [_st]
            for _decl in _scope:
                if _decl[0] == "let":
                    _hint = _decl[4] if len(_decl) > 4 else None
                    if (_hint and split_type(
                            self.resolve_hint(_hint))[0]
                            in ("نص", "string")) or \
                            self._is_string_expr(_decl[2]):
                        self.global_string_vars.add(_decl[1])
        self.string_vars |= self.global_string_vars
        # إطار ثابت للمستوى الأعلى: جسم التطبيق نفس النطاق، ويفضل
        # عايش أثناء توليد الأصناف (طرقها أجسام مؤجلة)
        _top_frame = _ConstFrame(ast, 0)
        for _st in ast:
            if _st[0] == "app":
                for _decl in _st[2]:
                    _top_frame.all_decls.setdefault(
                        _decl[1], _decl[0] == "let"
                        and is_const_decl(_decl)) \
                        if _decl[0] in ("let", "fun", "class") else None
        self.const_frames.append(_top_frame)
        try:
            # تعريفات المستوى الأعلى (من ملفات مستوردة) + جسم تطبيق، بنفس الترتيب
            body_lines = []
            for stmt in ast:
                if stmt[0] == "app":
                    # جسم التطبيق نفس نطاق المستوى الأعلى (ثابت بره
                    # مايتعرفش تاني جوه)، فمن غير إطار ابن
                    for inner in stmt[2]:
                        line = stmt_line(inner)
                        if line:
                            body_lines.append(f"        // سطر {line}")
                        body_lines += self.stmt(inner, "root", 2)
                else:
                    body_lines += self.stmt(stmt, "root", 2)
            classes_java = self._class_java()
        finally:
            self.const_frames.pop()
        helpers_java = (self._helpers_java() + self._helpers_v10_java()
                        + self._helpers_concurrency_java()
                        + self._helpers_generator_java()
                        + self._helpers_wave8_java())
        dispatchers = self._extension_dispatchers_java()
        if dispatchers:
            self.methods.append(dispatchers)
        # تسجيل التعليقات الحرفية قبل جسم التطبيق
        registrations = []
        for decl_name, annotations in self.annotations_registry.items():
            literal = [a for a in annotations
                       if all(self._is_literal_node(x)
                              for x in list(a[1]) + list(a[2].values()))]
            if literal:
                registrations.append(
                    f"        __sahlRegisterAnnotations("
                    f"{java_string(decl_name)}, "
                    f"{self._annotations_java(literal, 'root')});")
        if registrations:
            body_lines = registrations + body_lines
        fields_java = "\n".join(
            f"    private Object {self._member_ident(f)}; // {f}" for f in self.fields)
        # تسجيل بيانات الأصناف عند تحميل الصنف نفسه، مش بس في
        # onCreate: نوع(نسخة) والنداء الانعكاسي بالافتراضيات
        # لازم يشتغلوا قبل/بره onCreate كمان. النسخة الكاملة
        # بتتسجل تاني في onCreate (افتراضيات مش آمنة static).
        static_meta = ""
        if self.classes:
            static_lines = [
                f"        __sahlRegisterClassMeta("
                f"{self._class_meta_java(n, i, static_safe=True)});"
                for n, i in self.classes.items()]
            static_meta = ("    static {\n" + "\n".join(static_lines)
                           + "\n    }\n")
        methods_java = "\n\n".join(self.methods)
        return f"""package {self.package};

import android.app.Activity;
import android.os.Bundle;
import android.widget.LinearLayout;
import com.sahl.runtime.SahlAI;
import com.sahl.runtime.SahlAndroid;
import com.sahl.runtime.SahlChat;
import com.sahl.runtime.SahlDesign;
import com.sahl.runtime.SahlDev;
import com.sahl.runtime.SahlGame;
import com.sahl.runtime.SahlI18n;
import com.sahl.runtime.SahlLocation;
import com.sahl.runtime.SahlMedia;
import com.sahl.runtime.SahlNative;
import com.sahl.runtime.SahlSecure;
import com.sahl.runtime.SahlRT;
import com.sahl.runtime.SahlStd;
import com.sahl.runtime.SahlWave11Lang;
import com.sahl.runtime.SahlWave11Android;
import com.sahl.runtime.SahlWave12Lang;
import com.sahl.runtime.SahlWave12Android;
import com.sahl.runtime.SahlWeb;
import com.sahl.runtime.SahlUI;
import com.sahl.runtime.SahlUI15;
import com.sahl.runtime.SahlWave16Data;
import com.sahl.runtime.SahlWave18Android;
import com.sahl.runtime.SahlWave18Pure;
import com.sahl.runtime.SahlJava;
import com.sahl.runtime.SahlWave21;
import com.sahl.runtime.SahlWave22;
import com.sahl.runtime.SahlWave26;
import com.sahl.runtime.SahlWave27;
import com.sahl.runtime.SahlWave37;
import com.sahl.runtime.SahlWave38;
import com.sahl.runtime.SahlWave39;
import com.sahl.runtime.SahlWave40;
import com.sahl.runtime.SahlWave41;
import com.sahl.runtime.SahlWave42;
import com.sahl.runtime.SahlWave43;
import com.sahl.runtime.SahlWaveS;
import com.sahl.runtime.SahlWaveE;
import com.sahl.runtime.SahlWaveG;
import com.sahl.runtime.SahlWaveJ;
import com.sahl.runtime.SahlWaveP;
import com.sahl.runtime.SahlWaveV;
import com.sahl.runtime.SahlWaveY;
import com.sahl.runtime.SahlWaveAB;
import com.sahl.runtime.SahlWaveAE;
import com.sahl.runtime.SahlWaveAH;
import com.sahl.runtime.SahlWaveAK;
import com.sahl.runtime.SahlWaveAN;
import com.sahl.runtime.SahlWaveAQ;
import com.sahl.runtime.SahlWaveAT;
import com.sahl.runtime.SahlWaveAW;
import com.sahl.runtime.SahlWaveAZ;
import com.sahl.runtime.SahlWaveBC;
import com.sahl.runtime.SahlWaveBF;
import com.sahl.runtime.SahlWaveBK;
import com.sahl.runtime.SahlWaveBN;
import com.sahl.runtime.SahlWaveBS;
import com.sahl.runtime.SahlWaveBX;
import com.sahl.runtime.SahlWaveCF;
import com.sahl.runtime.SahlWaveCP;
import com.sahl.runtime.SahlWaveCT;
import com.sahl.runtime.SahlWaveCZ;
import com.sahl.runtime.SahlWaveDF;
import com.sahl.runtime.SahlWaveDJ;
import com.sahl.runtime.SahlWaveDO;
import com.sahl.runtime.SahlWaveDT;
import com.sahl.runtime.SahlWaveDY;
import com.sahl.runtime.SahlWaveED;
import com.sahl.runtime.SahlWaveEJ;

/** Generated by Sahl compiler (سهل) — do not edit by hand. */
public class MainActivity extends Activity {{
{fields_java}

    @Override
    protected void onCreate(Bundle savedInstanceState) {{
        super.onCreate(savedInstanceState);
        // لغة محفوظة/معلنة (locales) قبل بناء الواجهة واتجاهها
        SahlI18n.applySaved(this);
        LinearLayout root = SahlUI.setup(this, {java_string(self.app_name)}, {theme_arg});
        SahlWave11Android.init(this);
        SahlWave12Android.init(this);
        SahlWave16Data.init(this);
        SahlWave18Android.init(this);
{chr(10).join(body_lines)}
        // رابط عميق / مشاركة واردة / زر إشعار / ويدجت (wave4):
        // بعد جسم التطبيق عشان عند_رابط/عند_مشاركة يكونوا اتسجلوا
        SahlAndroid.handleIntent(this, getIntent());
    }}

    @Override
    protected void onPause() {{
        super.onPause();
        // محرك الألعاب 2D: اللوحات تقف مع النشاط وترجع معاه
        SahlGame.pauseAll();
        SahlWave11Lang.pauseAll();
        SahlWave21.pauseAll();
    }}

    @Override
    protected void onResume() {{
        super.onResume();
        SahlGame.resumeAll();
        SahlWave11Lang.resumeAll();
        SahlWave21.resumeAll();
    }}

    @Override
    protected void onDestroy() {{
        SahlGame.closeAll();
        super.onDestroy();
    }}

    @Override
    protected void onNewIntent(android.content.Intent intent) {{
        super.onNewIntent(intent);
        setIntent(intent);
        SahlAndroid.handleIntent(this, intent);
        SahlWave12Android.handleNewIntent(this, intent);
    }}

    @Override
    protected void onActivityResult(int requestCode, int resultCode,
                                    android.content.Intent data) {{
        super.onActivityResult(requestCode, resultCode, data);
        SahlAndroid.handleActivityResult(this, requestCode, resultCode, data);
        SahlWave11Android.handleActivityResult(this, requestCode, resultCode, data);
        SahlWave12Android.handleActivityResult(this, requestCode, resultCode, data);
        SahlWave18Android.handleActivityResult(this, requestCode, resultCode, data);
    }}

    @Override
    public void onRequestPermissionsResult(int requestCode,
            String[] permissions, int[] grantResults) {{
        super.onRequestPermissionsResult(requestCode, permissions,
                grantResults);
        // موقعي(): بعد موافقة إذن الموقع بيكمل جلب الإصلاح الحقيقي
        SahlLocation.handlePermissionResult(requestCode, permissions,
                grantResults);
        SahlWave18Android.handlePermissionResult(requestCode, permissions,
                grantResults);
    }}

    @Override
    public void onBackPressed() {{
        // زر رجوع الجهاز بيمشي على مكدس تنقل سهل الأول
        if (!SahlUI.handleBack()) super.onBackPressed();
    }}

{methods_java}

{helpers_java}
{static_meta}
{classes_java}
}}
"""


def transpile(source, package="com.mostafa.sahlapp", base_dir=None, filename=None,
              project_mode=False, theme=None, _program=None, strict=None):
    """سهل -> (Java, اسم التطبيق, صلاحيات). يدعم استورد ملفات نسبية لـ base_dir."""
    from .project import load_source_program  # تجنب دورة استيراد
    try:
        program = _program or load_source_program(
            source, base_dir=base_dir, name=filename or "<source>",
            project_mode=project_mode)
        semantic_check(program.stmts, project_mode=project_mode,
                       imported_stmts=program.imported_stmts,
                       strict=program.strict if strict is None else strict)
        gen = Codegen(package, theme=theme)
        java = gen.generate(stmts=program.stmts)
    except RecursionError:
        # موجة BD: تداخل أقواس/قوائم عميق كان بيوقع المترجم
        # بـRecursionError إنجليزي (المفسر كان بيحوله لعربي أصلاً)
        raise SahlError(
            "التداخل عميق قوي (أقواس أو قوائم متداخلة كتير) — "
            "قلل العمق أو قسم التعبير على متغيرات وسيطة")
    return java, gen.app_name, gen.permissions
