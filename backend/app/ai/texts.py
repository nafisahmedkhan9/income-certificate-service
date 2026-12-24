"""Wording of the rule-based checks. Reviews are stored in the language the officer chose."""

import re

from app.models.enums import Language

EN = {
    "summary": (
        "Purpose of the certificate: {purpose}. The declared family income for {year} is "
        "{declared}, and the listed members' income adds up to {total}. {done} of {required} "
        "required document categories are checked."
    ),
    "summary_corrections": "The application was returned for correction {count} time(s).",
    "summary_remark": "Latest remark, {role}: “{text}”",
    "missing_document": (
        "{document}: no document is recorded.",
        "Ask for the document, or mark it not applicable with a reason.",
    ),
    "invalid_document": (
        "{document}: a document was marked invalid.",
        "Read the check remarks and ask for a valid document if needed.",
    ),
    "unclear_document": (
        "{document}: a document needs clarification.",
        "Settle the point in the check remarks before continuing.",
    ),
    "unchecked": (
        "Not checked yet: {documents}.",
        "Compare these documents with the application and record the result.",
    ),
    "income_difference": (
        "The declared income and the members' total differ by {amount}.",
        "Compare both figures with the income evidence and note the reason for the difference.",
    ),
    "family_size": (
        "The family size is {size}, but {listed} members are listed.",
        "Confirm the number of family members with the applicant.",
    ),
    "income_source": (
        "No income source is recorded for family member {members}.",
        "Ask for the source of this income and record it.",
    ),
    "zero_income": (
        "The declared family income is zero.",
        "Confirm how the family supports itself and which evidence shows it.",
    ),
    "purpose_details": (
        "The purpose is “Other”, but no details are recorded.",
        "Ask what the certificate is needed for and record it.",
    ),
    "correction": (
        "The application was returned earlier: “{reason}”",
        "Confirm that this point has been settled.",
    ),
    "overdue": ("The deadline has passed.", "Give this application priority."),
    "due_soon": ("The deadline is near.", "Plan the remaining checks before the deadline."),
    "next_step": "Compare the evidence with the application and record your own remarks.",
    "draft": "Required document categories checked: {done} of {required}.",
    "draft_points": "Points noted: {points}",
    "draft_none": "The automatic checks found no open points.",
    "limitations": [
        "Uploaded files were not opened or read. Only the recorded information was checked.",
        "Whether a document is genuine has not been checked.",
        "Names, addresses and long numbers were left out.",
    ],
    "disclaimer": "AI assistance only. The final decision rests with the authorized officer.",
}

