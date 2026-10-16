"""
Import every model module here so `Base.metadata` is fully populated
before Alembic's `--autogenerate` (or anything else) inspects it.
"""
from app.models.user import Role, Permission, User  # noqa: F401
from app.models.document import Document, DocumentPermission, DocumentChunk  # noqa: F401
from app.models.chat import Conversation, Message  # noqa: F401
from app.models.logs import QueryLog, RetrievalLog, VerificationResult, AgentExecution  # noqa: F401
from app.models.feedback import Feedback  # noqa: F401
