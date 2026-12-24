# خادم MCP تجريبي — Sahl MCP Server Example

مثال على **Model Context Protocol (MCP)** جنب لغة سهل: برنامج
سهل (`main.sahl`) بيعرّف الأدوات ويبني طلب JSON-RPC، وخادم
بايثون (`server.py`) بيقدم نفس الأدوات فوق stdio لأي عميل MCP.

بصراحة: الخادم بايثون لأن سهل لسه مفيهاش مكوّن خادم stdio
طويل العمر؛ ده مثال تكامل، مش ادعاء إن الخادم مكتوب بسهل.
برنامج سهل شغال بالمفسر وبيطبع طلب جاهز يتبعت للخادم.

من موجة 23 الأدوات نفسها فيها خادم MCP حي أشمل:
`python3 sahlc.py mcp --root مشروعك` (أدوات قراءة بس محصورة في
جذر + موارد توثيق + مطالبات — `docs/ai-mcp-web-wave23.md`).
المثال ده لسه مفيد كأبسط تكامل منفصل.

## الأدوات

| الأداة | بتعمل ايه | مدخلات |
|---|---|---|
| `calculator` | حساب تعبير رياضي آمن (تحليل `ast`، من غير `eval`): أرقام و`+ - * / // % **` وأقواس | `expression` نص |
| `list_files` | قائمة ملفات ومجلدات جوه مجلد الجذر المسموح | `path` نسبي اختياري |
| `read_file` | قراءة ملف نصي جوه الجذر، بحد 64KB | `path` نسبي |

أدوات الملفات **قراءة بس** ومحصورة في مجلد جذر واحد:
افتراضياً مجلد المثال ده، أو متغير البيئة `SAHL_MCP_ROOT`.
الخروج بره الجذر بـ`../` بيترفض، ومفيش كتابة أو حذف.

## البروتوكول

JSON-RPC 2.0 فوق stdio، كل رسالة سطر JSON واحد. الطرق
المدعومة: `initialize` و`notifications/initialized` (من غير
رد) و`ping` و`tools/list` و`tools/call`. خطأ الأداة بيرجع
نتيجة `isError: true`، وطريقة مش معروفة بترجع خطأ `-32601`.

## تشغيل وتجربة

```bash
python3 server.py   # بيستنى رسايل على stdin، والتسجيل على stderr
python3 ../../sahlc.py run main.sahl   # برنامج سهل المرافق
```

تجربة يدوية سريعة (طلبات جاهزة في `requests.jsonl`):

```bash
python3 server.py < requests.jsonl
```

## توصيله بعميل MCP

أي عميل MCP بيدعم خوادم stdio يقدر يشغله بالأمر ده
(بدّل المسار بمسارك):

```json
{
  "mcpServers": {
    "sahl-example": {
      "command": "python3",
      "args": ["/path/to/new-language/examples/mcp-server/server.py"],
      "env": {"SAHL_MCP_ROOT": "/path/to/new-language/examples/mcp-server"}
    }
  }
}
```

## اختبار

`python3 ../../tests/test_proof_apps.py` بيبعت للخادم طلبات
JSON-RPC حقيقية (initialize وtools/list وtools/call للحاسبة
والملفات ومحاولة خروج بره الجذر) وبيتحقق من الردود.
