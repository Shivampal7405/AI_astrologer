import swisseph as swe
from datetime import datetime, timedelta
from math import ceil

class Vocabulary():
    def name(self, key, lang = 'en'):
        if key in self.dict:
            return str(key) 
        return '' 
    
class LambdaVocabulary(Vocabulary):
    def __init__(self, fn):
        self.fn = fn
    def name(self, key, lang = 'en'):
        return self.fn(key, lang)
      
class NamedVocabulary(Vocabulary):
    def __init__(self, dict):
        self.dict = dict
    def name(self, key, lang = 'en'):
        if (isinstance(self.dict[lang], dict) and key in self.dict[lang]) or (isinstance(self.dict[lang], list) and key < len(self.dict[lang])):
            return f"{self.dict[lang][key]}"
        return f"{key}" 
    
SHAK_SAMVAT_IDX = 0
RITU_IDX = 1
MASA_IDX = 2
PAKSH_IDX = 3
TITHI_IDX = 4
VAAR_IDX = 5
KARAN_IDX = 6
NAKSHATRA_IDX = 7
YOG_IDX = 8
SUN_RASHI_IDX = 9
AMANTA_MASA_IDX = 10
PURNIMANTA_MASA_IDX = 11
VIKRAM_SAMVAT_IDX = 12
MOON_RASHI_IDX = 13
SUN_RISE = 14
SUN_SET = 15
MOON_RISE = 16
MOON_SET = 17
SOLAR_DAY_IDX = 18
SOLAR_NIGHT_IDX = 19
LUNAR_DAY_IDX = 20
LUNAR_NIGHT_IDX = 21
NAKSHATRA_PADA_IDX = 22
RASHI_IDX = 23
LAST_SANKRANTI = 24
LAST_PURNIMA = 25
LAST_AMAVASYA = 26
NEXT_SANKRANTI = 27
NEXT_PURNIMA = 28
NEXT_AMAVASYA = 29
ABHIJIT_MUHURTA_IDX = 30
DUR_MUHURTA_IDX = 31
RAHU_KALA_IDX = 32
GULIKAI_KALA_IDX = 33
YAMAGANDA_IDX = 34
SUN_RISE_VEDIC = 35
SUN_SET_VEDIC = 36
MOON_RISE_VEDIC = 37
MOON_SET_VEDIC = 38

# english and hindi names
NAMES = NamedVocabulary({
    'en': [
        'Shak Samvat', 
        'Season (Ritu)', 
        'Month (Masa)', 
        'Fortnight (Paksha)', 
        'Tithi',  
        'Day (Var)', 
        'Karana',
        'Nakshatra',
        'Yoga',
        'Sun Sign (Rashi)',
        'Amanta Month',
        'Purnimanta Month',
        'Vikram Samvat',
        'Moon Sign (Rashi)',
        'Sun Rise',
        'Sun Set',
        'Moon Rise',
        'Moon Set',
        'Solar Day',
        'Solar Night',
        'Lunar Day',
        'Lunar Night',
        'Nakshatra Pada',
        'Sign (Rashi)',
        'Last Sankranti',
        'Last Purnima',
        'Last Amavasya',
        'Next Sankranti',
        'Next Purnima',
        'Next Amavasya',
        'Abhijit Muhurta',
        'Dur Muhurta',
        'Rahu Kala',
        'Gulikai Kala',
        'Yamaganda',
        'Vedic Sun Rise',
        'Vedic Sun Set',
        'Vedic Moon Rise',
        'Vedic Moon Set'
        
    ],
    'hi': [
        'शक संवत',
        'ऋतु', 
        'मास (माह)', 
        'पक्ष',
        'तिथि',
        'वार', 
        'करण',
        'नक्षत्र', 
        'योग',
        'सूर्य राशि',
        'अमांत मास (माह)',
        'पूर्णिमांत मास (माह)',
        'विक्रम संवत',
        'चंद्र राशि',
        'सूर्योदय',
        'सूर्यास्त',
        'चंद्रोदय',
        'चंद्रास्त',
        'सूर्य दिवस',
        'सूर्य रात्रि',
        'चंद्र दिवस',
        'चंद्र रात्रि', 
        'नक्षत्र पद',
        'राशि',
        'पिछली संक्रांति',
        'पिछली पूर्णिमा',
        'पिछली अमावस्या',
        'अगली संक्रांति',
        'अगली पूर्णिमा',
        'अगली अमावस्या',
        'अभिजित मुहूर्त',
        'दुर मुहूर्त',
        'राहु काल',
        'गुलिक काल',
        'यमगंड',
        'वैदिक सूर्योदय',
        'वैदिक सूर्यास्त',
        'वैदिक चंद्रोदय',
        'वैदिक चंद्रास्त'
    ]
})

SHAK_SAMVAT_NAMES = LambdaVocabulary(lambda key, lang: f"{key} - {SAMVAT_NAMES.name(int((key + 12) % 60), lang)}")
VIKRAM_SAMVAT_NAMES = LambdaVocabulary(lambda key, lang: f"{key} - {SAMVAT_NAMES.name(int((key + 10) % 60), lang)}")
# Samvatsara (60-year cycle names)
SAMVAT_NAMES = NamedVocabulary({
    'en': [
        "Akshaya", "Prabhava", "Vibhava", "Shukla", "Pramoda", "Prajapati", 
        "Angirasa", "Shrimukha", "Bhava", "Yuva", "Dhatri", "Ishvara", 
        "Bahudhanya", "Pramadhi", "Vikrama", "Vrisha", "Citrabhanu", 
        "Svabhanu", "Taran", "Parthiva", "Vyaya", "Sarvajit", "Sarvadhari", 
        "Virodhi", "Vikriti", "Khara", "Nandana", "Vijaya", "Jaya", 
        "Manmatha", "Durmukhi", "Hevilambi", "Vilambi", "Vikari", "Sharvari", 
        "Plava", "Shubhakrit", "Shobhakrit", "Krodhi", "Vishvavasu", 
        "Parabhava", "Plavanga", "Kilaka", "Saumya", "Sadharana", 
        "Virodhikriti", "Paridhavi", "Pramadicha", "Ananda", "Rakshasa", 
        "Nala", "Pingala", "Kalayukti", "Siddharthi", "Raudra", "Durmati", 
        "Dundubhi", "Rudhirodgari", "Raktakshi", "Krodhana"
    ],
    'hi': [
        "अक्षय", "प्रभव", "विभव", "शुक्ल", "प्रमोद", "प्रजापति", 
        "अंगिरस", "श्रीमुख", "भाव", "युवा", "धात्री", "ईश्वर", 
        "बहुधान्य", "प्रमाधि", "विक्रम", "वृष", "चित्रभानु", 
        "स्वभानु", "तारण", "पार्थिव", "व्यय", "सर्वजित", "सर्वधारी", 
        "विरोधी", "विकृति", "खर", "नंदन", "विजय", "जय", 
        "मनमथ", "दुर्मुखी", "हेविलंबी", "विलंबी", "विकारी", "शारवरी", 
        "प्लव", "शुभकृत", "शोभकृत", "क्रोधी", "विश्वावसु", 
        "पराभव", "प्लवंग", "कीलक", "सौम्य", "साधारण", 
        "विरोधिकृति", "परिधावी", "प्रमादीच", "आनंद", "राक्षस", 
        "नल", "पिंगल", "कालयुक्त", "सिद्धार्थी", "रौद्र", "दुर्मति", 
        "दुंदुभी", "रुधिरोद्गारी", "रक्ताक्षी", "क्रोधन"
    ]
})



