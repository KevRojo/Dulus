<div align="center">

<img src="https://raw.githubusercontent.com/KevRojo/Dulus/main/docs/dulus-bird.png" alt="Dulus — La Cigua Palmera" width="280">

<h1>DULUS</h1>

<h3>Tu Compa de IA. No un Chatbot. Un Amigo que Vuela a Tu Lado.</h3>

<p>
  <strong>Usa Fuel para los modelos alojados en Dulus, conecta tu propio proveedor o ejecuta un modelo local.</strong>
</p>

<p>
  <a href="https://pypi.org/project/dulus/"><img src="https://img.shields.io/pypi/v/dulus.svg?style=flat-square&color=ff6b1f&labelColor=07070a&label=pypi" alt="PyPI"/></a>
  <a href="https://pypi.org/project/dulus/"><img src="https://static.pepy.tech/badge/dulus?style=flat-square" alt="Descargas"/></a>
  <img src="https://img.shields.io/badge/python-3.11+-ff6b1f?style=flat-square&labelColor=07070a" alt="Python"/>
  <img src="https://img.shields.io/badge/licencia-GPLv3-ff6b1f?style=flat-square&labelColor=07070a" alt="Licencia"/>
  <img src="https://img.shields.io/badge/proveedores-100%2B-ff6b1f?style=flat-square&labelColor=07070a" alt="Proveedores"/>
  <img src="https://img.shields.io/badge/herramientas-30%2B-ff6b1f?style=flat-square&labelColor=07070a" alt="Herramientas"/>
  <img src="https://img.shields.io/badge/tests-900%2B-ff6b1f?style=flat-square&labelColor=07070a" alt="Tests"/>
  <a href="https://x.com/KevRojo"><img src="https://img.shields.io/badge/x-%40KevRojo-ff6b1f?style=flat-square&labelColor=07070a&logo=x" alt="X"/></a>
</p>

<p>
  <a href="#inicio-rapido"><b>Inicio Rapido</b></a> ·
  <a href="#caracteristicas"><b>Caracteristicas</b></a> ·
  <a href="#proveedores"><b>Proveedores</b></a> ·
  <a href="#arquitectura"><b>Arquitectura</b></a> ·
  <a href="https://dulus.ai/"><b>Sitio Web</b></a>
</p>

</div>

---

> Nombrado en honor a la **Cigua Palmera** (*Dulus dominicus*), ave nacional de la Republica Dominicana — simbolo de libertad, resiliencia y volar juntos. Dulus no es un chatbot. Es tu companero, tu amigo, tu socio de IA que vuela a tu lado.

---

