"""Fixed legal text and option lists for the electronic labour contract forms (HR 2 TZ)."""

REGIONS = [
    'Toshkent shahri',
    'Toshkent viloyati',
    'Andijon viloyati',
    'Buxoro viloyati',
    'Farg‘ona viloyati',
    'Jizzax viloyati',
    'Xorazm viloyati',
    'Namangan viloyati',
    'Navoiy viloyati',
    'Qashqadaryo viloyati',
    'Qoraqalpog‘iston Respublikasi',
    'Samarqand viloyati',
    'Sirdaryo viloyati',
    'Surxondaryo viloyati',
]

EMPLOYER_POSITIONS = [
    'раҳбари',
    'директори',
    'директор ўринбосари',
    'филиал раҳбари',
    'бошқарма раҳбари',
]

BASIS_MAIN = 'асосий иш ўрни бўйича'
BASIS_EXTERNAL = 'ташқи ўриндошлик асосида'
BASIS_OTHER = [
    'илмий фаолият бўйича/асосида',
    'ўқитувчилик фаолияти бўйича/асосида',
    'кабинет мудирлиги бўйича/асосида',
    'лаборатория мудирлиги бўйича/асосида',
    'тўгаракка раҳбарлик бўйича/асосида',
    'соатбай педагогик иш бўйича/асосида',
    'илмий ходимлар томонидан катта илмий ходимларга — изланувчиларга раҳбарлик қилиш сайлаб қўйиладиган лавозимларида раҳбар бўйича/асосида',
    'кузатувчи кенгаш раиси (аъзоси) бўйича/асосида',
    'директорлар (бошқарувчилар) кенгаши раиси (аъзоси) бўйича/асосида',
    'жамоатчилик асосида ишлаш бўйича/асосида',
]
BASIS_ALL = [BASIS_MAIN, BASIS_EXTERNAL] + BASIS_OTHER

HOURS_MODES = [
    ('normal', 'иш вақтининг нормал давомийлиги'),
    ('short', 'иш вақтининг қисқартирилган давомийлиги'),
    ('part', 'тўлиқсиз иш вақти'),
]
SHIFT_TYPES = [('daily', 'Ҳар кунлик иш'), ('shift', 'Сменали иш')]

WEEKDAYS = ['Душанба', 'Сешанба', 'Чоршанба', 'Пайшанба', 'Жума', 'Шанба', 'Якшанба']

PAY_METHODS = [
    ('fixed', 'Аниқ суммада'),
    ('percent', 'Тушумдан олинган фоизлардаги миқдори'),
    ('tariff', 'Ягона тариф сеткаси бўйича'),
    ('piece', 'Ишбай (чиқарилган маҳсулот ёки хизматлар учун)'),
]
PAY_UNITS_SEASONAL = [('time', 'вақтбай'), ('piece', 'ишбай'), ('daily', 'кунлик')]
PAY_UNITS_MICRO = [
    ('time', 'вақтбай (ойлик иш ҳақи)'),
    ('piece', 'ишбай (чиқарилган маҳсулот ёки хизматлар учун)'),
    ('daily', 'кунлик'),
]

ALLOWANCE_GROUPS = [
    (
        'Устамалар',
        [
            'Иш стажи учун устама — ташкилотда ёки соҳада узоқ йил ишлаган ходимларга берилади',
            'Малака учун устама — ходимнинг малака тоифасига қараб тўланади',
            'Ноқулай табиий-иқлим шароитларидаги иш учун устама — айрим ҳудудларда меҳнат шароитларининг хусусиятлари инобатга олинган ҳолда берилади',
            'Зарарли ёки оғир меҳнат шароитларидаги иш учун устама — оғир, зарарли ёки хавфли ишларда меҳнат қилганлар учун берилади',
            'Кўрсаткичларга эришганлиги учун устама (KPI)',
        ],
    ),
    (
        'Мукофотлар',
        [
            'Алоҳида муҳим топшириқни бажарганлиги учун мукофот',
            'Йил якунига кўра мукофот — йил давомидаги меҳнат фаолияти учун йил охирида берилади',
            'Чорак якунига кўра мукофот — чорак давомидаги меҳнат фаолияти учун чорак якуни билан берилади',
            'Байрам муносабати билан мукофот — давлат байрамлари, касб байрамлари муносабати билан берилади',
            'Ижодий ёки инновацион фаолият учун мукофот — янги таклиф, ихтиро ёки самарали иш усули жорий этган ходимларга берилади',
            'Меҳнатдаги юқори натижалар учун мукофот — орден, медаль, фахрий ёрлиқ ва бошқа ҳолатларда берилади',
        ],
    ),
]
ALLOWANCE_OTHER = 'Бошқа'
ALLOWANCE_ALL = [item for _, items in ALLOWANCE_GROUPS for item in items] + [ALLOWANCE_OTHER]