# Ritu (Seasons)
RITU_NAMES = NamedVocabulary({
    'en': [
        "Vasant (Spring)", "Grishma (Summer)", "Varsha (Monsoon)", 
        "Sharad (Autumn)", "Hemant (Pre-winter)", "Shishir (Winter)"
    ],
    'hi': [
        "वसंत", "ग्रीष्म", "वर्षा", "शरद", "हेमंत", "शिशिर"
    ]
})

# Masa (Months in Hindu calendar)
MASA_NAMES = NamedVocabulary({
    'en': [
        "Chaitra", "Vaishakha", "Jyeshtha", "Ashadha", "Shravana", "Bhadrapada", 
        "Ashwin", "Kartika", "Margashirsha", "Pausha", "Magha", "Phalguna"
    ],
    'hi': [
        "चैत्र", "वैशाख", "ज्येष्ठ", "आषाढ़", "श्रावण", "भाद्रपद", 
        "आश्विन", "कार्तिक", "मार्गशीर्ष", "पौष", "माघ", "फाल्गुन"
    ]
})

#Pakshas (Two Lunar Fortnights)
PAKSH_NAMES = NamedVocabulary({
    'en': [
        "Shukla Paksha (Waxing Moon)", 
        "Krishna Paksha (Waning Moon)"
    ],
    'hi': [
        "शुक्ल पक्ष", 
        "कृष्ण पक्ष"
    ]
})


# Complete list of 30 Tithis (15 Shukla Paksha + 15 Krishna Paksha)
TITHI_NAMES = NamedVocabulary({
    'en': [
        "Pratipada", "Dvitiya", "Tritiya", "Chaturthi", "Panchami", "Shashthi", 
        "Saptami", "Ashtami", "Navami", "Dashami", "Ekadashi", "Dvadashi", 
        "Trayodashi", "Chaturdashi", "Purnima", "Pratipada", "Dvitiya", "Tritiya", 
        "Chaturthi", "Panchami", "Shashthi", "Saptami", "Ashtami", "Navami", 
        "Dashami", "Ekadashi", "Dvadashi", "Trayodashi", "Chaturdashi", "Amavasya"
    ],
    'hi': [
        "प्रतिपदा", "द्वितीया", "तृतीया", "चतुर्थी", "पंचमी", "षष्ठी", 
        "सप्तमी", "अष्टमी", "नवमी", "दशमी", "एकादशी", "द्वादशी", 
        "त्रयोदशी", "चतुर्दशी", "पूर्णिमा", "प्रतिपदा", "द्वितीया", "तृतीया", 
        "चतुर्थी", "पंचमी", "षष्ठी", "सप्तमी", "अष्टमी", "नवमी", 
        "दशमी", "एकादशी", "द्वादशी", "त्रयोदशी", "चतुर्दशी", "अमावस्या"
    ]
})

# Var (Days of the week)
VAAR_NAMES = NamedVocabulary({
    'en': [
        "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"
    ],
    'hi': [
        "रविवार", "सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार"
    ]
})

# Complete list of 60 Karanas (11 recurring + 7 fixed, repeating pattern for a 60-part cycle)
KARAN_NAMES = NamedVocabulary({
    'en': [
        "Kimstughna", # 0 fixed
        "Bava", "Balava", "Kaulava", "Taitila", "Garaja", "Vanija", "Vishti",  # 1-7
        "Bava", "Balava", "Kaulava", "Taitila", "Garaja", "Vanija", "Vishti",  # 8-14
        "Bava", "Balava", "Kaulava", "Taitila", "Garaja", "Vanija", "Vishti",  # 15-21
        "Bava", "Balava", "Kaulava", "Taitila", "Garaja", "Vanija", "Vishti",  # 22-28
        "Bava", "Balava", "Kaulava", "Taitila", "Garaja", "Vanija", "Vishti",  # 29-35
        "Bava", "Balava", "Kaulava", "Taitila", "Garaja", "Vanija", "Vishti",  # 36-42
        "Bava", "Balava", "Kaulava", "Taitila", "Garaja", "Vanija", "Vishti",  # 43-49
        "Bava", "Balava", "Kaulava", "Taitila", "Garaja", "Vanija", "Vishti",  # 50-56
        "Shakuni", "Chatushpada", "Naga"  # 57-59 (Fixed Karanas)
    ],
    'hi': [
        "किंस्तुघ्न", # 0 fixed
        "बव", "बालव", "कौलव", "तैतिल", "गरज", "वणिज", "विष्टि (भद्रा)",  # 1-7
        "बव", "बालव", "कौलव", "तैतिल", "गरज", "वणिज", "विष्टि (भद्रा)",  # 8-14
        "बव", "बालव", "कौलव", "तैतिल", "गरज", "वणिज", "विष्टि (भद्रा)",  # 15-21
        "बव", "बालव", "कौलव", "तैतिल", "गरज", "वणिज", "विष्टि (भद्रा)",  # 22-28
        "बव", "बालव", "कौलव", "तैतिल", "गरज", "वणिज", "विष्टि (भद्रा)",  # 29-35
        "बव", "बालव", "कौलव", "तैतिल", "गरज", "वणिज", "विष्टि (भद्रा)",  # 36-42
        "बव", "बालव", "कौलव", "तैतिल", "गरज", "वणिज", "विष्टि (भद्रा)",  # 43-49
        "बव", "बालव", "कौलव", "तैतिल", "गरज", "वणिज", "विष्टि (भद्रा)",  # 50-56
        "शकुनि", "चतुष्पद", "नाग"  # 57-59 (Fixed Karanas)
    ]
})


