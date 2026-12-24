# قوالب وأمثلة وتدقيق توثيق — موجة 24

## القوالب (58)

كل قالب بيولد شجرة مشروع كاملة (شاشات/مكونات/خدمات/نماذج/
سمة/أصول/اختبار دخان/توثيق/إعدادات)، مش ملف واحد:

```bash
python3 sahlc.py new myapp --template store
python3 sahlc.py all myapp -o app.apk
```

| القالب | التطبيق | بيحفظ إيه محلياً |
|---|---|---|
| `app` | تطبيق عام | — |
| `expenses` | مصروفاتي | إجمالي المصروفات |
| `todo` | مهامي | قائمة مهام في الذاكرة |
| `calculator` | حاسبة | — |
| `browser` | متصفحي | مفضلة/سجل المتصفح |
| `chat` | محادثة | ردود محلية تجريبية |
| `media` | وسائط ورسوم | — |
| `store` | متجري (جديد) | عدد السلة وإجماليها |
| `notes` | ملاحظاتي (جديد) | عدد الملاحظات وآخر عنوان |
| `weather` | طقسي (جديد) | مدن ورسم حرارة — أرقام عينة معلنة |
| `game` | لعبة النقاط (جديد) | أعلى نقاط |
| `study` | مذاكرتي (جديد) | جلسات المذاكرة |
| `fitness` | نشاطي (جديد) | خطوات يدوية ورسم أسبوع |
| `bank` | بنك | حساب وتحويلات |
| `maps` | خرائط | أماكن وبحث |
| `music` | موسيقى | قائمة تشغيل |
| `education` | تعليم | دروس وتقدم |
| `restaurant` | مطعم | قائمة وطلب |
| `travel` | سفر | رحلات وحجوزات |
| `tasks` | مهام | قوائم وأولويات |
| `health` | صحتي اليومية | أكواب ماء وآخر مؤشر كتلة |
| `recipes` | وصفاتي | عدد المفضلة وآخر وصفة |
| `inventory` | مخزني | أصناف مضافة وصرف كل صنف |
| `journal` | يومياتي | عدد التدوينات وآخر عنوان ومزاج |
| `clinic` | عيادتي | عدد الحجوزات وآخر تخصص (موجة 38) |
| `library` | مكتبتي | عدد الكتب وجلسات القراءة (موجة 38) |
| `car` | عربيتي | عدد التفويلات وبنود الصيانة (موجة 38) |
| `focus` | تركيزي | جلسات التركيز المنجزة وآخر مهمة (موجة 38) |
| `garden` | حديقتي | عدد النباتات ومرات الري (موجة 39) |
| `pets` | حيواني | عدد الحيوانات والوجبات المسجلة (موجة 39) |
| `photography` | تصويري | عدد اللقطات والمفضلة (موجة 39) |
| `home` | بيتي | مهام الصيانة والمنجز منها (موجة 39) |
| `astronomy` | سمائي | رصدات وليالي رصد وطور قمر تقريبي (موجة 40) |
| `kids` | صغاري | أنشطة وقصص ونجوم تشجيع (موجة 40) |
| `volunteering` | تطوعي | فرص وساعات ونقاط أثر (موجة 40) |
| `events` | مناسباتي | مناسبات ومهام تجهيز وميزانية ضيوف (موجة 40) |
| `sports` | رياضتي | مباريات ونقاط فريق ومهام متابعة (موجة 41) |
| `cinema` | سينمتي | أفلام وتذاكر ونقاط مشاهدة (موجة 41) |
| `delivery` | توصيلي | طلبات وتكلفة ونقاط طلبات (موجة 41) |
| `jobs` | وظيفتي | فرص ومقابلات ونقاط بحث (موجة 41) |
| `pharmacy` | صيدليتي | أدوية وجرعات والتزام ومخزون (موجة 42) |
| `housing` | سكني | شقق وأقساط ومقدم وادخار (موجة 42) |
| `farming` | زراعتي | محاصيل وري وإنتاج وربح (موجة 42) |
| `freelance` | شغلي الحر | مشاريع وأجر وعمولة وتسليم (موجة 42) |
| `charity` | تبرعاتي | حملات وهدف ونصيب أسرة (موجة H) |
| `bakery` | مخبزي | دقيق وصواني وهامش رغيف (موجة H) |
| `workshop` | ورشتي | إصلاح وقطع وعربون (موجة H) |
| `museum` | متحفي | تذاكر وجولات وسعة قاعة (موجة H) |
| `wedding` | فرحي | ضيوف وطاولات وميزانية (موجة H) |
| `laundry` | مغسلتي | كيلو وأكياس ودورات غسالة (موجة H) |
| `tailoring` | خياطتي | قماش وأزرار وبكرات خيط (موجة L) |
| `florist` | وردي | سيقان وشرائط ومزهريات (موجة L) |
| `beekeeping` | منحلي | براويز وعسل وسكر تغذية (موجة L) |
| `camping` | تخييمي | ماء وليالي خيام وغاز (موجة L) |
| `printing` | مطبعتي | صفحات وحبر ورزم ورق (موجة L) |
| `optics` | نظارتي | عدسات وإطارات وعلب (موجة L) |
| `stationery` | قرطاسيتي | كشاكيل وأقلام وكراتين (موجة L) |
| `veterinary` | بيطريتي | تطعيم وأكل وأقفاص نقل (موجة L) |

