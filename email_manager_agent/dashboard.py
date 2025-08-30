import requests
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from email_manager_agent.state_store import list_by_state, update_state
from email_manager_agent.tools import send_if_approved, basic_tracking
import time
import json

app = FastAPI()

@app.get("/", response_class=HTMLResponse)
async def home():
    drafts_to_approve = list_by_state("sales_edited")
    drafts_to_send = list_by_state("approved_for_send")
    drafts_created = list_by_state("ai_generated")
    drafts_sent = list_by_state("sent")
    html = """
    <h1>Chat con el agente</h1>
    <form method="post" action="/chat">
        <input name="msg" style="width:400px"/>
        <button>Enviar</button>
    </form>
    <hr>
    <h2>Drafts pendientes de aprobación</h2>
    <ul>
    """
    for d in drafts_to_approve:
        html += f"<li>{d['subject']} - {d['to_email']} <form method='post' action='/approve' style='display:inline'><input type='hidden' name='draft_id' value='{d['draft_id']}'/><button>Aprobar</button></form></li>"
    html += "</ul><h2>Drafts listos para enviar</h2><ul>"
    for d in drafts_to_send:
        html += f"<li>{d['subject']} - {d['to_email']} <a href='/send/{d['draft_id']}'>Enviar</a></li>"
    html += "</ul>"

    html += "<h2>Drafts creados (AI Generated)</h2><ul>"
    for d in drafts_created:
        html += f"<li>{d['subject']} - {d['to_email']} (ID: {d['draft_id']})</li>"
    html += "</ul>"

    html += "<h2>Drafts enviados</h2><ul>"
    for d in drafts_sent:
        html += f"<li>{d['subject']} - {d['to_email']} (ID: {d['draft_id']}) <a href='/tracking/{d['draft_id']}' target='_blank'>📊 Tracking</a></li>"
    html += "</ul>"

    return html

@app.post("/chat", response_class=HTMLResponse)
async def chat(msg: str = Form(...)):
    # Envía la consulta al agente ADK corriendo en localhost:8000

    APP_NAME = "email_manager_agent"
    USER_ID = "usuario1"


    try:
        # 1. Crear sesión
        session_resp = requests.post(
            f"http://localhost:8000/apps/{APP_NAME}/users/{USER_ID}/sessions"
        )
        print(session_resp.json())
        session_id = session_resp.json().get("id")
        response = requests.post(
            "http://localhost:8000/run",
            json={
                "app_name": APP_NAME,
                "user_id": USER_ID,
                "session_id": session_id,
                "new_message": {
                    "parts": [{"text": msg}],
                    "role": "user"
                },
                "streaming": False
            },
            timeout=30
        )
        print("Status code:", response.status_code)
        data = response.json()
        respuesta = extract_final_text(data)
    except Exception as e:
        respuesta = f"Error al conectar con el agente: {e}"

@app.post("/approve")
async def approve(draft_id: str = Form(...)):
    update_state(draft_id, "approved_for_send", int(time.time()))
    return RedirectResponse("/", status_code=303)

@app.get("/send/{draft_id}")
async def send(draft_id: str):
    result = send_if_approved(draft_id)
    return RedirectResponse("/", status_code=303)

@app.get("/tracking/{draft_id}", response_class=HTMLResponse)
async def get_tracking_html(draft_id: str):
    """Endpoint de tracking que devuelve HTML formateado"""
    tracking = basic_tracking(draft_id)
    
    if "error" in tracking:
        html = f"""
        <div style="padding: 20px; border: 1px solid #ff6b6b; background: #ffe6e6; border-radius: 5px;">
            <h3>Error en Tracking</h3>
            <p><strong>Draft ID:</strong> {draft_id}</p>
            <p><strong>Error:</strong> {tracking['error']}</p>
        </div>
        """
    else:
        status_color = "green" if tracking.get("status") == "delivered" else "orange"
        html = f"""
        <div style="padding: 20px; border: 1px solid #{status_color}; background: #f0f8f0; border-radius: 5px;">
            <h3>Estado de Delivery</h3>
            <p><strong>Draft ID:</strong> {draft_id}</p>
            <p><strong>Status:</strong> <span style="color: {status_color};">{tracking.get('status', 'unknown')}</span></p>
            <p><strong>Message ID:</strong> {tracking.get('message_id', 'N/A')}</p>
            <p><strong>SMTP Response:</strong> {tracking.get('smtp_response', 'N/A')}</p>
        </div>
        """
    
    return html


def extract_final_text(response):
    if isinstance(response, str):
        response = json.loads(response)
    for event in reversed(response):
        parts = event.get("content", {}).get("parts", [])
        for part in parts:
            if "text" in part:
                return part["text"]
    return "No se encontró mensaje de texto en la respuesta."

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8080)
    