#Nakshatras (27 Nakshatras in total)
NAKSHATRA_NAMES = NamedVocabulary({
    'en': [
        "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashirsha", "Ardra", 
        "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni", 
        "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha", 
        "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", 
        "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"
    ],
    'hi': [
        "अश्विनी", "भरणी", "कृत्तिका", "रोहिणी", "मृगशिरा", "आर्द्रा", 
        "पुनर्वसु", "पुष्य", "आश्लेषा", "मघा", "पूर्व फाल्गुनी", "उत्तर फाल्गुनी", 
        "हस्त", "चित्रा", "स्वाति", "विशाखा", "अनुराधा", "ज्येष्ठा", 
        "मूल", "पूर्वाषाढ़ा", "उत्तराषाढ़ा", "श्रवण", "धनिष्ठा", 
        "शतभिषा", "पूर्व भाद्रपद", "उत्तर भाद्रपद", "रेवती"
    ]
})

# Nakshatra-Pada 
NAKSHATRA_PADA_NAMES = NamedVocabulary({
    'en': [
        "First Pada", "Second Pada", "Third Pada", "Fourth Pada"
    ],
    'hi': [
        "प्रथम पद", "द्वितीय पद", "तृतीय पद", "चतुर्थ पद"
    ]
})


#Yogas (27 Yogas in total)
YOG_NAMES = NamedVocabulary({
    'en': [
        "Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda", 
        "Sukarma", "Dhriti", "Shoola", "Ganda", "Vriddhi", "Dhruva", 
        "Vyaghata", "Harshana", "Vajra", "Siddhi", "Vyatipata", "Variyana", 
        "Parigha", "Shiva", "Siddha", "Sadhya", "Shubha", "Shukla", 
        "Brahma", "Indra", "Vaidhriti"
    ],
    'hi': [
        "विष्कुम्भ", "प्रीति", "आयुष्मान", "सौभाग्य", "शोभन", "अतिगण्ड", 
        "सुकर्मा", "धृति", "शूल", "गण्ड", "वृद्धि", "ध्रुव", 
        "व्याघात", "हर्षण", "वज्र", "सिद्धि", "व्यतीपात", "वरीयान", 
        "परिघ", "शिव", "सिद्ध", "साध्य", "शुभ", "शुक्ल", 
        "ब्रह्म", "इन्द्र", "वैधृति"
    ]
})

#12 rashis in total 
RASHI_NAMES = NamedVocabulary({
    'en': [
        "Aries (Mesh)", "Taurus (Vrishabh)", "Gemini (Mithun)", "Cancer (Kark)", "Leo (Singh)", "Virgo (Kanya)", 
        "Libra (Tula)", "Scorpio (Vrishchik)", "Sagittarius (Dhanu)", "Capricorn (Makar)", "Aquarius (Kumbh)", "Pisces (Meen)"
    ],
    'hi': [
        "मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या", 
        "तुला", "वृश्चिक", "धनु", "मकर", "कुंभ", "मीन"
    ]
})
RASHI_NAMES_SHORT = NamedVocabulary({
    'en': [
        "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", 
        "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"
    ],
    'hi': [
        "मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या", 
        "तुला", "वृश्चिक", "धनु", "मकर", "कुंभ", "मीन"
    ]
})

# Planets
PLANET_NAMES = NamedVocabulary({
    'en': [
        "Ascendant (Langa)", "Sun (Surya)", "Moon (Chandra)", "Mars (Mangal)", "Mercury (Budh)", "Jupiter (Guru)", "Venus (Shukra)", 
        "Saturn (Shani)", "Rahu", "Ketu"
    ],
    'hi': [
        "लग्न", "सूर्य", "चंद्र", "मंगल", "बुध", "गुरु", "शुक्र", 
        "शनि", "राहु", "केतु"
    ]
})
PLANET_NAMES_SHORT = NamedVocabulary({
    'en': [
        "Ascendant", "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", 
        "Saturn", "Rahu", "Ketu"
    ],
    'hi': [
        "लग्न", "सूर्य", "चंद्र", "मंगल", "बुध", "गुरु", "शुक्र", 
        "शनि", "राहु", "केतु"
    ]
})
PLANETS = [0, swe.SUN, swe.MOON, swe.MARS, swe.MERCURY, swe.JUPITER, swe.VENUS, swe.SATURN, swe.MEAN_NODE, swe.MEAN_NODE]
LAGNA, RAHU, KETU = 0, 8, 9

# House Names
HOUSE_NAMES = NamedVocabulary({
    'en': [
        "First House (Tanu Bhava)", "Second House (Dhan Bhava)", "Third House (Sahaj Bhava)", "Fourth House (Bandhu Bhava)", 
        "Fifth House (Putra Bhava)", "Sixth House (Ripu Bhava)", "Seventh House (Yuvati Bhava)", 
        "Eighth House (Randhra Bhava)", "Ninth House (Dharma Bhava)", "Tenth House (Karma Bhava)", 
        "Eleventh House (Labh Bhava)", "Twelfth House (Vyaya Bhava)"
    ],
    'hi': [
        "प्रथम भाव (तनु भाव)", "द्वितीय भाव (धन भाव)", "तृतीय भाव (सहज भाव)", "चतुर्थ भाव (बंधु भाव)", 
        "पंचम भाव (पुत्र भाव)", "षष्ठ भाव (रिपु भाव)", "सप्तम भाव (युवति भाव)", 
        "अष्टम भाव (रंध्र भाव)", "नवम भाव (धर्म भाव)", "दशम भाव (कर्म भाव)", 
        "एकादश भाव (लाभ भाव)", "द्वादश भाव (व्यय भाव)"
    ]
})
# नवमी - 10:58 AM (अक्टूबर 12)	आश्विन मास	शुक्ल पक्ष
# अक्टूबर 12	शनिवार	दशहरा, शारदीय नवरात्रि पारण, सरस्वती विसर्जन	नवमी - 10:58 AM
# दशमी - 9:08 AM (अक्टूबर 13)	आश्विन मास	शुक्ल पक्ष
# अक्टूबर 13	रविवार	दुर्गा विसर्जन, पापांकुशा एकादशी	दशमी - 9:08 AM
# एकादशी	आश्विन मास	शुक्ल पक्ष
# अक्टूबर 16	बुधवार	शरद पूर्णिमा	चतुर्दशी - 8:40 PM, पूर्णिमा	आश्विन मास	शुक्ल पक्ष
# अक्टूबर 17	वीरवार	आश्विन पूर्णिमा व्रत, तुला संक्रांति, श्री सत्यनारायण कथा	पूर्णिमा - 4:55 PM	आश्विन मास	शुक्ल पक्ष
# अक्टूबर 18	शुक्रवार	इष्टि	प्रतिपदा - 1:15 PM	कार्तिक मास	कृष्ण पक्ष
# अक्टूबर 20	रविवार	संकष्टी चतुर्थी, करवा चौथ	तृतीया तिथि -6:46 AM
# चतुर्थी - 4:16 AM (अक्टूबर 21)	कार्तिक मास	कृष्ण पक्ष
# अक्टूबर 24	वीरवार	कालाष्टमी, अहोई अष्टमी	अष्टमी -1:58 AM (अक्टूबर 25)	कार्तिक मास	कृष्ण पक्ष
# अक्टूबर 28	सोमवार	रमा एकादशी	एकादशी - 7:50 AM	कार्तिक मास	कृष्ण पक्ष
# अक्टूबर 29	मंगलवार	धनतेरस, प्रदोष व्रत (कृष्ण)	द्वादशी - 10:31 AM
# त्रयोदशी	कार्तिक मास	कृष्ण पक्ष
# अक्टूबर 30	बुधवार	मासिक शिवरात्रि, काली चौदस	त्रयोदशी - 1:15 PM चतुर्दशी	कार्तिक मास	कृष्ण पक्ष
# अक्टूबर 31	वीरवार	नरक चतुर्दशी	चतुर्दशी - 3:52 PM,
# अमावस्या	कार्तिक मास	कृष्ण पक्ष

