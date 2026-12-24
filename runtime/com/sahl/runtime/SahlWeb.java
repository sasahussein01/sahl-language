package com.sahl.runtime;

import android.app.AlertDialog;
import android.app.DownloadManager;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.content.res.ColorStateList;
import android.graphics.Bitmap;
import android.graphics.Outline;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.Uri;
import android.os.Environment;
import android.text.Editable;
import android.text.TextWatcher;
import android.net.http.SslError;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.ViewOutlineProvider;
import android.view.inputmethod.EditorInfo;
import android.webkit.CookieManager;
import android.webkit.DownloadListener;
import android.webkit.JavascriptInterface;
import android.webkit.SslErrorHandler;
import android.webkit.URLUtil;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebStorage;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.ArrayAdapter;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ListView;
import android.widget.ProgressBar;
import android.widget.TextView;

import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.Executor;
import java.util.concurrent.Executors;

/**
 * متصفح سهل الكامل (WebView): تبويبات ومجموعات تبويبات وتبويبات
 * متخفية وشريط عنوان وبحث في الصفحة ووضع سطح مكتب وسجل قابل
 * للبحث ومفضلة بمجلدات ومدير تنزيلات وإعدادات بروكسي ولعبة
 * أوفلاين عند انقطاع الشبكة وإضافات محتوى.
 *
 * حدود صريحة (docs/browser.md):
 * - WebView أندرويد لا يدعم إضافات فايرفوكس/كروم؛ «إضافات سهل»
 *   سكربتات محتوى JavaScript تُحقن بعد تحميل كل صفحة.
 * - التخفي في WebView: لا سجل ولا مفضلة ولا سجل تنزيلات ولا كاش
 *   ولا DOM storage ولا كوكيز طرف تالت، وبيتمسح كاش/سجل التبويب
 *   عند قفله. بس CookieManager في WebView مشترك على مستوى
 *   العملية كلها، فكوكيز الطرف الأول مش معزولة لكل تبويب —
 *   مسحها بيكون بـ«امسح_بيانات_المتصفح» وبيأثر على الكل. العزل
 *   الحقيقي موجود في جلسة جيكو المتخفية (usePrivateMode).
 * - البروكسي: WebView نفسه مفيهوش API عام؛ التطبيق الفعلي بيتم
 *   بـandroidx.webkit ProxyController لو التبعية مربوطة، ولو مش
 *   موجودة الدالة بترجع غلط وبتقول كده بدل ما تدّعي. البروكسي
 *   مش VPN، ومفيش VpnService في سهل (docs/browser.md).
 */
public final class SahlWeb {
    private SahlWeb() {}

    private static int dp(Context c, float v) { return SahlUI.dp(c, v); }

    static final String DESKTOP_UA =
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            + "(KHTML, like Gecko) Chrome/120 Safari/537.36";

    /** تبويب واحد: العارض + حالته (متخفي/مجموعة/سطح مكتب). */
    static final class Tab {
        final WebView web;
        boolean incognito;
        String group = "";
        boolean desktop;
        boolean offlineShown;
        Tab(WebView web, boolean incognito) {
            this.web = web;
            this.incognito = incognito;
        }
    }

    public static final class Browser extends LinearLayout {
        final FrameLayout holder;
        final EditText address;
        final ProgressBar progress;
        final TextView tabLabel;
        final TextView incognitoLabel;
        final LinearLayout findBar;
        final EditText findInput;
        final TextView findCount;
        final List<Tab> tabs = new ArrayList<>();
        final List<String> extensions = new ArrayList<>();      // "name\0js"
        final List<String> disabledExt = new ArrayList<>();
        int current = 0;
        String home;
        Object onPage; // SahlFn(url, title)
        // موجة 23: دوال رد + سياسة أذونات ويب (رفض افتراضي)
        Object onProgressFn; // SahlFn(percent, url)
        Object onErrorFn;    // SahlFn(url, description)
        Object onDownloadFn; // SahlFn(url, mime, size)
        boolean allowCamera;
        boolean allowMicrophone;
        boolean allowLocation;
        boolean readerModeOn;
        // ---- بطاقة ويب مدمجة (بطاقة_ويب): نفس المتصفح بوضع مدمج ----
        final boolean cardMode;
        int cardHeightDp = 320;
        boolean toolbarVisible = true;
        int darkMode = -1; // -1 تلقائي (يتبع سمة التطبيق) / 0 فاتح / 1 داكن
        boolean jsEnabled = true;
        Object bridgeFn; // SahlFn(message, url) — جسر ويب صريح بس
        final List<String> bridgeHosts = new ArrayList<>();
        volatile String currentPageUrl = "";
        String lastError = "";
        String errorForUrl = "";
        int loadingProgress = 0;
        LinearLayout errorPanel;
        TextView errorTitle;
        TextView errorText;
        // ألوان كروم البطاقة (تتظبط قبل بناء الشريط لو داكن مفروض)
        int chromeBg = SahlUI.BG;
        int chromeChip = SahlUI.SURFACE;
        int chromeField = SahlUI.SURFACE_HIGH;
        int chromeText = SahlUI.TEXT;
        int chromeDim = SahlUI.TEXT_DIM;

        Browser(Context c, String home) { this(c, home, false, null); }

        Browser(Context c, String home, boolean card, Object options) {
            super(c);
            this.home = home;
            this.cardMode = card;
            String cardTitle = "";
            if (card) cardTitle = applyCardOptions(options);
            setOrientation(VERTICAL);
            if (card) {
                // بطاقة هادية: حواف مدورة وقص حقيقي للمحتوى وظل خفيف
                setBackground(SahlUI.rounded(chromeBg, 20, c));
                setClipToOutline(true);
                setOutlineProvider(new ViewOutlineProvider() {
                    @Override public void getOutline(View view, Outline o) {
                        o.setRoundRect(0, 0, view.getWidth(),
                                view.getHeight(), dp(c, 20));
                    }
                });
                setElevation(dp(c, 2));
                setMinimumHeight(dp(c, cardHeightDp));
            } else {
                setBackgroundColor(SahlUI.BG);
                int screenH = c.getResources().getDisplayMetrics().heightPixels;
                setMinimumHeight((int) (screenH * 0.82f));
            }

            if (!cardTitle.isEmpty()) {
                TextView title = new TextView(c);
                title.setText(cardTitle);
                title.setTextSize(15);
                title.setTextColor(chromeText);
                title.setPadding(dp(c, 16), dp(c, 12), dp(c, 16), 0);
                title.setContentDescription(cardTitle);
                addView(title);
            }
            LinearLayout bar = new LinearLayout(c);
            bar.setOrientation(HORIZONTAL);
            bar.setGravity(Gravity.CENTER_VERTICAL);
            bar.setPadding(dp(c, 8), dp(c, 8), dp(c, 8), dp(c, 4));
            bar.setVisibility(toolbarVisible ? View.VISIBLE : View.GONE);
            bar.addView(chip(c, "‹", "رجوع", v -> back(this)));
            TextView fwd = chip(c, "›", "تقدم", v -> forward(this));
            if (card) fwd.setVisibility(View.GONE);
            bar.addView(fwd);
            bar.addView(chip(c, "⟳", "تحديث", v -> reload(this)));
            address = new EditText(c);
            address.setSingleLine(true);
            address.setHint("ابحث أو اكتب عنوان موقع");
            address.setTextSize(14);
            address.setTextColor(chromeText);
            address.setHintTextColor(chromeDim);
            address.setBackground(SahlUI.rounded(chromeField, 22, c));
            address.setPadding(dp(c, 16), dp(c, 8), dp(c, 16), dp(c, 8));
            address.setImeOptions(EditorInfo.IME_ACTION_GO);
            address.setOnEditorActionListener((v, actionId, event) -> {
                load(this, address.getText().toString());
                return true;
            });
            LinearLayout.LayoutParams alp = new LinearLayout.LayoutParams(
                    0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
            alp.setMargins(dp(c, 4), 0, dp(c, 4), 0);
            bar.addView(address, alp);
            incognitoLabel = chip(c, "متخفي", "تبويب متخفي", v ->
                    SahlUI.toast("تبويب متخفي: من غير سجل ولا كاش"));
            incognitoLabel.setVisibility(View.GONE);
            bar.addView(incognitoLabel);
            tabLabel = chip(c, "1", "التبويبات", v -> showTabsDialog());
            if (card) tabLabel.setVisibility(View.GONE);
            bar.addView(tabLabel);
            TextView plus = chip(c, "+", "تبويب جديد",
                    v -> newTab(this, home));
            TextView menu = chip(c, "⋮", "قائمة المتصفح", v -> showMenu());
            if (card) {
                // بطاقة مدمجة هادية: رجوع + تحديث + عنوان بس، من غير
                // تبويبات/قائمة تزحم الشاشة (الدوال لسه شغالة برمجياً)
                plus.setVisibility(View.GONE);
                menu.setVisibility(View.GONE);
            }
            bar.addView(plus);
            bar.addView(menu);
            addView(bar);

            // شريط بحث في الصفحة (مخفي لحد ما يتفتح)
            findBar = new LinearLayout(c);
            findBar.setOrientation(HORIZONTAL);
            findBar.setGravity(Gravity.CENTER_VERTICAL);
            findBar.setPadding(dp(c, 8), dp(c, 2), dp(c, 8), dp(c, 6));
            findBar.setVisibility(View.GONE);
            findInput = new EditText(c);
            findInput.setSingleLine(true);
            findInput.setHint("ابحث في الصفحة");
            findInput.setTextSize(14);
            findInput.setTextColor(chromeText);
            findInput.setHintTextColor(chromeDim);
            findInput.setBackground(SahlUI.rounded(chromeField, 22, c));
            findInput.setPadding(dp(c, 16), dp(c, 8), dp(c, 16), dp(c, 8));
            findInput.setImeOptions(EditorInfo.IME_ACTION_SEARCH);
            findInput.setOnEditorActionListener((v, a, e) -> {
                runFind(findInput.getText().toString());
                return true;
            });
            findBar.addView(findInput, new LinearLayout.LayoutParams(
                    0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
            findCount = chip(c, "0/0", "عدد النتائج", v -> {});
            findBar.addView(findCount);
            findBar.addView(chip(c, "▲", "النتيجة السابقة",
                    v -> findNext(this, false)));
            findBar.addView(chip(c, "▼", "النتيجة التالية",
                    v -> findNext(this, true)));
            findBar.addView(chip(c, "✕", "قفل البحث",
                    v -> closeFind(this)));
            addView(findBar);

            progress = new ProgressBar(c, null,
                    android.R.attr.progressBarStyleHorizontal);
            progress.setMax(100);
            progress.setProgressTintList(
                    ColorStateList.valueOf(SahlUI.ACCENT));
            progress.setVisibility(View.GONE);
            addView(progress, new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, dp(c, 3)));

            holder = new FrameLayout(c);
            FrameLayout stage = new FrameLayout(c);
            stage.addView(holder, new FrameLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.MATCH_PARENT));
            stage.addView(buildErrorPanel(c), new FrameLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.MATCH_PARENT));
            addView(stage, new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));
            newTabInternal(home, false, "");
            // بروكسي محفوظ من جلسة قبل كده: طبّقه لو androidx.webkit
            // موجودة، من غير ما نزعج المستخدم برسالة عند الفتح.
            String savedProxy = prefs().getString("proxy", "");
            if (!savedProxy.isEmpty()) applyProxy(getContext(), savedProxy);
        }