حدود صريحة: القوالب بداية شغالة، مش منتجات كاملة. متجر
`store` منتجاته محلية تجريبية من غير دفع ولا API، وطقس
`weather` أرقامه عينة عرض لحد ما تربط خدمة حقيقية، ونشاط
`fitness` عدّاد يدوي مش تتبع صحي ولا قراءة حساسات، ومحادثة
`chat` ردودها محلية لحد ما تربط مزود ذكاء بمفتاحك.

من موجة L القوالب الـ58 كلها شجرة كاملة على القرص
(`browser` و`media` و`game` و`study` كانوا variant-only
واتحولوا، و`app` و`expenses` و`todo` و`calculator` الخفيفة
اتعمقت للهيكل القياسي) — `docs/wave40-templates.md`.
القوالب متجربة في `tests/test_wave24_templates_docs.py`
و`tests/test_wave40_templates.py`:
إنشاء + `doctor` نضيف + فحص دلالي + تشغيل اختبار الدخان
بالمفسر. برهان بناء: `examples/wave24-showcase` (من قالب
`store`) اتبنى `dist/SahlWave24.apk` ‏449KB، صلاحية اهتزاز
بس، minSdk 26 وtarget 34 — برهان بناء وتدقيق APK، مش هاتف.

## برامج الأمثلة (41)

- `examples/programs/` — 15 للمبتدئين.
- `examples/programs2/` — 10 متقدمين (سودوكو/شطرنج/ماركداون...).
- `examples/programs3/` — 4 نواة وبيانات وشبكة.
- `examples/programs4/` — 12 جداد في موجة 24: قسط، مؤشر كتلة،
  شيفرة قيصر، أرقام رومانية، بحث ثنائي، مكدس وطابور، بحث
  بالعرض، إحصاء CSV، قوة كلمة سر، تكرار كلمات، عملات، مصفوفات.

برامج `programs4` نواتجها ثابتة ومتأكد منها حرفياً في اختبار
موجة 24، فأي تغيير في اللغة يكسر ناتج مثال هيبان فوراً.

## تدقيق دقة التوثيق

```bash
python3 tools/docs_audit.py          # كامل: بيشغل كتل كود دليل التعلم
python3 tools/docs_audit.py --quick  # روابط/مسارات/أوامر/قوالب بس
```