FESTIVAL_NAMES = {
    'en': {
        6: {
            28: 'Chaturdashi Shraddha',
            29: 'Ashwin Amavasya, Sarva Pitru Amavasya',
            0: 'Sharad Navratri, Ghatasthapana',
            1: 'Chandra Darshan',
            4: 'Upang Lalita Vrat',
            5: 'Kalparambh',
            6: 'Navpatrika Puja, Saraswati Puja',
            7: 'Durga Ashtami, Durga Maha Navami, Masik Durga Ashtami',
            8: 'Sharad Navratri Parana, Saraswati Visarjan',
            9: 'Dussehra, Durga Visarjan',
            10: 'Papaankusha Ekadashi',
            12: 'Pradosh Vrat (Shukla)',
            14: 'Ashwin Purnima Vrat, Tula Sankranti, Shri Satyanarayan Katha',
        },
        7: {
            15: 'Ishti',
            18: 'Sankashti Chaturthi, Karwa Chauth',
            22: 'Kala Ashtami, Ahoi Ashtami',
            25: 'Rama Ekadashi',
            26: 'Dhanteras, Pradosh Vrat (Krishna)',
            27: 'Masik Shivratri, Kali Chaudas',
            28: 'Narak Chaturdashi',
            29: 'Diwali, Kartik Amavasya, Anvadhaan, Lakshmi Pooja, Darsh Amavasya, Kedar Gauri Vrat, Kamla Jayanti',
            0:  'Govardhan Pooja, Ishti',
            1:  'Bhai Dooj, Chandra Darshan',
            4:  'Laabh Panchami',
            5:  'Chhath Puja',
            7:  'Masik Durga Ashtami, Gopashtami',
            8: 'Akshay Navami',
            9: 'Kans Vadh, Bheeshma Panchak Prarambh',
            10: 'Devuthani Ekadashi',
            11: 'Pradosh Vrat (Shukla), Tulsi Vivah',
            13: 'Vaikuntha Chaturdashi, Vishwaeshwar Vrat',
            14: 'Kartik Purnima vrat, Shri Satyanarayan katha, Manikarnika snan, Dev Diwali, Anvadhan'
        },
        8: {
            15: 'Vrishchik Sankranti, Ishti',
            18: 'Sankashti Chaturthi',
            22: 'Kalashthami',
            25: 'Utpanna Ekadashi',
            27: 'Pradosh Vrat (Krishna)',
            28: 'Masik Shivratri',
            29: 'Darsh Amavasya, Margashirsha Amavasya',
            0: 'Anvadhan',
            1: 'Chandra darshan',
            3: 'Vinayak Chaturthi',
            4: 'Vivaah Panchami',
            5: 'Champaa Shashthi',
            6: 'Bhanu Saptami',
            7: 'Masik Durga Ashtami',
            10: 'Mokshada Ekadashi, Geeta Jayanti',
            12: 'Pradosh Vrat (Shukla)',
            14: 'Dhanur Sankranti, Margashirsh Purnima Vrat, Shri Satyanarayan Katha, Annapurna Jayanti, Anvadhan, Tripur Bhairavi Jayanti'
        },
        9: {
            18: 'Sankashti Chaturthi',
            21: 'Bhanu Saptami',
            22: 'Kalashtami, Maasik Krishna Janmashtami',
            25: 'Saphala Ekadashi',
            27: 'Pradosh Vrat (Krishna), Shani Trayodashi',
            28: 'Masik Shivratri',
            29: 'Paush Amavasya, Somvati Amavasya, Darsh Amavasya'
        }, 
        10: {
            
        }
    },
    'hi': {
        6: {
            28: 'चतुर्दशी श्राद्ध',
            29: 'आश्विन अमावस्या, सर्व पितृ अमावस्या',
            0: 'शारदीय नवरात्रि , घटस्थापना',
            1: 'चंद्र दर्शन',
            4: 'उपांग ललिता व्रत',
            5: 'कल्पारंभ',
            6: 'नवपत्रिका पूजा, सरस्वती पूजा',
            7: 'दुर्गा अष्टमी, दुर्गा महा नवमी, मासिक दुर्गा अष्टमी',
            8: 'शारदीय नवरात्रि पारण, सरस्वती विसर्जन',
            9: 'दशहरा, दुर्गा विसर्जन',
            10: 'पापांकुशा एकादशी',
            12: 'प्रदोष व्रत (शुक्ल)',
            14: 'आश्विन पूर्णिमा व्रत, तुला संक्रांति, श्री सत्यनारायण कथा',
        },
        7: {
            15: 'इष्टि',
            18: 'संकष्टी चतुर्थी, करवा चौथ',
            22: 'कालाष्टमी, अहोई अष्टमी',
            25: 'रमा एकादशी',
            26: 'धनतेरस, प्रदोष व्रत (कृष्ण)',
            27: 'मासिक शिवरात्रि, काली चौदस',
            28: 'नरक चतुर्दशी',
            29: 'दीपावली, कार्तिक अमावस्या, अन्वाधान, लक्ष्मी पूजा, दर्श अमावस्या, केदार गौरी व्रत, कमला जयंती',
            0:  'गोवर्धन पूजा, इष्टि',
            1:  'भाई दूज, चंद्र  दर्शन',
            4:  'लाभ पंचमी',
            5:  'छठ पूजा',
            7:  'मासिक दुर्गा अष्टमी, गोपाष्टमी',
            8: 'अक्षय नवमी',
            9: 'कंस वध, भीष्म पंचक प्रारंभ',
            10: 'देवउठनी एकादशी',
            11: 'प्रदोष व्रत (शुक्ल ), तुलसी विवाह',
            13: 'वैकुण्ठ चतुर्दशी, विश्वेश्वर व्रत',
            14: 'कार्तिक पूर्णिमा व्रत, श्री सत्यनारायण कथा, मणिकर्णिका स्नान, देव दिवाली, अन्वाधान'
        },
        8: {
            15: 'वृश्चिक संक्रांति, इष्टि',
            18: 'संकष्टी चतुर्थी',
            22: 'कालाष्टमी',
            25: 'उत्पन्ना एकादशी',
            27: 'प्रदोष व्रत (कृष्ण)',
            28: 'मासिक शिवरात्रि',
            29: 'दर्श अमावस्या, मार्गशीर्ष अमावस्या',
            0: 'अन्वाधान',
            1: 'चंद्र दर्शन',
            3: 'विनायक चतुर्थी',
            4: 'विवाह पंचमी',
            5: 'चंपा षष्ठी',
            6: 'भानु सप्तमी',
            7: 'मासिक दुर्गा अष्टमी',
            10: 'मोक्षदा एकादशी, गीता जयंती',
            12: 'प्रदोष व्रत (शुक्ल )',
            14: 'धनु संक्रांति, मार्गशीर्ष पूर्णिमा व्रत, श्री सत्यनारायण कथा, अन्नपूर्णा जयंती, अन्वाधान, त्रिपुर भैरवी जयंती'
            
        }, 
        9: {
            18: 'संकष्टी चतुर्थी',
            21: 'भानु सप्तमी',
            22: 'कालाष्टमी,मासिक कृष्ण जन्माष्टमी',
            25: 'सफला एकादशी',
            27: 'प्रदोष व्रत (कृष्ण), शनि त्रयोदशी',
            28: 'मासिक शिवरात्रि',
            29: 'पौष अमावस्या, सोमवती अमावस्या, दर्श अमावस्या'
        }, 
        10: {
            
        }
    }
}

