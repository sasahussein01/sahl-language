package com.sahl.runtime;

import android.app.Activity;
import android.app.DownloadManager;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.Environment;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.EditorInfo;
import android.webkit.CookieManager;
import android.webkit.DownloadListener;
import android.webkit.URLUtil;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.List;

/**
 * متصفح سهل الكامل: عارض ويب (WebView) بتبويبات وشريط عنوان وسجل
 * ومفضلة وتنزيلات وإعدادات وإضافات محتوى (سكربتات تُحقن في الصفحات).
 * ملحوظة صريحة: WebView في أندرويد لا يدعم إضافات فايرفوكس/كروم؛
 * «إضافات سهل» هي سكربتات محتوى JavaScript يعرّفها المبرمج بلغة سهل
 * وتُحقن تلقائياً بعد تحميل كل صفحة (نفس فكرة content scripts).
 */
public final class SahlWeb {
    private SahlWeb() {}

    private static int dp(Context c, float v) { return SahlUI.dp(c, v); }

    public static final class Browser extends LinearLayout {
        final FrameLayout holder;
        final EditText address;
        final ProgressBar progress;
        final TextView tabLabel;
        final List<WebView> tabs = new ArrayList<>();
        final List<String> extensions = new ArrayList<>();      // "name\0js"
        final List<String> disabledExt = new ArrayList<>();
        int current = 0;
        Object onPage; // SahlFn(url, title)

        Browser(Context c, String home) {
            super(c);
            setOrientation(VERTICAL);
            setBackgroundColor(SahlUI.BG);
            int screenH = c.getResources().getDisplayMetrics().heightPixels;
            setMinimumHeight((int) (screenH * 0.82f));

            LinearLayout bar = new LinearLayout(c);
            bar.setOrientation(HORIZONTAL);
            bar.setGravity(Gravity.CENTER_VERTICAL);
            bar.setPadding(dp(c, 8), dp(c, 8), dp(c, 8), dp(c, 4));
            bar.addView(chip(c, "‹", v -> back(this)));
            bar.addView(chip(c, "›", v -> forward(this)));
            bar.addView(chip(c, "⟳", v -> reload(this)));
            address = new EditText(c);
            address.setSingleLine(true);
            address.setHint("ابحث أو اكتب عنوان موقع");
            address.setTextSize(14);
            address.setTextColor(SahlUI.TEXT);
            address.setHintTextColor(SahlUI.TEXT_DIM);
            address.setBackground(SahlUI.rounded(SahlUI.SURFACE_HIGH, 22, c));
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
            tabLabel = chip(c, "1", v -> toastTabs());
            bar.addView(tabLabel);
            bar.addView(chip(c, "+", v -> newTab(this, home)));
            addView(bar);

            progress = new ProgressBar(c, null, android.R.attr.progressBarStyleHorizontal);
            progress.setMax(100);
            addView(progress, new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, dp(c, 3)));

