<p align="center">
  <img src="assets/bird.png" width="128" alt="El ave de Dulus, una cigua palmera dorada en pleno vuelo">
</p>

<h1 align="center">Dulus</h1>

<p align="center">
  <b>El motor privado detrás de la app de escritorio de Dulus.</b><br>
  La parte de Dulus que no se instala con <code>pip install</code>.
</p>

<p align="center">
  <a href="https://dulus.ai/es/download/"><b>Descarga la app</b></a> ·
  <a href="https://dulus.ai/es/pricing/"><b>Planes</b></a> ·
  <a href="BENCHMARKS.md">Benchmark</a> ·
  <a href="AUDIT.md">Auditoría</a> ·
  <a href="README.md">English</a>
</p>

<p align="center"><img src="assets/gifs/agent.gif" width="880" alt="Dulus arreglando un test que falla: busca, lee y corre el test, recibe una indicación a mitad de tarea, arregla la causa y vuelve a correr la suite"></p>

<p align="center"><a href="https://dulus.ai/es/download/"><b>Descárgala gratis</b></a> · <a href="https://dulus.online/es/account/?plan=operator#plans"><b>Obtener Operator: $147 de Fuel por $49 al mes</b></a> · <a href="https://dulus.ai/es/pricing/">Planes</a></p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/at-a-glance-dark.svg">
    <img src="assets/at-a-glance-light.svg" width="880" alt="9,242 pruebas automatizadas, 99.7% pasan · 1,778 commits en 148 días · 424 pull requests, todos mergeados por un humano · 117 herramientas integradas · 26 asientos en la Mesa Redonda">
  </picture>
</p>

<p align="center"><b>Más de 70,000 capacidades abiertas, a un clic.</b><br>~69,000 skills · ~1,900 servidores MCP · 1,946 plugins de los ecosistemas de Anthropic y Hermes. Todos con licencia abierta, y Auto-adapt los convierte en herramientas nativas de Dulus.</p>

---

