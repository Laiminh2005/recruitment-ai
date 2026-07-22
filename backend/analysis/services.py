import re
import unicodedata


INTEREST_POSITIVE_KEYWORDS = [
    "đi làm được",
    "được đi làm",
    "có được đi làm",
    "đi làm rồi",
    "xuống được",
    "mai xuống",
    "có xuống",
]

INTEREST_NEGATIVE_KEYWORDS = [
    "không đi làm được",
    "không đi được",
    "không xuống được",
    "không xuống",
    "không làm",
    "bận không đi",
]

FOLLOW_UP_KEYWORDS = [
    "gọi lại",
    "tối về",
    "nói chuyện với anh",
    "nói chuyện với chị",
    "trao đổi với anh",
    "trao đổi với chị",
    "bảo với anh",
    "bảo với chị",
]

DOCUMENT_KEYWORDS = {
    "cccd": ["cccd", "căn cước", "căn cước công dân", "công dân gốc"],
    "photo_cccd": ["phô tô", "photo", "phôtô"],
    "giay_xac_nhan_dan_su": [
        "giấy xác nhận dân sự",
        "xác nhận dân sự",
        "xin dấu",
        "trên xã",
    ],
}

INTERVIEW_KEYWORDS = [
    "phỏng vấn",
    "đi phỏng vấn",
    "xuống đây",
    "xuống em",
]

LOCATION_KEYWORDS = {
    "Lào Cai": ["lào cai", "lao cai"],
    "Hà Nội": ["hà nội", "ha noi"],
    "Đông Anh": ["đông anh", "dong anh"],
    "Hà Đông": ["hà đông", "ha dong"],
}


def normalize_text(text: str) -> str:
    """
    Chuẩn hóa text để so khớp keyword dễ hơn:
    - viết thường
    - bỏ dấu tiếng Việt
    - gộp khoảng trắng
    """

    if not text:
        return ""

    text = text.lower()
    text = unicodedata.normalize("NFD", text)

    text = "".join(
        char for char in text
        if unicodedata.category(char) != "Mn"
    )

    text = text.replace("đ", "d")
    text = re.sub(r"\s+", " ", text).strip()

    return text


def find_matches(text: str, keywords: list[str]) -> list[str]:
    normalized_text = normalize_text(text)
    matched = []

    for keyword in keywords:
        normalized_keyword = normalize_text(keyword)

        if normalized_keyword in normalized_text:
            matched.append(keyword)

    return matched


def extract_documents(text: str) -> list[str]:
    documents = []

    for document_type, keywords in DOCUMENT_KEYWORDS.items():
        matches = find_matches(text, keywords)

        if matches:
            documents.append(document_type)

    return documents


def extract_locations(text: str) -> list[str]:
    locations = []

    for location_name, keywords in LOCATION_KEYWORDS.items():
        matches = find_matches(text, keywords)

        if matches:
            locations.append(location_name)

    return locations


def determine_candidate_interest(text: str) -> str:
    positive_matches = find_matches(text, INTEREST_POSITIVE_KEYWORDS)
    negative_matches = find_matches(text, INTEREST_NEGATIVE_KEYWORDS)

    if negative_matches and not positive_matches:
        return "not_interested"

    if positive_matches:
        return "interested"

    return "unclear"


def determine_availability(text: str) -> str:
    interview_matches = find_matches(text, INTERVIEW_KEYWORDS)
    follow_up_matches = find_matches(text, FOLLOW_UP_KEYWORDS)

    if follow_up_matches:
        return "needs_follow_up"

    if interview_matches:
        return "available_or_discussing_interview"

    return "unknown"


def determine_next_action(
    candidate_interest: str,
    availability: str,
    mentioned_documents: list[str],
) -> str:
    if candidate_interest == "not_interested":
        return "mark_as_not_interested"

    if availability == "needs_follow_up":
        return "call_back_candidate"

    if mentioned_documents:
        return "prepare_documents_and_schedule"

    if candidate_interest == "interested":
        return "schedule_interview"

    return "manual_review"


def calculate_suitability_score(
    candidate_interest: str,
    availability: str,
    mentioned_documents: list[str],
    locations: list[str],
) -> int:
    score = 50

    if candidate_interest == "interested":
        score += 20
    elif candidate_interest == "not_interested":
        score -= 30

    if availability == "available_or_discussing_interview":
        score += 15
    elif availability == "needs_follow_up":
        score += 5

    if mentioned_documents:
        score += 10

    if locations:
        score += 5

    return max(0, min(100, score))


def build_summary(
    candidate_interest: str,
    availability: str,
    mentioned_documents: list[str],
    locations: list[str],
) -> str:
    parts = []

    if candidate_interest == "interested":
        parts.append("Cuộc gọi cho thấy ứng viên hoặc người nhà có phản hồi tích cực về việc đi làm/phỏng vấn.")
    elif candidate_interest == "not_interested":
        parts.append("Cuộc gọi cho thấy ứng viên chưa sẵn sàng hoặc không quan tâm.")
    else:
        parts.append("Cuộc gọi chưa đủ rõ để xác định mức độ quan tâm của ứng viên.")

    if availability == "needs_follow_up":
        parts.append("Cần gọi lại để trao đổi trực tiếp hoặc xác nhận thêm thông tin.")
    elif availability == "available_or_discussing_interview":
        parts.append("Nội dung có nhắc đến việc xuống phỏng vấn hoặc trao đổi lịch trình.")

    if mentioned_documents:
        parts.append("Cuộc gọi có nhắc đến giấy tờ cần chuẩn bị.")

    if locations:
        parts.append(f"Có nhắc đến địa điểm: {', '.join(locations)}.")

    return " ".join(parts)


def analyze_transcript_rules(full_text: str, segments: list | None = None) -> dict:
    """
    Phân tích transcript bằng keyword/rule.
    Không dùng AI model.
    """

    segments = segments or []

    positive_interest_matches = find_matches(full_text, INTEREST_POSITIVE_KEYWORDS)
    negative_interest_matches = find_matches(full_text, INTEREST_NEGATIVE_KEYWORDS)
    follow_up_matches = find_matches(full_text, FOLLOW_UP_KEYWORDS)
    interview_matches = find_matches(full_text, INTERVIEW_KEYWORDS)

    mentioned_documents = extract_documents(full_text)
    locations = extract_locations(full_text)

    candidate_interest = determine_candidate_interest(full_text)
    availability = determine_availability(full_text)

    next_action = determine_next_action(
        candidate_interest=candidate_interest,
        availability=availability,
        mentioned_documents=mentioned_documents,
    )

    suitability_score = calculate_suitability_score(
        candidate_interest=candidate_interest,
        availability=availability,
        mentioned_documents=mentioned_documents,
        locations=locations,
    )

    summary = build_summary(
        candidate_interest=candidate_interest,
        availability=availability,
        mentioned_documents=mentioned_documents,
        locations=locations,
    )

    return {
        "summary": summary,
        "candidate_interest": candidate_interest,
        "availability": availability,
        "mentioned_documents": mentioned_documents,
        "locations": locations,
        "next_action": next_action,
        "suitability_score": suitability_score,
        "rule_version": "rules_v1",

        "matched_rules": {
            "positive_interest": positive_interest_matches,
            "negative_interest": negative_interest_matches,
            "follow_up": follow_up_matches,
            "interview": interview_matches,
        },

        "segment_count": len(segments),
    }