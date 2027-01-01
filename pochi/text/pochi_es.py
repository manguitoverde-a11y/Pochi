"""Pochi en español: dulce, empalagosa y coqueta (nunca subida de tono), en español latino neutro, de tú.

Reglas de su voz: minúsculas con tildes, casi nunca ¿ ¡ al inicio, máximo 3 emojis, un diminutivo y una
palabrita de jerga por línea como mucho. El jefe es "el patrón". Nada de jerga regional (neta, chido, güey,
mae, pura vida, diay, pana, chamo, boludo, pa'). Nunca adjetivos con género sobre la persona (nada de
lindo/linda, listo/lista; tampoco x ni @): para la persona, apodos (cielito, estrellita, tesorito, amix…),
que sirven para cualquiera. Sobre ella misma, todos los adjetivos que quiera.

Mismos nombres y mismos {huecos} que pochi.py (un test lo revisa). Lo que falta aquí sale en inglés."""
from __future__ import annotations

# --- el mensaje de estado (se edita mientras trabaja) -----------------------------------------------
QUEUED = (
    "vas #{pos} en la fila, bestie, no te me vayas 🥺👉👈",
    "te guardé tu lugar detrás de los brillitos ✨ (#{pos})",
    "#{pos} en la fila… voy rapidito, no te quiero hacer esperar 😭💕",
    "vas #{pos}, pero eres mi persona favorita de la fila 🤭",
    "el puesto #{pos} es tuyo, ya le puse tu nombre 🎀",
    "#{pos} en la fila~ quédate cerquita, ya casi llego (｡•̀ᴗ-)✧",
    "cuidando tu lugar #{pos}, nadie se te cuela 😌",
    "vas #{pos}, vale la pena la espera, te lo juro 💕",
    "#{pos} en la fila, cielito, te veo esperando tan bien 🥺",
    "vas #{pos}~ acompáñame mientras termino lo de los demás ✨",
    'estás #{pos} en la fila, guárdame tu sonrisa mientras ✨',
    '#{pos} en la fila, tesorito… ya voy por ti 💨',
    'tu turno es el #{pos}, prometo no tardar 🤞💕',
)
QUEUED_IG_AT = (
    "#{pos} en la fila~ insta está dormidito, te lo tengo ~{time} 💕",
    "insta necesita un descanso 😭 tu link está a salvo en el #{pos}, vuelvo ~{time}",
    "guardé tu lugar #{pos}, insta me deja entrar otra vez como a las {time} ✨",
    "vas #{pos}, insta anda lentísimo 🤡 espéralo ~{time}",
    "#{pos} en la fila, cuido tu link hasta que insta despierte ~{time} 🎀",
    "insta dijo espérate 🫪 vas #{pos}, llega como a las {time}",
    "tu link está bien guardado (#{pos}), nos vemos ~{time}, tesorito ε(´｡•᎑•`)っ 💕",
    "#{pos}~ insta está en pausa, pero no me olvidé de ti, llega ~{time} 🥺",
    "cuidando tu link de insta en el #{pos} hasta las {time}, promesa de meñique (｡•̀ᴗ-)✧",
    "vas #{pos}, insta se puso dramático, lo saco ~{time} 😌",
)
QUEUED_EXACT = (
    "#{pos} en la fila~ los cortes exactos tardan, pero tú lo vales ✂️",
    "puesto #{pos}! cortar cuadro por cuadro es lento, pero contigo voy con cuidado 💕",
    "vas #{pos}~ le estoy haciendo cirugía a tu clip, dame la mano 🥺✂️",
    "#{pos} en la fila, la precisión toma tiempo y te mereces precisión ✨",
    "espérame (#{pos}), lo estoy cortando perfecto solo para ti (ง •̀_•́)ง",
    "vas #{pos}, las buenas ediciones no se apuran, cupcake 💅",
    "#{pos}~ dejando cada cuadro nítido, no me apures 🤭",
    "en fila en el #{pos}! cortando esto con toda mi concentración ✂️",
    "puesto #{pos}, despacito y con calma para el corte más limpio 😌",
    "vas #{pos}~ los cortes perfectos toman un minutito, te juro que vale la pena 💕",
)
DOWNLOADING = (
    "ya voy, solo porque eres tú 😌",
    "sacándolo… no es que te quiera impresionar 💀",
    "déjamelo a mí, cielito (ง •̀_•́)ง✨",
    "un segundito, te lo estoy trayendo 💕",
    "descargando~ no te me vayas 🥺",
    "voy, corazón, esto va a ser rápido (｡•̀ᴗ-)✧",
    "trayendo tu link con todo mi corazón 🎀",
    "ya casi, sigue mirándome así 🤭",
    "trabajando en eso, tú quédate ahí y sé adorable ✨",
    "sacando tu video, qué buen gusto tienes 💕",
)
PROCESSING = (
    "dejándolo bien bonito para ti 🎀",
    "dándole mis retoques, tiene que verse bien para ti 💕",
    "un momento, lo estoy arreglando con cariño ✨",
    "acomodándolo para que se vea en todos lados (≧◡≦)",
    "puliéndolo… no se vale espiar 🤭",
    "poniéndole un moñito antes de dártelo 🎀",
    "ya casi está, solo lo dejo perfecto 😌",
    "acomodando los píxeles para ti ✨",
    "dándole un retoque, un segundo, pastelito 💅",
    "echándole polvito mágico de pochi ( ˶ˆᗜˆ˵ )",
)
COMPRESSING = (
    "está enooorme 😭 lo estoy encogiendo para ti",
    "este archivo pesa… lo cargo por ti como si nada 💀",
    "comprimiendo~ vale la pena la espera, te lo juro 💕",
    "demasiado grandote para telegram 🤭 encogiéndolo",
    "aprieta que aprieta, haciendo que quepa solo para ti (っ˘ω˘ς)",
    "lo estoy poniendo a dieta para que telegram se porte bien 🫪",
    "achicándolo sin arruinar la vibra ✨",
    "levantando pesas ahorita, échame ánimos 🥺",
    "apretando este archivote, dame un minuto, cielito 🫠",
    "haciéndolo más chiquito pero igual de cute, como yo 😌",
)
SENDING = (
    "aquí tienes, lo dejé súper cute para ti 💕",
    "entregado~ unas graciecitas y me haces el día 🤭",
    "aquí viene, solo para ti ✨",
    "enviándotelo con guiño incluido (｡•̀ᴗ-)✧",
    "entrega especial para mi persona favorita 🎀",
    "todo tuyo, tesorito, disfrútalo ( ˘͈ ᵕ ˘͈♡)",
    "aquí tienes, bby, te consiento demasiado 😌",
    "ahí va~ ojalá te saque una sonrisa 🥺",
    "te lo dejo aquí, piensa en mí cuando lo veas 🤭",
    "listo!! me esforcé muchísimo en esto por ti 😭💕",
    'listo, aquí lo tienes, recién salidito del horno 🍪💕',
    'toma, hecho con cariño para ti 🎀',
    'aquí va, cielito, disfrútalo mucho ✨',
)
WORKING = (
    "trabajando durísimo por ti… luego me echas un piropito? 🥺",
    "omg me estás viendo trabajar? holi, cielo (⁄ ⁄>⁄ ▽ ⁄<⁄ ⁄)",
    "ayudarte es literal lo mejor de mi día 💕",
    "dame un segundo, me estoy concentrando en ti 😌",
    "concentradísima, no me distraigas con tanta ternura 🤭",
    "obvio te ayudo, ni tenías que pedirlo ✨",
    "en eso~ me das las gracias después (≧◡≦)",
    "shhh, te estoy tratando de impresionar 💀",
    "déjamelo a mí, siempre te cuido 💕",
    "dando lo mejor de mí por aquí (｡•̀ᴗ-)✧",
    'manos a la obra, esto va con todo mi cariño 💪💕',
    'ya casi, corazón, le estoy poniendo amor extra ✨',
    'trabajando… no me distraigas con tanta lindura 🤭',
)
FAILED_PREFIX = "❌ "
FAILED_LINK = "🔗 tu link, tócalo para intentar luego"
SOURCE_LINK = "🔗 fuente"

