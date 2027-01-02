# -*- coding: utf-8 -*-
"""Build the components section: one page per component + index + sitemap.

Content for each component lives in components/data/parts.json (blocks of Arabic
HTML). This script owns the shared shell (header, sidebar, footer), the index
page and the sitemap entries, so every page keeps the same design.

Run from the repo root:  python3 pipeline/components.py
"""
import json, os, re, html, sys
from PIL import Image, ImageOps, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMP = os.path.join(ROOT, 'components')
DATA = os.path.join(COMP, 'data', 'parts.json')
SITE = 'https://nasihat-tech.pages.dev/components/'
LASTMOD = '2026-12-09'

FAMILIES = [
    ('power', 'البطارية والتغذية', 'مصدر الطاقة في الجهاز: البطارية، ودايرة الحماية اللي جواها.'),
    ('display', 'الشاشة واللمس والكاميرا', 'أكتر حاجة بتتفك وبتتبدل في الموبايل، وكل واحدة ليها طريقة اختبار مختلفة.'),
    ('res', 'المقاومات', 'بتحدد التيار وتوزع الجهد. القيمة بتتقرا من الألوان أو من كود صغير جدًا.'),
    ('caps', 'المكثفات', 'بتخزن شحنة وبتفلتر. الشكل والعلامة هما اللي بيقولوا نوعها وقطبيتها.'),
    ('mag', 'الملفات والمحولات', 'بتشتغل بالمجال المغناطيسي: تخزين طاقة، فلترة، وتغيير جهد.'),
    ('diodes', 'الدايودات والليد', 'بتعدّي التيار في اتجاه واحد بس، والشريط على الجسم هو اللي بيقول الاتجاه.'),
    ('trans', 'الترانزستورات والموسفتات', 'مفتاح إلكتروني بيتحكم فيه بإشارة صغيرة، وبيوصّل حمل كبير.'),
    ('ics', 'الآيسيهات', 'دايرة كاملة في علبة صغيرة. الطراز والاتجاه أهم حاجة قبل أي شغل.'),
    ('protect', 'الحماية والفيوزات', 'بتضحي بنفسها عشان تحمي البوردة: الفيوز، البولي فيوز، ودايودات الحماية.'),
    ('conn', 'الكونكتورات والمنافذ', 'نقطة الوصل بين البوردة والعالم: شاشة، بطارية، شاحن، كاميرا.'),
    ('timing', 'الكريستالات والتوقيت', 'الكريستالة بتحدد إيقاع الدايرة، والمذبذب بيطلّع التردد بنفسه.'),
    ('audio', 'الصوت والسماعات', 'السماعة بتطلّع الصوت والمايك بيدخّله. أشهر أعطالها ميكانيكية: شبكة مسدودة أو حشوة ناقصة.'),
    ('mech', 'الميكانيكا والاهتزاز', 'اللي بيتحرك في الجهاز: الهزاز، الأزرار، وموتور الاهتزاز.'),
    ('rf', 'الشبكة والهوائيات', 'بتوصّل الإشارة من البوردة للهوا: شبكة، واي فاي، NFC، وGPS.'),
    ('sensors', 'الحساسات', 'بتقرا حاجة من العالم: مسافة، ضوء، حركة، أو بصمة. أعطالها أغلبها فتحات مسدودة أو حشوات ناقصة.'),
    ('laptop', 'اللابتوب والكمبيوتر', 'قطع الكمبيوتر المحمول: الشحن والكيبورد والمفصلات والتخزين والتبريد.'),
    ('wear', 'الساعات والأقلام', 'ملحقات بتتفك وتتفصل وليها بطارياتها: الساعة الذكية والقلم الرقمي.'),
    ('tv', 'التلفزيون', 'بوردات التلفزيون اللي بتتبدل في الورش: الباور والرئيسية وT-con وشرايط الإضاءة.'),
]
FAM_TITLE = {f[0]: f[1] for f in FAMILIES}
FAM_LEAD = {f[0]: f[2] for f in FAMILIES}

# components already published before this builder (their pages are hand-written;
# this registry only feeds the sidebar, the index cards and the sitemap)
EXISTING = [
    dict(slug='battery', title='البطارية', family='power', code='BMS',
         blurb='الأنواع، الأطراف ودايرة الحماية (BMS)، طريقة التغيير، والأعطال: خلية ميتة، انتفاخ، وتفريغ سريع.',
         names='البطارية battery', thumb='img/component-battery-2.jpg',
         alt='بطارية موبايل مكتوب عليها السعة والجهد.'),
    dict(slug='display', title='الشاشة', family='display', code='LCD / OLED',
         blurb='أنواعها، الكونكتور، خطوط الداتا، وأعطال الإضاءة والخطوط السودة.',
         names='الشاشة display screen lcd oled', thumb='img/component-display-2.jpg',
         alt='شاشة موبايل.'),
    dict(slug='touch', title='اللمس (التاتش)', family='display', code='Digitizer',
         blurb='طبقة التاتش والكونترولر، وأعراض عدم الاستجابة في جزء من الشاشة.',
         names='اللمس التاتش touch digitizer', thumb='img/component-touch-2.jpg',
         alt='طبقة تاتش.'),
    dict(slug='camera', title='الكاميرا', family='display', code='Sensor',
         blurb='السنسور والعدسة والكونكتور، وأعطال الصورة المشوشة والفلاش اللي مش بيشتغل.',
         names='الكاميرا camera', thumb='img/component-camera-2.jpg',
         alt='موديول كاميرا.'),
]

