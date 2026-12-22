/* كود C حقيقي بيتنادى من سهل عبر JNI: ناتيف("add", 2, 3)
   اتفاقية سهل: كل دالة معلنة في sahl.json شكلها
   double name(double a, double b) والمترجم بيولد الجسر. */
double add(double a, double b) { return a + b; }
double mul(double a, double b) { return a * b; }
/* جذر a^2+b^2 من غير libc (نيوتن) — بيشتغل حتى من غير NDK */
double hypot2(double a, double b) {
    double s = a * a + b * b;
    if (s <= 0) return 0;
    double x = s;
    for (int i = 0; i < 40; i++) x = 0.5 * (x + s / x);
    return x;
}
