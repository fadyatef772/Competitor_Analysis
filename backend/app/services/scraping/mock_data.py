"""
Demo / fallback scrape data for when Instagram blocks anonymous access.

Used automatically when no Instagram credentials are configured.
Contains 10 women's brands and 10 men's brands.
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

_NOW = datetime.now(timezone.utc)


def _ts(days_ago: int, hours_ago: int = 0) -> str:
    return (_NOW - timedelta(days=days_ago, hours=hours_ago)).isoformat()


# ---------------------------------------------------------------------------
# Per-hashtag post pools — each hashtag returns posts from distinct brands
# so the ranker always sees all 10 brands after scraping all hashtags.
# ---------------------------------------------------------------------------

_WOMEN_BY_HASHTAG: Dict[str, List[Dict[str, Any]]] = {
    "womensfashionegypt": [
        {"post_id": "ZY001", "username": "zeenayeg", "likes": 1840, "comments_count": 94,
         "caption": "كولكشن رمضان الجديد 🌸 #womensfashionegypt توصيل لكل مصر 🇪🇬", "image_url": None, "timestamp": _ts(2)},
        {"post_id": "ZY002", "username": "zeenayeg", "likes": 2100, "comments_count": 112,
         "caption": "استايل القاهرة 2024 ✨ | Cairo delivery #womensfashionegypt", "image_url": None, "timestamp": _ts(5)},
        {"post_id": "MO001", "username": "modashe_official", "likes": 3200, "comments_count": 187,
         "caption": "مودة شي - الموضة المصرية 🔥 توصيل مصر كلها #womensfashionegypt", "image_url": None, "timestamp": _ts(1)},
        {"post_id": "MO002", "username": "modashe_official", "likes": 2870, "comments_count": 165,
         "caption": "كولكشن جديد | Cairo Egypt #womensfashionegypt", "image_url": None, "timestamp": _ts(6)},
        {"post_id": "LE001", "username": "luxe_egypt_fashion", "likes": 4200, "comments_count": 231,
         "caption": "Luxury Egyptian fashion | Cairo #womensfashionegypt #egyptfashion", "image_url": None, "timestamp": _ts(2)},
        {"post_id": "LE002", "username": "luxe_egypt_fashion", "likes": 3900, "comments_count": 198,
         "caption": "موضة فاخرة من القاهرة 🇪🇬 #womensfashionegypt", "image_url": None, "timestamp": _ts(7)},
        {"post_id": "NV001", "username": "nova_fashion_eg", "likes": 1650, "comments_count": 82,
         "caption": "نوفا فاشون مصر 🌟 Cairo | #womensfashionegypt أحدث موديلات", "image_url": None, "timestamp": _ts(3)},
        {"post_id": "NV002", "username": "nova_fashion_eg", "likes": 1420, "comments_count": 73,
         "caption": "كولكشن نوفا الجديد | Egypt delivery #womensfashionegypt", "image_url": None, "timestamp": _ts(8)},
        {"post_id": "CT001", "username": "cairo_trendy_girls", "likes": 1100, "comments_count": 58,
         "caption": "ترندي جيرلز كايرو 🔥 Cairo Egypt 2024 #womensfashionegypt", "image_url": None, "timestamp": _ts(6)},
        {"post_id": "CT002", "username": "cairo_trendy_girls", "likes": 980, "comments_count": 49,
         "caption": "موضة بنات مصر | #womensfashionegypt القاهرة", "image_url": None, "timestamp": _ts(15)},
    ],
    "hijabfashionegypt": [
        {"post_id": "HC001", "username": "hijabista_cairo", "likes": 1450, "comments_count": 73,
         "caption": "حجاب ستايل القاهرة 🌺 #hijabfashionegypt بتاعنا تشكيلة كبيرة", "image_url": None, "timestamp": _ts(4)},
        {"post_id": "HC002", "username": "hijabista_cairo", "likes": 1670, "comments_count": 89,
         "caption": "موضة الحجاب المصري ❤️ #hijabfashionegypt", "image_url": None, "timestamp": _ts(13)},
        {"post_id": "MO003", "username": "modashe_official", "likes": 2540, "comments_count": 143,
         "caption": "استايل محجبات مصر 2024 ✨ #hijabfashionegypt", "image_url": None, "timestamp": _ts(10)},
        {"post_id": "NB001", "username": "nour_boutique_eg", "likes": 980, "comments_count": 52,
         "caption": "بوتيك نور - القاهرة 🌹 | كل الموديلات متاحة #hijabfashionegypt", "image_url": None, "timestamp": _ts(3)},
        {"post_id": "NB002", "username": "nour_boutique_eg", "likes": 1120, "comments_count": 63,
         "caption": "أوردر دلوقتي | Cairo & Giza #hijabfashionegypt", "image_url": None, "timestamp": _ts(7)},
        {"post_id": "AM001", "username": "abaya_masr", "likes": 890, "comments_count": 45,
         "caption": "عبايات مصرية فاخرة 🕌 شحن لكل مصر #hijabfashionegypt", "image_url": None, "timestamp": _ts(3)},
        {"post_id": "AM002", "username": "abaya_masr", "likes": 950, "comments_count": 51,
         "caption": "تشكيلة رمضان | العباية المصرية #hijabfashionegypt", "image_url": None, "timestamp": _ts(18)},
        {"post_id": "IL001", "username": "ila_modest_eg", "likes": 1280, "comments_count": 65,
         "caption": "إيلا للأزياء المحتشمة | مصر 🇪🇬 #hijabfashionegypt Cairo", "image_url": None, "timestamp": _ts(5)},
        {"post_id": "IL002", "username": "ila_modest_eg", "likes": 1100, "comments_count": 55,
         "caption": "موضة محتشمة وعصرية | القاهرة #hijabfashionegypt", "image_url": None, "timestamp": _ts(11)},
        {"post_id": "MS001", "username": "misr_style_girls", "likes": 760, "comments_count": 38,
         "caption": "مصر ستايل بنات 💕 Cairo delivery #hijabfashionegypt", "image_url": None, "timestamp": _ts(9)},
    ],
    "hijabegypt": [
        {"post_id": "ZY003", "username": "zeenayeg", "likes": 1530, "comments_count": 78,
         "caption": "شيك وعملي 💫 محجبات مصر #hijabegypt #egyptfashion", "image_url": None, "timestamp": _ts(9)},
        {"post_id": "ZY007", "username": "zeenayeg", "likes": 1450, "comments_count": 55,
         "caption": "أجمل إطلالات محجبات مصر ❤️ #hijabegypt", "image_url": None, "timestamp": _ts(27)},
        {"post_id": "HC003", "username": "hijabista_cairo", "likes": 1230, "comments_count": 61,
         "caption": "Cairo hijab fashion 2024 | توصيل مصر كلها #hijabegypt", "image_url": None, "timestamp": _ts(8)},
        {"post_id": "AM003", "username": "abaya_masr", "likes": 720, "comments_count": 38,
         "caption": "عبايات شيك وعصرية 💫 مصر - Cairo #hijabegypt", "image_url": None, "timestamp": _ts(11)},
        {"post_id": "SS001", "username": "style_by_sara_eg", "likes": 620, "comments_count": 29,
         "caption": "ساره ستايل | القاهرة | Egypt fashion #hijabegypt", "image_url": None, "timestamp": _ts(5)},
        {"post_id": "SS002", "username": "style_by_sara_eg", "likes": 710, "comments_count": 34,
         "caption": "حلو وشيك 🌺 مصر - Egypt style #hijabegypt", "image_url": None, "timestamp": _ts(22)},
        {"post_id": "IL003", "username": "ila_modest_eg", "likes": 990, "comments_count": 49,
         "caption": "إيلا - أناقة المحجبة المصرية ✨ #hijabegypt", "image_url": None, "timestamp": _ts(7)},
        {"post_id": "MS002", "username": "misr_style_girls", "likes": 840, "comments_count": 42,
         "caption": "بنات مصر بالحجاب 💕 #hijabegypt Cairo", "image_url": None, "timestamp": _ts(14)},
        {"post_id": "NB003", "username": "nour_boutique_eg", "likes": 870, "comments_count": 41,
         "caption": "تشكيلة جديدة من القاهرة 🇪🇬 #hijabegypt", "image_url": None, "timestamp": _ts(12)},
        {"post_id": "OR001", "username": "orientalchic_eg", "likes": 1350, "comments_count": 68,
         "caption": "أوريانتال شيك مصر | موضة شرقية عصرية #hijabegypt Cairo", "image_url": None, "timestamp": _ts(6)},
    ],
    "egyptfashion": [
        {"post_id": "LE003", "username": "luxe_egypt_fashion", "likes": 4500, "comments_count": 255,
         "caption": "Egypt luxury boutique 2024 | Cairo #egyptfashion", "image_url": None, "timestamp": _ts(15)},
        {"post_id": "LE004", "username": "luxe_egypt_fashion", "likes": 3700, "comments_count": 182,
         "caption": "الأناقة المصرية الراقية ✨ #egyptfashion", "image_url": None, "timestamp": _ts(20)},
        {"post_id": "MO004", "username": "modashe_official", "likes": 3100, "comments_count": 174,
         "caption": "أجمل موديلات القاهرة | Egypt #egyptfashion", "image_url": None, "timestamp": _ts(16)},
        {"post_id": "ZY004", "username": "zeenayeg", "likes": 1920, "comments_count": 88,
         "caption": "للطلب واتساب | توصيل القاهرة والجيزة #egyptfashion", "image_url": None, "timestamp": _ts(14)},
        {"post_id": "OR002", "username": "orientalchic_eg", "likes": 1580, "comments_count": 79,
         "caption": "Oriental Chic Egypt | شرقي وعصري 🌙 #egyptfashion Cairo", "image_url": None, "timestamp": _ts(4)},
        {"post_id": "OR003", "username": "orientalchic_eg", "likes": 1240, "comments_count": 63,
         "caption": "تصميمات مصرية أصيلة | Oriental Chic #egyptfashion", "image_url": None, "timestamp": _ts(12)},
        {"post_id": "CT003", "username": "cairo_trendy_girls", "likes": 1250, "comments_count": 67,
         "caption": "كولكشن جديد وتمام 💕 Egypt delivery #egyptfashion", "image_url": None, "timestamp": _ts(21)},
        {"post_id": "NV003", "username": "nova_fashion_eg", "likes": 1800, "comments_count": 91,
         "caption": "نوفا فاشون - موضة مصر الجديدة 🌟 #egyptfashion", "image_url": None, "timestamp": _ts(10)},
        {"post_id": "MS003", "username": "misr_style_girls", "likes": 920, "comments_count": 47,
         "caption": "مصر ستايل | بنات القاهرة 🇪🇬 #egyptfashion", "image_url": None, "timestamp": _ts(18)},
        {"post_id": "AM004", "username": "abaya_masr", "likes": 670, "comments_count": 33,
         "caption": "أوردر دلوقتي | مصر 🇪🇬 #egyptfashion", "image_url": None, "timestamp": _ts(24)},
    ],
    "fashionegypt": [
        {"post_id": "SS003", "username": "style_by_sara_eg", "likes": 580, "comments_count": 25,
         "caption": "إطلالة اليوم من القاهرة 😊 #fashionegypt", "image_url": None, "timestamp": _ts(14)},
        {"post_id": "HC004", "username": "hijabista_cairo", "likes": 1100, "comments_count": 56,
         "caption": "إطلالة يومية شيك 💕 مصر - القاهرة #fashionegypt", "image_url": None, "timestamp": _ts(19)},
        {"post_id": "NB004", "username": "nour_boutique_eg", "likes": 1050, "comments_count": 58,
         "caption": "Egypt fashion boutique | موضة واستايل مصري #fashionegypt", "image_url": None, "timestamp": _ts(17)},
        {"post_id": "ZY005", "username": "zeenayeg", "likes": 2350, "comments_count": 141,
         "caption": "موضة مصرية أصيلة 🇪🇬 #fashionegypt", "image_url": None, "timestamp": _ts(18)},
        {"post_id": "IL004", "username": "ila_modest_eg", "likes": 1150, "comments_count": 58,
         "caption": "إيلا - الموضة المحتشمة | Cairo Egypt #fashionegypt", "image_url": None, "timestamp": _ts(16)},
        {"post_id": "OR004", "username": "orientalchic_eg", "likes": 1420, "comments_count": 71,
         "caption": "شرقي وعصري من مصر 🌙 #fashionegypt", "image_url": None, "timestamp": _ts(8)},
        {"post_id": "CT004", "username": "cairo_trendy_girls", "likes": 1180, "comments_count": 61,
         "caption": "بنات القاهرة ترندي 💕 #fashionegypt Egypt", "image_url": None, "timestamp": _ts(11)},
        {"post_id": "NV004", "username": "nova_fashion_eg", "likes": 1560, "comments_count": 78,
         "caption": "Nova Fashion Egypt | أحدث الموديلات #fashionegypt", "image_url": None, "timestamp": _ts(13)},
        {"post_id": "MS004", "username": "misr_style_girls", "likes": 690, "comments_count": 35,
         "caption": "مصر ستايل | أوردر أونلاين #fashionegypt Cairo", "image_url": None, "timestamp": _ts(20)},
        {"post_id": "AM005", "username": "abaya_masr", "likes": 810, "comments_count": 41,
         "caption": "عبايات مصر | fashionegypt | Cairo delivery", "image_url": None, "timestamp": _ts(22)},
    ],
}

_MEN_BY_HASHTAG: Dict[str, List[Dict[str, Any]]] = {
    "mensfashionegypt": [
        {"post_id": "SC001", "username": "streetwear_cairo", "likes": 2100, "comments_count": 115,
         "caption": "استريت وير القاهرة 🔥 Cairo Egypt #mensfashionegypt", "image_url": None, "timestamp": _ts(1)},
        {"post_id": "SC002", "username": "streetwear_cairo", "likes": 1870, "comments_count": 98,
         "caption": "لوك مصري شبابي ✨ أوردر دلوقتي #mensfashionegypt", "image_url": None, "timestamp": _ts(4)},
        {"post_id": "CG001", "username": "cairo_gents", "likes": 3100, "comments_count": 172,
         "caption": "Cairo Gents - الإطلالة الرجولية المصرية 🎩 #mensfashionegypt", "image_url": None, "timestamp": _ts(3)},
        {"post_id": "CG002", "username": "cairo_gents", "likes": 2850, "comments_count": 154,
         "caption": "Luxury menswear Egypt | القاهرة 2024 #mensfashionegypt", "image_url": None, "timestamp": _ts(7)},
        {"post_id": "ME001", "username": "menswear_egypt", "likes": 1550, "comments_count": 82,
         "caption": "ملابس رجالي مصرية فاخرة 👔 Cairo #mensfashionegypt", "image_url": None, "timestamp": _ts(2)},
        {"post_id": "ME002", "username": "menswear_egypt", "likes": 1320, "comments_count": 70,
         "caption": "Egypt menswear collection 2024 #mensfashionegypt", "image_url": None, "timestamp": _ts(6)},
        {"post_id": "SL001", "username": "sharp_looks_eg", "likes": 1200, "comments_count": 63,
         "caption": "Sharp Looks Egypt 🎯 Cairo fashion #mensfashionegypt", "image_url": None, "timestamp": _ts(5)},
        {"post_id": "SL002", "username": "sharp_looks_eg", "likes": 1380, "comments_count": 72,
         "caption": "Egypt sharp menswear | متاح للأوردر #mensfashionegypt", "image_url": None, "timestamp": _ts(20)},
        {"post_id": "CC001", "username": "cairo_classic_men", "likes": 1750, "comments_count": 90,
         "caption": "كلاسيك رجالي القاهرة 👔 | Egyptian elegance #mensfashionegypt", "image_url": None, "timestamp": _ts(4)},
        {"post_id": "CC002", "username": "cairo_classic_men", "likes": 1580, "comments_count": 81,
         "caption": "Cairo Classic Men | موضة رجالية راقية #mensfashionegypt 🇪🇬", "image_url": None, "timestamp": _ts(9)},
    ],
    "streetwearegypt": [
        {"post_id": "SC003", "username": "streetwear_cairo", "likes": 2350, "comments_count": 134,
         "caption": "Cairo streetwear drops 2024 🇪🇬 #streetwearegypt", "image_url": None, "timestamp": _ts(8)},
        {"post_id": "SC004", "username": "streetwear_cairo", "likes": 1650, "comments_count": 87,
         "caption": "استايل مصري شبابي جامد 💯 #streetwearegypt", "image_url": None, "timestamp": _ts(12)},
        {"post_id": "EU001", "username": "egypt_urban_style", "likes": 1900, "comments_count": 100,
         "caption": "Urban Egypt style 🔥 Cairo #streetwearegypt", "image_url": None, "timestamp": _ts(2)},
        {"post_id": "EU002", "username": "egypt_urban_style", "likes": 1650, "comments_count": 86,
         "caption": "استايل شبابي مصري عصري 💪 مصر #streetwearegypt", "image_url": None, "timestamp": _ts(8)},
        {"post_id": "NS001", "username": "nile_street_style", "likes": 1450, "comments_count": 74,
         "caption": "نايل ستريت ستايل 🔥 Cairo Egypt #streetwearegypt", "image_url": None, "timestamp": _ts(3)},
        {"post_id": "NS002", "username": "nile_street_style", "likes": 1680, "comments_count": 87,
         "caption": "Nile Street - Egyptian streetwear culture #streetwearegypt", "image_url": None, "timestamp": _ts(7)},
        {"post_id": "SL003", "username": "sharp_looks_eg", "likes": 1050, "comments_count": 55,
         "caption": "إطلالة حادة وشيك | مصر #streetwearegypt", "image_url": None, "timestamp": _ts(13)},
        {"post_id": "EU003", "username": "egypt_urban_style", "likes": 2100, "comments_count": 112,
         "caption": "Egypt urban wear | Cairo 2024 #streetwearegypt", "image_url": None, "timestamp": _ts(13)},
        {"post_id": "NS003", "username": "nile_street_style", "likes": 1320, "comments_count": 68,
         "caption": "ستريت وير من ضفاف النيل 🏙️ #streetwearegypt Egypt", "image_url": None, "timestamp": _ts(15)},
        {"post_id": "EC001", "username": "egypt_casual_wear", "likes": 980, "comments_count": 51,
         "caption": "Egypt Casual 🇪🇬 | everyday Cairo style #streetwearegypt", "image_url": None, "timestamp": _ts(6)},
    ],
    "menfashionegypt": [
        {"post_id": "ME003", "username": "menswear_egypt", "likes": 1780, "comments_count": 93,
         "caption": "استايل رجالي مصري أصيل 🇪🇬 #menfashionegypt", "image_url": None, "timestamp": _ts(10)},
        {"post_id": "ME004", "username": "menswear_egypt", "likes": 1400, "comments_count": 75,
         "caption": "كلكشن صيف 2024 | مصر #menfashionegypt", "image_url": None, "timestamp": _ts(15)},
        {"post_id": "GM001", "username": "giza_men_fashion", "likes": 870, "comments_count": 44,
         "caption": "موضة رجالي الجيزة | Giza Egypt #menfashionegypt", "image_url": None, "timestamp": _ts(4)},
        {"post_id": "GM002", "username": "giza_men_fashion", "likes": 960, "comments_count": 51,
         "caption": "Egypt Giza fashion drops #menfashionegypt", "image_url": None, "timestamp": _ts(16)},
        {"post_id": "CG003", "username": "cairo_gents", "likes": 3300, "comments_count": 188,
         "caption": "جنتلمان مصري بامتياز 🇪🇬 Cairo style #menfashionegypt", "image_url": None, "timestamp": _ts(11)},
        {"post_id": "EU004", "username": "egypt_urban_style", "likes": 1450, "comments_count": 76,
         "caption": "لوك يومي جامد 🔥 توصيل مصر #menfashionegypt", "image_url": None, "timestamp": _ts(19)},
        {"post_id": "AF001", "username": "alex_fashion_men", "likes": 1120, "comments_count": 58,
         "caption": "Alex Fashion Men | موضة رجالية الاسكندرية 🌊 #menfashionegypt", "image_url": None, "timestamp": _ts(5)},
        {"post_id": "AF002", "username": "alex_fashion_men", "likes": 1290, "comments_count": 67,
         "caption": "إسكندرية مصر | رجالي شيك #menfashionegypt Egypt", "image_url": None, "timestamp": _ts(10)},
        {"post_id": "EC002", "username": "egypt_casual_wear", "likes": 1080, "comments_count": 56,
         "caption": "كاجوال مصري | Cairo everyday look #menfashionegypt", "image_url": None, "timestamp": _ts(8)},
        {"post_id": "CC003", "username": "cairo_classic_men", "likes": 1640, "comments_count": 84,
         "caption": "Cairo Classic Men - رجالي راقي وعملي #menfashionegypt 🇪🇬", "image_url": None, "timestamp": _ts(13)},
    ],
    "menswearegypt": [
        {"post_id": "SC005", "username": "streetwear_cairo", "likes": 2200, "comments_count": 121,
         "caption": "لوك جامد وكلاسيك | القاهرة - مصر #menswearegypt", "image_url": None, "timestamp": _ts(17)},
        {"post_id": "CG004", "username": "cairo_gents", "likes": 2700, "comments_count": 145,
         "caption": "Classic Egyptian gentleman | Cairo #menswearegypt", "image_url": None, "timestamp": _ts(18)},
        {"post_id": "ME005", "username": "menswear_egypt", "likes": 1650, "comments_count": 88,
         "caption": "موضة الرجل المصري 💫 #menswearegypt", "image_url": None, "timestamp": _ts(20)},
        {"post_id": "NS004", "username": "nile_street_style", "likes": 1240, "comments_count": 63,
         "caption": "Nile Street drops | Egypt menswear #menswearegypt", "image_url": None, "timestamp": _ts(11)},
        {"post_id": "GM003", "username": "giza_men_fashion", "likes": 820, "comments_count": 43,
         "caption": "استايل مصري رجولي | الجيزة #menswearegypt", "image_url": None, "timestamp": _ts(23)},
        {"post_id": "AF003", "username": "alex_fashion_men", "likes": 1450, "comments_count": 74,
         "caption": "Alexandria Egypt menswear 🌊 | #menswearegypt أناقة الساحل", "image_url": None, "timestamp": _ts(7)},
        {"post_id": "EC003", "username": "egypt_casual_wear", "likes": 1150, "comments_count": 59,
         "caption": "Egypt Casual Wear | مريح وشيك #menswearegypt Cairo", "image_url": None, "timestamp": _ts(14)},
        {"post_id": "CC004", "username": "cairo_classic_men", "likes": 1920, "comments_count": 98,
         "caption": "كايرو كلاسيك | توصيل مصر كلها 🇪🇬 #menswearegypt", "image_url": None, "timestamp": _ts(6)},
        {"post_id": "EU005", "username": "egypt_urban_style", "likes": 1800, "comments_count": 95,
         "caption": "Egyptian urban fashion | #menswearegypt Cairo", "image_url": None, "timestamp": _ts(25)},
        {"post_id": "SL004", "username": "sharp_looks_eg", "likes": 1320, "comments_count": 69,
         "caption": "Sharp Looks | إطلالة رجولية حادة #menswearegypt 🇪🇬", "image_url": None, "timestamp": _ts(17)},
    ],
    "egyptmensfashion": [
        {"post_id": "SC006", "username": "streetwear_cairo", "likes": 1980, "comments_count": 104,
         "caption": "Egypt urban streetwear | Cairo vibes 🔥 #egyptmensfashion", "image_url": None, "timestamp": _ts(22)},
        {"post_id": "ME006", "username": "menswear_egypt", "likes": 1200, "comments_count": 63,
         "caption": "Egyptian menswear | Cairo luxury #egyptmensfashion", "image_url": None, "timestamp": _ts(26)},
        {"post_id": "CG005", "username": "cairo_gents", "likes": 3050, "comments_count": 167,
         "caption": "استايل رجالي كلاسيك ✨ مصر #egyptmensfashion", "image_url": None, "timestamp": _ts(24)},
        {"post_id": "GM004", "username": "giza_men_fashion", "likes": 740, "comments_count": 38,
         "caption": "كلكشن رجالي | الجيزة - مصر #egyptmensfashion", "image_url": None, "timestamp": _ts(9)},
        {"post_id": "EU006", "username": "egypt_urban_style", "likes": 1620, "comments_count": 85,
         "caption": "Egyptian urban fashion community #egyptmensfashion Cairo", "image_url": None, "timestamp": _ts(17)},
        {"post_id": "AF004", "username": "alex_fashion_men", "likes": 1080, "comments_count": 55,
         "caption": "Alex - Egypt men's fashion from the coast #egyptmensfashion", "image_url": None, "timestamp": _ts(16)},
        {"post_id": "EC004", "username": "egypt_casual_wear", "likes": 1220, "comments_count": 63,
         "caption": "مصر كاجوال | Cairo daily style #egyptmensfashion", "image_url": None, "timestamp": _ts(12)},
        {"post_id": "NS005", "username": "nile_street_style", "likes": 1390, "comments_count": 71,
         "caption": "ستريت ستايل النيل | Egyptian men #egyptmensfashion", "image_url": None, "timestamp": _ts(20)},
        {"post_id": "CC005", "username": "cairo_classic_men", "likes": 1480, "comments_count": 76,
         "caption": "كلاسيك مصري راقي | Cairo Gents vibes #egyptmensfashion", "image_url": None, "timestamp": _ts(18)},
        {"post_id": "SL005", "username": "sharp_looks_eg", "likes": 1160, "comments_count": 60,
         "caption": "Sharp Egypt | رجالي أنيق #egyptmensfashion 🎩", "image_url": None, "timestamp": _ts(24)},
    ],
}

_WOMEN_HASHTAGS = set(_WOMEN_BY_HASHTAG.keys())
_MEN_HASHTAGS = set(_MEN_BY_HASHTAG.keys())


def get_mock_hashtag_posts(hashtag: str, limit: int) -> List[Dict[str, Any]]:
    tag = hashtag.lower().strip("#")
    if tag in _WOMEN_BY_HASHTAG:
        posts = _WOMEN_BY_HASHTAG[tag]
    elif tag in _MEN_BY_HASHTAG:
        posts = _MEN_BY_HASHTAG[tag]
    else:
        posts = list(_WOMEN_BY_HASHTAG.values())[0]
    return [dict(p, hashtag_source=hashtag) for p in posts[:limit]]


# ---------------------------------------------------------------------------
# Profile data  (returned by _scrape_profile_sync)
# ---------------------------------------------------------------------------

def get_mock_profile(username: str) -> Dict[str, Any]:
    _PROFILES: Dict[str, Dict[str, Any]] = {
        # Women's brands
        "zeenayeg": {
            "full_name": "Zeena Egypt Fashion", "followers": 48700, "following": 312, "post_count": 284,
            "biography": "Egyptian women's fashion | Cairo 🇪🇬 | DM to order | توصيل لكل مصر",
            "is_private": False, "is_business": True,
        },
        "modashe_official": {
            "full_name": "MoDaShe Official", "followers": 91500, "following": 430, "post_count": 610,
            "biography": "Modest fashion Egypt | Cairo | #hijabfashion | Delivery anywhere in Egypt 🇪🇬",
            "is_private": False, "is_business": True,
        },
        "luxe_egypt_fashion": {
            "full_name": "Luxe Egypt Fashion", "followers": 76300, "following": 215, "post_count": 445,
            "biography": "Luxury women's fashion | Cairo Egypt | بوتيك فاخر",
            "is_private": False, "is_business": True,
        },
        "hijabista_cairo": {
            "full_name": "Hijabista Cairo", "followers": 35200, "following": 256, "post_count": 320,
            "biography": "Hijab fashion Cairo Egypt | ستايل حجاب القاهرة | DM for orders",
            "is_private": False, "is_business": False,
        },
        "nour_boutique_eg": {
            "full_name": "Nour Boutique Egypt", "followers": 22400, "following": 187, "post_count": 195,
            "biography": "بوتيك نور | القاهرة مصر | Women's fashion | Order via DM",
            "is_private": False, "is_business": True,
        },
        "abaya_masr": {
            "full_name": "Abaya Masr", "followers": 19800, "following": 142, "post_count": 178,
            "biography": "عبايات مصرية فاخرة | Cairo & Alexandria | توصيل مصر كلها",
            "is_private": False, "is_business": True,
        },
        "style_by_sara_eg": {
            "full_name": "Style by Sara | Egypt", "followers": 14200, "following": 890, "post_count": 212,
            "biography": "Sara's fashion picks | Cairo Egypt | #fashionblogger مصر",
            "is_private": False, "is_business": False,
        },
        "cairo_trendy_girls": {
            "full_name": "Cairo Trendy Girls", "followers": 28600, "following": 305, "post_count": 267,
            "biography": "Trendy fashion for Egyptian girls | Cairo 🇪🇬 | DM to order",
            "is_private": False, "is_business": True,
        },
        "nova_fashion_eg": {
            "full_name": "Nova Fashion Egypt", "followers": 33400, "following": 241, "post_count": 310,
            "biography": "Nova Fashion | أحدث موديلات مصر | Cairo delivery | نوفا فاشون مصر 🌟",
            "is_private": False, "is_business": True,
        },
        "ila_modest_eg": {
            "full_name": "Ila Modest Egypt", "followers": 26800, "following": 198, "post_count": 245,
            "biography": "Ila Modest Wear | إيلا للأزياء المحتشمة | مصر - القاهرة | Delivery Egypt",
            "is_private": False, "is_business": True,
        },
        "misr_style_girls": {
            "full_name": "Misr Style Girls", "followers": 17500, "following": 320, "post_count": 188,
            "biography": "مصر ستايل بنات | Egyptian girls fashion | Cairo Egypt 🇪🇬",
            "is_private": False, "is_business": False,
        },
        "orientalchic_eg": {
            "full_name": "Oriental Chic Egypt", "followers": 41200, "following": 178, "post_count": 356,
            "biography": "Oriental Chic | أوريانتال شيك مصر | موضة شرقية عصرية | Cairo Egypt",
            "is_private": False, "is_business": True,
        },
        # Men's brands
        "streetwear_cairo": {
            "full_name": "Streetwear Cairo", "followers": 63400, "following": 278, "post_count": 520,
            "biography": "Cairo's #1 streetwear brand 🔥 | Egypt | سترويت وير القاهرة",
            "is_private": False, "is_business": True,
        },
        "cairo_gents": {
            "full_name": "Cairo Gents", "followers": 87600, "following": 320, "post_count": 680,
            "biography": "Gentlemen's fashion Cairo Egypt | كايرو جنتس | Luxury menswear",
            "is_private": False, "is_business": True,
        },
        "menswear_egypt": {
            "full_name": "Menswear Egypt", "followers": 41200, "following": 198, "post_count": 385,
            "biography": "Premium Egyptian menswear | Cairo Giza | ملابس رجالي فاخرة 🇪🇬",
            "is_private": False, "is_business": True,
        },
        "egypt_urban_style": {
            "full_name": "Egypt Urban Style", "followers": 52300, "following": 415, "post_count": 430,
            "biography": "Urban fashion Egypt | Cairo street style 🔥 | أوردر أونلاين",
            "is_private": False, "is_business": False,
        },
        "sharp_looks_eg": {
            "full_name": "Sharp Looks Egypt", "followers": 24100, "following": 167, "post_count": 203,
            "biography": "Sharp menswear Egypt | Cairo | إطلالات رجالية حادة | DM for orders",
            "is_private": False, "is_business": True,
        },
        "giza_men_fashion": {
            "full_name": "Giza Men Fashion", "followers": 17900, "following": 225, "post_count": 165,
            "biography": "Men's fashion Giza Egypt | موضة رجالي الجيزة | WhatsApp orders",
            "is_private": False, "is_business": True,
        },
        "cairo_classic_men": {
            "full_name": "Cairo Classic Men", "followers": 38500, "following": 190, "post_count": 295,
            "biography": "Cairo Classic Men | كلاسيك رجالي القاهرة | Egyptian elegance 👔 | DM",
            "is_private": False, "is_business": True,
        },
        "nile_street_style": {
            "full_name": "Nile Street Style", "followers": 44700, "following": 334, "post_count": 378,
            "biography": "Nile Street - نايل ستريت | Egyptian streetwear culture | Cairo 🏙️",
            "is_private": False, "is_business": True,
        },
        "alex_fashion_men": {
            "full_name": "Alex Fashion Men", "followers": 29300, "following": 261, "post_count": 248,
            "biography": "Alex Fashion Men | موضة رجالية الاسكندرية 🌊 | Egypt | DM for orders",
            "is_private": False, "is_business": True,
        },
        "egypt_casual_wear": {
            "full_name": "Egypt Casual Wear", "followers": 21600, "following": 302, "post_count": 195,
            "biography": "Egypt Casual Wear | مريح وشيك 🇪🇬 | Cairo everyday fashion | Order online",
            "is_private": False, "is_business": True,
        },
    }

    default = {
        "full_name": username.replace("_", " ").title(),
        "biography": f"Egyptian fashion brand | Cairo Egypt 🇪🇬",
        "followers": 15000, "following": 200, "post_count": 150,
        "is_private": False, "is_business": True,
    }
    base = _PROFILES.get(username, default)
    posts = _build_mock_posts(username, base["post_count"])
    captions = [p["caption"] for p in posts if p.get("caption")]

    return {
        "username": username,
        "full_name": base["full_name"],
        "biography": base["biography"],
        "followers": base["followers"],
        "following": base["following"],
        "post_count": base["post_count"],
        "profile_pic_url": None,
        "is_private": base["is_private"],
        "is_business": base["is_business"],
        "sample_captions": captions[:10],
        "posts": posts,
        "scraped_at": _NOW.isoformat(),
    }


def _build_mock_posts(username: str, post_count: int) -> List[Dict[str, Any]]:
    _CAPTIONS = [
        f"كولكشن جديد وصل! 🔥 | {username} | Egypt fashion #egyptfashion",
        "استايل جامد وشيك 💫 | توصيل لكل مصر | #cairo",
        "موضة مصرية 2024 🇪🇬 | أوردر دلوقتي | #fashionegypt",
        "Egypt fashion drops | Cairo | بسعر حلو جداً #style",
        "لوك يومي جامد | القاهرة - الجيزة | #egyptfashion",
    ]
    _COMMENTS = [
        [{"commenter": "user_eg1", "text": "حلو جداً ❤️", "commented_at": _ts(1)}],
        [{"commenter": "cairo_shopper", "text": "السعر إيه؟", "commented_at": _ts(2)}],
        [{"commenter": "fashion_lover_eg", "text": "أحلى ستايل في مصر 🔥", "commented_at": _ts(1)}],
        [{"commenter": "nile_fashion", "text": "هوصل إمتى؟ أنا في الإسكندرية", "commented_at": _ts(3)}],
        [{"commenter": "eg_trendy", "text": "جميل جداً 😍", "commented_at": _ts(2)}],
    ]
    import random
    rng = random.Random(hash(username))
    n = min(5, post_count)
    posts = []
    for i in range(n):
        likes = rng.randint(400, 3500)
        posts.append({
            "post_id": f"{username[:4].upper()}{1000 + i}",
            "username": username,
            "caption": _CAPTIONS[i % len(_CAPTIONS)],
            "likes": likes,
            "comments_count": rng.randint(20, max(21, likes // 12)),
            "image_url": None,
            "timestamp": _ts(i * 4 + rng.randint(0, 3)),
            "is_video": False,
            "location": "Cairo, Egypt",
            "comments": _COMMENTS[i % len(_COMMENTS)],
        })
    return posts


# ---------------------------------------------------------------------------
# Additional mocks used by IGScraperFacade as last-resort fallbacks.
# These intentionally return well-shaped but deterministic data so the
# pipeline never crashes during local development without IG credentials.
# ---------------------------------------------------------------------------

def get_mock_post(url_or_shortcode: str) -> Dict[str, Any]:
    """Build a single canonical post dict from a URL or shortcode."""
    import re
    m = re.search(r"instagram\.com/(?:p|reel|tv)/([A-Za-z0-9_-]+)", url_or_shortcode or "")
    shortcode = m.group(1) if m else (url_or_shortcode or "DEMO00000")[:11]
    username = "demo_egypt_brand"
    posts = _build_mock_posts(username, post_count=1)
    if not posts:
        return {
            "success":      True,
            "url":          f"https://www.instagram.com/p/{shortcode}/",
            "shortcode":    shortcode,
            "username":     username,
            "caption":      "ديمو بوست — مفيش بيانات حقيقية",
            "likes":        0,
            "comments_count": 0,
            "content_type": "image",
            "is_video":     False,
        }
    p = posts[0]
    return {
        "success":         True,
        "url":             f"https://www.instagram.com/p/{shortcode}/",
        "shortcode":       shortcode,
        "post_id":         p["post_id"],
        "content_type":    "video" if p.get("is_video") else "image",
        "caption":         p["caption"],
        "hashtags":        [],
        "mentions":        [],
        "image_url":       p.get("image_url"),
        "thumbnail_url":   p.get("image_url"),
        "video_url":       None,
        "likes":           p["likes"],
        "comments_count":  p["comments_count"],
        "views":           0,
        "posted_at":       p["timestamp"],
        "username":        username,
        "followers":       8500,
        "engagement_rate": round(p["likes"] / 8500 * 100, 4),
        "viral_score":     50.0,
        "audio_name":      None,
        "location":        p.get("location"),
        "is_verified":     False,
        "is_sponsored":    False,
        "comments":        p.get("comments", []),
    }


def get_mock_niche_brands(niche: str, *, limit: int = 10) -> List[Dict[str, Any]]:
    """Return a deterministic small list of brand-shaped dicts for a niche."""
    import random
    rng = random.Random(hash((niche or "default").lower()))
    base_names = [
        "cairoloom",     "nile_threads",   "alex_atelier",   "soug_eg",
        "habibi_basics", "maadi_market",   "korba_kids",     "zamalek_studio",
        "delta_denim",   "sahara_silks",   "redseaboards",   "fayoum_finds",
    ]
    rng.shuffle(base_names)
    brands: List[Dict[str, Any]] = []
    for i, name in enumerate(base_names[:limit]):
        avg_likes = rng.randint(800, 6500)
        followers = rng.randint(5_000, 250_000)
        brands.append({
            "username":         name,
            "total_engagement": avg_likes * 5,
            "post_count":       5,
            "hashtag_sources":  [niche.lower(), f"{niche.lower()}egypt"],
            "avg_likes":        float(avg_likes),
            "followers":        followers,
            "rank_score":       round(avg_likes * (1 + min(followers / 100_000, 1.0)), 2),
        })
    brands.sort(key=lambda x: x["rank_score"], reverse=True)
    return brands