class KalaChakra():
    def __init__(self, name_idx: int, vocab: Vocabulary):
        self.name_idx = name_idx
        self.vocab = vocab
    def name(self, lang = 'en'):
        return NAMES.name(self.name_idx, lang)

SHAK_SAMVAT = KalaChakra(SHAK_SAMVAT_IDX, SHAK_SAMVAT_NAMES)
VIKRAM_SAMVAT = KalaChakra(VIKRAM_SAMVAT_IDX, VIKRAM_SAMVAT_NAMES)
RITU = KalaChakra(RITU_IDX, RITU_NAMES)
MASA = KalaChakra(MASA_IDX, MASA_NAMES)
AMANTA_MASA = KalaChakra(AMANTA_MASA_IDX, MASA_NAMES)
PURNIMANTA_MASA = KalaChakra(PURNIMANTA_MASA_IDX, MASA_NAMES)
PAKSH = KalaChakra(PAKSH_IDX, PAKSH_NAMES)
TITHI = KalaChakra(TITHI_IDX, TITHI_NAMES)
VAAR = KalaChakra(VAAR_IDX, VAAR_NAMES)
KARAN = KalaChakra(KARAN_IDX, KARAN_NAMES)
NAKSHATRA = KalaChakra(NAKSHATRA_IDX, NAKSHATRA_NAMES)
NAKSHATRA_PADA = KalaChakra(NAKSHATRA_PADA_IDX, NAKSHATRA_PADA_NAMES)
YOG = KalaChakra(YOG_IDX, YOG_NAMES)
RASHI = KalaChakra(RASHI_IDX, RASHI_NAMES)
SUN_RASHI = KalaChakra(SUN_RASHI_IDX, RASHI_NAMES)
MOON_RASHI = KalaChakra(MOON_RASHI_IDX, RASHI_NAMES)
SOLAR_DAY = KalaChakra(SOLAR_DAY_IDX, None)
SOLAR_NIGHT = KalaChakra(SOLAR_NIGHT_IDX, None)
LUNAR_DAY = KalaChakra(LUNAR_DAY_IDX, None)
LUNAR_NIGHT = KalaChakra(LUNAR_NIGHT_IDX, None)
ABHIJIT_MUHURTA = KalaChakra(ABHIJIT_MUHURTA_IDX, None)
DUR_MUHURTA = KalaChakra(DUR_MUHURTA_IDX, None)
RAHU_KALA = KalaChakra(RAHU_KALA_IDX, None)
GULIKAI_KALA = KalaChakra(GULIKAI_KALA_IDX, None)
YAMAGANDA = KalaChakra(YAMAGANDA_IDX, None)

class Kala():
    def __init__(self, kalaChakra: KalaChakra, index, start: datetime, end: datetime):
        self.kalaChakra = kalaChakra
        self.index = index
        self.start = start
        self.end = end
        
    def name(self, lang = 'en'):
        return self.kalaChakra.vocab.name(self.index, lang) if self.kalaChakra.vocab else ''
    def to_dict(self, lang = 'en'):
        return {
            'index' : self.index + 1,
            'kalChakra' : self.kalaChakra.name(lang),
            'name' : f"{self.name(lang)}",
            'start' : self.start.isoformat() if self.start else '',
            'end' : self.end.isoformat() if self.end else ''
        }
    
class Event():
    def __init__(self, name_idx: int, time: datetime):
        self.name_idx = name_idx
        self.time = time
    def name(self, lang = 'en'):
        return NAMES.name(self.name_idx, lang)
    def to_dict(self, lang = 'en'):
        return {
            'name' : self.name(lang),
            'time' : self.time.isoformat() if self.time else ''
        }