<!-- release-scans:start -->
> **Release v7.0.9 · Reportes de VirusTotal de 7 archivos**
> Windows, Linux y macOS Intel: [reportes, descargas exactas y hashes SHA-256](SECURITY.md#virustotal-reports-v709).
>
> Los reportes corresponden a los archivos indicados. No certifican firmas digitales, no son auditorías independientes ni garantías. Mantén tu antivirus activado.
<!-- release-scans:end -->

## "¿Eso es todo?"

Si instalaste Dulus desde GitHub y pensaste *¿eso es todo?*, conociste el núcleo, no la app.

Dulus empezó como un agente de terminal de código abierto. Sigue en GitHub, sigue gratis y sigue siendo un buen lugar para trastear. La **app de escritorio de Dulus** es todo lo que creció encima: la experiencia completa que descargas en [dulus.ai](https://dulus.ai/es/download/). Esta página reúne qué hace, el trabajo detrás y las mediciones que lo respaldan.

> Dulus es un agente de IA para tu escritorio y tu terminal. Trabaja en tus archivos, tu shell, tu navegador y tu pantalla — con el modelo que elijas. Y cuando una sola mente no basta, llama a la bandada.

## Míralo trabajar

Cada clip es la interfaz misma de la app de escritorio corriendo una demo: datos de demo, la interfaz real. Lo que ves es lo que la app dibuja.

### Mesa Redonda
Sienta modelos distintos en una mesa. Lo discuten, se llaman por su nombre, y Dulus te trae una sola respuesta.

<p align="center"><img src="assets/gifs/roundtable.gif" width="880" alt="Dulus sienta tres modelos en una mesa redonda; cada uno trabaja la pregunta con sus herramientas y Dulus resume una sola recomendación"></p>

### Cualquier modelo, a mitad de la conversación
Cámbialo con <code>/model</code> y la próxima respuesta ya es del nuevo: tus propias claves, un modelo en tu máquina o los modelos alojados por Dulus.

<p align="center"><img src="assets/gifs/models.gif" width="880" alt="Al escribir /model salen modelos de muchos proveedores; al escoger uno, la conversación sigue y la próxima respuesta ya es de ese modelo"></p>

### Velocidad del modelo
Abre Thinking para elegir una de las velocidades que admite el modelo actual.

<p align="center"><img src="assets/gifs/model-speed.gif" width="880" alt="Selección de Fast en el menú Thinking del modelo activo"></p>

### Varias cuentas
Cambia de espacio de ChatGPT desde la tarjeta de cuota. La tarjeta muestra el saldo del espacio seleccionado.

<p align="center"><img src="assets/gifs/multi-account.gif" width="880" alt="Cambio de Personal a Acme Studio y confirmación del espacio activo"></p>

### Profundidad de memoria
Elige si Dulus busca recuerdos en el proyecto actual, en todos los proyectos o también en las conversaciones anteriores.

<p align="center"><img src="assets/gifs/memory-depth.gif" width="880" alt="Selección de todos los proyectos y las sesiones de chat en Memory-Depth"></p>

### Nada riesgoso sin tu permiso
Un comando que no se puede deshacer pregunta primero, en el mismo chat: lo apruebas una vez, o siempre.

<p align="center"><img src="assets/gifs/control.gif" width="880" alt="Dulus pregunta antes de borrar una carpeta de build; el usuario da Always allow y el comando corre"></p>

### Un navegador de verdad que maneja
Navega por ti en WebDrive, un navegador de verdad dentro de la app, y te dice qué leyó.

<p align="center"><img src="assets/gifs/webdrive.gif" width="880" alt="Dulus abre una página de estado en el panel WebDrive, sigue el enlace del incidente y contesta en el chat con lo que leyó"></p>

### Las decisiones son tuyas
Lo que solo tú puedes decidir te espera aquí. Contéstalo, y el trabajo que esperaba puede arrancar.

<p align="center"><img src="assets/gifs/tasks.gif" width="880" alt="El tablero de tareas con una tarjeta de decisión; el usuario escoge la opción recomendada y las tareas bloqueadas quedan listas"></p>

### ~1,900 servidores MCP, instalados como conexiones
Escoges uno del market, lo instalas, inicias sesión y sus herramientas quedan listas.

<p align="center"><img src="assets/gifs/mcp.gif" width="880" alt="Instalando un servidor MCP desde el market: Connect, Install, Sign in y la conexión con sus herramientas"></p>

### Un catálogo abierto de plugins
1,946 plugins abiertos, de la A a la Z, incluidos los plugins oficiales de Anthropic y el catálogo de la comunidad de Hermes: busca, filtra, lee uno y Auto-adapt lo convierte en herramientas nativas.

<p align="center"><img src="assets/gifs/plugins.gif" width="880" alt="El Plugins Market con una búsqueda y un tag, la ficha de un plugin y Auto-adapt pasándoselo al pet"></p>

### Packs de skills
Un catálogo de ~69,000 skills abiertos, más packs curados para un tipo de trabajo, instalados en su propio workspace y perfil.

<p align="center"><img src="assets/gifs/skills.gif" width="880" alt="Instalando el pack de skills de diseño en un workspace y un perfil propios"></p>

### Astral Images
Con tus propias claves: un prompt hace una imagen, y la imagen es la referencia de la siguiente.

<p align="center"><img src="assets/gifs/images.gif" width="880" alt="Astral Images haciendo una imagen a partir de un prompt y usándola como referencia de la siguiente"></p>

### Astral Video
Kling, Veo o Sora con tus propias claves. Describe la toma, y se renderiza mientras sigues trabajando.

<p align="center"><img src="assets/gifs/video.gif" width="880" alt="Astral Video renderizando un clip como trabajo y luego reproduciéndolo"></p>

### 17 temas
Y un acento tuyo. Cada uno repinta toda la app con solo apuntarlo.

<p align="center"><img src="assets/gifs/themes.gif" width="880" alt="Settings, Appearance: al apuntar un tema se repinta toda la app en vivo"></p>

### Una terminal en vivo
Abre la terminal y mira a Dulus correr sus comandos en un shell de verdad, línea a línea.

<p align="center"><img src="assets/gifs/terminal.gif" width="880" alt="El panel de terminal al lado del chat, con los comandos que corre Dulus mientras corren"></p>

### Todos los comandos, a una tecla
Escribe / y salen todos los comandos: unas letras encuentran uno, Tab elige y Enter lo corre.

<p align="center"><img src="assets/gifs/palette.gif" width="880" alt="Escribiendo /perm en el compositor, eligiendo accept-all con Tab y corriéndolo"></p>

### La API, a un clic
Las claves de API llevan los modelos de Dulus a tu código: un endpoint compatible con OpenAI, pagado con tu Fuel.

<p align="center"><img src="assets/gifs/apikeys.gif" width="880" alt="La vista API Keys creando una clave y enseñando sus ejemplos en Python, curl y Node"></p>

### Fuel, primero con tarjeta
Fuel paga los modelos alojados por Dulus, y tu plan lo llena cada mes. Cada movimiento queda en el historial.

<p align="center"><img src="assets/gifs/fuel.gif" width="880" alt="La vista Fuel con el plan que la llena, el saldo y el historial"></p>

## Free corre con tus claves. Operator, con las nuestras.

La app es gratis con tus propias claves de API o un modelo local. **Operator** pone la IA: $147 de Fuel cada mes por $49, todos los modelos alojados por Dulus sin claves que administrar, una cloud PC tuya, Dulus OS y la API.

| | **Free** | **Operator** · $49 al mes | **Company** · $99 al mes |
|---|:---:|:---:|:---:|
| La app de escritorio, cada herramienta, la Mesa Redonda y la memoria | ✓ | ✓ | ✓ |
| Tus propias claves y modelos locales, $0 de Dulus | ✓ | ✓ | ✓ |
| **Fuel cada mes**, el triple de lo que pagas | — | **$147** | **$297** |
| Todos los modelos alojados por Dulus, sin claves que administrar | con Fuel | ✓ | ✓ |
| Una cloud PC tuya, sincronizada por la app de escritorio | — | ✓ | ✓ |
| Dulus OS, el escritorio en tu navegador | — | ✓ | ✓ |
| La API compatible con OpenAI, con el mismo Fuel | con Fuel | ✓ | ✓ |
| | **[Descargar](https://dulus.ai/es/download/)** | **[Obtener Operator →](https://dulus.online/es/account/?plan=operator#plans)** | **[Obtener Company →](https://dulus.online/es/account/?plan=company#plans)** |

Se paga con tarjeta en Dodo Payments: el pago se abre justo después de iniciar sesión, con el correo con el que entras. Los tokens que ya están en caché no cuestan nada, y una llamada que el modelo nunca corrió se reembolsa. También puedes recargar Fuel con SOL o $DULUS en Solana. $DULUS es un token de utilidad y comunidad que se usa para pagar Fuel en Dulus. Nada aquí es asesoría financiera.

## Un agente. Hecho de muchos.

### La Mesa Redonda
Sienta hasta **26 agentes de IA** — con cualquier mezcla de modelos — en una misma mesa con un tablero de tareas compartido. Se reparten el trabajo, se llaman por su nombre y te traen las decisiones que solo tú puedes tomar, en tarjetas con opciones y una recomendación. Abre la vista en vivo para ver la mesa trabajando, dibujada con eventos reales, nada inventado, y tómale una foto o grábala.

### Manos en tu computadora
Dulus ve la pantalla, hace clic y escribe en cualquier app, en cualquier idioma — con tildes, ñ y emoji. Un pequeño panel en vivo lo acompaña encima de las apps en pantalla completa, para que lo veas, le apruebes cosas o lo pares con un clic.

### Astral Voice
Háblale. Empieza a contestarte en voz alta mientras todavía escribe, te deja interrumpirlo y guarda toda la conversación en una transcripción al lado del orbe.

### Tu teléfono, la misma conversación
Vincula Telegram con un código QR y sigue desde donde estés: texto, notas de voz, fotos y archivos, el progreso en vivo con un botón para parar y aprobaciones con botones.

### Una memoria que no te miente
Los recuerdos se quedan con el perfil de donde salieron. Los datos viejos se marcan en vez de darse por ciertos, los nuevos reemplazan a los anteriores y los viejos se archivan, nunca se borran a escondidas. Las conversaciones largas se pueden buscar aunque ya se hayan compactado.

### Cualquier modelo
**26 integraciones de proveedores** — las APIs grandes, modelos locales y los modelos alojados por Dulus — con un solo control de razonamiento para todos, ventanas de contexto de hasta un millón de tokens donde el proveedor las ofrece y peticiones pensadas para quedarse en caché, así las sesiones largas cuestan menos.

### Crea cosas
Imágenes y video con tus propias claves: FLUX.2, GPT Image, Gemini e Imagen, Meta Muse, Veo, Sora 2 y más. Arrastra un resultado de vuelta como referencia y sigue. Los documentos y mini apps que construye el agente quedan en una biblioteca de **Artifacts** con versiones.

### Crece contigo
Un mercado de **~1,900 servidores MCP** que se instalan desde la misma app, con sus runtimes incluidos. **~69,000 skills.** **1,946 plugins** que se recargan en vivo. Y **AutoAdapter**: dale un repo de GitHub y te devuelve herramientas que se verifican antes de encenderse.

### Y todo lo de alrededor
Un navegador de verdad dentro de la app, un panel de terminal en vivo, un globito para hablarle a Dulus a mitad de tarea sin pararlo, un Stop que de verdad para, checkpoints con deshacer y bifurcar, reportes en HTML, un tablero de tareas, Dulus OS, una mascota de escritorio, 17 temas y respuestas en 22 idiomas.

## Medido, no prometido.

La app de escritorio la construye un solo desarrollador, [Kevin Rojo](https://x.com/KevRojo), con herramientas de IA para programar. Cada cambio entra como un pull request que Kevin revisa y mergea: los 424. Cada sesión de trabajo termina con una entrada firmada en una bitácora compartida: qué se hizo, qué falta, qué se rompió y qué **no** se verificó.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/tests-growth-dark.svg">
    <img src="assets/tests-growth-light.svg" width="880" alt="Las funciones de prueba de la suite crecieron semana a semana: de 882 el 21 de junio de 2026 a 6,905 el 16 de noviembre de 2026; hoy se recogen 9,242 casos de prueba.">
  </picture>
</p>

- **9,242 pruebas automatizadas.** La última corrida completa (16 de noviembre de 2026) pasó 9,178; los 26 fallos ya estaban antes.
- **Cada arreglo llega con una prueba que falla sin él**, y rompemos cada arreglo a propósito para comprobar que una prueba lo atrapa.
- **1,778 commits en 148 días.**
- **La parte más grande del código es la suite de pruebas**: unas 134,000 líneas, frente a unas 275,000 que van dentro de la app.
- **219 entradas** en la bitácora compartida desde el 15 de agosto.
- **Un benchmark que reporta sus propias derrotas.** Se corrió de nuevo el 16 de noviembre, se corrigió donde nos favorecía y se publicó con lo que tenía mal: **[el benchmark](BENCHMARKS.md)** (en inglés).
- **Una auditoría.** Claude Opus 5.5 volvió a correr la suite y el benchmark y recontó cada número de estas páginas: **[la auditoría](AUDIT.md)** (en inglés).

## Dos ediciones, una sola ave

| | **Dulus** — código abierto | **App de escritorio de Dulus** |
|---|---|---|
| **Qué es** | El agente de terminal donde empezó todo | El producto completo: app de escritorio, terminal y teléfono |
| **Dónde** | [github.com/KevRojo/Dulus](https://github.com/KevRojo/Dulus) · `pip install dulus` | [dulus.ai/download](https://dulus.ai/es/download/) |
| **Código** | Abierto — este repo | Privado |
| **Precio** | Gratis | Gratis con tus claves. Operator: $147 de Fuel por $49 al mes, con los modelos alojados, una cloud PC y Dulus OS |

Todo lo que ves en esta página vive en la app de escritorio.

## Descárgala

**[Descarga Dulus](https://dulus.ai/es/download/)** para Windows 10/11 (x64). Las versiones para macOS (Apple Silicon) y Linux aparecen en esa misma página a medida que se publican.

**¿Ya usas Dulus instalado con `pip`?** Escribe `/app`. Instala la última versión para tu sistema desde [dulus-updates](https://github.com/Dulus-Ai/dulus-updates/releases/latest), donde llegan las actualizaciones.

**Gratis con tus claves, o con la IA incluida.** Inicias sesión con una cuenta gratis de Dulus, y tus propias claves y modelos locales no te cuestan nada con Dulus. **[Operator](https://dulus.online/es/account/?plan=operator#plans)** pone $147 de [Fuel](https://dulus.ai/es/fuel/) en tu cuenta cada mes por $49, con tarjeta: todos los modelos alojados por Dulus sin claves que administrar, una cloud PC tuya y Dulus OS. [Compara los planes](https://dulus.ai/es/pricing/).

## Preguntas frecuentes

### La app es gratis. ¿Por qué pagar?
Porque Free corre con tus claves y un plan corre con las nuestras. En Free la IA la pones tú: tus propias claves de API o un modelo en tu máquina. **Operator** pone $147 de Fuel en tu saldo cada mes por $49, para todos los modelos alojados por Dulus sin configurar nada, y abre lo que solo un plan tiene: una cloud PC tuya y Dulus OS. [Obtener Operator](https://dulus.online/es/account/?plan=operator#plans).

### ¿La app de escritorio es de código abierto?
No. Dulus, el núcleo de código abierto, sí lo es, y lo seguirá siendo. El código de la app de escritorio no se publica.

### ¿Por qué mantenerlo privado?
Porque mucho de lo que ves aquí no existe en ningún otro lado, y preferimos enseñar el trabajo antes que regalar los planos.

### ¿De dónde salen los números?
Del propio repositorio, medidos el 16 de noviembre de 2026: el historial de git, el conteo de líneas y una corrida completa de las pruebas, revisados por [una auditoría](AUDIT.md). Los datos crudos están en [`assets/stats.json`](assets/stats.json).

### ¿Dulus es el agente más barato de correr?
Depende de si haces pausas. En nuestro benchmark Dulus es el único agente que nunca se quedó sin contexto, y el más barato en cuanto uno de cada once turnos vuelve después de una pausa de más de cinco minutos, porque guarda la caché de su prompt durante una hora. En sesiones sin ninguna pausa, cuatro de los seis agentes que modelamos cuestan menos. Los números, y lo que tuvimos mal la primera vez, están en [BENCHMARKS.md](BENCHMARKS.md).

### ¿$DULUS es una inversión?
No. $DULUS es un token de utilidad y comunidad que se usa para pagar Fuel en Dulus. Nada aquí es asesoría financiera.

### ¿Dónde reporto un bug?
[Abre un issue](../../issues/new/choose) aquí o escríbenos a hello@dulus.ai. Los reportes de seguridad van en privado a security@dulus.ai; mira [SECURITY.md](SECURITY.md).

## Hecho por uno. Respaldado por muchos.

Lo hace Kevin Rojo, un desarrollador independiente de Santo Domingo. Con el apoyo de **Datadog**, **Cloudflare**, **Sentry**, **Mixpanel**, **Amplitude**, **AWS Activate**, **Claude for Startups**, **DigitalOcean Hatch**, **Notion** y **Zendesk**.

## ¿Por qué un ave?

Dulus lleva el nombre de la cigua palmera, ave nacional de la República Dominicana. Vive en La Española y en ningún otro lugar del planeta, y es la única especie de su familia.

Las ciguas palmeras viven en bandadas. Juntas levantan un gran nido de ramitas, uno solo, en lo alto de las palmas reales, y adentro cada pareja tiene su propia cámara, con su propia entrada. Un techo, muchos cuartos. Dulus funciona igual: un solo agente, hecho de muchos — cada modelo, cada herramienta y cada asiento de la Mesa Redonda en su propio cuarto, bajo un mismo techo.

<p align="center"><sub>Lleva el nombre del ave, no del cohete. Hecho en Santo Domingo 🇩🇴 · Seguimos volando.</sub></p>