META = {
 'resistor': dict(code='R · 1Ω–10MΩ', names='المقاومة مقاومة resistor R',
   blurb='كود الألوان كامل، القدرة والحجم، والقراءة الغلط اللي بتحرق القطعة اللي بعدها.'),
 'resistor-smd': dict(code='472 · 01C', names='مقاومة SMD resistor smd chip',
   blurb='كود التلات أرقام، حرف R، ونظام EIA-96، والأحجام من 0402 لـ2512.'),
 'potentiometer': dict(code='RV / VR', names='المقاومة المتغيرة بوتنشيومتر potentiometer trimmer',
   blurb='الأطراف التلاتة، B10K وA10K، وأعطال المسار اللي بتعمل صوت خشن.'),
 'capacitor-ceramic': dict(code='MLCC · 104', names='مكثف السيراميك capacitor ceramic mlcc',
   blurb='الـMLCC: قراءة الكود، أنواع C0G وX7R، والشورت اللي بيوقف البوردة كلها.'),
 'capacitor-electrolytic': dict(code='470µF 25V', names='المكثف الإلكتروليتي capacitor electrolytic',
   blurb='السعة والجهد والحرارة، القطبية، وجفاف الإلكتروليت وارتفاع ESR.'),
 'capacitor-tantalum': dict(code='107 · 16V', names='مكثف التانتالوم tantalum capacitor',
   blurb='الكود والجهد، والشريط اللي بيعلّم الموجب — عكس الألومنيوم.'),
 'inductor': dict(code='L · µH', names='الملف الإندكتور inductor coil',
   blurb='ملف الباور والفلترة، قراءة الكود، والتيار اللي بيسخّنه ويفتحه.'),
 'transformer': dict(code='T · N1:N2', names='المحول transformer',
   blurb='الملفين ونسبة اللفات، العزل، وفرق المحول النبضي عن محول الشبكة.'),
 'diode': dict(code='D · 0.6V', names='الدايود diode D',
   blurb='الاتجاه والشريط، 1N4007 و1N4148، والأعطال: مفتوح أو شورت في الباور.'),
 'diode-schottky': dict(code='SS34 · 0.3V', names='دايود شوتكي schottky diode',
   blurb='هبوط جهد أقل وسرعة أعلى، وليه بيقع في مسارات الباور والشواحن.'),
 'diode-zener': dict(code='ZD · 5.1V', names='دايود زينر زينر zener diode',
   blurb='تثبيت الجهد بالانهيار العكسي، وقراءة جهد الزينر واختباره.'),
 'led': dict(code='LED · 2V', names='الليد LED led',
   blurb='الجهد والتيار لكل لون، والاتجاه، واختباره بوضع الدايود.'),
 'transistor-bjt': dict(code='Q · NPN/PNP', names='الترانزستور BJT transistor',
   blurb='NPN وPNP، ترتيب الأرجل، والاختبار بوصفتين من القاعدة.'),
 'mosfet': dict(code='Q · N/P', names='الموسفت MOSFET mosfet',
   blurb='القناة N وP، الأرجل، ودايود الجسم اللي بيكشف الشورت.'),
 'ic': dict(code='U · Pin 1', names='الآيسي IC ic دائرة متكاملة',
   blurb='العلب والطرازات، اتجاه الطرف الأول، ومنهج اختبار مختلف عن باقي القطع.'),
 'pmic': dict(code='U · PMIC', names='آيسي الباور PMIC charger ic',
   blurb='إدارة الشحن وخطوط الجهد، وأعطاله وطريقة تتبعه على البوردة.'),
 'fuse': dict(en='FUSE', code='F · 1A', names='الفيوز فيوز fuse حماية protection',
   blurb='قراءة الفيوز والبولي فيوز، والفرق بينه وبين مقاومة 0Ω، وإزاي تختبره.'),
 'connector': dict(en='FPC CONNECTOR', code='J / CN', names='الكونكتور كونكتور connector FPC USB',
   blurb='أنواع الكونكتور، الفك والتركيب، والأعطال: طرف مكسور ولحام فاكك.'),
 'crystal': dict(en='CRYSTAL', code='Y · 32.768kHz', names='الكريستالة كريستال crystal مذبذب oscillator',
   blurb='الكريستالة والمذبذب، قراءة التردد، وليه الأفوميتر مش بيفيد هنا.'),
 'speaker': dict(en='LOUDSPEAKER', code='SPK · 8Ω', names='السماعة سماعة speaker loudspeaker',
   blurb='المقاومة والقدرة، القطبية، والشبكة المسدودة اللي بتعمل صوت واطي.'),
 'earpiece': dict(en='EARPIECE', code='REC · 32Ω', names='سماعة المكالمات ايربيس earpiece receiver',
   blurb='الفرق بينها وبين السماعة الخارجية، وأعطال الصوت الواطي والتسريب.'),
 'microphone': dict(en='MICROPHONE', code='MIC', names='المايك مايكروفون microphone mic',
   blurb='إلكترت وMEMS، اتجاه الفتحة، وليه المايك بيسكت من غير ما يبوظ.'),
 'vibrator': dict(en='VIBRATOR', code='VIB · 3V', names='الهزاز موتور اهتزاز vibrator motor',
   blurb='ERM وLRA، القطبية، والدرايفر اللي بيتلخبط مع عطل الهزاز.'),
 'antenna': dict(en='ANTENNA', code='ANT', names='الأنتينا هوائي antenna',
   blurb='أنواع الأنتينا، التلامس، وليه «لا خدمة» مش دايمًا أنتينا.'),
 'charging-port': dict(en='USB-C PORT', code='USB-C', names='منفذ الشحن شاحن usb charging port',
   blurb='الأطراف والإشارات، الشحن السريع، وأعطال «مش بيشحن» و«بيسخن».'),
 'sim-reader': dict(en='SIM READER', code='SIM', names='قاري الشريحة سيم sim reader',
   blurb='نقاط التلامس ومفتاح Detect، وليه الجهاز بيقول «مفيش شريحة».'),
 'fingerprint': dict(en='FINGERPRINT', code='FPC · FP', names='حساس البصمة بصمة fingerprint',
   blurb='الأنواع، الفليكس، وأعطال البصمة بعد تغيير الشاشة.'),
 'proximity-sensor': dict(en='PROXIMITY', code='U · SENS', names='حساس القرب الضوء proximity light sensor',
   blurb='الشاشة اللي بتطفي في المكالمة، والسطوع اللي مش بيتظبط.'),
 'buttons-flex': dict(en='BUTTONS', code='SW', names='الأزرار الباور الصوت buttons flex',
   blurb='فليكس الأزرار، الكيب المهري، والزرار اللي بيدوس لوحده.'),
 'codec': dict(en='CODEC', code='U · CODEC', names='الكودك الصوت codec audio ic',
   blurb='مسارات السماعة والمايك، والساعة، وليه الصوت بيقطع خالص.'),
 'wireless-coil': dict(en='WIRELESS COIL', code='L · WLC', names='الشحن اللاسلكي كويل wireless charging coil qi',
   blurb='الملف والحشوة الفرايت، وليه الشحن بيقطع أو بيسخن.'),
 'rf-filter': dict(en='RF FILTER', code='FL / DPX', names='فلتر الشبكة دايوبلكسر rf filter duplexer',
   blurb='الفلتر والدايوبلكسر، ونطاق واحد بايظ والباقي شغال.'),
 'front-camera': dict(en='FRONT CAM', code='CAM · F', names='الكاميرا الأمامية سيلفي front camera selfie',
   blurb='موديول بسيط، وأعطاله اللي بتبان في تطبيق الكاميرا بس.'),
 'flash-led': dict(en='FLASH LED', code='LED · FLASH', names='فلاش الكاميرا فلاش flash led',
   blurb='ليد عالي القدرة، سوبر كاب، وآيسي الفلاش اللي بيتلخبط معاه.'),
 'power-amplifier': dict(en='POWER AMP', code='U · PA', names='مكبر الشبكة باور امبليفاير power amplifier pa',
   blurb='إرسال ضعيف، سحب تيار عالي، ونطاق واحد بايظ والباقي شغال.'),
 'touch-controller': dict(en='TOUCH IC', code='U · TP', names='آيسي اللمس تاتش كونترولر touch controller',
   blurb='تاتش مش بيستجيب أو بيلمس لوحده، ومنهج اختباره.'),
 'imu': dict(en='IMU', code='U · IMU', names='حساس الحركة جيروسكوب imu gyroscope',
   blurb='دوران الشاشة، عدّاد الخطوات، وتثبيت الكاميرا.'),
 'hall-sensor': dict(en='HALL', code='U · HALL', names='حساس القاعة هول hall sensor مغناطيس',
   blurb='الغطاء الذكي، والمغناطيس اللي بيطفي الشاشة.'),
 'thermistor': dict(en='NTC', code='NTC', names='الثرمستور حرارة ntc thermistor',
   blurb='قراءة الحرارة، والشحن اللي بيتوقف من قراءة وهمية.'),
 'nfc-chip': dict(en='NFC', code='U · NFC', names='ان اف سي nfc chip دفع لاتلامسي',
   blurb='الدفع اللاتلامسي، الملف، والكفر المعدني.'),
 'tvs-diode': dict(en='TVS DIODE', code='TVS', names='دايود الحماية tvs esd حماية',
   blurb='صمام أمان على الخط: الاتجاه، والفرق بينه وبين الدايود العادي.'),
 'varistor': dict(en='VARISTOR', code='RV', names='فاريستور varistor mov حماية',
   blurb='مقاومة بتنهار عند جهد معين، وانهيارها بيسحب تيار.'),
 'polyfuse': dict(en='PTC FUSE', code='PTC', names='بولي فيوز ptc فيوز حراري',
   blurb='بيفصل بالحرارة ويرجع لوحده، وليه الشحن بيبقى بطيء بعد الفصل.'),
 'shunt-resistor': dict(en='SHUNT', code='R · SHUNT', names='مقاومة الشنت shunt قياس التيار',
   blurb='مللي أوم بتقيس التيار، والغلط فيها بيلخبط نسبة البطارية.'),
 'eeprom': dict(en='EEPROM', code='U · EEPROM', names='ايبريم eeprom ذاكرة صغيرة',
   blurb='بيانات الشاشة والبصمة، وأعطالها بعد تغيير الشاشة.'),
 'emmc': dict(en='eMMC / UFS', code='U · eMMC', names='ذاكرة التخزين emmc ufs هارد',
   blurb='اللوجو والريكفري، والسخونة اللي بتخلي الجهاز يقلع دقايق.'),
 'soc': dict(en='SoC', code='U · SoC', names='المعالج soc بروسيسور cpu',
   blurb='سحب التيار والحرارة، والفرق بين عطله وعطل الذاكرة.'),
 'wifi-chip': dict(en='WIFI IC', code='U · WIFI', names='واي فاي بلوتوث wifi bluetooth ic',
   blurb='الشريحة المدمجة، الأنتينا، والسخونة اللي بتوقف الواي فاي.'),
 'magnetometer': dict(en='COMPASS', code='U · COMPASS', names='البوصلة مغناطيسية magnetometer compass',
   blurb='اتجاه الجهاز، والمعايرة، والمغناطيس اللي بيلخبط القراءة.'),
 'supercapacitor': dict(en='SUPERCAP', code='SC · 1F', names='المكثف الفائق supercapacitor فاراد',
   blurb='سعة بالفاراد، وفلاش الكاميرا اللي بيوقف لما يضعف.'),
 'ferrite-bead': dict(en='FERRITE', code='FB', names='فرايت بيد ferrite bead',
   blurb='قطعة على خط البيانات بتمتص الضوضاء، وشكلها مقاومة SMD.'),
 'display-ic': dict(en='DDIC', code='U · DDIC', names='آيسي العرض ddic شاشة',
   blurb='شاشة سودة أو إضاءة بدون صورة، والفرق بينه وبين الشاشة.'),
 'main-flex': dict(en='MAIN FLEX', code='FFC', names='الفليكس الرئيسي main flex',
   blurb='أعطال متعددة في نفس الوقت، واستمرارية المسارات.'),
 'charging-flex': dict(en='CHG FLEX', code='J · CHG', names='فليكس الشحن charging flex usb',
   blurb='منفذ على فليكس، والشحن البطيء بعد التغيير.'),
 'sim-tray': dict(en='SIM TRAY', code='SIM TRAY', names='درج الشريحة سيم sim tray',
   blurb='الدافع المكسور، والحشوة اللي بتمنع الماء.'),
 'audio-jack': dict(en='3.5mm JACK', code='J · AUDIO', names='منفذ السماعة جاك 3.5 audio jack',
   blurb='الأطراف الأربعة، والصوت في سماعة واحدة.'),
 'ldo-regulator': dict(en='LDO', code='U · LDO', names='منظم جهد خطي ldo regulator',
   blurb='جهد ثابت لخط حساس، وسخونة الفرق بين الدخل والخرج.'),
 'buck-converter': dict(en='BUCK', code='U · BUCK', names='محول خفض الجهد باك buck dc-dc',
   blurb='بينزّل الجهد بكفاءة، والملف والمكثف اللي حواليه.'),
 'boost-converter': dict(en='BOOST', code='U · BOOST', names='محول رفع الجهد بوست boost',
   blurb='بيرفع جهد البطارية، وإضاءة الشاشة اللي بتعتمد عليه.'),
 'rtc': dict(en='RTC', code='U · RTC', names='ساعة الوقت rtc 32k',
   blurb='الوقت اللي بيرجع لصفر، والكريستالة والتغذية الاحتياطية.'),
 'backlight-ic': dict(en='BACKLIGHT', code='U · BL', names='آيسي الإضاءة الخلفية backlight',
   blurb='صورة من غير ضوء، والفرق بين عطل الإضاءة وعطل الشاشة.'),
 'antenna-switch': dict(en='ANT SW', code='U · ANT SW', names='سويتش الهوائي antenna switch',
   blurb='باند ضعيف وباند سليم، وفحص مسار الهوائي.'),
 'thermal-pad': dict(en='THERMAL PAD', code='TP', names='باد حراري thermal pad',
   blurb='السمك والضغط، وسخونة الجهاز بعد ما يتشال.'),
 'graphite-sheet': dict(en='GRAPHITE', code='GR', names='شيت الجرافيت graphite sheet',
   blurb='نشر الحرارة، وخطره لما يبقى مكشوف على أطراف.'),
 'charging-ic': dict(en='CHG IC', code='U · CHG', names='آيسي الشحن charging ic شاحن',
   blurb='الشحن السريع، والفرق بينه وبين منفذ الشحن التالف.'),
 'gauge-ic': dict(en='FUEL GAUGE', code='U · FG', names='آيسي قياس البطارية fuel gauge',
   blurb='النسبة اللي بتقفز، والشنت وبيانات البطارية.'),
 'usb-protection': dict(en='OVP', code='U · OVP', names='حماية منفذ الشحن ovp حماية جهد',
   blurb='أول حاجة بتضرب من شاحن بايظ، وأعراضها مفيش شحن خالص.'),
 'emi-shield': dict(en='SHIELD', code='SH', names='الغطاء المعدني shield emi',
   blurb='واي فاي ضعيف بعد إصلاح، والغطاء اللي اتنسى لحامه.'),
 'speaker-mesh': dict(en='MESH', code='MESH', names='شبكة السماعة speaker mesh',
   blurb='الصوت المكتوم والشرشرة، والفرق بين الشبكة والسماعة.'),
 'ir-blaster': dict(en='IR', code='D · IR', names='مرسل الأشعة تحت الحمراء ir blaster ريموت',
   blurb='الريموت اللي مش بيشتغل، واختبار الوميض بالكاميرا.'),
 'barometer': dict(en='BAROMETER', code='U · BARO', names='حساس الضغط الجوي barometer',
   blurb='الارتفاع الغلط، والفتحة اللي بتنسد.'),
 'oca-adhesive': dict(en='OCA', code='OCA', names='لاصق الشاشة oca لاصق بصري',
   blurb='الفقاعات والخطوط، وليه لازم ماكينة لامينيشن.'),
 'sub-board': dict(en='SUB PBA', code='SUB', names='البوردة الفرعية sub board',
   blurb='منفذ الشحن والمايك على بوردة منفصلة، والكونكتور بينهم.'),
 'mid-frame': dict(en='FRAME', code='FRAME', names='الشاسيه الوسطي mid frame',
   blurb='شاسيه ملوي بيكسر الشاشة الجديدة، وملامسات الهوائي.'),
 'light-sensor': dict(en='ALS', code='U · ALS', names='حساس الضوء light sensor',
   blurb='السطوع التلقائي اللي مش شغال، والفتحة المسدودة.'),
 'camera-lens': dict(en='LENS', code='LENS', names='عدسة الكاميرا camera lens',
   blurb='نقطة ثابتة في كل الصور، والفوكس والاهتزاز.'),
 'battery-connector': dict(en='BAT CONN', code='J · BAT', names='كونكتور البطارية battery connector',
   blurb='فصل تحت الحمل وسخونة عند الكونكتور.'),
 'audio-amplifier': dict(en='AMP', code='U · AMP', names='مكبر الصوت amp امب',
   blurb='سماعة ساكتة والسماعة الداخلية شغالة، والشرشلة.'),
 'gps-chip': dict(en='GPS', code='U · GPS', names='شريحة gps جي بي اس',
   blurb='مفيش أقمار، والتثبيت البطيء، وملامس الهوائي.'),
 'frame-adhesive': dict(en='GASKET', code='GASKET', names='لاصق الإطار جلدة العزل adhesive',
   blurb='الشاشة الطالعة من الحواف، والمية اللي بتدخل.'),
 'tof-sensor': dict(en='ToF', code='U · ToF', names='حساس العمق tof ليزر',
   blurb='الفوكس البطيء والبورتريه، والزجاج المتسخ.'),
 'nfc-antenna': dict(en='NFC ANT', code='NFC ANT', names='هوائي nfc كويل',
   blurb='الدفع اللي وقف بعد تغيير الغطاء، ومقاومة الكويل.'),
 'wireless-charging-ic': dict(en='WLC', code='U · WLC', names='الشحن اللاسلكي wireless charging ic',
   blurb='الشاحن مش حاسس، والسخونة على الشاحن.'),
 'led-driver': dict(en='LED DRV', code='U · LED DRV', names='درايفر الليد فلاش led driver',
   blurb='الفلاش الخفيف، ومكثف النبضة.'),
 'motor-driver': dict(en='HAPTIC', code='U · HAPTIC', names='درايفر الهزاز haptic driver',
   blurb='الاهتزاز الضعيف، وفحص الموتور قبل الدرايفر.'),
 'buzzer': dict(en='BUZZER', code='BZ', names='الجرس بازر buzzer',
   blurb='الرنين اللي وقف والميديا شغالة.'),
 'front-glass': dict(en='GLASS', code='GLASS', names='الزجاج الأمامي front glass',
   blurb='تغيير الزجاج لوحده، واللامينيشن والفقاعات.'),
 'back-cover': dict(en='COVER', code='COVER', names='الغطاء الخلفي back cover',
   blurb='NFC والشحن اللاسلكي اللي بيتكسروا مع غطاء بديل.'),
 'memory-card-reader': dict(en='SD SLOT', code='J · SD', names='قاريء كارت الميموري sd card reader',
   blurb='الكارت اللي مش بيتعرف، والأطراف المقلوعة.'),
 'sim-switch': dict(en='SIM SW', code='U · SIM SW', names='سويتش الشريحة sim switch',
   blurb='شريحة واحدة مش موجودة، وخطوط التبديل.'),
 'pwm-controller': dict(en='PWM', code='U · PWM', names='متحكم النبضات pwm',
   blurb='الوميض في الإضاءة، والاهتزاز الضعيف.'),
 'antenna-cable': dict(en='COAX', code='COAX', names='كابل الهوائي antenna cable',
   blurb='إشارة ضعيفة من غير عطل في الشريحة.'),
 'ois-module': dict(en='OIS', code='OIS', names='مانع الاهتزاز ois تثبيت',
   blurb='صور مهزوزة ورجة في الكاميرا.'),
 'heart-rate-sensor': dict(en='PPG', code='U · PPG', names='حساس النبض heart rate ppg',
   blurb='القراءة العشوائية، وزجاج النافذة.'),
 'esim-chip': dict(en='eSIM', code='U · eSIM', names='شريحة esim مدمجة',
   blurb='البروفايل اللي مش بيتحمل، وخطوط الشريحة.'),
 'filter-glass': dict(en='IR CUT', code='IR CUT', names='زجاج فلتر الكاميرا ir cut',
   blurb='الألوان البنفسجية في الصور، والفلتر المقلوب.'),
 'pogo-pin': dict(en='POGO', code='POGO', names='ملامس الزنبرك pogo pin دوك',
   blurb='الشحن المغناطيسي اللي بيقطع، والزنبرك المطبق.'),
 'antenna-spring-contact': dict(en='ANT CONTACT', code='ANT', names='ملامس الهوائي الزنبركي antenna contact',
   blurb='إشارة ضعيفة بعد إصلاح، وملامس مطبق.'),
 'notification-led': dict(en='LED', code='D · LED', names='ليد الإشعارات notification led',
   blurb='الليد اللي مش بينور، ودليل الضوء.'),
 'heatsink': dict(en='HEATSINK', code='HS', names='المشتت الحراري heatsink',
   blurb='السخونة وتخفيض السرعة، والباد الناقص.'),
 'display-flex': dict(en='LCD FFC', code='FFC · LCD', names='فليكس الشاشة display flex',
   blurb='خطوط أو شاشة سودة مع شاشة سليمة.'),
 'battery-flex': dict(en='BAT FFC', code='FFC · BAT', names='فليكس البطارية battery flex',
   blurb='فصل تحت الحمل وسخونة عند الكونكتور.'),
 'periscope-lens': dict(en='PERISCOPE', code='PERISCOPE', names='عدسة البيريسكوب زوم periscope',
   blurb='زوم ضبابي، والبريزم والتراب.'),
 'ultrasonic-fingerprint': dict(en='UFP', code='U · UFP', names='بصمة الموجات ultrasonic fingerprint',
   blurb='البصمة اللي وقفت بعد شاشة بديلة.'),
 'speaker-box': dict(en='SPK BOX', code='SPK BOX', names='علبة السماعة speaker box',
   blurb='الجلدة والغرفة الصوتية، والشرشرة.'),
 'usb-switch': dict(en='USB SW', code='U · USB SW', names='سويتش usb otg',
   blurb='بيشحن ومفيش بيانات، والفلاشة مش بتتعرف.'),
 'esd-array': dict(en='ESD', code='U · ESD', names='مصفوفة الحماية esd array',
   blurb='خط واحد بايظ والباقي سليم.'),
 'uwb-chip': dict(en='UWB', code='U · UWB', names='شريحة uwb تحديد دقيق',
   blurb='المفتاح الرقمي والمدى القصير.'),
 'flicker-sensor': dict(en='FLICKER', code='U · FLICKER', names='حساس الوميض flicker',
   blurb='الخطوط في الفيديو تحت لمبة LED.'),
 'display-connector': dict(en='LCD CONN', code='J · LCD', names='كونكتور الشاشة display connector',
   blurb='دبوس مطبق بييدي خطوط أو شاشة سودة.'),
 'tactile-switch': dict(en='TACTILE', code='SW', names='الزرار الميكانيكي tactile switch باور',
   blurb='الزرار اللي مش بيستجيب أو بيضغط مرتين.'),
 'color-sensor': dict(en='RGB SENSOR', code='U · RGB', names='حساس الألوان rgb',
   blurb='الألوان المايلة في الكاميرا.'),
 'op-amp': dict(en='OP-AMP', code='U · OPAMP', names='مكبر العمليات op-amp',
   blurb='قراءة ثابتة في حساس، ومقاومات التكبير.'),
 'level-shifter': dict(en='LEVEL SHIFT', code='U · LS', names='محول مستوى الإشارة level shifter',
   blurb='شريحة مش بتتكلم بين جهدين.'),
 'dac': dict(en='DAC', code='U · DAC', names='محول رقمي تناظري dac',
   blurb='صوت مشرشر أو مفيش صوت مع فيديو شغال.'),
 'voltage-detector': dict(en='RESET IC', code='U · RST', names='كاشف الجهد reset ic',
   blurb='ريست متكرر والجهاز مش بيقلع.'),
 'balun': dict(en='BALUN', code='U · BALUN', names='محول الاتزان balun',
   blurb='باند واحد ضعيف على مسار RF.'),
 'oscillator': dict(en='OSC', code='X · OSC', names='المذبذب oscillator',
   blurb='مفيش تردد = الجهاز مش بيقلع.'),
 'thermal-paste': dict(en='PASTE', code='PASTE', names='المعجون الحراري thermal paste',
   blurb='الطبقة السميكة اللي بتسخّن أكتر.'),
 'fan': dict(en='FAN', code='FAN', names='مروحة التبريد fan',
   blurb='السخونة وصوت الونة، والتراب المتكدس.'),
 'antenna-tuner': dict(en='TUNER', code='U · TUNER', names='موالف الهوائي antenna tuner',
   blurb='باند ضعيف، والمعايرة اللي واقفة.'),
 'charge-pump': dict(en='CHARGE PUMP', code='U · CP', names='مضخة الشحن charge pump',
   blurb='خرج نص القيمة والمكثف الطائر.'),
 'comparator': dict(en='COMPARATOR', code='U · CMP', names='المقارن comparator',
   blurb='قرار غلط وقطع بدري.'),
 'multiplexer': dict(en='MUX', code='U · MUX', names='المالتيبلكسر mux',
   blurb='حساس واحد مش شغال على خط مشترك.'),
 'temperature-fuse': dict(en='THERMAL FUSE', code='TF', names='الفيوز الحراري thermal fuse',
   blurb='الشحن اللي وقف بعد سخونة.'),
 'light-guide': dict(en='LIGHT GUIDE', code='LG', names='دليل الضوء light guide',
   blurb='الليد شغال والضوء مش باين.'),
 'camera-glass': dict(en='CAM GLASS', code='CAM GLASS', names='زجاج الكاميرا camera glass',
   blurb='الخدش والبقع اللي بتطلع في كل الصور.'),
 'microphone-port': dict(en='MIC PORT', code='MIC', names='فتحة المايك microphone port',
   blurb='الصوت المكتوم والرنين.'),
 'adc': dict(en='ADC', code='U · ADC', names='محول تناظري رقمي adc',
   blurb='حساس بيقرا صفر أو قيمة ثابتة.'),
 'shift-register': dict(en='SHIFT REG', code='U · SR', names='مسجل الإزاحة shift register',
   blurb='مجموعة ليدات أو أزرار على خط واحد.'),
 'buck-boost-converter': dict(en='BUCK-BOOST', code='U · BB', names='باك بوست buck-boost',
   blurb='فصل عند بطارية واطية، وخرج مش ثابت.'),
 'diplexer': dict(en='DIPLEXER', code='U · DIPLEX', names='دوبلكسر diplexer',
   blurb='باند واحد ضعيف على هوائي مشترك.'),
 'mmwave-antenna': dict(en='MMW ANT', code='MMW ANT', names='هوائي الموجات المليمترية mmwave',
   blurb='5G بيظهر ويختفي.'),
 'liquid-damage-indicator': dict(en='LCI', code='LCI', names='مؤشر البلل liquid damage',
   blurb='الملصق اللي بيتحول أحمر.'),
 'battery-adhesive': dict(en='ADHESIVE', code='ADHESIVE', names='لاصق البطارية battery adhesive',
   blurb='البطارية المتحركة والفك الآمن.'),
 'speaker-contact': dict(en='SPK CONTACT', code='SPK', names='ملامسات السماعة speaker contact',
   blurb='الصوت القاطع مع الحركة.'),
 'reed-switch': dict(en='REED', code='SW · REED', names='المفتاح المغناطيسي reed switch',
   blurb='الغطاء اللي مش بيطفي الشاشة.'),
 'earpiece-mesh': dict(en='MESH', code='MESH', names='شبكة سماعة الأذن earpiece mesh',
   blurb='صوت المكالمة الضعيف والانسداد.'),
 'sub-antenna': dict(en='ANT2', code='ANT2', names='الهوائي الفرعي sub antenna',
   blurb='إشارة ضعيفة في وضع الجهاز الغلط.'),
 'backlight-diffuser': dict(en='DIFFUSER', code='DIFFUSER', names='ناشر الإضاءة backlight diffuser',
   blurb='بقع مضيئة وإضاءة غير متساوية.'),
 'shield-finger': dict(en='GND FINGER', code='SH · GND', names='ملامس التأريض shield finger',
   blurb='واي فاي ضعيف بعد إصلاح.'),
 'flex-jumper': dict(en='JUMPER', code='JUMPER', names='سلك التوصيل jumper',
   blurb='إصلاح مسار مقطوع بشكل يفضل ثابت.'),
 'copper-tape': dict(en='CU TAPE', code='CU TAPE', names='شريط النحاس copper tape',
   blurb='تقوية المسارات وخطر القصر.'),
 'vibration-damper': dict(en='DAMPER', code='DAMPER', names='حشوة امتصاص الاهتزاز damper',
   blurb='الكاميرا المهزوزة والطقطقة.'),
 'oled-panel': dict(en='OLED', code='OLED', names='لوحة oled شاشة',
   blurb='البكسلات الميتة والاحتراق.'),
 'battery-tab': dict(en='TAB', code='TAB', names='لسان البطارية battery tab',
   blurb='اللحام المكسور والفصل تحت الحمل.'),
 'thermal-via': dict(en='VIA', code='VIA', names='المسار الحراري thermal via',
   blurb='سخونة موضعية مش ليها تفسير.'),
 'sensor-hub': dict(en='SENSOR HUB', code='U · HUB', names='مجمع الحساسات sensor hub',
   blurb='عدّاد الخطوات والدوران.'),
 'camera-module': dict(en='CAM MODULE', code='CAM', names='موديول الكاميرا camera module',
   blurb='الكاميرا مش متاحة، والخطوط.'),
 'gnss-antenna': dict(en='GPS ANT', code='GPS ANT', names='هوائي gps',
   blurb='مفيش أقمار والتثبيت البطيء.'),
 'ir-receiver': dict(en='IR RX', code='U · IR', names='مستقبل الأشعة تحت الحمراء ir receiver',
   blurb='الريموت اللي مش بيشتغل.'),
 'audio-jack-flex': dict(en='HP FFC', code='J · HP', names='فليكس منفذ السماعة audio jack flex',
   blurb='صوت في ناحية واحدة والمايك.'),
 'resistor-array': dict(en='RN', code='RN', names='مصفوفة المقاومات resistor array',
   blurb='خط بيانات واحد مش شغال.'),
 'common-mode-choke': dict(en='CMF', code='CMF', names='خنق الوضع المشترك common mode choke',
   blurb='بيانات بتقطع مع حركة الكابل.'),
 'emi-filter': dict(en='EMI FILTER', code='FL · EMI', names='فلتر التشويش emi filter',
   blurb='تشويش على الشاشة أو الصوت.'),
 'led-backlight': dict(en='BL STRIP', code='BL STRIP', names='شريط إضاءة الشاشة led backlight',
   blurb='إضاءة مطفية في ناحية.'),
 'battery-protection-ic': dict(en='BMS', code='U · BMS', names='آيسي حماية البطارية bms',
   blurb='مفيش خرج مع وجود جهد في الخلية.'),
 'diode-array': dict(en='DIODE ARR', code='DA', names='مصفوفة الدايودات diode array',
   blurb='خط واحد واقف أو قصر.'),
 'dual-transistor': dict(en='DUAL TR', code='Q · DUAL', names='ترانزستور مزدوج dual transistor',
   blurb='وظيفتين في علبة واحدة.'),
 'ferrite-sheet': dict(en='FERRITE SHEET', code='FS', names='شيت الفرايت ferrite sheet',
   blurb='تشويش رجع بعد إصلاح.'),
 'dc-jack': dict(en='DC JACK', code='J · DC', names='منفذ شحن اللابتوب dc jack',
   blurb='الشاحن متوصل والجهاز مش بيشحن.'),
 'hinge': dict(en='HINGE', code='HINGE', names='مفصلة الشاشة hinge',
   blurb='تقل المفصلة وكسر قواعد البراغي.'),
 'keyboard-membrane': dict(en='KEYBOARD', code='KBD', names='كيبورد اللابتوب keyboard membrane',
   blurb='مجموعة أزرار واقفة بعد سائل.'),
 'touchpad': dict(en='TOUCHPAD', code='TPAD', names='لوحة اللمس touchpad',
   blurb='المؤشر بيقفز والكليك.'),
 'cmos-battery': dict(en='CMOS', code='CMOS', names='بطارية الساعة cmos',
   blurb='الساعة بترجع وإعدادات بتضيع.'),
 'ram-slot': dict(en='RAM SLOT', code='DIMM', names='منفذ الرام ram slot',
   blurb='رام مش متعرفة والجهاز مش بيقلع.'),
 'ssd': dict(en='SSD', code='SSD', names='قرص التخزين ssd هارد',
   blurb='قرص مش بيتعرف أو بيختفي.'),
 'heat-pipe': dict(en='HEAT PIPE', code='HP', names='الأنبوب الحراري heat pipe',
   blurb='سخونة مع مروحة شغالة.'),
 'smartwatch-battery': dict(en='WATCH BAT', code='BAT · W', names='بطارية الساعة الذكية smartwatch battery',
   blurb='بتقعد نص يوم والفليكس المقطوع.'),
 'stylus': dict(en='STYLUS', code='PEN', names='القلم الرقمي stylus قلم',
   blurb='القلم اللي مش بيكتب أو مش بيتشحن.'),
 'charger-adapter': dict(en='ADAPTER', code='ADAPTER', names='محول الطاقة الشاحن charger adapter',
   blurb='مكثف منتفخ وكابل مقطوع، والشاحن بيسخن.'),
 'laptop-battery': dict(en='BAT PACK', code='BAT1', names='بطارية اللابتوب laptop battery',
   blurb='مش بتشحن، ووقت قصير، وانتفاخ.'),
 'laptop-display': dict(en='LCD', code='LCD', names='شاشة اللابتوب laptop display',
   blurb='شاشة سودة والجهاز شغال، والإضاءة.'),
 'edp-cable': dict(en='eDP CABLE', code='EDP', names='كابل الشاشة edp cable',
   blurb='صورة بتقطع مع حركة الشاشة.'),
 'usb-port': dict(en='USB PORT', code='J · USB', names='منفذ usb لابتوب',
   blurb='الفلاشة مش بتتعرف والمنفذ بيهز.'),
 'laptop-webcam': dict(en='WEBCAM', code='CAM', names='كاميرا اللابتوب webcam',
   blurb='الكاميرا مش موجودة والفليكس.'),
 'laptop-speaker': dict(en='SPK', code='J · SPK', names='سماعة اللابتوب laptop speaker',
   blurb='ناحية ساكتة وصوت واطي.'),
 'laptop-power-button': dict(en='PWR BTN', code='J · PWR', names='زرار باور اللابتوب power button',
   blurb='الزرار اللي مش بيفتح أو بيفصل لوحده.'),
 'smartwatch-display': dict(en='OLED · W', code='OLED', names='شاشة الساعة الذكية smartwatch display',
   blurb='خط أخضر ولمس مش مستجيب.'),
 'keyboard-backlight': dict(en='KBD LED', code='KBD · BL', names='إضاءة الكيبورد keyboard backlight',
   blurb='الكيبورد شغال والضوء ميت.'),
 'tablet-keyboard': dict(en='POGO KBD', code='SMART CONN', names='كيبورد التابلت tablet keyboard',
   blurb='الكيبورد مش متعرف والملامس.'),
 'watch-charger': dict(en='WATCH CHG', code='CHG · W', names='شاحن الساعة الذكية watch charger',
   blurb='الشحن بيقطع والسخونة.'),
 'tv-power-board': dict(en='PSU', code='PSU', names='باور سبلاي التلفزيون tv power board',
   blurb='مفيش ستاندم باي، وبينور ويطفي.'),
 'tv-main-board': dict(en='MAIN', code='MAIN', names='البوردة الرئيسية للتلفزيون main board',
   blurb='لوجو وبيقف، ومنفذ HDMI مش شغال.'),
 'tv-tcon-board': dict(en='T-CON', code='T-CON', names='بوردة t-con تلفزيون',
   blurb='نص الشاشة وخطوط رأسية.'),
 'tv-backlight-strips': dict(en='BL STRIP', code='BL', names='شرايط إضاءة التلفزيون tv backlight',
   blurb='صوت من غير صورة وبقع داكنة.'),
 'tv-ir-board': dict(en='IR BOARD', code='IR', names='بوردة استقبال الريموت tv ir board',
   blurb='الريموت مش بيشتغل واللمبة.'),
 'tv-hdmi-port': dict(en='HDMI', code='HDMI', names='منفذ hdmi تلفزيون',
   blurb='منفذ واحد مش شغال.'),
 'tv-tuner': dict(en='TUNER', code='TUNER', names='التيونر tuner تلفزيون',
   blurb='مفيش قنوات وإشارة ضعيفة.'),
 'tv-speakers': dict(en='SPK', code='SPK', names='سماعات التلفزيون tv speakers',
   blurb='ناحية ساكتة وشرشرة.'),
 'tv-wifi-module': dict(en='WIFI', code='WIFI', names='موديول واي فاي التلفزيون wifi module',
   blurb='الواي فاي مش بيفتح والقطع.'),
 'tv-led-driver': dict(en='LED DRV', code='LED DRV', names='درايفر إضاءة التلفزيون led driver',
   blurb='صوت من غير صورة وحماية الإضاءة.'),
 'tv-usb-port': dict(en='USB', code='USB', names='منفذ usb تلفزيون',
   blurb='الفلاشة مش بتتعرف.'),
 'tv-power-socket': dict(en='INLET', code='INLET', names='مقبس الكهرباء inlet',
   blurb='مفيش كهربا وفصل مع الحركة.'),
 'tv-av-ports': dict(en='AV', code='AV', names='منافذ av component تلفزيون',
   blurb='مفيش صورة على AV وصوت ناحية.'),
 'antenna-socket': dict(en='RF IN', code='RF IN', names='مقبس الهوائي antenna socket',
   blurb='نواة مكسورة وإشارة ضعيفة.'),
}