class Festival():
    def __init__(self, month, date, start, end):
        self.month = month
        self.date = date
        self.start = start
        self.end = end
    def name(self, lang = 'en'):
        return FESTIVAL_NAMES[lang][self.month][self.date]
    def month_name(self, lang = 'en'):
        return MASA_NAMES.name(self.month, lang)
    def date_name(self, lang = 'en'):
        return TITHI_NAMES.name(self.date, lang)
    def to_dict(self, lang = 'en'):
        return {
            'name' : self.name(lang),
            'start' : self.start.isoformat(),
            'end' : self.end.isoformat(),
            'masa' : self.month_name(lang),
            'tithi' : self.date_name(lang),
            'paksh' : PAKSH_NAMES.name(0 if self.date < 15 else 1, lang)
        }
    
class PlanetDetail():
    def __init__(self, planet_idx, longitude, rashi: Kala, nakshatra: Kala, nakshatra_pada: Kala, house_idx: int, retrograde = False):
        self.planet_idx = planet_idx
        self.longitude = longitude
        self.retrograde = retrograde
        self.rashi = rashi
        self.nakshatra = nakshatra
        self.nakshatra_pada = nakshatra_pada
        self.house_idx = house_idx
    def planet(self, lang = 'en'):
        return PLANET_NAMES.name(self.planet_idx, lang)
    def house(self, lang = 'en'):
        return HOUSE_NAMES.name(self.house_idx, lang)
    def to_dict(self, lang = 'en'):
        return {
            'index' : self.planet_idx + 1,
            'planet' : self.planet(lang),
            'longitude' : self.longitude,
            'retrograde' : self.retrograde,
            'rashi' : self.rashi.to_dict(lang),
            'nakshtra' : self.nakshatra.to_dict(lang),
            'nakshtra_pada' : self.nakshatra_pada.to_dict(lang),
            'house' : self.house(lang)
        }
    
def vikram_samvat(jd):
    return kali_year(jd, True) - 3179 + 135 

def shak_samvat(jd):
    return kali_year(jd) - 3179 

def kali_year(jd, purnimanta = False):
    month = purnimanta_masa(jd) if purnimanta else amanta_masa(jd)
    return int((kali_day(jd) + (4 - month) * 30) / 365.256363004)

def kali_day(jd):
    return jd - 588465.5    

def ritu(jd):
  return int ((purnimanta_masa((jd) - 1)) / 2)
    
def rashi(jd, planet = swe.SUN):
    longitude, _ = planet_longitude(jd, planet)
    return int (longitude / 30.)

def moon_rashi(jd):
    return rashi(jd, swe.MOON)
    
def moon_phase(jd):
    moon_longitude, _ = planet_longitude(jd, swe.MOON)
    sun_longitude, _ = planet_longitude(jd, swe.SUN)
    return (moon_longitude - sun_longitude) % 360

def next_poornima(jd):
    return find(jd, lambda jd: tithi(jd) != 14, +1 / 2.) + ONE_MILISECOND
    
def next_amavasya(jd):
    return find(jd, lambda jd: tithi(jd) != 29, +1 / 2.) + ONE_MILISECOND
    
def next_sankranti(jd):
    current_rashi = rashi(jd)
    return find(jd, lambda j: rashi(j) == current_rashi, +20.)

def amanta_masa(jd):
    jd = jd - tithi(jd) - 2
    return (rashi(next_amavasya(jd)) + 1) % 12

def purnimanta_masa(jd):
    today = tithi(jd)
    last = next_amavasya(jd - today - 2)
    next = next_amavasya(jd if today != 29 else jd + 1)
    last_rashi = rashi(last)
    leap = True if last_rashi == rashi(next) else False
    amanta_month = (last_rashi + 1) % 12
    purnimanta_month = amanta_month if today < 15 or leap else amanta_month + 1
    # print(f"{julian_to_datetime(jd)} - {julian_to_datetime(last)} - {julian_to_datetime(next)} - {today} - {purnimanta_month % 12}")
    return purnimanta_month % 12

def masa(jd):
    t = tithi(jd)
    if t < 15:
        jd -= 30
    else:
        jd -= 15
    last_poornima = next_poornima(jd)
    month = (rashi(last_poornima) + 1) % 12
    return month

def paksh(jd):
    return int(tithi(jd)/ 15)
    
def tithi(jd):
    return int (moon_phase(jd) / 12)

def karan(jd):
    return int (moon_phase(jd) / (360 / 60.))

def yog(jd):
    moon_longitude, _ = planet_longitude(jd, swe.MOON)
    sun_longitude, _ = planet_longitude(jd, swe.SUN)
    sum = (moon_longitude + sun_longitude) % 360
    return int (sum / (360 / 27.))

def nakshtra(jd):
    moon_longitude, _ = planet_longitude(jd, swe.MOON)
    return int (moon_longitude / NAKSHATRA_SIZE)

def nakshtra_pada(jd):
    moon_longitude, _ = planet_longitude(jd, swe.MOON)
    return int((moon_longitude % NAKSHATRA_SIZE) / NAKSHATRA_PADA_SIZE)

def vaar(jd):
    sunrise = datetime_to_julian(rise_set(jd, swe.SUN, geopos, True)[0])
    if sunrise > jd:
        sunrise = datetime_to_julian(rise_set(jd - 1, swe.SUN, geopos, True)[0])
    return int((ceil(sunrise) + 1) % 7)

