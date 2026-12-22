package com.mostafa.sahlstudio;

import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Typeface;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;

import com.sahl.runtime.SahlRT;
import com.sahl.runtime.SahlUI;
import com.sahl.studio.SahlInterpreter;

import java.io.File;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;

/**
 * Sahl Studio: write Sahl programs on the phone, run them live with
 * preview + console, save, and export a project that builds a real APK
 * on GitHub Actions (cloud) — no computer needed.
 */
public class MainActivity extends Activity implements SahlInterpreter.Host {

    private EditText editor;
    private TextView console;
    private LinearLayout preview;
    private int exampleIndex = 0;

    private static final String[] EXAMPLE_NAMES = {
            "تطبيق العداد والهاتف", "آلة حاسبة", "لعبة تخمين الرقم"};
    private static final String[] EXAMPLES = {
            "تطبيق \"تطبيقي الأول\" {\n"
            + "    صلاحية \"اهتزاز\"\n"
            + "    بطاقة {\n"
            + "        متحرك \"نجاح\"\n"
            + "        عنوان \"أهلا بيك في سهل\"\n"
            + "        وصف \"عدّل الكود واضغط تشغيل، وشوف النتيجة تحت.\"\n"
            + "    }\n"
            + "    متغير العداد = 0\n"
            + "    بطاقة {\n"
            + "        عنوان \"العداد\"\n"
            + "        متغير العرض = نص_عرض(\"0\")\n"
            + "        صف {\n"
            + "            زر \"زوّد\" ايقونة \"add\" {\n"
            + "                العداد += 1\n"
            + "                حدث(العرض, نص(العداد))\n"
            + "                اهتز(30)\n"
            + "            }\n"
            + "            زر \"صفّر\" ايقونة \"delete\" {\n"
            + "                العداد = 0\n"
            + "                حدث(العرض, \"0\")\n"
            + "            }\n"
            + "        }\n"
            + "        زر \"معلومات الجهاز\" ايقونة \"smartphone\" {\n"
            + "            اطبع معلومات_الجهاز()\n"
            + "        }\n"
            + "    }\n"
            + "}\n",
            "# آلة حاسبة بلغة سهل\n"
            + "دالة احسب(أ، ب، عملية) {\n"
            + "    لو عملية == \"+\" { رجع أ + ب }\n"
            + "    ولا لو عملية == \"*\" { رجع أ * ب }\n"
            + "    ولا { رجع أ - ب }\n"
            + "}\n"
            + "كرر عملية في [\"+\", \"-\", \"*\"] {\n"
            + "    اطبع \"12 \" + عملية + \" 4 = \" + نص(احسب(12، 4، عملية))\n"
            + "}\n",
            "# لعبة تخمين الرقم\n"
            + "متغير السر = 42\n"
            + "كرر تخمين في [10، 50، 42] {\n"
            + "    لو تخمين < السر { اطبع نص(تخمين) + \" — أكبر من كده\" }\n"
            + "    ولا لو تخمين > السر { اطبع نص(تخمين) + \" — أصغر من كده\" }\n"
            + "    ولا { اطبع نص(تخمين) + \" — صح! كسبت يا بطل\" }\n"
            + "}\n",
    };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        SahlRT.activity = this;
        LinearLayout root = SahlUI.setup(this, "استوديو سهل");
        SahlUI.subtitle(root, "اكتب برنامجك بلغة سهل على موبايلك، شغّله فوراً، "
                + "وبعدين صدّره وابنِ APK حقيقي على GitHub Actions من غير كمبيوتر.");