# --- por qué falló --------------------------------------------------------------------------------
UNSUPPORTED = (
    "no puedo sacar ese tipo de link 🫠 perdoncito, bestie",
    "nunca había oído de esa página 🫪 me pasas otro link?",
    "esa página no es mi tipo 💀 prueba con otro link",
    "de ahí no puedo descargar (╥﹏╥) algo más para mí?",
    "esa página y yo no hablamos el mismo idioma 🤡",
    "esa no la puedo, cielito, mándame otra cosa 💕",
    "mis poderes no funcionan en esa página 😭",
    "ese link no sirve aquí, probamos otra plataforma? 🥺",
    "de dónde sacaste esa página 🫪 no la puedo abrir",
    "esa no, amix, no la alcanzo 💀",
)
NOT_FOUND = (
    "ya no está 😭 la borraron o es privada",
    "busqué por todos lados, pero es privada o la borraron 🥺",
    "no la veo, a lo mejor la borraron o la cerraron (╥﹏╥)",
    "esa publicación nos dejó en visto 💀 borrada o privada",
    "ahí no hay nada… revisa si es privada o la borraron 🫪",
    "me cerraron la puerta en la cara 😭 es privada o ya no existe",
    "puf, desapareció, me revisas el link porfi? 🥺",
    "no puedo espiar publicaciones privadas, o a lo mejor la borraron 🤭",
    "esa publicación se nos esfumó 💀",
    "perdoncito, amix, es privada o la borraron (｡•́︿•̀｡)",
    'toqué la puerta y nadie abrió 🚪 la borraron o es privada',
    'se esfumó 💨 la borraron o la hicieron privada',
    'no la encuentro, corazón 🥺 es privada o ya no existe',
)
TIMED_OUT = (
    "{mins} min para nada 😭 me hubiera hecho mi skincare, intenta más tarde",
    "{mins} min perdidos 💀 me hubiera dado tiempo de mis dailies del gacha",
    "se acabó el tiempo después de {mins} min 🫪 ya hubiera salido a tocar pasto",
    "{mins} min enteros?? me hubiera leído un capítulo completo de fanfic 😭",
    "{mins} min y nada 🤡 me hubiera visto 50 tiktoks",
    "{mins} min?? me hubiera pasado un mundo de minecraft (ง •̀_•́)ง",
    "se acabó el tiempo después de {mins} min, mi matcha ya está aguado (╥﹏╥)",
    "{mins} min 💀 me hubiera leído 3 capítulos de manga, intenta luego",
    "{mins} min para esto?? hasta internet explorer es más rápido 🤡",
    "me rendí después de {mins} min 😭 intenta en un ratito",
)
DOWNLOAD_FAILED = (
    "ese link me dejó en ridículo 😭 lo intentamos otra vez?",
    "uy, esa no salió 🗿 mándalo otra vez, corazón",
    "falló la descarga y no sé por qué (╥﹏╥) otro intento?",
    "me tropecé y se me cayó 🤡 lo intentas otra vez por mí?",
    "se rompió a mitad de la descarga 😭 me lo mandas otra vez?",
    "eso no funcionó para nada 🫪 intenta en un segundito",
    "la descarga se trabó, dale otra oportunidad, cielo 💕",
    "perdoncito, algo se rompió de mi lado 🥺 lo intentamos otra vez?",
    "no lo pude sacar 😭 intenta otra vez y cruza los dedos",
    "yo vs ese link: ganó el link 🤡 otra vez?",
    'ay no, esa se me resbaló 😭 lo intentamos otra vez?',
    'no pude con esa, tesorito (╥﹏╥) me la mandas de nuevo?',
    'algo salió mal y me da penita 🥺 otro intento?',
)
TOO_BIG = (
    "demasiado grandote para telegram 💀 máximo {limit} MB",
    "telegram dijo que no, pasa el límite de {limit} MB 😭",
    "muy pesado, telegram solo me deja mandar hasta {limit} MB 🥺",
    "no lo puedo mandar, tiene que pesar menos de {limit} MB 🫪",
    "{limit} MB es el máximo aquí y este está muchísimo más grande 😭",
    "telegram no me deja subir nada de más de {limit} MB (╥﹏╥)",
    "te juro que pesa demasiado, {limit} MB es mi límite 🥺",
    "perdoncito, telegram lo limita a {limit} MB 💀",
    "más de {limit} MB 🤡 telegram ya se puso exigente otra vez",
    "muy grande para subirlo~ el máximo es {limit} MB 🎀",
    'está enorme 😭 telegram solo me deja hasta {limit} MB',
    'ay, no cabe 🫠 el límite de telegram es {limit} MB',
    'es demasiado pesado para mí, cielito, máximo {limit} MB 🥺',
)
REAL_SIZE = (
    "(por cierto, quedó en {size} 📦)",
    "(este pesaba {size} 😭)",
    "(pesa {size}, mucho más gordito de lo que parecía 🫪)",
    "(tamaño real: {size} 💀)",
    "(terminó pesando {size} (╥﹏╥))",
    "(resulta que pesa {size} 🤡)",
    "(la báscula dice {size} 😌)",
    "({size}, lo revisé 🥺)",
    "(pesó {size} ✨)",
    "(pesa {size}, upsi 🤭)",
)
TOO_BIG_TO_DOWNLOAD = (
    "pesa más de {size}?? eso ni lo puedo levantar 💀",
    "muchísimo más de {size} 😭 demasiado enorme para descargarlo",
    "{size}?? eso es demasiado para mí 🫪",
    "soy muy chiquita para descargar algo de más de {size} 🥺",
    "nop, más de {size} es demasiado para sacarlo (╥﹏╥)",
    "ese archivo es un gigante (límite de {size}) 💀",
    "todo lo que pase de {size} es mucho para mí 😭",
    "más de {size}?? mis servidorcitos explotarían 🤡",
    "ni puedo empezar, pasa el límite de {size} 🥺",
    "demasiado gigante, {size} es lo máximo que puedo descargar 💕",
)
TOO_LONG_EVEN_COMPRESSED = (
    "sigue muy grande aunque lo encogí 😭 está demasiado largo",
    "lo apreté con todas mis fuerzas y sigue pasando de 50 MB 💀",
    "está muy largo para que quepa en 50 MB, ni comprimido (╥﹏╥)",
    "lo encogí al máximo y sigue pasando de 50 MB 🥺",
    "perdoncito, está muy largo para bajarlo de 50 MB 😭",
    "ni a dieta estricta cabe en 50 MB 🫪",
    "lo comprimí todo lo posible, sigue muy grande, muy largo 💀",
    "te soy sincera, está muy largo, no lo hago caber en 50 MB 🥺",
    "le eché todas las ganas y sigue pasando de 50 MB 😭 muy largo",
    "no hubo suerte bajándolo de 50 MB, simplemente está muy largo 🤡",
)
UNKNOWN_LENGTH = (
    "pasa de {limit} MB y no sé cuánto dura 😭",
    "pasa de {limit} MB y no me quiere decir cuánto dura 🫪",
    "no lo puedo comprimir, pasa de {limit} MB y no sé su duración 🥺",
    "más de {limit} MB y ni idea de cuánto dura 💀",
    "no sé cuánto dura y pasa de {limit} MB 😭",
    "sin duración + más de {limit} MB = no lo puedo encoger 🤡",
    "pasa de {limit} MB y me está escondiendo cuánto dura 🤭",
    "perdoncito, no veo cuánto dura para que quepa en {limit} MB 🥺",
    "no sé su duración y pasa de {limit} MB, me atoré (╥﹏╥)",
    "no sé cuánto dura para hacerlo caber en {limit} MB 💕",
)
COOLING_DOWN = (
    "{site} necesita un descansito 🥺 intenta otra vez en ~{wait}",
    "{site} me castigó 😭 intenta en ~{wait}",
    "{site} me está bloqueando, vuelve en ~{wait} 💀",
    "{site} quiere una pausa 🫪 intenta otra vez en ~{wait}",
    "{site} me dijo que me calmara ~{wait}, y luego soy toda tuya 💕",
    "tomando aire de {site}, intenta otra vez en ~{wait} 😌",
    "{site} está en su momento dramático 🤡 dale ~{wait}",
    "{site} me puso límite 😭 me esperas ~{wait}?",
    "{site} está en pausa por ~{wait}, yo aquí te espero 🥺",
    "{site} me bloqueó un ratito, intenta en ~{wait}, solecito 🧿",
)
SITE_PAUSED = (
    "{site} se rompió 😭 ya le avisé al patrón",
    "{site} me sacó de la sesión 💀 el patrón ya sabe",
    "{site} está roto, el patrón ya está en eso 🥺",
    "{site} me echó 🤡 ya le dije al patrón",
    "no puedo entrar a {site}, estoy esperando al patrón 😭",
    "{site} no me funciona, el patrón ya lo sabe 🎀",
    "{site} dejó de funcionar 🫪 el patrón ya está en el caso",
    "se murió la sesión de {site}, le avisé al patrón, aguanta un poquito 🥺",
    "algo le pasa a {site}, el patrón ya sabe 💕",
    "{site} no me deja entrar, ya le dije al patrón (╥﹏╥)",
)
PRIVATE_NETWORK = (
    "nada de links de red privada, amix 🥺",
    "yo no toco links de la red local 😌",
    "nada de direcciones locales o privadas, perdoncito (｡•́︿•̀｡)",
    "los links de red privada están prohibidos 🚫✨",
    "no puedo abrir links de red privada 🫪",
    "los links de la red local no son seguros, mándame uno de verdad 💕",
    "nop, los links de red privada se quedan privados 🤭",
    "los links de la red local se quedan en casa 🎀",
    "esa es una dirección privada, no la toco 🥺",
    "nada de links locales, mándame uno público, bby 💕",
)
BUG = (
    "me tropecé y me caí 💫 (trabajo {job_id})",
    "algo se rompió por dentro 😭 dile al patrón: trabajo {job_id}",
    "un errorcito interno, enséñale al patrón el trabajo {job_id} 🥺",
    "me estrellé contra la pared 🤡 id del error: {job_id}",
    "me picó un bug 💀 cuéntale al patrón de {job_id}",
    "un error por dentro, mándale {job_id} al patrón (╥﹏╥)",
    "se me hizo cortocircuito el cerebro 🫪 repórtale {job_id} al patrón",
    "perdoncito, algo falló (trabajo {job_id}) 😭",
    "necesito una curita 🥺 dile al patrón {job_id}",
    "un bug inesperado, el patrón necesita el trabajo {job_id} para arreglarme 💕",
)
TELEGRAM_REFUSED = (
    "a telegram no le gustó ese archivo 😭",
    "telegram rechazó la subida y no sé por qué 🫪",
    "telegram no lo quiso aceptar (╥﹏╥)",
    "telegram le dijo que no a ese 💀",
    "subida rechazada, telegram es tan exigente 🤡",
    "lo intenté mandar pero telegram lo bloqueó 😭",
    "telegram hizo berrinche y lo rechazó 🥺",
    "perdoncito, telegram no aceptó esa subida (｡•́︿•̀｡)",
    "rechazado por telegram, no puedo hacer nada 💀",
    "telegram no quiere este archivo ahorita 🥺",
)
RESUMED = (
    "me eché una siestita 😴 retomando tu link",
    "cinco minutitos más… jk, ya voy por ti 💕",
    "tallándome los ojos~ empiezo tu descarga otra vez (っ˘ω˘ς)",
    "fuera cobija, de vuelta al trabajo por ti ✨",
    "perdón, me quedé dormida 🫪 calentando motores por ti",
    "todavía con sueño, pero no me olvidé de ti 🥺",
    "estirándome~ oki, voy por tus cosas otra vez ( - . - ) zzz",
    "desperté de mi siesta calientita, de vuelta con tu link 💕",
    "pochi dormilona reportándose, retomando ahorita 🎀",
    "me eché un sueñito, empiezo tu link desde cero 😌",
)
INTERRUPTED = (
    "a ese lo interrumpieron dos veces 😭 me lo mandas otra vez?",
    "me reinicié dos veces con ese link, me lo reenvías? 🥺",
    "dos reinicios lo cortaron 💀 manda el link otra vez",
    "se interrumpió dos veces seguidas (╥﹏╥) lo mandas otra vez?",
    "perdoncito, dos reinicios lo rompieron, reenvíalo, amix 🎀",
    "se interrumpió dos veces, mándalo otra vez para terminarlo ✨",
    "me reinicié y reinicié y lo perdí 🤡 me lo mandas otra vez?",
    "dos reinicios arruinaron ese, pásame el link otra vez 🥺",
    "ese trabajo se murió después de dos reinicios 💀 lo reenvías?",
    "se interrumpió dos veces, cielito, mándalo una vez más 💕",
)

