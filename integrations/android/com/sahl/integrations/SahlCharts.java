package com.sahl.integrations;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.view.View;

/**
 * SahlCharts — رسم بياني أعمدة/خط مرسوم بـ Canvas المدمج.
 * مفيش أي مكتبة خارجية (MPAndroidChart بديل أغنى في الخارطة).
 *
 * الحالة: شغال دلوقتي (مترجم ضد android.jar).
 * الصلاحية: مفيش.  مفتاح API: مفيش.
 * الألوان هادية على هوية سهل: أخضر مريمي واحد + رمادي للنصوص والمحاور.
 * الاستخدام: SahlCharts chart = new SahlCharts(context);
 *            chart.setBarData(new float[]{3, 7, 5}, new String[]{"سبت","حد","اتنين"});
 */
public final class SahlCharts extends View {

    public static final int MODE_BAR = 0;
    public static final int MODE_LINE = 1;

    private static final int COLOR_PRIMARY = 0xFF2F6B45; // أخضر سهل الهادي
    private static final int COLOR_AXIS = 0xFF9AA39C;
    private static final int COLOR_TEXT = 0xFF3A423C;

    private float[] values = new float[0];
    private String[] labels = new String[0];
    private int mode = MODE_BAR;

    private final Paint barPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint linePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint axisPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint textPaint = new Paint(Paint.ANTI_ALIAS_FLAG);

    public SahlCharts(Context context) {
        super(context);
        float density = context.getResources().getDisplayMetrics().density;
        barPaint.setColor(COLOR_PRIMARY);
        barPaint.setStyle(Paint.Style.FILL);
        linePaint.setColor(COLOR_PRIMARY);
        linePaint.setStyle(Paint.Style.STROKE);
        linePaint.setStrokeWidth(2.5f * density);
        linePaint.setStrokeCap(Paint.Cap.ROUND);
        axisPaint.setColor(COLOR_AXIS);
        axisPaint.setStrokeWidth(1f * density);
        textPaint.setColor(COLOR_TEXT);
        textPaint.setTextSize(12f * density);
        textPaint.setTextAlign(Paint.Align.CENTER);
        setMinimumHeight((int) (180 * density));
    }

    public void setBarData(float[] values, String[] labels) {
        this.mode = MODE_BAR;
        setData(values, labels);
    }

    public void setLineData(float[] values, String[] labels) {
        this.mode = MODE_LINE;
        setData(values, labels);
    }

    private void setData(float[] values, String[] labels) {
        this.values = values == null ? new float[0] : values.clone();
        this.labels = labels == null ? new String[0] : labels.clone();
        invalidate();
    }

    @Override
    protected void onMeasure(int widthSpec, int heightSpec) {
        int width = MeasureSpec.getSize(widthSpec);
        int height = MeasureSpec.getMode(heightSpec) == MeasureSpec.EXACTLY
                ? MeasureSpec.getSize(heightSpec)
                : getMinimumHeight();
        setMeasuredDimension(width, height);
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        int width = getWidth();
        int height = getHeight();
        float density = getResources().getDisplayMetrics().density;
        float padSide = 16f * density;
        float padTop = 24f * density;    // مكان لقيمة كل عمود فوقه
        float padBottom = 28f * density; // مكان للتسميات تحت المحور
        float chartWidth = width - padSide * 2;
        float chartHeight = height - padTop - padBottom;
        float baseY = padTop + chartHeight;

        canvas.drawLine(padSide, baseY, width - padSide, baseY, axisPaint);
        if (values.length == 0) {
            canvas.drawText("مفيش بيانات", width / 2f, baseY - chartHeight / 2f, textPaint);
            return;
        }

        float max = 0f;
        for (float value : values) max = Math.max(max, value);
        if (max <= 0f) max = 1f;

        float slot = chartWidth / values.length;
        if (mode == MODE_BAR) {
            float barWidth = Math.min(slot * 0.55f, 48f * density);
            for (int i = 0; i < values.length; i++) {
                float centerX = padSide + slot * i + slot / 2f;
                float barHeight = chartHeight * (values[i] / max);
                float top = baseY - barHeight;
                canvas.drawRoundRect(centerX - barWidth / 2f, top,
                        centerX + barWidth / 2f, baseY,
                        6f * density, 6f * density, barPaint);
                canvas.drawText(formatValue(values[i]), centerX, top - 6f * density, textPaint);
                drawLabel(canvas, i, centerX, baseY + 18f * density);
            }
        } else {
            Path path = new Path();
            for (int i = 0; i < values.length; i++) {
                float x = values.length == 1
                        ? padSide + chartWidth / 2f
                        : padSide + chartWidth * i / (values.length - 1);
                float y = baseY - chartHeight * (values[i] / max);
                if (i == 0) path.moveTo(x, y);
                else path.lineTo(x, y);
                canvas.drawCircle(x, y, 3.5f * density, barPaint);
                canvas.drawText(formatValue(values[i]), x, y - 8f * density, textPaint);
                drawLabel(canvas, i, x, baseY + 18f * density);
            }
            canvas.drawPath(path, linePaint);
        }
    }

    private void drawLabel(Canvas canvas, int index, float centerX, float y) {
        if (index < labels.length && labels[index] != null) {
            canvas.drawText(labels[index], centerX, y, textPaint);
        }
    }

    private static String formatValue(float value) {
        if (value == Math.round(value)) return String.valueOf(Math.round(value));
        return String.valueOf(Math.round(value * 10f) / 10f);
    }
}
