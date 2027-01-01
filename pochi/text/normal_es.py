"""El Concierge en español (🎩 en /settings): tranquilo, cortés y discreto, de usted. Frases cortas y
completas, sin jerga, sin exclamaciones, con alguna observación seca de vez en cuando. El jefe es "el
patrón". Nada de adjetivos con género sobre la persona (por eso "le damos la bienvenida", con la persona sin género).
Mismos nombres y {huecos} que normal.py (un test lo revisa)."""
from __future__ import annotations

# --- el mensaje de estado ------------------------------------------------------------------------
QUEUED = (
    "🕒 Usted va #{pos} en la fila. Enseguida le atiendo.",
    "🕒 #{pos} en la fila. Gracias por su paciencia.",
    "🕒 Usted va #{pos} en la fila. No tardará.",
)
QUEUED_IG_AT = ("🕒 #{pos} en la fila. Instagram pidió una pausa; su link está a salvo conmigo y debería "
                "llegar alrededor de las {time}.")
QUEUED_EXACT = "✂️ #{pos} en la fila. Los cortes exactos toman un poco más. Gracias por su paciencia."
DOWNLOADING = (
    "⬇️ Un momento. Lo estoy trayendo.",
    "⬇️ Lo traigo para usted ahora mismo.",
    "⬇️ De inmediato. Lo estoy recogiendo.",
)
PROCESSING = (
    "⚙️ Preparándolo para que se reproduzca en cualquier lugar.",
    "⚙️ Unos últimos detalles, y es suyo.",
    "⚙️ Asegurándome de que se vea bien en cualquier teléfono.",
)
COMPRESSING = (
    "📦 Una pieza generosa. La estoy ajustando a 50 MB; puede tomar unos minutos.",
    "📦 Es algo grande. Lo ajusto a 50 MB; unos minutos, si es tan amable.",
    "📦 Ajustándolo a 50 MB. El trabajo fino toma unos minutos.",
)
SENDING = (
    "📤 Su video, en camino.",
    "📤 Aquí lo tiene, según lo pedido.",
    "📤 Se lo estoy entregando ahora.",
)
WORKING = (
    "⏳ Atendiendo su solicitud ahora mismo.",
    "⏳ Está en buenas manos.",
    "⏳ Me encargo personalmente.",
)
FAILED_PREFIX = "❌ "
FAILED_LINK = "🔗 Su link, por si desea intentarlo de nuevo"
SOURCE_LINK = "🔗 Fuente"

# --- por qué falló -------------------------------------------------------------------------------
UNSUPPORTED = (
    "Me temo que esa página no está entre las que puedo atender.",
    "Lamentablemente, esa página queda fuera de lo que ofrezco.",
    "Me temo que no atiendo esa página.",
)
NOT_FOUND = (
    "Me temo que no hay nada en esa dirección. Fue borrado, o es privado.",
    "Esa publicación ya no está disponible. Borrada, o privada.",
    "Toqué a esa puerta y no había nadie. Fue borrada, o es privada.",
)
TIMED_OUT = (
    "Esto tomó más de {mins} minutos, así que lo dejé a un lado. Por favor intente más tarde.",
    "Después de {mins} minutos todavía no estaba listo. Por favor intente más tarde.",
    "{mins} minutos, y la página aún no cooperaba. Por favor intente más tarde.",
)
DOWNLOAD_FAILED = (
    "La descarga no salió como esperaba. Por favor intente de nuevo.",
    "Me temo que no llegó. Otro intento debería bastar.",
    "Mis disculpas, la descarga falló. Por favor intente de nuevo.",
)
TOO_BIG = "Lamentablemente, este archivo supera el límite de {limit} MB."
REAL_SIZE = "(Este pesó {size}.)"
TOO_BIG_TO_DOWNLOAD = "Este video pasa de {size}. Demasiado grande para traerlo, me temo."
TOO_LONG_EVEN_COMPRESSED = "Lamentablemente, este no cabe en 50 MB, ni ajustado. Simplemente es demasiado largo."
UNKNOWN_LENGTH = "Pasa de {limit} MB y no indica cuánto dura, así que no puedo ajustarlo. Mis disculpas."
COOLING_DOWN = (
    "{site} pidió una breve pausa. Por favor intente de nuevo en unos {wait}.",
    "{site} necesita un momento. Intente de nuevo en unos {wait}.",
    "{site} está descansando por ahora. Le sugiero intentar de nuevo en unos {wait}.",
)
SITE_PAUSED = "{site} no está disponible por el momento. El patrón ya fue informado."
PRIVATE_NETWORK = "⚠️ Las direcciones privadas y locales no están permitidas, me temo."
BUG = "Algo salió mal de mi lado (referencia {job_id}). Mis disculpas."
TELEGRAM_REFUSED = "Telegram rechazó este archivo. Lamentablemente, poco puedo hacer al respecto."
RESUMED = "🔄 Disculpe la interrupción. Retomo su solicitud."
INTERRUPTED = "Esta solicitud se interrumpió dos veces. Le ruego enviar el link una vez más."