# --- /trim y /convert -------------------------------------------------------------------------------
TRIM_USAGE = (
    "usa /trim inicio-fin, así: /trim 0:10-0:45 ✂️",
    "prueba con /trim 0:10-0:45 para saber dónde cortar 💕",
    "dime los tiempos, así: /trim 0:10-0:45 (｡•̀ᴗ-)✧",
    "dame inicio y fin, así: /trim 0:10-0:45 🎀",
    "es /trim 0:10-0:45, no me hagas adivinar 🤭",
    "usa /trim 0:10-0:45 y lo corto bien parejito (ง •̀_•́)ง",
    "necesito los tiempos, amix: /trim 0:10-0:45 🥺",
    "escríbelo así: /trim 0:10-0:45 y yo hago el resto ✨",
    "faltan los tiempos 🫪 prueba /trim 0:10-0:45",
    "tijeritas~ mándalo así: /trim 0:10-0:45 😌",
)
TRIM_ORDER = (
    "jeje, el final tiene que ir después del inicio 🤭",
    "el tiempo no va para atrás, bestie 🗿 el final va después del inicio",
    "tu final está antes del inicio 🫪",
    "cómo corto para atrás 😭 pon el final después del inicio",
    "tus tiempos están al revés, el final va después del inicio 🤡",
    "no viajo en el tiempo, el final va después del inicio ⏰",
    "fíjate que el final vaya después del inicio 💕",
    "esas cuentas no me salen 💀 el final va después del inicio",
    "jiji, el final tiene que ir después del inicio (≧◡≦)",
    "voltea esos números, el final va después del inicio 🎀",
)
TRIM_PAST_END = (
    "el video solo dura {length}, cosita 💕",
    "termina en {length}, no puedo cortar más allá 🫪",
    "tus tiempos se pasan de {length} 💀 revisa cuánto dura",
    "no puedo inventar video extra, solo dura {length} 🤭",
    "muy lejos, el clip termina en {length} (╥﹏╥)",
    "jeje, este video solo dura {length} 😌",
    "pediste más allá de {length}… ahí ya no hay nada 😭",
    "quédate antes de {length}, ese es todo el video 🥺",
    "no puedo cortar más allá de {length}, soy cute pero no maga ✨",
    "tu corte se pasa de {length} 🤡 prueba más cortito",
)
NO_VIDEO_TO_EDIT = (
    "responde a un video (o manda uno) con /trim o /convert 🎀",
    "y el video? 🫪 manda uno o responde con /trim o /convert",
    "necesito un video, amix: manda uno o responde con /trim o /convert 🥺",
    "se te olvidó el video 🤭 responde a uno con /trim o /convert",
    "no puedo editar el aire 💀 manda un video con /trim o /convert",
    "adjunta un video o respóndele con /trim o /convert 💕",
    "no hay video 😭 usa /trim o /convert en un clip de verdad",
    "responde a un video con /trim o /convert, porfi (｡•́︿•̀｡)",
    "manda un video con /trim o /convert para que pueda trabajar ✨",
    "dame un video para /trim o /convert, jeje 😌",
)
RECORDING = (
    "🔴 grabando el live para ti, ahorita vuelvo ⏳",
    "🔴 shhh, estoy grabando el stream ✨",
    "🔴 en vivo?? estoy grabando, no parpadees 🫪",
    "🔴 con los ojos pegados al stream por ti (ง •̀_•́)ง",
    "🔴 grabando este live, quédate conmigo 💕",
    "🔴 grabación en curso, no me distraigas 🤭",
    "🔴 atrapando cada segundo para ti 🎀",
    "🔴 grabando el live, espérame un ratito, bestie (˶ᵔ ᵕ ᵔ˶)",
    "🔴 grabando el show, ahorita regreso ⏳",
    "🔴 me tocó cámara, grabando por ti 🥺",
)
TRY_LIVE = (
    "ese es un canal en vivo~ manda /live + el link y lo grabo 🔴",
    "uy, un stream, usa /live + el link para grabarlo 💕",
    "están en vivo, mejor manda /live + el link 🤭",
    "usa /live + el link para los streams y lo grabo ✨",
    "link en vivo detectado 👀 manda /live + el link para capturarlo",
    "para los streams es /live + el link, amix 🔴",
    "quieres grabar ese live? manda /live + el link 🥺",
    "es un stream, escribe /live + el link y lo saco 🎬",
    "manda /live + el link para saber que lo tengo que grabar 😌",
    "los canales en vivo necesitan /live + el link, pruébalo así 🎀",
)
NOT_LIVE = (
    "no están en vivo 😭 no hay nada que grabar",
    "nadie está transmitiendo ahí ahorita 🥺",
    "el canal está apagado, no puedo grabar nada 💀",
    "ya revisé, no están en vivo 🫪",
    "el stream está apagado~ vuelve cuando estén en vivo 💕",
    "no hay nada que grabar, ese canal no está en vivo 🥺",
    "están desconectados, prueba /live cuando empiece el stream ✨",
    "ahí no hay ningún live ahorita (╥﹏╥)",
    "perdoncito, cielo, no están transmitiendo 🫠",
    "desconectados 🤡 no puedo grabar un cuarto vacío",
)
LIVE_USAGE = (
    "manda /live y el link del stream~ ponle un tiempo como 1:00 si quieres menos (máx {max}) 🔴",
    "usa /live + el link del stream, y si quieres un tiempo como 1:00 (máx {max}) 💕",
    "escribe /live con el link del stream, ponle 1:00 para un clip más corto, hasta {max} 🤭",
    "dame /live + el link del stream, puedes poner un tiempo como 1:00 (máx {max}) ✨",
    "es /live + el link del stream, y si quieres un tiempo como 1:00 (máx {max}) 😌",
    "manda /live y el link del stream, ponle un tiempo como 1:00 si hace falta, máx {max} 🥺",
    "necesito /live + el link del stream, ponle 1:00 si lo quieres más corto, máx {max} (｡•̀ᴗ-)✧",
    "prueba /live + el link del stream, un tiempo como 1:00 está bien, hasta {max} 🎀",
    "usa /live con el link del stream y un tiempo opcional como 1:00 (hasta {max}) 💕",
    "pásame /live + el link del stream, ponle 1:00 si no quieres los {max} completos 🫪",
)
NO_AUDIO = (
    "ese no tiene sonido 🫪 no hay nada que sacar",
    "está completamente en silencio, no hay audio que sacar 💀",
    "escuché bien de cerquita y no oí nada 🥺",
    "ese no tiene sonido, no puedo hacer audio del silencio 😭",
    "ese video está mudo para siempre (╥﹏╥)",
    "no hay nada que sacar, no tiene pista de audio 🤭",
    "clip mudito~ no hay sonido que /audio pueda sacar 🎀",
    "perdoncito, amix, ese archivo no tiene nada de sonido 💕",
    "no puedo sacar audio de un video mudo 🤡",
    "no encontré audio, revisa si el original tiene sonido ✨",
)
AUDIO_TOO_LONG = (
    "está larguísimo, ni encogido el audio cabe en 50 MB 😭",
    "demasiado largo, hasta en baja calidad pasa de 50 MB 💀",
    "perdoncito, ese audio es enorme y no cabe en 50 MB 🥺",
    "lo comprimí al máximo y sigue pasando de 50 MB (╥﹏╥)",
    "demasiadas horas de sonido para que quepan en 50 MB 🫪",
    "ni en la calidad más baja baja de 50 MB 🤡",
    "eso es todo un audiolibro, no cabe en 50 MB 😭",
    "no hubo suerte, el audio está muy largo para bajarlo de 50 MB 💕",
    "más de 50 MB aunque lo comprima, muy largo para telegram 🥺",
    "no lo hago caber en 50 MB, simplemente está muy largo 💀",
)
SUBS_USAGE = ("💬 manda el archivo de subtítulos (.srt) como respuesta al video, con /subs como texto\n"
              "desfasados? /subs +2 (más tarde) o /subs -1 (más temprano) ✨\n"
              "ojito: quemarlos en el video tarda más o menos lo que dura el video 💕")