EMPLOYEE_RIGHTS = [
    'меҳнат шартномасида шартлашилган иш билан иш берувчи томонидан таъминланиш;',
    'ўз вақтида ҳамда тўлиқ ҳажмда иш ҳақи олиш;',
    'ҳар ҳафталик дам олиш кунлари, ишланмайдиган байрам кунлари, шунингдек йиллик меҳнат таътиллари бериш орқали таъминланадиган дам олиш;',
    'хавфсизлик ва гигиена талабларига жавоб берадиган меҳнат шароитларига эга бўлиш;',
    'ўз меҳнат ҳуқуқлари, эркинликлари ва қонуний манфаатларини қонун билан тақиқланмаган барча усуллар билан ҳимоя қилиш;',
]

EMPLOYEE_DUTIES = [
    'меҳнат тўғрисидаги қонунчиликка ва меҳнат ҳақидаги бошқа норматив-ҳуқуқий ҳужжатларга, меҳнат шартномалари шартларига риоя этиш;',
    'меҳнат шартномаси билан зиммасига юкланган меҳнат мажбуриятларини виждонан бажариш;',
    'ички меҳнат тартибига риоя этиш;',
    'меҳнат интизомига риоя этиш;',
    'белгиланган меҳнат нормаларини бажариш;',
    'меҳнатни муҳофаза қилиш талабларига, технология интизомига, меҳнат хавфсизлиги ва ишлаб чиқариш санитарияси қоидаларига риоя этиш;',
    'иш берувчининг мол-мулкига (шу жумладан учинчи шахсларнинг иш берувчида турган мол-мулкига, агар иш берувчи ушбу мол-мулкнинг бут сақланиши учун жавобгар бўлса) нисбатан эҳтиёткорона муносабатда бўлиш;',
    'иш берувчига етказилган моддий зарарнинг ўрнини Ўзбекистон Республикасининг Меҳнат кодексида белгиланган тартибда ва доирада қоплаш;',
    'инсонларнинг ҳаёти ва соғлигига, иш берувчининг мол-мулки (шу жумладан, учинчи шахсларнинг иш берувчида бўлган мол-мулкига, агар иш берувчи ушбу мол-мулкнинг бут сақланиши учун жавобгар бўлса) бут сақланишига таҳдид соладиган вазият юзага келганлиги тўғрисида иш берувчига ёки бевосита раҳбарга дарҳол хабар қилиш;',
    'бошқа ходимларнинг ўз меҳнат мажбуриятларини бажаришга тўсиқлик қилувчи ҳаракатларни содир этмаслик;',
    'меҳнат тўғрисидаги қонунчиликка, меҳнат тўғрисидаги бошқа норматив-ҳуқуқий ҳужжатларга ва меҳнат шартномасига мувофиқ бошқа мажбуриятлар;',
]

EMPLOYER_RIGHTS = [
    'ходимларни меҳнати учун рағбатлантириш;',
    'ходимлардан ўз меҳнат мажбуриятларини бажаришини ва иш берувчининг мол-мулкига эҳтиёткорона муносабатда бўлишини, ички меҳнат тартибига риоя этишини талаб қилиш;',
    'ходимларни белгиланган тартибда интизомий жавобгарликка тортиш;',
    'ички ҳужжатларни қабул қилиш;',
    'ўз манфаатларини ифодалаш ва ҳимоя қилиш мақсадида иш берувчилар бирлашмаларини ташкил этиш ҳамда уларга аъзо бўлиш;',
]

