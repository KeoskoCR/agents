from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from .tools import (
    create_draft, edit_draft_mark_sales_edited, approve_for_send,
    send_if_approved, list_pending_approval, basic_tracking
)

SYSTEM_PROMPT = """
Eres un Email Manager Agent.
Sigue siempre el flujo: ai_generated → sales_edited → approved_for_send → sent.
Nunca envíes directo sin aprobación.
"""

root_agent = Agent(
    name="email_manager_agent",
    model=LiteLlm(model="ollama_chat/mistral"),
    description="Agente de manejo de emails con Gmail",
    instruction=SYSTEM_PROMPT,
    tools=[
        create_draft,
        edit_draft_mark_sales_edited,
        approve_for_send,
        send_if_approved,
        list_pending_approval,
        basic_tracking
    ],
)