def panchang(now: datetime, lang = 'en', whole_date = True):
    jd = datetime_to_julian(now)
    
    start_of_day = datetime(now.year, now.month, now.day)
    start_of_next_day = start_of_day + timedelta(days=1)
    if whole_date:
        jd_start = datetime_to_julian(start_of_day)
        jd_end = datetime_to_julian(start_of_next_day)
    else:
        jd_start = datetime_to_julian(now)
        jd_end = jd_start + ONE_SECOND
    
    kala_list = []
    
    kala_list += find_kalas(jd_start, jd_end, SHAK_SAMVAT, shak_samvat, 360)
    kala_list += find_kalas(jd_start, jd_end, VIKRAM_SAMVAT, vikram_samvat, 360)
    kala_list += find_kalas(jd_start, jd_end, RITU, ritu, 60)
    # kala_list += find_kalas(jd_start, jd_end, MASA, masa)
    kala_list += find_kalas(jd_start, jd_end, AMANTA_MASA, amanta_masa, 20)
    kala_list += find_kalas(jd_start, jd_end, PURNIMANTA_MASA, purnimanta_masa, 20)
    kala_list += find_kalas(jd_start, jd_end, PAKSH, paksh, 10)
    kala_list += find_kalas(jd_start, jd_end, TITHI, tithi)
    kala_list += find_kalas(jd_start, jd_end, VAAR, vaar)
    kala_list += find_kalas(jd_start, jd_end, KARAN, karan)
    kala_list += find_kalas(jd_start, jd_end, NAKSHATRA, nakshtra)
    kala_list.append(find_kala(jd, NAKSHATRA_PADA, nakshtra_pada, 1 / 24.))
    kala_list += find_kalas(jd_start, jd_end, YOG, yog)
    kala_list += find_kalas(jd_start, jd_end, SUN_RASHI, rashi, 30)
    kala_list += find_kalas(jd_start, jd_end, MOON_RASHI, moon_rashi)
    
    for kala in kala_list:
        print(f"{kala.kalaChakra.name(lang)} - {kala.name(lang)}({kala.index + 1}) upto: {kala.end.isoformat() if kala.end else 'N/A'}")
        
    event_list = []
    # sunrise, sunet
    sun_rise, sun_set = rise_set(jd, swe.SUN, geopos)
    event_list.append(Event(SUN_RISE, sun_rise))
    event_list.append(Event(SUN_SET, sun_set))
    next_sun_rise, _ = rise_set(jd + 1, swe.SUN, geopos)
    kala_list.append(Kala(SOLAR_DAY, 0, sun_rise, sun_set))
    kala_list.append(Kala(SOLAR_NIGHT, 0, sun_set, next_sun_rise))
    #  moonrise moonset
    moon_rise, moon_set = rise_set(jd, swe.MOON, geopos)
    event_list.append(Event(MOON_RISE, moon_rise))
    event_list.append(Event(MOON_SET, moon_set))
    next_moon_rise, _ = rise_set(jd + 1, swe.MOON, geopos)
    kala_list.append(Kala(LUNAR_DAY, 0, moon_rise, moon_set))
    kala_list.append(Kala(LUNAR_NIGHT, 0, moon_set, next_moon_rise if moon_set else None))
    
    # vedic sunrise, sunet
    sun_rise, sun_set = rise_set(jd, swe.SUN, geopos, True)
    event_list.append(Event(SUN_RISE_VEDIC, sun_rise))
    event_list.append(Event(SUN_SET_VEDIC, sun_set))
    next_sun_rise, _ = rise_set(jd + 1, swe.SUN, geopos, True)
    #  vedic moonrise moonset
    moon_rise, moon_set = rise_set(jd, swe.MOON, geopos, True)
    event_list.append(Event(MOON_RISE_VEDIC, moon_rise))
    event_list.append(Event(MOON_SET_VEDIC, moon_set))
    next_moon_rise, _ = rise_set(jd + 1, swe.MOON, geopos, True)
   
    solar_day = sun_set - sun_rise
    print(f"solar day: {solar_day}")
    
    # abhijit muhurta
    start = sun_rise + 7 / 15 * solar_day
    end = sun_rise + 8 / 15 * solar_day
    kala_list.append(Kala(ABHIJIT_MUHURTA, 0, start, end))
    
    # राहु काल, गुलिक काल, यमगंड
    WS = [[0.875, 0.125, 0.75, 0.5, 0.625, 0.375, 0.25], [0.75, 0.625, 0.5, 0.375, 0.25, 0.125, 0.0], [0.5, 0.375, 0.25, 0.125, 0.0, 0.75, 0.625]]
    v = vaar(jd)
    for idx, kalaChakra in enumerate([RAHU_KALA, GULIKAI_KALA, YAMAGANDA]):
        start = sun_rise + solar_day * WS[idx][v]
        end = start + solar_day * 0.125
        kala_list.append(Kala(kalaChakra, 0, start, end))
        
    event_list.append(Event(NEXT_SANKRANTI, julian_to_datetime(next_sankranti(jd))))
    event_list.append(Event(NEXT_PURNIMA, julian_to_datetime(next_poornima(jd))))
    event_list.append(Event(NEXT_AMAVASYA, julian_to_datetime(next_amavasya(jd))))
    event_list.append(Event(LAST_SANKRANTI, julian_to_datetime(next_sankranti(jd - 30))))
    event_list.append(Event(LAST_PURNIMA, julian_to_datetime(next_poornima(jd - 30))))
    event_list.append(Event(LAST_AMAVASYA, julian_to_datetime(next_amavasya(jd - 30))))
    
    print(f"preparing kundali....")
    
    planet_details, house_details = kundali(jd, geopos, lang)
    
    print(f"kundali prepared!")
    
    # festivals
    festival_list = []
    tithi_start_end = lambda j, t: (find(j, lambda j: tithi(j) == t, -1 / 24.), find(j, lambda j: tithi(j) == t, +1 / 24.))
    is_festival = lambda m, t: m in FESTIVAL_NAMES['en'] and t in FESTIVAL_NAMES['en'][m]
    t_jd = jd
    for i in range(31):
        month, date = purnimanta_masa(t_jd), tithi(t_jd)
        t_start, t_end = tithi_start_end(t_jd, date)
        t_jd = t_end + 1 /24.
        if is_festival(month, date):
            festival_list.append(Festival(month, date, julian_to_datetime(t_start), julian_to_datetime(t_end)))
    
    return kala_list, event_list, planet_details, house_details, festival_list


ONE_SECOND = 1 / 24. / 3600.
def find_kalas(jd_start, jd_end, kalaChakra: KalaChakra, calc, delta = 1):
    kala_list = []
    while jd_start < jd_end:
        kala_index = calc(jd_start)
        is_valid = lambda jd: calc(jd) == kala_index
        start = find(jd_start, is_valid, -delta)
        end   = find(jd_start, is_valid, +delta)
        kala = Kala(kalaChakra, kala_index, julian_to_datetime(start), julian_to_datetime(end))
        kala_list.append(kala)
        jd_start = end + ONE_SECOND
    return kala_list

def find_kala(jd, kalaChakra: KalaChakra, calc, delta = 1):
    kalas = find_kalas(jd, jd + ONE_SECOND, kalaChakra, calc, delta)
    return kalas[0] if len(kalas) > 0 else None

ONE_MILISECOND = 1 / 24. / 60. / 60. / 1000. #milisecond
def find(jd, is_valid, delta):
    while abs(delta) > ONE_MILISECOND:
        if is_valid(jd + delta):
            jd += delta
        else:
            delta /= 2.
    return jd

def julian_to_datetime(julian_day):
    date_time = swe.revjul(julian_day + 5.5 / 24.)

    year, month, day, fractional_day = date_time[:4]
    hours = int(fractional_day)
    minutes = int((fractional_day - hours) * 60)
    seconds = int(((fractional_day - hours) * 60 - minutes) * 60)
    microseconds = int((((fractional_day - hours) * 60 - minutes) * 60 - seconds) * 1000000)

    return datetime(int(year), int(month), int(day), hours, minutes, seconds, microseconds)

