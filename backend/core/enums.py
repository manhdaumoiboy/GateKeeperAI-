from enum import Enum


class Role(str, Enum):
    RESIDENT = "resident"
    SECURITY = "security"


class VisitorType(str, Enum):
    GUEST = "guest"
    SHIPPER = "shipper"
    HELPER = "helper"


class PassStatus(str, Enum):
    ACTIVE = "active"
    USED = "used"
    REVOKED = "revoked"
    EXPIRED = "expired"


class AccessLogResult(str, Enum):
    GRANTED = "granted"
    DENIED = "denied"


class Method(str, Enum):
    QR_SCAN = "qr_scan"
    MANUAL_ENTRY = "manual_entry"


class ErrorCode(str, Enum):
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    NOT_FOUND = "NOT_FOUND"
    PASS_NOT_FOUND = "PASS_NOT_FOUND"
    PASS_EXPIRED = "PASS_EXPIRED"
    PASS_ALREADY_USED = "PASS_ALREADY_USED"
    PASS_REVOKED = "PASS_REVOKED"
    AI_AGENT_TIMEOUT = "AI_AGENT_TIMEOUT"
    AI_LOW_CONFIDENCE = "AI_LOW_CONFIDENCE"