# --- /trim y /convert ----------------------------------------------------------------------------
TRIM_USAGE = "Use /trim inicio-fin, por ejemplo /trim 0:10-0:45"
TRIM_ORDER = "El final debe ir después del inicio."
TRIM_PAST_END = "El video solo dura {length}."
NO_VIDEO_TO_EDIT = "Responda a un video (o envíe uno) con /trim o /convert, y me encargo."
RECORDING = (
    "🔴 Grabando la transmisión en vivo para usted…",
    "🔴 Grabando la transmisión…",
    "🔴 La transmisión se está grabando para usted…",
)
TRY_LIVE = "Ese es un canal en vivo. Envíe /live con el link y lo grabo."
NOT_LIVE = "Ese canal no está en vivo en este momento."
LIVE_USAGE = "Envíe /live con el link de la transmisión. Añada un tiempo como 1:00 para un clip más corto (máx {max})."
NO_AUDIO = "Ese video no tiene sonido, me temo."
AUDIO_TOO_LONG = "Demasiado largo, me temo: ni en calidad modesta cabe el audio en 50 MB."
SUBS_USAGE = ("💬 Envíe el archivo de subtítulos (.srt) como respuesta al video, con /subs como texto. "
              "Si están desfasados, /subs +2 los atrasa y /subs -1 los adelanta. Tarda más o menos lo que dura el video.")
AUDIO_USAGE = "Envíe /audio con un link, o ponga /audio en un video."
NOT_A_VIDEO = "Ese archivo no contiene video, me temo."
EDIT_TOO_BIG = "Ese video es demasiado grande. /trim y /convert funcionan con videos de hasta {limit} MB."

# --- conversación --------------------------------------------------------------------------------
PRIVATE_BOT = "🔒 Mis disculpas. Este servicio es solo para miembros."
UNKNOWN_COMMAND = "No conozco {cmd}. En /help está todo lo que ofrezco."
DONT_KNOW = (
    "Me temo que eso escapa a mi conocimiento. Yo me ocupo de las descargas. En /help está todo lo que ofrezco.",
    "Eso queda fuera de mis funciones, me temo. En /help está todo lo que ofrezco.",
)
THANKED = ("Con mucho gusto.", "Es un placer.", "Siempre a sus órdenes.")
NO_LINK = (
    "🔗 Cuando guste, envíeme un link (o un video con /trim o /convert). En /help está todo.",
    "🔗 Un link es todo lo que necesito (o un video con /trim o /convert). En /help está todo.",
    "🔗 Envíeme un link y yo me encargo del resto (o un video con /trim o /convert). En /help está todo.",
)
WELCOME = ("👋 Le damos la bienvenida. Soy Pochi, a sus órdenes.\n\n"
           "Envíeme un link de un video o publicación y se lo devuelvo aquí.\n"
           "En /help está todo lo que ofrezco.")
START = ("👋 Qué gusto saludarle. Soy Pochi.\n"
         "Envíeme un link y le traigo el video enseguida.\n"
         "En /help está todo lo que ofrezco.")