_ER_DUTIES_HEAD = [
    'меҳнат тўғрисидаги қонунчиликка ва меҳнат ҳақидаги бошқа норматив-ҳуқуқий ҳужжатларга, меҳнат шартномалари шартларига риоя этиш;',
    'ходимни меҳнат шартномасида шартлашилган иш билан таъминлаш;',
    'ходимни ишга қабул қилишда, меҳнат жараёнида ва ходим билан меҳнат шартномасини бекор қилишда, Ўзбекистон Республикаси Меҳнат кодексининг меҳнат ва машғулотлар соҳасида камситишни тақиқлаш тўғрисидаги талаблари бузилишига йўл қўймаслик;',
    'мажбурий меҳнат ва болалар меҳнатининг оғир шакллари қўлланилишига йўл қўймаслик;',
    'меҳнатни муҳофаза қилиш норматив талабларига мувофиқ бўлган меҳнат хавфсизлигини ва шарт-шароитларини таъминлаш;',
    'ходимларни ўз меҳнат мажбуриятларини бажариши учун зарур бўлган асбоб-ускуналар, асбоблар, техник ҳужжатлар ва бошқа воситалар билан таъминлаш;',
    'ходимларга бериш лозим бўлган иш ҳақини Ўзбекистон Республикасининг Меҳнат кодексига, жамоа шартномасига, ички меҳнат тартиби қоидаларига, бошқа ички ҳужжатларга, меҳнат шартномаларига мувофиқ белгиланган муддатларда тўлиқ ҳажмда тўлаш;',
]
_ER_COLLECTIVE = 'Ўзбекистон Республикасининг Меҳнат кодексида белгиланган тартибда жамоа музокараларини олиб бориш, шунингдек, жамоа шартномасини тузиш;'
_ER_OTHER = 'меҳнат тўғрисидаги қонунчиликка, меҳнат тўғрисидаги бошқа норматив-ҳуқуқий ҳужжатларга ва меҳнат шартномасига мувофиқ бошқа мажбуриятлар;'

EMPLOYER_DUTIES_FULL = _ER_DUTIES_HEAD + [_ER_COLLECTIVE, _ER_OTHER]
EMPLOYER_DUTIES_MICRO = _ER_DUTIES_HEAD + [_ER_OTHER]

NOTICE_TERMS = ['уч кун', 'бир ҳафта', 'бир ой', 'бошқа']

EXTRA_FIXED_E1 = [
    'Меҳнат шартномасининг меҳнат шароитлари ва унга ҳақ тўлаш хусусиятлари, ижтимоий ҳимоя, имтиёзлар, кафолатлар ва бошқалар билан боғлиқ бўлган шартлари тарафлар учун қонунчилик ҳужжатларида белгиланган тартибда амал қилади.',
    'Меҳнат шартномаси бир хил кучга эга бўлган камида икки нусхада ёзма шаклда тузилиб, уларнинг ҳар бири тарафлар томонидан имзоланади, меҳнат шартномасининг бир нусхаси ходимга берилади, бошқаси иш берувчида сақланади.',
]
EXTRA_FIXED_E3 = [
    'Шартнома бир хил кучга эга бўлган икки нусхада тузилиб, ҳар бири тарафлар томонидан имзоланади, бир нусхаси ходимда, бошқаси иш берувчида сақланади.',
]
EXTRA_E2_13 = EXTRA_FIXED_E1[0]
EXTRA_E2_FIXED_TAIL = [
    'Иш берувчи томонидан ходимга меҳнат вазифаларини бажариш учун керак бўладиган асбоб-ускуналар ва (ёки) ташкилий техника топшириш ва қабул қилиш далолатнома орқали берилади ҳамда меҳнат шартномаси бекор қилинганда ёки масофадан туриб ишлаш тартиби ўзгартирилганда шундай тартибда қайтарилади.',
    'Ходим тўлиқ моддий жавобгарлик тўғрисидаги шартнома асосида ўзига ишониб топширилган қимматликларнинг бут сақланишини таъминламаганлиги учун тўлиқ моддий жавобгар бўлади.',
    'Ходимнинг айби билан унга берилган асбоб-ускуналар ва техникалар туфайли иш берувчига етказилган зарар ходим томонидан қонунчилик ҳужжатларида белгиланган тартибда тўлиқ қопланади.',
    EXTRA_FIXED_E1[1],
]
EXTRA_E4_18 = EXTRA_FIXED_E1[1]

