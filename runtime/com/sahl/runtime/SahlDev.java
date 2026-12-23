package com.sahl.runtime;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Typeface;
import android.net.Uri;
import android.os.Handler;
import android.os.Looper;
import android.text.Editable;
import android.text.Spannable;
import android.text.TextWatcher;
import android.text.style.ForegroundColorSpan;
import android.text.style.StyleSpan;
import android.text.style.UnderlineSpan;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.EditorInfo;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ListView;
import android.widget.PopupWindow;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import java.io.BufferedReader;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;

/**
 * Sahl Dev components: professional code editor + real terminal (wave 7 IDE).
 * Editor: line numbers, syntax highlighting, LSP-like completion popup
 * (keywords/builtins/document symbols, tap to insert), inline diagnostics
 * (unbalanced brackets, unterminated strings, duplicate declarations —
 * underlined in place, marked in the gutter, summarized in a bar under
 * the editor; tap the bar to jump to the first problem).
 * Project tree: real files under filesDir/projects/مشروعي, tap a file to
 * open it in the editor, folders collapse, new-file dialog.
 * Git: Android has no git binary, so status/init/snapshot are computed
 * locally in pure Java over a real .git skeleton (HEAD/config/objects/
 * refs) that desktop git can read; the UI says so plainly.
 * GitHub Actions export: writes src/main.sahl + sahl.json +
 * .github/workflows/build.yml (checks out the Sahl compiler repo, builds
 * the APK, uploads it as an artifact) and saves the whole project as a
 * zip through the system file picker (SAF).
 * Terminal: real Android shell (/system/bin/sh) via ProcessBuilder in the
 * app sandbox, multiple tabs each with its own cwd/history/output, plus
 * cd/pwd/clear/help/history builtins. No root; Android permission limits
 * apply — commands run as the app user.
 */
public final class SahlDev {
    private SahlDev() {}