RELATED = {
 'resistor': [('resistor-smd', 'نفس الوظيفة بحجم أصغر وكود أرقام بدل الألوان.'),
              ('potentiometer', 'مقاومة بتتغير باللف، مش بقيمة ثابتة.'),
              ('capacitor-ceramic', 'بيتقاس بنفس الأفوميتر، وبيتلخبط معاها في الشكل.'),
              ('battery', 'أول حاجة تتشك فيها لما الجهاز يفصل تحت الحمل.')],
 'resistor-smd': [('resistor', 'القاعدة نفسها، بس القيمة بتتقرا من الألوان.'),
                  ('capacitor-ceramic', 'نفس المقاسات ونفس الشكل تقريبًا.'),
                  ('inductor', 'مقاومته بالتيار المستمر قريبة من الصفر — متخلطهمش.')],
 'potentiometer': [('resistor', 'القيمة الثابتة اللي البوتنشيومتر بيعمل زيها.'),
                   ('resistor-smd', 'الترايمر على البوردات الحديثة بقى SMD صغير.')],
 'capacitor-ceramic': [('capacitor-electrolytic', 'سعة أكبر بكتير، وقطبية لازم تتعرف.'),
                       ('capacitor-tantalum', 'سعة كبيرة في حجم صغير، وشريط بيعلّم الموجب.'),
                       ('inductor', 'مع المكثف بيعملوا فلتر الباور.'),
                       ('resistor-smd', 'نفس الشكل ونفس الكود في المقاسات الصغيرة.')],
 'capacitor-electrolytic': [('capacitor-ceramic', 'أسرع وأصغر، وبياخد مكانه في الفلترة القريبة.'),
                            ('capacitor-tantalum', 'قطبيته معكوسة في العلامة — أخطر غلطة.'),
                            ('transformer', 'فلتر الخرج بعد التوحيد بيقعد جنبه.')],
 'capacitor-tantalum': [('capacitor-ceramic', 'أرخص وأصغر، وبيتحط مكانه في كتير من المسارات.'),
                        ('capacitor-electrolytic', 'العلامة بتعلّم السالب عنده، والموجب عند التانتالوم.')],
 'inductor': [('transformer', 'ملفين على نفس القلب بدل ملف واحد.'),
              ('capacitor-ceramic', 'الاتنين بيعملوا فلتر الباور مع بعض.'),
              ('resistor-smd', 'مقاومة DC قريبة من الصفر، فالشكل بيلخبط.')],
 'transformer': [('inductor', 'المحول ملفين، والملف ملف واحد.'),
                 ('capacitor-electrolytic', 'على خرج المحول بعد التوحيد.')],
 'diode': [('diode-schottky', 'نفس الوظيفة بهبوط جهد أقل وسرعة أعلى.'),
           ('diode-zener', 'بيشتغل في الاتجاه العكسي على جهد محدد.'),
           ('led', 'دايود بيطلّع نور بدل ما يسخن.'),
           ('resistor', 'مقاومة على التوالي مع الدايود هي اللي بتحدد التيار.')],
 'diode-schottky': [('diode', 'الدايود العادي: هبوط 0.6V وسرعة أقل.'),
                    ('diode-zener', 'الاتنين في مسار الباور، لكن الزينر بيحدد جهد.'),
                    ('capacitor-electrolytic', 'بيقع معاه في دايرة التوحيد والفلترة.'),
                    ('inductor', 'في محولات الباور، الشوتكي هو اللي بيفرغ طاقة الملف.')],
 'diode-zener': [('diode', 'الزينر بيتقاس عكسي، والدايود العادي أمامي.'),
                 ('diode-schottky', 'شكل قريب وجهد أمامي مختلف — متخلطهمش.'),
                 ('resistor', 'مقاومة السلسلة هي اللي بتحمي الزينر من الحرق.')],
 'led': [('diode', 'نفس الاتجاه، بس بجهد أمامي أعلى وبيطلّع نور.'),
         ('resistor', 'من غير مقاومة تحديد تيار، الليد بيحرق نفسه.'),
         ('transistor-bjt', 'الترانزستور هو اللي بيشغّل الليد في دوائر الإضاءة.')],
 'transistor-bjt': [('mosfet', 'نفس فكرة المفتاح، لكن بيتحكم بجهد مش بتيار.'),
                    ('resistor', 'مقاومة القاعدة هي اللي بتحدد تيار التشغيل.'),
                    ('led', 'أشهر حمل بيشتغل بالترانزستور.')],
 'mosfet': [('transistor-bjt', 'الترانزستور العادي بديله في الإشارات الصغيرة.'),
            ('ic', 'الموسفت بيقعد جنب الآيسي في دوائر الباور.'),
            ('inductor', 'مفتاح الموسفت هو اللي بيدير طاقة الملف في محول الباور.')],
 'ic': [('pmic', 'آيسي باور: نفس الشكل، ووظيفة محددة في التغذية.'),
        ('mosfet', 'مفاتيح الباور اللي بتغذي الآيسي.'),
        ('capacitor-ceramic', 'مكثفات الفصل حواليه هي اللي بتحافظ على استقراره.')],
 'pmic': [('ic', 'الآيسي العادي: منطق وإشارة، مش إدارة باور.'),
          ('battery', 'خط البطارية هو أول حاجة يتشك فيها في عطل الشحن.'),
          ('capacitor-ceramic', 'مكثفات الخط بتخفف التموج قبل الآيسي وبعده.'),
          ('inductor', 'في محولات الرفع والخفض اللي الآيسي بيديرها.')],
 'fuse': [('battery', 'خط البطارية أول خط بيتحمي بفيوز.'),
          ('connector', 'كونكتور شاحن بيعمل شورت بيحرق الفيوز اللي قبله.'),
          ('resistor', 'مقاومة 0Ω شكلها فيوز، ومينفعش تتحط مكانه.')],
 'connector': [('display', 'كونكتور الشاشة أول كونكتور بيتفك ويتكسر.'),
               ('camera', 'كونكتور الكاميرا صغير جدًا وحساس للكبس.'),
               ('fuse', 'كونكتور شاحن بايظ بيسحب تيار ويحرق الفيوز.'),
               ('battery', 'كونكتور البطارية أول حاجة بتتفصل قبل أي شغل.')],
 'crystal': [('ic', 'الكريستالة بتغذي الآيسي بالساعة، ومن غيرها مش بيقلع.'),
             ('pmic', 'مذبذب الباور جزء من دايرة التغذية.'),
             ('capacitor-ceramic', 'مكثفات الرنين بتقعد جنب الكريستالة وبتحدد ترددها.')],
 'speaker': [('earpiece', 'سماعة المكالمة: أصغر، ومقاومتها أعلى.'),
             ('vibrator', 'نفس شكل البودي تقريبًا، لكن بموتور مش غشاء.'),
             ('connector', 'كونكتور سماعة مهزوز بيدي نفس أعراض السماعة الميتة.'),
             ('ic', 'الآمب أو الكودك هو اللي بيغذي السماعة.')],
 'earpiece': [('speaker', 'السماعة الخارجية: أكبر، ومقاومتها أقل.'),
              ('vibrator', 'بيتقعد في نفس المنطقة، وبيتلخبط معاها في الفك.'),
              ('microphone', 'الاتنين على نفس مسار الصوت في المكالمة.')],
 'microphone': [('speaker', 'المايك بيدخّل الصوت والسماعة بتطلّعه.'),
                ('earpiece', 'نفس مسار المكالمة، وعطلهم بيتلخبط في التشخيص.'),
                ('connector', 'كونكتور فليكس مهزوز بيدي صوت متقطع في المكالمة.')],
 'vibrator': [('speaker', 'شكل قريب، ووظيفة مختلفة تمامًا.'),
              ('ic', 'الدرايفر اللي بيشغل الهزاز بيقعد جنب الآيسيهات.'),
              ('battery', 'موتور مقصور بيفضّي البطارية من غير ما تحس.')],
 'antenna': [('connector', 'كونكتور فليكس مهزوز بيقطع مسار الأنتينا.'),
             ('ic', 'الـPA والفلاتر بيغذوا الأنتينا، وعطلهم بيبان زي عطلها.'),
             ('battery', 'NFC كتير بيلزق على البطارية أو جنبها.')],
 'charging-port': [('pmic', 'منفذ سليم ومفيش شحن = الشك في آيسي الشحن.'),
                   ('battery', 'بطارية ميتة بتدي نفس أعراض المنفذ.'),
                   ('fuse', 'فيوز مفتوح على خط الشحن بيقطع التيار قبل المنفذ.'),
                   ('connector', 'نفس فكرة الكونكتور: نقطة وصل بتتعرض للشد.')],
 'sim-reader': [('connector', 'نفس فكرة الكونكتور: نقاط تلامس صغيرة.'),
                ('antenna', '«مفيش خدمة» مع شريحة متعرفة = أنتينا أو فلتر.'),
                ('rf-filter', 'مسار الشبكة بيمشي من الشريحة للفلتر للأنتينا.')],
 'fingerprint': [('display', 'البصمة تحت الشاشة بتعتمد على الشاشة نفسها.'),
                 ('touch', 'الفليكس والكونكتور بيتشاركوا في نفس المنطقة.'),
                 ('buttons-flex', 'زرار الباور فيه بصمة في أجهزة كتير.')],
 'proximity-sensor': [('earpiece', 'بيتقعد جنب سماعة المكالمات في نفس المنطقة.'),
                      ('display', 'فتحة الحساس جزء من الزجاج والشاشة.'),
                      ('touch', 'أي شغل في منطقة الشاشة بيأثر على الحساس.')],
 'buttons-flex': [('charging-port', 'بعض الموديلات بتشيل الأزرار والشحن في فليكس واحد.'),
                  ('connector', 'الكونكتور اللي الفليكس بيتوصل بيه.'),
                  ('fingerprint', 'زرار الباور اللي فيه بصمة بيشيل الحساس كمان.')],
 'codec': [('speaker', 'الكودك بيغذي السماعة، والاتنين بيدّوا نفس العَرَض.'),
           ('microphone', 'مسار المايك بيبدأ من الكودك.'),
           ('earpiece', 'مسار مستقل من نفس الكودك.'),
           ('ic', 'الكودك آيسي متخصص، ونفس منهج الاختبار.')],
 'wireless-coil': [('battery', 'البطارية والملف بيتشاركوا نفس المساحة.'),
                   ('pmic', 'آيسي الشحن اللاسلكي بيكمل شغل آيسي الشحن.'),
                   ('inductor', 'نفس مبدأ الملف، لكن بغرض نقل الطاقة.')],
 'rf-filter': [('antenna', 'الفلتر بيقعد بين الـPA والأنتينا.'),
               ('sim-reader', 'مسار الشبكة بيبدأ من الشريحة.'),
               ('ic', 'الـPA آيسي، والفلتر بيحميه من الانعكاس.')],
 'front-camera': [('camera', 'الكاميرا الخلفية: نفس الفكرة بموديول أكبر.'),
                   ('proximity-sensor', 'نفس المنطقة في أعلى الشاشة.'),
                   ('display', 'كاميرا تحت الشاشة بتعتمد على الشاشة.'),
                   ('touch', 'الفليكس والكونكتور بيتشاركوا نفس المسار.')],
 'flash-led': [('led', 'ليد عادي للإشعارات، مش بديل للفلاش.'),
               ('camera', 'الفلاش جزء من مسار الكاميرا.'),
               ('battery', 'بطارية ضعيفة بتوقف الفلاش عند السحب العالي.')],
 'power-amplifier': [('antenna', 'الأنتينا بعد الفلتر، وأرخص وأسهل في الفحص.'),
                     ('rf-filter', 'بين الـPA والأنتينا، وعطله بيبان زي عطله.'),
                     ('sim-reader', 'مسار الشبكة بيبدأ من الشريحة.'),
                     ('ic', 'الـPA آيسي متخصص، ونفس منهج الاختبار.')],
 'touch-controller': [('touch', 'طبقة التاتش اللي الآيسي بيقراها.'),
                      ('display', 'أغلب شكاوى التاتش بتبقى شاشة.'),
                      ('fingerprint', 'آيسي تاني على نفس خط البيانات.')],
 'imu': [('proximity-sensor', 'حساس تاني في نفس المنطقة.'),
         ('hall-sensor', 'حساس مغناطيسي، وعطله بيبان في الخرايط.'),
         ('display', 'دوران الشاشة بيعتمد على الحساس.')],
 'hall-sensor': [('proximity-sensor', 'الاتنين بيطفوا الشاشة، لكن لسبب مختلف.'),
                 ('imu', 'حساس حركة بيقيس محاور الجهاز.'),
                 ('display', 'الغطاء الذكي بيكلم الشاشة مباشرة.')],
 'thermistor': [('battery', 'بيقرا حرارتها، وبطارية سخنة بتدي نفس الرسالة.'),
                ('pmic', 'آيسي الشحن هو اللي بيقرا الثرمستور.'),
                ('charging-port', 'حرارة الشحن بتتقاس في نفس المسار.')],
 'nfc-chip': [('wireless-coil', 'ملف تاني في نفس المنطقة.'),
              ('antenna', 'الاتنين ملفات ومجالات، ووظايفهم مختلفة.'),
              ('battery', 'ملف NFC ملزوق على البطارية في أجهزة كتير.')],
 'tvs-diode': [('fuse', 'الفيوز بيقطع والدايود بيمتص.'),
               ('charging-port', 'الحماية بتقعد جنب المنفذ وبتتحرق معاه.'),
               ('diode', 'دايود عادي، ومينفعش ياخد مكانه.')],
 'varistor': [('tvs-diode', 'حماية أسرع وأصغر على نفس الخط.'),
              ('fuse', 'الفيوز بيقطع، والفاريستور بيسحب.'),
              ('capacitor-electrolytic', 'بيقع معاه في دايرة الدخل.')],
 'polyfuse': [('fuse', 'الفيوز العادي بيقطع مرة واحدة.'),
              ('charging-port', 'بولي فيوز بايظ بيدي شحن بطيء.'),
              ('pmic', 'عطله وعطل البولي فيوز بيتلخبطوا.')],
 'shunt-resistor': [('resistor', 'نفس العيلة، والقيمة بالمللي أوم.'),
                    ('pmic', 'آيسي الشحن هو اللي بيقرا الشنت.'),
                    ('battery', 'قياس نسبة البطارية بيعتمد عليه.')],
 'eeprom': [('display', 'بيانات الشاشة متخزنة فيه في أجهزة كتير.'),
            ('fingerprint', 'مفتاح البصمة بيتخزن في ذاكرة منفصلة.'),
            ('ic', 'آيسي متخصص، ونفس منهج الاختبار.')],
 'emmc': [('soc', 'الاتنين بيدّوا لوجو، والفرق في السحب.'),
          ('pmic', 'خط تغذية ناقص بيمنع الإقلاع.'),
          ('battery', 'بطارية ضعيفة بتوقف الإقلاع.')],
 'soc': [('emmc', 'الذاكرة بتتفحص قبل الحكم على المعالج.'),
         ('pmic', 'خطوط التغذية هي اللي بتشغله.'),
         ('ic', 'نفس العلبة ونفس منهج الاختبار.')],
 'wifi-chip': [('antenna', 'أنتينا الواي فاي بتتفحص الأول.'),
               ('crystal', 'المذبذب جنبه، ومن غيره مش بيقلع.'),
               ('power-amplifier', 'الاتنين في مسار الشبكة.')],
 'magnetometer': [('hall-sensor', 'حساس مغناطيسي تاني بوظيفة مختلفة.'),
                  ('imu', 'بيشتغل معاه لتثبيت الاتجاه.'),
                  ('speaker', 'السماعة بتلوّث قراءته لو قريبة.')],
 'supercapacitor': [('flash-led', 'بيغذي نبضة الفلاش.'),
                    ('capacitor-electrolytic', 'نفس العيلة بسعة أكبر بكتير.'),
                    ('battery', 'ضعف الفلاش مش دايمًا مكثف.')],
 'ferrite-bead': [('inductor', 'نفس الفكرة في مسارات الباور.'),
                  ('resistor', 'نفس الشكل وقيمة مختلفة.'),
                  ('fuse', 'بيفصل نهائي، والفرايت بيد بيفضل موصل.')],
 'display-ic': [('display', 'الشاشة نفسها، والفرق بين عطلها وعطل الآيسي.'),
                ('touch-controller', 'آيسي تاني على نفس الشاشة.'),
                ('ic', 'نفس منهج الاختبار.')],
 'main-flex': [('charging-flex', 'فليكس منفصل للشحن في أجهزة كتير.'),
               ('buttons-flex', 'أزرار على فليكس، وممكن تكون على الفليكس الرئيسي.'),
               ('connector', 'الكونكتورات اللي الفليكس بيتوصل بيها.')],
 'charging-flex': [('charging-port', 'المنفذ الملحوم في الأجهزة التانية.'),
                   ('pmic', 'فليكس سليم ومفيش شحن = آيسي.'),
                   ('main-flex', 'الفليكس الرئيسي اللي بيوصله.')],
 'sim-tray': [('sim-reader', 'القاري اللي تحت الدرج.'),
              ('antenna', '«مفيش خدمة» مش دايمًا درج.'),
              ('connector', 'الدرج جزء من مجموعة الكونكتورات.')],
 'audio-jack': [('codec', 'مسار الصوت بيبدأ منه.'),
                ('speaker', 'السماعة الداخلية، والتحويل بينها وبين الجاك.'),
                ('microphone', 'مايك السماعة على نفس الجاك.')],
 'ldo-regulator': [('pmic', 'اللي بيوزّع الخطوط ويغذي المنظم.'),
                   ('capacitor-ceramic', 'مكثف الخرج، ومن غيره المنظم بيترعش.'),
                   ('buck-converter', 'نفس الوظيفة بكفاءة أعلى.'),
                   ('shunt-resistor', 'مقاومة القياس على نفس الخط.')],
 'buck-converter': [('inductor', 'الملف هو قلب الباك.'),
                    ('pmic', 'جواه باكات كتير لنفس الوظيفة.'),
                    ('ldo-regulator', 'بينزّل الجهد بس من غير ملف.'),
                    ('capacitor-ceramic', 'مكثفات الدخل والخرج.')],
 'boost-converter': [('inductor', 'الملف اللي بيخزن الطاقة كل نبضة.'),
                     ('backlight-ic', 'فيه بوست جوه للإضاءة.'),
                     ('diode-schottky', 'دايود الخرج، وأشهر عطل حوالين البوست.'),
                     ('pmic', 'بيوزّع خطوط الجهد العالي.')],
 'rtc': [('crystal', 'الكريستالة 32.768kHz اللي بتغذيه.'),
         ('battery', 'التغذية الاحتياطية اللي بتحفظ الوقت.'),
         ('pmic', 'فيه الـRTC في أجهزة كتير.')],
 'backlight-ic': [('display', 'الشاشة نفسها، والفرق بين عطلها وعطل الإضاءة.'),
                  ('boost-converter', 'نفس فكرة رفع الجهد.'),
                  ('led', 'الليدات اللي الآيسي بيغذيها.')],
 'antenna-switch': [('antenna', 'الهوائي اللي بيتوزّع عليه.'),
                    ('rf-filter', 'فلتر الباند على نفس المسار.'),
                    ('power-amplifier', 'ضعف الإرسال بس مع استقبال سليم.')],
 'thermal-pad': [('soc', 'أكتر حاجة بتسخن ومحتاجة التبريد.'),
                 ('graphite-sheet', 'بينشر الحرارة أفقيًا، والباكد بينقلها رأسيًا.'),
                 ('pmic', 'سخونة الشحن بتحتاج تبريد كمان.')],
 'graphite-sheet': [('thermal-pad', 'التوصيل الرأسي مقابل النشر الأفقي.'),
                    ('battery', 'حرارة الشحن اللي بيوزّعها.'),
                    ('display', 'حماية الإضاءة من السخونة.')],
 'charging-ic': [('charging-port', 'المنفذ قبل الآيسي، وبيتفحص الأول.'),
                 ('battery', 'بطارية تعبانة بتمنع الشحن.'),
                 ('usb-protection', 'الحماية اللي بتقعد قبله في المسار.'),
                 ('pmic', 'فيه الشاحن في أجهزة كتير.')],
 'gauge-ic': [('shunt-resistor', 'مقاومة القياس اللي بيعتمد عليها.'),
              ('battery', 'خلية تعبانة بتدي نفس الأعراض.'),
              ('charging-ic', 'مشكلة الشحن مش العدّ.')],
 'usb-protection': [('charging-port', 'أطراف مهترية بتدي نفس العَرَض.'),
                    ('charging-ic', 'بيتحرق معاه في الأعطال العنيفة.'),
                    ('tvs-diode', 'حماية من النبضات على نفس الخط.'),
                    ('fuse', 'بيقفل نهائي بدل ما يقطع ويرجع.')],
 'emi-shield': [('antenna', 'ضعف الإشارة سببه الهوائي غالبًا.'),
                ('wifi-chip', 'عطلها بيدي نفس العَرَض.'),
                ('thermal-pad', 'بيتشال مع الغطاء وبيتنسى.')],
 'speaker-mesh': [('speaker', 'الغشاء والملف جوه السماعة.'),
                  ('earpiece', 'نفس فكرة الشبكة في سماعة الأذن.'),
                  ('codec', 'لو الصوت ضعيف في السماعة والجاك مع بعض.'),
                  ('microphone', 'فتحة المايك بتنسد بنفس الطريقة.')],
 'ir-blaster': [('proximity-sensor', 'في نفس المنطقة وشكله قريب.'),
                ('front-camera', 'الفتحة المجاورة على نفس الزجاج.'),
                ('led', 'نفس فكرة الليد بس بطول موجي مختلف.')],
 'barometer': [('proximity-sensor', 'شكله قريب بس شغال بالأشعة.'),
               ('microphone', 'فتحة صغيرة برضه، بس مشكلة صوت.'),
               ('imu', 'بيحسب الخطوات كمان.')],
 'oca-adhesive': [('display', 'الشاشة نفسها، والفرق بين بقعها وبقع اللاصق.'),
                  ('touch', 'طبقة اللمس اللي تحت الزجاج.'),
                  ('touch-controller', 'لو اللمس بايظ بعد اللزق.')],
 'sub-board': [('charging-port', 'المنفذ اللي عليها في أجهزة كتير.'),
               ('charging-flex', 'بديل البوردة الفرعية في أجهزة تانية.'),
               ('connector', 'الكونكتور اللي بيربطها بالرئيسية.'),
               ('microphone', 'المايك اللي عليها.')],
 'mid-frame': [('frame-adhesive', 'اللي بيثبت الشاشة عليه.'),
               ('display', 'الشاشة اللي بتتكسر لو الشاسيه ملوي.'),
               ('antenna', 'ملامسات الهوائي على الشاسيه.'),
               ('thermal-pad', 'بيتحط بين البوردة والشاسيه.')],
 'light-sensor': [('proximity-sensor', 'مدمج معاه في علبة واحدة أحيانًا.'),
                  ('display-ic', 'بيتحكم في السطوع كمان.'),
                  ('display', 'شاشة بفتحة غلط بتخلي القراءة غلط.')],
 'camera-lens': [('front-camera', 'نفس الفكرة في الكاميرا الأمامية.'),
                 ('camera', 'السنسور اللي ورا العدسة.'),
                 ('flash-led', 'الإضاءة المساعدة في الصور الضلمة.')],
 'battery-connector': [('battery', 'الخلية نفسها، والفرق في الهبوط تحت الحمل.'),
                       ('gauge-ic', 'طرف القياس أو الحساس.'),
                       ('fuse', 'بيقفل الخط تمامًا.'),
                       ('charging-ic', 'بيشحن أو لأ، والكونكتور بيأثر على التشغيل.')],
 'audio-amplifier': [('speaker', 'الحمل اللي بيكبره الأمب.'),
                     ('codec', 'مصدر الإشارة قبل التكبير.'),
                     ('earpiece', 'ليها أمب تاني في أجهزة كتير.'),
                     ('speaker-mesh', 'صوت مكتوم مش ساكت.')],
 'gps-chip': [('antenna', 'هوائي GPS اللي بيتفحص الأول.'),
              ('wifi-chip', 'مدمجة معاه في أجهزة كتير.'),
              ('emi-shield', 'غطاء مش ملحوم بيشوش على المسار.'),
              ('crystal', 'المذبذب المرجعي جنبه.')],
 'frame-adhesive': [('oca-adhesive', 'اللاصق الداخلي البصري.'),
                    ('mid-frame', 'السطح اللي بيتلزق عليه.'),
                    ('display', 'الشاشة اللي بتتثبت بيه.')],
 'tof-sensor': [('camera', 'الفوكس والبورتريه اللي بيعتمدوا عليه.'),
                ('proximity-sensor', 'في نفس المنطقة، ووظيفته مختلفة.'),
                ('light-sensor', 'حساس تاني على وش الجهاز.'),
                ('camera-lens', 'زجاج الكاميرا المتشرخ بيشتت الشعاع.')],
 'nfc-antenna': [('nfc-chip', 'آيسي القراءة اللي بيغذيه.'),
                 ('wireless-coil', 'كويل تاني في نفس المنطقة بوظيفة مختلفة.'),
                 ('back-cover', 'الغطاء اللي فيه الكويل.')],
 'wireless-charging-ic': [('wireless-coil', 'الكويل اللي بيدخله المتردد.'),
                          ('charging-ic', 'مسار الشحن السلكي.'),
                          ('battery', 'بطارية بترفض الشحن السريع.'),
                          ('thermal-pad', 'الحرارة في الشحن اللاسلكي.')],
 'led-driver': [('flash-led', 'الليد اللي بينبض.'),
                ('supercapacitor', 'مكثف النبضة في بعض الأجهزة.'),
                ('backlight-ic', 'بيغذي إضاءة الشاشة مش الفلاش.'),
                ('battery', 'بطارية ضعيفة بترفض الفلاش.')],
 'motor-driver': [('vibrator', 'الموتور اللي بيغذيه.'),
                  ('pmic', 'خط التغذية بتاعه.'),
                  ('soc', 'بييدي إشارة النبضة.')],
 'buzzer': [('speaker', 'بتطلّع الميديا، والبازر الرنين.'),
            ('codec', 'مسار الصوت كله بيمر منه.'),
            ('speaker-mesh', 'انسداد الشبكة بيقلل الصوت مش بيوقفه.')],
 'front-glass': [('display', 'الشاشة اللي تحت الزجاج.'),
                 ('touch', 'طبقة اللمس اللي بينهم.'),
                 ('oca-adhesive', 'المادة اللي بتلزق الاتنين.'),
                 ('frame-adhesive', 'لاصق الإطار بعد اللامينيشن.')],
 'back-cover': [('nfc-antenna', 'الكويل اللي جواه.'),
                ('wireless-coil', 'كويل الشحن اللاسلكي في الأغطية الداعمة.'),
                ('frame-adhesive', 'اللي بيمنع المية من الحواف.'),
                ('camera-lens', 'زجاج الكاميرا جزء من الغطاء أحيانًا.')],
 'memory-card-reader': [('sim-reader', 'منفذ تاني في نفس المكان.'),
                        ('sub-board', 'المنفذ عليها في أجهزة كتير.'),
                        ('connector', 'نفس فكرة الكونكتورات.'),
                        ('emmc', 'التخزين الداخلي، والفرق بينه وبين الكارت.')],
 'sim-switch': [('sim-reader', 'الملامس الميكانيكية اللي بتتفحص الأول.'),
                ('sim-tray', 'الدرج المكسور بيدي نفس العَرَض.'),
                ('esim-chip', 'الشريحة المدمجة على نفس الخطوط.'),
                ('pmic', 'بيغذي خطوط الشريحة.')],
 'pwm-controller': [('backlight-ic', 'بيتحكم في تيار الليد.'),
                    ('motor-driver', 'بيكبّر النبضة للموتور.'),
                    ('pmic', 'فيه متحكمات نبضات جواه.'),
                    ('ldo-regulator', 'تنظيم جهد مش نبضات.')],
 'antenna-cable': [('antenna', 'اللي الكابل بيوصله.'),
                   ('antenna-switch', 'بيوزّع الإشارة على الباندات.'),
                   ('power-amplifier', 'ضعف الإرسال بس مع استقبال سليم.')],
 'ois-module': [('camera', 'الموديول اللي فيه التثبيت.'),
                ('camera-lens', 'العدسة اللي بتتحرك.'),
                ('mid-frame', 'شاسيه ملوي بيخلي الصورة مايلة.')],
 'heart-rate-sensor': [('light-sensor', 'حساس تاني على وش الجهاز.'),
                       ('back-cover', 'نافذة الحساس جواه.'),
                       ('proximity-sensor', 'نفس فكرة النافذة الضوئية.')],
 'esim-chip': [('sim-reader', 'الشريحة العادية في الدرج.'),
               ('sim-switch', 'بيوزّع الخطوط على الشريحتين.'),
               ('pmic', 'بيغذي خطوط الشريحة.')],
 'filter-glass': [('camera-lens', 'العدسة الخارجية، والفرق في الأعراض.'),
                  ('camera', 'السنسور اللي تحت الفلتر.'),
                  ('back-cover', 'زجاج الكاميرا الخارجي.')],
 'pogo-pin': [('charging-port', 'المنفذ التقليدي، وبيتفحص في نفس الحالة.'),
              ('charging-ic', 'الشحن نفسه، لو الملامس سليمة.'),
              ('usb-protection', 'بتضرب مع عكس القطبية.')],
 'antenna-spring-contact': [('antenna', 'المسار اللي الملامس بيوصله.'),
                            ('antenna-cable', 'بديل الملامس في أجهزة تانية.'),
                            ('emi-shield', 'الغطاء الملحوم بيوصل الأرضي.'),
                            ('mid-frame', 'الشاسيه اللي عليه مسار الهوائي.')],
 'notification-led': [('led', 'ليد الإضاءة والفلاش.'),
                      ('light-sensor', 'في نفس المنطقة أحيانًا.'),
                      ('pwm-controller', 'بيتحكم في شدة الإضاءة.')],
 'heatsink': [('thermal-pad', 'بيوصل الحرارة بين الآيسي والمشتت.'),
              ('graphite-sheet', 'مشتت رقيق في الأجهزة الرفيعة.'),
              ('soc', 'أكتر حاجة محتاجة تبريد.'),
              ('mid-frame', 'بيمتص جزء من الحرارة.')],
 'display-flex': [('display', 'الشاشة اللي بيغذيها.'),
                  ('display-ic', 'لو الفليكس سليم والشاشة سودة.'),
                  ('main-flex', 'الفليكس الرئيسي اللي بيوصله.'),
                  ('touch-controller', 'مسارات اللمس في نفس الفليكس.')],
 'battery-flex': [('battery-connector', 'نفس الوظيفة بكونكتور مباشر.'),
                  ('battery', 'الخلية نفسها.'),
                  ('gauge-ic', 'خط الحساس بيروح له.'),
                  ('main-flex', 'بيمر فيه مسار البطارية.')],
 'periscope-lens': [('camera-lens', 'العدسة الأساسية، والفرق في الأعراض.'),
                    ('ois-module', 'التثبيت جوه الموديول.'),
                    ('filter-glass', 'الفلتر اللي بيغير الألوان.'),
                    ('camera', 'السنسور اللي بيجمع عليه.')],
 'ultrasonic-fingerprint': [('fingerprint', 'البصمة الكاباسيتيف، وأعراضها مختلفة.'),
                            ('display', 'الشاشة اللي فوق الحساس.'),
                            ('oca-adhesive', 'سماكة اللاصق بتأثر على القراءة.'),
                            ('touch-controller', 'آيسي اللمس في نفس المنطقة.')],
 'speaker-box': [('speaker', 'القطعة اللي جوه العلبة.'),
                 ('speaker-mesh', 'الشبكة الخارجية والجلدة.'),
                 ('audio-amplifier', 'الصوت ضعيف في ناحية واحدة بس.'),
                 ('earpiece', 'علبة أصغر لسماعة الأذن.')],
 'usb-switch': [('charging-port', 'أهم سبب لمشاكل البيانات.'),
                ('usb-protection', 'بيقعد قبله في المسار.'),
                ('esd-array', 'بتحمي خطوط البيانات.'),
                ('codec', 'في الأجهزة اللي بتطلع صوت من USB-C.')],
 'esd-array': [('tvs-diode', 'حماية لخط واحد.'),
               ('usb-protection', 'بتقفل الخط بالكامل.'),
               ('usb-switch', 'خطوط البيانات اللي بتحميها.'),
               ('charging-port', 'المنفذ اللي جنبها.')],
 'uwb-chip': [('wifi-chip', 'تحديد تقريبي بدقة أقل.'),
              ('nfc-antenna', 'في نفس المنطقة ووظيفتها مختلفة.'),
              ('emi-shield', 'الغطاء المعدني بيحجب UWB.'),
              ('antenna-spring-contact', 'ملامس الهوائي بتاعتها.')],
 'flicker-sensor': [('light-sensor', 'بيقيس السطوع مش الوميض.'),
                    ('camera', 'عطل السنسور بيدي شرايط ثابتة.'),
                    ('display-ic', 'إضاءة الشاشة مش علاقة بالحساس.')],
 'display-connector': [('display-flex', 'الفليكس اللي بيدخل فيه.'),
                       ('display-ic', 'لو الكونكتور سليم والشاشة مطفية.'),
                       ('main-flex', 'الفليكس الرئيسي اللي بيوصله.'),
                       ('touch-controller', 'كونكتور اللمس.')],
 'tactile-switch': [('buttons-flex', 'زرار على فليكس بدل البوردة.'),
                    ('pmic', 'خط الباور اللي الزرار بيقفله.'),
                    ('battery', 'فصل الجهاز لوحده مش زرار باور.')],
 'color-sensor': [('light-sensor', 'بيقيس السطوع مش اللون.'),
                  ('camera', 'توازن اللون الأبيض جوه الكاميرا.'),
                  ('filter-glass', 'بيغيّر الألوان في كل الصور.')],
 'op-amp': [('shunt-resistor', 'مقاومة القياس اللي بيقرا عليها.'),
            ('gauge-ic', 'بيستخدم نفس فكرة القياس.'),
            ('microphone', 'مكبر إشارة المايك.'),
            ('ic', 'نفس منهج الاختبار.')],
 'level-shifter': [('ic', 'نفس منهج الاختبار.'),
                   ('eeprom', 'بيشتغل على خط I2C محول.'),
                   ('pmic', 'بيغذي الجانبين.'),
                   ('connector', 'طرف مقلوع بيدي نفس الأعراض.')],
 'dac': [('codec', 'بيجمع DAC وADC ومكبر المايك.'),
         ('audio-amplifier', 'بيكبّر خرج الـDAC.'),
         ('speaker', 'ملف محروق بيدي صوت ضعيف.'),
         ('earpiece', 'سماعة الأذن على نفس الخرج.')],
 'voltage-detector': [('pmic', 'لو خط التغذية نفسه مش مستقر.'),
                      ('tactile-switch', 'زرار عالق بيدي ريست متكرر.'),
                      ('battery', 'بطارية بتهبط تحت الحمل.'),
                      ('ldo-regulator', 'خط التغذية اللي بيتراقب.')],
 'balun': [('rf-filter', 'على نفس المسار ووظيفته الفلترة.'),
           ('antenna-switch', 'بيوزّع الإشارة على الباندات.'),
           ('antenna-cable', 'شرخ فيه بيدي إشارة ضعيفة.'),
           ('wifi-chip', 'الشريحة اللي بتغذي المسار.')],
 'oscillator': [('crystal', 'محتاجة أطراف من المعالج.'),
               ('rtc', 'بيستخدم مذبذب 32.768kHz.'),
               ('pmic', 'خط تغذية ناقص بيمنع الإقلاع.'),
               ('emmc', 'لوجو بدون إقلاع، والفرق في السحب.')],
 'thermal-paste': [('thermal-pad', 'للفراغات الأكبر.'),
                   ('heatsink', 'القطعة اللي بتوزع الحرارة.'),
                   ('graphite-sheet', 'ناشر حرارة أفقي رقيق.'),
                   ('soc', 'أكتر حاجة محتاجة المعجون.')],
 'fan': [('heatsink', 'المشتت اللي المروحة بتبرد عليه.'),
         ('thermal-paste', 'ناشف = حرارة مهما اشتغلت المروحة.'),
         ('battery', 'بطارية سخنة بترتفع حرارة الجهاز.'),
         ('pmic', 'بيغذي المروحة.')],
 'antenna-tuner': [('antenna-switch', 'بيوزّع الإشارة على المخارج.'),
                   ('antenna-spring-contact', 'ملامس الهوائي بتتفحص الأول.'),
                   ('power-amplifier', 'ضعف الإرسال بس مع استقبال سليم.'),
                   ('rf-filter', 'على نفس المسار.')],
 'charge-pump': [('boost-converter', 'بيرفع الجهد بملف.'),
                 ('buck-converter', 'بينزّل الجهد.'),
                 ('capacitor-ceramic', 'المكثفات هي قلب المضخة.'),
                 ('ldo-regulator', 'تنظيم خطي من غير سويتشنج.')],
 'comparator': [('op-amp', 'نفس الشكل ووظيفة مختلفة.'),
                ('voltage-detector', 'بيراقب خط تغذية ويعمل ريست.'),
                ('shunt-resistor', 'لو اتغيرت القراءة بتغلط.'),
                ('thermistor', 'بيغذي المقارن بإشارة حرارة.')],
 'multiplexer': [('level-shifter', 'بيترجم الإشارة بعد المالتيبلكسر.'),
                 ('proximity-sensor', 'حساس من مجموعة على نفس الخط.'),
                 ('light-sensor', 'حساس تاني على نفس الخط.'),
                 ('connector', 'طرف مقلوع بيدي نفس العَرَض.')],
 'temperature-fuse': [('fuse', 'بيفصل بالتيار مش بالحرارة.'),
                      ('polyfuse', 'بيرجع لوحده بعد ما يبرد.'),
                      ('usb-protection', 'بيقطع إلكترونيًا ويرجع.'),
                      ('battery', 'سخونة البطارية هي اللي بتفصله.')],
 'light-guide': [('notification-led', 'مصدر الضوء نفسه.'),
                 ('display', 'فتحة غلط في زجاج بديل بتحبس الضوء.'),
                 ('back-cover', 'فيه نافذة للضوء في أجهزة كتير.')],
 'camera-glass': [('camera-lens', 'العدسة جوه الموديول.'),
                  ('filter-glass', 'بيغيّر الألوان كلها.'),
                  ('back-cover', 'الزجاج جزء منه في أجهزة كتير.'),
                  ('periscope-lens', 'زجاج الكاميرا بيدخل في مسار الضوء.')],
 'microphone-port': [('microphone', 'القطعة اللي بتحوّل الصوت.'),
                     ('speaker-mesh', 'نفس فكرة الانسداد للسماعة.'),
                     ('codec', 'لو مفيش صوت في المايك والسماعة مع بعض.'),
                     ('speaker-box', 'الغرفة الصوتية والجلدة.')],
 'adc': [('op-amp', 'بيجهّز الإشارة قبل الـADC.'),
         ('thermistor', 'حساس حرارة بيروح للـADC.'),
         ('shunt-resistor', 'قياس التيار عن طريق ADC.'),
         ('soc', 'فيه ADC داخلي في أجهزة كتير.')],
 'shift-register': [('multiplexer', 'بيختار قنوات مش بيوسّع مخارج.'),
                    ('led', 'المخارج اللي بيتحكم فيها.'),
                    ('level-shifter', 'بيترجم الإشارة قبل المسجل.'),
                    ('tactile-switch', 'أزرار كتير على نفس الخط.')],
 'buck-boost-converter': [('buck-converter', 'بينزّل بس.'),
                          ('boost-converter', 'بيرفع بس.'),
                          ('inductor', 'الملف هو قلب المحول.'),
                          ('battery', 'بطارية بتهبط تحت الحمل.')],
 'diplexer': [('rf-filter', 'بيفلتر باند واحد.'),
              ('antenna-switch', 'بيختار مسار حسب الباند.'),
              ('wifi-chip', 'عطلها بيأثر على الترددين.'),
              ('antenna', 'الهوائي المشترك.')],
 'mmwave-antenna': [('antenna', 'الهوائي العادي للباندات الأقل.'),
                    ('back-cover', 'غطاء غير أصلي بيحجب الموجات.'),
                    ('antenna-spring-contact', 'ملامس الضغط.'),
                    ('wifi-chip', 'في أجهزة بتشترك في المسار.')],
 'liquid-damage-indicator': [('fuse', 'بيدوب بالحرارة مش بالمية.'),
                             ('tvs-diode', 'بتضرب مع البلل والشواحن.'),
                             ('frame-adhesive', 'اللي بيمنع المية من الأصل.'),
                             ('battery', 'أخطر حاجة تتأثر بالبلل.')],
 'battery-adhesive': [('battery', 'الخلية اللي بيتثبت بيها.'),
                      ('battery-connector', 'ثباته غير ثبات اللاصق.'),
                      ('frame-adhesive', 'لاصق الشاشة على الشاسيه.'),
                      ('thermal-pad', 'لاصق ناقل للحرارة مش للتثبيت.')],
 'speaker-contact': [('speaker', 'القطعة اللي بتوصلها.'),
                     ('audio-amplifier', 'لو الملامس سليمة والخرج مش موجود.'),
                     ('speaker-mesh', 'صوت مكتوم مش متقطع.'),
                     ('antenna-spring-contact', 'نفس فكرة الملامس الزنبركي.')],
 'reed-switch': [('hall-sensor', 'بيقيس المجال ويطلّع إشارة.'),
                 ('proximity-sensor', 'بيكشف الجسم مش المغناطيس.'),
                 ('back-cover', 'مغناطيس الغطاء جزء منه.'),
                 ('magnetometer', 'بيقرا المجال بدقة أعلى.')],
 'earpiece-mesh': [('earpiece', 'القطعة اللي بتطلّع الصوت.'),
                   ('speaker-mesh', 'نفس الفكرة في السماعة الرئيسية.'),
                   ('microphone-port', 'فتحة قريبة ومشكلتها في الإرسال.'),
                   ('speaker-box', 'الغرفة الصوتية والجلدة.')],
 'sub-antenna': [('antenna', 'الهوائي الرئيسي اللي بيكمّله.'),
                 ('antenna-tuner', 'بيظبط المعايرة.'),
                 ('antenna-cable', 'في الأجهزة اللي بتستخدم كابل.'),
                 ('antenna-spring-contact', 'ملامس التوصيل.')],
 'backlight-diffuser': [('backlight-ic', 'إضاءة مطفية تمامًا.'),
                        ('display', 'بقع جوه الشاشة نفسها.'),
                        ('light-guide', 'لليد الإشعارات مش للشاشة.'),
                        ('oca-adhesive', 'اللاصق البصري فوق الطبقات.')],
 'shield-finger': [('emi-shield', 'الغطاء اللي بيتأرض بالملامس.'),
                   ('antenna-spring-contact', 'بيوصل الإشارة مش الأرضي.'),
                   ('mid-frame', 'جزء من مسار الأرضي.'),
                   ('antenna', 'الأرضي جزء من الهوائي.')],
 'flex-jumper': [('copper-tape', 'لتقوية مسار عريض.'),
                 ('main-flex', 'بديل كامل للمسار في بعض الحالات.'),
                 ('display-flex', 'أشهر مسار بيتقطع في الشاشات.')],
 'copper-tape': [('flex-jumper', 'للمسارات الدقيقة.'),
                 ('graphite-sheet', 'ناشر حرارة ومش موصل زي النحاس.'),
                 ('emi-shield', 'حماية على مستوى الدايرة.'),
                 ('thermal-pad', 'توصيل حراري مش كهربائي.')],
 'vibration-damper': [('ois-module', 'تثبيت إلكتروني جوه الكاميرا.'),
                      ('frame-adhesive', 'بيثبت الشاشة وبيقلل الحركة.'),
                      ('speaker-box', 'الغرفة الصوتية والجلدة.'),
                      ('mid-frame', 'الهيكل اللي الحشوة بتقعد عليه.')],
 'oled-panel': [('display', 'الشاشة LCD بأنواعها.'),
                ('display-ic', 'لو الشاشة سودة تمامًا.'),
                ('backlight-diffuser', 'مش موجود في OLED.'),
                ('touch', 'طبقة اللمس فوق اللوحة.')],
 'battery-tab': [('battery-connector', 'نقطة الوصل على البوردة.'),
                 ('battery-flex', 'نفس الوظيفة في أجهزة تانية.'),
                 ('battery', 'الخلية اللي اللسان خارج منها.'),
                 ('fuse', 'بيقفل الخط تمامًا.')],
 'thermal-via': [('thermal-pad', 'بينقل الحرارة من الآيسي.'),
                 ('heatsink', 'بيوزع الحرارة على مساحة أكبر.'),
                 ('graphite-sheet', 'ناشر أفقي رقيق.'),
                 ('soc', 'أكتر حاجة محتاجة مسارات حرارية.')],
 'sensor-hub': [('imu', 'الحساس نفسه.'),
                ('multiplexer', 'بيوزع الخطوط على الحساسات.'),
                ('soc', 'بيقرا بيانات المجمع.'),
                ('magnetometer', 'حساس تاني على نفس الخط.')],
 'camera-module': [('camera-lens', 'العدسة جزء من الموديول.'),
                   ('camera-glass', 'السطح الخارجي وتغييره أرخص.'),
                   ('ois-module', 'التثبيت جوه الموديول.'),
                   ('front-camera', 'نفس الفكرة في الكاميرا الأمامية.')],
 'gnss-antenna': [('gps-chip', 'الشريحة اللي بتستقبل.'),
                  ('antenna', 'الهوائي الرئيسي.'),
                  ('sub-antenna', 'هوائي تاني بيكمّل التغطية.'),
                  ('barometer', 'بيساعد في الارتفاع مش في الأقمار.')],
 'ir-receiver': [('ir-blaster', 'بيبعت مش بيستقبل.'),
                 ('proximity-sensor', 'بيشتغل بالأشعة للكشف القريب.'),
                 ('light-sensor', 'بيقيس الضوء المحيط.')],
 'audio-jack-flex': [('audio-jack', 'النسخة الملحومة على البوردة.'),
                     ('codec', 'مسار الصوت بيبدأ منه.'),
                     ('main-flex', 'بيمر فيه مسار الصوت.'),
                     ('display-flex', 'نفس فكرة الفليكسات.')],
 'resistor-array': [('resistor', 'مقاومة واحدة بنفس القياس.'),
                    ('diode-array', 'نفس شكل العلبة.'),
                    ('level-shifter', 'فيه مقاومات داخلية أحيانًا.'),
                    ('eeprom', 'بيشتغل على خط محتاج pull-up.')],
 'common-mode-choke': [('ferrite-bead', 'قطعة واحدة على خط واحد.'),
                       ('emi-filter', 'فلتر مدمج على الخط.'),
                       ('usb-protection', 'بيحمي من النبضات.'),
                       ('charging-port', 'طرف مقلوع بيدي نفس العَرَض.')],
 'emi-filter': [('ferrite-bead', 'قطعة واحدة على الخط.'),
                ('common-mode-choke', 'ملفين على خطين.'),
                ('esd-array', 'حماية من النبضات مش تشويش.'),
                ('ferrite-sheet', 'امتصاص بالموجات مش بالفلترة.')],
 'led-backlight': [('backlight-ic', 'بيغذي الشريط.'),
                   ('backlight-diffuser', 'بيوزع الضوء بعد الليدات.'),
                   ('led', 'ليد الإضاءة والفلاش.'),
                   ('display', 'خط أسود جوه الشاشة نفسها.')],
 'battery-protection-ic': [('battery-connector', 'نقطة الوصل على البوردة.'),
                           ('charging-ic', 'لو البطارية سليمة والجهاز مش بيشحن.'),
                           ('voltage-detector', 'بيعمل ريست لو التغذية ناقصة.'),
                           ('battery', 'البطارية كوحدة كاملة.')],
 'diode-array': [('esd-array', 'نفس الشكل ووظيفة حماية.'),
                 ('diode', 'دايود واحد بنفس القياس.'),
                 ('resistor-array', 'نفس شكل العلبة.'),
                 ('tvs-diode', 'حماية من النبضات.')],
 'dual-transistor': [('transistor-bjt', 'ترانزستور واحد في علبة 3 أطراف.'),
                     ('mosfet', 'بيشتغل بجهد على البوابة.'),
                     ('diode-array', 'نفس شكل العلبة.'),
                     ('tactile-switch', 'المفتاح اللي الترانزستور بيشغله.')],
 'ferrite-sheet': [('ferrite-bead', 'قطعة على خط كهربائي.'),
                   ('graphite-sheet', 'ناشر حرارة مش ماص للتشويش.'),
                   ('emi-shield', 'حماية على مستوى الدايرة.'),
                   ('emi-filter', 'فلترة الخط مش امتصاص الموجات.')],
 'dc-jack': [('charging-port', 'منفذ الموبايل، ونفس فكرة الفحص.'),
             ('charging-ic', 'المنفذ سليم ومفيش شحن.'),
             ('battery', 'بطارية ميتة بتمنع الشحن.'),
             ('fuse', 'بيقطع الخط نهائيًا.')],
 'hinge': [('mid-frame', 'الهيكل اللي المفصلة بتتثبت عليه.'),
           ('display-flex', 'كابل الشاشة اللي بيمر جنبها.'),
           ('frame-adhesive', 'تثبيت حواف الغطاء.'),
           ('display', 'الشاشة اللي بتتكسر لو المفصلة تقلت.')],
 'keyboard-membrane': [('tactile-switch', 'زرار ميكانيكي بدل الـmembrane.'),
                       ('display-flex', 'نفس فكرة الفليكسات.'),
                       ('connector', 'الكونكتور اللي الفليكس بيتوصل بيه.'),
                       ('liquid-damage-indicator', 'بيقول إذا كان فيه سائل.')],
 'touchpad': [('keyboard-membrane', 'كونكتور منفصل أو مشترك.'),
              ('battery', 'انتفاخها بيضغط على اللوحة.'),
              ('display-flex', 'نفس نوع الفليكس.'),
              ('connector', 'الكونكتور على البوردة.')],
 'cmos-battery': [('rtc', 'الدايرة اللي بتستخدم البطارية.'),
                  ('battery', 'البطارية الرئيسية.'),
                  ('eeprom', 'إعدادات مخزنة في شريحة.'),
                  ('voltage-detector', 'بيراقب خط التغذية.')],
 'ram-slot': [('emmc', 'تخزين ملحوم مش قابل للتغيير.'),
              ('ssd', 'تخزين منفصل.'),
              ('connector', 'نفس فكرة المنافذ.'),
              ('soc', 'بيتحكم في مسارات الذاكرة.')],
 'ssd': [('emmc', 'تخزين ملحوم في الأجهزة الصغيرة.'),
         ('ram-slot', 'مشكلة إقلاع مش تخزين.'),
         ('thermal-pad', 'باد حراري للقرص.'),
         ('connector', 'المنفذ اللي بيستقبله.')],
 'heat-pipe': [('fan', 'بتسحب الهوا السخن من المشتت.'),
               ('thermal-paste', 'ناشف = حرارة مهما كان الأنبوب سليم.'),
               ('heatsink', 'الزعانف اللي بتتبدد الحرارة.'),
               ('soc', 'مصدر الحرارة.')],
 'smartwatch-battery': [('battery', 'بطارية الموبايل، نفس الكيمياء وحجم مختلف.'),
                        ('wireless-coil', 'كويل الشحن اللاسلكي في الساعة.'),
                        ('battery-protection-ic', 'حماية الخلية الصغيرة.'),
                        ('charging-ic', 'دايرة الشحن في الساعة.')],
 'stylus': [('touch', 'طبقة اللمس اللي القلم بيشتغل عليها.'),
            ('wireless-coil', 'نفس فكرة الشحن اللاسلكي.'),
            ('smartwatch-battery', 'نفس فكرة الخلية الصغيرة.'),
            ('battery', 'خلية ليثيوم بوليمر.')],
 'charger-adapter': [('charging-port', 'المنفذ في الجهاز، وبيتفحص معاه.'),
                     ('charging-ic', 'لو الشاحن بيغذي جهاز تاني طبيعي.'),
                     ('capacitor-electrolytic', 'المكثفات هي أشهر عطل في الشاحن.'),
                     ('fuse', 'أول حاجة تتشيك في الشاحن.')],
 'laptop-battery': [('battery', 'بطارية الموبايل، نفس الفكرة بحجم مختلف.'),
                    ('battery-protection-ic', 'دايرة الحماية جوه الباك.'),
                    ('charger-adapter', 'شاحن ضعيف بيدي نفس العَرَض.'),
                    ('dc-jack', 'لو الجهد مش واصل للبوردة.')],
 'laptop-display': [('edp-cable', 'أرخص حاجة تتغير الأول.'),
                    ('hinge', 'بتقطع الكابل مع الوقت.'),
                    ('display', 'شاشة الموبايل، ونفس منهج الفصل بين البانل والكابل.'),
                    ('backlight-ic', 'لو الصورة موجودة والضوء ناقص.')],
 'edp-cable': [('laptop-display', 'البانل نفسه، وبيتغير بعد الكابل.'),
               ('hinge', 'سبب الشرخ في معظم الحالات.'),
               ('display-flex', 'نفس الفكرة في الموبايل.'),
               ('display-connector', 'المشط اللي الكابل بيدخل فيه.')],
 'usb-port': [('esd-array', 'بتحمي خطوط المنفذ.'),
              ('dc-jack', 'منفذ تاني بوظيفة تغذية.'),
              ('usb-switch', 'بيوجّه الخطوط جوه الجهاز.'),
              ('connector', 'نفس فكرة المنافذ.')],
 'laptop-webcam': [('camera', 'كاميرا الموبايل، نفس فكرة السنسور.'),
                   ('edp-cable', 'في نفس المسار جوه المفصلة.'),
                   ('microphone', 'المايك اللي جنب العدسة.'),
                   ('camera-lens', 'العدسة والسطح الشفاف.')],
 'laptop-speaker': [('speaker', 'سماعة الموبايل، نفس الفكرة.'),
                    ('audio-amplifier', 'لو الاتنين ساكتين.'),
                    ('speaker-box', 'الغرفة الصوتية والجلدة.'),
                    ('speaker-contact', 'الملامس اللي بتوصلها.')],
 'laptop-power-button': [('tactile-switch', 'الزرار نفسه على البوردة.'),
                         ('buttons-flex', 'مجموعة أزرار على فليكس واحد.'),
                         ('battery', 'فصل الجهاز لوحده مش زرار باور.'),
                         ('voltage-detector', 'خط الريست اللي الزرار بيأثر فيه.')],
 'smartwatch-display': [('display', 'شاشة الموبايل بحجم أكبر.'),
                        ('oled-panel', 'نفس تقنية البانل.'),
                        ('smartwatch-battery', 'شاشة طالعة من الحواف = انتفاخ.'),
                        ('touch', 'طبقة اللمس.')],
 'keyboard-backlight': [('keyboard-membrane', 'مسارات الأزرار نفسها.'),
                        ('backlight-ic', 'دايرة تغذية الإضاءة.'),
                        ('notification-led', 'ليد واحد للتنبيهات.'),
                        ('led-backlight', 'مصدر ضوء الشاشة.')],
 'tablet-keyboard': [('pogo-pin', 'نفس فكرة الملامس الزنبركي.'),
                     ('usb-port', 'توصيل أجهزة خارجية.'),
                     ('keyboard-membrane', 'كيبورد اللابتوب المتوصل دايمًا.'),
                     ('connector', 'الكونكتورات والملامس.')],
 'watch-charger': [('smartwatch-battery', 'بطارية ميتة بتشحن ببطء.'),
                   ('wireless-coil', 'كويل الشحن اللاسلكي في الموبايل.'),
                   ('pogo-pin', 'ملامس الشحن في الأجهزة.'),
                   ('charging-ic', 'دايرة الشحن جوه الساعة.')],
 'tv-power-board': [('tv-backlight-strips', 'دايرة الإضاءة على نفس البورد في أجهزة كتير.'),
                    ('capacitor-electrolytic', 'أشهر عطل في البورد.'),
                    ('fuse', 'أول حاجة تتشيك.'),
                    ('charger-adapter', 'نفس فكرة السويتشنج.')],
 'tv-main-board': [('tv-power-board', 'لو التغذية مش واصلة.'),
                   ('tv-tcon-board', 'لو الصورة فيها خطوط.'),
                   ('tv-hdmi-port', 'منفذ مش شغال.'),
                   ('emmc', 'ذاكرة النظام اللي بتوقف الإقلاع.')],
 'tv-tcon-board': [('tv-main-board', 'لو الإشارة مش واصلة أصلًا.'),
                   ('tv-backlight-strips', 'لو الصورة مش موجودة والضوء كمان.'),
                   ('edp-cable', 'نفس فكرة كابلات الصورة.'),
                   ('display-ic', 'متحكم البانل في الموبايل.')],
 'tv-backlight-strips': [('tv-power-board', 'فيه دايرة الإضاءة.'),
                         ('led-backlight', 'نفس الفكرة في الموبايل.'),
                         ('tv-tcon-board', 'لو الإضاءة شغالة والصورة مش موجودة.'),
                         ('backlight-ic', 'درايفر الإضاءة.')],
 'tv-ir-board': [('ir-receiver', 'المستقبل نفسه على البوردة.'),
                 ('tactile-switch', 'زرار الباور.'),
                 ('tv-main-board', 'لو التغذية واصلة والأوامر مش بتتنفذ.'),
                 ('buttons-flex', 'أزرار على فليكس.')],
 'tv-hdmi-port': [('usb-port', 'منفذ بيانات تاني.'),
                  ('tv-main-board', 'لو كل المنافذ مش شغالة.'),
                  ('esd-array', 'بتحمي خطوط المنفذ.'),
                  ('connector', 'نفس فكرة المنافذ.')],
 'tv-tuner': [('tv-main-board', 'لو التغذية مش واصلة للتيونر.'),
              ('antenna', 'الهوائي والمقبس.'),
              ('rf-filter', 'فلترة على مسار الاستقبال.'),
              ('tv-wifi-module', 'لقنوات الإنترنت.'),
              ],
 'tv-speakers': [('audio-amplifier', 'لو الاتنين ساكتين.'),
                 ('laptop-speaker', 'نفس الفكرة بحجم مختلف.'),
                 ('speaker-box', 'الغرفة الصوتية والجلدة.'),
                 ('speaker-mesh', 'شبكة السماعة.')],
 'tv-wifi-module': [('wifi-chip', 'نفس الوظيفة ملحومة على البوردة.'),
                    ('tv-main-board', 'لو التغذية مش واصلة.'),
                    ('antenna-cable', 'هوائي الموديول.'),
                    ('emi-shield', 'التشويش بيقطع الاتصال.')],
 'tv-led-driver': [('tv-backlight-strips', 'أشهر سبب للفصل، وبتتفحص الأول.'),
                   ('tv-power-board', 'فيه دايرة الإضاءة في أجهزة كتير.'),
                   ('backlight-ic', 'درايفر الإضاءة في الموبايل.'),
                   ('boost-converter', 'نفس فكرة رفع الجهد.')],
 'tv-usb-port': [('usb-port', 'نفس الفكرة على بوردة اللابتوب.'),
                 ('tv-main-board', 'لو كل المنافذ مش شغالة.'),
                 ('tv-hdmi-port', 'منفذ بيانات تاني على نفس البوردة.'),
                 ('esd-array', 'حماية خطوط المنفذ.')],
 'tv-power-socket': [('tv-power-board', 'لو الكهربا واصلة والبورد مش بتطلع جهد.'),
                     ('charger-adapter', 'نفس فكرة الحماية.'),
                     ('temperature-fuse', 'بيفصل بالحرارة مش بالتيار.'),
                     ('fuse', 'نفس فكرة الحماية بالتيار.')],
 'tv-av-ports': [('tv-hdmi-port', 'رقمي وبيشيل الصوت مع الصورة.'),
                 ('tv-main-board', 'لو كل المصادر مش شغالة.'),
                 ('connector', 'نفس فكرة المنافذ.'),
                 ('audio-jack', 'مقبس صوت بنفس فكرة الأطراف.')],
 'antenna-socket': [('tv-tuner', 'لو المقبس سليم والإشارة مش موجودة.'),
                    ('antenna', 'الهوائي أو الطبق نفسه.'),
                    ('antenna-cable', 'كابل الهوائي.'),
                    ('antenna-spring-contact', 'ملامس الهوائي في الأجهزة الصغيرة.')],
}