MR = {
    "summary": (
        "प्रमाणपत्राचे प्रयोजन: {purpose}. {year} या वर्षाचे नमूद कौटुंबिक उत्पन्न {declared} आहे "
        "आणि नोंदवलेल्या सदस्यांच्या उत्पन्नाची बेरीज {total} आहे. आवश्यक {required} पैकी {done} "
        "प्रकारची कागदपत्रे तपासली आहेत."
    ),
    "summary_corrections": "अर्ज दुरुस्तीसाठी {count} वेळा परत पाठवला होता.",
    "summary_remark": "अलीकडील शेरा, {role}: “{text}”",
    "missing_document": (
        "{document}: कागदपत्राची नोंद नाही.",
        "कागदपत्र मागवा किंवा कारण लिहून ‘लागू नाही’ अशी नोंद करा.",
    ),
    "invalid_document": (
        "{document}: कागदपत्र अवैध असल्याची नोंद आहे.",
        "तपासणीचा शेरा वाचा आणि आवश्यक असल्यास वैध कागदपत्र मागवा.",
    ),
    "unclear_document": (
        "{document}: कागदपत्राबाबत खुलासा आवश्यक आहे.",
        "पुढे जाण्यापूर्वी तपासणीच्या शेऱ्यातील मुद्दा स्पष्ट करून घ्या.",
    ),
    "unchecked": (
        "तपासणी बाकी: {documents}.",
        "ही कागदपत्रे अर्जातील माहितीशी पडताळून निष्कर्ष नोंदवा.",
    ),
    "income_difference": (
        "नमूद उत्पन्न व सदस्यांच्या उत्पन्नाची बेरीज यात {amount} इतका फरक आहे.",
        "दोन्ही रकमा उत्पन्नाच्या पुराव्याशी पडताळा आणि फरकाचे कारण नोंदवा.",
    ),
    "family_size": (
        "सदस्य संख्या {size} नमूद आहे, परंतु {listed} सदस्यांची नोंद आहे.",
        "कुटुंबातील सदस्यांची संख्या अर्जदाराकडून निश्चित करून घ्या.",
    ),
    "income_source": (
        "सदस्य {members} यांच्या उत्पन्नाचा स्रोत नोंदवलेला नाही.",
        "या उत्पन्नाचा स्रोत विचारून त्याची नोंद करा.",
    ),
    "zero_income": (
        "नमूद कौटुंबिक उत्पन्न शून्य आहे.",
        "कुटुंबाचा उदरनिर्वाह कसा होतो व त्याचा पुरावा कोणता, याची खात्री करा.",
    ),
    "purpose_details": (
        "प्रयोजन ‘इतर’ आहे, परंतु तपशील नोंदवलेला नाही.",
        "प्रमाणपत्र कशासाठी हवे आहे ते विचारून नोंद करा.",
    ),
    "correction": (
        "अर्ज यापूर्वी परत पाठवला होता: “{reason}”",
        "या मुद्द्याची पूर्तता झाल्याची खात्री करा.",
    ),
    "overdue": ("अंतिम मुदत उलटली आहे.", "या अर्जाला प्राधान्य द्या."),
    "due_soon": ("अंतिम मुदत जवळ आली आहे.", "उर्वरित तपासणी मुदतीपूर्वी पूर्ण करा."),
    "next_step": "पुरावे अर्जातील माहितीशी पडताळून आपला शेरा नोंदवा.",
    "draft": "आवश्यक {required} पैकी {done} प्रकारची कागदपत्रे तपासली.",
    "draft_points": "नोंदवलेले मुद्दे: {points}",
    "draft_none": "स्वयंचलित तपासणीत कोणताही प्रलंबित मुद्दा आढळला नाही.",
    "limitations": [
        "अपलोड केलेल्या फाइल उघडून वाचलेल्या नाहीत. फक्त नोंदवलेली माहिती तपासली आहे.",
        "कागदपत्र खरे आहे की नाही, हे तपासलेले नाही.",
        "नावे, पत्ते व मोठे क्रमांक वगळले आहेत.",
    ],
    "disclaimer": "हे केवळ AI साहाय्य आहे. अंतिम निर्णय सक्षम अधिकाऱ्यांचाच असतो.",
}

TEXTS = {Language.ENGLISH: EN, Language.MARATHI: MR}
_DEVANAGARI = str.maketrans("0123456789", "०१२३४५६७८९")


def number(value: int | str, language: Language) -> str:
    text = str(value)
    return text.translate(_DEVANAGARI) if language is Language.MARATHI else text


def rupees(value: int, language: Language) -> str:
    """Indian grouping: 12,34,567."""
    digits = str(value)
    head, tail = digits[:-3], digits[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return "₹" + number(",".join([*groups, tail]), language)


_AMOUNT = re.compile(r"\d[\d,]*\d")


def tidy(text: str, language: Language) -> str:
    """One number style per review: Indian grouping, and Devanagari digits in Marathi."""

    def regroup(match: re.Match[str]) -> str:
        token = match[0]
        plain = token.replace(",", "")
        if "," not in token and len(plain) < 5:  # a year or a small count
            return token
        return rupees(int(plain), Language.ENGLISH)[1:]

    text = text.replace("\u093e\u093e", "\u093e")  # a doubled vowel sign, a common model slip
    return number(_AMOUNT.sub(regroup, text), language)
