"""موجة 21 — ألعاب/وسائط/ثلاثي أبعاد أعمق (wave8 of 12h mission).

فوق الموجود (لوحة_لعبة SurfaceView، جسم_فيزيائي AABB، منظر_ثلاثي
برمجي، تغيير حجم/قص/تدوير صورة):
- محرك 2D: مشهد/كيانات (فيزياء جماعية + رسم)، جسيمات حتمية،
  كاميرا (إزاحة/تكبير/اهتزاز)، خريطة بلاطات، سبرايت مقطوع من
  ورقة، صورة/مستطيل مدوّر، قوس/مضلع/تدرج، شفافية رسم، لمس متعدد.
- فيزياء: تصادم دائرة-مستطيل، انعكاس سرعة، نابض بين جسمين،
  شعاع (raycast) على الأجسام، خطوة دقيقة بخطوات فرعية، حركة نحو
  هدف، منحنيات تخفيف، زاوية/دوران نحو.
- صوت: موجات (جيبية/مربعة/مثلثة/منشار/ضوضاء) بحجم وتوازن
  ستيريو، لحن متسلسل، صوت انفجار ضوضاء متناقص، عيّنة موجة نقية.
- صورة: مرشحات (رمادي/عكس/سطوع/تباين/تشبع/ضبابية/حدة)، قلب،
  لون مهيمن/متوسط. فيديو/صوت: معلومات واستخراج إطار (APK).
- ثلاثي: عرض OpenGL ES 2 حقيقي (مكعب ملوّن دوّار) + شبكة
  برمجية (رؤوس/وجوه) تُرسم على لوحة اللعبة + إسقاط/إضاءة نقية.

الدلالات النقية واحدة في المفسر وJava (نفس الأرقام/البذور).
حدود صريحة: GLSurfaceView مكعب واحد بلا نماذج/خامات خارجية؛
الفيزياء AABB/دائرة بسيطة مش محرك كامل (لا مفاصل/احتكاك دوراني)؛
معلومات الفيديو/إطاره ملف محلي في APK بس (المفسر بيرجع حالة
صريحة)؛ مرشحات الصورة على ملفات التطبيق/المشروع.
"""
import math

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE21_ARITY", "WAVE21_CONTAINER", "make_wave21_builtins",
           "check_wave21", "WAVE_NAMES", "FILTER_OPS", "EASING_NAMES"]

WAVE_NAMES = {"جيبية": "sine", "sine": "sine", "مربعة": "square",
              "square": "square", "مثلثة": "triangle",
              "triangle": "triangle", "منشار": "sawtooth",
              "sawtooth": "sawtooth", "ضوضاء": "noise",
              "noise": "noise"}
FILTER_OPS = {"رمادي": "gray", "gray": "gray", "عكس": "invert",
              "invert": "invert", "سطوع": "brightness",
              "brightness": "brightness", "تباين": "contrast",
              "contrast": "contrast", "تشبع": "saturation",
              "saturation": "saturation", "ضبابية": "blur",
              "blur": "blur", "حدة": "sharpen", "sharpen": "sharpen"}
EASING_NAMES = {"خطي": "linear", "linear": "linear",
                "دخول": "ease_in", "ease_in": "ease_in",
                "خروج": "ease_out", "ease_out": "ease_out",
                "دخول_خروج": "ease_in_out",
                "ease_in_out": "ease_in_out",
                "ارتداد": "bounce", "bounce": "bounce",
                "مرن": "elastic", "elastic": "elastic"}

# (عربي, إنجليزي, دالة Java في SahlWave21, أدنى, أقصى)
_SPECS = [
    ("مشهد_لعبة", "game_scene", "makeScene", 0, 2),
    ("كيان_لعبة", "game_entity", "makeEntity", 1, 6),
    ("اضف_كيان", "add_entity", "addEntity", 2, 2),
    ("احذف_كيان", "remove_entity", "removeEntity", 2, 2),
    ("ابحث_كيان", "find_entity", "findEntity", 2, 2),
    ("كيانات_مشهد", "scene_entities", "sceneEntities", 1, 1),
    ("خطوة_مشهد", "step_scene", "stepScene", 2, 3),
    ("رسم_مشهد", "draw_scene", "drawScene", 1, 1),
    ("جسيمات_انفجار", "burst_particles", "burstParticles", 2, 6),
    ("خطوة_جسيمات", "step_particles", "stepParticles", 2, 3),
    ("رسم_جسيمات", "draw_particles", "drawParticles", 1, 1),
    ("عين_كاميرا", "set_camera", "setCamera", 2, 3),
    ("اعد_كاميرا", "reset_camera", "resetCamera", 0, 0),
    ("اهتزاز_كاميرا", "camera_shake", "cameraShake", 2, 2),
    ("خريطة_بلاطات", "tilemap", "makeTilemap", 2, 3),
    ("رسم_بلاطات", "draw_tilemap", "drawTilemap", 3, 3),
    ("بلاطة_عند", "tile_at", "tileAt", 3, 3),
    ("هل_بلاطة_صلبة", "tile_solid", "tileSolid", 3, 3),
    ("اطار_حركة", "anim_frame", "animFrame", 3, 4),
    ("رسم_سبرايت_مقطوع", "draw_sprite_frame", "drawSpriteFrame", 8, 9),
    ("رسم_صورة_مدورة", "draw_image_rotated", "drawImageRotated", 6, 7),
    ("رسم_مستطيل_مدور", "draw_rect_rotated", "drawRectRotated", 6, 7),
    ("رسم_قوس", "draw_arc", "drawArc", 5, 7),
    ("رسم_مضلع", "draw_polygon", "drawPolygon", 2, 3),
    ("رسم_تدرج", "draw_gradient", "drawGradient", 6, 7),
    ("شفافية_رسم", "set_draw_alpha", "setDrawAlpha", 1, 1),
    ("عرض_نص_لعبة", "measure_game_text", "measureGameText", 1, 2),
    ("عند_لمس_متعدد", "on_multi_touch", "onMultiTouch", 2, 2),
    ("محاكاة_لمس_متعدد", "simulate_multi_touch",
     "simulateMultiTouch", 2, 3),
    ("تصادم_دائرة_مستطيل", "circle_rect_collide",
     "circleRectCollide", 7, 7),
    ("انعكاس_سرعة", "reflect_velocity", "reflectVelocity", 4, 5),
    ("نابض_فيزياء", "spring_bodies", "springBodies", 4, 5),
    ("شعاع_فيزياء", "raycast_physics", "raycast", 5, 5),
    ("خطوة_فيزياء_دقيقة", "step_physics_fine", "stepPhysicsFine",
     3, 4),
    ("حرك_نحو", "move_towards", "moveTowards", 6, 6),
    ("منحنى_حركة", "easing_curve", "easing", 2, 2),
    ("زاوية_نحو", "angle_towards", "angleTowards", 4, 4),
    ("دوران_نحو", "rotate_towards", "rotateTowards", 3, 3),
    ("نغمة_موجة", "wave_tone", "waveTone", 1, 5),
    ("لحن_لعبة", "game_melody", "gameMelody", 1, 3),
    ("صوت_انفجار", "explosion_sound", "explosionSound", 0, 2),
    ("عينة_موجة", "wave_sample", "waveSample", 2, 3),
    ("مرشح_صورة", "filter_image", "filterImage", 3, 4),
    ("اقلب_صورة", "flip_image", "flipImage", 3, 3),
    ("لون_مهيمن_صورة", "dominant_color", "dominantColor", 1, 1),
    ("متوسط_لون_صورة", "average_color", "averageColor", 1, 1),
    ("معلومات_فيديو", "video_info", "videoInfo", 1, 1),
    ("صورة_من_فيديو", "video_frame", "videoFrame", 3, 3),
    ("معلومات_صوت", "audio_info", "audioInfo", 1, 1),
    ("دوران_ثلاثي_حقيقي", "gl_rotate", "glRotate", 3, 3),
    ("سرعة_ثلاثي_حقيقي", "gl_speed", "glSpeed", 2, 2),
    ("حالة_ثلاثي_حقيقي", "gl_state", "glState", 1, 1),
    ("اسقاط_ثلاثي", "project_3d", "project3d", 3, 6),
    ("شبكة_ثلاثي", "mesh_3d", "makeMesh", 2, 2),
    ("رسم_شبكة_ثلاثي", "draw_mesh_3d", "drawMesh", 4, 7),
    ("اضاءة_وجه", "face_lighting", "faceLighting", 2, 2),
]
WAVE21_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE21_ARITY[_ar] = (_lo, _hi, f"SahlWave21.{_java}")
    WAVE21_ARITY[_en] = (_lo, _hi, f"SahlWave21.{_java}")