# ---- pack links: every component page points at the warsha pack that covers it
PACKS = {
    'p02': 'باك التخزين والكروت',
    'p06': 'باك الشاشة واللمس',
    'p07': 'باك الصوت والسماعة',
    'p08': 'باك الكاميرا والفالش',
    'p09': 'باك الأزرار والاهتزاز',
    'p12': 'باك عيوب الشاشة الداخلية',
    'p13': 'باك الفتحات والمنافذ',
    'p14': 'باك الميكانيكا والهيكل',
    'p15': 'باك الحساسات والبصمة',
    'p16': 'باك الشحن والبطارية',
    'p18': 'باك البوردة والتغذية',
    'p19': 'باك الحرارة والسخونة',
    'p20': 'باك الشبكة والشريحة',
    'p21': 'باك الواي فاي والبلوتوث',
    'p22': 'باك NFC والدفع اللاتلامسي',
    'p23': 'باك GPS والملاحة',
    'p30': 'باك التابلت والأجهزة اللوحية',
}

PACK_FAMILY = {
    'power': 'p16', 'display': 'p06', 'res': 'p18', 'caps': 'p18', 'mag': 'p18',
    'diodes': 'p18', 'trans': 'p18', 'ics': 'p18', 'protect': 'p18', 'conn': 'p13',
    'timing': 'p18', 'audio': 'p07', 'mech': 'p14', 'rf': 'p20', 'sensors': 'p15',
    'laptop': 'p18', 'wear': 'p24', 'tv': 'p18',
}