بيفحص ضد الكود نفسه: روابط ماركداون، مسارات الملفات المذكورة،
أوامر `sahlc.py` الموجودة فعلاً في CLI، توثيق كل قالب، وتشغيل
كل كتلة ```sahl في `learn-in-30-minutes.md` بالمفسر.

تدقيق موجة 24 لقى وصلّح: 3 مسارات توثيق قديمة مش موجودة،
عدّادات برامج منتهية (25 بدل 41) في README والتغطية وAGENTS،
ودليل لغة بيقول «لسه مفيش وراثة ولا Native» وهم موجودين،
وأمثلة كود توضيحية في دليل اللغة مكانتش بتشتغل كما هي —
بقت أمثلة كاملة شغالة أو متعلمة كتوضيح مسارات.


## كتالوج القوالب الكامل (4.0.0)

كل القوالب المسجلة في المولد وعلى القرص، كل قالب شجرة
كاملة ودفتر محلي بحسابات وتخطيط، مش خدمة حجز أو دفع أو
تنفيذ فعلي. الاستخدام: `python3 sahlc.py new <name> --template <slug>`.

`app` `expenses` `todo` `calculator` `browser` `chat` `media` `store` `notes` `weather` `game`
`study` `fitness` `bank` `maps` `music` `education` `restaurant` `travel` `tasks` `health` `recipes`
`inventory` `journal` `clinic` `library` `car` `focus` `garden` `pets` `photography` `home`
`astronomy` `kids` `volunteering` `events` `sports` `cinema` `delivery` `jobs` `pharmacy` `housing`
`farming` `freelance` `charity` `bakery` `workshop` `museum` `wedding` `laundry` `tailoring`
`florist` `beekeeping` `camping` `printing` `optics` `stationery` `veterinary` `plumbing`
`carpentry` `electrician` `painting` `moving` `cooling` `appliances` `solar` `barber` `fishing`
`perfumery` `jewelry` `ceramics` `calligraphy` `locksmith` `archery` `blacksmith` `embroidery`
`weaving` `glassblowing` `bookbinding` `leatherwork` `soapmaking` `candles` `mosaic` `basketry`
`papermaking` `dyeing` `clockrepair` `shoemaking` `woodturning` `stainedglass` `copperwork`
`silversmith` `upholstery` `quilting` `macrame` `resinart` `cheesemaking` `olivepress` `roastery`
`lutherie` `henna` `pigeonry` `aquarium` `kitemaking` `khayamiya` `palmcraft` `tannery`
`spiceblending` `kunafa` `bikerepair` `gasdelivery` `falconry` `lanterns` `papyrus` `alabaster`
`pearlinlay` `sailmaking` `boatbuilding` `naymaking` `fezmaking` `sugarcane` `fulcart` `pickles`
`prayerbeads` `kahk` `incense` `reedmats` `manuscripts` `promptlab` `ragsearch` `visiontag`
`speechscribe` `agentflow` `modelbench` `datasetcurator` `finetuneplan` `embeddingsmap`
`tokenbudget` `guardrails` `evalsuite` `ttsstudio` `imageplan` `codeassistant` `summarizer`
`chessclub` `sudokuclub` `crossword` `boardgames` `cardgames` `puzzleroom` `triviaquiz` `rubikcube`
`geocache` `birdwatch` `coincollect` `stampcollect` `modeltrains` `orienteering` `scavengerhunt`
`magictricks` `coffeeshop` `juicebar` `butcher` `grocer` `bookshop` `toyshop` `mobileacc`
`photocopy` `swimmingpool` `drivingschool` `elderlycare` `pestcontrol` `elevatorcare` `felucca`
`dateshop` `tilelaying` `carwash` `tireshop` `glassshop` `sweetshop` `icecream` `nutshop` `herbshop`
`giftshop` `beautysalon` `nursery` `martialarts` `footballacademy` `catering` `homecleaning`
`waterfilter` `marble` `padel` `bowling` `climbing` `gokart` `arcade` `yogastudio` `theatertroupe`
`podcast` `photostudio` `signshop` `frameshop` `aluminum` `welding` `ironing` `phonerepair`
`skating` `lighthousecare` `greenhouse` `hydroponics` `windfarm` `desalination` `ferry` `tramway`
`planetarium` `saltworks` `grainmill` `cottongin` `backgammon` `ballooning` `divingcenter`
`rowingclub` `makerspace` `railwaystation` `postoffice` `recycling` `composting` `seedbank`
`fishfarm` `poultry` `coldstore` `shipyard` `brickkiln` `roadworks` `parkcare` `zoocare`
`horsestable` `boxinggym` `laboratory` `nilometer` `sluicegate` `canalcare` `fountain`
`caravanserai` `bathhouse` `limekiln` `charcoal` `ropewalk` `saddlery` `granary` `threshingfloor`
`quarry` `observatory` `sundial` `puppetry` `waterwheel` `shaduf` `qanater` `cistern` `mashrabiya`
`astrolabe` `clepsydra` `brasswork` `tinwork` `inkmaking` `kohlmaking` `rosewater` `hibiscus`
`flaxfield` `sesamepress` `baladibread` `kilim` `feltmaking` `bamboocraft` `marquetry` `gilding`
`faience` `terracotta` `stucco` `mudbrick` `thatchroof` `bonsai` `herbarium` `butterflyhouse`
`wormfarm` `seaweedfarm` `oysterfarm` `windmill` `silkworm` `lacquerwork` `papermache`
`blockprinting` `reedboat` `rainbarrel` `solardryer` `blooddonation` `foodbank` `toollibrary`
`repaircafe` `mobilelibrary` `communitykitchen` `beachcleanup` `cyclingclub` `olivegrove`
`figorchard` `mushroomfarm` `quailfarm` `golflessons` `tabletennis` `volleyballclub`
`basketballclub` `pianolessons` `radioamateur` `rocketclub` `hikingclub` `surfingclub` `skatepark`
`savingscircle` `neighborhoodhelp` `pomegranateorchard` `citrusgrove` `mangoorchard` `teahouse`
`soupkitchen` `saladbar` `smoothiebar` `jamkitchen` `honeyshop` `rooftopgarden` `communitygarden`
`codingclub` `mathclub` `languagecafe` `debateclub` `filmclub` `guavaorchard` `datepalmgrove`
`bananagrove` `grapevineyard` `strawberryfield` `watermelonpatch` `cucumberpatch` `tomatogarden`
`potatofield` `onionfield` `garlicfield` `pepperpatch` `eggplantpatch` `okrapatch` `cornfield`
`wheatfield` `lentilfield` `chickpeafield` `favabeanfield` `ricepaddy` `barleyfield` `sorghumfield`
`milletfield` `peanutfield` `sunflowerfield` `cloverfield` `alfalfafield` `lupinfield`
`fenugreekfield` `carawayfield` `anisefield` `cuminfield` `molokhiafield` `spinachfield`
`lettucefield` `cabbagefield` `cauliflowerfield` `radishfield` `beetfield` `turnipfield`
`corianderfield` `parsleyfield` `dillfield` `mintfield` `basilfield` `thymefield` `rosemaryfield`
`sagefield` `appleorchard` `pearorchard` `peachorchard` `apricotorchard` `plumorchard`
`cherryorchard` `almondgrove` `walnutgrove` `pistachiogrove` `hazelnutgrove` `mulberrygrove`
`loquatorchard` `quinceorchard` `persimmongrove` `kiwiorchard` `avocadoorchard` `papayaorchard`
`pineapplefield` `coconutgrove` `passionfruitvine` `dragonfruitpatch` `lycheegrove` `rambutangrove`
`mangosteengrove` `duriangrove` `jackfruitorchard` `breadfruitorchard` `tamarindgrove`
`carambolagrove` `sapodillagrove` `custardappleorchard` `soursopgrove` `blueberrypatch`
`raspberrypatch` `blackberrypatch` `cranberrybog` `gooseberrypatch` `currantpatch` `elderberrygrove`
`boysenberrypatch` `huckleberrypatch` `cloudberrybog` `salmonberrypatch` `marionberrypatch`
`loganberrypatch` `lingonberrypatch` `bilberrypatch` `dewberrypatch` `mangrove` `oasis` `wadi`
`seagrass` `kelpfarm` `coralreef` `reedbed` `saltmarsh` `peatbog` `marshland` `lagoon` `estuary`
`fjord` `glacier` `canyon` `waterfall` `tundra` `savanna` `steppe` `prairie` `badlands` `mesa`
`dune` `delta` `floodplain` `cenote` `geyser` `volcano` `atoll` `plateau` `gorge` `headland`
`peninsula` `isthmus` `strait` `cove` `inlet` `archipelago` `shoal` `sandbar` `tombolo` `bluff`
`escarpment` `ravine` `caldera` `sinkhole` `cavern` `meander` `aurora` `rainbow` `comet` `meteor`
`eclipse` `solstice` `equinox` `monsoon` `cyclone` `tornado` `lightning` `thunder` `hailstorm`
`snowfield` `mirage` `zephyr` `quartz` `amethyst` `topaz` `garnet` `opal` `jasper` `agate` `onyx`
`turquoise` `lapis` `malachite` `hematite` `fluorite` `calcite` `obsidian` `basalt` `granite`
`sandstone` `limestone` `slate` `pumice` `gypsum` `dolomite` `magnetite` `pyrite` `azurite`
`citrine` `peridot` `sapphire` `ruby` `emerald` `diamond` `oud` `qanun` `rebab` `mizmar` `tabla`
`darbuka` `riq` `bendir` `arghul` `kawala` `buzuq` `saz` `tanbur` `daf` `simsimiyya` `sagat`