HELP_PAGES = {
    "home": "👋 Envíeme un link y le traigo el video enseguida.\nElija un tema.\n\n"
            "🧹 Los comandos y mis respuestas desaparecen después de un minuto. Sus descargas se quedan.",
    "links": "🔗 Links\n"
             "Envíe un link: TikTok, Instagram, X, Reddit, YouTube, Facebook, Twitch y muchos más.\n"
             "/audio + link — solo el sonido, en MP3\n"
             "/live + link — graba una transmisión (3:30, o 45 min con 🚀 archivos grandes)\n"
             "   Más corto: /live link 1:00\n"
             "   Para terminar antes: toque ⏹ Parar y enviar (o /livestop)",
    "edit": "✂️ Editar un video (hasta 20 MB)\n"
            "Escriba el comando en el texto del video, responda al video con él, o reenvíe el video "
            "con el comando como comentario.\n"
            "/trim 0:10-0:45 — cortar una parte (rápido)\n"
            "/trim exact 0:10-0:45 — corte exacto (más lento)\n"
            "/convert — convertirlo en un MP4 normal\n"
            "/audio — solo su sonido",
    "subs": "💬 Subtítulos\n"
            "/subs — responda a un video con el archivo .srt, y /subs como texto\n"
            "💬 Buscar subtítulos — un botón debajo de las películas de torrent que los busca por usted\n"
            "Idioma, y 📎 archivo o 🔥 incrustados: /settings → una por una → 💬 Subtítulos",
    "torrents": "🏴‍☠️ Torrents\n"
                "Envíe un link magnet. Lo traigo por Seedr, nunca desde la conexión de su casa.\n"
                "¿Más de un archivo? Usted elige cuáles primero.\n"
                "El patrón decide quién puede usar los torrents.",
    "you": "🎀 Lo suyo\n"
           "/settings — sus opciones\n"
           "/info — sus estadísticas\n"
           "/status — qué tan larga está la fila",
    "boss": "👑 Patrón\nElija un tema.",
    "people": "👥 Personas\n"
              "/users — quién puede usar el bot\n"
              "/adduser · /removeuser — dar o quitar acceso\n"
              "/info nombre — las estadísticas de alguien (envíe su antiguo stats.json para sumar lo de v1)\n"
              "/channel — dónde publica el botón 📢 Compartir\n"
              "/zafarrancho — una mesa nueva de Zafarrancho, con su enlace\n"
              "/zafarrancho update — la versión más nueva del juego\n"
              "/zafarrancho partidas — sus partidas guardadas, en un archivo",
    "upkeep": "🔧 Mantenimiento\n"
              "/update — la versión más nueva (las descargas en curso terminan primero)\n"
              "/cookies — las sesiones de las páginas\n"
              "/seedr · /opensubs — conectar torrents 🏴‍☠️ y subtítulos 💬\n"
              "/backup — una copia de los datos (envíela de vuelta para restaurar)\n"
              "/perf — cómo va cada página (/perf reddit: una de cerca) · /report — la semana · /wrapped — su tarjeta 🎁\n"
              "/phrases — elija qué frases se usan, mensaje por mensaje\n"
              "/aimodel · /aitest · /aijudge — la 🧠 IA: modelos, una prueba lado a lado y su juez",
    "looks": "🎨 Apariencia\n"
             "/label — dar a una página su propio texto\n"
             "/pfp — mi foto de perfil a partir de un video o foto",
}

# --- barra de progreso ---------------------------------------------------------------------------
MILESTONE = (
    "🎉 Esa fue su descarga número {n} con Pochi. Un placer, como siempre.",
    "🎉 Su descarga número {n} con Pochi. Gracias por su preferencia.",
    "🎉 {n} descargas con Pochi. Ha sido un honor atenderle.",
)
PROGRESS_ON, PROGRESS_OFF = "▰", "▱"
TIME_LEFT = "faltan {left}"

# --- compartir al canal --------------------------------------------------------------------------
SHARE_BUTTON = '📢 Compartir'   # short, so it fits beside 🕵️‍♀️ Blur on one line
SHARE_PROMPT = "📢 ¿Lo comparto en {channel}?"
SHARED = "📢 Compartido en {channel}. Excelente elección."
SHARED_BUTTON = '✅ Compartido'
ALBUM_NOTE = '📢 ¿Lo comparto en {channel}, o lo difumino?'   # 🔘 under an album: Share and Blur in one note
SHARE_ALREADY = "Ya está compartido."
SHARE_EXPIRED = "Me temo que este ya es muy antiguo para compartirlo."
SHARE_NOT_ALLOWED = "🔒 Solo el patrón puede compartir en el canal."
SHARE_FAILED = "No pude publicar en el canal. El patrón debería revisar los permisos de administrador del bot."
SHARE_NO_CHANNEL = "📢 No hay ningún canal conectado por el momento."

