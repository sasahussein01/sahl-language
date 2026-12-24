# موجة الناتيف 25 — برهان

تطبيق إثبات للربط الناتيف مكتوب النوع: دوال C في
`native/typed.c` بتوقيعات معلنة في `sahl.json` (legacy `add`
و`sum_array` مصفوفة و`apply_twice` رد نداء سهل من C و`text_len`/
`echo_label` نص و`is_positive` منطقي و`square_long` طويل
و`bump` فارغ). الشرح الكامل: `docs/native-wave25.md` في جذر
الريبو.

بصراحة: على جهاز البناء الحالي مفيش Android NDK، فالمكتبة
اتجمعت host clang freestanding (من غير libc) لمعمارية
arm64-v8a واتحقق من ELF والرموز، واتشغلت فعلياً على JVM
المضيف بنفس الجسر المولّد. لسه ماتجربتش على هاتف فعلي (A72).

```bash
python3 sahlc.py build examples/wave25-showcase -o dist/SahlWave25.apk
python3 tests/test_wave25_native.py
```