PACK_SLUG = {
    'display': 'p06', 'touch': 'p06', 'front-glass': 'p06', 'oca-adhesive': 'p06',
    'display-ic': 'p06', 'display-flex': 'p06', 'display-connector': 'p06',
    'touch-controller': 'p06', 'oled-panel': 'p12', 'backlight-ic': 'p12',
    'backlight-diffuser': 'p12', 'led-backlight': 'p12',
    'camera': 'p08', 'front-camera': 'p08', 'camera-lens': 'p08', 'camera-glass': 'p08',
    'camera-module': 'p08', 'ois-module': 'p08', 'periscope-lens': 'p08',
    'filter-glass': 'p08', 'flash-led': 'p08', 'led-driver': 'p08', 'tof-sensor': 'p08',
    'speaker': 'p07', 'earpiece': 'p07', 'microphone': 'p07', 'audio-jack': 'p07',
    'audio-jack-flex': 'p07', 'codec': 'p07', 'audio-amplifier': 'p07',
    'speaker-box': 'p07', 'speaker-mesh': 'p07', 'earpiece-mesh': 'p07',
    'speaker-contact': 'p07', 'buzzer': 'p07', 'microphone-port': 'p07', 'dac': 'p07',
    'vibrator': 'p09', 'motor-driver': 'p09', 'tactile-switch': 'p09', 'buttons-flex': 'p09',
    'mid-frame': 'p14', 'frame-adhesive': 'p14', 'back-cover': 'p14', 'emi-shield': 'p14',
    'thermal-pad': 'p19', 'graphite-sheet': 'p19', 'thermal-paste': 'p19',
    'heatsink': 'p19', 'thermal-via': 'p19', 'heat-pipe': 'p19', 'fan': 'p19',
    'wifi-chip': 'p21', 'antenna': 'p21', 'sub-antenna': 'p21', 'antenna-tuner': 'p21',
    'antenna-switch': 'p21', 'antenna-cable': 'p21', 'antenna-spring-contact': 'p21',
    'shield-finger': 'p21', 'ferrite-sheet': 'p21', 'balun': 'p21', 'diplexer': 'p21',
    'rf-filter': 'p20', 'power-amplifier': 'p20', 'sim-reader': 'p20', 'sim-tray': 'p20',
    'sim-switch': 'p20', 'esim-chip': 'p20', 'mmwave-antenna': 'p20',
    'nfc-chip': 'p22', 'nfc-antenna': 'p22', 'uwb-chip': 'p22',
    'gps-chip': 'p23', 'gnss-antenna': 'p23',
    'fingerprint': 'p15', 'ultrasonic-fingerprint': 'p15', 'proximity-sensor': 'p15',
    'light-sensor': 'p15', 'imu': 'p15', 'magnetometer': 'p15', 'hall-sensor': 'p15',
    'barometer': 'p15', 'heart-rate-sensor': 'p15', 'color-sensor': 'p15',
    'flicker-sensor': 'p15', 'thermistor': 'p15', 'ir-receiver': 'p15',
    'ir-blaster': 'p15', 'reed-switch': 'p15',
    'battery': 'p16', 'battery-connector': 'p16', 'battery-flex': 'p16',
    'battery-tab': 'p16', 'battery-adhesive': 'p16', 'battery-protection-ic': 'p16',
    'charging-ic': 'p16', 'gauge-ic': 'p16', 'wireless-charging-ic': 'p16',
    'wireless-coil': 'p16', 'charging-port': 'p13', 'charging-flex': 'p13',
    'usb-protection': 'p13', 'usb-switch': 'p13', 'pogo-pin': 'p13', 'sub-board': 'p13',
    'connector': 'p13', 'memory-card-reader': 'p13', 'dc-jack': 'p13',
    'emmc': 'p02', 'eeprom': 'p02', 'ssd': 'p02',
    'hinge': 'p14', 'keyboard-membrane': 'p09', 'touchpad': 'p15',
    'cmos-battery': 'p16', 'ram-slot': 'p18',
    'smartwatch-battery': 'p24', 'stylus': 'p30', 'charger-adapter': 'p03',
    'liquid-damage-indicator': 'p17',
    'laptop-battery': 'p16', 'laptop-display': 'p12', 'edp-cable': 'p06', 'usb-port': 'p13',
    'laptop-webcam': 'p08', 'laptop-speaker': 'p07', 'laptop-power-button': 'p09',
    'smartwatch-display': 'p06',
    'keyboard-backlight': 'p09', 'tablet-keyboard': 'p30', 'watch-charger': 'p24',
    'tv-power-board': 'p18', 'tv-main-board': 'p18', 'tv-tcon-board': 'p18',
    'tv-backlight-strips': 'p12', 'tv-ir-board': 'p15', 'tv-hdmi-port': 'p13',
    'tv-tuner': 'p18', 'tv-speakers': 'p07', 'tv-wifi-module': 'p21',
    'tv-led-driver': 'p12', 'tv-usb-port': 'p13', 'tv-power-socket': 'p18',
    'tv-av-ports': 'p13', 'antenna-socket': 'p13',
}


