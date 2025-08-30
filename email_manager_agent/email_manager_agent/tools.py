import base64, time, os, pickle
from email.message import EmailMessage
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from .state_store import upsert_draft, update_state, list_by_state, get_draft

SCOPES = [
    "https://www.googleapis.com/auth/gmail.compose",
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
]

TEMPLATES_DIR = Path(__file__).parent / "templates"

def gmail_service(user_email: str):
    token_file = f"gmail_token_{user_email}.json"
    creds = None
    if os.path.exists(token_file):
        with open(token_file, "rb") as f:
            creds = pickle.load(f)
    if not creds or not getattr(creds, "valid", False):
        if creds and getattr(creds, "expired", False) and getattr(creds, "refresh_token", None):
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_file, "wb") as f:
            pickle.dump(creds, f)
    return build("gmail", "v1", credentials=creds)

def create_draft(user_email: str, subject: str, to_email: str, client: str = "default") -> dict:
    service = gmail_service(user_email)
    template_file = TEMPLATES_DIR / f"{client}.txt"
    if not template_file.exists():
        template_file = TEMPLATES_DIR / "default.txt"
    body = template_file.read_text().format(client=client)
    message = EmailMessage()
    message.set_content(body)
    message["To"] = to_email
    message["From"] = user_email
    message["Subject"] = subject

    encoded = base64.urlsafe_b64encode(message.as_bytes()).decode()
    draft = service.users().drafts().create(userId="me", body={"message": {"raw": encoded}}).execute()

    upsert_draft(draft["id"], subject, to_email, body, "ai_generated")
    return {"draft_id": draft["id"], "state": "ai_generated"}

def edit_draft_mark_sales_edited(draft_id: str, new_body: str):
    update_state(draft_id, "sales_edited")
    return {"draft_id": draft_id, "state": "sales_edited", "body": new_body}

def approve_for_send(draft_id: str):
    update_state(draft_id, "approved_for_send")
    return {"draft_id": draft_id, "state": "approved_for_send"}

def send_if_approved(draft_id: str):
    draft = get_draft(draft_id)
    if not draft:
        return {"error": "Draft not found"}
    if draft[4] != "approved_for_send":
        return {"error": "Draft not approved for send"}
    user_email = draft[2]  # to_email
    # Recupera el usuario que creó el draft, ajusta si tienes ese dato en la DB
    # Aquí asumimos que el "from" es el usuario autenticado, puedes ajustar según tu modelo de datos
    service = gmail_service(user_email)
    # Envía el draft usando la API de Gmail
    service.users().drafts().send(userId="me", body={"id": draft_id}).execute()
    update_state(draft_id, "sent")
    return {"draft_id": draft_id, "state": "sent"}

def list_pending_approval():
    return list_by_state("sales_edited")

def basic_tracking(draft_id: str) -> dict:
    """Tracking usando búsqueda por asunto y destinatario"""
    try:
        draft = get_draft(draft_id)
        if not draft:
            return {"error": "Draft not found"}
        
        if draft[4] != "sent":
            return {"error": "Draft not sent yet"}
        
        user_email = draft[2]  # to_email
        subject = draft[1]     # subject
        
        service = gmail_service(user_email)
        
        # Busca mensajes enviados con el mismo asunto
        # Usa comillas para buscar el asunto exacto
        query = f'subject:"{subject}" is:sent newer_than:7d'
        
        print(f"Buscando con query: {query}")  # Debug
        
        messages = service.users().messages().list(
            userId="me",
            q=query,
            maxResults=10
        ).execute()
        
        print(f"Resultados de búsqueda: {messages}")  # Debug
        
        if not messages.get('messages'):
            return {"status": "message_not_found", "query": query}
        
        # Obtiene el mensaje más reciente
        message_id = messages['messages'][0]['id']
        message = service.users().messages().get(
            userId="me",
            id=message_id,
            format="metadata",
            metadataHeaders=["Subject", "To", "Date", "X-SMTP-Response"]
        ).execute()
        
        #print(f"Detalles del mensaje: {message}")  # Debug
        
        # Extrae headers útiles
        headers = message.get('payload', {}).get('headers', [])
        subject_found = next((h['value'] for h in headers if h['name'] == 'Subject'), '')
        to_email_found = next((h['value'] for h in headers if h['name'] == 'To'), '')
        
        print(f"=== DEBUG COMPARACIÓN ===")
        print(f"Subject esperado: '{subject}' (longitud: {len(subject)})")
        print(f"Subject encontrado: '{subject_found}' (longitud: {len(subject_found)})")
        print(f"¿Son iguales?: {subject == subject_found}")
        print(f"Representación bytes esperado: {repr(subject)}")
        print(f"Representación bytes encontrado: {repr(subject_found)}")
        print(f"ASCII esperado: {[ord(c) for c in subject]}")
        print(f"ASCII encontrado: {[ord(c) for c in subject_found]}")
        print(f"=========================")

        # Comparación robusta (ignora espacios al inicio y final)
        subject_clean = subject.strip()
        subject_found_clean = subject_found.strip()
        # Verifica si es el mensaje correcto
        if subject_found_clean == subject_clean:
            print("Mensaje correcto")
            # Busca headers de delivery
            smtp_response = next((h['value'] for h in headers if h['name'] == 'X-SMTP-Response'), None)
            
            # Determina el estado basado en headers de delivery
            if smtp_response and "250" in smtp_response:
                status = "delivered"
            elif smtp_response and "5" in smtp_response[:1]:
                status = "failed"
            else:
                status = "sent"
            
            return {
                "draft_id": draft_id,
                "message_id": message_id,
                "status": status,
                "subject": subject_found,
                "to_email": to_email_found,
                "smtp_response": smtp_response,
                "timestamp": message.get('internalDate')
            }
        else:
            print("Mensaje incorrecto")
            return {"status": "message_mismatch", "expected_subject": subject, "found_subject": subject_found}
        
    except Exception as e:
        return {"error": f"Tracking failed: {str(e)}"}
