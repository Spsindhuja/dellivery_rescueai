"""Customer replies. {date} and {slot} are filled in by the service."""

from app.schemas.conversation import Language as L

SLOTS = {
    L.ENGLISH: {"morning": "morning", "afternoon": "afternoon", "evening": "evening"},
    L.HINDI: {"morning": "सुबह", "afternoon": "दोपहर", "evening": "शाम"},
    L.HINGLISH: {"morning": "subah", "afternoon": "dopahar", "evening": "shaam"},
    L.TAMIL: {"morning": "காலை", "afternoon": "பிற்பகல்", "evening": "மாலை"},
}

# Order: english, hindi, hinglish, tamil
_TEXT = {
    "ask_date": (
        "Which day should we deliver: today, tomorrow, or a date (YYYY-MM-DD)?",
        "डिलीवरी किस दिन करें: आज, कल, या तारीख (YYYY-MM-DD)?",
        "Delivery kis din karein: aaj, kal, ya date (YYYY-MM-DD)?",
        "எந்த நாளில் டெலிவரி செய்யலாம்: இன்று, நாளை, அல்லது தேதி (YYYY-MM-DD)?"),
    "bad_date": (
        "We can deliver only from today up to 3 days ahead, not on Sunday. Which day suits you?",
        "डिलीवरी आज से 3 दिन के अंदर ही हो सकती है, रविवार को नहीं। कौन सा दिन ठीक है?",
        "Delivery aaj se 3 din ke andar hi ho sakti hai, Sunday ko nahi. Kaunsa din theek hai?",
        "இன்று முதல் 3 நாட்களுக்குள் மட்டுமே டெலிவரி, ஞாயிறு இல்லை. எந்த நாள் வசதி?"),
    "ask_slot": (
        "Which time: morning, afternoon or evening?",
        "किस समय: सुबह, दोपहर या शाम?",
        "Kis time: subah, dopahar ya shaam?",
        "எந்த நேரம்: காலை, பிற்பகல் அல்லது மாலை?"),
    "confirm": (
        "Shall I schedule delivery on {date}, {slot}? Reply yes or no.",
        "क्या {date}, {slot} को डिलीवरी तय करूँ? हाँ या नहीं बताएँ।",
        "{date}, {slot} ko delivery schedule karun? Haan ya nahi bataiye.",
        "{date}, {slot} டெலிவரி ஏற்பாடு செய்யலாமா? ஆம் அல்லது இல்லை."),
    "scheduled": (
        "Your delivery is scheduled for {date}, {slot}.",
        "आपकी डिलीवरी {date}, {slot} को तय हो गई है।",
        "Aapki delivery {date}, {slot} ko schedule ho gayi hai.",
        "உங்கள் டெலிவரி {date}, {slot} அன்று திட்டமிடப்பட்டுள்ளது."),
    "failed": (
        "I could not confirm the change, so it is not scheduled yet. Our team needs to check it.",
        "बदलाव की पुष्टि नहीं हो सकी, इसलिए डिलीवरी अभी तय नहीं है। हमारी टीम को जाँचना होगा।",
        "Change confirm nahi ho saka, isliye delivery abhi schedule nahi hai. Hamari team ko check karna hoga.",
        "மாற்றத்தை உறுதிப்படுத்த முடியவில்லை, எனவே இன்னும் திட்டமிடப்படவில்லை. எங்கள் குழு சரிபார்க்க வேண்டும்."),
    "handoff": (
        "I have not changed your order. This needs help from our team.",
        "आपके ऑर्डर में कोई बदलाव नहीं किया गया है। इसमें हमारी टीम की मदद चाहिए।",
        "Aapke order mein koi change nahi kiya hai. Ismein hamari team ki madad chahiye.",
        "உங்கள் ஆர்டரில் எந்த மாற்றமும் செய்யப்படவில்லை. இதற்கு எங்கள் குழுவின் உதவி தேவை."),
    "help": (
        "I'm here to help with your delivery. Would you like another delivery attempt?",
        "मैं आपकी डिलीवरी में मदद के लिए हूँ। क्या दोबारा डिलीवरी चाहिए?",
        "Main aapki delivery mein madad ke liye hoon. Kya dobara delivery chahiye?",
        "உங்கள் டெலிவரிக்கு உதவ நான் இருக்கிறேன். மீண்டும் டெலிவரி வேண்டுமா?"),
    "opted_out": (
        "Your opt-out is recorded. We will not send further delivery messages.",
        "आपका अनुरोध दर्ज हो गया है। अब और डिलीवरी संदेश नहीं भेजे जाएँगे।",
        "Aapki request record ho gayi hai. Ab aur delivery messages nahi bheje jayenge.",
        "உங்கள் கோரிக்கை பதிவு செய்யப்பட்டது. இனி டெலிவரி செய்திகள் அனுப்பப்படாது."),
    "stop_local": (
        "We will not message you further in this chat.",
        "इस चैट में अब आपको और संदेश नहीं भेजे जाएँगे।",
        "Is chat mein ab aapko aur message nahi bheje jayenge.",
        "இந்த உரையாடலில் இனி செய்திகள் அனுப்பப்படாது."),
    "ask_address": (
        "Please send the full address: house number, street, a landmark and the 6-digit pincode.",
        "कृपया पूरा पता भेजें: मकान नंबर, गली, लैंडमार्क और 6 अंकों का पिनकोड।",
        "Poora address bhejiye: ghar number, street, landmark aur 6 digit pincode.",
        "முழு முகவரியை அனுப்பவும்: வீட்டு எண், தெரு, அடையாளம் மற்றும் 6 இலக்க பின்கோடு."),
    "bad_pincode": (
        "We cannot deliver to that pincode. Please check it and send the correct 6-digit pincode.",
        "इस पिनकोड पर डिलीवरी नहीं हो सकती। कृपया सही 6 अंकों का पिनकोड भेजें।",
        "Is pincode par delivery nahi ho sakti. Sahi 6 digit pincode bhejiye.",
        "இந்த பின்கோடுக்கு டெலிவரி செய்ய முடியாது. சரியான 6 இலக்க பின்கோடை அனுப்பவும்."),
    "confirm_address": (
        "Shall I update the address to: {address}? Reply yes or no.",
        "क्या पता यह कर दूँ: {address}? हाँ या नहीं बताएँ।",
        "Address yeh kar doon: {address}? Haan ya nahi bataiye.",
        "முகவரியை இவ்வாறு மாற்றலாமா: {address}? ஆம் அல்லது இல்லை."),
    "address_done": (
        "Your address has been updated.",
        "आपका पता बदल दिया गया है।",
        "Aapka address update ho gaya hai.",
        "உங்கள் முகவரி புதுப்பிக்கப்பட்டது."),
    "confirm_prepaid": (
        "Shall I change this order to online payment? Reply yes or no.",
        "क्या इस ऑर्डर को ऑनलाइन भुगतान में बदल दूँ? हाँ या नहीं बताएँ।",
        "Is order ko online payment mein badal doon? Haan ya nahi bataiye.",
        "இந்த ஆர்டரை ஆன்லைன் கட்டணமாக மாற்றலாமா? ஆம் அல்லது இல்லை."),
    "prepaid_done": (
        "Your switch to online payment is recorded. Please pay using the official payment link.",
        "ऑनलाइन भुगतान का अनुरोध दर्ज हो गया है। कृपया आधिकारिक भुगतान लिंक से भुगतान करें।",
        "Online payment ki request record ho gayi hai. Official payment link se payment kijiye.",
        "ஆன்லைன் கட்டணக் கோரிக்கை பதிவு செய்யப்பட்டது. அதிகாரப்பூர்வ கட்டண இணைப்பில் பணம் செலுத்தவும்."),
    "confirm_rto": (
        "Shall I cancel this delivery and send the order back? Reply yes or no.",
        "क्या यह डिलीवरी रद्द करके ऑर्डर वापस भेज दूँ? हाँ या नहीं बताएँ।",
        "Yeh delivery cancel karke order wapas bhej doon? Haan ya nahi bataiye.",
        "இந்த டெலிவரியை ரத்து செய்து ஆர்டரை திருப்பி அனுப்பலாமா? ஆம் அல்லது இல்லை."),
    "rto_done": (
        "The delivery is cancelled and the order will be returned.",
        "डिलीवरी रद्द कर दी गई है और ऑर्डर वापस भेजा जाएगा।",
        "Delivery cancel ho gayi hai aur order wapas bheja jayega.",
        "டெலிவரி ரத்து செய்யப்பட்டது, ஆர்டர் திருப்பி அனுப்பப்படும்."),
    "action_failed": (
        "I could not confirm the change. Our team needs to check it.",
        "बदलाव की पुष्टि नहीं हो सकी। हमारी टीम को जाँचना होगा।",
        "Change confirm nahi ho saka. Hamari team ko check karna hoga.",
        "மாற்றத்தை உறுதிப்படுத்த முடியவில்லை. எங்கள் குழு சரிபார்க்க வேண்டும்."),
    "no_offer": (
        "I cannot offer discounts, refunds or free delivery. Would you like another delivery attempt, or should we return the order?",
        "मैं छूट, रिफंड या मुफ़्त डिलीवरी नहीं दे सकता। क्या दोबारा डिलीवरी चाहिए, या ऑर्डर वापस भेज दें?",
        "Main discount, refund ya free delivery nahi de sakta. Dobara delivery chahiye, ya order wapas bhej dein?",
        "தள்ளுபடி, பணத்திரும்பல் அல்லது இலவச டெலிவரி வழங்க முடியாது. மீண்டும் டெலிவரி வேண்டுமா, அல்லது ஆர்டரை திருப்பி அனுப்பவா?"),
    "close": (
        "I am sorry for the trouble. Our team will look into this. Thank you.",
        "परेशानी के लिए माफ़ कीजिए। हमारी टीम इसे देखेगी। धन्यवाद।",
        "Pareshani ke liye maaf kijiye. Hamari team ise dekhegi. Dhanyavaad.",
        "சிரமத்திற்கு மன்னிக்கவும். எங்கள் குழு இதைக் கவனிக்கும். நன்றி."),
    "reminder": (
        "Reminder: your delivery could not be completed. Would you like another attempt?",
        "याद दिलाना: आपकी डिलीवरी पूरी नहीं हो सकी। क्या दोबारा डिलीवरी चाहिए?",
        "Reminder: aapki delivery poori nahi ho saki. Kya dobara delivery chahiye?",
        "நினைவூட்டல்: உங்கள் டெலிவரி முடியவில்லை. மீண்டும் டெலிவரி வேண்டுமா?"),
}

_ORDER = (L.ENGLISH, L.HINDI, L.HINGLISH, L.TAMIL)


def reply(key: str, language: L, date: str = "", slot: str = "",
          address: str = "") -> str:
    text = _TEXT[key][_ORDER.index(language)]
    return text.format(date=date, slot=SLOTS[language].get(slot, slot), address=address)