# Micro-firm extra terms (clauses 13-17): code, text, detail placeholder (None = checkbox only)
E4_BASIS = [
    ('13.1', 'кўрсаткичларига эриша олмаслик;', 'кўрсаткичларни аниқ кўрсатинг'),
    ('13.2', 'вазифаларини белгиланган муддат ичида бажара олмаслик;', 'вазифа ва муддатларни аниқ кўрсатинг'),
    ('13.3', 'корхона сиёсати ва қоидаларини бузиш;', 'корхона сиёсати ва қоидалари бўйича маълумот киритинг'),
    ('13.4', 'тижорат сири ёки корхонага оид маълумотларини рухсатсиз тарқатиш;', 'тақиқланган тарқатиш йўлларини аниқ кўрсатинг'),
    ('13.5', 'корхонанинг фойда ёки даромад ололмаганлиги;', 'фойда йўқотиш хавфи юзага келиши мумкин бўлган ҳолатлар ёки вақт даврлари ҳақида маълумот киритинг'),
    ('13.6', 'маълум фаолият билан шуғулланишга ҳуқуқ берувчи лицензия ёки рухсатномани муддати тугаганлиги;', 'лицензия ёки рухсатнома тури ва муддатини аниқ кўрсатинг'),
    ('13.7', 'бошқа лавозимга ўтказиш таклифини рад этганлиги;', None),
]
E4_DUTIES = [
    ('14.1', 'отсутствие на работе без уважительных причин (отсутствие на работе без уважительных причин в общей сложности не более ( __ ) часов непрерывно или с перерывами в течение рабочего дня);', 'соатлар сони'),
    ('14.2', 'ишга алкоголли ичимликлар, гиёҳвандлик ёки психотроп воситаларни истеъмол қилиб келиш, буни гувоҳларнинг кўрсатмалари ёки тиббий хулоса тасдиқлаган бўлса;', None),
    ('14.3', 'иш жойида корхонанинг мол-мулкини ўғирлаш, буни гувоҳлар тасдиқлаган бўлса;', None),
    ('14.4', 'ходим томонидан меҳнат мажбуриятлари бузилиб, Ўзбекистон Республикасида белгиланган базавий ҳақ тўлаш миқдорининг ( __ ) баравар ҳажмида моддий зарар етказилиши;', 'баравар миқдорини киритинг'),
    ('14.5', 'корхонадаги кийиниш қоидаларига риоя этмаслик;', None),
    ('14.6', 'мижозлар билан қўпол муамалада бўлиш;', None),
    ('14.7', 'бошқа ходимларни ва мижозларни камситиш, тазйиқ ва зўравонлик содир этиши;', None),
    ('14.8', 'қўшимча иш жойи ҳақида хабар бермаслик;', None),
]
E4_SEVERANCE = [
    ('16.1', 'ушбу меҳнат шартномада кўрсатилган асосларга кўра;'),
    ('16.2', 'ташкилот тугатилганлиги;'),
    ('16.3', 'ходимлари сонининг ёки штатининг ўзгарганлиги;'),
    ('16.4', 'ходимнинг малакаси етарли бўлмаганлиги сабабли эгаллаб турган лавозимига ёки бажараётган ишига мувофиқ эмаслиги;'),
    ('16.5', 'ходимнинг ҳарбий ёки муқобил хизматга чақирилганлиги;'),
    ('16.6', 'шу ишни илгари бажариб келган ходимнинг аввалги ишга тикланганлиги;'),
    ('16.7', 'ишга қабул қилишга доир белгиланган қоидаларнинг бузилганлиги;'),
    ('16.8', 'қонунчиликка мувофиқ меҳнатга оид муносабатларни давом эттиришга монелик қиладиган ҳолатлар юзага келганлиги;'),
    ('16.9', 'ходим янги меҳнат шартларида ишни давом эттиришни рад этганлиги;'),
    ('16.10', 'ходим тиббий хулосага мувофиқ соғлиғи ҳолатига кўра ўзига қарши кўрсатма бўлмаган бошқа ишга ўтишни рад этганлиги ёки иш берувчида тегишли иш бўлмаганлиги;'),
    ('16.11', 'ходим иш берувчи билан бирга бошқа жойдаги ишга кўчишни рад этганлиги;'),
    ('16.12', 'ходим ташкилотнинг мулкдори алмашганлиги, унинг қайта ташкил этилганлиги муносабати билан ишни давом эттиришни рад этганлиги;'),
]
E4_COMPENSATION = [
    ('17.1', 'фойдаланилмаган йиллик меҳнат таътили учун;'),
    ('17.2', 'иш берувчининг ташаббуси билан меҳнат шартномасини бекор қилиш тўғрисида ходимни огоҳлантириш муддати пулли компенсация билан алмаштирилиши муносабати билан;'),
]

