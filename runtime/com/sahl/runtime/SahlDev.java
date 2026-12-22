package com.sahl.runtime;

import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Typeface;
import android.text.Editable;
import android.text.Spannable;
import android.text.TextWatcher;
import android.text.style.ForegroundColorSpan;
import android.text.style.StyleSpan;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.EditorInfo;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.io.BufferedReader;
import java.io.File;
import java.io.InputStreamReader;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Sahl Dev components: professional code editor + real terminal.
 * Editor: line numbers, syntax highlighting (Sahl/Java/Python/JS keywords,
 * strings, numbers, comments), monospace, LTR code, adjustable font.
 * Terminal: real Android shell (/system/bin/sh) via ProcessBuilder in the
 * app sandbox, with cd/pwd/clear/help/history builtins. No root, Android
 * permission limits apply — commands run as the app user.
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

    // ---------- code editor ----------
    public static final class Editor extends LinearLayout {
        final TextView gutter;
        final EditText code;
        final ScrollView codeScroll;
        boolean highlighting = false;

        Editor(Context c) {
            super(c);
            setOrientation(HORIZONTAL);
            setLayoutDirection(View.LAYOUT_DIRECTION_LTR);
            setPadding(dp(c, 6), dp(c, 8), dp(c, 6), dp(c, 8));
            android.graphics.drawable.GradientDrawable bg =
                    new android.graphics.drawable.GradientDrawable();
            bg.setColor(dark() ? 0xFF0D0D0D : 0xFFFAFAFA);
            bg.setCornerRadius(dp(c, 18));
            bg.setStroke(dp(c, 1), SahlUI.OUTLINE);
            setBackground(bg);

            gutter = new TextView(c);
            gutter.setTypeface(Typeface.MONOSPACE);
            gutter.setTextSize(13);
            gutter.setTextColor(dark() ? 0xFF6E6E6E : 0xFF9A9A9A);
            gutter.setGravity(Gravity.END);
            gutter.setPadding(dp(c, 4), dp(c, 10), dp(c, 8), dp(c, 10));
            gutter.setLineSpacing(0, 1.45f);
            addView(gutter, new LayoutParams(dp(c, 44),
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
            addView(codeScroll, new LayoutParams(0,
                    ViewGroup.LayoutParams.MATCH_PARENT, 1f));
            codeScroll.setOnScrollChangeListener((v, x, y, ox, oy) ->
                    gutter.setScrollY(y));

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
                }
            });
            updateGutter();
        }

        void updateGutter() {
            int lines = 1;
            CharSequence t = code.getText();
            for (int i = 0; i < t.length(); i++) if (t.charAt(i) == '\n') lines++;
            StringBuilder sb = new StringBuilder();
            for (int i = 1; i <= lines; i++) {
                if (i > 1) sb.append('\n');
                sb.append(i);
            }
            gutter.setText(sb.toString());
        }

        void highlight(Editable s) {
            Object[] spans = s.getSpans(0, s.length(), Object.class);
            for (Object sp : spans) {
                if (sp instanceof ForegroundColorSpan || sp instanceof StyleSpan)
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
    }

    /** محرر_كود("كود ابتدائي"): محرر احترافي بأرقام أسطر وتلوين. */
    public static Editor editor(ViewGroup parent, Object initialCode) {
        Context c = parent.getContext();
        Editor e = new Editor(c);
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(c, 380));
        p.topMargin = dp(c, 12);
        parent.addView(e, p);
        if (initialCode != null && !SahlRT.text(initialCode).isEmpty())
            e.code.setText(SahlRT.text(initialCode));
        return e;
    }

    public static Object editorText(Object view) {
        return view instanceof Editor ? ((Editor) view).code.getText().toString() : "";
    }

    public static Object setEditorText(Object view, Object text) {
        if (view instanceof Editor) {
            Editor e = (Editor) view;
            e.post(() -> e.code.setText(SahlRT.text(text)));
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

    public static Object editorLineNumbers(Object view, Object show) {
        if (view instanceof Editor) {
            Editor e = (Editor) view;
            boolean v = SahlRT.truthy(show);
            e.post(() -> e.gutter.setVisibility(v ? View.VISIBLE : View.GONE));
        }
        return show;
    }

    // ---------- terminal ----------
    public static final class Terminal extends LinearLayout {
        final TextView output;
        final ScrollView scroll;
        final EditText input;
        final List<String> history = new ArrayList<>();
        File cwd;
        int histIdx = -1;

        Terminal(Context c) {
            super(c);
            setOrientation(VERTICAL);
            setLayoutDirection(View.LAYOUT_DIRECTION_LTR);
            setPadding(dp(c, 14), dp(c, 12), dp(c, 14), dp(c, 12));
            android.graphics.drawable.GradientDrawable bg =
                    new android.graphics.drawable.GradientDrawable();
            bg.setColor(dark() ? 0xFF000000 : 0xFF111111);
            bg.setCornerRadius(dp(c, 18));
            bg.setStroke(dp(c, 1), dark() ? 0xFF333333 : 0xFF000000);
            setBackground(bg);
            cwd = c.getFilesDir();

            output = new TextView(c);
            output.setTypeface(Typeface.MONOSPACE);
            output.setTextSize(13.5f);
            output.setTextColor(0xFFF5F5F5);
            output.setLineSpacing(0, 1.4f);
            output.setTextDirection(View.TEXT_DIRECTION_LTR);
            output.setText("Sahl Terminal — شل أندرويد حقيقي (بدون روت)\n"
                    + "اكتب help عشان تشوف الأوامر\n"
                    + prompt());
            scroll = new ScrollView(c);
            scroll.addView(output, new ScrollView.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT));
            addView(scroll, new LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                    dp(c, 250)));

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
            android.graphics.drawable.GradientDrawable rb =
                    new android.graphics.drawable.GradientDrawable();
            rb.setColor(0xFFFFFFFF);
            rb.setCornerRadius(dp(c, 999));
            run.setBackground(rb);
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
                        ? getContext().getFilesDir()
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

    /** ترمينال(): ترمينال شل حقيقي. */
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
            t.post(() -> t.output.setText(t.prompt()));
        }
        return null;
    }

    public static Object terminalPrint(Object view, Object text) {
        if (view instanceof Terminal)
            ((Terminal) view).append(SahlRT.text(text) + "\n");
        return text;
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
        // جمع/طرح/ضرب/قسمة بسيط من الشمال لليمين مع أولوية الضرب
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