SHORT_SITE: dict[str, str] = {}

# --- ⏹ parar y enviar / /livestop ----------------------------------------------------------------
STOPPING = "⏹ Muy bien. Envío lo que se grabó hasta ahora."
NO_RECORDING = "No está grabando nada en este momento."
STOPPED_EMPTY = "Se detuvo antes de grabar algo. Mis disculpas."

# 🚀 archivos grandes
TOO_BIG_EVEN_BIG = "Este video pasa de 2 GB, demasiado grande para enviarlo. Con /trim puedo enviar solo una parte."
WHATSAPP_BUTTON = "📱 WhatsApp?"
WHATSAPP_INFO = ("Demasiado grande para reproducirse dentro de un chat de WhatsApp.\n"
                 "En WhatsApp, toque Adjuntar → Documento y elija el video. "
                 "Sus amigos lo descargan y luego se reproduce.")

UPDATING = "🔄 Hay una breve actualización en curso. Su link está a salvo; vuelvo con él en un momento."

# 📲 modo inline
INLINE_HINT = "Pegue un link después de mi nombre."
INLINE_PRIVATE = "🔒 Pochi es privada: solo para miembros."
INLINE_VIDEO_TITLE = "🎬 Enviar este video"
INLINE_VIDEO_DESC = "Toque para publicarlo aquí. Lo traigo ahora."
INLINE_CACHED_DESC = "Ya lo tengo: se publica al instante."
INLINE_AUDIO_TITLE = "🎧 Solo el sonido"
INLINE_AUDIO_DESC = "En MP3"
INLINE_EXPIRED = "⌛ Esa solicitud expiró. Le ruego intentarlo de nuevo."

# 🕵️‍♀️ blur por video
BLURRED = "Difuminado."
UNBLURRED = "Sin difuminar."
BLUR_TOO_LATE = "Me temo que ese ya no se puede difuminar."
BLUR_ALBUM = "🕵️‍♀️ ¿Desea difuminar este álbum?"

# --- /status -------------------------------------------------------------------------------------
STATUS_TITLE = "📋 Estado"
STATUS_QUEUE = "Fila: {queued} en espera, {running} en curso"
STATUS_MINE = "Sus solicitudes:"
STATUS_MINE_NONE = "Sus solicitudes: ninguna"
STATUS_QUEUED = "en espera"
STATUS_RUNNING = "en curso"
STATUS_IG_OK = "Instagram: disponible · {used}/{budget} hoy"
STATUS_IG_COOKIES = "Instagram: en pausa, en espera de cookies nuevas"
STATUS_IG_COOLING = "Instagram: en descanso\n  hasta las {time} · {used}/{budget} hoy"
STATUS_IG_BUDGET = "Instagram: límite diario alcanzado\n  vuelve a las {time} · {used}/{budget} hoy"
STATUS_UPTIME = "En línea: {h}h {m}m"
STATUS_TOOLS = "Versiones:"

# --- /info (/stats) ------------------------------------------------------------------------------
INFO_TITLE = "📊 <b>Sus estadísticas</b>"
INFO_TITLE_WHO = "📊 <b>Estadísticas de {who}</b>"
INFO_ROLE = "👤 <b>Cuenta:</b> {role}"
INFO_ROLE_WHO = "👤 <b>Cuenta:</b> {role}"
INFO_BOSS = "El patrón"
INFO_FRIEND = "Miembro"
INFO_FIRST = "🕓 <b>Primera visita:</b> {when}"
INFO_LAST = "🕒 <b>Última visita:</b> {when}"
INFO_DOWNLOADS = "📦 <b>Descargas:</b> {n}"
INFO_VIDEOS = "🎞️ <b>Videos:</b> {n}"
INFO_IMAGES = "🖼️ <b>Imágenes:</b> {n}"
INFO_BYTES = "💾 <b>Tamaño total:</b> {size}"
INFO_TOP = "🌟 <b>Más usadas:</b>"
INFO_NONE = "Ninguna todavía."
INFO_NEVER = "Todavía no"