DISMISSAL_REASONS = [
    'Меҳнат кодексининг 137-моддаси 4-қисми (ходим янги меҳнат шартларида ишни давом эттиришни рад этганлиги муносабати билан)',
    'Меҳнат кодексининг 146-моддаси 5-қисми (ходим иш берувчи билан бирга бошқа жойга кўчишни рад этганлиги сабабли)',
    'Меҳнат кодексининг 143-моддаси 2-қисми (ходим соғлиғи ҳолати бўйича қарши кўрсатма бўлмаган бошқа ишга ўтказилишни рад этганлиги ёхуд иш берувчида тегишли иш бўлмаганлиги муносабати билан)',
    'Меҳнат кодексининг 161-моддаси 2-қисми 2-банди (технологиянинг, ишлаб чиқариш ва меҳнатни ташкил этишнинг ўзгариши, ишлар (маҳсулот, хизматлар) ҳажмининг қисқариши билан боғлиқ бўлган ташкилот (унинг алоҳида бўлинмаси) ходимлари сонининг ёки штатининг ўзгарганлиги)',
    'Меҳнат кодексининг 161-моддаси 2-қисми 1-банди (ташкилот (унинг алоҳида бўлинмаси) ўз муассислари (иштирокчиларининг) ёки таъсис ҳужжатлари билан бунга ваколат берилган юридик шахс органининг қарори билан тугатилганлиги)',
    'Меҳнат кодексининг 161-моддаси 2-қисми 3-банди (ходимнинг малакаси етарли бўлмаганлиги сабабли эгаллаб турган лавозимига ёки бажараётган ишига мувофиқ эмаслиги)',
    'Меҳнат кодексининг 168-моддаси 1-қисми 2-банди (шу ишни илгари бажариб келган ходимнинг аввалги ишга тикланганлиги)',
    'Меҳнат кодексининг 168-моддаси 1-қисми 6-банди (ташкилотни тугатиш тўғрисидаги суд қарорининг қонуний кучга кирганлиги)',
    'Бошқа',
]

CONTRACT_TITLES = {
    1: 'Mehnat shartnomasining namunaviy shakli',
    2: 'Masofadan turib ishlovchi xodim bilan tuziladigan mehnat shartnomasi',
    3: 'Mavsumiy ishlarni bajarish to‘g‘risidagi mehnat shartnomasi',
    4: 'Mikrofirmalar va kichik korxonalar xodimlari bilan tuziladigan mehnat shartnomasi',
}
CONTRACT_DESC = {
    1: 'Doimiy yoki muddatli, asosiy ish joyi yoki o‘rindoshlik asosidagi umumiy mehnat munosabatlari uchun.',
    2: 'Ish beruvchi joylashgan hududdan tashqarida, AKT va Internet orqali hamkorlikda bajariladigan ishlar uchun.',
    3: 'Iqlim yoki boshqa tabiiy sharoitlar sabab muayyan mavsum davomida bajariladigan ishlar uchun.',
    4: 'Mikrofirma va kichik korxonalardagi mehnat munosabatlarining maxsus shartlari uchun.',
}