            holder = new FrameLayout(c);
            addView(holder, new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));
            newTabInternal(home);
        }

        TextView chip(Context c, String label, OnClickListener click) {
            TextView t = new TextView(c);
            t.setText(label);
            t.setTextSize(17);
            t.setGravity(Gravity.CENTER);
            t.setTextColor(SahlUI.TEXT);
            t.setBackground(SahlUI.rounded(SahlUI.SURFACE, 18, c));
            t.setPadding(dp(c, 12), dp(c, 6), dp(c, 12), dp(c, 6));
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            p.setMargins(dp(c, 2), 0, dp(c, 2), 0);
            t.setLayoutParams(p);
            t.setOnClickListener(click);
            return t;
        }

        void toastTabs() {
            SahlUI.toast("التبويبات المفتوحة: " + tabs.size()
                    + " — الحالي رقم " + (current + 1));
        }

        WebView web() { return tabs.isEmpty() ? null : tabs.get(current); }

        WebView makeWebView() {
            Context c = getContext();
            WebView w = new WebView(c);
            WebSettings s = w.getSettings();
            s.setJavaScriptEnabled(true);
            s.setDomStorageEnabled(true);
            s.setDatabaseEnabled(true);
            s.setBuiltInZoomControls(true);
            s.setDisplayZoomControls(false);
            s.setLoadWithOverviewMode(true);
            s.setUseWideViewPort(true);
            s.setMediaPlaybackRequiresUserGesture(false);
            CookieManager.getInstance().setAcceptCookie(true);
            CookieManager.getInstance().setAcceptThirdPartyCookies(w, true);
            w.setWebViewClient(new WebViewClient() {
                @Override public void onPageStarted(WebView view, String url, Bitmap favicon) {
                    if (view == web()) address.setText(url);
                }
                @Override public void onPageFinished(WebView view, String url) {
                    if (view == web()) address.setText(url);
                    saveHistory(url, view.getTitle());
                    injectExtensions(view);
                    if (onPage != null) {
                        try { SahlRT.callFn(onPage, url,
                                view.getTitle() == null ? "" : view.getTitle()); }
                        catch (Exception ignored) {}
                    }
                }
                @Override public boolean shouldOverrideUrlLoading(WebView view,
                        android.webkit.WebResourceRequest request) {
                    String url = request.getUrl().toString();
                    if (url.startsWith("http://") || url.startsWith("https://")) return false;
                    try {
                        Intent i = new Intent(Intent.ACTION_VIEW, Uri.parse(url));
                        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                        getContext().startActivity(i);
                    } catch (Exception ignored) {}
                    return true;
                }
            });
            w.setWebChromeClient(new WebChromeClient() {
                @Override public void onProgressChanged(WebView view, int p) {
                    if (view == web()) {
                        progress.setProgress(p);
                        progress.setVisibility(p >= 100 ? View.GONE : View.VISIBLE);
                    }
                }
                @Override public void onReceivedTitle(WebView view, String title) {
                    if (view == web()) tabLabel.setText(String.valueOf(tabs.size()));
                }
            });
            w.setDownloadListener(new DownloadListener() {
                @Override public void onDownloadStart(String url, String userAgent,
                        String contentDisposition, String mimeType, long contentLength) {
                    download(getContext(), url, contentDisposition, mimeType);
                }
            });
            return w;
        }

        void newTabInternal(String url) {
            WebView w = makeWebView();
            tabs.add(w);
            current = tabs.size() - 1;
            showCurrent();
            w.loadUrl(normalize(url));
        }

        void showCurrent() {
            holder.removeAllViews();
            WebView w = web();
            if (w != null) {
                holder.addView(w, new FrameLayout.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT,
                        ViewGroup.LayoutParams.MATCH_PARENT));
                if (w.getUrl() != null) address.setText(w.getUrl());
            }
            tabLabel.setText(String.valueOf(tabs.size()));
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
            return getContext().getSharedPreferences("sahl_web", Context.MODE_PRIVATE);
        }

        void saveHistory(String url, String title) {
            if (url == null || url.startsWith("about:")) return;
            String old = prefs().getString("history", "");
            String entry = (title == null ? url : title) + "\t" + url;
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
    }

    static String normalize(Object raw) {
        String url = SahlRT.text(raw).trim();
        if (url.isEmpty()) return "about:blank";
        if (url.startsWith("http://") || url.startsWith("https://")
                || url.startsWith("about:") || url.startsWith("data:")
                || url.startsWith("file://")) return url;
        if (url.contains(" ") || !url.contains(".")) {
            return "https://duckduckgo.com/?q=" + Uri.encode(url);
        }
        return "https://" + url;
    }

    static void download(Context c, String url, String disposition, String mime) {
        try {
            DownloadManager.Request req = new DownloadManager.Request(Uri.parse(url));
            String name = URLUtil.guessFileName(url, disposition, mime);
            req.setTitle(name);
            req.setNotificationVisibility(
                    DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
            req.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, name);
            DownloadManager dm = (DownloadManager) c.getSystemService(
                    Context.DOWNLOAD_SERVICE);
            if (dm != null) dm.enqueue(req);
            SahlUI.toast("بدأ التنزيل: " + name);
        } catch (Exception e) {
            SahlUI.toast("مش قادر أنزّل الملف");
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

    public static Object load(Object b, Object url) {
        Browser br = asBrowser(b);
        if (br != null && br.web() != null) br.web().loadUrl(normalize(url));
        return url;
    }

    public static Object back(Object b) {
        Browser br = asBrowser(b);
        if (br != null && br.web() != null && br.web().canGoBack()) br.web().goBack();
        return true;
    }

    public static Object forward(Object b) {
        Browser br = asBrowser(b);
        if (br != null && br.web() != null && br.web().canGoForward()) br.web().goForward();
        return true;
    }

    public static Object reload(Object b) {
        Browser br = asBrowser(b);
        if (br != null && br.web() != null) br.web().reload();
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
        if (br != null) br.newTabInternal(SahlRT.text(url));
        return br == null ? 0L : (long) br.tabs.size();
    }

    public static Object closeTab(Object b) {
        Browser br = asBrowser(b);
        if (br != null && br.tabs.size() > 1) {
            WebView w = br.tabs.remove(br.current);
            w.destroy();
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

    public static Object history(Object b) {
        Browser br = asBrowser(b);
        List<Object> out = new ArrayList<>();
        if (br != null) {
            String raw = br.prefs().getString("history", "");
            for (String line : raw.split("\n")) if (!line.isEmpty()) out.add(line);
        }
        return out;
    }

    public static Object clearHistory(Object b) {
        Browser br = asBrowser(b);
        if (br != null) br.prefs().edit().remove("history").apply();
        return true;
    }

    public static Object addBookmark(Object b, Object title, Object url) {
        Browser br = asBrowser(b);
        if (br != null) {
            String old = br.prefs().getString("bookmarks", "");
            String entry = SahlRT.text(title) + "\t" + SahlRT.text(url);
            br.prefs().edit().putString("bookmarks",
                    old.isEmpty() ? entry : entry + "\n" + old).apply();
        }
        return true;
    }

    public static Object bookmarks(Object b) {
        Browser br = asBrowser(b);
        List<Object> out = new ArrayList<>();
        if (br != null) {
            String raw = br.prefs().getString("bookmarks", "");
            for (String line : raw.split("\n")) if (!line.isEmpty()) out.add(line);
        }
        return out;
    }

    public static Object downloadUrl(Object b, Object url) {
        Browser br = asBrowser(b);
        Context c = br != null ? br.getContext() : SahlRT.activity;
        if (c != null) download(c, normalize(url), null, null);
        return true;
    }

    /** إعدادات المتصفح: جافاسكربت/وضع سطح مكتب/تكبير/صور/وضع داكن للويب. */
    public static Object setting(Object b, Object key, Object value) {
        Browser br = asBrowser(b);
        if (br == null || br.web() == null) return false;
        WebSettings s = br.web().getSettings();
        String k = SahlRT.text(key);
        boolean on = SahlRT.truthy(value);
        switch (k) {
            case "جافاسكربت": case "javascript": s.setJavaScriptEnabled(on); break;
            case "صور": case "images": s.setLoadsImagesAutomatically(on); break;
            case "سطح_مكتب": case "desktop":
                s.setUserAgentString(on
                        ? "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                          + "(KHTML, like Gecko) Chrome/120 Safari/537.36"
                        : null);
                br.web().reload();
                break;
            case "تكبير": case "zoom":
                s.setTextZoom((int) SahlRT.num(value)); break;
            case "داكن": case "dark":
                if (android.os.Build.VERSION.SDK_INT >= 29) {
                    s.setForceDark(on ? WebSettings.FORCE_DARK_ON
                            : WebSettings.FORCE_DARK_OFF);
                }
                break;
            default: return false;
        }
        return true;
    }

    public static Object findInPage(Object b, Object text) {
        Browser br = asBrowser(b);
        if (br != null && br.web() != null) br.web().findAllAsync(SahlRT.text(text));
        return true;
    }

    public static Object clearData(Object b) {
        Browser br = asBrowser(b);
        if (br != null && br.web() != null) {
            br.web().clearCache(true);
            br.web().clearHistory();
            CookieManager.getInstance().removeAllCookies(null);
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
}
