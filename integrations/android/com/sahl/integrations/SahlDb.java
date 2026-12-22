package com.sahl.integrations;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Pattern;

/**
 * SahlDb — قاعدة بيانات SQLite محلية حقيقية (SQLiteOpenHelper المدمج).
 * مفيش أي مكتبة خارجية. البيانات بتفضل على الهاتف ومش محتاجة إنترنت.
 *
 * الحالة: شغال دلوقتي (مترجم ضد android.jar).
 * الصلاحية: مفيش (تخزين داخلي خاص بالتطبيق).
 * مفتاح API: مفيش.
 *
 * مستويين:
 *  1) مخزن مفتاح/قيمة جاهز: put/get/remove/keys
 *  2) جداول عامة: createTable/insert/all/updateById/deleteById/count
 * أسماء الجداول والأعمدة بتتفحص (حروف وأرقام و_) والقيم دايماً مربوطة
 * كباراميترات، فمفيش حقن SQL من قيم المستخدم.
 */
public final class SahlDb extends SQLiteOpenHelper {

    private static final String KV_TABLE = "sahl_kv";
    private static final Pattern IDENT = Pattern.compile("[A-Za-z_][A-Za-z0-9_]*");

    public SahlDb(Context context, String databaseName) {
        super(context.getApplicationContext(), databaseName, null, 1);
    }

    @Override
    public void onCreate(SQLiteDatabase db) {
        db.execSQL("CREATE TABLE IF NOT EXISTS " + KV_TABLE
                + " (key TEXT PRIMARY KEY, value TEXT)");
    }

    @Override
    public void onUpgrade(SQLiteDatabase db, int oldVersion, int newVersion) {
        // النسخة 1 بس دلوقتي؛ أي ترقية جاية لازم تحافظ على بيانات المستخدم.
        onCreate(db);
    }

    // ---------- مخزن مفتاح/قيمة ----------

    public void put(String key, String value) {
        ContentValues values = new ContentValues();
        values.put("key", key);
        values.put("value", value);
        getWritableDatabase().insertWithOnConflict(
                KV_TABLE, null, values, SQLiteDatabase.CONFLICT_REPLACE);
    }

    public String get(String key, String fallback) {
        Cursor cursor = getReadableDatabase().query(
                KV_TABLE, new String[]{"value"}, "key = ?",
                new String[]{key}, null, null, null);
        try {
            if (cursor.moveToFirst() && !cursor.isNull(0)) return cursor.getString(0);
            return fallback;
        } finally {
            cursor.close();
        }
    }

    public void remove(String key) {
        getWritableDatabase().delete(KV_TABLE, "key = ?", new String[]{key});
    }

    public List<String> keys() {
        List<String> out = new ArrayList<>();
        Cursor cursor = getReadableDatabase().query(
                KV_TABLE, new String[]{"key"}, null, null, null, null, "key ASC");
        try {
            while (cursor.moveToNext()) out.add(cursor.getString(0));
        } finally {
            cursor.close();
        }
        return out;
    }

    // ---------- جداول عامة ----------

    /**
     * بينشئ جدول بعمود id تلقائي + أعمدة نصية.
     * مثال: createTable("notes", "title", "body")
     */
    public void createTable(String table, String... textColumns) {
        StringBuilder sql = new StringBuilder("CREATE TABLE IF NOT EXISTS ")
                .append(ident(table))
                .append(" (id INTEGER PRIMARY KEY AUTOINCREMENT");
        for (String column : textColumns) {
            sql.append(", ").append(ident(column)).append(" TEXT");
        }
        sql.append(")");
        getWritableDatabase().execSQL(sql.toString());
    }

    /** بيدخل صف ويرجع الـ id بتاعه (أو -1 لو فشل). */
    public long insert(String table, Map<String, String> row) {
        return getWritableDatabase().insert(ident(table), null, toValues(row));
    }

    /** كل الصفوف كقوائم قواميس نصية، الأحدث آخر حاجة (ترتيب id). */
    public List<Map<String, String>> all(String table) {
        List<Map<String, String>> rows = new ArrayList<>();
        Cursor cursor = getReadableDatabase().query(
                ident(table), null, null, null, null, null, "id ASC");
        try {
            String[] columns = cursor.getColumnNames();
            while (cursor.moveToNext()) {
                Map<String, String> row = new LinkedHashMap<>();
                for (int i = 0; i < columns.length; i++) {
                    row.put(columns[i], cursor.isNull(i) ? "" : cursor.getString(i));
                }
                rows.add(row);
            }
        } finally {
            cursor.close();
        }
        return rows;
    }

    /** بيعدل صف بالـ id ويرجع عدد الصفوف اللي اتعدلت. */
    public int updateById(String table, long id, Map<String, String> row) {
        return getWritableDatabase().update(
                ident(table), toValues(row), "id = ?",
                new String[]{String.valueOf(id)});
    }

    /** بيحذف صف بالـ id ويرجع عدد الصفوف اللي اتحذفت. */
    public int deleteById(String table, long id) {
        return getWritableDatabase().delete(
                ident(table), "id = ?", new String[]{String.valueOf(id)});
    }

    public long count(String table) {
        Cursor cursor = getReadableDatabase().rawQuery(
                "SELECT COUNT(*) FROM " + ident(table), null);
        try {
            return cursor.moveToFirst() ? cursor.getLong(0) : 0;
        } finally {
            cursor.close();
        }
    }

    private static ContentValues toValues(Map<String, String> row) {
        ContentValues values = new ContentValues();
        if (row != null) {
            for (Map.Entry<String, String> entry : row.entrySet()) {
                values.put(ident(entry.getKey()), entry.getValue());
            }
        }
        return values;
    }

    private static String ident(String name) {
        if (name == null || !IDENT.matcher(name).matches()) {
            throw new IllegalArgumentException(
                    "اسم جدول/عمود غير صالح: " + name
                            + " (حروف إنجليزية وأرقام و_ بس، وميبدأش برقم)");
        }
        return name;
    }
}