def pack_for(slug, family):
    pid = PACK_SLUG.get(slug) or PACK_FAMILY.get(family) or 'p04'
    return pid, PACKS.get(pid, 'باك أعطال الموبايل')


def cta_for(slug, family):
    pid, title = pack_for(slug, family)
    return (
        '<div class="packcta">\n'
        '  <div><p class="t">محتاج باك صيانة كامل؟</p>\n'
        '  <p class="d">الباك اللي بيغطي القطعة دي: ' + esc(title) +
        ' — 34 صفحة و10 حالات ونسخة متختّمة باسمك.</p></div>\n'
        '  <a class="btn" href="/warsha/#' + pid + '">شوف ' + esc(title) + ' ←</a>\n'
        '</div>\n'
    )


CTA = ("""<div class="packcta">
  <div><p class="t">محتاج باك صيانة كامل؟</p>
  <p class="d">باكات أعطال الموبايل: كل باك 34 صفحة و10 حالات ونسخة متختّمة باسمك، وموقع كامل لورشتك.</p></div>
  <a class="btn" href="/warsha/">شوف الباكات ←</a>
</div>
""")



def fix_hrefs(s):
    """Every internal link points at the address the host serves: extensionless
    and root-relative, the same form the phone pages use. Assets (.css, .js,
    .jpg) are left alone; only page links change."""
    def repl(m):
        h = m.group(1)
        if '.html' not in h or h.startswith(('http://', 'https://', 'mailto:', 'tel:')):
            return m.group(0)
        frag = ''
        if '#' in h:
            h, frag = h.split('#', 1)
            frag = '#' + frag
        if h == 'index.html':
            return 'href="/components/%s"' % frag
        if h.startswith('../'):
            name = h[3:]
            return 'href="/%s%s"' % (name[:-5] if name.endswith('.html') else name, frag)
        return 'href="/components/%s%s"' % (h[:-5], frag)
    s = re.sub(r'href="([^"]+)"', repl, s)
    s = s.replace('href="../"', 'href="/"')
    return s.replace('href="../warsha/"', 'href="/warsha/"')