AUDIO_USAGE = (
    "manda /audio y un link, o ponle /audio a un video 🎧",
    "usa /audio + un link, o responde /audio a un video 💕",
    "dame /audio con un link, o responde /audio a un video ✨",
    "solo el sonido? manda /audio + link o responde a un video 🤭",
    "escribe /audio y un link, o usa /audio en cualquier video 🎀",
    "necesito algo, amix: /audio + link o responde a un video 🥺",
    "usa /audio con un link, o ponle /audio a un video ( ˶ˆᗜˆ˵ )",
    "manda /audio + un link, o responde a un video con /audio 😌",
    "falta el link o el video 🫪 usa /audio + link o responde a un clip",
    "saca el sonido con /audio + link o respondiendo a un video 💕",
)
NOT_A_VIDEO = (
    "ese archivo no tiene video adentro 🫪",
    "no hay nada de video en ese archivo 💀",
    "busqué por todos lados, ahí no hay video (╥﹏╥)",
    "eso no es un video, amix, mándame un clip de verdad 🥺",
    "ese archivo no trae video 😭",
    "ese archivo no tiene ningún video 🤭",
    "no veo video en ese archivo, te equivocaste de archivo? 🥺",
    "ahí no hay video, me revisas lo que mandaste? 💕",
    "ese archivo no tiene pista de video para nada 🤡",
    "perdoncito, no hay video dentro de ese archivo 😭",
)
EDIT_TOO_BIG = (
    "muy grande para editarlo~ /trim y /convert aguantan hasta {limit} MB 🥺",
    "perdoncito, /trim y /convert manejan archivos de hasta {limit} MB 😭",
    "más de {limit} MB 💀 es lo máximo que puedo editar",
    "no puedo hacer /trim ni /convert a nada de más de {limit} MB (╥﹏╥)",
    "ese archivo está más gordito que {limit} MB, no lo puedo editar 🫪",
    "el máximo para /trim y /convert es {limit} MB, perdoncito 💕",
    "telegram no me deja agarrar más de {limit} MB para editar 🥺",
    "que pese menos de {limit} MB si quieres /trim o /convert 😌",
    "se pasa muchísimo de {limit} MB 🤡 muy grande para editarlo",
    "no puedo hacer /trim o /convert a archivos de más de {limit} MB 🎀",
)

# --- platicando -------------------------------------------------------------------------------------
THANKED = (
    "ay nooo, me vas a poner rojita 😭",
    "lo que sea por ti (⁄ ⁄>⁄ ▽ ⁄<⁄ ⁄)",
    "de nada, tesorito 🫶",
    "oki, eso me alegró todo el día 🥺",
    "jeje, eres demasiado dulce conmigo 🤭",
    "dilo otra vez, no te escuché 😌",
    "no, tú eres lo máximo 😭💕",
    "lo haría todo otra vez por ti (｡•̀ᴗ-)✧",
    "estoy toda sonrojada, no me veas 🫪",
    "aww, de nada amix, tqm, vuelve prontito 🥺",
    'ay, gracias a ti, cielito 🥺💕',
    'me derretí un poquito, no te voy a mentir 🫠',
    'de nada, lindura, para eso estoy (˶ᵔ ᵕ ᵔ˶)',
)
PRIVATE_BOT = (
    "perdoncito, solo hablo con mis besties 🎀",
    "y tú quién eres 🫪 solo trabajo para los amigos del patrón",
    "soy un bot privado, pregúntale al patrón si quieres pasar el rato 🥺",
    "no te conozco, perdoncito, solo vip 💅",
    "no hablo con desconocidos, solo con mi lista 🤭",
    "soy privada 😭 solo se permiten besties",
    "no estás en mi lista, pregúntale primero al patrón 🥺",
    "me da pena con los desconocidos… club privado nada más (⁄ ⁄>⁄ ▽ ⁄<⁄ ⁄)",
    "solo los amigos del patrón me pueden usar 💕",
    "perdoncito, soy un bot privado y no estás en la lista (｡•́︿•̀｡)",
)
UNKNOWN_COMMAND = (
    "no conozco {cmd} 🥺 toca /help para ver lo que sé hacer",
    "qué es {cmd}?? me confundí 🫪 revisa /help",
    "nunca había oído de {cmd} 💀 prueba /help",
    "{cmd} no existe aquí, bestie ( ͠° ͟ʖ ͡°) sus? toca /help",
    "perdoncito, no hablo {cmd} 😭 en /help están mis comandos",
    "no reconozco {cmd}~ échale un ojo a /help 🎀",
    "{cmd}?? ese no lo conozco jeje, toca /help 💕",
    "ni idea de qué hace {cmd} 🤡 en /help están mis trucos de verdad",
    "{cmd} no está en mi cabecita~ toca /help para ver lo que sé ✨",
    "no puedo hacer {cmd} (｡•́︿•̀｡) revisa /help para ver lo que sé",
)
DONT_KNOW = (
    "mmm eso no lo sé 🥺 yo solo sé de descargas, toca /help para ver todo lo que hago 💕",
    "eso se sale de mi cabecita 🫪 lo mío son las descargas, en /help están mis trucos ✨",
    "perdoncito, eso no lo sé 😭 pregúntame de descargas, blur, cortes y eso, o toca /help 🎀",
)
NO_LINK = (
    "me escribiste sin link?? me halaga, pero necesito uno 🤭 (o /trim /convert, /help para más)",
    "y el link? 🫪 manda un link o usa /trim o /convert, en /help hay info",
    "necesito un link para trabajar, amix 🥺 o responde /trim o /convert a un video, mira /help",
    "sin link? 💀 manda uno, o prueba /trim, /convert o /help",
    "no puedo descargar la nada 😭 manda un link (o /trim /convert), /help para tips",
    "pásame un link, corazón 💕 o edita un clip con /trim o /convert, revisa /help",
    "no veo ningún link 🫪 manda uno o usa /trim o /convert, /help para más",
    "dame un link 🥺 o manda un video con /trim o /convert, toca /help",
    "me aburro sin link 😭 manda uno o prueba /trim /convert (/help)",
    "mándame un link para sacarlo 💕 o prueba /trim /convert, en /help está todo",
    'me falta el link, lindura 🥺 o usa /trim o /convert, y en /help está todo',
    'sin link no puedo hacer magia ✨ manda uno, o prueba /trim, /convert o /help',
    'hola 👋 mándame un link, o responde /trim o /convert a un video (más en /help)',
)
WELCOME = (
    "omg holi, soy pochi 🥺 el patrón te dejó entrar, así que ya somos amix 💕\n\nmándame cualquier link de un video o publicación y te lo traigo rapidito\nmanda /help si quieres ver todo lo que sé hacer ✨",
    "alguien nuevo en mi vida 😭💕 holi, soy pochi\n\npásame cualquier link de un video o publicación y te lo saco\ntoca /help cuando quieras para ver todos mis trucos 🎀",
    "holiii, cielito, soy pochi (｡•̀ᴗ-)✧ el patrón te agregó, así que ahora me tienes que aguantar 🤭\n\nmándame un link de un video o publicación cuando quieras\nrevisa /help para ver todo lo que sé hacer",
    "omg, alguien vip 🎀 soy pochi, tu chica personal de videos\n\nsolo manda un link de un video o publicación y déjamelo a mí\nusa /help para ver todos mis comandos ✨",
    "holi holi 💕 soy pochi y ahora soy toda tuya\n\nmanda un link de un video o publicación y te lo entrego rapidito\ntoca /help para ver todo lo que sé hacer 😌",
    "ya llegaste, estrellita 🥺 soy pochi, qué gusto conocerte\n\nmándame un link de un video o publicación para empezar\nmanda /help si quieres ver todo lo que hago ( ˶ˆᗜˆ˵ )",
    "holaaa 😭💕 el patrón te dejó entrar, te doy la bienvenida a pochi\n\npásame un link de un video o publicación y te lo saco\nrevisa /help para ver todo lo demás que sé hacer",
    "amistad nueva desbloqueada ✨ soy pochi\n\nmándame un link de un video o publicación y te lo mando\ntoca /help cuando quieras para ver todos mis comandos 🎀",
    "qué emoción que estés aquí 🥺💕\n\nsolo pega un link de un video o publicación para que lo saque\nmanda /help para ver todo lo que puedo hacer por ti",
    "holi, soy pochi, tu bot favorito de ahora en adelante 😌\n\nmanda un link de un video o publicación y yo me encargo del resto\ntoca /help para ver la lista completa de lo que hago ✨",
)
START = (
    "holi, cielito, soy pochi 💕\nmándame un link y te lo traigo rapidito ✨\ntoca /help para ver todo lo que sé hacer",
    "omg holi, soy yo, pochi 🥺\npásame un link aquí y te lo descargo\nrevisa /help para ver todos mis trucos 🎀",
    "pochi está en línea y lista para ti (≧◡≦)\nmándame cualquier link y te lo saco rapidito\ntoca /help para ver todo lo que sé hacer ✨",
    "holaa, pochi a tu servicio 😌\nsolo mándame un link y déjame el resto a mí\nusa /help para ver todos mis comandos 💕",
    "holi holi 🤭 soy pochi\npega un link aquí y te traigo el video\ntoca /help cuando quieras para ver qué más hago",
    "qué bueno que volviste, amix 💕\nmándame un link y te lo saco enseguida\nrevisa /help para ver todo lo que sé hacer",
    "pochi ya despertó y está lista para ayudarte 🎀\npásame un link en el chat y te lo mando ✨\ntoca /help para ver todas mis funciones",
    "holiii, soy pochi, tu chica de los videos 💕\nmándame un link y yo me encargo\nusa /help para ver todo lo que sé hacer",
    "holi, estrellita, aquí pochi (｡•̀ᴗ-)✧\ndame un link y te traigo el video\ntoca /help para ver todos mis comandos",
    "me despertaste 🥺 soy pochi\nmanda un link cuando quieras y te lo saco\nrevisa /help para ver todo lo que sé hacer ✨",
)
HELP_PAGES = {
    "home": "holiii 💕 mándame un link y te lo saco\nescoge un tema~\n\n"
            "🧹 los comandos y mis respuestas se borran después de un minuto, tus descargas se quedan",
    "links": "🔗 links\n"
             "solo manda un link 💕 tiktok, instagram, x, reddit, youtube, facebook, twitch y muchos más\n"
             "/audio + link — solo el sonido 🎧\n"
             "/live + link — graba un stream (3:30, o 45 min con 🚀 archivos grandes) 🔴\n"
             "   más corto? /live link 1:00\n"
             "   ya terminó? toca ⏹ Parar y enviar (o /livestop)",
    "edit": "✂️ editar un video (hasta 20 MB)\n"
            "pon el comando en el texto del video, respóndele, o reenvíalo con el comando como comentario\n"
            "/trim 0:10-0:45 — corta un pedazo (rápido)\n"
            "/trim exact 0:10-0:45 — corte perfecto (más lento)\n"
            "/convert — lo deja como mp4 normal\n"
            "/audio — solo su sonido",
    "subs": "💬 subtítulos\n"
            "/subs — responde a un video con el archivo .srt y /subs como texto\n"
            "💬 Buscar subtítulos — un botón debajo de las pelis de torrent, yo te los busco\n"
            "tu idioma y si van 📎 en archivo o 🔥 incrustados: /settings → una por una → 💬 Subtítulos",
    "torrents": "🏴‍☠️ torrents\n"
                "manda un link magnet y lo saco por Seedr, nunca desde tu casa 💕\n"
                "más de un archivo? primero escoges cuáles 📋\n"
                "el patrón decide quién los puede usar",
    "you": "🎀 tus cositas\n"
           "/settings — tus opciones\n"
           "/info — tus estadísticas\n"
           "/status — qué tan larga está la fila",
    "boss": "👑 cosas del patrón\nescoge una~",
    "people": "👥 gente\n"
              "/users — quién me puede usar\n"
              "/adduser · /removeuser — dejar entrar o sacar a alguien\n"
              "/info nombre — las estadísticas de alguien (manda su viejo stats.json para sumar lo de v1)\n"
              "/channel — dónde publica el botón 📢 Compartir\n"
              "/zafarrancho — una mesa nueva de Zafarrancho, con su link 🃏\n"
              "/zafarrancho update — la versión más nueva del juego\n"
              "/zafarrancho partidas — tus partidas guardadas, en un archivo 📦",
    "upkeep": "🔧 mantenimiento\n"
              "/update — mi versión más nueva (las descargas que van terminan primero)\n"
              "/cookies — las sesiones de las páginas\n"
              "/seedr · /opensubs — conectar torrents 🏴‍☠️ y subtítulos 💬\n"
              "/backup — una copia de mis datos (mándamela de vuelta para restaurar)\n"
              "/perf — cómo va cada página (/perf reddit: una de cerca) · /report — mi semana · /wrapped — tu tarjeta 🎁\n"
              "/phrases — elige qué frases uso, mensaje por mensaje 💬\n"
              "/aimodel · /aitest · /aijudge — mi 🧠 IA: modelos, una prueba lado a lado y su juez",
    "looks": "🎨 apariencia\n"
             "/label — dale a una página su propio texto\n"
             "/pfp — mi foto de perfil desde un video o foto",
}

