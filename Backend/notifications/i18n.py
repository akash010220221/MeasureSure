"""
Translations for emails and SMS.

The English text is the key: `tr("hi", "Reference")` → "संदर्भ संख्या".
A missing Hindi entry falls back to English, so nothing ever breaks.
`{placeholders}` are filled with str.format.
"""

SUPPORTED = ("en", "hi")


def lang_of(user):
    lang = getattr(user, "preferred_language", "en") or "en"
    return lang if lang in SUPPORTED else "en"


# Hindi lookups that fell back to English (checked by the tests)
MISSING = set()


def tr(lang, text, **kwargs):
    if lang == "hi":
        template = HI.get(text)
        if template is None:
            MISSING.add(text)
            template = text
    else:
        template = text
    return template.format(**kwargs) if kwargs else template


HI = {
    # ── email layout (templates/notifications/email.*) ──
    "Dear {name},": "प्रिय {name},",
    "Regards,": "सादर,",
    "Online Verification System for Weighing & Measuring Instruments":
        "तौल एवं माप उपकरणों के लिए ऑनलाइन सत्यापन प्रणाली",
    "If the button doesn't work, open:": "यदि बटन काम न करे, तो यह लिंक खोलें:",
    "This is an automated message from {site}. Please do not reply to this email.":
        "यह {site} का स्वचालित संदेश है। कृपया इस ईमेल का उत्तर न दें।",

    # ── common labels ──
    "{name} (Serial No. {serial})": "{name} (सीरियल नं. {serial})",
    "Reference": "संदर्भ संख्या",
    "Instrument": "उपकरण",
    "Submitted on": "जमा करने की तिथि",
    "Status": "स्थिति",
    "Handling officer": "संबंधित अधिकारी",
    "Date & time": "दिनांक और समय",
    "Location": "स्थान",
    "Inspecting officer": "निरीक्षण अधिकारी",
    "Certificate No.": "प्रमाणपत्र संख्या",
    "Valid from": "से मान्य",
    "Valid until": "तक मान्य",
    "Revoked on": "रद्द करने की तिथि",
    "Applicant": "आवेदक",
    "Current status": "वर्तमान स्थिति",
    "Assigned by": "आवंटित करने वाले",
    "Inspection": "निरीक्षण",
    "{when} at {place}": "{when}, {place}",
    "Changed by": "बदलने वाले",
    "Days remaining": "शेष दिन",
    "New date & time": "नई दिनांक और समय",
    "Previously": "पहले",
    "Amount": "राशि",
    "Amount due": "देय राशि",
    "Payment reference": "भुगतान संदर्भ",
    "Reference you entered": "आपके द्वारा दर्ज संदर्भ",
    "View application": "आवेदन देखें",
    "Track your application": "अपने आवेदन की स्थिति देखें",
    "Apply for re-verification": "पुनः सत्यापन के लिए आवेदन करें",
    "Download your certificate": "अपना प्रमाणपत्र डाउनलोड करें",
    "Open in Officer Desk": "ऑफिसर डेस्क में खोलें",
    "Officer's remarks: {remarks}": "अधिकारी की टिप्पणी: {remarks}",
    "Reason: {reason}": "कारण: {reason}",
    "Reason given: {reason}": "बताया गया कारण: {reason}",
    "Officer's note: {note}": "अधिकारी की टिप्पणी: {note}",
    "Note: {note}": "टिप्पणी: {note}",
    "today": "आज",
    "tomorrow": "कल",
    "in {n} days": "{n} दिनों में",

    # ── request statuses ──
    "Submitted": "जमा किया गया",
    "Under Review": "समीक्षाधीन",
    "Inspection Scheduled": "निरीक्षण निर्धारित",
    "Approved": "स्वीकृत",
    "Rejected": "अस्वीकृत",
    "Withdrawn": "वापस लिया गया",

    # ── submitted ──
    "Application {ref} received": "आवेदन {ref} प्राप्त हुआ",
    "We have received your verification application": "हमें आपका सत्यापन आवेदन प्राप्त हो गया है",
    "Thank you. Your application has been submitted and is waiting for an officer to review it.":
        "धन्यवाद। आपका आवेदन जमा हो गया है और अधिकारी द्वारा समीक्षा की प्रतीक्षा में है।",
    "We will email you whenever the status of your application changes.":
        "आपके आवेदन की स्थिति बदलने पर हम आपको ईमेल से सूचित करेंगे।",

    # ── under review ──
    "{ref} is under review": "{ref} समीक्षाधीन है",
    "Your application is now under review": "आपके आवेदन की समीक्षा शुरू हो गई है",
    "A verification officer has started reviewing your application.":
        "एक सत्यापन अधिकारी ने आपके आवेदन की समीक्षा शुरू कर दी है।",

    # ── inspection scheduled ──
    "Inspection scheduled for {ref}": "{ref} के लिए निरीक्षण निर्धारित",
    "An inspection has been scheduled": "निरीक्षण निर्धारित किया गया है",
    "Please make sure the instrument is available and accessible at the time below.":
        "कृपया सुनिश्चित करें कि नीचे दिए गए समय पर उपकरण उपलब्ध और सुलभ हो।",
    "Keep the instrument clean and in its normal place of use. Do not break or remove any existing seals before the inspection.":
        "उपकरण को साफ़ रखें और उसके सामान्य उपयोग के स्थान पर ही रखें। निरीक्षण से पहले कोई भी मौजूदा सील न तोड़ें और न हटाएँ।",

    # ── approved ──
    "{ref} approved - certificate {cert} issued": "{ref} स्वीकृत - प्रमाणपत्र {cert} जारी",
    "Your instrument has been verified": "आपका उपकरण सत्यापित हो गया है",
    "Good news! Your instrument passed inspection and your application has been approved. Your verification certificate has been issued.":
        "शुभ समाचार! आपका उपकरण निरीक्षण में सफल रहा और आपका आवेदन स्वीकृत हो गया है। आपका सत्यापन प्रमाणपत्र जारी कर दिया गया है।",
    "Anyone can check this certificate at {url} or by scanning the QR code on it. Please apply for re-verification before {date}.":
        "कोई भी व्यक्ति {url} पर या प्रमाणपत्र पर दिए QR कोड को स्कैन करके इसकी जाँच कर सकता है। कृपया {date} से पहले पुनः सत्यापन के लिए आवेदन करें।",

    # ── rejected ──
    "{ref} was not approved": "{ref} स्वीकृत नहीं हुआ",
    "Your application was not approved": "आपका आवेदन स्वीकृत नहीं हुआ",
    "After review, your verification application could not be approved.":
        "समीक्षा के बाद आपका सत्यापन आवेदन स्वीकृत नहीं किया जा सका।",
    "You can correct the issue and submit a new application for this instrument from your dashboard.":
        "आप कमी दूर करके अपने डैशबोर्ड से इस उपकरण के लिए नया आवेदन जमा कर सकते हैं।",

    # ── revoked ──
    "Certificate {cert} has been revoked": "प्रमाणपत्र {cert} रद्द कर दिया गया है",
    "Your verification certificate has been revoked": "आपका सत्यापन प्रमाणपत्र रद्द कर दिया गया है",
    "The certificate below is no longer valid. The public verification page now shows it as revoked.":
        "नीचे दिया गया प्रमाणपत्र अब मान्य नहीं है। सार्वजनिक सत्यापन पेज पर अब यह रद्द दिखाई देता है।",
    "If you believe this is a mistake, please contact the Legal Metrology office.":
        "यदि आपको लगता है कि यह गलती है, तो कृपया विधिक माप विज्ञान कार्यालय से संपर्क करें।",

    # ── officers ──
    "{ref} has been assigned to you": "{ref} आपको आवंटित किया गया है",
    "A verification request has been assigned to you": "एक सत्यापन अनुरोध आपको आवंटित किया गया है",
    "You are now the handling officer for this request.": "अब आप इस अनुरोध के संबंधित अधिकारी हैं।",
    "{ref} is no longer assigned to you": "{ref} अब आपको आवंटित नहीं है",
    "A request has been reassigned": "एक अनुरोध किसी अन्य को आवंटित किया गया",
    "{ref} has been reassigned to {name}.": "{ref} अब {name} को आवंटित किया गया है।",
    "{ref} has been unassigned from you.": "{ref} आपसे हटा दिया गया है।",
    "No further action is needed from you on this request.": "इस अनुरोध पर आपको आगे कुछ करने की आवश्यकता नहीं है।",
    "{ref} was withdrawn by the applicant": "{ref} आवेदक द्वारा वापस ले लिया गया",
    "A request assigned to you was withdrawn": "आपको आवंटित एक अनुरोध वापस ले लिया गया",
    "The applicant withdrew this request. No further action is needed, and any scheduled inspection has been cancelled.":
        "आवेदक ने यह अनुरोध वापस ले लिया है। आगे कुछ करने की आवश्यकता नहीं है, और निर्धारित निरीक्षण रद्द कर दिया गया है।",

    # ── expiry ──
    "Certificate {cert} has expired": "प्रमाणपत्र {cert} की वैधता समाप्त हो गई है",
    "Your verification certificate has expired": "आपके सत्यापन प्रमाणपत्र की वैधता समाप्त हो गई है",
    "The instrument below is no longer covered by a valid verification certificate. Using an unverified weighing or measuring instrument in trade is not permitted - please apply for re-verification as soon as possible.":
        "नीचे दिए गए उपकरण का सत्यापन प्रमाणपत्र अब मान्य नहीं है। व्यापार में असत्यापित तौल या माप उपकरण का उपयोग अनुमत नहीं है - कृपया जल्द से जल्द पुनः सत्यापन के लिए आवेदन करें।",
    "Certificate {cert} expires {when}": "प्रमाणपत्र {cert} की वैधता {when} समाप्त होगी",
    "Your verification certificate expires {when}": "आपके सत्यापन प्रमाणपत्र की वैधता {when} समाप्त होगी",
    "Please apply for re-verification before the expiry date so the instrument can be inspected in time and stays legally usable.":
        "कृपया वैधता समाप्त होने से पहले पुनः सत्यापन के लिए आवेदन करें, ताकि समय पर निरीक्षण हो सके और उपकरण का उपयोग कानूनी रूप से जारी रहे।",
    "From your dashboard, click \"Request Re-verification\" next to this instrument - your instrument details are already filled in.":
        "अपने डैशबोर्ड पर इस उपकरण के सामने \"पुनः सत्यापन का अनुरोध करें\" पर क्लिक करें - उपकरण का विवरण पहले से भरा हुआ है।",

    # ── withdraw / reschedule / payment ──
    "{ref} has been withdrawn": "{ref} वापस ले लिया गया",
    "Your application has been withdrawn": "आपका आवेदन वापस ले लिया गया है",
    "As you requested, this verification application has been withdrawn. Any scheduled inspection has been cancelled.":
        "आपके अनुरोध पर यह सत्यापन आवेदन वापस ले लिया गया है। निर्धारित निरीक्षण रद्द कर दिया गया है।",
    "You can submit a new application for this instrument at any time from your dashboard.":
        "आप कभी भी अपने डैशबोर्ड से इस उपकरण के लिए नया आवेदन जमा कर सकते हैं।",
    "Inspection for {ref} rescheduled": "{ref} का निरीक्षण पुनर्निर्धारित",
    "Your inspection has been rescheduled": "आपका निरीक्षण पुनर्निर्धारित किया गया है",
    "The officer has changed the date or place of the inspection. Please make sure the instrument is available at the new time.":
        "अधिकारी ने निरीक्षण की तिथि या स्थान बदल दिया है। कृपया सुनिश्चित करें कि नए समय पर उपकरण उपलब्ध हो।",
    "Fee payment confirmed for {ref}": "{ref} के शुल्क भुगतान की पुष्टि हुई",
    "We have received your fee payment": "हमें आपका शुल्क भुगतान प्राप्त हो गया है",
    "Your payment has been confirmed. The officer can now schedule the inspection.":
        "आपके भुगतान की पुष्टि हो गई है। अब अधिकारी निरीक्षण निर्धारित कर सकते हैं।",
    "Fee payment for {ref} could not be confirmed": "{ref} के शुल्क भुगतान की पुष्टि नहीं हो सकी",
    "Your payment could not be confirmed": "आपके भुगतान की पुष्टि नहीं हो सकी",
    "The officer could not match your payment. Please check the details and submit the correct challan / UTR number again.":
        "अधिकारी आपके भुगतान का मिलान नहीं कर सके। कृपया विवरण जाँचें और सही चालान / UTR संख्या फिर से दर्ज करें।",
    "Fee waived for {ref}": "{ref} का शुल्क माफ़ किया गया",
    "The verification fee has been waived": "सत्यापन शुल्क माफ़ कर दिया गया है",
    "No payment is needed for this application.": "इस आवेदन के लिए किसी भुगतान की आवश्यकता नहीं है।",

    # ── account emails ──
    "Verify your email address": "अपना ईमेल पता सत्यापित करें",
    "Confirm your email to activate your account": "अपना खाता सक्रिय करने के लिए ईमेल की पुष्टि करें",
    "Thanks for registering with MeasureSure. Please confirm that this email address belongs to you. You can sign in once it is verified.":
        "MeasureSure पर पंजीकरण के लिए धन्यवाद। कृपया पुष्टि करें कि यह ईमेल पता आपका है। सत्यापन के बाद आप साइन इन कर सकेंगे।",
    "Verify my email": "मेरा ईमेल सत्यापित करें",
    "This link expires in {duration}. If you did not create an account, you can ignore this email.":
        "यह लिंक {duration} में समाप्त हो जाएगा। यदि आपने खाता नहीं बनाया है, तो इस ईमेल को अनदेखा करें।",
    "Reset your password": "अपना पासवर्ड रीसेट करें",
    "Reset your MeasureSure password": "अपना MeasureSure पासवर्ड रीसेट करें",
    "We received a request to reset the password for your account. Click the button below to choose a new password.":
        "हमें आपके खाते का पासवर्ड रीसेट करने का अनुरोध मिला है। नया पासवर्ड चुनने के लिए नीचे दिए बटन पर क्लिक करें।",
    "Choose a new password": "नया पासवर्ड चुनें",
    "This link works once and expires in {duration}. If you did not ask for this, ignore this email - your password will not change.":
        "यह लिंक केवल एक बार काम करता है और {duration} में समाप्त हो जाएगा। यदि आपने यह अनुरोध नहीं किया, तो इस ईमेल को अनदेखा करें - आपका पासवर्ड नहीं बदलेगा।",
    "Your password was changed": "आपका पासवर्ड बदल दिया गया",
    "Your password has been changed": "आपका पासवर्ड बदल दिया गया है",
    "The password for your MeasureSure account was just changed, and you have been signed out on all other devices.":
        "आपके MeasureSure खाते का पासवर्ड अभी बदला गया है, और आपको अन्य सभी डिवाइस से साइन आउट कर दिया गया है।",
    "Changed on": "बदलने की तिथि",
    "Forgot your password?": "पासवर्ड भूल गए?",
    "If you did not make this change, reset your password immediately using the button above and contact the administrator.":
        "यदि यह बदलाव आपने नहीं किया, तो ऊपर दिए बटन से तुरंत अपना पासवर्ड रीसेट करें और व्यवस्थापक से संपर्क करें।",
    "1 hour": "1 घंटे",
    "{n} hours": "{n} घंटे",
    "{n} days": "{n} दिन",

    # ── SMS ──
    "MeasureSure: Application {ref} received. Track it at {url}":
        "MeasureSure: आवेदन {ref} प्राप्त हुआ। स्थिति देखें: {url}",
    "MeasureSure: {ref} is now under review by an officer.":
        "MeasureSure: {ref} की अधिकारी द्वारा समीक्षा शुरू हो गई है।",
    "MeasureSure: Inspection for {ref} on {when} at {place}. Keep the instrument available.":
        "MeasureSure: {ref} का निरीक्षण {when} को {place} पर होगा। उपकरण उपलब्ध रखें।",
    "MeasureSure: {ref} approved. Certificate {cert} valid till {date}. Download: {url}":
        "MeasureSure: {ref} स्वीकृत। प्रमाणपत्र {cert} {date} तक मान्य। डाउनलोड: {url}",
    "MeasureSure: {ref} was not approved. See the reason at {url}":
        "MeasureSure: {ref} स्वीकृत नहीं हुआ। कारण देखें: {url}",
    "MeasureSure: Certificate {cert} has been revoked. Details: {url}":
        "MeasureSure: प्रमाणपत्र {cert} रद्द कर दिया गया है। विवरण: {url}",
    "MeasureSure: {ref} has been assigned to you. Open: {url}":
        "MeasureSure: {ref} आपको आवंटित किया गया है। खोलें: {url}",
    "MeasureSure: Certificate {cert} has expired. Apply for re-verification: {url}":
        "MeasureSure: प्रमाणपत्र {cert} की वैधता समाप्त हो गई है। पुनः सत्यापन के लिए आवेदन करें: {url}",
    "MeasureSure: Certificate {cert} expires {when} ({date}). Apply for re-verification: {url}":
        "MeasureSure: प्रमाणपत्र {cert} की वैधता {when} ({date}) समाप्त होगी। पुनः सत्यापन के लिए आवेदन करें: {url}",
    "MeasureSure: {ref} was withdrawn by the applicant. No action needed.":
        "MeasureSure: {ref} आवेदक द्वारा वापस ले लिया गया। कोई कार्रवाई आवश्यक नहीं।",
    "MeasureSure: Inspection for {ref} moved to {when} at {place}.":
        "MeasureSure: {ref} का निरीक्षण अब {when} को {place} पर होगा।",
    "MeasureSure: Fee payment of {amount} for {ref} confirmed.":
        "MeasureSure: {ref} के लिए {amount} के शुल्क भुगतान की पुष्टि हुई।",
    "MeasureSure: Payment for {ref} could not be confirmed. Please check and resubmit: {url}":
        "MeasureSure: {ref} के भुगतान की पुष्टि नहीं हो सकी। कृपया जाँच कर फिर से जमा करें: {url}",
    "MeasureSure: The fee for {ref} has been waived.":
        "MeasureSure: {ref} का शुल्क माफ़ कर दिया गया है।",
    "MeasureSure test SMS. If you received this, SMS notifications work.":
        "MeasureSure परीक्षण SMS। यदि यह संदेश मिला है, तो SMS सूचनाएँ काम कर रही हैं।",
}