# --- preguntas frecuentes ------------------------------------------------------------------------
FAQ_TIKTOK_MUSIC = "🎵 Los carruseles de fotos de TikTok llegan sin su canción. Elija 🔗 Coleccionista en /settings, o actívela en 🛠️ una por una, y llegará con ella."
FAQ_TORRENTS = "🏴\u200d☠️ Envíe un link magnet y lo traigo por Seedr, de modo que la conexión de su casa queda fuera. Cuando esté listo, usted elige qué archivos enviar. Disponible si el patrón activó los torrents para todos."
FAQ_SUBTITLES = "💬 Las películas de torrent traen un botón de Buscar subtítulos (elija su idioma en /settings). Con su propio .srt, envíelo como respuesta al video con /subs como texto y los incrusto en el video. ¿Algo desfasados? /subs +2 o /subs -1."
FAQ_WHATSAPP = "📱 WhatsApp no reproduce videos grandes en el chat. En WhatsApp, toque 📎 Adjuntar → Documento y elija el video. Sus amigos lo descargan y luego se reproduce."
FAQ_INSTAGRAM = "📸 A Instagram no le gustan las prisas, así que el patrón fija un límite diario y yo espacio los links. /status muestra cuántos quedan hoy."
FAQ_DELETE_LINK = "🧹 Por supuesto. En /settings, 🧼 Limpio borra su link cuando llega el video (así viene), y 🔗 Coleccionista lo guarda en el texto del video. Si una descarga falla, su link queda dentro de mi nota para que pueda intentarlo de nuevo."
FAQ_PRIVACY = "🔒 Nunca guardo sus links, solo el nombre de la página, para las estadísticas. Los archivos se borran de la Pi una vez entregados."
FAQ_BLUR = "🌫️ Elija 🕵️ Privado en /settings y todo llegará con blur. Una por una, el blur puede ser nunca, siempre, o un botón de Blur debajo de cada descarga durante un minuto."
FAQ_MILESTONES = "🎉 Las celebraciones son una breve nota en las descargas 10, 50, 100, 250, 500, 1,000 y más. Se pueden desactivar en /settings, una por una."
FAQ_CONCIERGE = "🎩 El Concierge es la voz tranquila y formal que está leyendo ahora. Solo cambia el tono. Puede cambiarla en /settings, una por una."
FAQ_INLINE = "✨ En cualquier chat, escriba @ seguido de mi nombre, un espacio y un link. Elija un resultado y lo publico ahí mismo."
FAQ_SHARE = "📢 Si el patrón conectó un canal, aparece un botón de Compartir debajo de sus descargas durante 30 segundos. Tóquelo y publico el mismo archivo ahí."
FAQ_LIVE = "🔴 /live con el link de una transmisión graba hasta 3:30 (45 minutos con 🚀 archivos grandes). Para menos, añada un tiempo: /live link 1:00. Para terminar antes, toque ⏹ Parar y enviar (o envíe /livestop)."
FAQ_TRIM = "✂️ Ponga /trim 0:10-0:45 en el texto del video, o responda al video con eso. Para un corte exacto, use /trim exact 0:10-0:45. Videos de hasta {edit}."
FAQ_CONVERT = "🔄 Envíe el video con /convert como texto, o respóndale /convert, y le devuelvo un MP4 estándar. Videos de hasta {edit}."
FAQ_AUDIO = "🎧 /audio con un link le devuelve solo el sonido, en MP3. También puede responder /audio a un video que ya tenga."
FAQ_BIG = "📏 Puedo enviar videos de hasta {send}. Cuando uno es más grande, elijo una calidad menor o lo ajusto, lo que puede tomar unos minutos."
FAQ_PHOTOS = "🖼️ Por supuesto. Envíe el link de una publicación y le devuelvo todas sus fotos y videos, álbumes incluidos."
FAQ_STATS = "📊 /info muestra sus estadísticas, incluyendo cuánto ha descargado."
FAQ_VANISH = "🧹 Los comandos y mis respuestas desaparecen después de un minuto para mantener el chat ordenado. Sus descargas se quedan."
FAQ_QUEUE = "⏳ /status muestra la fila. Los videos grandes tardan más en ajustarse, y los links de Instagram esperan su turno para cuidar la cuenta."
FAQ_FAILED = "💔 Algunas publicaciones son privadas, fueron borradas o necesitan una sesión que no tengo. Por favor intente más tarde, y si sigue fallando, avísele al patrón."
FAQ_SITES = "🔗 TikTok, Instagram (publicaciones, reels, historias), X, Reddit, YouTube, Facebook, clips de Twitch, 4chan y muchas más. Envíe el link y me encargo."
FAQ_SETTINGS = "⚙️ Envíe /settings y elija una opción: Limpio, Coleccionista o Privado. También puede elegir cada cosa una por una."
FAQ_ABOUT = "💖 Soy Pochi. Envíeme un link y le traigo el video o las fotos aquí mismo. También corto, convierto, saco el audio y grabo transmisiones en vivo. En /help está todo."