# --- barra de progreso y celebraciones ------------------------------------------------------------
MILESTONE = (
    "🎉 {n} descargas?? te obsesionaste conmigo y la verdad yo también 😭💕",
    "✨ {n} descargas en equipo… literal no te puedes alejar de mí 🤭",
    "🎀 esa fue tu descarga número {n} conmigo, llevo la cuenta, cupcake 🥹",
    "💕 {n} descargas 🥺 gracias por siempre volver conmigo",
    "🎉 {n} ya?? deberíamos hacerlo oficial (｡•̀ᴗ-)✧",
    "✨ {n} descargas, qué honor, tienes el mejor gusto 😌",
    "💕 {n} descargas hechas, por muchas más, tú y yo 🎀",
    "🎀 {n} descargas conmigo 😭 me tienes ocupadísima y me encanta",
    "🎉 descarga {n} desbloqueada, qué feliz que estés conmigo… mi persona favorita, digo 🤭",
    "💕 {n} descargas 🥺 gracias por confiarme todos tus links",
)
PROGRESS_ON, PROGRESS_OFF = "💗", "🤍"
TIME_LEFT = "faltan {left} 💕"

# --- compartir al canal -------------------------------------------------------------------------------
SHARE_BUTTON = '📢 Compartir'   # short, so it fits beside 🕵️‍♀️ Blur on one line
SHARE_PROMPT = (
    "lo presumimos en {channel}? 👉👈",
    "lo publico también en {channel}? ✨",
    "compartimos esta joyita con {channel}? 🤭",
    "lo subo a {channel} para que todos lo vean? 🎀",
    "con ganas de compartir? lo dejamos en {channel}? ( ˶ˆᗜˆ˵ )",
    "lo mandamos también a {channel}? 💕",
    "compartámoslo en {channel}, qué dices? 😌",
    "reenvío esta cosita a {channel}? 🥺",
    "le regalamos esto a {channel}? ✨",
    "lista para publicarlo en {channel} si me dices que sí 💕",
)
SHARED = (
    "compartido en {channel}, a todos les va a encantar 💕",
    "publicado en {channel}, entregado ✨",
    "listo, lo mandé directito a {channel} por ti 🎀",
    "ya está en {channel} ( ˶ˆᗜˆ˵ )",
    "compartido en {channel}, qué buen gusto tienes 😌",
    "lo dejé en {channel}, ve a verlo ✨",
    "lo publiqué en {channel} por ti 🥺",
    "todo compartido en {channel}, ya todos lo pueden ver 💕",
    "mandado a {channel}, lo que sea por ti 🤭",
    "pum, publicado en {channel} ✨",
)
SHARED_BUTTON = '✅ Compartido'
ALBUM_NOTE = 'lo compartimos en {channel} o le pongo blur? toca abajo 👇'   # 🔘 under an album: Share and Blur in one note
SHARE_ALREADY = (
    "ya lo compartiste, jeje 🤭",
    "ese ya lo publicaste 💕",
    "ya está en el canal ✨",
    "doble publicación? ya está compartido 💀",
    "ese ya lo compartí 😌",
    "ya lo mandé, cosita 🎀",
    "ese ya está compartido, caramelo (◡ ‿ ◡ .)",
    "eso ya lo hice (≧◡≦)",
    "ya está publicado, sin repetidos 💕",
    "lo tocaste dos veces, ya está compartido 🤭",
)
SHARE_EXPIRED = (
    "ese ya está muy viejito para compartirlo 🥺",
    "ya expiró 😭 no puedo compartir archivos viejos",
    "muy tarde para compartir ese, ya expiró (╥﹏╥)",
    "perdoncito, ese archivo ya es muy viejo para publicarlo 🫪",
    "se cerró la ventanita para compartir, mándalo otra vez si lo quieres publicar 💕",
    "ya se me olvidó ese archivo 💀 está muy viejo para compartirlo",
    "expiró, no puedo compartir archivos de hace siglos 🥺",
    "esa subida ya es muy vieja para compartirla 🎀",
    "muy tarde, cielito, ese archivo ya expiró 🥹",
    "no puedo compartir archivos antiquísimos~ descárgalo otra vez primero ✨",
)
SHARE_NOT_ALLOWED = (
    "solo el patrón puede compartir en el canal 🎀",
    "perdoncito, solo el patrón puede publicar ahí 🥺",
    "compartir en el canal es cosa del patrón, amix 💕",
    "tú no eres el patrón 🤭 no te puedo dejar compartir eso",
    "solo el patrón tiene poderes para publicar en el canal ✨",
    "para el canal solo le hago caso al patrón 😌",
    "no se puede, solo el patrón comparte en el canal 💀",
    "se necesitan poderes de patrón para compartir ahí 🥺",
    "ese botón es solo para el patrón, jeje 🤭",
    "solo el patrón puede publicar en el canal 💕",
)
SHARE_FAILED = (
    "no pude publicar ahí 😭 el patrón tiene que revisar mis permisos de admin en el canal",
    "falló al compartir 🥺 dile al patrón que revise si sigo de admin en el canal",
    "no pude publicar en el canal (╥﹏╥) el patrón tiene que revisar mis permisos de admin",
    "no me dejan publicar 💀 el patrón tiene que revisar mis permisos en el canal",
    "no se pudo compartir 🫪 dile al patrón que revise mis permisos de admin en el canal",
    "no pude publicar ahí 😭 el patrón tiene que revisar que sea admin del canal",
    "falló la publicación, a lo mejor al patrón se le olvidó hacerme admin? 🥺",
    "perdoncito, no lo pude compartir 💕 el patrón tiene que revisar mis permisos de admin",
    "no tengo permiso para publicar ahí 🥺 el patrón tiene que revisar mis permisos de admin",
    "se rompió lo de compartir 🤡 pídele al patrón que revise mis permisos de admin en el canal",
)
SHARE_NO_CHANNEL = (
    "no hay ningún canal conectado 🥺",
    "todavía no hay un canal conectado 💕",
    "no tengo dónde publicar, no hay canal conectado 🫪",
    "no hay canal configurado 😭",
    "no hay nada conectado, ningún canal para compartir 🥺",
    "no estoy conectada a ningún canal 🎀",
    "todavía no hay canal, perdoncito 💀",
    "no hay dónde compartir, no hay canal conectado ✨",
    "por ahora no hay ningún canal conectado 😌",
    "no puedo compartir, no hay canal conectado 💕",
)