# مكوّن حاوية (زي لوحة_لعبة): بيتبني في codegen بتمرير الحاوية
WAVE21_CONTAINER = {"عرض_ثلاثي_حقيقي", "gl_view", "opengl_view"}


def _err(msg, line=None):
    raise SahlError(msg, line)


def _num(v, name, line=None):
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        _err(f"«{name}» بتاخد أرقام بس، جالها {v!r}", line)
    return float(v)


def _clean(v):
    v = float(v)
    return int(v) if v == int(v) and abs(v) < 1e15 else v


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


# ---------------------------------------------------------------- مشهد
def make_scene(width=360, height=480, line=None):
    return {"__scene": True,
            "عرض": _clean(max(1, _num(width, "مشهد_لعبة", line))),
            "ارتفاع": _clean(max(1, _num(height, "مشهد_لعبة", line))),
            "كيانات": [], "وقت": 0}


def make_entity(name, x=0, y=0, w=40, h=40, opts=None, line=None):
    from .wave11_lang import make_body
    body = make_body(x, y, w, h, line=line)
    body["__entity"] = True
    body["اسم"] = str(name)
    body["لون"] = "#256B57"
    body["شكل"] = "مستطيل"
    if isinstance(opts, dict):
        for k in ("لون", "شكل", "سرعة_س", "سرعة_ص", "جاذبية",
                  "ارتداد", "احتكاك", "احتكاك_هواء", "كتلة", "ثابت"):
            if k in opts:
                body[k] = opts[k]
    elif opts is not None:
        body["لون"] = str(opts)
    if body["شكل"] not in ("مستطيل", "دائرة", "نجمة", "مثلث",
                           "rect", "circle", "star", "triangle"):
        _err(f"شكل كيان مش معروف «{body['شكل']}» — "
             "مستطيل/دائرة/نجمة/مثلث", line)
    return body


def _scene(v, name, line=None):
    if not isinstance(v, dict) or not v.get("__scene"):
        _err(f"«{name}» محتاجة مشهد من مشهد_لعبة(عرض، ارتفاع)", line)
    return v


def _entity(v, name, line=None):
    if not isinstance(v, dict) or not v.get("__entity"):
        _err(f"«{name}» محتاجة كيان من كيان_لعبة(اسم، س، ص)", line)
    return v


def step_scene(scene, dt, substeps=1, line=None):
    """فيزياء كل الكيانات + حل تصادمات الأزواج، بخطوات فرعية."""
    from .wave11_lang import resolve_collision, step_body
    _scene(scene, "خطوة_مشهد", line)
    dt = _num(dt, "خطوة_مشهد", line)
    if dt < 0 or dt > 5:
        _err("فرق وقت المشهد بين 0 و5 ثواني", line)
    n = int(_clamp(_num(substeps, "خطوة_مشهد", line), 1, 16))
    bounds = {"عرض": scene["عرض"], "ارتفاع": scene["ارتفاع"]}
    hits = 0
    for _ in range(n):
        for e in scene["كيانات"]:
            step_body(e, dt / n, bounds, line)
        ents = scene["كيانات"]
        for i in range(len(ents)):
            for j in range(i + 1, len(ents)):
                if resolve_collision(ents[i], ents[j], line):
                    hits += 1
    scene["وقت"] = _clean(float(scene.get("وقت", 0)) + dt)
    return hits


# ---------------------------------------------------------------- جسيمات
def _lcg(seed):
    """مولّد حتمي واحد في المفسر وJava (نفس الانفجار كل مرة)."""
    state = seed & 0x7FFFFFFF or 1
    while True:
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        yield state / 0x7FFFFFFF


def burst_particles(x, y, count=24, color="ذهبي", speed=220,
                    life=0.8, line=None):
    x = _num(x, "جسيمات_انفجار", line)
    y = _num(y, "جسيمات_انفجار", line)
    count = int(_clamp(_num(count, "جسيمات_انفجار", line), 1, 500))
    speed = _num(speed, "جسيمات_انفجار", line)
    life = max(0.05, _num(life, "جسيمات_انفجار", line))
    seed = int(abs(x * 31 + y * 17 + count * 101)) + 7
    rnd = _lcg(seed)
    out = []
    for _ in range(count):
        ang = next(rnd) * math.tau
        sp = speed * (0.35 + 0.65 * next(rnd))
        out.append({"س": _clean(x), "ص": _clean(y),
                    "سرعة_س": _clean(math.cos(ang) * sp),
                    "سرعة_ص": _clean(math.sin(ang) * sp),
                    "عمر": _clean(life * (0.5 + 0.5 * next(rnd))),
                    "عمر_كلي": _clean(life),
                    "حجم": _clean(2 + 4 * next(rnd)),
                    "لون": str(color)})
    return out