        TextView chip(Context c, String label, String desc,
                      OnClickListener click) {
            TextView t = new TextView(c);
            t.setText(label);
            t.setTextSize(label.length() > 2 ? 12 : 17);
            t.setGravity(Gravity.CENTER);
            t.setTextColor(chromeText);
            t.setContentDescription(desc);
            t.setBackground(SahlUI.rounded(chromeChip, 18, c));
            t.setPadding(dp(c, 12), dp(c, 6), dp(c, 12), dp(c, 6));
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT);
            p.setMargins(dp(c, 2), 0, dp(c, 2), 0);
            t.setLayoutParams(p);
            t.setOnClickListener(click);
            return t;
        }

        Tab tab() { return tabs.isEmpty() ? null : tabs.get(current); }
        WebView web() { Tab t = tab(); return t == null ? null : t.web; }

        /** خيارات بطاقة_ويب: رقم = ارتفاع، أو قاموس عربي/إنجليزي. */
        String applyCardOptions(Object options) {
            if (options instanceof Number) {
                cardHeightDp = clampHeight((int) SahlRT.num(options));
                return "";
            }
            if (!(options instanceof Map)) return "";
            Map<?, ?> o = (Map<?, ?>) options;
            Object h = firstOf(o, "ارتفاع", "height");
            if (h != null) cardHeightDp = clampHeight((int) SahlRT.num(h));
            Object bar = firstOf(o, "شريط", "toolbar");
            if (bar != null) toolbarVisible = SahlRT.truthy(bar);
            Object js = firstOf(o, "جافاسكربت", "javascript", "js");
            if (js != null) jsEnabled = SahlRT.truthy(js);
            Object dark = firstOf(o, "داكن", "dark");
            if (dark instanceof Boolean) darkMode = (Boolean) dark ? 1 : 0;
            else if (dark != null) {
                String d = SahlRT.text(dark).trim().toLowerCase();
                if (d.equals("داكن") || d.equals("dark")) darkMode = 1;
                else if (d.equals("فاتح") || d.equals("light")) darkMode = 0;
                else darkMode = -1; // تلقائي/auto: يتبع سمة التطبيق
            }
            if (darkMode == 1) {
                chromeBg = 0xFF171A18;
                chromeChip = 0xFF232723;
                chromeField = 0xFF232723;
                chromeText = 0xFFF2F2EE;
                chromeDim = 0xFFB8BDB6;
            }
            Object bridge = firstOf(o, "جسر", "bridge");
            if (bridge != null) bridgeFn = bridge;
            Object hosts = firstOf(o, "نطاقات_الجسر", "bridge_hosts",
                    "bridgeHosts");
            if (hosts instanceof List) {
                for (Object x : (List<?>) hosts)
                    bridgeHosts.add(SahlRT.text(x).trim().toLowerCase());
            } else if (hosts != null) {
                for (String x : SahlRT.text(hosts).split(","))
                    if (!x.trim().isEmpty())
                        bridgeHosts.add(x.trim().toLowerCase());
            }
            Object title = firstOf(o, "عنوان", "title");
            return title == null ? "" : SahlRT.text(title);
        }

        static Object firstOf(Map<?, ?> o, String... keys) {
            for (String k : keys) if (o.containsKey(k)) return o.get(k);
            return null;
        }

        static int clampHeight(int h) {
            return Math.max(160, Math.min(720, h <= 0 ? 320 : h));
        }

        boolean wantsDark() {
            return darkMode == 1 || (darkMode < 0 && cardMode
                    && Boolean.TRUE.equals(SahlUI.isDarkMode()));
        }

        void applyDark(WebView w) {
            if (android.os.Build.VERSION.SDK_INT >= 29) {
                w.getSettings().setForceDark(wantsDark()
                        ? WebSettings.FORCE_DARK_ON
                        : WebSettings.FORCE_DARK_OFF);
            }
        }

        /** لوحة خطأ/أوفلاين للبطاقة (بدل لعبة المتصفح الكامل). */
        LinearLayout buildErrorPanel(Context c) {
            errorPanel = new LinearLayout(c);
            errorPanel.setOrientation(VERTICAL);
            errorPanel.setGravity(Gravity.CENTER);
            errorPanel.setPadding(dp(c, 24), dp(c, 24), dp(c, 24), dp(c, 24));
            errorPanel.setBackgroundColor(chromeBg);
            errorPanel.setVisibility(View.GONE);
            errorTitle = new TextView(c);
            errorTitle.setText("مفيش اتصال");
            errorTitle.setTextSize(18);
            errorTitle.setGravity(Gravity.CENTER);
            errorTitle.setTextColor(chromeText);
            errorPanel.addView(errorTitle);
            errorText = new TextView(c);
            errorText.setText("الصفحة ماتحملتش. اتأكد من الشبكة وحاول تاني.");
            errorText.setTextSize(14);
            errorText.setGravity(Gravity.CENTER);
            errorText.setTextColor(chromeDim);
            errorText.setPadding(0, dp(c, 8), 0, dp(c, 16));
            errorPanel.addView(errorText);
            TextView retry = chip(c, "حاول تاني", "إعادة تحميل الصفحة",
                    v -> {
                        hideCardError();
                        if (web() != null) {
                            if (!errorForUrl.isEmpty()
                                    && !errorForUrl.startsWith("about:"))
                                web().loadUrl(errorForUrl);
                            else web().reload();
                        }
                    });
            retry.setTextSize(15);
            LinearLayout.LayoutParams rp = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT);
            rp.gravity = Gravity.CENTER_HORIZONTAL;
            errorPanel.addView(retry, rp);
            return errorPanel;
        }

        void showCardError(String url, String title, String message) {
            lastError = message;
            errorForUrl = url == null ? "" : url;
            if (errorPanel != null) {
                errorTitle.setText(title);
                errorText.setText(message);
                errorPanel.setVisibility(View.VISIBLE);
            }
            progress.setVisibility(View.GONE);
        }

        void hideCardError() {
            lastError = "";
            if (errorPanel != null) errorPanel.setVisibility(View.GONE);
        }

        /**
         * جسر جافاسكربت الآمن: الصفحة تنادي Sahl.postMessage("نص") بس.
         * مفيش وصول لملفات/نوايا/انعكاس، والرسالة بتتوصل لدالة سهل
         * بس لو الصفحة الحالية https (ونطاقها مسموح لو اتحددت
         * نطاقات) وحجمها ≤ 8192 حرف. الجسر مش بيتركب إلا بنداء
         * صريح (جسر_ويب أو خيار «جسر»)، وبيتشال بـاقفل_جسر_ويب.
         */
        final class Bridge {
            @JavascriptInterface
            public boolean postMessage(String message) {
                if (bridgeFn == null || message == null
                        || message.length() > 8192) return false;
                String url = currentPageUrl;
                if (url == null || !url.startsWith("https://")) return false;
                if (!bridgeHosts.isEmpty()) {
                    String host = Uri.parse(url).getHost();
                    if (host == null) return false;
                    host = host.toLowerCase();
                    boolean allowed = false;
                    for (String h : bridgeHosts) {
                        if (host.equals(h) || host.endsWith("." + h)) {
                            allowed = true;
                            break;
                        }
                    }
                    if (!allowed) return false;
                }
                final Object fn = bridgeFn;
                final String msg = message;
                final String pageUrl = url;
                Browser.this.post(() -> {
                    try { SahlRT.callFn(fn, msg, pageUrl); }
                    catch (Exception ignored) {}
                });
                return true;
            }
        }

        void installBridge(WebView w) {
            if (bridgeFn != null) {
                w.getSettings().setJavaScriptEnabled(true);
                w.addJavascriptInterface(new Bridge(), "Sahl");
            }
        }

        WebView makeWebView(boolean incognito) {
            Context c = getContext();
            WebView w = new WebView(c);
            WebSettings s = w.getSettings();
            s.setJavaScriptEnabled(jsEnabled || bridgeFn != null);
            applyDark(w);
            // تحصين WebView: مفيش وصول لملفات الجهاز أو محتوى
            // التطبيقات التانية من صفحات الويب، ومفيش محتوى مختلط
            // http جوه https، والموقع الجغرافي للويب مقفول (الموقع
            // الحقيقي بييجي من موقعي() بإذن صريح، مش من صفحة).
            s.setAllowFileAccess(false);
            s.setAllowContentAccess(false);
            s.setAllowFileAccessFromFileURLs(false);
            s.setAllowUniversalAccessFromFileURLs(false);
            s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
            s.setGeolocationEnabled(allowLocation);
            if (android.os.Build.VERSION.SDK_INT >= 26)
                s.setSafeBrowsingEnabled(true);
            WebView.setWebContentsDebuggingEnabled(false);
            s.setBuiltInZoomControls(true);
            s.setDisplayZoomControls(false);
            s.setLoadWithOverviewMode(true);
            s.setUseWideViewPort(true);
            s.setMediaPlaybackRequiresUserGesture(false);
            if (incognito) {
                // تخفي WebView الصريح: من غير كاش ولا تخزين DOM
                // ولا قاعدة بيانات ولا بيانات نماذج ولا كوكيز
                // طرف تالت. كوكيز الطرف الأول مشتركة (حد WebView).
                s.setDomStorageEnabled(false);
                s.setDatabaseEnabled(false);
                s.setCacheMode(WebSettings.LOAD_NO_CACHE);
                s.setSaveFormData(false);
                CookieManager.getInstance().setAcceptThirdPartyCookies(w, false);
            } else {
                s.setDomStorageEnabled(true);
                s.setDatabaseEnabled(true);
                CookieManager.getInstance().setAcceptCookie(true);
                CookieManager.getInstance().setAcceptThirdPartyCookies(w, true);
            }
            w.setFindListener((activeMatchOrdinal, numberOfMatches, isDone) -> {
                if (w == web()) {
                    findCount.setText(numberOfMatches == 0 ? "0/0"
                            : (activeMatchOrdinal + 1) + "/" + numberOfMatches);
                }
            });
            w.setWebViewClient(new WebViewClient() {
                @Override public void onPageStarted(WebView view, String url,
                                                    Bitmap favicon) {
                    if (view == web()) {
                        currentPageUrl = url == null ? "" : url;
                        if (!url.startsWith("data:")) address.setText(url);
                        if (cardMode && !url.equals(errorForUrl))
                            hideCardError();
                    }
                }
                @Override public void onPageFinished(WebView view, String url) {
                    Tab t = tabOf(view);
                    if (view == web()) {
                        currentPageUrl = url == null ? "" : url;
                        if (!url.startsWith("data:")) address.setText(url);
                    }
                    if (t != null && !t.incognito && !t.offlineShown)
                        saveHistory(url, view.getTitle());
                    injectExtensions(view);
                    if (onPage != null) {
                        try { SahlRT.callFn(onPage, url,
                                view.getTitle() == null ? "" : view.getTitle()); }
                        catch (Exception ignored) {}
                    }
                }
                @Override public void onReceivedSslError(WebView view,
                        SslErrorHandler handler, SslError error) {
                    // شهادة مش موثوقة: إلغاء دايماً، مفيش «كمل على أي حال»
                    handler.cancel();
                    if (onErrorFn != null) {
                        try { SahlRT.callFn(onErrorFn,
                                view.getUrl() == null ? "" : view.getUrl(),
                                "شهادة أمان مش موثوقة"); }
                        catch (Exception ignored) {}
                    }
                    if (cardMode && view == web()) {
                        showCardError(view.getUrl(), "اتصال مش آمن",
                                "شهادة أمان الموقع مش موثوقة، فوقفنا "
                                + "التحميل. اتأكد من العنوان وحاول تاني.");
                    } else if (view == web()) {
                        SahlUI.toast("شهادة أمان الموقع مش موثوقة — اتوقف التحميل");
                    }
                }
                @Override public void onReceivedError(WebView view,
                        WebResourceRequest request, WebResourceError error) {
                    if (!request.isForMainFrame()) return;
                    if (onErrorFn != null) {
                        try { SahlRT.callFn(onErrorFn,
                                request.getUrl().toString(),
                                error.getDescription() == null ? ""
                                    : error.getDescription().toString()); }
                        catch (Exception ignored) {}
                    }
                    if (cardMode) {
                        // بطاقة مدمجة: حالة خطأ/أوفلاين هادية بزر إعادة
                        boolean offline = !isOnline(getContext());
                        showCardError(request.getUrl().toString(),
                                offline ? "مفيش اتصال" : "الصفحة ماتحملتش",
                                offline
                                    ? "مفيش شبكة دلوقتي. لما ترجع دوس "
                                      + "«حاول تاني»."
                                    : "حصل خطأ أثناء تحميل الصفحة. "
                                      + "اتأكد من العنوان وحاول تاني.");
                        return;
                    }
                    // مفيش شبكة: صفحة لعبة أوفلاين بدل صفحة خطأ فاضية
                    Tab t = tabOf(view);
                    if (request.isForMainFrame() && t != null
                            && !t.offlineShown && !isOnline(getContext())) {
                        t.offlineShown = true;
                        view.loadDataWithBaseURL("about:offline-game",
                                offlineGameHtml(), "text/html", "utf-8", null);
                        if (view == web())
                            SahlUI.toast("مفيش شبكة — دي لعبة أوفلاين لحد ما ترجع");
                    }
                }
                @Override public boolean shouldOverrideUrlLoading(WebView view,
                        WebResourceRequest request) {
                    String url = request.getUrl().toString();
                    if (url.startsWith("https://")) return false;
                    if (url.startsWith("http://")) {
                        // cleartext مقفول في المانيفست: رقّي لـhttps
                        // بدل صفحة خطأ (أغلب المواقع بتدعمه)
                        view.loadUrl("https://" + url.substring(7));
                        return true;
                    }
                    // مخططات خارجية مسموحة بس: صفحة ويب ماتقدرش
                    // تفتح intent:// أو file:// أو مكونات تطبيقات
                    String scheme = request.getUrl().getScheme();
                    if (scheme != null && (scheme.equals("tel")
                            || scheme.equals("mailto")
                            || scheme.equals("sms")
                            || scheme.equals("smsto")
                            || scheme.equals("geo")
                            || scheme.equals("market"))) {
                        try {
                            Intent i = new Intent(Intent.ACTION_VIEW,
                                    Uri.parse(url));
                            i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                            getContext().startActivity(i);
                        } catch (Exception ignored) {}
                    }
                    return true;
                }
            });
            w.setWebChromeClient(new WebChromeClient() {
                @Override public void onProgressChanged(WebView view, int p) {
                    if (view == web()) {
                        loadingProgress = p;
                        if (onProgressFn != null) {
                            try { SahlRT.callFn(onProgressFn,
                                    (long) p,
                                    view.getUrl() == null ? ""
                                        : view.getUrl()); }
                            catch (Exception ignored) {}
                        }
                        progress.setProgress(p);
                        progress.setVisibility(p >= 100
                                || errorPanel.getVisibility() == View.VISIBLE
                                ? View.GONE : View.VISIBLE);
                    }
                }
                @Override public void onReceivedTitle(WebView view, String title) {
                    if (view == web()) refreshChrome();
                }
                @Override public void onPermissionRequest(
                        android.webkit.PermissionRequest request) {
                    // سياسة اذونات_ويب: رفض افتراضي، والسماح
                    // للموارد المعلنة بس (كاميرا/ميكروفون)
                    java.util.List<String> granted =
                            new java.util.ArrayList<>();
                    for (String resource : request.getResources()) {
                        if (resource.equals(android.webkit
                                .PermissionRequest
                                .RESOURCE_VIDEO_CAPTURE)
                                && allowCamera)
                            granted.add(resource);
                        else if (resource.equals(android.webkit
                                .PermissionRequest
                                .RESOURCE_AUDIO_CAPTURE)
                                && allowMicrophone)
                            granted.add(resource);
                    }
                    if (granted.isEmpty()) request.deny();
                    else request.grant(granted.toArray(
                            new String[0]));
                }
                @Override public void onGeolocationPermissionsShowPrompt(
                        String origin,
                        android.webkit.GeolocationPermissions
                                .Callback callback) {
                    callback.invoke(origin, allowLocation, false);
                }
            });
            w.setDownloadListener(new DownloadListener() {
                @Override public void onDownloadStart(String url, String userAgent,
                        String contentDisposition, String mimeType,
                        long contentLength) {
                    Tab t = tabOf(w);
                    if (onDownloadFn != null) {
                        try { SahlRT.callFn(onDownloadFn, url,
                                mimeType == null ? "" : mimeType,
                                contentLength); }
                        catch (Exception ignored) {}
                    }
                    download(getContext(), url, contentDisposition, mimeType,
                            Browser.this, t == null || !t.incognito);
                }
            });
            installBridge(w);
            return w;
        }

        Tab tabOf(WebView w) {
            for (Tab t : tabs) if (t.web == w) return t;
            return null;
        }

        void newTabInternal(String url, boolean incognito, String group) {
            Tab t = new Tab(makeWebView(incognito), incognito);
            t.group = group == null ? "" : group;
            tabs.add(t);
            current = tabs.size() - 1;
            showCurrent();
            t.web.loadUrl(normalize(url));
        }

        void showCurrent() {
            holder.removeAllViews();
            Tab t = tab();
            if (t != null) {
                holder.addView(t.web, new FrameLayout.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT,
                        ViewGroup.LayoutParams.MATCH_PARENT));
                if (t.web.getUrl() != null
                        && !t.web.getUrl().startsWith("data:"))
                    address.setText(t.web.getUrl());
            }
            refreshChrome();
        }

        void refreshChrome() {
            tabLabel.setText(String.valueOf(tabs.size()));
            Tab t = tab();
            incognitoLabel.setVisibility(
                    t != null && t.incognito ? View.VISIBLE : View.GONE);
        }

        /** قفل تبويب وتنضيفه؛ المتخفي بيتمسح كاشه وسجله ونماذجه. */
        void destroyTab(Tab t) {
            try {
                if (t.incognito) {
                    t.web.clearCache(true);
                    t.web.clearHistory();
                    t.web.clearFormData();
                }
                t.web.stopLoading();
                t.web.destroy();
            } catch (Exception ignored) {}
        }

        void ensureOneTab() {
            if (tabs.isEmpty()) newTabInternal(home, false, "");
            else {
                current = Math.max(0, Math.min(current, tabs.size() - 1));
                showCurrent();
            }
        }

        void injectExtensions(WebView w) {
            for (String ext : extensions) {
                String[] parts = ext.split("\0", 2);
                if (parts.length == 2 && !disabledExt.contains(parts[0])) {
                    w.evaluateJavascript(
                            "try{" + parts[1] + "}catch(e){}", null);
                }
            }
        }

        SharedPreferences prefs() {
            return getContext().getSharedPreferences("sahl_web",
                    Context.MODE_PRIVATE);
        }

        void saveHistory(String url, String title) {
            if (url == null || url.startsWith("about:")
                    || url.startsWith("data:")) return;
            String old = prefs().getString("history", "");
            String entry = (title == null || title.isEmpty() ? url : title)
                    + "\t" + url;
            StringBuilder sb = new StringBuilder(entry);
            for (String line : old.split("\n")) {
                if (!line.isEmpty() && !line.endsWith("\t" + url)) {
                    sb.append("\n").append(line);
                }
            }
            String[] lines = sb.toString().split("\n");
            StringBuilder trimmed = new StringBuilder();
            for (int i = 0; i < Math.min(lines.length, 200); i++) {
                if (i > 0) trimmed.append("\n");
                trimmed.append(lines[i]);
            }
            prefs().edit().putString("history", trimmed.toString()).apply();
        }

        void runFind(String text) {
            if (web() == null) return;
            if (text == null || text.isEmpty()) {
                web().clearMatches();
                findCount.setText("0/0");
                return;
            }
            web().findAllAsync(text);
        }

        // ---------- واجهات الحوارات (قائمة/تبويبات/سجل/مفضلة/تنزيلات) ----------
        void showMenu() {
            Tab t = tab();
            final String[] items = {
                "تبويب جديد",
                "تبويب متخفي جديد",
                "التبويبات والمجموعات",
                "حط التبويب ده في مجموعة",
                "بحث في الصفحة",
                "وضع سطح المكتب: " + (t != null && t.desktop ? "شغال" : "مقفل"),
                "السجل",
                "المفضلة",
                "التنزيلات",
                "إعدادات البروكسي",
                isOnline(getContext()) ? "لعبة الأوفلاين" : "لعبة الأوفلاين (مفيش شبكة)",
                "اقفل كل التبويبات المتخفية",
            };
            try {
                new AlertDialog.Builder(getContext())
                        .setTitle("المتصفح")
                        .setItems(items, (d, which) -> {
                            switch (which) {
                                case 0: newTab(this, home); break;
                                case 1: newIncognitoTab(this, home); break;
                                case 2: showTabsDialog(); break;
                                case 3: showGroupNameDialog(); break;
                                case 4: findInPage(this, ""); break;
                                case 5: setDesktop(this,
                                        !(tab() != null && tab().desktop)); break;
                                case 6: showHistoryDialog(); break;
                                case 7: showBookmarksDialog(); break;
                                case 8: showDownloadsDialog(); break;
                                case 9: showProxyDialog(); break;
                                case 10: offlineGame(this); break;
                                case 11: closeIncognito(this); break;
                            }
                        }).show();
            } catch (Exception e) {
                SahlUI.toast("التبويبات المفتوحة: " + tabs.size());
            }
        }

        void showTabsDialog() {
            List<String> labels = new ArrayList<>();
            for (int i = 0; i < tabs.size(); i++) {
                Tab t = tabs.get(i);
                String title = t.web.getTitle();
                String url = t.web.getUrl();
                StringBuilder sb = new StringBuilder();
                if (i == current) sb.append("● ");
                sb.append(title == null || title.isEmpty()
                        ? (url == null ? "تبويب " + (i + 1) : url) : title);
                if (t.incognito) sb.append(" — متخفي");
                if (!t.group.isEmpty()) sb.append(" — مجموعة: ").append(t.group);
                labels.add(sb.toString());
            }
            // ملخص المجموعات تحت التبويبات
            List<Object> groups = tabGroupList(this);
            try {
                new AlertDialog.Builder(getContext())
                        .setTitle("التبويبات (" + tabs.size() + ")"
                                + (groups.isEmpty() ? ""
                                   : " — المجموعات: " + groups.size()))
                        .setItems(labels.toArray(new String[0]), (d, which) -> {
                            current = which;
                            showCurrent();
                        })
                        .setNeutralButton("اقفل الحالي", (d, w) -> closeTab(this))
                        .setPositiveButton("تبويب جديد",
                                (d, w) -> newTab(this, home))
                        .setNegativeButton("إلغاء", null)
                        .show();
            } catch (Exception e) {
                SahlUI.toast("التبويبات المفتوحة: " + tabs.size()
                        + " — الحالي رقم " + (current + 1));
            }
        }

        void showGroupNameDialog() {
            EditText input = new EditText(getContext());
            input.setHint("اسم المجموعة (مثال: شغل)");
            Tab t = tab();
            if (t != null) input.setText(t.group);
            try {
                new AlertDialog.Builder(getContext())
                        .setTitle("مجموعة التبويب")
                        .setView(input)
                        .setPositiveButton("حفظ", (d, w) ->
                                setTabGroup(this, input.getText().toString()))
                        .setNegativeButton("إلغاء", null)
                        .show();
            } catch (Exception ignored) {}
        }

        void showHistoryDialog() {
            Context c = getContext();
            LinearLayout box = new LinearLayout(c);
            box.setOrientation(VERTICAL);
            EditText search = new EditText(c);
            search.setHint("ابحث في السجل");
            search.setSingleLine(true);
            box.addView(search);
            ListView list = new ListView(c);
            box.addView(list, new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, dp(c, 360)));
            List<String> entries = historyEntries(this, "");
            ArrayAdapter<String> adapter = new ArrayAdapter<>(c,
                    android.R.layout.simple_list_item_1,
                    historyLabels(entries));
            list.setAdapter(adapter);
            final List<String>[] shown = new List[]{entries};
            search.addTextChangedListener(new TextWatcher() {
                public void beforeTextChanged(CharSequence s, int a, int b,
                                              int count) {}
                public void onTextChanged(CharSequence s, int a, int b,
                                          int count) {
                    shown[0] = historyEntries(Browser.this, s.toString());
                    adapter.clear();
                    adapter.addAll(historyLabels(shown[0]));
                    adapter.notifyDataSetChanged();
                }
                public void afterTextChanged(Editable s) {}
            });
            try {
                AlertDialog dialog = new AlertDialog.Builder(c)
                        .setTitle("السجل")
                        .setView(box)
                        .setNegativeButton("إلغاء", null)
                        .setNeutralButton("مسح السجل", (d, w) -> {
                            clearHistory(this);
                            SahlUI.toast("اتمسح السجل");
                        }).create();
                list.setOnItemClickListener((parent, view, pos, id) -> {
                    String[] parts = shown[0].get(pos).split("\t", 2);
                    if (parts.length == 2) load(this, parts[1]);
                    dialog.dismiss();
                });
                dialog.show();
            } catch (Exception e) {
                SahlUI.toast("في السجل " + entries.size() + " صفحة");
            }
        }

        void showBookmarksDialog() {
            List<Object> folders = bookmarkFolderList(this);
            List<String> labels = new ArrayList<>();
            for (Object f : folders) {
                String[] p = String.valueOf(f).split("\t", 2);
                labels.add((p[0].isEmpty() ? "من غير مجلد" : p[0])
                        + " (" + (p.length > 1 ? p[1] : "0") + ")");
            }
            if (labels.isEmpty()) {
                SahlUI.toast("المفضلة فاضية");
                return;
            }
            try {
                new AlertDialog.Builder(getContext())
                        .setTitle("المفضلة — اختر مجلد")
                        .setItems(labels.toArray(new String[0]), (d, which) -> {
                            String folder = String.valueOf(folders.get(which))
                                    .split("\t", 2)[0];
                            showBookmarkFolderDialog(folder);
                        })
                        .setNegativeButton("إلغاء", null)
                        .show();
            } catch (Exception ignored) {}
        }

        void showBookmarkFolderDialog(String folder) {
            List<String> entries = bookmarkEntries(this, folder);
            List<String> labels = new ArrayList<>();
            for (String e : entries) labels.add(e.split("\t", 2)[0]);
            try {
                new AlertDialog.Builder(getContext())
                        .setTitle(folder.isEmpty() ? "المفضلة" : folder)
                        .setItems(labels.toArray(new String[0]), (d, which) -> {
                            String[] p = entries.get(which).split("\t", 2);
                            if (p.length == 2) load(this, p[1]);
                        })
                        .setNegativeButton("رجوع", (d, w) -> showBookmarksDialog())
                        .show();
            } catch (Exception ignored) {}
        }

        void showDownloadsDialog() {
            List<Object> items = downloadList(this);
            List<String> labels = new ArrayList<>();
            for (Object o : items) {
                String[] p = String.valueOf(o).split("\t", -1);
                labels.add(p[0] + (p.length > 2 ? " — " + p[2] : ""));
            }
            if (labels.isEmpty()) labels.add("مفيش تنزيلات مسجلة لسه");
            try {
                new AlertDialog.Builder(getContext())
                        .setTitle("التنزيلات")
                        .setItems(labels.toArray(new String[0]), (d, which) -> {
                            try {
                                Intent i = new Intent(
                                        DownloadManager.ACTION_VIEW_DOWNLOADS);
                                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                                getContext().startActivity(i);
                            } catch (Exception ignored) {}
                        })
                        .setNeutralButton("مسح السجل", (d, w) -> {
                            clearDownloads(this);
                            SahlUI.toast("اتمسح سجل التنزيلات (الملفات زي ما هي)");
                        })
                        .setNegativeButton("إلغاء", null)
                        .show();
            } catch (Exception e) {
                SahlUI.toast("التنزيلات المسجلة: " + items.size());
            }
        }

        void showProxyDialog() {
            EditText input = new EditText(getContext());
            input.setHint("host:port — مثال 127.0.0.1:8080");
            input.setSingleLine(true);
            input.setText(prefs().getString("proxy", ""));
            try {
                new AlertDialog.Builder(getContext())
                        .setTitle("بروكسي المتصفح (مش VPN)")
                        .setMessage("بيتطبق فعلياً بس لو تبعية androidx.webkit "
                                + "مربوطة (ProxyController). من غيرها بيتحفظ "
                                + "الإعداد وبيتقالك إنه مش مطبق.")
                        .setView(input)
                        .setPositiveButton("تطبيق", (d, w) ->
                                setProxy(this, input.getText().toString()))
                        .setNeutralButton("مسح", (d, w) -> clearProxy(this))
                        .setNegativeButton("إلغاء", null)
                        .show();
            } catch (Exception ignored) {}
        }
    }

    // ---------- شبكة / VPN (كشف بس، مش نفق) ----------
    /** هل فيه شبكة إنترنت دلوقتي؟ محتاج ACCESS_NETWORK_STATE. */
    public static boolean isOnline(Context c) {
        if (c == null) return false;
        try {
            ConnectivityManager cm = (ConnectivityManager)
                    c.getSystemService(Context.CONNECTIVITY_SERVICE);
            if (cm == null) return false;
            Network net = cm.getActiveNetwork();
            if (net == null) return false;
            NetworkCapabilities caps = cm.getNetworkCapabilities(net);
            return caps != null && caps.hasCapability(
                    NetworkCapabilities.NET_CAPABILITY_INTERNET);
        } catch (Exception e) {
            return false;
        }
    }

    public static Object isOnline() {
        return isOnline(SahlRT.activity);
    }

    /**
     * هل الشبكة الحالية VPN شغال من تطبيق/نظام بره سهل؟
     * ده كشف حالة بس: سهل مفيهاش VpnService ولا بتعمل نفق،
     * والبروكسي مش VPN. شوف docs/browser.md.
     */
    public static Object vpnActive() {
        Context c = SahlRT.activity;
        if (c == null) return false;
        try {
            ConnectivityManager cm = (ConnectivityManager)
                    c.getSystemService(Context.CONNECTIVITY_SERVICE);
            if (cm == null) return false;
            Network net = cm.getActiveNetwork();
            NetworkCapabilities caps = net == null ? null
                    : cm.getNetworkCapabilities(net);
            return caps != null && caps.hasTransport(
                    NetworkCapabilities.TRANSPORT_VPN);
        } catch (Exception e) {
            return false;
        }
    }

    static String normalize(Object raw) {
        String url = SahlRT.text(raw).trim();
        if (url.isEmpty()) return "about:blank";
        // تحصين: http المكشوف بيترقى https (cleartext مقفول في
        // المانيفست)، وfile:// مرفوض — المتصفح مايقراش ملفات الجهاز
        if (url.startsWith("http://"))
            return "https://" + url.substring(7);
        if (url.startsWith("file://") || url.startsWith("content://"))
            return "about:blank";
        if (url.startsWith("https://")
                || url.startsWith("about:") || url.startsWith("data:"))
            return url;
        if (url.contains(" ") || !url.contains(".")) {
            return "https://duckduckgo.com/?q=" + Uri.encode(url);
        }
        return "https://" + url;
    }

    /** لعبة أوفلاين بسيطة: اصطاد النجمة قبل ما الوقت يخلص. */
    static String offlineGameHtml() {
        return "<!doctype html><html lang='ar' dir='rtl'><head>"
            + "<meta charset='utf-8'><meta name='viewport' "
            + "content='width=device-width,initial-scale=1'>"
            + "<title>لعبة الأوفلاين</title><style>"
            + "body{font-family:sans-serif;background:#FBFBF9;color:#1B1B19;"
            + "margin:0;padding:20px;text-align:center}"
            + "#box{position:relative;height:62vh;background:#F1F1EE;"
            + "border-radius:20px;overflow:hidden}"
            + "#star{position:absolute;width:56px;height:56px;border:0;"
            + "border-radius:50%;background:#2F6B45;color:#fff;font-size:26px}"
            + "button.act{background:#2F6B45;color:#fff;border:0;"
            + "border-radius:22px;padding:12px 26px;font-size:16px}"
            + "</style></head><body>"
            + "<h2>مفيش شبكة دلوقتي</h2>"
            + "<p>العب لحد ما ترجع: دوس على النجمة كل ما تظهر. "
            + "عندك 30 ثانية.</p>"
            + "<p>النقاط: <b id='score'>0</b> — الوقت: <b id='time'>30</b></p>"
            + "<div id='box'><button id='star'>★</button></div>"
            + "<p><button class='act' onclick='start()'>العب من الأول</button></p>"
            + "<script>var score=0,time=30,timer=null;"
            + "var star=document.getElementById('star'),"
            + "box=document.getElementById('box');"
            + "function move(){star.style.left=Math.random()*"
            + "(box.clientWidth-60)+'px';star.style.top=Math.random()*"
            + "(box.clientHeight-60)+'px';}"
            + "star.onclick=function(){if(time<=0)return;score++;"
            + "document.getElementById('score').textContent=score;move();};"
            + "function start(){score=0;time=30;"
            + "document.getElementById('score').textContent=0;"
            + "document.getElementById('time').textContent=30;move();"
            + "clearInterval(timer);timer=setInterval(function(){time--;"
            + "document.getElementById('time').textContent=time;"
            + "if(time<=0){clearInterval(timer);"
            + "document.getElementById('time').textContent='خلصت! نقاطك '+score;}"
            + "},1000);}"
            + "start();</script></body></html>";
    }

    // ---------- تنزيلات ----------
    static long download(Context c, String url, String disposition,
                         String mime, Browser br, boolean record) {
        if (url == null || !url.startsWith("https://")) {
            // تنزيل http المكشوف مرفوض (cleartext مقفول في المانيفست)
            SahlUI.toast("التنزيل لازم يكون من رابط https آمن");
            return -1;
        }
        try {
            DownloadManager.Request req =
                    new DownloadManager.Request(Uri.parse(url));
            String name = URLUtil.guessFileName(url, disposition, mime);
            req.setTitle(name);
            req.setNotificationVisibility(
                    DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
            req.setDestinationInExternalPublicDir(
                    Environment.DIRECTORY_DOWNLOADS, name);
            DownloadManager dm = (DownloadManager) c.getSystemService(
                    Context.DOWNLOAD_SERVICE);
            if (dm == null) return -1;
            long id = dm.enqueue(req);
            if (record && br != null) {
                String old = br.prefs().getString("downloads", "");
                String entry = id + "\t" + name + "\t" + url + "\t"
                        + System.currentTimeMillis();
                br.prefs().edit().putString("downloads",
                        old.isEmpty() ? entry : entry + "\n" + old).apply();
            }
            SahlUI.toast("بدأ التنزيل: " + name);
            return id;
        } catch (Exception e) {
            SahlUI.toast("مش قادر أنزّل الملف");
            return -1;
        }
    }

    static String downloadStatus(Context c, long id) {
        try {
            DownloadManager dm = (DownloadManager) c.getSystemService(
                    Context.DOWNLOAD_SERVICE);
            if (dm == null) return "مسجل";
            Cursor cur = dm.query(
                    new DownloadManager.Query().setFilterById(id));
            if (cur == null || !cur.moveToFirst()) {
                if (cur != null) cur.close();
                return "مش موجود في مدير التنزيلات";
            }
            int status = cur.getInt(cur.getColumnIndexOrThrow(
                    DownloadManager.COLUMN_STATUS));
            long done = cur.getLong(cur.getColumnIndexOrThrow(
                    DownloadManager.COLUMN_BYTES_DOWNLOADED_SO_FAR));
            long total = cur.getLong(cur.getColumnIndexOrThrow(
                    DownloadManager.COLUMN_TOTAL_SIZE_BYTES));
            cur.close();
            switch (status) {
                case DownloadManager.STATUS_SUCCESSFUL: return "خلص";
                case DownloadManager.STATUS_FAILED: return "فشل";
                case DownloadManager.STATUS_PAUSED: return "واقف مؤقتاً";
                case DownloadManager.STATUS_PENDING: return "في الانتظار";
                case DownloadManager.STATUS_RUNNING:
                    return total > 0
                            ? "بيتنزل " + (done * 100 / total) + "%"
                            : "بيتنزل";
                default: return "مسجل";
            }
        } catch (Exception e) {
            return "مسجل";
        }
    }

    // ---------- بروكسي WebView عبر androidx.webkit (انعكاس) ----------
    static boolean validProxy(String hostPort) {
        if (hostPort == null) return false;
        String[] p = hostPort.trim().split(":", 2);
        if (p.length != 2 || p[0].isEmpty() || p[0].contains(" ")
                || p[0].contains("/")) return false;
        try {
            int port = Integer.parseInt(p[1].trim());
            return port >= 1 && port <= 65535;
        } catch (Exception e) {
            return false;
        }
    }

    /**
     * تطبيق بروكسي على WebView بـProxyController لو androidx.webkit
     * مربوطة في التطبيق. WebView نفسه مفيهوش API عام للبروكسي،
     * فمن غير التبعية بترجع false بصراحة بدل ادعاء كاذب.
     */
    static boolean applyProxy(Context c, String hostPort) {
        try {
            Class<?> feature = Class.forName("androidx.webkit.WebViewFeature");
            Object supported = feature.getMethod("isFeatureSupported",
                    String.class).invoke(null,
                    feature.getField("PROXY_OVERRIDE").get(null));
            if (!Boolean.TRUE.equals(supported)) return false;
            Class<?> builderCls =
                    Class.forName("androidx.webkit.ProxyConfig$Builder");
            Object builder = builderCls.getDeclaredConstructor().newInstance();
            builderCls.getMethod("addProxyRule", String.class)
                    .invoke(builder, hostPort.trim());
            Object config = builderCls.getMethod("build").invoke(builder);
            Class<?> controllerCls =
                    Class.forName("androidx.webkit.ProxyController");
            Object controller = controllerCls.getMethod("getInstance")
                    .invoke(null);
            Executor executor = android.os.Build.VERSION.SDK_INT >= 28
                    ? c.getMainExecutor()
                    : Executors.newSingleThreadExecutor();
            Method set = controllerCls.getMethod("setProxyOverride",
                    Class.forName("androidx.webkit.ProxyConfig"),
                    Executor.class, Runnable.class);
            set.invoke(controller, config, executor, (Runnable) () -> {});
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    static boolean clearProxyOverride(Context c) {
        try {
            Class<?> controllerCls =
                    Class.forName("androidx.webkit.ProxyController");
            Object controller = controllerCls.getMethod("getInstance")
                    .invoke(null);
            Executor executor = android.os.Build.VERSION.SDK_INT >= 28
                    ? c.getMainExecutor()
                    : Executors.newSingleThreadExecutor();
            controllerCls.getMethod("clearProxyOverride",
                    Executor.class, Runnable.class)
                    .invoke(controller, executor, (Runnable) () -> {});
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    private static Browser asBrowser(Object o) {
        return o instanceof Browser ? (Browser) o : null;
    }

    // ---------- واجهة سهل ----------
    public static Browser browser(ViewGroup parent, Object home) {
        Browser b = new Browser(parent.getContext(),
                home == null ? "https://duckduckgo.com" : SahlRT.text(home));
        parent.addView(b, SahlUI.lp(parent, 8));
        return b;
    }

    /**
     * بطاقة_ويب(رابط، خيارات؟): ويب مدمج جوه الشاشة — نفس متصفح
     * سهل (كل دواله شغالة عليها: افتتح_في_المتصفح/رجوع_متصفح/
     * حدث_المتصفح/رابط_الحالي/اعداد_متصفح...) بس بهيئة بطاقة:
     * حواف مدورة وقص للمحتوى، شريط هادي (رجوع/تحديث/عنوان)،
     * شريط تقدم، حالة خطأ/أوفلاين بزر إعادة، وداكن تلقائي بيتبع
     * سمة التطبيق. الخيارات رقم (ارتفاع dp) أو قاموس:
     * {"ارتفاع": 320, "عنوان": "…", "شريط": صح, "داكن": "تلقائي"|صح|غلط,
     *  "جافاسكربت": صح, "جسر": دالة(رسالة، رابط){},
     *  "نطاقات_الجسر": ["example.com"]}
     */
    public static Browser webCard(ViewGroup parent, Object url,
                                  Object options) {
        Context c = parent.getContext();
        Browser b = new Browser(c,
                url == null ? "about:blank" : SahlRT.text(url), true, options);
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(c, b.cardHeightDp));
        p.topMargin = dp(c, 8);
        parent.addView(b, p);
        return b;
    }

    /** جسر_ويب(بطاقة، دالة): تركيب جسر Sahl.postMessage الآمن صراحة. */
    public static Object webBridge(Object b, Object fn) {
        Browser br = asBrowser(b);
        if (br == null || fn == null) return false;
        br.bridgeFn = fn;
        for (Tab t : br.tabs) br.installBridge(t.web);
        return true;
    }

    /** اقفل_جسر_ويب(بطاقة): شيل الجسر من كل التبويبات فوراً. */
    public static Object removeWebBridge(Object b) {
        Browser br = asBrowser(b);
        if (br == null) return false;
        br.bridgeFn = null;
        for (Tab t : br.tabs) {
            try { t.web.removeJavascriptInterface("Sahl"); }
            catch (Exception ignored) {}
        }
        return true;
    }

    /** حالة_بطاقة_ويب(بطاقة): رابط/عنوان/تقدم/خطأ/داكن/جسر. */
    public static Object webCardState(Object b) {
        Browser br = asBrowser(b);
        Map<String, Object> out = new LinkedHashMap<>();
        String url = br == null ? "" : String.valueOf(currentUrl(b));
        String title = br == null ? "" : String.valueOf(currentTitle(b));
        long progress = br == null ? 0 : br.loadingProgress;
        String error = br == null ? "" : br.lastError;
        boolean dark = br != null && br.wantsDark();
        boolean bridge = br != null && br.bridgeFn != null;
        out.put("رابط", url); out.put("url", url);
        out.put("عنوان", title); out.put("title", title);
        out.put("تقدم", progress); out.put("progress", progress);
        out.put("بيحمل", progress > 0 && progress < 100);
        out.put("loading", progress > 0 && progress < 100);
        out.put("خطأ", error); out.put("error", error);
        out.put("داكن", dark); out.put("dark", dark);
        out.put("جسر", bridge); out.put("bridge", bridge);
        out.put("بطاقة", br != null && br.cardMode);
        out.put("card", br != null && br.cardMode);
        return out;
    }

    public static Object load(Object b, Object url) {
        Browser br = asBrowser(b);
        if (br != null && br.web() != null) {
            br.tab().offlineShown = false;
            br.hideCardError();
            br.web().loadUrl(normalize(url));
        }
        return url;
    }

    public static Object back(Object b) {
        Browser br = asBrowser(b);
        if (br != null && br.web() != null && br.web().canGoBack())
            br.web().goBack();
        return true;
    }

    public static Object forward(Object b) {
        Browser br = asBrowser(b);
        if (br != null && br.web() != null && br.web().canGoForward())
            br.web().goForward();
        return true;
    }

    public static Object reload(Object b) {
        Browser br = asBrowser(b);
        if (br != null && br.web() != null) {
            br.tab().offlineShown = false;
            br.hideCardError();
            br.web().reload();
        }
        return true;
    }

    public static Object stop(Object b) {
        Browser br = asBrowser(b);
        if (br != null && br.web() != null) br.web().stopLoading();
        return true;
    }

    public static Object currentUrl(Object b) {
        Browser br = asBrowser(b);
        return br != null && br.web() != null && br.web().getUrl() != null
                ? br.web().getUrl() : "";
    }

    public static Object currentTitle(Object b) {
        Browser br = asBrowser(b);
        return br != null && br.web() != null && br.web().getTitle() != null
                ? br.web().getTitle() : "";
    }

    public static Object newTab(Object b, Object url) {
        Browser br = asBrowser(b);
        if (br != null) br.newTabInternal(SahlRT.text(url), false, "");
        return br == null ? 0L : (long) br.tabs.size();
    }

    /** تبويب متخفي: من غير سجل/كاش/تخزين (حدود الكوكيز موثقة فوق). */
    public static Object newIncognitoTab(Object b, Object url) {
        Browser br = asBrowser(b);
        if (br != null) br.newTabInternal(SahlRT.text(url), true, "");
        return br == null ? 0L : (long) br.tabs.size();
    }

    public static Object isIncognito(Object b) {
        Browser br = asBrowser(b);
        return br != null && br.tab() != null && br.tab().incognito;
    }

    /** قفل كل التبويبات المتخفية وتنضيفها. بيرجع عدد اللي اتقفل. */
    public static Object closeIncognito(Object b) {
        Browser br = asBrowser(b);
        if (br == null) return 0L;
        int closed = 0;
        for (int i = br.tabs.size() - 1; i >= 0; i--) {
            if (br.tabs.get(i).incognito) {
                br.destroyTab(br.tabs.remove(i));
                closed++;
                if (br.current > i) br.current--;
            }
        }
        br.ensureOneTab();
        if (closed > 0) SahlUI.toast("اتقفل " + closed
                + " تبويب متخفي واتمسح كاشه وسجله");
        return (long) closed;
    }

    public static Object closeTab(Object b) {
        Browser br = asBrowser(b);
        if (br != null && br.tabs.size() > 1) {
            br.destroyTab(br.tabs.remove(br.current));
            br.current = Math.max(0, br.current - 1);
            br.showCurrent();
        }
        return br == null ? 0L : (long) br.tabs.size();
    }

    public static Object switchTab(Object b, Object index) {
        Browser br = asBrowser(b);
        if (br != null) {
            int i = (int) SahlRT.num(index);
            if (i >= 0 && i < br.tabs.size()) {
                br.current = i;
                br.showCurrent();
            }
        }
        return br == null ? 0L : (long) br.current;
    }

    public static Object tabCount(Object b) {
        Browser br = asBrowser(b);
        return br == null ? 0L : (long) br.tabs.size();
    }

    // ---------- مجموعات التبويبات ----------
    public static Object setTabGroup(Object b, Object name) {
        Browser br = asBrowser(b);
        if (br != null && br.tab() != null) {
            br.tab().group = SahlRT.text(name).trim();
            br.refreshChrome();
            return br.tab().group;
        }
        return "";
    }

    public static Object moveTabToGroup(Object b, Object index, Object name) {
        Browser br = asBrowser(b);
        if (br != null) {
            int i = (int) SahlRT.num(index);
            if (i >= 0 && i < br.tabs.size()) {
                br.tabs.get(i).group = SahlRT.text(name).trim();
                return br.tabs.get(i).group;
            }
        }
        return "";
    }

    public static Object currentTabGroup(Object b) {
        Browser br = asBrowser(b);
        return br != null && br.tab() != null ? br.tab().group : "";
    }

    /** قائمة "اسم المجموعة\tالعدد\tفهارس التبويبات" للمجموعات المسماة. */
    static List<Object> tabGroupList(Browser br) {
        Map<String, List<Integer>> byGroup = new LinkedHashMap<>();
        for (int i = 0; i < br.tabs.size(); i++) {
            String g = br.tabs.get(i).group;
            if (g == null || g.isEmpty()) continue;
            byGroup.computeIfAbsent(g, k -> new ArrayList<>()).add(i);
        }
        List<Object> out = new ArrayList<>();
        for (Map.Entry<String, List<Integer>> e : byGroup.entrySet()) {
            StringBuilder idx = new StringBuilder();
            for (int i = 0; i < e.getValue().size(); i++) {
                if (i > 0) idx.append(",");
                idx.append(e.getValue().get(i));
            }
            out.add(e.getKey() + "\t" + e.getValue().size() + "\t" + idx);
        }
        return out;
    }

    public static Object tabGroups(Object b) {
        Browser br = asBrowser(b);
        return br == null ? new ArrayList<>() : tabGroupList(br);
    }

    /** قفل كل تبويبات مجموعة؛ لو فضي المتصفح بيفتح تبويب رئيسي. */
    public static Object closeGroup(Object b, Object name) {
        Browser br = asBrowser(b);
        if (br == null) return 0L;
        String g = SahlRT.text(name).trim();
        for (int i = br.tabs.size() - 1; i >= 0; i--) {
            if (g.equals(br.tabs.get(i).group)) {
                br.destroyTab(br.tabs.remove(i));
                if (br.current > i) br.current--;
            }
        }
        br.ensureOneTab();
        return (long) br.tabs.size();
    }

    // ---------- سجل + بحث فيه ----------
    static List<String> historyEntries(Browser br, String query) {
        List<String> out = new ArrayList<>();
        String q = query == null ? "" : query.trim().toLowerCase();
        String raw = br.prefs().getString("history", "");
        for (String line : raw.split("\n")) {
            if (line.isEmpty()) continue;
            if (q.isEmpty() || line.toLowerCase().contains(q)) out.add(line);
        }
        return out;
    }

    static List<String> historyLabels(List<String> entries) {
        List<String> out = new ArrayList<>();
        for (String e : entries) {
            String[] p = e.split("\t", 2);
            out.add(p.length == 2 ? p[0] + "\n" + p[1] : p[0]);
        }
        return out;
    }

    public static Object history(Object b) {
        Browser br = asBrowser(b);
        List<Object> out = new ArrayList<>();
        if (br != null) out.addAll(historyEntries(br, ""));
        return out;
    }

    /** بحث في السجل بالعنوان أو الرابط (مش حساس لحالة الحروف). */
    public static Object searchHistory(Object b, Object query) {
        Browser br = asBrowser(b);
        List<Object> out = new ArrayList<>();
        if (br != null) out.addAll(historyEntries(br, SahlRT.text(query)));
        return out;
    }

    public static Object clearHistory(Object b) {
        Browser br = asBrowser(b);
        if (br != null) br.prefs().edit().remove("history").apply();
        return true;
    }

    // ---------- مفضلة بمجلدات ----------
    // التخزين: "مجلد\tعنوان\tرابط" — الصيغة القديمة "عنوان\tرابط"
    // بتتقرا كمجلد فاضي (من غير مجلد).
    static String[] parseBookmark(String line) {
        String[] p = line.split("\t", -1);
        if (p.length >= 3) return new String[]{p[0], p[1], p[2]};
        if (p.length == 2) return new String[]{"", p[0], p[1]};
        return new String[]{"", line, ""};
    }

    static List<String[]> bookmarkRows(Browser br) {
        List<String[]> out = new ArrayList<>();
        String raw = br.prefs().getString("bookmarks", "");
        for (String line : raw.split("\n"))
            if (!line.isEmpty()) out.add(parseBookmark(line));
        return out;
    }

    static void saveBookmarks(Browser br, List<String[]> rows) {
        StringBuilder sb = new StringBuilder();
        for (String[] r : rows) {
            if (sb.length() > 0) sb.append("\n");
            sb.append(r[0]).append("\t").append(r[1]).append("\t").append(r[2]);
        }
        br.prefs().edit().putString("bookmarks", sb.toString()).apply();
    }

    public static Object addBookmark(Object b, Object title, Object url) {
        return addBookmarkToFolder(b, title, url, "");
    }

    public static Object addBookmarkToFolder(Object b, Object title,
                                             Object url, Object folder) {
        Browser br = asBrowser(b);
        if (br == null) return false;
        String u = SahlRT.text(url);
        List<String[]> rows = bookmarkRows(br);
        rows.removeIf(r -> r[2].equals(u));
        rows.add(0, new String[]{SahlRT.text(folder).trim(),
                SahlRT.text(title), u});
        saveBookmarks(br, rows);
        return true;
    }

    /** كل المفضلة "عنوان\tرابط" (توافق مع الصيغة القديمة). */
    public static Object bookmarks(Object b) {
        Browser br = asBrowser(b);
        List<Object> out = new ArrayList<>();
        if (br != null) {
            for (String[] r : bookmarkRows(br)) out.add(r[1] + "\t" + r[2]);
        }
        return out;
    }

    /** مجلدات المفضلة "اسم\tعدد" (المجلد الفاضي = من غير مجلد). */
    static List<Object> bookmarkFolderList(Browser br) {
        Map<String, Integer> counts = new LinkedHashMap<>();
        for (String[] r : bookmarkRows(br))
            counts.merge(r[0], 1, Integer::sum);
        List<Object> out = new ArrayList<>();
        for (Map.Entry<String, Integer> e : counts.entrySet())
            out.add(e.getKey() + "\t" + e.getValue());
        return out;
    }

    public static Object bookmarkFolders(Object b) {
        Browser br = asBrowser(b);
        return br == null ? new ArrayList<>() : bookmarkFolderList(br);
    }

    static List<String> bookmarkEntries(Browser br, String folder) {
        List<String> out = new ArrayList<>();
        for (String[] r : bookmarkRows(br))
            if (r[0].equals(folder)) out.add(r[1] + "\t" + r[2]);
        return out;
    }

    public static Object bookmarksInFolder(Object b, Object folder) {
        Browser br = asBrowser(b);
        List<Object> out = new ArrayList<>();
        if (br != null)
            out.addAll(bookmarkEntries(br, SahlRT.text(folder).trim()));
        return out;
    }

    public static Object clearBookmarkFolder(Object b, Object folder) {
        Browser br = asBrowser(b);
        if (br == null) return 0L;
        String f = SahlRT.text(folder).trim();
        List<String[]> rows = bookmarkRows(br);
        int before = rows.size();
        rows.removeIf(r -> r[0].equals(f));
        saveBookmarks(br, rows);
        return (long) (before - rows.size());
    }

    // ---------- تنزيلات: واجهة سهل ----------
    public static Object downloadUrl(Object b, Object url) {
        Browser br = asBrowser(b);
        Context c = br != null ? br.getContext() : SahlRT.activity;
        boolean record = br == null || br.tab() == null
                || !br.tab().incognito;
        if (c != null)
            download(c, normalize(url), null, null, br, record);
        return true;
    }

    /** التنزيلات المسجلة "اسم\tرابط\tحالة" (الحالة من DownloadManager). */
    static List<Object> downloadList(Browser br) {
        List<Object> out = new ArrayList<>();
        String raw = br.prefs().getString("downloads", "");
        for (String line : raw.split("\n")) {
            if (line.isEmpty()) continue;
            String[] p = line.split("\t", -1);
            if (p.length < 3) continue;
            long id = -1;
            try { id = Long.parseLong(p[0]); } catch (Exception ignored) {}
            out.add(p[1] + "\t" + p[2] + "\t"
                    + downloadStatus(br.getContext(), id));
        }
        return out;
    }

    public static Object downloads(Object b) {
        Browser br = asBrowser(b);
        return br == null ? new ArrayList<>() : downloadList(br);
    }

    public static Object clearDownloads(Object b) {
        Browser br = asBrowser(b);
        if (br != null) br.prefs().edit().remove("downloads").apply();
        return true;
    }

    /** فتح واجهة مدير التنزيلات (حوار القائمة والحالات). */
    public static Object openDownloads(Object b) {
        Browser br = asBrowser(b);
        if (br != null) br.showDownloadsDialog();
        return true;
    }

    // ---------- وضع سطح المكتب ----------
    public static Object setDesktop(Object b, Object onValue) {
        Browser br = asBrowser(b);
        if (br == null || br.tab() == null) return false;
        boolean on = SahlRT.truthy(onValue);
        Tab t = br.tab();
        t.desktop = on;
        WebSettings s = t.web.getSettings();
        s.setUserAgentString(on ? DESKTOP_UA : null);
        s.setUseWideViewPort(true);
        s.setLoadWithOverviewMode(true);
        t.web.reload();
        return on;
    }

    public static Object isDesktop(Object b) {
        Browser br = asBrowser(b);
        return br != null && br.tab() != null && br.tab().desktop;
    }

    /** إعدادات المتصفح: جافاسكربت/سطح مكتب/تكبير/صور/داكن. */
    public static Object setting(Object b, Object key, Object value) {
        Browser br = asBrowser(b);
        if (br == null || br.web() == null) return false;
        WebSettings s = br.web().getSettings();
        String k = SahlRT.text(key);
        boolean on = SahlRT.truthy(value);
        switch (k) {
            case "جافاسكربت": case "javascript":
                s.setJavaScriptEnabled(on); break;
            case "صور": case "images":
                s.setLoadsImagesAutomatically(on); break;
            case "سطح_مكتب": case "desktop":
                return setDesktop(b, value);
            case "تكبير": case "zoom":
                s.setTextZoom((int) SahlRT.num(value)); break;
            case "داكن": case "dark":
                br.darkMode = on ? 1 : 0;
                br.applyDark(br.web());
                break;
            default: return false;
        }
        return true;
    }

    // ---------- بحث في الصفحة (واجهة + تنقل بين النتائج) ----------
    public static Object findInPage(Object b, Object text) {
        Browser br = asBrowser(b);
        if (br == null) return false;
        br.findBar.setVisibility(View.VISIBLE);
        String q = SahlRT.text(text);
        if (!q.isEmpty()) br.findInput.setText(q);
        br.runFind(br.findInput.getText().toString());
        br.findInput.requestFocus();
        return true;
    }

    public static Object findNext(Object b, Object forward) {
        Browser br = asBrowser(b);
        if (br != null && br.web() != null)
            br.web().findNext(SahlRT.truthy(forward));
        return true;
    }

    public static Object findNextForward(Object b) {
        return findNext(b, true);
    }

    public static Object findNextBack(Object b) {
        return findNext(b, false);
    }

    public static Object closeFind(Object b) {
        Browser br = asBrowser(b);
        if (br != null) {
            br.findBar.setVisibility(View.GONE);
            if (br.web() != null) br.web().clearMatches();
        }
        return true;
    }

    // ---------- بروكسي ----------
    /**
     * حفظ + تطبيق بروكسي "host:port". بيرجع صح بس لو اتطبق فعلاً
     * عبر androidx.webkit ProxyController؛ لو التبعية مش مربوطة
     * بيتحفظ الإعداد وبيرجع غلط مع رسالة صريحة.
     */
    public static Object setProxy(Object b, Object hostPort) {
        Browser br = asBrowser(b);
        if (br == null) return false;
        String hp = SahlRT.text(hostPort).trim();
        if (!validProxy(hp)) {
            SahlUI.toast("صيغة البروكسي غلط — اكتب host:port");
            return false;
        }
        br.prefs().edit().putString("proxy", hp).apply();
        boolean applied = applyProxy(br.getContext(), hp);
        SahlUI.toast(applied ? "اتطبق البروكسي: " + hp
                : "اتحفظ البروكسي بس مش مطبق — محتاج تبعية androidx.webkit");
        return applied;
    }

    public static Object clearProxy(Object b) {
        Browser br = asBrowser(b);
        if (br == null) return false;
        br.prefs().edit().remove("proxy").apply();
        boolean cleared = clearProxyOverride(br.getContext());
        SahlUI.toast("اتمسح إعداد البروكسي");
        return cleared;
    }

    public static Object proxy(Object b) {
        Browser br = asBrowser(b);
        return br == null ? "" : br.prefs().getString("proxy", "");
    }

    // ---------- أوفلاين ----------
    /** فتح لعبة الأوفلاين في التبويب الحالي (يدوياً أو عند القطع). */
    public static Object offlineGame(Object b) {
        Browser br = asBrowser(b);
        if (br != null && br.web() != null) {
            br.tab().offlineShown = true;
            br.web().loadDataWithBaseURL("about:offline-game",
                    offlineGameHtml(), "text/html", "utf-8", null);
        }
        return true;
    }

    public static Object clearData(Object b) {
        Browser br = asBrowser(b);
        if (br != null) {
            for (Tab t : br.tabs) {
                t.web.clearCache(true);
                t.web.clearHistory();
                t.web.clearFormData();
            }
            // دي الطريقة الوحيدة لمسح كوكيز WebView (مشتركة للكل)
            CookieManager.getInstance().removeAllCookies(null);
            CookieManager.getInstance().flush();
            WebStorage.getInstance().deleteAllData();
            br.prefs().edit().remove("history").apply();
        }
        return true;
    }

    public static Object onPage(Object b, Object fn) {
        Browser br = asBrowser(b);
        if (br != null) br.onPage = fn;
        return fn;
    }

    /** إضافة محتوى: سكربت يُحقن بعد تحميل كل صفحة. */
    public static Object addExtension(Object b, Object name, Object js) {
        Browser br = asBrowser(b);
        if (br != null) {
            br.extensions.add(SahlRT.text(name) + "\0" + SahlRT.text(js));
            if (br.web() != null) br.injectExtensions(br.web());
        }
        return true;
    }

    public static Object toggleExtension(Object b, Object name, Object enabled) {
        Browser br = asBrowser(b);
        if (br != null) {
            String n = SahlRT.text(name);
            if (SahlRT.truthy(enabled)) br.disabledExt.remove(n);
            else if (!br.disabledExt.contains(n)) br.disabledExt.add(n);
        }
        return true;
    }

    public static Object extensions(Object b) {
        Browser br = asBrowser(b);
        List<Object> out = new ArrayList<>();
        if (br != null) {
            for (String ext : br.extensions) out.add(ext.split("\0", 2)[0]);
        }
        return out;
    }

    /** تشغيل جافاسكربت في الصفحة الحالية. */
    public static Object runJs(Object b, Object js) {
        Browser br = asBrowser(b);
        if (br != null && br.web() != null) {
            br.web().evaluateJavascript(SahlRT.text(js), null);
        }
        return true;
    }

    // ================= موجة 23: ويب أعمق =================
    private static Object needBrowser(Object b, String name) {
        Browser br = asBrowser(b);
        if (br == null)
            throw new RuntimeException(
                    "الدالة «" + name + "» مستنية متصفح/بطاقة ويب "
                    + "أول قيمة");
        return br;
    }

    /** نفذ_جافاسكربت(متصفح، كود، دالة_نتيجة؟): تنفيذ في الصفحة
     *  الحالية والنتيجة (JSON) بتوصل للدالة. بيرجع صح لو بدأ. */
    public static Object evalJs(Object b, Object js, Object fn) {
        Browser br = (Browser) needBrowser(b, "نفذ_جافاسكربت");
        String code = SahlRT.text(js);
        if (code.trim().isEmpty())
            throw new RuntimeException(
                    "«نفذ_جافاسكربت» محتاجة كود جافاسكربت نصي");
        if (code.length() > 65536)
            throw new RuntimeException(
                    "كود «نفذ_جافاسكربت» حدّه 64KB");
        if (br.web() == null) return false;
        br.web().evaluateJavascript(code, value -> {
            if (fn == null) return;
            Object parsed = null;
            if (value != null && !value.equals("null")) {
                try { parsed = SahlStd.jsonParse(value); }
                catch (RuntimeException e) { parsed = value; }
            }
            try { SahlRT.callFn(fn, parsed); }
            catch (Exception ignored) {}
        });
        return true;
    }

    public static Object evalJs(Object b, Object js) {
        return evalJs(b, js, null);
    }

    /** نص_الصفحة(متصفح، دالة(نص)): نص الصفحة المقروء (حد 20 ألف
     *  حرف) من DOM الحقيقي، مش تخمين. */
    public static Object pageText(Object b, Object fn) {
        Browser br = (Browser) needBrowser(b, "نص_الصفحة");
        if (br.web() == null) return false;
        String js = "(function(){var t=(document.body?"
                + "document.body.innerText:'')||'';"
                + "return t.replace(/\\n{3,}/g,'\\n\\n')"
                + ".slice(0,20000);})()";
        br.web().evaluateJavascript(js, value -> {
            if (fn == null) return;
            Object parsed = "";
            if (value != null && !value.equals("null")) {
                try { parsed = SahlStd.jsonParse(value); }
                catch (RuntimeException e) { parsed = value; }
            }
            try { SahlRT.callFn(fn, parsed == null ? "" : parsed); }
            catch (Exception ignored) {}
        });
        return true;
    }

    public static Object pageText(Object b) {
        return pageText(b, null);
    }

    /** وضع_قراءة(متصفح، شغال؟): عرض نظيف لفقرات الصفحة فوقها
     *  (استخراج بسيط لأطول كتلة نص، مش محرك Readability كامل).
     *  الإيقاف بيشيل العرض ويرجع الصفحة زي ما هي. */
    public static Object readerMode(Object b, Object onValue) {
        Browser br = (Browser) needBrowser(b, "وضع_قراءة");
        boolean on = onValue == null || SahlRT.truthy(onValue);
        br.readerModeOn = on;
        if (br.web() == null) return on;
        String js;
        if (on) {
            js = "(function(){var old=document.getElementById("
                    + "'sahl-reader');if(old)old.remove();"
                    + "var best=null,bestLen=0;"
                    + "var nodes=document.querySelectorAll("
                    + "'article,main,section,div');"
                    + "for(var i=0;i<nodes.length;i++){"
                    + "var t=nodes[i].innerText||'';"
                    + "if(t.length>bestLen&&t.length<200000){"
                    + "best=nodes[i];bestLen=t.length;}}"
                    + "var text=best?best.innerText:"
                    + "(document.body?document.body.innerText:'');"
                    + "var box=document.createElement('div');"
                    + "box.id='sahl-reader';"
                    + "box.style.cssText='position:fixed;inset:0;"
                    + "z-index:2147483647;overflow:auto;"
                    + "background:#f7f4ec;color:#1d2521;"
                    + "padding:24px 20px 64px;font-size:19px;"
                    + "line-height:1.9;font-family:sans-serif';"
                    + "var h=document.createElement('h1');"
                    + "h.textContent=document.title||'';"
                    + "h.style.cssText='font-size:26px;line-height:1.4';"
                    + "box.appendChild(h);"
                    + "text.split(/\\n+/).forEach(function(p){"
                    + "p=p.trim();if(p.length<2)return;"
                    + "var el=document.createElement('p');"
                    + "el.textContent=p;box.appendChild(el);});"
                    + "document.body.appendChild(box);"
                    + "return text.length;})()";
        } else {
            js = "(function(){var old=document.getElementById("
                    + "'sahl-reader');if(old)old.remove();"
                    + "return !!old;})()";
        }
        br.web().evaluateJavascript(js, null);
        return on;
    }

    public static Object readerMode(Object b) {
        return readerMode(b, null);
    }

    /** اطبع_صفحة(متصفح): طباعة الصفحة بمدير طباعة أندرويد. */
    public static Object printPage(Object b) {
        Browser br = (Browser) needBrowser(b, "اطبع_صفحة");
        if (br.web() == null) return false;
        try {
            android.print.PrintManager pm = (android.print.PrintManager)
                    br.getContext().getSystemService(
                            Context.PRINT_SERVICE);
            if (pm == null) return false;
            String title = br.web().getTitle();
            String name = title == null || title.isEmpty()
                    ? "صفحة ويب" : title;
            pm.print(name, br.web().createPrintDocumentAdapter(name),
                    null);
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    /** شارك_رابط_متصفح(متصفح): مشاركة الرابط الحالي بنظام أندرويد. */
    public static Object shareUrl(Object b) {
        Browser br = (Browser) needBrowser(b, "شارك_رابط_متصفح");
        String url = br.web() == null ? "" : br.web().getUrl();
        if (url == null || url.isEmpty()) return false;
        try {
            Intent send = new Intent(Intent.ACTION_SEND);
            send.setType("text/plain");
            String title = br.web().getTitle();
            send.putExtra(Intent.EXTRA_SUBJECT,
                    title == null ? url : title);
            send.putExtra(Intent.EXTRA_TEXT, url);
            Intent chooser = Intent.createChooser(send, "مشاركة الرابط");
            chooser.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            br.getContext().startActivity(chooser);
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    /** انسخ_رابط_متصفح(متصفح): نسخ الرابط الحالي للحافظة. */
    public static Object copyUrl(Object b) {
        Browser br = (Browser) needBrowser(b, "انسخ_رابط_متصفح");
        String url = br.web() == null ? "" : br.web().getUrl();
        if (url == null) url = "";
        try {
            android.content.ClipboardManager cm =
                    (android.content.ClipboardManager)
                    br.getContext().getSystemService(
                            Context.CLIPBOARD_SERVICE);
            if (cm != null) cm.setPrimaryClip(
                    android.content.ClipData.newPlainText("رابط", url));
        } catch (Exception ignored) {}
        return url;
    }

    /** عند_تقدم_صفحة(متصفح، دالة(نسبة، رابط)). */
    public static Object onProgress(Object b, Object fn) {
        Browser br = (Browser) needBrowser(b, "عند_تقدم_صفحة");
        br.onProgressFn = fn;
        return fn;
    }

    /** عند_خطأ_صفحة(متصفح، دالة(رابط، وصف_الخطأ)). */
    public static Object onError(Object b, Object fn) {
        Browser br = (Browser) needBrowser(b, "عند_خطأ_صفحة");
        br.onErrorFn = fn;
        return fn;
    }

    /** عند_تنزيل(متصفح، دالة(رابط، نوع، حجم)) — إشعار بس، التنزيل
     *  نفسه بمدير تنزيلات النظام زي ما هو. */
    public static Object onDownload(Object b, Object fn) {
        Browser br = (Browser) needBrowser(b, "عند_تنزيل");
        br.onDownloadFn = fn;
        return fn;
    }

    private static String webPermissionKind(Object kind) {
        String k = SahlRT.text(kind).trim().toLowerCase(
                java.util.Locale.ROOT);
        switch (k) {
            case "كاميرا": case "camera": return "camera";
            case "ميكروفون": case "microphone": case "mic":
                return "microphone";
            case "موقع": case "location": case "geolocation":
                return "location";
            default:
                throw new RuntimeException(
                        "إذن ويب مش معروف «" + kind + "» — المتاح: "
                        + "كاميرا، ميكروفون، موقع (الرفض هو الافتراضي)");
        }
    }

    /** اذونات_ويب(متصفح، نوع، سماح؟): سياسة أذونات الصفحات.
     *  الافتراضي رفض الكل؛ السماح هنا سياسة تطبيق بس — منح
     *  كاميرا/ميكروفون/موقع فعلياً محتاج إذن نظام التطبيق كمان
     *  (بيتعلن تلقائياً من الاستخدام الحرفي في الكود). */
    public static Object webPermissions(Object b, Object kind,
                                        Object allow) {
        Browser br = (Browser) needBrowser(b, "اذونات_ويب");
        String k = webPermissionKind(kind);
        boolean value = k.equals("camera") ? br.allowCamera
                : k.equals("microphone") ? br.allowMicrophone
                : br.allowLocation;
        if (allow != null) {
            value = SahlRT.truthy(allow);
            if (k.equals("camera")) br.allowCamera = value;
            else if (k.equals("microphone")) br.allowMicrophone = value;
            else {
                br.allowLocation = value;
                for (Tab t : br.tabs)
                    t.web.getSettings().setGeolocationEnabled(value);
            }
        }
        return value;
    }

    public static Object webPermissions(Object b, Object kind) {
        return webPermissions(b, kind, null);
    }

    /** حالة_اذونات_ويب(متصفح): سياسة الأذونات الحالية. */
    public static Object webPermissionsState(Object b) {
        Browser br = (Browser) needBrowser(b, "حالة_اذونات_ويب");
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("كاميرا", br.allowCamera);
        out.put("camera", br.allowCamera);
        out.put("ميكروفون", br.allowMicrophone);
        out.put("microphone", br.allowMicrophone);
        out.put("موقع", br.allowLocation);
        out.put("location", br.allowLocation);
        return out;
    }
}
