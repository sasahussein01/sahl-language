# برهان ناتيف — Native proof (JNI + أمان)

مثال إثبات الناتيف والأمان في سهل: كود C حقيقي في
`native/math.c` (`add`/`mul`/`hypot2`) معلن في قسم `native`
في `sahl.json`، المترجم بيولد جسر JNI وبيجمع
`lib/arm64-v8a/libsahlnative.so` جوه الـAPK، ومن سهل بيتنادى
بـ`ناتيف("add", 20, 22)`. كمان `احفظ_آمن`/`اقرا_آمن`
(AES-256-GCM بمفتاح AndroidKeyStore) وإعداد تثبيت شهادة في
قسم `security` (البصمة placeholder لمضيف `api.example.com` —
بدّلها ببصمة خادمك الحقيقية).

```bash
python3 sahlc.py build examples/native-proof \
  -o examples/native-proof/NativeProof.apk
python3 sahlc.py sbom examples/native-proof
```

بصراحة: مفيش Android NDK في `.toolchain` على الجهاز ده،
فالـ`.so` اتجمع بـclang المضيف cross-compile freestanding
(arm64 حقيقي، من غير libc) واتحقق من الـELF ورمز JNI والـdex
في الـAPK، وإثبات مضيف بـctypes شغّل نفس الدوال. لسه
ماتجربش على هاتف فعلي. التفاصيل: `docs/native-security.md`.
