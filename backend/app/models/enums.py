"""
Enums shared across ORM models and Pydantic schemas.

Keeping these as Python enums (backed by Postgres ENUM types) rather than
free-text strings means invalid values are rejected at the database layer,
not just in application code.
"""
import enum


class RoleName(str, enum.Enum):
    ADMIN = "ADMIN"
    MANAGER = "MANAGER"
    EMPLOYEE = "EMPLOYEE"
    HR = "HR"
    FINANCE = "FINANCE"
    VIEWER = "VIEWER"


class DocumentStatus(str, enum.Enum):
    UPLOADED = "UPLOADED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class Modality(str, enum.Enum):
    TEXT = "text"
    TABLE = "table"
    IMAGE = "image"
    CHART = "chart"
    SCANNED_DOCUMENT = "scanned_document"
    PRESENTATION = "presentation"
    SPREADSHEET = "spreadsheet"


class MessageRole(str, enum.Enum):
    USER = "user"
    ASSISTANT = "assistant"


class ConfidenceLevel(str, enum.Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