def step_particles(particles, dt, gravity=520, line=None):
    if not isinstance(particles, list):
        _err("«خطوة_جسيمات» محتاجة قائمة من جسيمات_انفجار", line)
    dt = _num(dt, "خطوة_جسيمات", line)
    g = _num(gravity, "خطوة_جسيمات", line)
    alive = []
    for p in particles:
        if not isinstance(p, dict):
            continue
        p["عمر"] = _clean(float(p.get("عمر", 0)) - dt)
        if float(p["عمر"]) <= 0:
            continue
        p["سرعة_ص"] = _clean(float(p.get("سرعة_ص", 0)) + g * dt)
        p["س"] = _clean(float(p.get("س", 0))
                        + float(p.get("سرعة_س", 0)) * dt)
        p["ص"] = _clean(float(p.get("ص", 0))
                        + float(p.get("سرعة_ص", 0)) * dt)
        alive.append(p)
    particles[:] = alive
    return particles


def camera_shake(magnitude, time, line=None):
    m = _num(magnitude, "اهتزاز_كاميرا", line)
    t = _num(time, "اهتزاز_كاميرا", line)
    return [_clean(math.sin(t * 61.7) * m),
            _clean(math.cos(t * 53.3) * m)]


# ---------------------------------------------------------------- بلاطات
SOLID_TILES = set("#%@=X")


def make_tilemap(rows, tile=32, palette=None, line=None):
    if not isinstance(rows, list) or not rows \
            or not all(isinstance(r, str) for r in rows):
        _err("«خريطة_بلاطات» محتاجة قائمة نصوص، مثال "
             "[\"####\", \"#..#\", \"####\"]", line)
    tile = max(1, _num(tile, "خريطة_بلاطات", line))
    return {"__tilemap": True, "صفوف": list(rows),
            "بلاطة": _clean(tile),
            "ألوان": palette if isinstance(palette, dict) else {},
            "أعمدة": max(len(r) for r in rows), "أسطر": len(rows)}


def _tilemap(v, name, line=None):
    if not isinstance(v, dict) or not v.get("__tilemap"):
        _err(f"«{name}» محتاجة خريطة من خريطة_بلاطات(صفوف، حجم)",
             line)
    return v


def tile_at(tilemap, px, py, line=None):
    _tilemap(tilemap, "بلاطة_عند", line)
    t = float(tilemap["بلاطة"])
    col = int(math.floor(_num(px, "بلاطة_عند", line) / t))
    row = int(math.floor(_num(py, "بلاطة_عند", line) / t))
    rows = tilemap["صفوف"]
    if row < 0 or row >= len(rows) or col < 0 \
            or col >= len(rows[row]):
        return ""
    return rows[row][col]


def tile_solid(tilemap, px, py, line=None):
    ch = tile_at(tilemap, px, py, line)
    if not ch:
        return False
    spec = tilemap.get("ألوان", {}).get(ch)
    if isinstance(spec, dict) and "صلب" in spec:
        return bool(spec["صلب"])
    return ch in SOLID_TILES


def anim_frame(time, fps, count, loop=True, line=None):
    t = max(0.0, _num(time, "اطار_حركة", line))
    fps = max(0.01, _num(fps, "اطار_حركة", line))
    count = max(1, int(_num(count, "اطار_حركة", line)))
    idx = int(t * fps)
    return idx % count if loop else min(idx, count - 1)


# ---------------------------------------------------------------- فيزياء
def circle_rect_collide(cx, cy, r, x, y, w, h, line=None):
    cx, cy, r, x, y, w, h = [_num(v, "تصادم_دائرة_مستطيل", line)
                              for v in (cx, cy, r, x, y, w, h)]
    nx = _clamp(cx, x, x + w)
    ny = _clamp(cy, y, y + h)
    return (cx - nx) ** 2 + (cy - ny) ** 2 <= abs(r) ** 2


def reflect_velocity(vx, vy, nx, ny, restitution=1, line=None):
    vx, vy, nx, ny = [_num(v, "انعكاس_سرعة", line)
                      for v in (vx, vy, nx, ny)]
    rest = _clamp(_num(restitution, "انعكاس_سرعة", line), 0, 1)
    length = math.hypot(nx, ny)
    if length == 0:
        _err("اتجاه الانعكاس (العمودي) مينفعش يكون صفر", line)
    nx, ny = nx / length, ny / length
    dot = vx * nx + vy * ny
    return [_clean(vx - (1 + rest) * dot * nx),
            _clean(vy - (1 + rest) * dot * ny)]


def spring_bodies(a, b, rest_length, stiffness, dt=1 / 60,
                  line=None):
    """نابض هوك بين مركزَي جسمين: قوة على الاتنين عكس بعض."""
    from .wave11_lang import apply_force
    for body in (a, b):
        if not isinstance(body, dict) or not body.get("__body"):
            _err("«نابض_فيزياء» محتاج جسمين من جسم_فيزيائي", line)
    rest = _num(rest_length, "نابض_فيزياء", line)
    k = _num(stiffness, "نابض_فيزياء", line)
    dt = _num(dt, "نابض_فيزياء", line)
    ax = float(a["س"]) + float(a["عرض"]) / 2
    ay = float(a["ص"]) + float(a["ارتفاع"]) / 2
    bx = float(b["س"]) + float(b["عرض"]) / 2
    by = float(b["ص"]) + float(b["ارتفاع"]) / 2
    dx, dy = bx - ax, by - ay
    dist = math.hypot(dx, dy) or 0.0001
    force = k * (dist - rest)
    fx, fy = force * dx / dist, force * dy / dist
    if not a.get("ثابت"):
        apply_force(a, fx, fy, dt, line)
    if not b.get("ثابت"):
        apply_force(b, -fx, -fy, dt, line)
    return _clean(dist)


