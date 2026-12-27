"""Send due reminders and hand silent customers to ops. Run on a schedule."""
from app.db import SessionLocal
from app.services.conversation_service import ConversationService

with SessionLocal() as db:
    print(ConversationService.send_reminders(db))