        LinearLayout editorCard = SahlUI.card(root);
        SahlUI.title(editorCard, "الكود");
        editor = new EditText(this);
        editor.setTypeface(Typeface.MONOSPACE);
        editor.setTextSize(14);
        editor.setTextColor(SahlUI.TEXT);
        editor.setGravity(Gravity.TOP | Gravity.LEFT);
        editor.setTextAlignment(View.TEXT_ALIGNMENT_VIEW_START);
        editor.setLayoutDirection(View.LAYOUT_DIRECTION_LTR);
        editor.setTextDirection(View.TEXT_DIRECTION_LTR);
        editor.setMinLines(12);
        editor.setPadding(28, 24, 28, 24);
        android.graphics.drawable.GradientDrawable bg = new android.graphics.drawable.GradientDrawable();
        bg.setColor(SahlUI.SURFACE_HIGH);
        bg.setCornerRadius(28 * getResources().getDisplayMetrics().density);
        editor.setBackground(bg);
        SharedPreferences prefs = getSharedPreferences("sahl_studio", MODE_PRIVATE);
        editor.setText(prefs.getString("code", EXAMPLES[0]));
        editorCard.addView(editor, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        LinearLayout row1 = SahlUI.row(editorCard);
        SahlUI.button(row1, "تشغيل", "play_arrow", this::runCode);
        SahlUI.button(row1, "مثال تاني", "folder_open", () -> {
            exampleIndex = (exampleIndex + 1) % EXAMPLES.length;
            editor.setText(EXAMPLES[exampleIndex]);
            print("المثال: " + EXAMPLE_NAMES[exampleIndex]);
        });
        LinearLayout row2 = SahlUI.row(editorCard);
        SahlUI.button(row2, "حفظ", "save", () -> {
            getSharedPreferences("sahl_studio", MODE_PRIVATE).edit()
                    .putString("code", editor.getText().toString()).apply();
            print("اتحفظ الكود على الجهاز");
            SahlRT.vibrate(30L);
        });
        SahlUI.button(row2, "بناء APK", "rocket_launch", this::exportProject);

        LinearLayout previewCard = SahlUI.card(root);
        SahlUI.title(previewCard, "المعاينة");
        preview = new LinearLayout(this);
        preview.setOrientation(LinearLayout.VERTICAL);
        previewCard.addView(preview);

        LinearLayout consoleCard = SahlUI.card(root);
        SahlUI.title(consoleCard, "المخرجات");
        console = SahlUI.textView(consoleCard, "اضغط «تشغيل» عشان تشوف النتيجة هنا.");
        console.setTypeface(Typeface.MONOSPACE);
        console.setTextSize(14);

        SahlUI.spacer(root, 16);
        SahlUI.subtitle(root, "طريقة بناء APK من الموبايل: اضغط «بناء APK» هيتجهز مشروع "
                + "فيه الكود وملف GitHub Actions، ارفعه على GitHub من المتصفح، "
                + "وهيتبني APK على السحابة وتنزّله جاهز.");
    }

    private void runCode() {
        preview.removeAllViews();
        console.setText("");
        try {
            new SahlInterpreter(this).run(editor.getText().toString());
            if (console.getText().toString().isEmpty())
                print("اشتغل من غير أخطاء");
        } catch (Throwable e) {
            print("خطأ: " + e.getMessage());
        }
    }

    private void exportProject() {
        try {
            File dir = new File(getExternalFilesDir(null), "sahl-project");
            if (!dir.exists()) dir.mkdirs();
            File zip = new File(dir, "sahl-project.zip");
            try (ZipOutputStream z = new ZipOutputStream(new FileOutputStream(zip))) {
                addZip(z, "app.sahl", editor.getText().toString());
                addZip(z, ".github/workflows/build.yml", WORKFLOW);
                addZip(z, "README.md",
                        "# مشروع سهل\n\nارفع الملفات دي على GitHub وفعّل Actions، "
                        + "وهيتبني APK من app.sahl بمترجم سهل.\n"
                        + "المترجم والمكتبة: https://github.com/sasahussein01/sahl-language\n");
            }
            print("اتجهز المشروع: " + zip.getAbsolutePath());
            print("ارفعه على GitHub (من المتصفح) وفعّل Actions، وهيتبني APK على السحابة.");
            Intent share = new Intent(Intent.ACTION_SEND);
            share.setType("text/plain");
            share.putExtra(Intent.EXTRA_TEXT,
                    "مشروعي بلغة سهل:\n\n" + editor.getText().toString());
            startActivity(Intent.createChooser(share, "مشاركة الكود"));
        } catch (Throwable e) {
            print("خطأ في التصدير: " + e.getMessage());
        }
    }

