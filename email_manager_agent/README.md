# Email Manager Agent

## Instalación - 1
```bash
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
```

## Configuración
1. Crea credenciales OAuth de Gmail en Google Cloud Console.
2. Descarga `credentials.json` y colócalo en la raíz del proyecto.

## Uso
### 1. Correr el agente con ADK
```bash
adk web
```

### 2. Dashboard de aprobación
```bash
uvicorn dashboard:app --reload --port 8080
```
Abrir: http://127.0.0.1:8080

### 3. Flujo de drafts
- AI genera draft: `ai_generated`
- Ventas edita: `sales_edited`
- Se aprueba: `approved_for_send`
- Se envía: `sent`

### Multiusuario
Cada login crea un archivo `gmail_token_<email>.json`.


# Correr mistral
#Correr adk web
# Correr chat