    private static int dp(Context c, float v) {
        return (int) TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v,
                c.getResources().getDisplayMetrics());
    }

    private static boolean dark() {
        int bg = SahlUI.BG;
        double lum = 0.299 * Color.red(bg) + 0.587 * Color.green(bg)
                + 0.114 * Color.blue(bg);
        return lum < 128;
    }

    private static android.graphics.drawable.GradientDrawable rounded(
            Context c, int fill, int stroke, float radiusDp) {
        android.graphics.drawable.GradientDrawable g =
                new android.graphics.drawable.GradientDrawable();
        g.setColor(fill);
        g.setCornerRadius(dp(c, radiusDp));
        if (stroke != 0) g.setStroke(dp(c, 1), stroke);
        return g;
    }

    // ---------- theme switching (persisted, activity recreates) ----------
    public static Object switchTheme(Object name) {
        Activity a = SahlRT.activity;
        if (a == null) return name;
        String n = SahlRT.text(name);
        SharedPreferences p = a.getSharedPreferences("sahl", Context.MODE_PRIVATE);
        p.edit().putString("sahl_theme", n).apply();
        a.runOnUiThread(a::recreate);
        return n;
    }

    public static Object currentTheme() {
        Activity a = SahlRT.activity;
        if (a == null) return "mono-light";
        return a.getSharedPreferences("sahl", Context.MODE_PRIVATE)
                .getString("sahl_theme", "mono-light");
    }

    /** Saved theme wins over the code/json theme after user switches once. */
    public static Object savedThemeOr(Object fallback) {
        Activity a = SahlRT.activity;
        if (a == null) return fallback;
        String saved = a.getSharedPreferences("sahl", Context.MODE_PRIVATE)
                .getString("sahl_theme", null);
        return saved != null ? saved : fallback;
    }

    // ---------- completion catalog (keywords + builtins) ----------
    // label|kind|detail — kind: k=keyword, f=function, v=variable
    private static final String[] COMPLETIONS = {
        "متغير|k|تعريف متغير", "ثابت|k|تعريف ثابت", "دالة|k|تعريف دالة",
        "لو|k|شرط", "ولا|k|وإلا", "طالما|k|حلقة شرطية", "كرر|k|حلقة تكرار",
        "من|k|من قيمة", "الى|k|إلى قيمة", "في|k|في قائمة", "رجع|k|إرجاع قيمة",
        "اطبع|k|طباعة", "صنف|k|تعريف صنف", "يرث|k|وراثة", "واجهة|k|واجهة",
        "تعداد|k|تعداد", "حاول|k|محاولة", "امسك|k|مسك خطأ", "اخيرا|k|أخيراً",
        "ارمي|k|رمي خطأ", "استورد|k|استيراد مكتبة", "اقطع|k|خروج من حلقة",
        "كمل|k|تخطي لفة", "صح|k|قيمة منطقية", "غلط|k|قيمة منطقية",
        "فاضي|k|لا قيمة", "طابق|k|مطابقة أنماط", "حالة|k|حالة مطابقة",
        "غير_متزامن|k|دالة غير متزامنة", "انتظر|k|انتظار نتيجة",
        "تطبيق|k|كتلة التطبيق", "صفحة|k|صفحة", "بطاقة|k|بطاقة",
        "صف|k|صف أفقي", "عمود|k|عمود رأسي", "زر|k|زر", "عنوان|k|عنوان",
        "وصف|k|وصف", "ايقونة|k|أيقونة Material", "سمة|k|سمة الألوان",
        "شريط_تنقل|k|شريط تنقل سفلي", "عنصر_تنقل|k|عنصر تنقل",
        "تنقل|k|انتقال لصفحة", "ارجع|k|رجوع", "حوار|k|حوار",
        "تنبيه|k|تنبيه قصير", "شريحة|k|شريحة", "عنصر_قائمة|k|عنصر قائمة",
        "صلاحية|k|طلب صلاحية", "مسافة|k|مسافة فارغة", "فاصل|k|خط فاصل",
        "نص|f|تحويل لنص", "رقم|f|تحويل لرقم", "طول|f|طول نص أو قائمة",
        "ضيف|f|إضافة لقائمة", "شيل|f|حذف من قائمة", "رتب|f|ترتيب قائمة",
        "اعكس|f|عكس قائمة", "مجموع|f|مجموع أرقام", "متوسط|f|متوسط أرقام",
        "اكبر|f|الأكبر", "اصغر|f|الأصغر", "عشوائي|f|رقم عشوائي",
        "جذر|f|جذر تربيعي", "قوة|f|رفع لقوة", "مطلق|f|قيمة مطلقة",
        "تقريب|f|تقريب رقم", "قسم|f|تقسيم نص", "وصل|f|وصل قائمة بنص",
        "كبير|f|حروف كبيرة", "صغير|f|حروف صغيرة", "قص|f|قص مسافات",
        "يحتوي|f|هل يحتوي", "استبدل|f|استبدال في نص",
        "احفظ|f|حفظ على الجهاز", "اقرا|f|قراءة محفوظ", "شارك|f|مشاركة نص",
        "انسخ|f|نسخ للحافظة", "الصق|f|لصق من الحافظة", "اهتز|f|اهتزاز",
        "اشعار|f|إشعار", "اجلب_رابط|f|جلب من رابط", "طقس|f|حالة الطقس",
        "نص_عرض|f|نص قابل للتحديث", "حدث|f|تحديث نص معروض",
        "حقل_ادخال|f|حقل إدخال", "قيمة_الحقل|f|قيمة حقل الإدخال",
        "مفتاح|f|مفتاح تشغيل", "قيمة_المفتاح|f|قيمة المفتاح",
        "محرر_كود|f|محرر كود", "ترمينال|f|ترمينال شل",
        "نص_المحرر|f|نص المحرر", "عين_نص_المحرر|f|تعيين نص المحرر",
        "خط_المحرر|f|حجم خط المحرر", "شجرة_مشروع|f|شجرة ملفات المشروع",
        "حالة_جيت|f|حالة جيت", "صدر_لبناء_جيت_هاب|f|تصدير لبناء GitHub Actions",
        "متصفح|f|متصفح ويب", "خريطة|f|خريطة", "فيديو|f|مشغل فيديو",
        "رسم_بياني|f|رسم بياني", "لوحة_لعبة|f|لوحة لعبة 2D",
        "معلومات_الجهاز|f|معلومات الجهاز", "تاريخ|f|التاريخ والوقت",
    };

    private static final Pattern SYMBOL_RE = Pattern.compile(
            "(?<![\\p{L}\\p{N}_])(?:متغير|ثابت|دالة|صنف|واجهة|تعداد)\\s+"
                    + "([\\p{L}_][\\p{L}\\p{N}_]*)");

    // ---------- code editor ----------
    public static final class Editor extends LinearLayout {
        final TextView gutter;
        final EditText code;
        final ScrollView codeScroll;
        final TextView diagBar;
        boolean highlighting = false;
        boolean completionEnabled = true;
        boolean diagnosticsEnabled = true;
        boolean suppressPopup = false;
        PopupWindow popup;
        List<String[]> suggestions = new ArrayList<>();
        final Set<Integer> diagLines = new HashSet<>();
        List<String> diagMessages = new ArrayList<>();
        int firstDiagLine = -1;
        final Handler handler = new Handler(Looper.getMainLooper());
        final Runnable diagRunnable = this::runDiagnostics;

        Editor(Context c) {
            super(c);
            setOrientation(VERTICAL);
            setLayoutDirection(View.LAYOUT_DIRECTION_LTR);
            setPadding(dp(c, 6), dp(c, 8), dp(c, 6), dp(c, 6));
            setBackground(rounded(c, dark() ? 0xFF0D0D0D : 0xFFFAFAFA,
                    SahlUI.OUTLINE, 18));

            LinearLayout row = new LinearLayout(c);
            row.setOrientation(HORIZONTAL);

            gutter = new TextView(c);
            gutter.setTypeface(Typeface.MONOSPACE);
            gutter.setTextSize(13);
            gutter.setTextColor(dark() ? 0xFF6E6E6E : 0xFF9A9A9A);
            gutter.setGravity(Gravity.END);
            gutter.setPadding(dp(c, 4), dp(c, 10), dp(c, 8), dp(c, 10));
            gutter.setLineSpacing(0, 1.45f);
            row.addView(gutter, new LayoutParams(dp(c, 52),
                    ViewGroup.LayoutParams.MATCH_PARENT));

            code = new EditText(c);
            code.setTypeface(Typeface.MONOSPACE);
            code.setTextSize(14);
            code.setTextColor(dark() ? 0xFFF2F2F2 : 0xFF111111);
            code.setHintTextColor(dark() ? 0xFF666666 : 0xFFAAAAAA);
            code.setHint("// اكتب كود سهل هنا");
            code.setGravity(Gravity.TOP | Gravity.START);
            code.setLayoutDirection(View.LAYOUT_DIRECTION_LTR);
            code.setTextDirection(View.TEXT_DIRECTION_LTR);
            code.setBackgroundColor(Color.TRANSPARENT);
            code.setPadding(dp(c, 8), dp(c, 10), dp(c, 8), dp(c, 10));
            code.setLineSpacing(0, 1.45f);
            code.setHorizontallyScrolling(true);
            code.setInputType(android.text.InputType.TYPE_CLASS_TEXT
                    | android.text.InputType.TYPE_TEXT_FLAG_MULTI_LINE
                    | android.text.InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
            code.setImeOptions(EditorInfo.IME_FLAG_NO_ENTER_ACTION);

            codeScroll = new ScrollView(c);
            codeScroll.setFillViewport(true);
            codeScroll.addView(code, new ScrollView.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT));
            row.addView(codeScroll, new LayoutParams(0,
                    ViewGroup.LayoutParams.MATCH_PARENT, 1f));
            codeScroll.setOnScrollChangeListener((v, x, y, ox, oy) ->
                    gutter.setScrollY(y));
            addView(row, new LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                    0, 1f));

            diagBar = new TextView(c);
            diagBar.setTextSize(12.5f);
            diagBar.setTypeface(Typeface.MONOSPACE);
            diagBar.setPadding(dp(c, 10), dp(c, 7), dp(c, 10), dp(c, 7));
            diagBar.setTextColor(dark() ? 0xFF9E9E9E : 0xFF666666);
            diagBar.setBackground(rounded(c,
                    dark() ? 0xFF1A1A1A : 0xFFF0F0F0, 0, 12));
            diagBar.setText("التشخيص: الكود سليم");
            diagBar.setOnClickListener(v -> jumpToFirstDiagnostic());
            LayoutParams dpBar = new LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT);
            dpBar.topMargin = dp(c, 6);
            addView(diagBar, dpBar);

            code.addTextChangedListener(new TextWatcher() {
                public void beforeTextChanged(CharSequence s, int a, int b, int cc) {}
                public void onTextChanged(CharSequence s, int a, int b, int cc) {}
                public void afterTextChanged(Editable s) {
                    updateGutter();
                    if (!highlighting) {
                        highlighting = true;
                        highlight(s);
                        highlighting = false;
                    }
                    handler.removeCallbacks(diagRunnable);
                    handler.postDelayed(diagRunnable, 500);
                    if (!suppressPopup) maybeShowCompletion();
                }
            });
            updateGutter();
            handler.postDelayed(diagRunnable, 300);
        }

        void updateGutter() {
            int lines = 1;
            CharSequence t = code.getText();
            for (int i = 0; i < t.length(); i++) if (t.charAt(i) == '\n') lines++;
            StringBuilder sb = new StringBuilder();
            List<int[]> marks = new ArrayList<>();
            for (int i = 1; i <= lines; i++) {
                if (i > 1) sb.append('\n');
                int start = sb.length();
                sb.append(i);
                if (diagLines.contains(i)) {
                    sb.append(" !");
                    marks.add(new int[]{start, sb.length()});
                }
            }
            android.text.SpannableString span =
                    new android.text.SpannableString(sb.toString());
            for (int[] m : marks)
                span.setSpan(new ForegroundColorSpan(0xFFD32F2F), m[0], m[1],
                        Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
            gutter.setText(span);
        }

        void highlight(Editable s) {
            Object[] spans = s.getSpans(0, s.length(), Object.class);
            for (Object sp : spans) {
                if (sp instanceof ForegroundColorSpan || sp instanceof StyleSpan
                        || sp instanceof UnderlineSpan)
                    s.removeSpan(sp);
            }
            String text = s.toString();
            boolean d = dark();
            int kw = d ? 0xFFFFFFFF : 0xFF000000;
            int str = d ? 0xFFBDBDBD : 0xFF555555;
            int num = d ? 0xFF9E9E9E : 0xFF777777;
            int com = d ? 0xFF616161 : 0xFFB0B0B0;
            int fn = d ? 0xFFE0E0E0 : 0xFF333333;
            // comments first, then strings, numbers, keywords, calls
            apply(s, text, Pattern.compile("#[^\\n]*|//[^\\n]*"), com, false);
            apply(s, text, Pattern.compile("\"([^\"\\\\]|\\\\.)*\"|'([^'\\\\]|\\\\.)*'"),
                    str, false);
            apply(s, text, Pattern.compile("\\b\\d+(\\.\\d+)?\\b"), num, false);
            apply(s, text, Pattern.compile(
                    "(?<![\\p{L}\\p{N}_])(متغير|ثابت|دالة|لو|ولا|طالما|كرر|من|الى|إلى|في|رجع|اطبع|صنف|حاول|امسك|اخيرا|ارمي|استورد|تطبيق|بطاقة|صف|عمود|زر|ايقونة|عنوان|وصف|صفحة|شريط_تنقل|عنصر_تنقل|تنقل|ارجع|حوار|تأكيد|شيت|تنبيه|سمة|حرك|صلاحية|صح|غلط|فاضي|و|او|مش|اقطع|كمل|مسافة|متحرك|شريحة|فاصل|شارة|بحث|درج|تبويبات|عنصر_قائمة|محرر_كود|ترمينال|let|var|const|fun|function|if|else|while|for|return|class|try|catch|finally|throw|import|print|true|false|null|new|public|private|static|void|int|String)(?![\\p{L}\\p{N}_])"),
                    kw, true);
            apply(s, text, Pattern.compile("[\\p{L}_][\\p{L}\\p{N}_]*(?=\\s*\\()"),
                    fn, true);
        }

        private void apply(Editable s, String text, Pattern p, int color, boolean bold) {
            Matcher m = p.matcher(text);
            while (m.find()) {
                s.setSpan(new ForegroundColorSpan(color), m.start(), m.end(),
                        Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
                if (bold) s.setSpan(new StyleSpan(Typeface.BOLD), m.start(), m.end(),
                        Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
            }
        }

        // ----- LSP-like completion -----
        String prefixAtCursor() {
            int cur = code.getSelectionStart();
            if (cur <= 0) return "";
            CharSequence t = code.getText();
            int i = cur;
            while (i > 0) {
                char ch = t.charAt(i - 1);
                if (Character.isLetterOrDigit(ch) || ch == '_') i--;
                else break;
            }
            return t.subSequence(i, cur).toString();
        }

        List<String[]> completionCandidates(String prefix, boolean force) {
            List<String[]> out = new ArrayList<>();
            Set<String> seen = new HashSet<>();
            // document symbols first (variables/functions defined in file)
            Matcher m = SYMBOL_RE.matcher(code.getText().toString());
            while (m.find()) {
                String name = m.group(1);
                if (seen.add(name) && (prefix.isEmpty()
                        || name.startsWith(prefix)) && !name.equals(prefix))
                    out.add(new String[]{name, "v", "معرف في الملف"});
            }
            for (String entry : COMPLETIONS) {
                String[] parts = entry.split("\\|", 3);
                if (!seen.add(parts[0])) continue;
                if (prefix.isEmpty() || parts[0].startsWith(prefix)) {
                    if (!force && parts[0].equals(prefix)) continue;
                    out.add(parts);
                }
                if (out.size() >= 30) break;
            }
            return out;
        }

        void maybeShowCompletion() {
            if (!completionEnabled) { dismissPopup(); return; }
            String prefix = prefixAtCursor();
            if (prefix.length() < 2) { dismissPopup(); return; }
            showCompletion(false);
        }

        void showCompletion(boolean force) {
            String prefix = prefixAtCursor();
            suggestions = completionCandidates(prefix, force);
            if (suggestions.isEmpty()) { dismissPopup(); return; }
            Context c = getContext();
            List<String> labels = new ArrayList<>();
            for (String[] s : suggestions)
                labels.add(s[0] + "  —  " + s[2]);
            ListView list = new ListView(c);
            list.setBackground(rounded(c, dark() ? 0xFF161616 : 0xFFFFFFFF,
                    SahlUI.OUTLINE, 14));
            list.setDividerHeight(0);
            ArrayAdapter<String> adapter = new ArrayAdapter<String>(c,
                    android.R.layout.simple_list_item_1, labels) {
                @Override
                public View getView(int pos, View convert, ViewGroup parent) {
                    TextView tv = (TextView) super.getView(pos, convert, parent);
                    tv.setTextColor(dark() ? 0xFFF2F2F2 : 0xFF111111);
                    tv.setTextSize(14);
                    tv.setTypeface(Typeface.MONOSPACE);
                    tv.setPadding(dp(c, 14), dp(c, 10), dp(c, 14), dp(c, 10));
                    return tv;
                }
            };
            list.setAdapter(adapter);
            list.setOnItemClickListener((parent, row, pos, id) ->
                    insertCompletion(suggestions.get(pos)));
            int width = Math.max(dp(c, 240), getWidth() - dp(c, 24));
            int height = Math.min(dp(c, 264),
                    dp(c, 48) * Math.min(6, suggestions.size()) + dp(c, 8));
            if (popup == null) {
                popup = new PopupWindow(list, width, height, false);
                popup.setOutsideTouchable(true);
                popup.setElevation(dp(c, 8));
            } else {
                popup.setContentView(list);
                popup.setWidth(width);
                popup.setHeight(height);
            }
            if (popup.isShowing()) popup.update();
            else if (isAttachedToWindow())
                popup.showAsDropDown(this, dp(c, 8), dp(c, 4));
        }

        void dismissPopup() {
            if (popup != null && popup.isShowing()) popup.dismiss();
        }

        void insertCompletion(String[] item) {
            String prefix = prefixAtCursor();
            int cur = code.getSelectionStart();
            int start = cur - prefix.length();
            String insert = item[0];
            int cursorAfter;
            if (item[1].equals("f")) {
                insert += "()";
                cursorAfter = start + item[0].length() + 1;
            } else if (item[1].equals("k")) {
                insert += " ";
                cursorAfter = start + insert.length();
            } else {
                cursorAfter = start + insert.length();
            }
            suppressPopup = true;
            code.getText().replace(start, cur, insert);
            code.setSelection(Math.min(cursorAfter, code.getText().length()));
            suppressPopup = false;
            dismissPopup();
            code.requestFocus();
        }

        // ----- inline diagnostics -----
        void runDiagnostics() {
            diagMessages = diagnosticsEnabled
                    ? analyze(code.getText().toString())
                    : new ArrayList<>();
            diagLines.clear();
            firstDiagLine = -1;
            for (String msg : diagMessages) {
                int line = diagLineOf(msg);
                if (line > 0) {
                    diagLines.add(line);
                    if (firstDiagLine < 0) firstDiagLine = line;
                }
            }
            updateGutter();
            // underline offending lines
            Editable s = code.getText();
            for (Object sp : s.getSpans(0, s.length(), UnderlineSpan.class))
                s.removeSpan(sp);
            String[] lines = s.toString().split("\n", -1);
            int offset = 0;
            for (int i = 0; i < lines.length; i++) {
                if (diagLines.contains(i + 1) && lines[i].trim().length() > 0) {
                    int lead = lines[i].length()
                            - lines[i].replaceFirst("^\\s+", "").length();
                    s.setSpan(new UnderlineSpan(), offset + lead,
                            offset + lines[i].length(),
                            Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
                    s.setSpan(new ForegroundColorSpan(0xFFD32F2F),
                            offset + lead, offset + lines[i].length(),
                            Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
                }
                offset += lines[i].length() + 1;
            }
            if (!diagnosticsEnabled) {
                diagBar.setText("التشخيص: مقفول من الإعدادات");
                diagBar.setTextColor(dark() ? 0xFF9E9E9E : 0xFF666666);
            } else if (diagMessages.isEmpty()) {
                diagBar.setText("التشخيص: مفيش مشاكل — الكود سليم");
                diagBar.setTextColor(dark() ? 0xFF9E9E9E : 0xFF666666);
            } else {
                diagBar.setText("التشخيص: " + diagMessages.size()
                        + " مشكلة — " + diagMessages.get(0)
                        + " (دوس للقفز)");
                diagBar.setTextColor(0xFFD32F2F);
            }
        }

        void jumpToFirstDiagnostic() {
            if (firstDiagLine < 1) return;
            String[] lines = code.getText().toString().split("\n", -1);
            int offset = 0;
            for (int i = 0; i < Math.min(firstDiagLine - 1, lines.length); i++)
                offset += lines[i].length() + 1;
            code.requestFocus();
            code.setSelection(Math.min(offset, code.getText().length()));
        }

        String diagnosticsSummary() {
            List<String> msgs = analyze(code.getText().toString());
            if (msgs.isEmpty()) return "مفيش مشاكل — الكود سليم";
            StringBuilder sb = new StringBuilder();
            sb.append(msgs.size()).append(" مشكلة:\n");
            for (String m : msgs) sb.append("• ").append(m).append('\n');
            return sb.toString().trim();
        }
    }

    private static int diagLineOf(String msg) {
        // messages start with "سطر N: ..."
        try {
            int colon = msg.indexOf(':');
            String head = msg.substring(0, colon).trim();
            return Integer.parseInt(head.replaceAll("[^0-9]", ""));
        } catch (Exception e) {
            return -1;
        }
    }

    /** Static analysis shared by the inline bar and تشخيص_المحرر. */
    static List<String> analyze(String text) {
        List<String> out = new ArrayList<>();
        String[] lines = text.split("\n", -1);
        // stack entries: {char, line}
        List<int[]> stack = new ArrayList<>();
        Set<String> declared = new HashSet<>();
        for (int li = 0; li < lines.length; li++) {
            String line = lines[li];
            int lineNo = li + 1;
            // duplicate declarations
            Matcher dm = Pattern.compile(
                    "^\\s*(?:متغير|ثابت)\\s+([\\p{L}_][\\p{L}\\p{N}_]*)")
                    .matcher(line);
            if (dm.find() && !declared.add(dm.group(1)))
                out.add("سطر " + lineNo + ": المتغير «" + dm.group(1)
                        + "» معرف قبل كده");
            boolean inStr = false;
            char quote = 0;
            for (int i = 0; i < line.length(); i++) {
                char ch = line.charAt(i);
                if (inStr) {
                    if (ch == '\\') { i++; continue; }
                    if (ch == quote) inStr = false;
                    continue;
                }
                if (ch == '"' || ch == '\'') { inStr = true; quote = ch; continue; }
                if (ch == '#') break;
                if (ch == '/' && i + 1 < line.length()
                        && line.charAt(i + 1) == '/') break;
                if (ch == '{' || ch == '(' || ch == '[') {
                    stack.add(new int[]{ch, lineNo});
                } else if (ch == '}' || ch == ')' || ch == ']') {
                    char want = ch == '}' ? '{' : ch == ')' ? '(' : '[';
                    if (stack.isEmpty()
                            || stack.get(stack.size() - 1)[0] != want) {
                        out.add("سطر " + lineNo + ": قوس «" + ch
                                + "» مالوش قوس فتح مقابل");
                    } else {
                        stack.remove(stack.size() - 1);
                    }
                }
            }
            if (inStr)
                out.add("سطر " + lineNo + ": نص مش مقفول بعلامة تنصيص");
            if (line.length() > 140)
                out.add("سطر " + lineNo + ": السطر طويل قوي ("
                        + line.length() + " حرف)");
        }
        for (int[] open : stack) {
            out.add("سطر " + open[1] + ": قوس «" + (char) open[0]
                    + "» مش مقفول");
            if (out.size() >= 12) break;
        }
        return out.size() > 12 ? out.subList(0, 12) : out;
    }

    /** محرر_كود("كود ابتدائي"): محرر احترافي بأرقام أسطر وتلوين وإكمال وتشخيص. */
    public static Editor editor(ViewGroup parent, Object initialCode) {
        Context c = parent.getContext();
        Editor e = new Editor(c);
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(c, 420));
        p.topMargin = dp(c, 12);
        parent.addView(e, p);
        lastEditor = e;
        if (initialCode != null && !SahlRT.text(initialCode).isEmpty()) {
            e.suppressPopup = true;
            e.code.setText(SahlRT.text(initialCode));
            e.suppressPopup = false;
        }
        return e;
    }

    public static Object editorText(Object view) {
        return view instanceof Editor ? ((Editor) view).code.getText().toString() : "";
    }

    public static Object setEditorText(Object view, Object text) {
        if (view instanceof Editor) {
            Editor e = (Editor) view;
            e.post(() -> {
                e.suppressPopup = true;
                e.code.setText(SahlRT.text(text));
                e.suppressPopup = false;
                e.dismissPopup();
            });
        }
        return text;
    }

    public static Object editorFontSize(Object view, Object size) {
        if (view instanceof Editor) {
            float s = size instanceof Number ? (float) SahlRT.num(size) : 14f;
            Editor e = (Editor) view;
            e.post(() -> {
                e.code.setTextSize(s);
                e.gutter.setTextSize(Math.max(10f, s - 1f));
            });
        }
        return size;
    }

    /** خط_وجه_المحرر(محرر، "mono"|"sans"|"serif") */
    public static Object editorFontFamily(Object view, Object family) {
        if (view instanceof Editor) {
            Editor e = (Editor) view;
            String f = SahlRT.text(family);
            Typeface tf = f.equals("sans") || f.equals("عادي")
                    ? Typeface.SANS_SERIF
                    : f.equals("serif") || f.equals("كلاسيك")
                    ? Typeface.SERIF : Typeface.MONOSPACE;
            e.post(() -> {
                e.code.setTypeface(tf);
                e.gutter.setTypeface(tf);
            });
        }
        return family;
    }

    public static Object editorLineNumbers(Object view, Object show) {
        if (view instanceof Editor) {
            Editor e = (Editor) view;
            boolean v = SahlRT.truthy(show);
            e.post(() -> e.gutter.setVisibility(v ? View.VISIBLE : View.GONE));
        }
        return show;
    }

    /** اظهر_الاكمال(محرر): فتح قائمة الإكمال دلوقتي. */
    public static Object showCompletion(Object view) {
        if (view instanceof Editor) {
            Editor e = (Editor) view;
            e.post(() -> {
                e.code.requestFocus();
                e.showCompletion(true);
            });
        }
        return null;
    }

    /** اكمال_تلقائي(محرر، صح/غلط) */
    public static Object setCompletionEnabled(Object view, Object enabled) {
        if (view instanceof Editor) {
            Editor e = (Editor) view;
            boolean v = SahlRT.truthy(enabled);
            e.post(() -> {
                e.completionEnabled = v;
                if (!v) e.dismissPopup();
            });
        }
        return enabled;
    }

    /** تشخيص_تلقائي(محرر، صح/غلط) */
    public static Object setDiagnosticsEnabled(Object view, Object enabled) {
        if (view instanceof Editor) {
            Editor e = (Editor) view;
            boolean v = SahlRT.truthy(enabled);
            e.post(() -> {
                e.diagnosticsEnabled = v;
                e.runDiagnostics();
            });
        }
        return enabled;
    }

    /** تشخيص_المحرر(محرر): ملخص المشاكل كنص. */
    public static Object editorDiagnostics(Object view) {
        if (view instanceof Editor) {
            Editor e = (Editor) view;
            e.post(e::runDiagnostics);
            return e.diagnosticsSummary();
        }
        return "";
    }

    // ---------- project tree (real files in app storage) ----------
    private static String currentProjectFile = "src/main.sahl";
    private static Editor lastEditor;

    static File projectDir(Context c) {
        File dir = new File(c.getFilesDir(), "projects/مشروعي");
        if (!new File(dir, "src/main.sahl").exists()) seedProject(dir);
        return dir;
    }

    private static void writeFile(File f, String text) {
        try {
            if (f.getParentFile() != null) f.getParentFile().mkdirs();
            FileOutputStream out = new FileOutputStream(f);
            out.write(text.getBytes("UTF-8"));
            out.close();
        } catch (Exception ignored) {}
    }

    private static String readFile(File f) {
        try {
            ByteArrayOutputStream buf = new ByteArrayOutputStream();
            FileInputStream in = new FileInputStream(f);
            byte[] chunk = new byte[4096];
            int n;
            while ((n = in.read(chunk)) > 0) buf.write(chunk, 0, n);
            in.close();
            return buf.toString("UTF-8");
        } catch (Exception e) {
            return "";
        }
    }

    private static void seedProject(File dir) {
        writeFile(new File(dir, "src/main.sahl"),
                "# مشروعي — تطبيق سهل\n"
                + "استورد \"screens/home.sahl\"\n\n"
                + "تطبيق \"مشروعي\" {\n"
                + "    سمة \"mono-light\"\n"
                + "    صفحة \"الرئيسية\" ايقونة \"home\" {\n"
                + "        شاشة_الرئيسية()\n"
                + "    }\n"
                + "}\n");
        writeFile(new File(dir, "src/screens/home.sahl"),
                "# الشاشة الرئيسية\n"
                + "دالة شاشة_الرئيسية() {\n"
                + "    بطاقة {\n"
                + "        عنوان \"أهلا بيك في مشروعي\"\n"
                + "        وصف \"عدّل الملف ده من شجرة المشروع في الاستوديو\"\n"
                + "        زر \"ابدأ\" ايقونة \"play_arrow\" {\n"
                + "            تنبيه \"بدأنا\"\n"
                + "        }\n"
                + "    }\n"
                + "}\n");
        writeFile(new File(dir, "src/state.sahl"),
                "# حالة التطبيق\nمتغير العداد = 0\nمتغير اسم_المستخدم = \"مصطفى\"\n");
        writeFile(new File(dir, "sahl.json"),
                "{\"name\": \"مشروعي\", \"package\": \"com.mostafa.myapp\", "
                + "\"entry\": \"src/main.sahl\", \"theme\": \"mono-light\", "
                + "\"version\": \"1.0.0\"}\n");
        writeFile(new File(dir, "README.md"),
                "# مشروعي\n\nتطبيق مكتوب بلغة سهل. البناء على GitHub Actions: "
                + "ارفع المشروع وفعّل Actions وهيتبني APK ويظهر في Artifacts.\n");
    }

    private static void collectFiles(File root, File dir, int depth,
            Set<String> collapsed, List<Object[]> out) {
        File[] kids = dir.listFiles();
        if (kids == null) return;
        Arrays.sort(kids, (a, b) -> {
            if (a.isDirectory() != b.isDirectory())
                return a.isDirectory() ? -1 : 1;
            return a.getName().compareToIgnoreCase(b.getName());
        });
        for (File kid : kids) {
            if (kid.getName().equals(".git")) continue;
            String rel = root.toURI().relativize(kid.toURI()).getPath();
            if (rel.endsWith("/")) rel = rel.substring(0, rel.length() - 1);
            out.add(new Object[]{kid, rel, depth});
            if (kid.isDirectory() && !collapsed.contains(rel))
                collectFiles(root, kid, depth + 1, collapsed, out);
        }
    }

    /** شجرة_مشروع(محرر، دالة(مسار)): شجرة ملفات حقيقية، دوس ملف يفتح في المحرر. */
    public static LinearLayout projectTree(ViewGroup parent, Object editorView,
            Object onOpen) {
        if (!(editorView instanceof Editor)) editorView = lastEditor;
        final Object editorRef = editorView;
        Context c = parent.getContext();
        File root = projectDir(c);
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(c, 10), dp(c, 10), dp(c, 10), dp(c, 10));
        box.setBackground(rounded(c, dark() ? 0xFF0D0D0D : 0xFFFAFAFA,
                SahlUI.OUTLINE, 18));

        LinearLayout header = new LinearLayout(c);
        header.setOrientation(LinearLayout.HORIZONTAL);
        header.setGravity(Gravity.CENTER_VERTICAL);
        TextView title = new TextView(c);
        title.setText("مشروعي/");
        title.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        title.setTextSize(14);
        title.setTextColor(dark() ? 0xFFF2F2F2 : 0xFF111111);
        header.addView(title, new LinearLayout.LayoutParams(0,
                ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        Button newFile = smallButton(c, "ملف جديد");
        Button refresh = smallButton(c, "حدث");
        header.addView(newFile);
        header.addView(refresh);
        box.addView(header);

        ListView list = new ListView(c);
        list.setDividerHeight(0);
        box.addView(list, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(c, 300)));

        Set<String> collapsed = new HashSet<>();
        List<Object[]> entries = new ArrayList<>();
        Runnable rebuild = () -> {
            entries.clear();
            collectFiles(root, root, 0, collapsed, entries);
            List<String> labels = new ArrayList<>();
            for (Object[] e : entries) {
                File f = (File) e[0];
                int depth = (Integer) e[2];
                StringBuilder sb = new StringBuilder();
                for (int i = 0; i < depth; i++) sb.append("    ");
                sb.append(f.isDirectory()
                        ? (collapsed.contains(e[1]) ? "▸ " : "▾ ")
                                + f.getName() + "/"
                        : "  " + f.getName());
                if (e[1].equals(currentProjectFile)) sb.append("  ●");
                labels.add(sb.toString());
            }
            list.setAdapter(new ArrayAdapter<String>(c,
                    android.R.layout.simple_list_item_1, labels) {
                @Override
                public View getView(int pos, View convert, ViewGroup p) {
                    TextView tv = (TextView) super.getView(pos, convert, p);
                    tv.setTextColor(dark() ? 0xFFF2F2F2 : 0xFF111111);
                    tv.setTextSize(13.5f);
                    tv.setTypeface(Typeface.MONOSPACE);
                    tv.setPadding(dp(c, 10), dp(c, 9), dp(c, 10), dp(c, 9));
                    return tv;
                }
            });
        };
        rebuild.run();
        refresh.setOnClickListener(v -> rebuild.run());
        list.setOnItemClickListener((p, row, pos, id) -> {
            Object[] e = entries.get(pos);
            File f = (File) e[0];
            String rel = (String) e[1];
            if (f.isDirectory()) {
                if (!collapsed.remove(rel)) collapsed.add(rel);
                rebuild.run();
                return;
            }
            currentProjectFile = rel;
            if (editorRef instanceof Editor) {
                Editor ed = (Editor) editorRef;
                ed.suppressPopup = true;
                ed.code.setText(readFile(f));
                ed.suppressPopup = false;
                ed.dismissPopup();
            }
            rebuild.run();
            Toast.makeText(c, "اتفتح " + rel, Toast.LENGTH_SHORT).show();
            if (onOpen instanceof SahlRT.SahlFn) {
                try { SahlRT.callFn(onOpen, rel); }
                catch (Throwable ignored) {}
            }
        });
        newFile.setOnClickListener(v -> {
            EditText input = new EditText(c);
            input.setHint("screens/profile.sahl");
            input.setSingleLine(true);
            new AlertDialog.Builder(c)
                    .setTitle("ملف جديد جوه src/")
                    .setView(input)
                    .setPositiveButton("انشئ وافتح", (d, w) -> {
                        String name = input.getText().toString().trim()
                                .replace("..", "");
                        if (name.isEmpty()) return;
                        if (!name.contains(".")) name += ".sahl";
                        File f = new File(root, "src/" + name);
                        if (!f.exists())
                            writeFile(f, "# " + name + "\n");
                        currentProjectFile = "src/" + name;
                        if (editorRef instanceof Editor) {
                            Editor ed = (Editor) editorRef;
                            ed.suppressPopup = true;
                            ed.code.setText(readFile(f));
                            ed.suppressPopup = false;
                        }
                        rebuild.run();
                        if (onOpen instanceof SahlRT.SahlFn) {
                            try { SahlRT.callFn(onOpen, currentProjectFile); }
                            catch (Throwable ignored) {}
                        }
                    })
                    .setNegativeButton("إلغاء", null)
                    .show();
        });

        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.topMargin = dp(c, 12);
        parent.addView(box, lp);
        return box;
    }

    private static Button smallButton(Context c, String text) {
        Button b = new Button(c);
        b.setText(text);
        b.setAllCaps(false);
        b.setTextSize(13);
        b.setTextColor(dark() ? 0xFF000000 : 0xFFFFFFFF);
        b.setBackground(rounded(c, dark() ? 0xFFFFFFFF : 0xFF111111, 0, 999));
        b.setMinHeight(dp(c, 40));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.setMarginStart(dp(c, 8));
        b.setLayoutParams(lp);
        return b;
    }

    /** احفظ_في_المشروع(محرر): حفظ نص المحرر في الملف المفتوح من الشجرة. */
    public static Object saveToProject(Object editorView) {
        Activity a = SahlRT.activity;
        if (a == null || !(editorView instanceof Editor)) return "";
        File f = new File(projectDir(a), currentProjectFile);
        writeFile(f, ((Editor) editorView).code.getText().toString());
        return currentProjectFile;
    }

    /** الملف_المفتوح(): مسار آخر ملف اتفتح من شجرة المشروع. */
    public static Object currentProjectFile() {
        return currentProjectFile;
    }

    // ---------- git (pure Java over a real .git skeleton) ----------
    private static Map<String, String> snapshotMap(File root) {
        Map<String, String> map = new HashMap<>();
        List<Object[]> entries = new ArrayList<>();
        collectFiles(root, root, 0, new HashSet<>(), entries);
        for (Object[] e : entries) {
            File f = (File) e[0];
            if (f.isFile())
                map.put((String) e[1], f.length() + ":" + f.lastModified());
        }
        return map;
    }

    private static void writeSnapshot(File root) {
        StringBuilder sb = new StringBuilder();
        for (Map.Entry<String, String> e : snapshotMap(root).entrySet())
            sb.append(e.getKey()).append('=').append(e.getValue()).append('\n');
        writeFile(new File(root, ".git/sahl-snapshot"), sb.toString());
    }

    /** هيئ_جيت(): إنشاء .git حقيقي (HEAD/config/objects/refs) + لقطة أولى. */
    public static Object gitInit() {
        Activity a = SahlRT.activity;
        if (a == null) return "مفيش نشاط متاح";
        File root = projectDir(a);
        File git = new File(root, ".git");
        if (new File(git, "HEAD").exists())
            return "جيت مهيأ أصلاً في مشروعي/ — " + gitStatus();
        new File(git, "objects").mkdirs();
        new File(git, "refs/heads").mkdirs();
        new File(git, "refs/tags").mkdirs();
        writeFile(new File(git, "HEAD"), "ref: refs/heads/main\n");
        writeFile(new File(git, "config"),
                "[core]\n\trepositoryformatversion = 0\n\tbare = false\n");
        writeFile(new File(git, "description"), "مشروع سهل\n");
        writeSnapshot(root);
        return "اتهيأ جيت في مشروعي/ على فرع main واتاخدت لقطة أولى.\n"
                + "ملحوظة صريحة: أندرويد مفيهوش أمر git، فالاستوديو بيقرا "
                + "وبيكتب .git بنفسه؛ الرفع والدمج بيتموا من GitHub أو كمبيوتر.";
    }

    /** لقطة_جيت(): تسجيل حالة الملفات الحالية كمرجع للمقارنة. */
    public static Object gitSnapshot() {
        Activity a = SahlRT.activity;
        if (a == null) return "مفيش نشاط متاح";
        File root = projectDir(a);
        if (!new File(root, ".git/HEAD").exists()) return gitInit();
        writeSnapshot(root);
        return "اتاخدت لقطة جديدة لـ " + snapshotMap(root).size() + " ملف";
    }

    /** حالة_جيت(): الفرع + الملفات المتغيرة/الجديدة من آخر لقطة. */
    public static Object gitStatus() {
        Activity a = SahlRT.activity;
        if (a == null) return "مفيش نشاط متاح";
        File root = projectDir(a);
        File head = new File(root, ".git/HEAD");
        if (!head.exists())
            return "مشروعي/ لسه مش مستودع جيت.\n"
                    + "دوس «هيئ جيت» وهنعمل .git حقيقي على فرع main.";
        String branch = readFile(head).trim()
                .replace("ref: refs/heads/", "");
        Map<String, String> now = snapshotMap(root);
        Map<String, String> snap = new HashMap<>();
        for (String line : readFile(new File(root, ".git/sahl-snapshot"))
                .split("\n")) {
            int eq = line.indexOf('=');
            if (eq > 0) snap.put(line.substring(0, eq), line.substring(eq + 1));
        }
        StringBuilder sb = new StringBuilder();
        sb.append("الفرع: ").append(branch).append('\n');
        sb.append("الملفات: ").append(now.size()).append('\n');
        int changed = 0;
        for (Map.Entry<String, String> e : now.entrySet()) {
            if (!snap.containsKey(e.getKey())) {
                sb.append("جديد: ").append(e.getKey()).append('\n');
                changed++;
            } else if (!snap.get(e.getKey()).equals(e.getValue())) {
                sb.append("متغير: ").append(e.getKey()).append('\n');
                changed++;
            }
        }
        for (String path : snap.keySet()) {
            if (!now.containsKey(path)) {
                sb.append("محذوف: ").append(path).append('\n');
                changed++;
            }
        }
        if (changed == 0) sb.append("نضيف — مفيش تغييرات من آخر لقطة\n");
        sb.append("(الحالة محسوبة محلياً من .git؛ مفيش أمر git على أندرويد)");
        return sb.toString();
    }

    // ---------- GitHub Actions export (zip via SAF) ----------
    private static final int REQ_EXPORT = 7207;
    private static byte[] pendingExportZip;

    private static final String WORKFLOW_YML =
            "name: Build Sahl APK\n"
            + "on: [push, workflow_dispatch]\n"
            + "jobs:\n"
            + "  build:\n"
            + "    runs-on: ubuntu-latest\n"
            + "    steps:\n"
            + "      - uses: actions/checkout@v4\n"
            + "      - name: Checkout Sahl compiler\n"
            + "        uses: actions/checkout@v4\n"
            + "        with:\n"
            + "          repository: sasahussein01/sahl-language\n"
            + "          path: .sahl-compiler\n"
            + "      - uses: actions/setup-java@v4\n"
            + "        with: { distribution: temurin, java-version: '17' }\n"
            + "      - name: Install Android SDK packages\n"
            + "        run: |\n"
            + "          yes | $ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager --licenses > /dev/null || true\n"
            + "          $ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager \"platforms;android-34\" \"build-tools;34.0.0\"\n"
            + "      - name: Build APK with Sahl compiler\n"
            + "        run: python3 .sahl-compiler/sahlc.py build . -o app.apk\n"
            + "      - uses: actions/upload-artifact@v4\n"
            + "        with: { name: sahl-app-apk, path: app.apk }\n";

    /**
     * صدر_لبناء_جيت_هاب(محرر، اسم_المشروع): يكتب المشروع كامل مع
     * .github/workflows/build.yml ويحفظه zip من منتقي ملفات النظام،
     * جاهز للرفع على GitHub وبناء APK على Actions.
     */
    public static Object exportForGitHub(Object editorView, Object name) {
        Activity a = SahlRT.activity;
        if (a == null) return false;
        String projectName = SahlRT.text(name).trim();
        if (projectName.isEmpty()) projectName = "مشروعي";
        File root = projectDir(a);
        if (editorView instanceof Editor) {
            writeFile(new File(root, currentProjectFile),
                    ((Editor) editorView).code.getText().toString());
        }
        writeFile(new File(root, ".github/workflows/build.yml"), WORKFLOW_YML);
        try {
            ByteArrayOutputStream buf = new ByteArrayOutputStream();
            ZipOutputStream zip = new ZipOutputStream(buf);
            List<Object[]> entries = new ArrayList<>();
            collectFiles(root, root, 0, new HashSet<>(), entries);
            // collectFiles skips .git but keeps .github; add workflow first
            Set<String> added = new HashSet<>();
            for (Object[] e : entries) {
                File f = (File) e[0];
                String rel = (String) e[1];
                if (!f.isFile() || !added.add(rel)) continue;
                zip.putNextEntry(new ZipEntry(rel));
                zip.write(readFile(f).getBytes("UTF-8"));
                zip.closeEntry();
            }
            if (added.add(".github/workflows/build.yml")) {
                zip.putNextEntry(new ZipEntry(".github/workflows/build.yml"));
                zip.write(WORKFLOW_YML.getBytes("UTF-8"));
                zip.closeEntry();
            }
            zip.close();
            pendingExportZip = buf.toByteArray();
        } catch (Exception e) {
            return false;
        }
        Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("application/zip");
        i.putExtra(Intent.EXTRA_TITLE, projectName + "-github.zip");
        try {
            a.startActivityForResult(i, REQ_EXPORT);
            return true;
        } catch (Exception e) {
            pendingExportZip = null;
            return false;
        }
    }

    /** بيتنادى من SahlAndroid.handleActivityResult لطلب التصدير. */
    public static boolean handleActivityResult(Activity act, int requestCode,
            int resultCode, Intent data) {
        if (requestCode != REQ_EXPORT) return false;
        byte[] zip = pendingExportZip;
        pendingExportZip = null;
        if (resultCode == Activity.RESULT_OK && data != null
                && data.getData() != null && zip != null) {
            try {
                OutputStream out = act.getContentResolver()
                        .openOutputStream(data.getData());
                if (out != null) {
                    out.write(zip);
                    out.close();
                    Toast.makeText(act,
                            "اتحفظ المشروع zip — ارفعه على GitHub وفعّل Actions",
                            Toast.LENGTH_LONG).show();
                }
            } catch (Exception e) {
                Toast.makeText(act, "فشل حفظ zip: " + e.getMessage(),
                        Toast.LENGTH_LONG).show();
            }
        }
        return true;
    }

    // ---------- terminal with tabs ----------
    static final class Session extends LinearLayout {
        final TextView output;
        final ScrollView scroll;
        final EditText input;
        final List<String> history = new ArrayList<>();
        File cwd;
        int histIdx = -1;

        Session(Context c, int number) {
            super(c);
            setOrientation(VERTICAL);
            setLayoutDirection(View.LAYOUT_DIRECTION_LTR);
            cwd = projectDir(c);

            output = new TextView(c);
            output.setTypeface(Typeface.MONOSPACE);
            output.setTextSize(13.5f);
            output.setTextColor(0xFFF5F5F5);
            output.setLineSpacing(0, 1.4f);
            output.setTextDirection(View.TEXT_DIRECTION_LTR);
            output.setText("Sahl Terminal " + number
                    + " — شل أندرويد حقيقي (بدون روت)\n"
                    + "المجلد الحالي: مشروعي/ — اكتب help للأوامر\n"
                    + prompt());
            scroll = new ScrollView(c);
            scroll.addView(output, new ScrollView.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT));
            addView(scroll, new LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                    dp(c, 230)));

            LinearLayout row = new LinearLayout(c);
            row.setOrientation(HORIZONTAL);
            row.setGravity(Gravity.CENTER_VERTICAL);
            TextView dollar = new TextView(c);
            dollar.setText("$ ");
            dollar.setTypeface(Typeface.MONOSPACE);
            dollar.setTextSize(15);
            dollar.setTextColor(0xFFFFFFFF);
            row.addView(dollar);
            input = new EditText(c);
            input.setTypeface(Typeface.MONOSPACE);
            input.setTextSize(14);
            input.setTextColor(0xFFFFFFFF);
            input.setHintTextColor(0xFF888888);
            input.setHint("ls -la");
            input.setBackgroundColor(Color.TRANSPARENT);
            input.setSingleLine(true);
            input.setLayoutDirection(View.LAYOUT_DIRECTION_LTR);
            input.setTextDirection(View.TEXT_DIRECTION_LTR);
            input.setImeOptions(EditorInfo.IME_ACTION_GO);
            row.addView(input, new LayoutParams(0,
                    ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
            Button run = new Button(c);
            run.setText("نفذ");
            run.setAllCaps(false);
            run.setTextColor(0xFF000000);
            run.setBackground(rounded(c, 0xFFFFFFFF, 0, 999));
            run.setMinHeight(dp(c, 44));
            row.addView(run, new LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT));
            LayoutParams rp = new LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT);
            rp.topMargin = dp(c, 8);
            addView(row, rp);

            Runnable go = () -> {
                String cmd = input.getText().toString().trim();
                input.setText("");
                if (!cmd.isEmpty()) exec(cmd);
            };
            run.setOnClickListener(v -> go.run());
            input.setOnEditorActionListener((v, id, ev) -> { go.run(); return true; });
        }

        String prompt() {
            return "sahl@android:" + cwd.getName() + "$ ";
        }

        void append(String s) {
            post(() -> {
                output.append(s);
                scroll.post(() -> scroll.fullScroll(View.FOCUS_DOWN));
            });
        }

        void exec(String cmd) {
            history.add(cmd);
            histIdx = history.size();
            append(cmd + "\n");
            String trimmed = cmd.trim();
            if (trimmed.equals("clear")) {
                post(() -> output.setText(prompt()));
                return;
            }
            if (trimmed.equals("help")) {
                append("أوامر الشل الحقيقية: ls, pwd, cd, echo, cat, mkdir, touch,\n"
                        + "rm, cp, mv, date, whoami, id, uname -a, df, ps, env, getprop\n"
                        + "أوامر مدمجة: help, clear, history, cd, pwd\n"
                        + "كل تبويب له مجلده وسجله لوحده — زرار «+ تبويب» فوق.\n"
                        + "ملحوظة: الشل بيشتغل بصلاحيات التطبيق من غير روت،\n"
                        + "فبعض أوامر النظام ممكن تكون محدودة.\n" + prompt());
                return;
            }
            if (trimmed.equals("history")) {
                StringBuilder sb = new StringBuilder();
                for (int i = 0; i < history.size(); i++)
                    sb.append(i + 1).append("  ").append(history.get(i)).append('\n');
                append(sb.toString() + prompt());
                return;
            }
            if (trimmed.equals("pwd")) {
                append(cwd.getAbsolutePath() + "\n" + prompt());
                return;
            }
            if (trimmed.equals("cd") || trimmed.startsWith("cd ")) {
                String target = trimmed.length() > 3 ? trimmed.substring(3).trim() : "";
                File next = target.isEmpty() || target.equals("~")
                        ? projectDir(getContext())
                        : target.startsWith("/") ? new File(target)
                        : new File(cwd, target);
                try { next = next.getCanonicalFile(); } catch (Exception ignored) {}
                if (next.isDirectory()) cwd = next;
                else append("cd: مفيش مجلد اسمه " + target + "\n");
                append(prompt());
                return;
            }
            final File dir = cwd;
            new Thread(() -> {
                try {
                    ProcessBuilder pb = new ProcessBuilder("/system/bin/sh", "-c", cmd);
                    pb.directory(dir);
                    pb.redirectErrorStream(true);
                    pb.environment().put("HOME", getContext().getFilesDir().getAbsolutePath());
                    pb.environment().put("TERM", "xterm-256color");
                    Process proc = pb.start();
                    BufferedReader r = new BufferedReader(
                            new InputStreamReader(proc.getInputStream(), "UTF-8"));
                    String line;
                    StringBuilder out = new StringBuilder();
                    while ((line = r.readLine()) != null) {
                        out.append(line).append('\n');
                        if (out.length() > 20000) {
                            out.append("... (المخرجات طويلة، اتقصت)\n");
                            proc.destroy();
                            break;
                        }
                    }
                    int code = proc.waitFor();
                    if (out.length() == 0 && code != 0)
                        out.append("(خرج بكود ").append(code).append(")\n");
                    append(out.toString() + prompt());
                } catch (Exception e) {
                    append("خطأ: " + e.getMessage() + "\n" + prompt());
                }
            }).start();
        }
    }

    public static final class Terminal extends LinearLayout {
        final LinearLayout tabBar;
        final LinearLayout body;
        final List<Session> sessions = new ArrayList<>();
        int active = 0;
        int nextNumber = 1;

        Terminal(Context c) {
            super(c);
            setOrientation(VERTICAL);
            setLayoutDirection(View.LAYOUT_DIRECTION_LTR);
            setPadding(dp(c, 12), dp(c, 10), dp(c, 12), dp(c, 12));
            setBackground(rounded(c, dark() ? 0xFF000000 : 0xFF111111,
                    dark() ? 0xFF333333 : 0xFF000000, 18));

            tabBar = new LinearLayout(c);
            tabBar.setOrientation(HORIZONTAL);
            tabBar.setGravity(Gravity.CENTER_VERTICAL);
            addView(tabBar, new LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT));
            body = new LinearLayout(c);
            body.setOrientation(VERTICAL);
            LayoutParams bp = new LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT);
            bp.topMargin = dp(c, 8);
            addView(body, bp);
            addSession();
        }

        Session activeSession() {
            return sessions.get(Math.min(active, sessions.size() - 1));
        }

        void addSession() {
            Context c = getContext();
            if (sessions.size() >= 6) {
                Toast.makeText(c, "أقصى عدد تبويبات 6", Toast.LENGTH_SHORT).show();
                return;
            }
            Session s = new Session(c, nextNumber++);
            sessions.add(s);
            body.addView(s);
            select(sessions.size() - 1);
        }

        void closeSession(int idx) {
            if (sessions.size() <= 1) {
                activeSession().output.setText(activeSession().prompt());
                return;
            }
            body.removeView(sessions.remove(idx));
            select(Math.max(0, Math.min(active, sessions.size() - 1)));
        }

        void select(int idx) {
            active = idx;
            for (int i = 0; i < sessions.size(); i++)
                sessions.get(i).setVisibility(i == idx ? VISIBLE : GONE);
            rebuildTabBar();
        }

        void rebuildTabBar() {
            Context c = getContext();
            tabBar.removeAllViews();
            for (int i = 0; i < sessions.size(); i++) {
                final int idx = i;
                Button tab = new Button(c);
                tab.setText("ترمينال " + (idx + 1));
                tab.setAllCaps(false);
                tab.setTextSize(12.5f);
                boolean on = idx == active;
                tab.setTextColor(on ? 0xFF000000 : 0xFFCCCCCC);
                tab.setBackground(rounded(c, on ? 0xFFFFFFFF : 0xFF2A2A2A,
                        0, 999));
                tab.setMinHeight(dp(c, 38));
                tab.setOnClickListener(v -> select(idx));
                LayoutParams lp = new LayoutParams(
                        ViewGroup.LayoutParams.WRAP_CONTENT,
                        ViewGroup.LayoutParams.WRAP_CONTENT);
                lp.setMarginEnd(dp(c, 6));
                tabBar.addView(tab, lp);
                if (sessions.size() > 1) {
                    Button close = new Button(c);
                    close.setText("×");
                    close.setAllCaps(false);
                    close.setTextSize(13);
                    close.setTextColor(0xFFCCCCCC);
                    close.setBackground(rounded(c, 0xFF2A2A2A, 0, 999));
                    close.setMinHeight(dp(c, 38));
                    close.setMinWidth(dp(c, 38));
                    close.setOnClickListener(v -> closeSession(idx));
                    LayoutParams cp = new LayoutParams(
                            ViewGroup.LayoutParams.WRAP_CONTENT,
                            ViewGroup.LayoutParams.WRAP_CONTENT);
                    cp.setMarginEnd(dp(c, 10));
                    tabBar.addView(close, cp);
                }
            }
            Button add = new Button(c);
            add.setText("+ تبويب");
            add.setAllCaps(false);
            add.setTextSize(12.5f);
            add.setTextColor(0xFFFFFFFF);
            add.setBackground(rounded(c, 0xFF2A2A2A, 0xFF555555, 999));
            add.setMinHeight(dp(c, 38));
            add.setOnClickListener(v -> addSession());
            tabBar.addView(add);
        }

        String prompt() { return activeSession().prompt(); }
        void append(String s) { activeSession().append(s); }
        void exec(String cmd) { activeSession().exec(cmd); }
    }

    /** ترمينال(): ترمينال شل حقيقي بتبويبات. */
    public static Terminal terminal(ViewGroup parent) {
        Context c = parent.getContext();
        Terminal t = new Terminal(c);
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        p.topMargin = dp(c, 12);
        parent.addView(t, p);
        return t;
    }

    public static Object execCommand(Object view, Object cmd) {
        if (view instanceof Terminal) {
            Terminal t = (Terminal) view;
            t.post(() -> t.exec(SahlRT.text(cmd)));
        }
        return cmd;
    }

    public static Object clearTerminal(Object view) {
        if (view instanceof Terminal) {
            Terminal t = (Terminal) view;
            t.post(() -> t.activeSession().output
                    .setText(t.activeSession().prompt()));
        }
        return null;
    }

    public static Object terminalPrint(Object view, Object text) {
        if (view instanceof Terminal)
            ((Terminal) view).append(SahlRT.text(text) + "\n");
        return text;
    }

    /** تبويب_ترمينال_جديد(ترمينال): فتح تبويب شل جديد. */
    public static Object newTerminalTab(Object view) {
        if (view instanceof Terminal) {
            Terminal t = (Terminal) view;
            t.post(t::addSession);
            return (long) t.sessions.size();
        }
        return 0L;
    }

    /** عدد_تبويبات_الترمينال(ترمينال) */
    public static Object terminalTabCount(Object view) {
        return view instanceof Terminal
                ? (long) ((Terminal) view).sessions.size() : 0L;
    }

    // ---------- تشغيل كود سهل بسيط جوه التطبيق ----------
    /** شغل_كود_سهل(محرر، ترمينال): مفسر مصغر (متغير/اطبع/حساب/نصوص). */
    public static Object runSahlCode(Object editorView, Object termView) {
        String code = editorView instanceof Editor
                ? ((Editor) editorView).code.getText().toString()
                : SahlRT.text(editorView);
        StringBuilder out = new StringBuilder();
        Map<String, Object> vars = new HashMap<>();
        try {
            for (String raw : code.split("\n")) {
                String line = raw.trim();
                if (line.isEmpty() || line.startsWith("#") || line.startsWith("//"))
                    continue;
                if (line.startsWith("اطبع ")) {
                    out.append(SahlRT.text(eval(line.substring(5).trim(), vars)))
                            .append('\n');
                } else if (line.startsWith("متغير ") || line.startsWith("ثابت ")) {
                    String rest = line.substring(line.indexOf(' ') + 1).trim();
                    int eq = rest.indexOf('=');
                    if (eq > 0) {
                        String name = rest.substring(0, eq).trim();
                        int colon = name.indexOf(':');
                        if (colon > 0) name = name.substring(0, colon).trim();
                        vars.put(name, eval(rest.substring(eq + 1).trim(), vars));
                    }
                } else if (line.contains("=") && !line.contains("==")
                        && !line.startsWith("لو") && !line.contains("{")) {
                    int eq = line.indexOf('=');
                    String name = line.substring(0, eq).trim()
                            .replace("+", "").trim();
                    Object val = eval(line.substring(eq + 1).trim(), vars);
                    if (line.substring(0, eq).contains("+"))
                        val = SahlRT.add(vars.getOrDefault(name, 0L), val);
                    vars.put(name, val);
                }
            }
            if (out.length() == 0)
                out.append("(الكود اشتغل، مفيش مخرجات اطبع)\n");
        } catch (Exception e) {
            out.append("خطأ في التشغيل: ").append(e.getMessage()).append('\n');
        }
        if (termView instanceof Terminal) {
            Terminal t = (Terminal) termView;
            t.append("\n— تشغيل كود سهل —\n" + out + t.prompt());
        }
        return out.toString();
    }

    private static Object eval(String expr, Map<String, Object> vars) {
        expr = expr.trim();
        if (expr.startsWith("\"") && expr.endsWith("\"") && expr.length() >= 2)
            return expr.substring(1, expr.length() - 1);
        for (String op : new String[]{"+", "-"}) {
            int idx = topLevelOp(expr, op);
            if (idx > 0) {
                Object l = eval(expr.substring(0, idx), vars);
                Object r = eval(expr.substring(idx + 1), vars);
                return op.equals("+") ? SahlRT.add(l, r) : SahlRT.sub(l, r);
            }
        }
        for (String op : new String[]{"*", "/"}) {
            int idx = topLevelOp(expr, op);
            if (idx > 0) {
                Object l = eval(expr.substring(0, idx), vars);
                Object r = eval(expr.substring(idx + 1), vars);
                return op.equals("*") ? SahlRT.mul(l, r) : SahlRT.div(l, r);
            }
        }
        if (vars.containsKey(expr)) return vars.get(expr);
        try { return Long.parseLong(expr); } catch (Exception ignored) {}
        try { return Double.parseDouble(expr); } catch (Exception ignored) {}
        if (expr.equals("صح")) return true;
        if (expr.equals("غلط")) return false;
        return expr;
    }

    private static int topLevelOp(String expr, String op) {
        boolean inStr = false;
        int depth = 0;
        for (int i = expr.length() - 1; i > 0; i--) {
            char ch = expr.charAt(i);
            if (ch == '"') inStr = !inStr;
            if (inStr) continue;
            if (ch == ')') depth++;
            if (ch == '(') depth--;
            if (depth == 0 && expr.startsWith(op, i)) return i;
        }
        return -1;
    }
}