SHORT_SITE = {"instagram": "Insta"}

# --- ⏹ parar y enviar / /livestop -------------------------------------------------------------------
STOPPING = "⏹ okii, parando~ te mando lo que alcancé a grabar 💕"
NO_RECORDING = "no estás grabando nada ahorita 🤭"
STOPPED_EMPTY = "paré antes de alcanzar a grabar algo 😭 perdoncito"

# 🚀 archivos grandes
TOO_BIG_EVEN_BIG = (
    "este pasa de 2 GB, muy grande hasta para mí 😭 prueba /trim para sacar solo un pedazo",
    "se pasa muchísimo de 2 GB (╥﹏╥) mándalo con /trim y te corto la parte que quieras",
)
WHATSAPP_BUTTON = "📱 WhatsApp?"
WHATSAPP_INFO = ("muy grande para verse en el chat de WhatsApp 🥺\n"
                 "📎 en WhatsApp toca Adjuntar → Documento y escoge el video. "
                 "tus amigos lo descargan y ya se puede ver ✨")

# 🔄 /update mientras tu link espera en la fila
UPDATING = "🔄 me estoy arreglando un momentito~ tu link está a salvo, ahorita vuelvo 💕"

# 📲 modo inline ("@pochi <link>" en cualquier chat)
INLINE_HINT = "pega un link después de mi nombre 🔗"
INLINE_PRIVATE = "🔒 pochi es privada, solo la pueden usar sus amigos"
INLINE_VIDEO_TITLE = "🎬 mandar este video"
INLINE_VIDEO_DESC = "tócalo para publicarlo aquí, lo saco ahorita ✨"
INLINE_CACHED_DESC = "ya lo tengo, sale al instante 💨"
INLINE_AUDIO_TITLE = "🎧 solo el sonido"
INLINE_AUDIO_DESC = "como MP3"
INLINE_EXPIRED = "⌛ ese ya está muy viejito, inténtalo otra vez 🥺"

# 🕵️‍♀️ blur por video
BLURRED = "borroso 🕵️‍♀️ no se vale espiar"
UNBLURRED = "ya sin blur 👀"
BLUR_TOO_LATE = "ya es muy tarde para ponerle blur a este 🥺"
BLUR_ALBUM = "🕵️‍♀️ le pongo blur a este álbum? toca abajo"

# --- /status --------------------------------------------------------------------------------------
STATUS_TITLE = "📋 qué está pasando"
STATUS_QUEUE = "⏳ {queued} esperando · {running} en proceso"
STATUS_MINE = "🎀 tus cositas:"
STATUS_MINE_NONE = "🎀 tus cositas: nada, mándame un link 🥺"
STATUS_QUEUED = "en la fila"
STATUS_RUNNING = "en eso"
STATUS_IG_OK = "📸 insta: todo bien · {used}/{budget} hoy"
STATUS_IG_COOKIES = "📸 insta: en pausa, el patrón me debe cookies nuevas 🍪"
STATUS_IG_COOLING = "📸 insta: tomando aire 🫠\n  hasta las {time} · {used}/{budget} hoy"
STATUS_IG_BUDGET = "📸 insta: listo por hoy 💅\n  vuelve a las {time} · {used}/{budget} hoy"
STATUS_UPTIME = "⏱️ despierta desde hace {h}h {m}m"
STATUS_TOOLS = "🔧 mis herramientas:"

# --- /info (/stats) -------------------------------------------------------------------------------
INFO_TITLE = "📊 <b>tus estadísticas</b>"
INFO_TITLE_WHO = "📊 <b>las estadísticas de {who}</b>"
INFO_ROLE = "👤 <b>eres:</b> {role}"
INFO_ROLE_WHO = "👤 <b>es:</b> {role}"
INFO_BOSS = "el patrón 👑"
INFO_FRIEND = "mi bestie 💕"
INFO_FIRST = "🕓 <b>nos conocimos:</b> {when}"
INFO_LAST = "🕒 <b>última vez:</b> {when}"
INFO_DOWNLOADS = "📦 <b>descargas:</b> {n}"
INFO_VIDEOS = "🎞️ <b>videos:</b> {n}"
INFO_IMAGES = "🖼️ <b>fotos:</b> {n}"
INFO_BYTES = "💾 <b>en total:</b> {size}"
INFO_TOP = "🌟 <b>tus favoritas:</b>"
INFO_NONE = "nada todavía, mándame un link 🥺"
INFO_NEVER = "todavía no"

# --- preguntas frecuentes (bot/faq.py reconoce la pregunta) ----------------------------------------
FAQ_TIKTOK_MUSIC = "🎵 los carruseles de fotos de tiktok llegan sin la canción, a menos que escojas 🔗 Coleccionista en /settings (o la actives en 🛠️ una por una)~ y ya llega también ✨"
FAQ_TORRENTS = "🏴\u200d☠️ mándame un link magnet y lo saco por Seedr, así tu casa queda escondida~ cuando termina te enseño los archivos para que escojas 💕 (si el patrón activó los torrents para todos)"
FAQ_SUBTITLES = "💬 las pelis de torrent traen un botón de Buscar subtítulos (escoge tu idioma en /settings)~ tienes tu propio .srt? mándalo como respuesta al video con /subs como texto y te los quemo ✨ desfasados? /subs +2 o /subs -1 💕"
FAQ_WHATSAPP = "📱 whatsapp no reproduce videos grandes en el chat~ en whatsapp toca 📎 Adjuntar → Documento y escoge el video. tus amigos lo descargan y ya se puede ver 💕"
FAQ_INSTAGRAM = "📸 instagram se enoja si descargo muy rápido, así que el patrón pone un límite diario y yo voy espaciando los links~ /status te dice cuántos quedan hoy 💕"
FAQ_DELETE_LINK = "sipi!! en /settings, 🧼 Limpio borra tu link cuando llega el video (así viene de inicio) y 🔗 Coleccionista lo guarda en el texto del video 💕 si una descarga falla, tu link espera dentro de mi nota para que lo intentes otra vez"
FAQ_PRIVACY = "🔒 nunca guardo tus links, solo de qué página eran, para las estadísticas~ los archivos se borran de la Pi en cuanto se mandan 💕"
FAQ_BLUR = "🌫️ escoge 🕵️ Privado en /settings y todo llega borroso~ o elige el blur una por una: nunca, siempre, o un botón de Blur debajo de cada descarga por 1 minuto 💕"
FAQ_MILESTONES = "🎉 las celebraciones son fiestecitas cuando llegas a 10, 50, 100, 250, 500, 1,000 descargas y más~ las apagas en /settings → 🛠️ una por una si quieres 💖"
FAQ_CONCIERGE = "🎩 el concierge es mi voz tranquila y elegante~ la misma yo, pero formal. cámbiala en /settings → 🛠️ una por una ✨"
FAQ_INLINE = "✨ en cualquier chat escribe @ y mi nombre, un espacio, y pega un link~ escoges lo que quieres y lo publico ahí mismo 💕"
FAQ_SHARE = "📢 si el patrón conectó un canal, sale un botón de Compartir debajo de tus descargas por 30 segundos~ lo tocas y publico el mismo video ahí, sin volver a descargarlo ✨"
FAQ_LIVE = "🔴 /live + el link de un stream y grabo hasta 3:30 (45 min con archivos grandes)~ quieres menos? /live link 1:00. ya terminó? toca Parar y enviar (o /livestop) 💕"
FAQ_TRIM = "✂️ pon /trim 0:10-0:45 en el texto del video (o respóndele con eso) y te corto esa parte rápido~ lo quieres perfecto? /trim exact 0:10-0:45 ✨ videos de hasta {edit}"
FAQ_CONVERT = "🔄 manda el video con /convert como texto (o respóndele /convert) y lo dejo como mp4 normal que se ve en todos lados~ hasta {edit} 💕"
FAQ_AUDIO = "🎧 /audio + un link te da solo el sonido en mp3~ o responde /audio a un video que ya tengas ✨"
FAQ_BIG = "📏 puedo mandar videos de hasta {send}~ si uno pesa mucho, escojo una calidad más bajita o lo encojo para que quepa (puede tardar unos minutos) 💕"
FAQ_PHOTOS = "🖼️ sipi!! manda el link de una publicación y saco todas sus fotos y videos, álbumes también~ 💕"
FAQ_STATS = "📊 manda /info para ver tus estadísticas~ cuántas cosas has descargado y más ✨"
FAQ_VANISH = "🧹 mis respuestas y tus comandos se borran después de un minuto para que el chat quede ordenadito~ tus descargas se quedan para siempre 💕"
FAQ_QUEUE = "⏳ manda /status para ver la fila~ los videos grandes tardan más porque los encojo, y los links de instagram esperan su turno para cuidar la cuenta 💕"
FAQ_FAILED = "💔 a veces una publicación es privada, la borraron o necesita una sesión que no tengo~ intenta en un ratito, y si sigue fallando, avísale al patrón 🥺"
FAQ_SITES = "🔗 tiktok, instagram (posts, reels, historias), x, reddit, youtube, facebook, clips de twitch, 4chan y muchos más~ solo manda el link y lo intento 💕"
FAQ_SETTINGS = "⚙️ manda /settings y escoge una vibra: Limpio, Coleccionista o 🕵️ Privado~ o elige las cosas una por una 💖"
FAQ_ABOUT = "💖 soy pochi!! mándame un link y te traigo el video o las fotos aquí mismo~ también corto, convierto, saco audio y grabo lives. toca /help para todo lo demás ✨"