def raycast(x, y, dx, dy, bodies, line=None):
    """شعاع ضد مستطيلات الأجسام (slab): أقرب اصطدام أو لا شيء."""
    x, y, dx, dy = [_num(v, "شعاع_فيزياء", line)
                    for v in (x, y, dx, dy)]
    if dx == 0 and dy == 0:
        _err("اتجاه الشعاع مينفعش يكون صفر", line)
    if not isinstance(bodies, list):
        _err("«شعاع_فيزياء» محتاج قائمة أجسام/كيانات", line)
    best = None
    for body in bodies:
        if not isinstance(body, dict) or "س" not in body:
            continue
        bx, by = float(body["س"]), float(body["ص"])
        bw = float(body.get("عرض", 0))
        bh = float(body.get("ارتفاع", 0))
        tmin, tmax = 0.0, float("inf")
        ok = True
        for origin, direction, lo, hi in (
                (x, dx, bx, bx + bw), (y, dy, by, by + bh)):
            if direction == 0:
                if origin < lo or origin > hi:
                    ok = False
                    break
            else:
                t1 = (lo - origin) / direction
                t2 = (hi - origin) / direction
                tmin = max(tmin, min(t1, t2))
                tmax = min(tmax, max(t1, t2))
                if tmin > tmax:
                    ok = False
                    break
        if ok and (best is None or tmin < best[0]):
            best = (tmin, body)
    if best is None:
        return {"اصاب": False, "hit": False, "مسافة": -1,
                "distance": -1}
    t, body = best
    dist = t * math.hypot(dx, dy)
    return {"اصاب": True, "hit": True, "مسافة": _clean(dist),
            "distance": _clean(dist), "س": _clean(x + dx * t),
            "ص": _clean(y + dy * t), "اسم": body.get("اسم", "")}


def step_physics_fine(body, dt, bounds, substeps=4, line=None):
    from .wave11_lang import step_body
    n = int(_clamp(_num(substeps, "خطوة_فيزياء_دقيقة", line), 1, 32))
    dt = _num(dt, "خطوة_فيزياء_دقيقة", line)
    for _ in range(n):
        step_body(body, dt / n, bounds, line)
    return body


def move_towards(x, y, tx, ty, speed, dt, line=None):
    x, y, tx, ty, speed, dt = [
        _num(v, "حرك_نحو", line) for v in (x, y, tx, ty, speed, dt)]
    dx, dy = tx - x, ty - y
    dist = math.hypot(dx, dy)
    step = abs(speed) * max(0.0, dt)
    if dist == 0 or step >= dist:
        return [_clean(tx), _clean(ty), True]
    return [_clean(x + dx / dist * step),
            _clean(y + dy / dist * step), False]


def easing(name, t, line=None):
    canon = EASING_NAMES.get(str(name).strip())
    if canon is None:
        _err(f"منحنى حركة مش معروف «{name}» — "
             "خطي/دخول/خروج/دخول_خروج/ارتداد/مرن", line)
    t = _clamp(_num(t, "منحنى_حركة", line), 0, 1)
    if canon == "linear":
        v = t
    elif canon == "ease_in":
        v = t * t * t
    elif canon == "ease_out":
        v = 1 - (1 - t) ** 3
    elif canon == "ease_in_out":
        v = 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2
    elif canon == "bounce":
        if t < 1 / 2.75:
            v = 7.5625 * t * t
        elif t < 2 / 2.75:
            t -= 1.5 / 2.75
            v = 7.5625 * t * t + 0.75
        elif t < 2.5 / 2.75:
            t -= 2.25 / 2.75
            v = 7.5625 * t * t + 0.9375
        else:
            t -= 2.625 / 2.75
            v = 7.5625 * t * t + 0.984375
    else:  # elastic
        v = 1 if t == 1 else (
            0 if t == 0 else
            2 ** (-10 * t) * math.sin((t * 10 - 0.75)
                                      * (2 * math.pi / 3)) + 1)
    return _clean(v)


def angle_towards(x, y, tx, ty, line=None):
    x, y, tx, ty = [_num(v, "زاوية_نحو", line)
                    for v in (x, y, tx, ty)]
    return _clean(math.degrees(math.atan2(ty - y, tx - x)))


def rotate_towards(current, target, max_step, line=None):
    current = _num(current, "دوران_نحو", line)
    target = _num(target, "دوران_نحو", line)
    step = abs(_num(max_step, "دوران_نحو", line))
    diff = (target - current + 180) % 360 - 180
    if abs(diff) <= step:
        return _clean(target % 360)
    return _clean((current + (step if diff > 0 else -step)) % 360)


# ---------------------------------------------------------------- صوت
def wave_name(name, line=None):
    canon = WAVE_NAMES.get(str(name).strip())
    if canon is None:
        _err(f"موجة صوت مش معروفة «{name}» — "
             "جيبية/مربعة/مثلثة/منشار/ضوضاء", line)
    return canon


def wave_sample(name, phase, line=None):
    """عيّنة موجة عند طور 0..1 (نقية، نفس Java). ضوضاء حتمية."""
    canon = wave_name(name, line)
    p = _num(phase, "عينة_موجة", line) % 1.0
    if canon == "sine":
        v = math.sin(p * math.tau)
    elif canon == "square":
        v = 1.0 if p < 0.5 else -1.0
    elif canon == "triangle":
        v = 4 * abs(p - 0.5) - 1
        v = -v
    elif canon == "sawtooth":
        v = 2 * p - 1
    else:
        seed = int(p * 100000) + 13
        v = next(_lcg(seed)) * 2 - 1
    return _clean(v)


def validate_melody(notes, line=None):
    if not isinstance(notes, list) or not notes:
        _err("«لحن_لعبة» محتاج قائمة نغمات [[تردد، ملي], ...]", line)
    out = []
    for note in notes:
        if isinstance(note, dict):
            freq = note.get("تردد", note.get("freq", 0))
            ms = note.get("مدة", note.get("ms", 150))
        elif isinstance(note, list) and len(note) >= 2:
            freq, ms = note[0], note[1]
        else:
            _err("كل نغمة [تردد، مدة_ملي] أو "
                 "{\"تردد\": 440، \"مدة\": 150}", line)
        out.append((_clamp(_num(freq, "لحن_لعبة", line), 0, 8000),
                    _clamp(_num(ms, "لحن_لعبة", line), 10, 4000)))
    return out


# ---------------------------------------------------------------- ثلاثي
def project_3d(x, y, z, scale=120, cx=0, cy=0, line=None):
    x, y, z, scale, cx, cy = [
        _num(v, "اسقاط_ثلاثي", line) for v in (x, y, z, scale, cx, cy)]
    if z <= -3:
        _err("«اسقاط_ثلاثي» العمق ع لازم يكون أكبر من -3 "
             "(النقطة ورا الكاميرا أو عليها)", line)
    if scale <= 0:
        _err("«اسقاط_ثلاثي» المقياس لازم يكون موجب", line)
    factor = 3.0 / (3.0 + z)
    return [_clean(cx + x * scale * factor),
            _clean(cy - y * scale * factor), _clean(factor)]