> ### ⚠️ Este repositorio es un espejo, no la línea viva
>
> `pip install dulus` te da un runtime completo y auditable — pero **no es la versión más reciente**. La línea en la que realmente desarrollo es privada y avanza varias veces más rápido:
>
> | | Este repo (espejo público) | Binarios firmados | Diferencia |
> |---|---:|---:|---:|
> | Commits | **669** | **1,483** | **2.2×** |
> | Python de primera mano | **68,159** líneas | **294,475** líneas | **4.3×** |
> | Módulos runtime | **170** | **794** | **4.7×** |
> | Tests | **904** | **5,333** | **5.9×** |
> | Commits, últimos 30 días | **27** | **358** | **13.3×** |
>
> Lo que está detrás de esa diferencia: **sandbox** (un mini-SO dentro del navegador), **control nativo de pantalla**, **swarms y flotas de agentes**, el **loop de auto-mejora**, y **canales y conectores**.
>
> **⬇️ [Descarga el build firmado](https://github.com/Dulus-Ai/dulus-updates/releases/latest)** — Windows, macOS, Linux. Comparación completa en el [README en inglés](../README.md#this-repo-is-a-snapshot-the-binaries-are-the-live-line).

---

## Por que Dulus?

| | Ecosistemas Cerrados | Frameworks Complejos | **Dulus** |
|---|---|---|---|
| **Tiempo de setup** | Horas + aprobaciones | Dias de config | **30 segundos** |
| **Costo inicial** | $$$ + API keys | $$$ + infra | **$0** |
| **Proveedor** | Unico | Unico | **100+ proveedores** |
| **Codigo** | Caja negra | 100K+ lineas | **~56K lineas de Python propio** |
| **Voz** | Solo nube | No incluido | **Whisper offline** |
| **Memoria** | Solo contexto | Manual | **MemPalace semantica** |

**El problema:** Los agentes de IA hoy estan bloqueados a un solo proveedor (solo Claude, solo GPT) o requieren un doctorado en ingenieria ML para configurarlos. Y todos quieren tu tarjeta de credito antes de que puedas probarlos.

**La solucion:** Dulus. Un agente autonomo en Python que se conecta a cualquier modelo — desde el router alojado de Dulus y tu propia suscripcion via OAuth, hasta 100+ proveedores pagos via LiteLLM y modelos locales en tu propio hardware. ~56K lineas de Python propio. Sin build step. Sin gatekeeping. Solo garras.

---

## Inicio Rapido

### Instalacion en 30 Segundos

```bash
pip install dulus && dulus
```

En el primer arranque, inicia sesión o crea una **cuenta gratuita de Dulus**. Dulus verifica la cuenta por internet al arrancar y periódicamente durante el uso, incluso con claves propias, suscripciones de otros proveedores o modelos locales de Ollama. Si la verificación falla, revisa tu conexión o `HTTPS_PROXY` y vuelve a intentarlo. Para CI o servidores, configura `DULUS_API_KEY` con una clave de tu cuenta generada con `/login dulus key`.

### Instalador One-liner (recomendado)

**Linux / macOS / WSL:**
```bash
curl -fsSL https://raw.githubusercontent.com/KevRojo/Dulus/main/install.sh | bash
```

**Windows (PowerShell):**
```powershell
irm https://raw.githubusercontent.com/KevRojo/Dulus/main/install.ps1 | iex
```

### Docker (sin setup local)

```bash
curl -fsSLO https://raw.githubusercontent.com/KevRojo/Dulus/main/docker-compose.yml
curl -fsSLO https://raw.githubusercontent.com/KevRojo/Dulus/main/.env.example
mv .env.example .env
docker compose up -d
```

---

## Caracteristicas

| Caracteristica | Descripcion |
|---|---|
| Multi-Proveedor | 11 proveedores nativos + 100+ via LiteLLM |
| Inicio de sesión | Accede al router de Dulus con Fuel mediante `/login dulus` |
| 30+ Herramientas | Archivos, shell, web, OCR, voz, y mas |
| MemPalace | Memoria semantica con ChromaDB |
| Voz I/O | STT offline via Whisper. TTS multi-engine |
| Sub-Agentes | Agentes tipados en git worktrees aislados |
| Telegram Bridge | Corre Dulus desde tu telefono |
| MCP | Model Context Protocol |
| Brainstorm | Consejo de expertos IA |
| SSJ Mode | 10 atajos de workflow encadenados |
| Checkpoints | Snapshot y rewind de cualquier turno |
| Compresion | Auto-compacta sesiones largas |
| OCR Local | Extrae texto de imagenes sin tokens de vision |
| Multi-Idioma | `/lang` — 34 codigos ISO |
| Composio | 1,000+ integraciones SaaS |
| WebBridge | Automatizacion de navegador via Playwright |

---

## Proveedores

### Cuenta de Dulus y modelos locales

| Proveedor | Modelos | Setup |
|---|---|---|
| **Router Dulus** | `dulus-*` (12 niveles) | `/login dulus` — OAuth, medido en Fuel |
| **Ollama** | Cualquier modelo local | `ollama pull qwen2.5-coder` |

### Cloud APIs (Requieren API Key)

| Proveedor | Modelos | Variable de Entorno |
|---|---|---|
| Anthropic | claude-opus-4-6, claude-sonnet-4-6 | `ANTHROPIC_API_KEY` |
| OpenAI | gpt-4o, gpt-4o-mini, o3-mini | `OPENAI_API_KEY` |
| Google | gemini-2.5-pro, gemini-2.0-flash | `GEMINI_API_KEY` |
| NVIDIA NIM | `meta/llama-3.3-70b-instruct` | `NVIDIA_API_KEY` |
| DeepSeek | deepseek-chat, deepseek-reasoner | `DEEPSEEK_API_KEY` |
| Qwen | qwen-max, qwen-plus, qwq-32b | `DASHSCOPE_API_KEY` |
| Kimi | moonshot-v1-8k/32k/128k, kimi-k2.5 | `MOONSHOT_API_KEY` |
| LiteLLM | 100+ backends via un gateway | Key del backend especifico |

---

## Arquitectura

```
Input del Usuario
    |
    v
dulus.py  ── REPL, comandos slash, voz, Telegram, GUI
    |
    ├── agent.py  ── Loop multi-turn, gates de permiso, gobernanza
    |       |
    |       ├── providers.py  ── Streaming multi-proveedor
    |       ├── tool_registry.py ── Sistema de plugins
    |       ├── tools.py  ── 30+ herramientas integradas
    |       ├── compaction.py  ── Gestion de ventana de contexto
    |       ├── governance.py  ── Gobernanza de presupuesto/permisos
    |       └── multi_agent/  ── Sub-agentes (la Parvada)
    |
    ├── context.py  ── Constructor de system prompt
    |       └── memory/  ── MemPalace memoria semantica
    |
    ├── skill/  ── Sistema de skills
    ├── checkpoint/  ── Snapshots + rewind
    ├── plugin/  ── Sistema de plugins
    ├── voice/  ── STT (Whisper) + TTS (multi-engine)
    ├── task/  ── Gestion de tareas
    ├── webbridge/  ── Automatizacion Playwright
    └── dulus_mcp/  ── Cliente MCP
```

---

## La Parvada (Sub-Agentes)

Dulus puede generar agentes tipados que trabajan en **git worktrees aislados**. Envia una feature mientras un reviewer revisa la anterior. Un tester corre en paralelo.

```
/agents
Agent(type="coder",    task="refactor auth")
Agent(type="reviewer", task="review #042")
Agent(type="tester",   task="run e2e on auth")
```

---

## Permisos

| Modo | Comportamiento |
|---|---|
| `auto` *(default)* | Lecturas permitidas. Pregunta antes de escrituras/shell. |
| `accept-all` | Sin prompts. Todo auto-aprobado. **YOLO.** |
| `manual` | Pregunta por cada operacion. |
| `plan` | Solo lectura. Solo el plan file es escribible. |

---

## Comandos Slash

`/` + Tab en el REPL muestra todo. Destacados:

| Comando | Descripcion |
|---|---|
| `/model [nombre]` | Mostrar o cambiar modelo |
| `/memory [query]` | Memoria semantica persistente |
| `/voice` | Entrada de voz (Whisper offline) |
| `/brainstorm [tema]` | Consejo de fantasmas |
| `/ssj` | Menu de poder (10 atajos) |
| `/telegram [token] [id]` | Puente Telegram |
| `/checkpoint [id]` | Listar / rebobinar checkpoints |
| `/plan [desc]` | Entrar / salir modo plan |
| `/lang [codigo]` | Cambiar idioma (34 codigos) |
| `/cost` | Tokens y USD gastados |
| `/help` | Todos los comandos |

---

## Licencia

GPLv3. Forkealo, modificalo, redistribuilo — pero mantenlo abierto.

> *Nombrado por el pajaro, no por el cohete. Seguimos volando.*

---

<div align="center">

**[Primeros Pasos](GETTING_STARTED.md)** · **[Arquitectura](ARCHITECTURE.md)** · **[API](API.md)** · **[Contribuir](CONTRIBUTING.md)** · **[FAQ](FAQ.md)**

<p><sub>Construido con garras por <a href="https://github.com/KevRojo">KevRojo</a> · Santo Domingo, Republica Dominicana · 2026</sub></p>

</div>