# --- botones y respuestas cortas ------------------------------------------------------------------
BLUR_BUTTON = "🕵️‍♀️ Blur"
AUDIO_BUTTON = "🎧 Solo el audio"
AUDIO_ALREADY = "🎧 Ya me estoy ocupando."
AUDIO_GETTING = "🎧 Extrayendo el audio…"
NOT_YOURS = "Ese video no es suyo."
STOP_BUTTON = "⏹ Parar y enviar"
SUBS_BUTTON = "💬 Buscar subtítulos"
SUBS_PICK = "💬 Buscar subtítulos para:"
SUBS_OLD_BUTTON = "Ese botón ya es muy antiguo, disculpe."
SUBS_ALREADY = "💬 Ya me estoy ocupando."
SUBS_NOT_CONNECTED = "OpenSubtitles todavía no está conectado. Patrón: envíe /opensubs para conectarlo."
SUBS_LOOKING = "💬 Buscando subtítulos en {lang}…"
SUBS_NONE = "💬 No encontré subtítulos en {lang} para este. Si tiene el archivo, envíelo con /subs."
SUBS_NONE_SHORT = "No encontré subtítulos en {lang}"
SUBS_FAILED_SHORT = "No pude conseguir subtítulos"
SUBS_FOUND = "💬 Encontré subtítulos en {lang}{exact}{left}, preparándolos…"
SUBS_FOUND_SHORT = "Encontré subtítulos en {lang}"
SUBS_EXACT = " (hechos para este mismo video)"
SUBS_LEFT = " · quedan {n} hoy"
SUBS_LANGS = {"en": "inglés", "es": "español", "pt": "portugués"}

# --- los botones de /help ------------------------------------------------------------------------
HELP_TOPICS = [[("🔗 Links", "links"), ("✂️ Editar videos", "edit")], [("💬 Subtítulos", "subs"), ("🏴‍☠️ Torrents", "torrents")],
               [("🎀 Lo suyo", "you")]]
BACK = "‹ Atrás"