def datetime_to_julian(dt: datetime):
    year = dt.year
    month = dt.month
    day = dt.day
    seconds = dt.second + dt.microsecond / 1_000_000
    hour = dt.hour + dt.minute / 60 + seconds / 3600  # Decimal hours, with microseconds included

    julian_day = swe.julday(year, month, day, hour)
    return julian_day - 5.5 / 24.
    
def planet_longitude(jd, planet_id, calulate_speed = False):
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL
    if calulate_speed:
      flags |= swe.FLG_SPEED
    planet_info, _r = swe.calc_ut(jd, planet_id, flags)
    longitude = planet_info[0]  # Longitude of the planet
    speed = None
    if calulate_speed:
      speed = planet_info[3] # Speed of the planet - or +
    swe.set_sid_mode(swe.SIDM_FAGAN_BRADLEY)
    return longitude, speed

def rise_set(jd, planet_id, geopos, vedic = False):
    today = julian_to_datetime(jd).date()
    jd = datetime_to_julian(datetime.combine(today, datetime.min.time()))
    rsmi = swe.CALC_RISE
    if vedic:
      rsmi = rsmi | swe.BIT_DISC_CENTER | swe.BIT_NO_REFRACTION
    calc = True
    rise_jd = jd
    
    rise_info = swe.rise_trans(jd, planet_id, geopos = geopos, rsmi=rsmi)
    rise_jd = rise_info[1][0]
    rise_time = julian_to_datetime(rise_jd)
    if rise_time.date() > today:
        return None, None
    while calc:
      if rise_time.date() > today:
        jd -= 1 / 24.
      elif rise_time.date() < today:
        jd += 1 / 24.
      else:
        calc = False
      rise_info = swe.rise_trans(jd, planet_id, geopos = geopos, rsmi=rsmi)
      rise_jd = rise_info[1][0]
      rise_time = julian_to_datetime(rise_jd)
    rsmi=swe.CALC_SET
    if vedic:
      rsmi= rsmi | swe.BIT_DISC_CENTER | swe.BIT_NO_REFRACTION
    set_info = swe.rise_trans(rise_jd, planet_id, geopos = geopos, rsmi=rsmi)
    set_time = julian_to_datetime(set_info[1][0])
    return rise_time, set_time
    
def lagna(jd, geopos):
  swe.set_sid_mode(swe.SIDM_LAHIRI)
  cusps, ascmc = swe.houses_ex(jd, geopos[1], geopos[0], b'W', flags=swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED)
  swe.set_sid_mode(swe.SIDM_FAGAN_BRADLEY)
  return ascmc[0]

def calculate_longitude(jd, geopos, planet_idx):
    if planet_idx == LAGNA:
        longitude = lagna(jd, geopos)
        speed = 0
    elif planet_idx == KETU:
        longitude, speed = planet_longitude(jd, PLANETS[RAHU], True)
        longitude = (longitude + 180) % 360
    else:
        longitude, speed = planet_longitude(jd, PLANETS[planet_idx], True) 
    return longitude, speed

def calculate_rashi(jd, geopos, planet_idx):
    return int(calculate_longitude(jd, geopos, planet_idx)[0] / 30.)

NAKSHATRA_SIZE = 360 / 27.
NAKSHATRA_PADA_SIZE = NAKSHATRA_SIZE / 4.
def calculate_nakshtra(jd, geopos, planet_idx):
    return int(calculate_longitude(jd, geopos, planet_idx)[0] / NAKSHATRA_SIZE)

def calculate_nakshtra_pada(jd, geopos, planet_idx):
    return int((calculate_longitude(jd, geopos, planet_idx)[0] % NAKSHATRA_SIZE) / NAKSHATRA_PADA_SIZE)
        
def kundali(jd, geopos, lang = 'en'):
    planet_details = []
    houses = [[] for house in range(12)]
    lagna_rashi = 0
    for planet_idx, planet_id in enumerate(PLANETS):
        longitude, speed = calculate_longitude(jd, geopos, planet_idx)
        retrograde = speed < 0
        rashiKal = find_kala(jd, RASHI, lambda jd: calculate_rashi(jd, geopos, planet_idx))
        nakshtraKal = find_kala(jd, NAKSHATRA, lambda jd: calculate_nakshtra(jd, geopos, planet_idx))
        nakshtraPadaKal = find_kala(jd, NAKSHATRA_PADA, lambda jd: calculate_nakshtra_pada(jd, geopos, planet_idx), 1 / 4.)
        if planet_idx == LAGNA:
            lagna_rashi = rashiKal.index
        house = (12 + rashiKal.index - lagna_rashi) % 12
        houses[house].append(planet_idx)
        planet_details.append(PlanetDetail(planet_idx, longitude, rashiKal, nakshtraKal, nakshtraPadaKal, house, retrograde))
    house_details = [House(house, (lagna_rashi + house) % 12, houses[house]) for house in range(12)]
    return planet_details, house_details
class House():
    def __init__(self, index:int, rashi_index:int, planets = []):
        self.index = index
        self.rashi_index = rashi_index
        self.planets = planets
    def name(self, lang = 'en'):
        return f"{HOUSE_NAMES.name(self.index, lang)} ({self.index + 1})"
    def rashi(self, lang = 'en'):
        return f"{RASHI_NAMES.name(self.rashi_index, lang)} ({self.rashi_index + 1})"
    def rashi_short(self, lang = 'en'):
        return f"{RASHI_NAMES_SHORT.name(self.rashi_index, lang)}"
    def planet_names(self, lang = 'en'):
        return [PLANET_NAMES.name(planet_idx, lang) for planet_idx in self.planets]
    def planet_names_short(self, lang = 'en'):
        return [PLANET_NAMES_SHORT.name(planet_idx, lang) for planet_idx in self.planets]
    def to_dict(self, lang = 'en'):
        return {
            'name' : self.name(lang),
            'rashi' : self.rashi(lang),
            'planets' : self.planet_names(lang),
            'rashi_index' : self.rashi_index,
            'planets_short' : self.planet_names_short(lang),
            'rashi_short' : self.rashi_short(lang)
        }
geopos = (0, 0, 0)
def set_geopos(g):
    global geopos
    geopos = g
        
if __name__ == "__main__":
    now = datetime.now()
    jd = datetime_to_julian(now)
    panchang(now)
    print(f"{julian_to_datetime(next_poornima(jd))}")