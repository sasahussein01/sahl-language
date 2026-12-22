"""كلمات سهل المحجوزة (عربي مصري + إنجليزي)."""

KEYWORDS = {
    # عربي مصري
    "متغير": "LET", "ثابت": "LET",
    "اطبع": "PRINT",
    "لو": "IF", "ولا": "ELSE", "غير": "ELSE",  # غير كده تُكتب: ولا
    "طالما": "WHILE",
    "كرر": "FOR", "من": "FROM", "الى": "TO", "إلى": "TO", "في": "IN", "خطوة": "STEP",
    "دالة": "FUN", "رجع": "RETURN",
    "اقطع": "BREAK", "كمل": "CONTINUE",
    "صح": "TRUE", "غلط": "FALSE", "فاضي": "NULL",
    "صنف": "CLASS", "حاول": "TRY", "امسك": "CATCH",
    "اخيرا": "FINALLY", "أخيرا": "FINALLY", "ارمي": "THROW",
    "استورد": "IMPORT",
    "class": "CLASS", "try": "TRY", "catch": "CATCH",
    "finally": "FINALLY", "throw": "THROW", "import": "IMPORT",
    "و": "AND", "او": "OR", "أو": "OR", "مش": "NOT",
    # واجهة وتطبيق (UI DSL)
    "تطبيق": "APP", "عنوان": "HEADING", "وصف": "SUBTITLE",
    "بطاقة": "CARD", "صف": "ROW", "عمود": "COLUMN",
    "زر": "BUTTON", "ايقونة": "ICON", "أيقونة": "ICON",
    "مسافة": "SPACER", "متحرك": "LOTTIE", "صلاحية": "PERMISSION",
    "app": "APP", "heading": "HEADING", "subtitle": "SUBTITLE",
    "card": "CARD", "row": "ROW", "column": "COLUMN",
    "button": "BUTTON", "icon": "ICON", "spacer": "SPACER",
    "lottie": "LOTTIE", "permission": "PERMISSION",
    # English aliases
    "let": "LET", "var": "LET", "const": "LET",
    "print": "PRINT",
    "if": "IF", "else": "ELSE",
    "while": "WHILE",
    "for": "FOR", "from": "FROM", "to": "TO", "in": "IN", "step": "STEP",
    "fun": "FUN", "function": "FUN", "return": "RETURN",
    "break": "BREAK", "continue": "CONTINUE",
    "true": "TRUE", "false": "FALSE", "null": "NULL",
    "and": "AND", "or": "OR", "not": "NOT",
    # سمة وحركة
    "سمة": "THEME", "theme": "THEME",
    "حرك": "ANIMATE", "انيميشن": "ANIMATE", "animate": "ANIMATE",
    # صفحات وتنقل
    "صفحة": "PAGE", "page": "PAGE",
    "تنقل": "NAVIGATE", "navigate": "NAVIGATE",
    "ارجع": "BACK", "back": "BACK",
    "شريط_تنقل": "BOTTOMNAV", "bottomnav": "BOTTOMNAV",
    "عنصر_تنقل": "NAVITEM", "navitem": "NAVITEM",
    "تبويبات": "TABS", "tabs": "TABS",
    "درج": "DRAWER", "drawer": "DRAWER",
    # حوارات ومكونات
    "حوار": "DIALOG", "dialog": "DIALOG",
    "شيت": "SHEET", "sheet": "SHEET",
    "تنبيه": "TOAST", "toast": "TOAST",
    "تأكيد": "CONFIRM", "confirm": "CONFIRM",
    "عنصر_قائمة": "LISTITEM", "listitem": "LISTITEM",
    "بحث": "SEARCH", "search": "SEARCH",
    "صورة_شخصية": "AVATAR", "بروفايل": "AVATAR", "avatar": "AVATAR", "profile": "AVATAR",
    "شريحة": "CHIP", "chip": "CHIP",
    "فاصل": "DIVIDER", "divider": "DIVIDER",
    "شارة": "BADGE", "badge": "BADGE",
    # تصميم مخصص (0.5): مجموعات وزجاج وتدرج
    "مجموعة": "GROUP", "group": "GROUP",
    "زجاجية": "GLASS", "glass": "GLASS",
    "متدرجة": "GRADIENTCARD", "gradientcard": "GRADIENTCARD",
}