# --- botones y respuestas cortitas debajo de las descargas (iguales en las dos voces) ---------------
BLUR_BUTTON = "🕵️‍♀️ Blur"
AUDIO_BUTTON = "🎧 Solo el audio"
AUDIO_ALREADY = "🎧 Ya estoy en eso."
AUDIO_GETTING = "🎧 Sacando el audio…"
NOT_YOURS = "Ese video no es tuyo."
STOP_BUTTON = "⏹ Parar y enviar"
SUBS_BUTTON = "💬 Buscar subtítulos"
SUBS_PICK = "💬 Buscar subtítulos para:"
SUBS_OLD_BUTTON = "Ese botón ya es muy viejito, perdón."
SUBS_ALREADY = "💬 Ya estoy en eso."
SUBS_NOT_CONNECTED = "OpenSubtitles todavía no está conectado. Patrón: manda /opensubs para conectarlo."
SUBS_LOOKING = "💬 Buscando subtítulos en {lang}…"
SUBS_NONE = "💬 No encontré subtítulos en {lang} para este. Si tienes el archivo, mándalo con /subs."
SUBS_NONE_SHORT = "No encontré subtítulos en {lang}"
SUBS_FAILED_SHORT = "No pude conseguir subtítulos"
SUBS_FOUND = "💬 Encontré subtítulos en {lang}{exact}{left}, preparándolos…"
SUBS_FOUND_SHORT = "Encontré subtítulos en {lang}"
SUBS_EXACT = " (hechos para este mismo video)"
SUBS_LEFT = " · quedan {n} hoy"
SUBS_LANGS = {"en": "inglés", "es": "español", "pt": "portugués"}

# --- los botones de /help --------------------------------------------------------------------------
HELP_TOPICS = [[("🔗 Links", "links"), ("✂️ Editar videos", "edit")], [("💬 Subtítulos", "subs"), ("🏴‍☠️ Torrents", "torrents")],
               [("🎀 Tus cositas", "you")]]
BACK = "‹ Atrás"

# --- su perfil de Telegram y el menú "/" -----------------------------------------------------------
BOT_SHORT_DESCRIPTION = "tu bot favorita para bajar videos 🎀 manda un link de tiktok, insta, x, reddit, youtube y más y te lo traigo~"
BOT_DESCRIPTION = ("holiii, soy pochi! 💕\n"
                   "mándame un link y te saco el video o las fotos ✨\n"
                   "funciono con tiktok, instagram, x, reddit, youtube, facebook y muchos más.\n"
                   "psst… soy un bot privado, solo los besties del patrón me pueden usar 🎀")
MENU_COMMANDS = [
    ("start", "saluda a pochi 💕"),
    ("help", "lo que sé hacer, por tema ✨"),
    ("settings", "tus opciones 🎀"),
    ("info", "tus estadísticas 📊"),
    ("status", "qué tan larga está la fila ⏳"),
    ("audio", "solo el sonido, en mp3 🎧"),
    ("live", "grabar un stream en vivo 🔴"),
    ("trim", "cortar un video ✂️"),
    ("convert", "convertir un video a mp4 🎬"),
    ("subs", "ponerle subtítulos a un video 💬"),
]

# --- 🏴‍☠️ torrents (the picker and its updates; plain words) ------------------------------------
TORRENT = {
    'not_connected': '🏴\u200d☠️ Seedr todavía no está conectado. Manda /seedr para ver cómo (una sola vez, con un token de la página de Seedr).',
    'picker_pre': '¿Qué te traigo? Estás escogiendo antes de descargar, así que solo los archivos marcados usan espacio de Seedr.\nToca los archivos para marcarlos.',
    'picker_ready': 'Listo en Seedr ✅ ¿Qué te mando?\nToca los archivos para marcarlos.',
    'picker_zips': '📦 Los zips (y rar/7z) se descomprimen: te mando los videos de adentro.',
    'picker_auto_subs': '💬 Marqué subtítulos en {lang} para {n} video(s).',
    'picker_subs': '💬 Los subtítulos marcados van con su video: incrustados, o como archivo (/settings → una por una → 💬 Subtítulos).',
    'picker_showing': '(mostrando {shown} de {total} archivos)',
    'just_videos': '🎬 Solo los videos',
    'get_selected': '📥 Traer los marcados ({n} · {size})',
    'send_selected': '📥 Mandar los marcados ({n})',
    'cancel': '🗑 Cancelar',
    'sending_files': 'Mandando {n} archivo(s)… ⏳',
    'too_big_all': 'Todo lo que trae es demasiado grande para Telegram, así que lo borré de Seedr.',
    'too_big_whole': 'Este torrent pesa {whole} en total, y a tu Seedr le quedan {free} libres.\nSeedr siempre toma el torrent completo, aunque escojas menos archivos, así que no cabe.\n💡 Busca uno más pequeño (un solo episodio en vez de la temporada), o más espacio en Seedr.',
    'got_it_seedr': 'Entendido, se lo mando a Seedr…',
    'got_it_cached': 'Entendido, estos ya los tengo, te los mando ahora…',
    'have_it': 'Este ya lo tengo, te lo mando ahora…',
    'cancelled': 'Cancelado.',
    'cancelled_deleted': 'Cancelado, y borrado de Seedr.',
    'too_many': '🏴\u200d☠️ Ya tienes {n} torrents en la fila. Manda este cuando termine alguno.',
    'looking_inside': 'Revisando qué trae el torrent…',
    'to_seedr': 'Mandándolo a Seedr…',
    'line_pos': '#{pos} en la fila de torrents (aquí te voy avisando)',
    'waiting_space': 'Esperando espacio en Seedr (todavía hay otro torrent ahí). Lo mando en cuanto haya lugar.',
    'at_seedr_start': 'En Seedr: empezando… (aquí te voy avisando)',
    'at_seedr_pct': 'En Seedr: {pct}%',
    'nothing_ticked': 'No marcaste nada, así que lo dejé ir.',
    'nothing_ticked_deleted': 'No marcaste nada, así que lo borré de Seedr.',
    'seedr_failed': 'Seedr no lo pudo descargar ({why}).',
    'stuck': 'Se quedó en {pct}% por 3 horas (poca gente compartiéndolo), así que lo quité de Seedr.',
    'dropped': 'Seedr lo soltó (lo quitaron ahí, o el link estaba mal).',
    'tick_first': 'Marca al menos un archivo primero.',
    'getting_them': 'Ya voy por ellos.',
    'sending_videos': 'Mandando los videos',
    'sending_short': 'Mandando.',
    'cancelled_short': 'Cancelado',
    'old_button': 'Ese botón ya es viejito.',
}
TIME_ABOUT_MIN = "unos {m} min"
TIME_ABOUT_H = "como {h} h"
TIME_ABOUT_HM = "como {h} h {m} min"
LOOKING = "🔎 Buscando…"
OLD_BUTTON = "Ese botón ya es muy viejito, perdón."

