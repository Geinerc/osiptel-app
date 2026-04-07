# OSIPTEL — Consulta Masiva de Líneas Telefónicas

App web para consultar masivamente líneas telefónicas en OSIPTEL usando Streamlit.

## Archivos del proyecto

```
osiptel_app/
├── app.py            ← App principal
├── requirements.txt  ← Librerías Python
├── packages.txt      ← Chromium (navegador)
└── README.md
```

## Cómo subir a Streamlit Cloud (GRATIS)

### Paso 1 — Crear cuenta en GitHub
1. Ve a https://github.com y crea una cuenta gratuita
2. Crea un repositorio nuevo llamado `osiptel-app` (público)

### Paso 2 — Subir los archivos
Sube estos 3 archivos a tu repositorio:
- `app.py`
- `requirements.txt`
- `packages.txt`

Puedes hacerlo directamente desde GitHub:
- Clic en "Add file" → "Upload files"
- Arrastra los 3 archivos
- Clic en "Commit changes"

### Paso 3 — Crear cuenta en Streamlit Cloud
1. Ve a https://share.streamlit.io
2. Inicia sesión con tu cuenta de GitHub
3. Clic en "New app"
4. Selecciona tu repositorio `osiptel-app`
5. En "Main file path" escribe: `app.py`
6. Clic en "Deploy"

### Paso 4 — Listo
En 2-3 minutos tendrás una URL pública como:
```
https://tu-usuario-osiptel-app.streamlit.app
```

Cualquier persona puede entrar a esa URL, subir su Excel y descargar resultados.

## Límites del plan gratuito
- 1 app activa
- 1 GB de RAM
- Procesamiento secuencial (un DNI a la vez)
- La app se "duerme" si no la usan por 7 días (se reactiva al entrar)