DISTRICTS = {
    'Toshkent shahri': ['Bektemir tumani', 'Chilonzor tumani', 'Mirobod tumani', 'Mirzo Ulug‘bek tumani', 'Olmazor tumani', 'Sergeli tumani', 'Shayxontohur tumani', 'Uchtepa tumani', 'Yakkasaroy tumani', 'Yangihayot tumani', 'Yashnobod tumani', 'Yunusobod tumani'],
    'Toshkent viloyati': ['Angren shahri', 'Bekobod shahri', 'Bekobod tumani', 'Bo‘ka tumani', 'Bo‘stonliq tumani', 'Chinoz tumani', 'Chirchiq shahri', 'Ohangaron shahri', 'Ohangaron tumani', 'Olmaliq shahri', 'Nurafshon shahri', 'Oqqo‘rg‘on tumani', 'O‘rta Chirchiq tumani', 'Parkent tumani', 'Piskent tumani', 'Quyi Chirchiq tumani', 'Qibray tumani', 'Toshkent tumani', 'Yangiyo‘l tumani', 'Yuqori Chirchiq tumani', 'Zangiota tumani'],
    'Andijon viloyati': ['Andijon shahri', 'Andijon tumani', 'Asaka tumani', 'Baliqchi tumani', 'Bo‘z tumani', 'Buloqboshi tumani', 'Izboskan tumani', 'Jalaquduq tumani', 'Xo‘jaobod tumani', 'Qo‘rg‘ontepa tumani', 'Marhamat tumani', 'Oltinko‘l tumani', 'Paxtaobod tumani', 'Shahrixon tumani', 'Ulug‘nor tumani', 'Xonabod shahri'],
    'Buxoro viloyati': ['Buxoro shahri', 'Buxoro tumani', 'G‘ijduvon tumani', 'Jondor tumani', 'Kogon tumani', 'Olot tumani', 'Peshku tumani', 'Qorako‘l tumani', 'Qorovulbozor tumani', 'Romitan tumani', 'Shofirkon tumani', 'Vobkent tumani'],
    'Farg‘ona viloyati': ['Farg‘ona shahri', 'Marg‘ilon shahri', 'Qo‘qon shahri', 'Quvasoy shahri', 'Beshariq tumani', 'Bag‘dod tumani', 'Buvayda tumani', 'Dang‘ara tumani', 'Farg‘ona tumani', 'Furqat tumani', 'Qo‘shtepa tumani', 'Oltiariq tumani', 'O‘zbekiston tumani', 'Rishton tumani', 'So‘x tumani', 'Toshloq tumani', 'Uchko‘prik tumani', 'Yozyovon tumani'],
    'Jizzax viloyati': ['Jizzax shahri', 'Arnasoy tumani', 'Baxmal tumani', 'Do‘stlik tumani', 'Forish tumani', 'G‘allaorol tumani', 'Mirzacho‘l tumani', 'Paxtakor tumani', 'Yangiobod tumani', 'Zafarobod tumani', 'Zarbdor tumani', 'Zomin tumani', 'Sharof Rashidov tumani'],
    'Xorazm viloyati': ['Urganch shahri', 'Xiva shahri', 'Bog‘ot tumani', 'Gurlan tumani', 'Qo‘shko‘pir tumani', 'Shovot tumani', 'Urganch tumani', 'Xazorasp tumani', 'Xonqa tumani', 'Xiva tumani', 'Yangiariq tumani', 'Yangibozor tumani', 'Tuproqqal‘a tumani'],
    'Namangan viloyati': ['Namangan shahri', 'Chortoq tumani', 'Chust tumani', 'Kosonsoy tumani', 'Mingbuloq tumani', 'Namangan tumani', 'Norin tumani', 'Pop tumani', 'To‘raqo‘rg‘on tumani', 'Uchqo‘rg‘on tumani', 'Uychi tumani', 'Yangiqo‘rg‘on tumani'],
    'Navoiy viloyati': ['Navoiy shahri', 'Zarafshon shahri', 'Konimex tumani', 'Karmana tumani', 'Qiziltepa tumani', 'Navbahor tumani', 'Nurota tumani', 'Tomdi tumani', 'Uchquduq tumani', 'Xatirchi tumani'],
    'Qashqadaryo viloyati': ['Qarshi shahri', 'Shahrisabz shahri', 'Chiroqchi tumani', 'Dehqonobod tumani', 'G‘uzor tumani', 'Qamashi tumani', 'Qarshi tumani', 'Koson tumani', 'Kasbi tumani', 'Kitob tumani', 'Mirishkor tumani', 'Muborak tumani', 'Nishon tumani', 'Shahrisabz tumani', 'Yakkabog‘ tumani'],
    'Qoraqalpog‘iston Respublikasi': ['Nukus shahri', 'Amudaryo tumani', 'Beruniy tumani', 'Bo‘zatov tumani', 'Chimboy tumani', 'Ellikqal‘a tumani', 'Kegeyli tumani', 'Mo‘ynoq tumani', 'Nukus tumani', 'Qanliko‘l tumani', 'Qo‘ng‘irot tumani', 'Qorao‘zak tumani', 'Shumanay tumani', 'Taxtako‘pir tumani', 'To‘rtko‘l tumani', 'Xo‘jayli tumani', 'Taxiatosh shahri'],
    'Samarqand viloyati': ['Samarqand shahri', 'Kattaqo‘rg‘on shahri', 'Bulung‘ur tumani', 'Ishtixon tumani', 'Jomboy tumani', 'Kattaqo‘rg‘on tumani', 'Narpay tumani', 'Nurobod tumani', 'Oqdaryo tumani', 'Pastdarg‘om tumani', 'Paxtachi tumani', 'Payariq tumani', 'Qo‘shrabot tumani', 'Samarqand tumani', 'Toyloq tumani', 'Urgut tumani'],
    'Sirdaryo viloyati': ['Guliston shahri', 'Shirin shahri', 'Yangiyer shahri', 'Boyovut tumani', 'Guliston tumani', 'Mirzaobod tumani', 'Oqoltin tumani', 'Sardoba tumani', 'Sayxunobod tumani', 'Sirdaryo tumani', 'Xovos tumani'],
    'Surxondaryo viloyati': ['Termiz shahri', 'Angor tumani', 'Bandixon tumani', 'Boysun tumani', 'Denov tumani', 'Jarqo‘rg‘on tumani', 'Muzrabot tumani', 'Oltinsoy tumani', 'Qiziriq tumani', 'Qumqo‘rg‘on tumani', 'Sariosiyo tumani', 'Sherobod tumani', 'Sho‘rchi tumani', 'Termiz tumani', 'Uzun tumani'],
}