def make_mesh(vertices, faces, line=None):
    if not isinstance(vertices, list) or len(vertices) < 3:
        _err("«شبكة_ثلاثي» محتاجة رؤوس [[س،ص،ع], ...] (3 على الأقل)",
             line)
    verts = []
    for v in vertices:
        if not isinstance(v, list) or len(v) < 3:
            _err("كل رأس ثلاثي [س، ص، ع]", line)
        verts.append([_clean(_num(c, "شبكة_ثلاثي", line))
                      for c in v[:3]])
    if not isinstance(faces, list) or not faces:
        _err("«شبكة_ثلاثي» محتاجة وجوه [[0،1،2], ...]", line)
    out_faces = []
    for f in faces:
        if not isinstance(f, list) or len(f) < 3:
            _err("كل وجه قائمة فهارس رؤوس (3 على الأقل)", line)
        idx = []
        for i in f:
            i = int(_num(i, "شبكة_ثلاثي", line))
            if i < 0 or i >= len(verts):
                _err(f"فهرس رأس {i} بره الشبكة ({len(verts)} رأس)",
                     line)
            idx.append(i)
        out_faces.append(idx)
    return {"__mesh": True, "رؤوس": verts, "وجوه": out_faces}


def face_lighting(normal, light, line=None):
    if not isinstance(normal, list) or len(normal) < 3 \
            or not isinstance(light, list) or len(light) < 3:
        _err("«اضاءة_وجه» محتاجة متجهين [س،ص،ع]: عمودي الوجه "
             "واتجاه النور", line)
    n = [_num(c, "اضاءة_وجه", line) for c in normal[:3]]
    l = [_num(c, "اضاءة_وجه", line) for c in light[:3]]
    nl = math.sqrt(sum(c * c for c in n))
    ll = math.sqrt(sum(c * c for c in l))
    if nl == 0 or ll == 0:
        _err("متجه الإضاءة مينفعش يكون صفر", line)
    dot = sum(a * b for a, b in zip(n, l)) / (nl * ll)
    return _clean(_clamp(0.25 + 0.75 * max(0.0, dot), 0, 1))


# ---------------------------------------------------------------- صورة
def filter_op(name, line=None):
    canon = FILTER_OPS.get(str(name).strip())
    if canon is None:
        _err(f"مرشح صورة مش معروف «{name}» — رمادي/عكس/سطوع/"
             "تباين/تشبع/ضبابية/حدة", line)
    return canon


def _filter_pixels(w, h, px, op, value):
    """px RGBA bytearray — نفس عمليات Java (تقريب بسيط)."""
    out = bytearray(px)
    if op in ("gray", "invert", "brightness", "contrast",
              "saturation"):
        for i in range(0, len(px), 4):
            r, g, b = px[i], px[i + 1], px[i + 2]
            if op == "gray":
                v = int(0.299 * r + 0.587 * g + 0.114 * b)
                r = g = b = v
            elif op == "invert":
                r, g, b = 255 - r, 255 - g, 255 - b
            elif op == "brightness":
                d = int(_clamp(value, -255, 255))
                r, g, b = r + d, g + d, b + d
            elif op == "contrast":
                f = _clamp(value, 0, 4)
                r = int((r - 128) * f + 128)
                g = int((g - 128) * f + 128)
                b = int((b - 128) * f + 128)
            else:
                f = _clamp(value, 0, 4)
                gray = 0.299 * r + 0.587 * g + 0.114 * b
                r = int(gray + (r - gray) * f)
                g = int(gray + (g - gray) * f)
                b = int(gray + (b - gray) * f)
            out[i] = int(_clamp(r, 0, 255))
            out[i + 1] = int(_clamp(g, 0, 255))
            out[i + 2] = int(_clamp(b, 0, 255))
        return out
    # ضبابية صندوقية / حدة بنواة 3x3 (حواف بتتلجم)
    radius = int(_clamp(value, 1, 8)) if op == "blur" else 1
    for yy in range(h):
        for xx in range(w):
            if op == "blur":
                sr = sg = sb = n = 0
                for dy in range(-radius, radius + 1):
                    for dx in range(-radius, radius + 1):
                        sx = int(_clamp(xx + dx, 0, w - 1))
                        sy = int(_clamp(yy + dy, 0, h - 1))
                        j = (sy * w + sx) * 4
                        sr += px[j]; sg += px[j + 1]; sb += px[j + 2]
                        n += 1
                i = (yy * w + xx) * 4
                out[i], out[i + 1], out[i + 2] = sr // n, sg // n, sb // n
            else:
                i = (yy * w + xx) * 4
                for c in range(3):
                    center = px[i + c] * 5
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        sx = int(_clamp(xx + dx, 0, w - 1))
                        sy = int(_clamp(yy + dy, 0, h - 1))
                        center -= px[(sy * w + sx) * 4 + c]
                    out[i + c] = int(_clamp(center, 0, 255))
    return out


