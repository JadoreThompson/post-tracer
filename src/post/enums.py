from enum import StrEnum


class Platform(StrEnum):
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    YOUTUBE = "youtube"
    FACEBOOK = "facebook"
    X = "x"
    THREADS = "threads"


class PostStatus(StrEnum):
    ACTIVE = "active"
    NOT_FOUND = "not_found"
    ERROR = "error"


class PostSortField(StrEnum):
    UPLOADED_AT = "uploaded_at"
    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"


class SortOrder(StrEnum):
    ASC = "asc"
    DESC = "desc"