COUNTRIES = [
    'Afg‘oniston', 'Albaniya', 'Aljir', 'Argentina', 'Armaniston', 'Avstraliya', 'Avstriya', 'Ozarbayjon',
    'Bangladesh', 'Belarus', 'Belgiya', 'Braziliya', 'Bolgariya', 'Buyuk Britaniya', 'Vengriya', 'Vetnam',
    'Gruziya', 'Germaniya', 'Gretsiya', 'Daniya', 'Misr', 'Isroil', 'Hindiston', 'Indoneziya', 'Eron', 'Irlandiya',
    'Ispaniya', 'Italiya', 'Qozog‘iston', 'Kanada', 'Qirg‘iziston', 'Xitoy', 'Koreya Respublikasi', 'Kuba',
    'Latviya', 'Litva', 'Malayziya', 'Meksika', 'Moldova', 'Mo‘g‘uliston', 'Niderlandiya', 'Norvegiya',
    'Birlashgan Arab Amirliklari', 'Pokiston', 'Polsha', 'Portugaliya', 'Rossiya', 'Ruminiya', 'Saudiya Arabistoni',
    'Serbiya', 'Singapur', 'AQSH', 'Tojikiston', 'Tailand', 'Turkmaniston', 'Turkiya', 'Ukraina', 'Finlyandiya',
    'Fransiya', 'Chexiya', 'Shveytsariya', 'Shvetsiya', 'Estoniya', 'Yaponiya',
]