def _dominant(w, h, px):
    buckets = {}
    step = max(1, (w * h) // 20000)
    total = [0, 0, 0, 0]
    for p in range(0, w * h, step):
        i = p * 4
        r, g, b = px[i], px[i + 1], px[i + 2]
        total[0] += r; total[1] += g; total[2] += b; total[3] += 1
        key = (r >> 5, g >> 5, b >> 5)
        agg = buckets.setdefault(key, [0, 0, 0, 0])
        agg[0] += r; agg[1] += g; agg[2] += b; agg[3] += 1
    best = max(buckets.values(), key=lambda a: a[3])
    dom = "#%02X%02X%02X" % (best[0] // best[3], best[1] // best[3],
                             best[2] // best[3])
    n = max(1, total[3])
    avg = "#%02X%02X%02X" % (total[0] // n, total[1] // n,
                             total[2] // n)
    return dom, avg


# ---------------------------------------------------------------- مفسر
def make_wave21_builtins(out, game_current, call_value=None):
    """game_current: قائمة لوحات عند_رسم الجارية من builtins."""
    def arity(a, lo, hi, name, line):
        if not lo <= len(a) <= hi:
            want = str(lo) if lo == hi else f"{lo}..{hi}"
            _err(f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(a)}",
                 line)

    def draw_guard(name, line):
        if not game_current:
            _err(f"«{name}» بتشتغل جوه عند_رسم بس: "
                 f"عند_رسم(لوحة، دالة(فرق) {{ {name}(...) }})", line)
        return game_current[-1]

    def record(name, lo, hi, validate=None):
        def f(a, line):
            arity(a, lo, hi, name, line)
            if validate:
                validate(a, line)
            board = draw_guard(name, line)
            board.setdefault("__draws", []).append((name, list(a)))
            return True
        return f

    def unavailable(action, what):
        return {"ناجح": False, "ok": False, "سبب": "مفسر",
                "reason": "interpreter", "إجراء": action,
                "خطأ": f"{what} بيشتغل في الـAPK على ملف محلي — "
                       "المفسر معندوش مفكك وسائط"}

    def b_scene(a, line):
        arity(a, 0, 2, "مشهد_لعبة", line)
        return make_scene(a[0] if a else 360,
                          a[1] if len(a) > 1 else 480, line)

    def b_entity(a, line):
        arity(a, 1, 6, "كيان_لعبة", line)
        vals = list(a) + [None] * (6 - len(a))
        return make_entity(vals[0], vals[1] or 0, vals[2] or 0,
                           vals[3] or 40, vals[4] or 40, vals[5],
                           line)

    def b_add(a, line):
        scene = _scene(a[0], "اضف_كيان", line)
        ent = _entity(a[1], "اضف_كيان", line)
        if any(e["اسم"] == ent["اسم"] for e in scene["كيانات"]):
            _err(f"فيه كيان اسمه «{ent['اسم']}» في المشهد أصلاً",
                 line)
        scene["كيانات"].append(ent)
        return ent

    def b_remove(a, line):
        scene = _scene(a[0], "احذف_كيان", line)
        before = len(scene["كيانات"])
        scene["كيانات"] = [e for e in scene["كيانات"]
                           if e["اسم"] != str(a[1])]
        return len(scene["كيانات"]) < before

    def b_find(a, line):
        scene = _scene(a[0], "ابحث_كيان", line)
        for e in scene["كيانات"]:
            if e["اسم"] == str(a[1]):
                return e
        return None

    def b_step_scene(a, line):
        arity(a, 2, 3, "خطوة_مشهد", line)
        return step_scene(a[0], a[1], a[2] if len(a) > 2 else 1,
                          line)

    def b_draw_scene(a, line):
        _scene(a[0], "رسم_مشهد", line)
        board = draw_guard("رسم_مشهد", line)
        board.setdefault("__draws", []).append(
            ("رسم_مشهد", [len(a[0]["كيانات"])]))
        return True

    def b_burst(a, line):
        arity(a, 2, 6, "جسيمات_انفجار", line)
        vals = list(a) + [None] * (6 - len(a))
        return burst_particles(
            vals[0], vals[1], vals[2] if vals[2] is not None else 24,
            vals[3] if vals[3] is not None else "ذهبي",
            vals[4] if vals[4] is not None else 220,
            vals[5] if vals[5] is not None else 0.8, line)

    def b_tilemap(a, line):
        arity(a, 2, 3, "خريطة_بلاطات", line)
        return make_tilemap(a[0], a[1],
                            a[2] if len(a) > 2 else None, line)

    def b_multi(a, line):
        board = a[0]
        if not isinstance(board, dict) or not board.get("__game"):
            _err("«عند_لمس_متعدد» محتاجة لوحة من لوحة_لعبة", line)
        board["__multi_touch_fn"] = a[1]
        return True

    def b_sim_multi(a, line):
        arity(a, 2, 3, "محاكاة_لمس_متعدد", line)
        board = a[0]
        if not isinstance(board, dict) or not board.get("__game"):
            _err("«محاكاة_لمس_متعدد» محتاجة لوحة من لوحة_لعبة", line)
        fn = board.get("__multi_touch_fn")
        if fn is None:
            return False
        if not isinstance(a[1], list):
            _err("نقاط اللمس قائمة قواميس {س، ص}", line)
        kind = str(a[2]) if len(a) > 2 else "نزول"
        params = getattr(fn, "params", None)
        args = [a[1], kind]
        if params is not None and len(args) > len(params):
            args = args[:len(params)]
        if call_value is not None:
            call_value(fn, args, line)
        return True

    def b_tone(a, line):
        arity(a, 1, 5, "نغمة_موجة", line)
        freq = _clamp(_num(a[0], "نغمة_موجة", line), 20, 8000)
        ms = _clamp(_num(a[1], "نغمة_موجة", line), 10, 4000) \
            if len(a) > 1 else 200
        wave = wave_name(a[2], line) if len(a) > 2 else "sine"
        vol = _clamp(_num(a[3], "نغمة_موجة", line), 0, 1) \
            if len(a) > 3 else 0.7
        pan = _clamp(_num(a[4], "نغمة_موجة", line), -1, 1) \
            if len(a) > 4 else 0
        print(f"[نغمة {wave}: {_clean(freq)}Hz لمدة {_clean(ms)}ms "
              f"حجم {vol} توازن {pan}]", file=out)
        return {"تردد": _clean(freq), "مدة": _clean(ms),
                "موجة": wave, "حجم": vol, "توازن": pan}

    def b_melody(a, line):
        arity(a, 1, 3, "لحن_لعبة", line)
        notes = validate_melody(a[0], line)
        wave = wave_name(a[1], line) if len(a) > 1 else "sine"
        total = sum(ms for _f, ms in notes)
        print(f"[لحن {wave}: {len(notes)} نغمة، "
              f"{_clean(total)}ms]", file=out)
        return {"نغمات": len(notes), "مدة_كلية": _clean(total),
                "موجة": wave}

    def b_explosion(a, line):
        arity(a, 0, 2, "صوت_انفجار", line)
        ms = _clamp(_num(a[0], "صوت_انفجار", line), 50, 4000) \
            if a else 600
        print(f"[صوت انفجار: ضوضاء {_clean(ms)}ms]", file=out)
        return {"مدة": _clean(ms), "موجة": "noise"}

    def b_filter(a, line):
        arity(a, 3, 4, "مرشح_صورة", line)
        op = filter_op(a[2], line)
        value = _num(a[3], "مرشح_صورة", line) if len(a) > 3 else (
            1 if op in ("contrast", "saturation", "blur") else 0)
        from .stdlib_wave7 import _load_pixels, _save_pixels
        w, h, px, _fmt = _load_pixels(str(a[0]), "مرشح_صورة", line)
        _save_pixels(str(a[1]), w, h,
                     _filter_pixels(w, h, px, op, value),
                     "مرشح_صورة", line)
        return {"ناجح": True, "ok": True, "مسار": str(a[1]),
                "عرض": w, "ارتفاع": h, "مرشح": op}

    def b_flip(a, line):
        arity(a, 3, 3, "اقلب_صورة", line)
        direction = str(a[2]).strip()
        if direction not in ("افقي", "أفقي", "horizontal",
                             "راسي", "رأسي", "vertical"):
            _err("اتجاه القلب افقي أو راسي", line)
        from .stdlib_wave7 import _load_pixels, _save_pixels
        w, h, px, _fmt = _load_pixels(str(a[0]), "اقلب_صورة", line)
        out_px = bytearray(len(px))
        horiz = direction in ("افقي", "أفقي", "horizontal")
        for yy in range(h):
            for xx in range(w):
                sx = w - 1 - xx if horiz else xx
                sy = yy if horiz else h - 1 - yy
                out_px[(yy * w + xx) * 4:(yy * w + xx) * 4 + 4] = \
                    px[(sy * w + sx) * 4:(sy * w + sx) * 4 + 4]
        _save_pixels(str(a[1]), w, h, out_px, "اقلب_صورة", line)
        return {"ناجح": True, "ok": True, "مسار": str(a[1]),
                "عرض": w, "ارتفاع": h}

    def b_color(which):
        def f(a, line):
            from .stdlib_wave7 import _load_pixels
            w, h, px, _fmt = _load_pixels(str(a[0]), which, line)
            dom, avg = _dominant(w, h, px)
            return dom if which == "لون_مهيمن_صورة" else avg
        return f

    def b_gl_view(a, line):
        arity(a, 0, 2, "عرض_ثلاثي_حقيقي", line)
        return {"__gl": True,
                "ارتفاع": _clean(max(120, _num(a[0], "عرض_ثلاثي_حقيقي",
                                               line))) if a else 280,
                "لون": str(a[1]) if len(a) > 1 else "#256B57",
                "دوران_س": -20, "دوران_ص": 30, "سرعة": 40}

    def _gl(v, name, line):
        if not isinstance(v, dict) or not v.get("__gl"):
            _err(f"«{name}» محتاجة عرض من عرض_ثلاثي_حقيقي(ارتفاع)",
                 line)
        return v

    builtins = {
        "مشهد_لعبة": b_scene, "game_scene": b_scene,
        "كيان_لعبة": b_entity, "game_entity": b_entity,
        "اضف_كيان": b_add, "add_entity": b_add,
        "احذف_كيان": b_remove, "remove_entity": b_remove,
        "ابحث_كيان": b_find, "find_entity": b_find,
        "كيانات_مشهد": lambda a, line: list(
            _scene(a[0], "كيانات_مشهد", line)["كيانات"]),
        "scene_entities": lambda a, line: list(
            _scene(a[0], "scene_entities", line)["كيانات"]),
        "خطوة_مشهد": b_step_scene, "step_scene": b_step_scene,
        "رسم_مشهد": b_draw_scene, "draw_scene": b_draw_scene,
        "جسيمات_انفجار": b_burst, "burst_particles": b_burst,
        "خطوة_جسيمات": lambda a, line: step_particles(
            a[0], a[1], a[2] if len(a) > 2 else 520, line),
        "step_particles": lambda a, line: step_particles(
            a[0], a[1], a[2] if len(a) > 2 else 520, line),
        "رسم_جسيمات": record("رسم_جسيمات", 1, 1),
        "draw_particles": record("رسم_جسيمات", 1, 1),
        "عين_كاميرا": record("عين_كاميرا", 2, 3),
        "set_camera": record("عين_كاميرا", 2, 3),
        "اعد_كاميرا": record("اعد_كاميرا", 0, 0),
        "reset_camera": record("اعد_كاميرا", 0, 0),
        "اهتزاز_كاميرا": lambda a, line: camera_shake(
            a[0], a[1], line),
        "camera_shake": lambda a, line: camera_shake(a[0], a[1], line),
        "خريطة_بلاطات": b_tilemap, "tilemap": b_tilemap,
        "رسم_بلاطات": record("رسم_بلاطات", 3, 3,
                             lambda a, l: _tilemap(a[0], "رسم_بلاطات", l)),
        "draw_tilemap": record("رسم_بلاطات", 3, 3),
        "بلاطة_عند": lambda a, line: tile_at(a[0], a[1], a[2], line),
        "tile_at": lambda a, line: tile_at(a[0], a[1], a[2], line),
        "هل_بلاطة_صلبة": lambda a, line: tile_solid(
            a[0], a[1], a[2], line),
        "tile_solid": lambda a, line: tile_solid(a[0], a[1], a[2],
                                                 line),
        "اطار_حركة": lambda a, line: anim_frame(
            a[0], a[1], a[2], a[3] if len(a) > 3 else True, line),
        "anim_frame": lambda a, line: anim_frame(
            a[0], a[1], a[2], a[3] if len(a) > 3 else True, line),
        "رسم_سبرايت_مقطوع": record("رسم_سبرايت_مقطوع", 8, 9),
        "draw_sprite_frame": record("رسم_سبرايت_مقطوع", 8, 9),
        "رسم_صورة_مدورة": record("رسم_صورة_مدورة", 6, 7),
        "draw_image_rotated": record("رسم_صورة_مدورة", 6, 7),
        "رسم_مستطيل_مدور": record("رسم_مستطيل_مدور", 6, 7),
        "draw_rect_rotated": record("رسم_مستطيل_مدور", 6, 7),
        "رسم_قوس": record("رسم_قوس", 5, 7),
        "draw_arc": record("رسم_قوس", 5, 7),
        "رسم_مضلع": record("رسم_مضلع", 2, 3),
        "draw_polygon": record("رسم_مضلع", 2, 3),
        "رسم_تدرج": record("رسم_تدرج", 6, 7),
        "draw_gradient": record("رسم_تدرج", 6, 7),
        "شفافية_رسم": record("شفافية_رسم", 1, 1),
        "set_draw_alpha": record("شفافية_رسم", 1, 1),
        "عرض_نص_لعبة": lambda a, line: _clean(
            len(str(a[0])) * (_num(a[1], "عرض_نص_لعبة", line)
                              if len(a) > 1 else 18) * 0.6),
        "measure_game_text": lambda a, line: _clean(
            len(str(a[0])) * (_num(a[1], "measure_game_text", line)
                              if len(a) > 1 else 18) * 0.6),
        "عند_لمس_متعدد": b_multi, "on_multi_touch": b_multi,
        "محاكاة_لمس_متعدد": b_sim_multi,
        "simulate_multi_touch": b_sim_multi,
        "تصادم_دائرة_مستطيل": lambda a, line: circle_rect_collide(
            *a, line=line),
        "circle_rect_collide": lambda a, line: circle_rect_collide(
            *a, line=line),
        "انعكاس_سرعة": lambda a, line: reflect_velocity(
            *a, line=line),
        "reflect_velocity": lambda a, line: reflect_velocity(
            *a, line=line),
        "نابض_فيزياء": lambda a, line: spring_bodies(*a, line=line),
        "spring_bodies": lambda a, line: spring_bodies(*a, line=line),
        "شعاع_فيزياء": lambda a, line: raycast(*a, line=line),
        "raycast_physics": lambda a, line: raycast(*a, line=line),
        "خطوة_فيزياء_دقيقة": lambda a, line: step_physics_fine(
            *a, line=line),
        "step_physics_fine": lambda a, line: step_physics_fine(
            *a, line=line),
        "حرك_نحو": lambda a, line: move_towards(*a, line=line),
        "move_towards": lambda a, line: move_towards(*a, line=line),
        "منحنى_حركة": lambda a, line: easing(a[0], a[1], line),
        "easing_curve": lambda a, line: easing(a[0], a[1], line),
        "زاوية_نحو": lambda a, line: angle_towards(*a, line=line),
        "angle_towards": lambda a, line: angle_towards(*a, line=line),
        "دوران_نحو": lambda a, line: rotate_towards(*a, line=line),
        "rotate_towards": lambda a, line: rotate_towards(
            *a, line=line),
        "نغمة_موجة": b_tone, "wave_tone": b_tone,
        "لحن_لعبة": b_melody, "game_melody": b_melody,
        "صوت_انفجار": b_explosion, "explosion_sound": b_explosion,
        "عينة_موجة": lambda a, line: wave_sample(a[0], a[1], line),
        "wave_sample": lambda a, line: wave_sample(a[0], a[1], line),
        "مرشح_صورة": b_filter, "filter_image": b_filter,
        "اقلب_صورة": b_flip, "flip_image": b_flip,
        "لون_مهيمن_صورة": b_color("لون_مهيمن_صورة"),
        "dominant_color": b_color("لون_مهيمن_صورة"),
        "متوسط_لون_صورة": b_color("متوسط_لون_صورة"),
        "average_color": b_color("متوسط_لون_صورة"),
        "معلومات_فيديو": lambda a, line: unavailable(
            "معلومات_فيديو", "معلومات الفيديو"),
        "video_info": lambda a, line: unavailable(
            "video_info", "معلومات الفيديو"),
        "صورة_من_فيديو": lambda a, line: unavailable(
            "صورة_من_فيديو", "استخراج إطار فيديو"),
        "video_frame": lambda a, line: unavailable(
            "video_frame", "استخراج إطار فيديو"),
        "معلومات_صوت": lambda a, line: unavailable(
            "معلومات_صوت", "معلومات الصوت"),
        "audio_info": lambda a, line: unavailable(
            "audio_info", "معلومات الصوت"),
        "عرض_ثلاثي_حقيقي": b_gl_view, "gl_view": b_gl_view,
        "opengl_view": b_gl_view,
        "دوران_ثلاثي_حقيقي": lambda a, line: (
            _gl(a[0], "دوران_ثلاثي_حقيقي", line).__setitem__(
                "دوران_س", _clean(_num(a[1], "دوران_ثلاثي_حقيقي",
                                       line))),
            _gl(a[0], "دوران_ثلاثي_حقيقي", line).__setitem__(
                "دوران_ص", _clean(_num(a[2], "دوران_ثلاثي_حقيقي",
                                       line))), True)[-1],
        "gl_rotate": lambda a, line: (
            _gl(a[0], "gl_rotate", line).__setitem__(
                "دوران_س", _clean(_num(a[1], "gl_rotate", line))),
            _gl(a[0], "gl_rotate", line).__setitem__(
                "دوران_ص", _clean(_num(a[2], "gl_rotate", line))),
            True)[-1],
        "سرعة_ثلاثي_حقيقي": lambda a, line: (
            _gl(a[0], "سرعة_ثلاثي_حقيقي", line).__setitem__(
                "سرعة", _clean(_num(a[1], "سرعة_ثلاثي_حقيقي", line))),
            True)[-1],
        "gl_speed": lambda a, line: (
            _gl(a[0], "gl_speed", line).__setitem__(
                "سرعة", _clean(_num(a[1], "gl_speed", line))),
            True)[-1],
        "حالة_ثلاثي_حقيقي": lambda a, line: dict(
            _gl(a[0], "حالة_ثلاثي_حقيقي", line)),
        "gl_state": lambda a, line: dict(_gl(a[0], "gl_state", line)),
        "اسقاط_ثلاثي": lambda a, line: project_3d(*a, line=line),
        "project_3d": lambda a, line: project_3d(*a, line=line),
        "شبكة_ثلاثي": lambda a, line: make_mesh(a[0], a[1], line),
        "mesh_3d": lambda a, line: make_mesh(a[0], a[1], line),
        "رسم_شبكة_ثلاثي": record(
            "رسم_شبكة_ثلاثي", 4, 7,
            lambda a, l: (_err("«رسم_شبكة_ثلاثي» محتاجة شبكة من "
                               "شبكة_ثلاثي", l)
                          if not (isinstance(a[0], dict)
                                  and a[0].get("__mesh")) else None)),
        "draw_mesh_3d": record("رسم_شبكة_ثلاثي", 4, 7),
        "اضاءة_وجه": lambda a, line: face_lighting(a[0], a[1], line),
        "face_lighting": lambda a, line: face_lighting(a[0], a[1],
                                                       line),
    }
    return builtins


def _literal_str(node):
    return node[1] if isinstance(node, tuple) and node \
        and node[0] == "str" else None


def check_wave21(stmts, errors):
    """فحص دلالي حرفي: أسماء موجات/مرشحات/منحنيات غلط بدري."""
    checks = {"نغمة_موجة": (2, wave_name), "wave_tone": (2, wave_name),
              "عينة_موجة": (0, wave_name),
              "wave_sample": (0, wave_name),
              "لحن_لعبة": (1, wave_name),
              "game_melody": (1, wave_name),
              "مرشح_صورة": (2, filter_op),
              "filter_image": (2, filter_op),
              "منحنى_حركة": (0, easing_name_only),
              "easing_curve": (0, easing_name_only)}
    for stmt in walk_stmts(stmts):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] not in ("call", "safe_call") \
                        or node[1][0] != "var":
                    continue
                spec = checks.get(node[1][1])
                if spec is None:
                    continue
                idx, fn = spec
                if len(node[2]) > idx:
                    val = _literal_str(node[2][idx])
                    if val is not None:
                        try:
                            fn(val, node[3] if len(node) > 3 else None)
                        except SahlError as e:
                            errors.append(e)


def easing_name_only(name, line=None):
    if str(name).strip() not in EASING_NAMES:
        _err(f"منحنى حركة مش معروف «{name}» — "
             "خطي/دخول/خروج/دخول_خروج/ارتداد/مرن", line)
    return EASING_NAMES[str(name).strip()]