    private static void addZip(ZipOutputStream z, String name, String content) throws Exception {
        z.putNextEntry(new ZipEntry(name));
        z.write(content.getBytes(StandardCharsets.UTF_8));
        z.closeEntry();
    }

    private static final String WORKFLOW =
            "name: Build Sahl APK\n"
            + "on: [push, workflow_dispatch]\n"
            + "jobs:\n"
            + "  build:\n"
            + "    runs-on: ubuntu-latest\n"
            + "    steps:\n"
            + "      - uses: actions/checkout@v4\n"
            + "      - uses: actions/checkout@v4\n"
            + "        with: { repository: sasahussein01/sahl-language, path: sahl-lang }\n"
            + "      - uses: actions/setup-java@v4\n"
            + "        with: { distribution: temurin, java-version: '17' }\n"
            + "      - name: Install Android SDK packages\n"
            + "        run: |\n"
            + "          yes | $ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager --licenses > /dev/null || true\n"
            + "          $ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager \"platforms;android-34\" \"build-tools;34.0.0\"\n"
            + "      - name: Build APK with Sahl compiler\n"
            + "        run: python3 sahl-lang/sahlc.py build app.sahl -o app.apk\n"
            + "      - uses: actions/upload-artifact@v4\n"
            + "        with: { name: sahl-app-apk, path: app.apk }\n";

    // ---- SahlInterpreter.Host ----
    @Override public void print(String text) {
        runOnUiThread(() -> {
            String cur = console.getText().toString();
            console.setText(cur.isEmpty() ? text : cur + "\n" + text);
        });
    }
    @Override public Object rootContainer() { return preview; }
    @Override public void heading(Object p, String t) { SahlUI.title((ViewGroup) p, t); }
    @Override public void subtitle(Object p, String t) { SahlUI.subtitle((ViewGroup) p, t); }
    @Override public void spacer(Object p, double dp) { SahlUI.spacer((ViewGroup) p, (long) dp); }
    @Override public void lottie(Object p, String n) { SahlUI.lottie((ViewGroup) p, n); }
    @Override public Object beginCard(Object p) { return SahlUI.card((ViewGroup) p); }
    @Override public Object beginRow(Object p) { return SahlUI.row((ViewGroup) p); }
    @Override public Object beginColumn(Object p) { return SahlUI.column((ViewGroup) p); }
    @Override public void button(Object p, String label, String icon, Runnable click) {
        SahlUI.button((ViewGroup) p, label, icon, () -> {
            try { click.run(); }
            catch (Throwable e) { print("خطأ: " + e.getMessage()); }
        });
    }
    @Override public Object textView(Object p, String t) { return SahlUI.textView((ViewGroup) p, t); }
    @Override public Object setText(Object v, String t) { return SahlUI.setText(v, t); }
    @Override public Object input(Object p, String hint) { return SahlUI.input((ViewGroup) p, hint); }
    @Override public String inputValue(Object v) { return String.valueOf(SahlUI.inputValue(v)); }
    @Override public Object builtin(String name, List<Object> args) {
        switch (name) {
            case "اهتز": return SahlRT.vibrate(args.get(0));
            case "اشعار": return SahlRT.notify(args.get(0), args.get(1));
            case "معلومات_الجهاز": return SahlRT.deviceInfo();
            case "اطلب_اذن": return SahlRT.requestPermission(args.get(0));
            case "احفظ": return SahlRT.save(args.get(0), args.get(1));
            case "اقرا": return SahlRT.load(args.get(0), args.size() > 1 ? args.get(1) : "");
            case "شارك": return SahlRT.share(args.get(0));
            case "افتح_رابط": return SahlRT.openUrl(args.get(0));
            case "الان": return SahlRT.now();
            default: return SahlInterpreter.Host.UNKNOWN;
        }
    }
}
