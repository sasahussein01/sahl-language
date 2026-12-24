/* كود C حقيقي مكتوب النوع (موجة 25) — من غير libc عشان يتبني
   freestanding من غير NDK كمان. التوقيعات معلنة في sahl.json. */
double add(double a, double b) { return a + b; }

double sum_array(const double *a, int len) {
    double s = 0;
    for (int i = 0; i < len; i++) s += a[i];
    return s;
}

/* رد نداء سهل: cb عدد -> عدد، بيتنادى متزامناً على نفس الخيط */
double apply_twice(double (*cb)(double), double x) {
    return cb(cb(x));
}

int text_len(const char *s) {
    int n = 0;
    while (s && s[n]) n++;
    return n;
}

/* النص الراجع بيتنسخ فوراً في الجسر — ماينفعش يكون ذاكرة
   محتاجة تحرير. هنا بنرجع المدخل نفسه كمثال آمن. */
const char *echo_label(const char *s, int n) {
    (void) n;
    return s;
}

int is_positive(double x) { return x > 0; }
long long square_long(long long x) { return x * x; }

static int counter = 0;
void bump(void) { counter++; }
int counter_value(void) { return counter; }