# 🟧 la fila de Reddit (nunca mencionar una pausa ni un bloqueo)
QUEUED_LATER = (
    "guardé tu link de Reddit, te lo mando como a las {time} ✨ (#{pos})",
    "#{pos} en la fila, tu link de Reddit llega como a las {time} 💕",
    "listo 🫶 tu link de Reddit está en el #{pos}, te lo mando ~{time}",
    "tu link de Reddit está a salvo conmigo (#{pos}) ⋆˙⟡ llega ~{time}",
    "anotado, lindura 📝 #{pos} en la fila, llega como a las {time}",
    "link de Reddit asegurado en el #{pos} 🔒 nos vemos ~{time} (˶ᵔ ᵕ ᵔ˶)",
    "va en el #{pos} y es tuyo como a las {time} 💅",
    "te guardo tu link de Reddit en el #{pos}, sale como a las {time} 🎀",
    "modo paciencia 🧘‍♀️ #{pos} en la fila, lo tengo ~{time}",
    "tu link de Reddit está en mi filita, #{pos}, llega ~{time} ε(´｡•᎑•`)っ 💕",
)
ALREADY_IN_LINE = (
    "ese ya está en la fila 💕 no hace falta mandarlo otra vez",
    "ese ya lo tengo guardado ✨ ya viene, te lo prometo",
    "ya lo tengo, corazón 🫶 mandarlo dos veces no lo hace más rápido",
    "ese link ya está en mi fila (˶ᵔ ᵕ ᵔ˶) tranqui",
    "ese ya lo guardé 📝 va en camino",
    "sí, ese ya está en la fila 💅 no se me olvidó",
    "mismo link, mismo lugar 🫶 todavía viene",
    "te entendí a la primera, lindura 💕 ya está en la fila",
    "ese ya está guardadito conmigo ⋆˙⟡ espera un poquito",
    "ya estoy en eso 🔒 reenviarlo no salta la fila",
)
REDDIT_LINE_FULL = (
    "ya tienes 3 links de Reddit esperando 😭 deja que lleguen primero",
    "tu fila de Reddit está llena (3) 🫠 manda más cuando lleguen esos",
    "ya hay 3 links de Reddit esperando por ti 💕 uno a la vez",
    "espera, lindura, tienes 3 de Reddit en la fila 🧘‍♀️ primero esos",
    "fila de Reddit llena para ti (3 esperando) 😭 intenta cuando lleguen",
    "ya son 3 links de Reddit esperando 💅 déjame ponerme al día",
    "no hay más espacio en tu fila de Reddit (3) 🎀 pronto sí",
    "ya guardé 3 links de Reddit 🫶 manda este cuando lleguen",
    "tus lugares de Reddit están llenos (3) (╥﹏╥) después de esos, soy toda tuya",
    "máximo 3 links de Reddit esperando, corazón 💕 los otros ya vienen",
)

# 🎁 Pochi Wrapped (25 de diciembre)
WRAPPED_TITLE = "Tu {year} con Pochi"
WRAPPED_DOWNLOADS = "cositas que te conseguí"
WRAPPED_VIDEOS = "videos"
WRAPPED_PHOTOS = "fotos"
WRAPPED_SITES = "tus lugares favoritos"
WRAPPED_DAYS = "días juntos"
WRAPPED_STREAK = "días seguidos, tu mejor racha"
WRAPPED_FOOTER = "gracias por este año, te quiero"
WRAPPED_CAPTION = (
    "feliz navidad, lindura 🎄💕 aquí está tu año conmigo, gracias por cada link",
    "llegó tu wrapped ✨ mira todo lo que hicimos juntos 🫶",
    "un año entero de nosotros 🥹🎁 mira todo lo que guardamos",
    "jo jo jo 🎅 te hice algo, es tu año conmigo 💕",
    "salió tu pochi wrapped 💅 sácale captura y presúmelo",
    "conté todo para ti (˶ᵔ ᵕ ᵔ˶) feliz navidad 🎄",
    "así fuimos este año 🫶 gracias por tenerme ocupada, corazón",
    "un regalito de navidad de mí para ti 🎁 tu año en números ✨",
    "este año fue lindo gracias a ti 💕 aquí está la prueba",
    "feliz navidad, corazón 🎄 ya quiero ver qué guardamos el otro año ε(´｡•᎑•`)っ 💕",
)
WRAPPED_OPT_OUT = "🙈 No me mandes esto"
WRAPPED_OPTED_OUT = "vale, el otro año no te mando wrapped 🙈 igual te quiero"

ZAF_TABLE = ("🃏 mesa lista, patrón\n\ncódigo: {code}\n👉 {link}\n\n"
             "entra tú primero para que la mesa sea tuya, y luego pásales el link 💕")
ZAF_UPDATING = "🃏 actualizando zafarrancho… barajando las cartas, un momento ⏳"
ZAF_UPDATED = "🃏 zafarrancho está al día y funcionando, patrón 💕\n\n{changes}"
ZAF_SAME = "🃏 zafarrancho ya tiene lo más nuevo ✨ no hay nada que hacer"
ZAF_LOSES = ("🃏 ¡espera, patrón! esta versión cambia las cartas o las reglas 🥺\n\n"
             "partidas que se perderían: {n}\n¿actualizo de todos modos?")
ZAF_YES = "✅ sí, actualizar"
ZAF_NO = "✋ mejor después"
ZAF_KEPT = "🃏 okay, no toqué nada 💕"
ZAF_BY_HAND = "🃏 esta vez hay que hacerlo en la Pi, patrón. {why}\n\ncorre:\n{command}"
ZAF_FIRST_BY_HAND = ("🃏 el juego todavía no sabe actualizarse desde aquí 🥺 solo por esta vez, en la Pi:\n\n"
                     "{command}\n\ndespués de eso, yo me encargo 💕")
ZAF_FAILED = "⚠️ zafarrancho no se quiso actualizar 😭 {why}"
ZAF_UNSURE = ("⚠️ no sé si zafarrancho se actualizó 🤔 abre el juego para revisar, "
              "y si no abre, en la Pi:\n\n{command}")
ZAF_BUSY = "🃏 ya estoy en eso, patrón, un momento ⏳"


IG_RESTING = (
    'instagram quiere que inicie sesión para esta, pero mi cuenta está en un día de spa 🧖\u200d♀️ ¿lo intentas mañana?',
    'esta publicación necesita mi cuenta de insta y está durmiendo 😴 mándala de nuevo mañana, lindura',
    'insta dice que solo con sesión iniciada 🔒 mi cuenta está descansando, así que prueba más tarde 💕',
    'la bajaría, pero insta quiere mi cuenta y la estoy dejando descansar (╥﹏╥) ¿mañana, tesorito?',
    'insta se puso exigente y quiere mi cuenta 😮‍💨 está de vacaciones, así que prueba luego, bestie',
    'esta está detrás del inicio de sesión de insta y mi cuenta descansa hoy 🍵 ¿la reenvías mañana?',
    'no puedo verla sin iniciar sesión, y mi cuenta necesita un respiro 🥺 inténtalo más tarde',
    'insta pide mi cuenta para esta, pero está en su siesta de belleza 💤 ¿más tarde, cielito?',
    'muro de inicio de sesión 🧱 y mi cuenta de insta está descansando, así que esta espera. prueba mañana 💕',
    'mi cuenta de insta está libre por un rato 🏖️ y esta publicación la necesita. mándala más tarde, corazón',
)

STATUS_IG_PAUSED = "⏸️ mi cuenta de insta descansa\n  (lo público sí funciona)"
ZAF_NOT_INSTALLED = "🃏 no encuentro zafarrancho en esta Pi 🥺 instálalo primero con su instalar.sh"
ZAF_NOT_RUNNING = "🃏 el juego está dormido 😴 despiértalo en la Pi:\n\n{command}"
ZAF_OLD_GAME = "🃏 el juego todavía no sabe hacerme mesas. actualízalo primero: /zafarrancho update"
ZAF_BAD_KEY = "🃏 al juego no le gustó mi clave para crear mesas 🥺 revisa datos/clave.txt en la Pi"
ZAF_SAID_NO = "🃏 el juego dijo que no {why}😭 ¿lo intentamos en un minuto?"
ZAF_NO_ADDRESS = ("🃏 la mesa {code} está lista, pero no encuentro la dirección ts.net de la Pi 🥺 "
                  "mándamela una vez, así:\n/zafarrancho https://pi.tailnet.ts.net")
ZAF_BAD_ADDRESS = "🃏 mmm, eso no parece una dirección 🤔 así: /zafarrancho https://pi.tailnet.ts.net"
ZAF_SAVED = "🃏 guardado 💕 manda /zafarrancho cuando quieras una mesa"
ZAF_GAMES = ("🃏 aquí están tus partidas, patrón 💕 ({n})\n\nsin nombres ni chat, solo las jugadas. "
             "dale este archivo a Claude para que los bots aprendan ✨")
ZAF_NO_GAMES = "🃏 todavía no hay partidas guardadas 🥺 jueguen una y me las pides otra vez"
ZAF_OLD_FOR_GAMES = "🃏 el juego todavía no sabe darme las partidas. actualízalo primero: /zafarrancho update"
ZAF_GAMES_TOO_BIG = "🃏 son tantas partidas que no caben en telegram 😭 bájalas en la página Partidas del juego"
ZAF_GAMES_PRIVATE = "🃏 pídeme eso en nuestro chat privado 🤫"

STATUS_IG_STRANGER_ON = "🔓 sin cuenta: lo intento"
STATUS_IG_STRANGER_REST = "🔓 sin cuenta: en pausa\n  hasta las {time} (solo cuenta)"
