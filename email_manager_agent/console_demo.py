from email_manager_agent.tools import (
    create_draft,
    edit_draft_mark_sales_edited,
    approve_for_send,
    send_if_approved,
    basic_tracking,
)

def run_flow():
    user_email = input("👉 Ingresa tu correo Gmail: ")
    to_email = input("👉 Ingresa destinatario: ")
    subject = input("👉 Ingresa asunto: ")

    # Paso 1: Crear draft con AI
    draft = create_draft(user_email, subject, to_email, client="default")
    draft_id = draft["draft_id"]
    print(f"✅ Draft creado con ID {draft_id}, estado: {draft['state']}")

    # Paso 2: Simular edición de ventas
    edited_body = input("👉 Ingresa edición del cuerpo del correo: ")
    draft = edit_draft_mark_sales_edited(draft_id, edited_body)
    print(f"✍️ Draft editado, nuevo estado: {draft['state']}")

    # Paso 3: Aprobación
    draft = approve_for_send(draft_id)
    print(f"👍 Draft aprobado, estado: {draft['state']}")

    # Paso 4: Envío
    draft = send_if_approved(draft_id)
    print(f"📨 Draft enviado, estado: {draft['state']}")

    # Paso 5: Tracking
    tracking = basic_tracking(draft_id)
    print(f"📊 Tracking: {tracking}")

if __name__ == "__main__":
    run_flow()
