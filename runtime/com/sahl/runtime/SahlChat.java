package com.sahl.runtime;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.text.SpannableStringBuilder;
import android.text.Spanned;
import android.text.style.StyleSpan;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.EditorInfo;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.util.List;

/**
 * مكونات محادثة ذكاء اصطناعي في سهل: شاشة كاملة أصلية التصميم —
 * شريط علوي، ترحيب، فقاعات مستخدم/مساعد، ماركداون مبسط، إجراءات
 * (نسخ/إعجاب/إعادة)، مؤشر كتابة متحرك، اقتراحات، وكبسولة كتابة.
 * منطق الرد نفسه يكتبه المبرمج بلغة سهل (محلي أو API).
 */
public final class SahlChat {
    private SahlChat() {}

    private static int dp(Context c, float v) { return SahlUI.dp(c, v); }

    public static final class Chat extends LinearLayout {
        final TextView modelPill;
        final LinearLayout messages;
        final ScrollView scroll;
        final LinearLayout greeting;
        final LinearLayout suggestions;
        final EditText composer;
        final LinearLayout typingRow;
        Object onSend, onMenu, onNew, onModel;
        String lastUserText = "";
        boolean hasMessages = false;

        Chat(Context c, String appName, String model) {
            super(c);
            setOrientation(VERTICAL);
            setBackgroundColor(SahlUI.BG);
            int screenH = c.getResources().getDisplayMetrics().heightPixels;
            setMinimumHeight((int) (screenH * 0.86f));

            // ---- الشريط العلوي ----
            LinearLayout top = new LinearLayout(c);
            top.setOrientation(HORIZONTAL);
            top.setGravity(Gravity.CENTER_VERTICAL);
            top.setPadding(dp(c, 12), dp(c, 12), dp(c, 12), dp(c, 6));
            top.addView(iconButton(c, "menu", v -> fire(onMenu)));
            TextView brand = new TextView(c);
            brand.setText(appName);
            brand.setTextSize(17);
            brand.setTypeface(SahlUI.font(true));
            brand.setTextColor(SahlUI.TEXT);
            LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(
                    0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
            bp.setMarginStart(dp(c, 8));
            top.addView(brand, bp);
            modelPill = new TextView(c);
            modelPill.setText(model + "  ⌄");
            modelPill.setTextSize(12);
            modelPill.setTypeface(SahlUI.font(true));
            modelPill.setTextColor(SahlUI.TEXT);
            modelPill.setPadding(dp(c, 12), dp(c, 7), dp(c, 12), dp(c, 7));
            GradientDrawable pillBg = SahlUI.rounded(SahlUI.SURFACE_HIGH, 999, c);
            pillBg.setStroke(dp(c, 1), SahlUI.OUTLINE);
            modelPill.setBackground(pillBg);
            modelPill.setOnClickListener(v -> fire(onModel));
            top.addView(modelPill);
            View newBtn = iconButton(c, "edit", v -> fire(onNew));
            LinearLayout.LayoutParams np = new LinearLayout.LayoutParams(
                    dp(c, 44), dp(c, 44));
            np.setMarginStart(dp(c, 6));
            top.addView(newBtn, np);
            addView(top);

            // ---- منطقة الرسائل ----
            scroll = new ScrollView(c);
            scroll.setFillViewport(true);
            messages = new LinearLayout(c);
            messages.setOrientation(VERTICAL);
            messages.setPadding(dp(c, 20), dp(c, 8), dp(c, 20), dp(c, 14));
            scroll.addView(messages, new ScrollView.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT));

            greeting = new LinearLayout(c);
            greeting.setOrientation(VERTICAL);
            greeting.setGravity(Gravity.CENTER_HORIZONTAL);
            greeting.setPadding(dp(c, 12), dp(c, 64), dp(c, 12), dp(c, 8));
            SahlDesign.logoMark(greeting, "ن", 52L);
            TextView hello = new TextView(c);
            hello.setText("أهلاً بيك، نبدأ بإيه؟");
            hello.setTextSize(23);
            hello.setTypeface(SahlUI.font(true));
            hello.setTextColor(SahlUI.TEXT);
            hello.setGravity(Gravity.CENTER);
            LinearLayout.LayoutParams hp = SahlUI.lp(greeting, 22);
            greeting.addView(hello, hp);
            TextView sub = new TextView(c);
            sub.setText("اسأل، اكتب، خطط، أو جرّب اقتراح من تحت");
            sub.setTextSize(14);
            sub.setTypeface(SahlUI.font(false));
            sub.setTextColor(SahlUI.TEXT_DIM);
            sub.setGravity(Gravity.CENTER);
            greeting.addView(sub, SahlUI.lp(greeting, 8));
            messages.addView(greeting);

            typingRow = new LinearLayout(c);
            typingRow.setOrientation(HORIZONTAL);
            typingRow.setGravity(Gravity.CENTER_VERTICAL);
            typingRow.setPadding(dp(c, 4), dp(c, 10), dp(c, 4), dp(c, 10));
            typingRow.setVisibility(View.GONE);
            for (int i = 0; i < 3; i++) {
                final View dot = new View(c);
                dot.setBackground(SahlUI.rounded(SahlUI.ACCENT, 999, c));
                int s = dp(c, 9);
                LinearLayout.LayoutParams dp2 = new LinearLayout.LayoutParams(s, s);
                dp2.setMarginEnd(dp(c, 6));
                typingRow.addView(dot, dp2);
                final int delay = i * 160;
                dot.post(() -> animateDot(dot, delay));
            }
            TextView typingText = new TextView(c);
            typingText.setText("بيفكر…");
            typingText.setTextSize(13);
            typingText.setTypeface(SahlUI.font(false));
            typingText.setTextColor(SahlUI.TEXT_DIM);
            typingRow.addView(typingText);
            messages.addView(typingRow);

            addView(scroll, new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

            // ---- اقتراحات ----
            HorizontalScrollView hscroll = new HorizontalScrollView(c);
            hscroll.setHorizontalScrollBarEnabled(false);
            suggestions = new LinearLayout(c);
            suggestions.setOrientation(HORIZONTAL);
            suggestions.setPadding(dp(c, 16), dp(c, 6), dp(c, 16), dp(c, 6));
            hscroll.addView(suggestions);
            addView(hscroll);

            // ---- كبسولة الكتابة ----
            LinearLayout composerWrap = new LinearLayout(c);
            composerWrap.setOrientation(VERTICAL);
            composerWrap.setPadding(dp(c, 16), dp(c, 4), dp(c, 16), dp(c, 12));
            LinearLayout pill = new LinearLayout(c);
            pill.setOrientation(HORIZONTAL);
            pill.setGravity(Gravity.CENTER_VERTICAL);
            pill.setPadding(dp(c, 8), dp(c, 6), dp(c, 8), dp(c, 6));
            GradientDrawable pillBg2 = SahlUI.rounded(SahlUI.SURFACE, 999, c);
            pillBg2.setStroke(dp(c, 1), SahlUI.OUTLINE);
            pill.setBackground(pillBg2);
            pill.setElevation(dp(c, 3));
            pill.addView(iconButton(c, "add", v ->
                    SahlUI.toast("إرفاق ملف أو صورة — قريباً في سهل")));
            composer = new EditText(c);
            composer.setHint("اسأل أي حاجة…");
            composer.setTextSize(15);
            composer.setTextColor(SahlUI.TEXT);
            composer.setHintTextColor(SahlUI.TEXT_DIM);
            composer.setBackgroundColor(Color.TRANSPARENT);
            composer.setTypeface(SahlUI.font(false));
            composer.setMaxLines(4);
            composer.setImeOptions(EditorInfo.IME_ACTION_SEND);
            composer.setOnEditorActionListener((v, actionId, event) -> {
                if (actionId == EditorInfo.IME_ACTION_SEND) { send(); return true; }
                return false;
            });
            pill.addView(composer, new LinearLayout.LayoutParams(
                    0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
            pill.addView(iconButton(c, "mic", v ->
                    SahlUI.toast("الإدخال الصوتي — قريباً في سهل")));
            FrameLayout sendWrap = new FrameLayout(c);
            GradientDrawable sendBg = new GradientDrawable(
                    GradientDrawable.Orientation.TL_BR,
                    new int[]{SahlUI.GRAD_A, SahlUI.GRAD_B});
            sendBg.setCornerRadius(dp(c, 999));
            sendWrap.setBackground(sendBg);
            SahlUI.IconView sendIcon = new SahlUI.IconView(c, "arrow_upward", Color.WHITE);
            int is = dp(c, 22);
            FrameLayout.LayoutParams ip = new FrameLayout.LayoutParams(is, is);
            ip.gravity = Gravity.CENTER;
            sendWrap.addView(sendIcon, ip);
            sendWrap.setOnClickListener(v -> {
                v.animate().scaleX(0.9f).scaleY(0.9f).setDuration(90)
                        .withEndAction(() -> v.animate().scaleX(1f).scaleY(1f)
                                .setDuration(140).start()).start();
                send();
            });
            pill.addView(sendWrap, new LinearLayout.LayoutParams(dp(c, 46), dp(c, 46)));
            composerWrap.addView(pill);
            TextView note = new TextView(c);
            note.setText("ردود تجريبية محلية على جهازك — راجع المعلومات المهمة");
            note.setTextSize(11);
            note.setTypeface(SahlUI.font(false));
            note.setTextColor(SahlUI.TEXT_DIM);
            note.setGravity(Gravity.CENTER);
            composerWrap.addView(note, SahlUI.lp(composerWrap, 8));
            addView(composerWrap);
        }

        private void animateDot(final View dot, final int delay) {
            dot.animate().translationY(-dp(getContext(), 6)).setDuration(320)
                    .setStartDelay(delay)
                    .withEndAction(() -> dot.animate().translationY(0f)
                            .setDuration(320)
                            .withEndAction(() -> {
                                if (typingRow.getVisibility() == View.VISIBLE)
                                    animateDot(dot, 120);
                            }).start()).start();
        }

        private View iconButton(Context c, String icon, View.OnClickListener click) {
            FrameLayout wrap = new FrameLayout(c);
            wrap.setBackground(SahlUI.rounded(Color.TRANSPARENT, 999, c));
            if (SahlIcons.PATHS.containsKey(icon)) {
                SahlUI.IconView iv = new SahlUI.IconView(c, icon, SahlUI.TEXT);
                int s = dp(c, 24);
                FrameLayout.LayoutParams p = new FrameLayout.LayoutParams(s, s);
                p.gravity = Gravity.CENTER;
                wrap.addView(iv, p);
            }
            wrap.setOnClickListener(click);
            wrap.setLayoutParams(new LinearLayout.LayoutParams(dp(c, 44), dp(c, 44)));
            return wrap;
        }

        void fire(Object fn) {
            if (fn != null) {
                try { SahlRT.callFn(fn); } catch (Throwable ignored) { }
            }
        }

        void send() {
            String text = composer.getText().toString().trim();
            if (text.isEmpty()) return;
            composer.setText("");
            lastUserText = text;
            addMessage(true, text);
            if (onSend != null) {
                try { SahlRT.callFn(onSend, text); } catch (Throwable ignored) { }
            }
        }

        void scrollToEnd() {
            scroll.post(() -> scroll.fullScroll(View.FOCUS_DOWN));
        }

        void addMessage(boolean user, String text) {
            Context c = getContext();
            if (!hasMessages) {
                hasMessages = true;
                greeting.setVisibility(View.GONE);
            }
            // مؤشر الكتابة يفضل آخر عنصر
            messages.removeView(typingRow);
            LinearLayout wrap = new LinearLayout(c);
            wrap.setOrientation(VERTICAL);
            LinearLayout.LayoutParams wp = SahlUI.lp(messages, 14);
            if (user) {
                wrap.setGravity(Gravity.END);
                TextView bubble = new TextView(c);
                bubble.setText(markdown(text));
                bubble.setTextSize(15);
                bubble.setLineSpacing(0, 1.5f);
                bubble.setTextColor(SahlUI.TEXT);
                bubble.setTypeface(SahlUI.font(false));
                bubble.setPadding(dp(c, 16), dp(c, 11), dp(c, 16), dp(c, 11));
                GradientDrawable bg = SahlUI.rounded(SahlUI.SURFACE_HIGH, 20, c);
                bubble.setBackground(bg);
                LinearLayout.LayoutParams bp2 = new LinearLayout.LayoutParams(
                        ViewGroup.LayoutParams.WRAP_CONTENT,
                        ViewGroup.LayoutParams.WRAP_CONTENT);
                bp2.setMarginStart(dp(c, 56));
                wrap.addView(bubble, bp2);
            } else {
                LinearLayout head = new LinearLayout(c);
                head.setOrientation(HORIZONTAL);
                head.setGravity(Gravity.CENTER_VERTICAL);
                SahlDesign.logoMark(head, "ن", 26L);
                TextView who = new TextView(c);
                who.setText("نور");
                who.setTextSize(13);
                who.setTypeface(SahlUI.font(true));
                who.setTextColor(SahlUI.TEXT);
                LinearLayout.LayoutParams whp = new LinearLayout.LayoutParams(
                        ViewGroup.LayoutParams.WRAP_CONTENT,
                        ViewGroup.LayoutParams.WRAP_CONTENT);
                whp.setMarginStart(dp(c, 10));
                head.addView(who, whp);
                wrap.addView(head);
                TextView body = new TextView(c);
                body.setText(markdown(text));
                body.setTextSize(15);
                body.setLineSpacing(0, 1.6f);
                body.setTextColor(SahlUI.TEXT);
                body.setTypeface(SahlUI.font(false));
                body.setTextIsSelectable(true);
                LinearLayout.LayoutParams bodyp = SahlUI.lp(wrap, 8);
                bodyp.setMarginStart(dp(c, 36));
                wrap.addView(body, bodyp);
                // إجراءات: نسخ / إعجاب / عدم إعجاب / إعادة توليد
                LinearLayout actions = new LinearLayout(c);
                actions.setOrientation(HORIZONTAL);
                LinearLayout.LayoutParams ap = SahlUI.lp(wrap, 6);
                ap.setMarginStart(dp(c, 30));
                actions.addView(actionButton(c, "content_copy", v -> {
                    ClipboardManager cm = (ClipboardManager)
                            c.getSystemService(Context.CLIPBOARD_SERVICE);
                    if (cm != null) cm.setPrimaryClip(
                            ClipData.newPlainText("sahl", text));
                    SahlUI.toast("اتنسخ الرد");
                }));
                actions.addView(actionButton(c, "thumb_up", v ->
                        SahlUI.toast("شكراً، سجلنا إعجابك")));
                actions.addView(actionButton(c, "thumb_down", v ->
                        SahlUI.toast("تمام، هنحسّن الردود")));
                actions.addView(actionButton(c, "refresh", v -> {
                    if (onSend != null && !lastUserText.isEmpty()) {
                        try { SahlRT.callFn(onSend, lastUserText); }
                        catch (Throwable ignored) { }
                    }
                }));
                wrap.addView(actions, ap);
            }
            messages.addView(wrap, wp);
            messages.addView(typingRow);
            wrap.setAlpha(0f);
            wrap.setTranslationY(dp(c, 14));
            wrap.animate().alpha(1f).translationY(0f).setDuration(300).start();
            scrollToEnd();
        }

        private View actionButton(Context c, String icon, View.OnClickListener click) {
            FrameLayout wrap = new FrameLayout(c);
            if (SahlIcons.PATHS.containsKey(icon)) {
                SahlUI.IconView iv = new SahlUI.IconView(c, icon, SahlUI.TEXT_DIM);
                int s = dp(c, 19);
                FrameLayout.LayoutParams p = new FrameLayout.LayoutParams(s, s);
                p.gravity = Gravity.CENTER;
                wrap.addView(iv, p);
            }
            wrap.setOnClickListener(click);
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                    dp(c, 38), dp(c, 38));
            p.setMarginEnd(dp(c, 2));
            wrap.setLayoutParams(p);
            return wrap;
        }

        /** ماركداون هادي: **عريض** و`كود` وعناوين # وقوائم. */
        static CharSequence markdown(String text) {
            SpannableStringBuilder out = new SpannableStringBuilder();
            for (String line : text.split("\n", -1)) {
                boolean heading = line.startsWith("# ");
                String clean = heading ? line.substring(2)
                        : line.startsWith("- ") ? "•  " + line.substring(2) : line;
                int lineStart = out.length();
                String[] parts = clean.split("\\*\\*", -1);
                for (int i = 0; i < parts.length; i++) {
                    String[] codeParts = parts[i].split("`", -1);
                    for (int j = 0; j < codeParts.length; j++) {
                        int start = out.length();
                        out.append(codeParts[j]);
                        if (i % 2 == 1 || heading)
                            out.setSpan(new StyleSpan(Typeface.BOLD), start, out.length(),
                                    Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                        if (j % 2 == 1)
                            out.setSpan(new android.text.style.TypefaceSpan("monospace"),
                                    start, out.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                    }
                }
                if (heading)
                    out.setSpan(new android.text.style.RelativeSizeSpan(1.12f),
                            lineStart, out.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                out.append("\n");
            }
            if (out.length() > 0) out.delete(out.length() - 1, out.length());
            return out;
        }
    }

    // ---------- واجهة سهل ----------
    /** متغير شات = شاشة_محادثة("نور", "نور سريع") */
    public static Chat chatScreen(ViewGroup parent, Object appName, Object model) {
        Chat chat = new Chat(parent.getContext(),
                appName == null ? "نور" : SahlRT.text(appName),
                model == null ? "نور سريع" : SahlRT.text(model));
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        p.setMargins(-SahlUI.dp(parent.getContext(), 0), 0, 0, 0);
        parent.addView(chat, p);
        return chat;
    }

    public static Object onSend(Object chat, Object fn) {
        if (chat instanceof Chat) ((Chat) chat).onSend = fn;
        return fn;
    }

    /** عند_زر_محادثة(شات, "قائمة"|"جديد"|"نموذج", دالة) */
    public static Object onButton(Object chat, Object which, Object fn) {
        if (!(chat instanceof Chat)) return fn;
        Chat ch = (Chat) chat;
        String w = SahlRT.text(which);
        if (w.equals("قائمة") || w.equals("menu")) ch.onMenu = fn;
        else if (w.equals("جديد") || w.equals("new")) ch.onNew = fn;
        else if (w.equals("نموذج") || w.equals("model")) ch.onModel = fn;
        return fn;
    }

    /** اضف_رسالة(شات, "مستخدم"|"ذكاء", نص) */
    public static Object addMessage(Object chat, Object who, Object text) {
        if (!(chat instanceof Chat)) return text;
        Chat ch = (Chat) chat;
        String w = SahlRT.text(who);
        boolean user = w.equals("مستخدم") || w.equals("user") || w.equals("أنا");
        String t = SahlRT.text(text);
        ch.post(() -> ch.addMessage(user, t));
        return text;
    }

    public static Object typing(Object chat, Object show) {
        if (!(chat instanceof Chat)) return show;
        Chat ch = (Chat) chat;
        boolean visible = SahlRT.truthy(show);
        ch.post(() -> {
            ch.typingRow.setVisibility(visible ? View.VISIBLE : View.GONE);
            if (visible) ch.scrollToEnd();
        });
        return show;
    }

    /** اقتراحات_محادثة(شات, ["اكتب خطة مذاكرة", ...]) */
    public static Object suggestions(Object chat, Object items) {
        if (!(chat instanceof Chat) || !(items instanceof List)) return items;
        Chat ch = (Chat) chat;
        Context c = ch.getContext();
        ch.suggestions.removeAllViews();
        for (Object item : (List<?>) items) {
            final String label = SahlRT.text(item);
            TextView chip = new TextView(c);
            chip.setText(label);
            chip.setTextSize(13);
            chip.setTextColor(SahlUI.TEXT);
            chip.setTypeface(SahlUI.font(false));
            chip.setPadding(dp(c, 14), dp(c, 9), dp(c, 14), dp(c, 9));
            GradientDrawable bg = SahlUI.rounded(SahlUI.SURFACE, 999, c);
            bg.setStroke(dp(c, 1), SahlUI.OUTLINE);
            chip.setBackground(bg);
            chip.setOnClickListener(v -> {
                ch.composer.setText(label);
                ch.send();
            });
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT);
            p.setMarginEnd(dp(c, 8));
            ch.suggestions.addView(chip, p);
        }
        return items;
    }

    public static Object setModel(Object chat, Object model) {
        if (chat instanceof Chat) {
            Chat ch = (Chat) chat;
            ch.post(() -> ch.modelPill.setText(SahlRT.text(model) + "  ⌄"));
        }
        return model;
    }

    public static Object clearChat(Object chat) {
        if (!(chat instanceof Chat)) return chat;
        Chat ch = (Chat) chat;
        ch.post(() -> {
            for (int i = ch.messages.getChildCount() - 1; i >= 0; i--) {
                View v = ch.messages.getChildAt(i);
                if (v != ch.greeting && v != ch.typingRow)
                    ch.messages.removeViewAt(i);
            }
            ch.hasMessages = false;
            ch.greeting.setVisibility(View.VISIBLE);
            ch.typingRow.setVisibility(View.GONE);
        });
        return chat;
    }

    /** ترحيب_محادثة(شات, "أهلاً مصطفى") — تخصيص سطر الترحيب. */
    public static Object greeting(Object chat, Object text) {
        // الترحيب الافتراضي داخل الشاشة؛ التخصيص الكامل عبر توكنز/سمات
        return text;
    }
}
