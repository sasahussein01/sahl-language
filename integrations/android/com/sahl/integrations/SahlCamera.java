package com.sahl.integrations;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.net.Uri;
import android.provider.MediaStore;

/**
 * SahlCamera — التقاط/اختيار صورة عبر Intents النظام الرسمية.
 * مفيش أي مكتبة خارجية، ومفيش CameraX هنا (دي في الخارطة).
 *
 * الحالة: شغال دلوقتي (مترجم ضد android.jar).
 * الصلاحية: التقاط عبر تطبيق الكاميرا نفسه مش محتاج صلاحية CAMERA
 *   من تطبيقك (المستخدم بيصور في تطبيق الكاميرا ويرجعلك النتيجة).
 *   صلاحية android.permission.CAMERA (في سهل: صلاحية "كاميرا")
 *   لازمة بس لو هتفتح الكاميرا جوه تطبيقك — مش الطريقة دي.
 *   اختيار صورة من المعرض: من غير صلاحية عبر منتقي النظام.
 * مفتاح API: مفيش.
 *
 * الاستخدام: startActivityForResult(SahlCamera.captureIntent(), REQUEST)
 * وبعدين في onActivityResult: Bitmap thumb = SahlCamera.thumbnailFromResult(data);
 */
public final class SahlCamera {

    private SahlCamera() {}

    /** Intent فتح تطبيق الكاميرا لالتقاط صورة (بيرجع صورة مصغرة). */
    public static Intent captureIntent() {
        return new Intent(MediaStore.ACTION_IMAGE_CAPTURE);
    }

    /**
     * Intent التقاط صورة كاملة الجودة وحفظها في Uri اللي تبعته
     * (لازم يكون Uri من FileProvider أو MediaStore تقدر الكاميرا تكتب فيه).
     */
    public static Intent captureToUriIntent(Uri outputUri) {
        Intent intent = new Intent(MediaStore.ACTION_IMAGE_CAPTURE);
        intent.putExtra(MediaStore.EXTRA_OUTPUT, outputUri);
        intent.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
        return intent;
    }

    /** Intent اختيار صورة من المعرض عبر منتقي النظام (من غير صلاحية). */
    public static Intent pickImageIntent() {
        Intent intent = new Intent(Intent.ACTION_PICK,
                MediaStore.Images.Media.EXTERNAL_CONTENT_URI);
        intent.setType("image/*");
        return intent;
    }

    /** هل فيه تطبيق كاميرا على الجهاز يقدر يستقبل Intent الالتقاط؟ */
    public static boolean isCaptureAvailable(Context context) {
        return captureIntent().resolveActivity(context.getPackageManager()) != null;
    }

    /** بيبدأ الالتقاط من Activity ويرجع false لو مفيش تطبيق كاميرا. */
    public static boolean startCapture(Activity activity, int requestCode) {
        if (!isCaptureAvailable(activity)) return false;
        activity.startActivityForResult(captureIntent(), requestCode);
        return true;
    }

    /** الصورة المصغرة من نتيجة الالتقاط، أو null لو مفيش. */
    public static Bitmap thumbnailFromResult(Intent data) {
        if (data == null || data.getExtras() == null) return null;
        Object value = data.getExtras().get("data");
        return value instanceof Bitmap ? (Bitmap) value : null;
    }

    /** Uri الصورة المختارة من نتيجة منتقي المعرض، أو null. */
    public static Uri pickedUriFromResult(Intent data) {
        return data == null ? null : data.getData();
    }
}