# --- 🏴‍☠️ torrents (the picker and its updates; plain words) ------------------------------------
TORRENT = {
    'not_connected': '🏴\u200d☠️ Seedr todavía no está conectado. Envíe /seedr para ver cómo (una sola vez, con un token de la página de Seedr).',
    'picker_pre': '¿Qué le traigo? Está eligiendo antes de descargar, así que solo los archivos marcados usan espacio de Seedr.\nToque los archivos para marcarlos.',
    'picker_ready': 'Listo en Seedr ✅ ¿Qué le envío?\nToque los archivos para marcarlos.',
    'picker_zips': '📦 Los zips (y rar/7z) se descomprimen: le envío los videos de adentro.',
    'picker_auto_subs': '💬 Marqué subtítulos en {lang} para {n} video(s).',
    'picker_subs': '💬 Los subtítulos marcados van con su video: incrustados, o como archivo (/settings → una por una → 💬 Subtítulos).',
    'picker_showing': '(mostrando {shown} de {total} archivos)',
    'just_videos': '🎬 Solo los videos',
    'get_selected': '📥 Traer los marcados ({n} · {size})',
    'send_selected': '📥 Enviar los marcados ({n})',
    'cancel': '🗑 Cancelar',
    'sending_files': 'Enviando {n} archivo(s)… ⏳',
    'too_big_all': 'Todo lo que trae es demasiado grande para Telegram, así que lo borré de Seedr.',
    'too_big_whole': 'Este torrent pesa {whole} en total, y a su Seedr le quedan {free} libres.\nSeedr siempre toma el torrent completo, aunque elija menos archivos, así que no cabe.\n💡 Busque uno más pequeño (un solo episodio en vez de la temporada), o más espacio en Seedr.',
    'got_it_seedr': 'Entendido. Lo envío a Seedr…',
    'got_it_cached': 'Entendido. Estos ya los tengo, se los envío ahora…',
    'have_it': 'Este ya lo tengo, se lo envío ahora…',
    'cancelled': 'Cancelado.',
    'cancelled_deleted': 'Cancelado, y borrado de Seedr.',
    'too_many': '🏴\u200d☠️ Ya tiene {n} torrents en la fila. Envíe este cuando termine alguno.',
    'looking_inside': 'Revisando qué trae el torrent…',
    'to_seedr': 'Enviándolo a Seedr…',
    'line_pos': '#{pos} en la fila de torrents (le iré avisando aquí)',
    'waiting_space': 'Esperando espacio en Seedr (todavía hay otro torrent ahí). Lo envío en cuanto haya lugar.',
    'at_seedr_start': 'En Seedr: empezando… (le iré avisando aquí)',
    'at_seedr_pct': 'En Seedr: {pct}%',
    'nothing_ticked': 'No marcó nada, así que lo dejé ir.',
    'nothing_ticked_deleted': 'No marcó nada, así que lo borré de Seedr.',
    'seedr_failed': 'Seedr no lo pudo descargar ({why}).',
    'stuck': 'Se quedó en {pct}% por 3 horas (poca gente compartiéndolo), así que lo quité de Seedr.',
    'dropped': 'Seedr lo soltó (lo quitaron ahí, o el link estaba mal).',
    'tick_first': 'Marque al menos un archivo primero.',
    'getting_them': 'Voy por ellos.',
    'sending_videos': 'Enviando los videos',
    'sending_short': 'Enviando.',
    'cancelled_short': 'Cancelado',
    'old_button': 'Ese botón ya es antiguo.',
}
TIME_ABOUT_MIN = "unos {m} min"
TIME_ABOUT_H = "como {h} h"
TIME_ABOUT_HM = "como {h} h {m} min"
LOOKING = "🔎 Buscando…"
OLD_BUTTON = "Ese botón ya es muy antiguo, disculpe."

# 🟧 la fila de Reddit (nunca mencionar una pausa ni un bloqueo)
QUEUED_LATER = (
    "🕒 #{pos} en la fila. Su link de Reddit está a salvo conmigo y debería llegar alrededor de las {time}.",
    "🕒 Su link de Reddit va #{pos} en la fila. Llegará alrededor de las {time}.",
)
ALREADY_IN_LINE = (
    "Ese link ya está en la fila. Va en camino.",
    "Ese ya lo tengo. No hace falta enviarlo otra vez.",
)
REDDIT_LINE_FULL = (
    "Ya tiene 3 links de Reddit esperando. Por favor envíe este cuando lleguen.",
    "Tres de sus links de Reddit ya están en la fila. Le ruego esperar esos primero.",
)

# 🎁 Pochi Wrapped (25 de diciembre)
WRAPPED_TITLE = "Su {year} con Pochi"
WRAPPED_DOWNLOADS = "descargas entregadas"
WRAPPED_VIDEOS = "videos"
WRAPPED_PHOTOS = "fotos"
WRAPPED_SITES = "sus sitios favoritos"
WRAPPED_DAYS = "días a su servicio"
WRAPPED_STREAK = "días seguidos, su mejor racha"
WRAPPED_FOOTER = "con mis saludos, Pochi"
WRAPPED_CAPTION = (
    "🎄 Feliz Navidad. Con mis saludos, su año con Pochi.",
    "🎁 Su año en resumen. Ha sido un placer servirle.",
)
WRAPPED_OPT_OUT = "🙈 No me envíe esto"
WRAPPED_OPTED_OUT = "Entendido. No se lo enviaré el próximo año."