def esc(t):
    return html.escape(t, quote=False)


def sidebar(active_family, open_family):
    out = ['<aside class="side" id="side"><h2>كل القطع</h2>']
    for fid, ftitle, _ in FAMILIES:
        parts = [p for p in ALL if p['family'] == fid]
        if not parts:
            continue
        op = ' open' if fid == open_family else ''
        items = []
        for p in parts:
            cur = ' aria-current="page"' if p['slug'] == ACTIVE_SLUG else ''
            items.append('<li><a href="/components/%s"%s>%s</a></li>' % (p['slug'], cur, esc(p['title'])))
        out.append('<details class="grp"%s><summary>%s</summary><ul>%s</ul></details>'
                   % (op, esc(ftitle), ''.join(items)))
    out.append('<p style="margin:10px 0 0;font-size:12.5px;color:var(--muted)">'
               'القطع التانية هتنزل هنا بالتدريج. <a href="/">موقع الموبايلات ←</a></p>'
               '<a class="packlink" href="/warsha/">باكات صيانة الموبايل ←</a></aside>')
    return ''.join(out)


SECTION_RENAME = {'اللي بيتلخبط معاه والبدائل': 'قطع بتتلخبط معاها'}


def page_head(title, desc, slug):
    t = '%s — طريقة التركيب والأعطال والاختبار | نصيحة تك القطع الإلكترونية' % title
    d = desc
    return '''<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(t)s</title>
<meta name="description" content="%(d)s">
<meta name="theme-color" content="#0f1210">
<meta property="og:type" content="article">
<meta property="og:title" content="%(t)s">
<meta property="og:description" content="%(d)s">
<meta property="og:locale" content="ar_EG">
<link rel="canonical" href="%(canon)s">
<meta property="og:url" content="%(canon)s">
<link rel="stylesheet" href="style.css">
</head>''' % dict(t=esc(t), d=esc(d), canon=SITE + slug)


