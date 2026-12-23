package com.sahl.runtime;

/** إعدادات ترجمة مولّدة من sahl.json (locales) — النسخة الافتراضية
 *  الفاضية دي بتتستبدل وقت البناء لو المشروع معلن ترجمات، والنصوص
 *  الأساسية بتتولد في موارد strings.xml. */
public final class SahlI18nConfig {
    private SahlI18nConfig() {}
    public static final String DEFAULT_LOCALE = "ar";
    /** صفوف {لغة، مفتاح، نص} من sahl.json. */
    public static final String[][] TABLE = {};
    /** صفوف {لغة، مفتاح، صيغة جمع، نص} — احتياطي موارد <plurals>. */
    public static final String[][] PLURAL_TABLE = {};
}