ZAF_TABLE = ("🃏 Su mesa está lista.\n\nCódigo: {code}\n{link}\n\n"
             "Ábrala usted primero para que la mesa sea suya, y luego comparta el enlace.")
ZAF_UPDATING = "🃏 Actualizando Zafarrancho. Un momento, por favor."
ZAF_UPDATED = "🃏 Zafarrancho está actualizado y funcionando.\n\n{changes}"
ZAF_SAME = "🃏 Zafarrancho ya tiene la última versión."
ZAF_LOSES = ("🃏 Esta versión cambia las cartas o las reglas.\n\n"
             "Partidas que se perderían: {n}\n¿Desea actualizar de todos modos?")
ZAF_YES = "✅ Sí, actualizar"
ZAF_NO = "✋ Más tarde"
ZAF_KEPT = "🃏 Muy bien. No se cambió nada."
ZAF_BY_HAND = "🃏 Esta actualización se hace en la Pi. {why}\n\nEjecute:\n{command}"
ZAF_FIRST_BY_HAND = ("🃏 El juego todavía no puede actualizarse desde aquí. Solo por esta vez, en la Pi:\n\n"
                     "{command}\n\nDespués podrá actualizarse desde aquí.")
ZAF_FAILED = "⚠️ No fue posible actualizar Zafarrancho. {why}"
ZAF_UNSURE = ("⚠️ No es seguro que Zafarrancho se haya actualizado. Abra el juego para revisar. "
              "Si no abre, en la Pi:\n\n{command}")
ZAF_BUSY = "🃏 La actualización ya está en curso."


IG_RESTING = (
    'Esta publicación requiere iniciar sesión en Instagram, y la cuenta está en pausa por ahora. Inténtelo de nuevo mañana, por favor.',
    'Instagram solo muestra esta publicación con la sesión iniciada, y la cuenta está descansando. Inténtelo más tarde, por favor.',
)

STATUS_IG_PAUSED = "⏸️ Cuenta de Instagram en pausa\n  (lo público sí funciona)"
ZAF_NOT_INSTALLED = "🃏 Zafarrancho no está instalado en esta Pi. Instálelo primero con su instalar.sh, por favor."
ZAF_NOT_RUNNING = "🃏 El juego no está funcionando. En la Pi:\n\n{command}"
ZAF_OLD_GAME = "🃏 El juego todavía no puede crear mesas. Actualícelo primero: /zafarrancho update"
ZAF_BAD_KEY = "🃏 El juego no aceptó la clave para crear mesas. Revise datos/clave.txt en la Pi, por favor."
ZAF_SAID_NO = "🃏 El juego no lo permitió {why}. Inténtelo de nuevo en un minuto, por favor."
ZAF_NO_ADDRESS = ("🃏 La mesa {code} está lista, pero no se encontró la dirección ts.net de la Pi. "
                  "Envíela una vez, así:\n/zafarrancho https://pi.tailnet.ts.net")
ZAF_BAD_ADDRESS = "🃏 Eso no parece una dirección. Por ejemplo: /zafarrancho https://pi.tailnet.ts.net"
ZAF_SAVED = "🃏 Guardado. Envíe /zafarrancho cuando desee una mesa."
ZAF_GAMES = ("🃏 Sus partidas guardadas: {n}.\n\nNo llevan nombres ni chat, solo las jugadas. "
             "Entregue este archivo a Claude para que los bots aprendan.")
ZAF_NO_GAMES = "🃏 Todavía no hay partidas guardadas. Aparecen cuando juegan personas."
ZAF_OLD_FOR_GAMES = "🃏 El juego todavía no puede entregar las partidas. Actualícelo primero: /zafarrancho update"
ZAF_GAMES_TOO_BIG = "🃏 Las partidas no caben en Telegram. Descárguelas en la página Partidas del juego, por favor."
ZAF_GAMES_PRIVATE = "🃏 Pídalo en nuestro chat privado, por favor."

STATUS_IG_STRANGER_ON = "🔓 Sin la cuenta: se intenta"
STATUS_IG_STRANGER_REST = "🔓 Sin la cuenta: en pausa\n  hasta las {time} (solo cuenta)"