HEADER = '''<body>
<header class="top"><div class="wrap">
  <a class="brand" href="/components/"><span class="mark">ن</span> نصيحة تك <span class="sub">— القطع الإلكترونية</span></a>
  <nav class="topnav"><a href="/components/">الرئيسية</a><a href="/">الموبايلات</a><a href="/offers">عروض</a><a href="/components/#parts">كل القطع</a></nav>
  <button class="menu-btn" type="button" id="menuBtn" aria-expanded="false" aria-controls="side"><span class="bars"></span> القطع</button>
</div></header>
<main class="wrap">
'''

FOOTER = '''<footer class="site-foot"><div class="wrap">
<p><strong style="color:var(--text)">نصيحة تك — القطع الإلكترونية</strong>. صفحة لكل قطعة: وظيفتها، أنواعها وأكوادها، طريقة تركيبها، أعطالها، واختبارها بالأفوميتر.</p>
<p>الأرقام والقواعد المكتوبة هنا هي القواعد القياسية (أكواد المقاومات والمكثفات، اتجاه أطراف الدايود، جدول مقاسات الـSMD). أي رقم خاص بقطعة معيّنة من نوع معيّن (أقصى جهد، أقصى تيار، قدرة، سرعة) لازم يتأكد من الداتاشيت بتاعها.</p>
<p>الصور من ويكيميديا كومنز برخص حرة، ومكتوب تحت كل صورة اسم المصوّر والرخصة. الموقع لسه جديد ومش فيه إعلانات ولا تتبع.</p>
<p><a href="/">نصيحة تك — أسعار ومواصفات الموبايلات ←</a></p>
</div></footer>
<script src="app.js"></script>
</body></html>
'''


def render_part(p):
    global ACTIVE_SLUG
    ACTIVE_SLUG = p['slug']
    title = p['title']
    figs = ''
    if p['figs']:
        items = ''.join(
            '<figure class="fig"><img src="%s" alt="%s" width="%d" height="%d" loading="lazy" decoding="async">'
            '<figcaption><b>%s</b><span class="credit">%s</span></figcaption></figure>'
            % (f['src'], esc(f['alt']), f['w'], f['h'], esc(f['caption']), esc(f['credit']))
            for f in p['figs'])
        figs = ('<section class="sec"><h2><span class="n">صورة</span> شكل القطعة</h2>'
                '<div class="figs">%s</div></section>' % items)

    toc = ''.join('<li><a href="#s%d">%s</a></li>' % (i + 1, esc(SECTION_RENAME.get(t, t)))
                  for i, (t, _) in enumerate(p['sections']))
    secs = ''.join('<section class="sec" id="s%d"><h2><span class="n">%d</span> %s</h2>\n%s\n</section>'
                   % (i + 1, i + 1, esc(SECTION_RENAME.get(t, t)), b) for i, (t, b) in enumerate(p['sections']))

    rel_items = []
    for slug, desc in RELATED.get(p['slug'], []):
        other = BY_SLUG.get(slug)
        if other:
            rel_items.append('<li><b><a href="/components/%s">%s</a></b> — %s</li>' % (slug, esc(other['title']), esc(desc)))
    rel = ''
    if rel_items:
        rel = ('<section class="rel"><h2>قطع مرتبطة</h2><ul>%s</ul>'
               '<p style="margin:9px 0 0"><a href="/components/#parts">كل القطع ←</a></p></section>'
               % ''.join(rel_items))

    ib = ''.join('<div class="ib-row"><div class="k">%s</div><div class="v">%s</div></div>' % (k, v)
                 for k, v in p['infobox'])

    crumb_fam = '/components/#%s' % p['family']
    return (page_head(title, re.sub(r'<[^>]+>', '', p['lead'])[:150], p['slug']) + HEADER +
            '<div class="crumbs"><a href="/components/">الرئيسية</a><span>›</span>'
            '<a href="%s">%s</a><span>›</span>%s</div>\n' % (crumb_fam, esc(FAM_TITLE[p['family']]), esc(title)) +
            '<div class="layout">\n' + sidebar(p['family'], p['family']) +
            '\n<article class="doc">\n  <h1>%s</h1>\n  <p class="lead">%s</p>\n  <div class="doc-grid">\n' % (esc(title), p['lead']) +
            '    <aside class="infobox"><h2>بطاقة القطعة</h2>%s</aside>\n' % ib +
            '    <div class="art">%s<nav class="toc"><h2>المحتويات</h2><ol>%s</ol></nav>%s%s</div>\n' % (figs, toc, secs, rel) +
            '  </div>\n</article>\n' + cta_for(p['slug'], p['family']) + '</div>\n</main>\n' + FOOTER)


def render_index():
    global ACTIVE_SLUG
    ACTIVE_SLUG = ''
    n = len(ALL)
    chips = ''.join('<button class="chip" type="button" data-group="%s">%s</button>' % (fid, esc(ft))
                    for fid, ft, _ in FAMILIES)
    blocks = []
    for fid, ftitle, flead in FAMILIES:
        parts = [p for p in ALL if p['family'] == fid]
        if not parts:
            continue
        cards = ''.join(
            '''<article class="card" data-name="%s" data-group="%s">
    <img class="thumb" src="%s" alt="%s" width="760" height="570" loading="lazy" decoding="async">
    <h3><a href="/components/%s">%s</a></h3>
    <p>%s</p>
    <span class="code">%s</span>
  </article>''' % (esc(p['names']), fid, p['thumb'], esc(p['alt']), p['slug'], esc(p['title']),
                   esc(p['blurb']), esc(p['code']))
            for p in parts)
        blocks.append('<h2 class="gtitle" id="%s">%s</h2>\n<p class="glead">%s</p>\n<div class="grid">\n%s\n</div>\n'
                      % (fid, esc(ftitle), esc(flead), cards))

    return '''<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>القطع الإلكترونية — كل قطعة لوحدها | نصيحة تك</title>
<meta name="description" content="كل قطعة إلكترونية لوحدها: وظيفتها، أنواعها، طريقة تركيبها بالقطبية الصح، أعطالها، وإزاي تختبرها بالأفوميتر.">
<meta name="theme-color" content="#0f1210">
<meta property="og:type" content="website">
<meta property="og:title" content="القطع الإلكترونية — كل قطعة لوحدها | نصيحة تك">
<meta property="og:description" content="كل قطعة إلكترونية لوحدها: وظيفتها، أنواعها، طريقة تركيبها بالقطبية الصح، أعطالها، وإزاي تختبرها بالأفوميتر.">
<meta property="og:locale" content="ar_EG">
<link rel="canonical" href="%(site)s">
<meta property="og:url" content="%(site)s">
<link rel="stylesheet" href="style.css">
</head>
<body>
<header class="top"><div class="wrap">
  <a class="brand" href="/components/"><span class="mark">ن</span> نصيحة تك <span class="sub">— القطع الإلكترونية</span></a>
  <nav class="topnav"><a href="/components/" aria-current="page">الرئيسية</a><a href="/">الموبايلات</a><a href="/offers">عروض</a><a href="/components/#parts">كل القطع</a></nav>
  <button class="menu-btn" type="button" id="menuBtn" aria-expanded="false" aria-controls="side"><span class="bars"></span> القطع</button>
</div></header>
<main class="wrap">

<div class="crumbs"><a href="/">نصيحة تك</a><span>›</span>القطع الإلكترونية</div>
<div class="layout">
%(side)s
<div class="doc">
<section class="hero">
  <h1>القطع الإلكترونية</h1>
  <p>كل قطعة لوحدها: وظيفتها في الدايرة، أنواعها والكتابة عليها، طريقة تركيبها بالقطبية الصح، أعطالها الشائعة، وإزاي تختبرها بالأفوميتر. المحتوى بالمصري، لفنيي الصيانة والطلبة.</p>
  <p>الصور من ويكيميديا كومنز برخص حرة، ومكتوب تحت كل صورة اسم المصوّر والرخصة. مفيش إعلانات ولا تتبع.</p>
</section>

<h2 class="gtitle" id="parts">كل القطع</h2>
<p class="glead">دلوقتي في %(n)d قطعة منشورة، وكل أسبوع بتنزل قطع جديدة.</p>
<div class="filters">
  <input type="search" id="q" placeholder="دوّر على قطعة…" aria-label="بحث في القطع" autocomplete="off">
  <div class="chips">
    %(chips)s
  </div>
  <p style="margin:0;font-size:13px;color:var(--muted)">عدد القطع المعروضة: <b id="count">%(n)d</b></p>
</div>

%(blocks)s
%(cta)s
<p id="empty" hidden style="color:var(--muted)">مفيش قطعة بالاسم ده لسه.</p>
</div>
</div>
</main>
%(footer)s''' % dict(site=SITE, side=sidebar('', ''), n=n, chips=chips, blocks=''.join(blocks), footer=FOOTER, cta=CTA)


def make_thumb(p):
    """Card image: the part's own photo, or a plain tile with its reference
    letter for parts that have no photo yet."""
    out = os.path.join(COMP, 'img', 'thumb-%s.jpg' % p['slug'])
    if p['figs']:
        im = Image.open(os.path.join(COMP, p['figs'][0]['src'])).convert('RGB')
        im = ImageOps.fit(im, (760, 570), Image.LANCZOS, centering=(0.5, 0.5))
    else:
        im = Image.new('RGB', (760, 570), (23, 31, 26))
        d = ImageDraw.Draw(im)
        d.rectangle([10, 10, 749, 559], outline=(42, 54, 46), width=2)
        code = p['code'].split('·')[0].strip()
        f1 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 132)
        w1 = d.textlength(code, font=f1)
        d.text(((760 - w1) / 2, 200), code, font=f1, fill=(240, 179, 87))
        en = p.get('en') or ''
        if en:
            f2 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 40)
            w2 = d.textlength(en, font=f2)
            d.text(((760 - w2) / 2, 372), en, font=f2, fill=(159, 174, 159))
    im.save(out, 'JPEG', quality=82, optimize=True)
    return 'img/thumb-%s.jpg' % p['slug']


PARTS = json.load(open(DATA, encoding='utf-8'))
for p in PARTS:
    p.update(META[p['slug']])
    p['thumb'] = make_thumb(p)
    p['alt'] = (p['figs'][0]['caption'] if p['figs'] else '') or p['title']
ALL = EXISTING + PARTS
# keep families in order: existing first inside their family (as published)
BY_SLUG = {p['slug']: p for p in ALL}
ACTIVE_SLUG = ''

for p in PARTS:
    open(os.path.join(COMP, p['slug'] + '.html'), 'w', encoding='utf-8').write(fix_hrefs(render_part(p)))

open(os.path.join(COMP, 'index.html'), 'w', encoding='utf-8').write(fix_hrefs(render_index()))

# refresh the sidebar of the pages written before this builder
for p in EXISTING:
    path = os.path.join(COMP, p['slug'] + '.html')
    s = open(path, encoding='utf-8').read()
    ACTIVE_SLUG = p['slug']
    s2, n = re.subn(r'<aside class="side" id="side">.*?</aside>', sidebar(p['family'], p['family']), s, flags=re.S)
    if n == 1:
        new_cta = cta_for(p['slug'], p['family'])
        # drop every existing pack CTA block, then add exactly one
        s2 = re.sub(r'<div class="packcta">\s*<div>.*?</div>\s*<a class="btn"[^>]*>.*?</a>\s*</div>',
                    '', s2, flags=re.S)
        s2 = s2.replace('</main>', new_cta + '</main>', 1)
        s2 = fix_hrefs(s2)
        open(path, 'w', encoding='utf-8').write(s2)
    else:
        print('WARN sidebar not patched:', p['slug'], n)

# the sitemap is discovered from the files by build.py, so new pages land in it
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as _site  # noqa: E402
print('pages:', len(PARTS), 'sitemap urls:', _site.write_sitemap())
