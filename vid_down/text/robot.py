"""Pochi-Bot: a sci-fi robot terminal. Same names and {placeholders} as pochi.py.
Line pools written with Gemini; every line still says the real meaning after the jargon."""
from __future__ import annotations

QUEUED = (
    "[QUEUE #{pos}] Calibrating quantum flux capacitors. Standby.",
    "INDEX #{pos}: Defragmenting tachyon manifolds in RAM.",
    "SLOT #{pos} ASSIGNED. Stabilizing antimatter cooling loops.",
    "QUEUE #{pos}: Recalibrating sub-spatial buffer arrays.",
    "HOLDING AT #{pos}. Aligning positronic neural pathways.",
    "BUFFER #{pos}: Purging dark-matter cache from memory banks.",
    "PROCESS #{pos} IN LINE. Harmonizing hyper-thread frequencies.",
    "STANDBY (#{pos}). Re-polarizing silicon crystal matrices.",
    "SLOT #{pos}: Awaiting clearance from orbital mainframe.",
    "QUEUED AT #{pos}. Synchronizing atomic clock harmonics.",
)

QUEUED_IG_AT = (
    "#{pos} IN QUEUE. Instagram warp-field collapses at {time}.",
    "SLOT #{pos}: Link stored in cryo-stasis until ~{time}.",
    "DELAYED (#{pos}). Re-aligning Instagram satellite array at {time}.",
    "BUFFER #{pos}: Instagram plasma shields drop around {time}.",
    "HOLDING AT #{pos}. Quantum tunnel to Instagram opens {time}.",
    "QUEUE #{pos}: Link suspended in zero-G cache until {time}.",
    "THROTTLED (#{pos}). Instagram temporal rift clears ~{time}.",
    "TASK #{pos} DEFERRED. Re-engaging Instagram ion drive at {time}.",
    "STORED AT #{pos}. Instagram firewall entropy decays by {time}.",
    "STANDBY (#{pos}). Recalibrating Instagram laser uplink at {time}.",
)

QUEUED_EXACT = (
    "#{pos} IN QUEUE. Firing sub-atomic laser scalpels for cut.",
    "SLOT #{pos}: Splitting video frames at the Planck length.",
    "QUEUED AT #{pos}. Computing relativistic timestamp vectors.",
    "BUFFER #{pos}: Isolating keyframes via electron microscopy.",
    "HOLDING (#{pos}). Precision molecular frame splicing active.",
    "TASK #{pos}: Triangulating chronon particles for exact cut.",
    "QUEUE #{pos}: Calibrating femtosecond optical shears.",
    "STANDBY (#{pos}). Dissecting bitstream with plasma precision.",
    "SLOT #{pos} LOCKED. Calculating multidimensional cut matrix.",
    "PROCESS #{pos}: Executing surgical photon-level frame trim.",
)

DOWNLOADING = (
    "ENGAGING TRACTOR BEAM: Extracting raw photons from server.",
    "SIPHONING DATA: Rerouting submarine fiber-optic currents.",
    "01000100 01001100 — Harvesting stray neutrinos into MP4.",
    "TELEPORTING BYTES: Reassembling packets from the ether.",
    "DOWNLOAD_START: Bending local gravity to pull media stream.",
    "INJECTING NANO-BOTS into remote host to retrieve payload.",
    "ABSORBING TELEMETRY: Converting dark energy into video.",
    "RETRIEVAL_ROUTINE: Collapsing wave-function of target URL.",
    "EXTRACTING: Mining compressed binary ore from mainframe.",
    "DATA INGESTION: Pulling bits through wormhole aperture.",
)

PROCESSING = (
    "RECOMPILING: Re-ordering quarks into playable pixels.",
    "TRANSCODING: Injecting synthetic stereo harmonics into audio.",
    "MUXING: Welding temporal dimensions of video and sound.",
    "POST_PROCESS: Polishing photons with ultrasonic buffers.",
    "CALIBRATING: Adjusting chromatic aberration on flux grid.",
    "ASSEMBLING: Fusing raw isotopes into stable MP4 container.",
    "EXECUTING: Untangling quantum-entangled video codecs.",
    "FORMATTING: Bombarding bitstream with stabilizing ions.",
    "SYSTEM: Aligning frame polarity for universal playback.",
    "REPACKAGING: Crystallizing liquid data into binary solid.",
)

COMPRESSING = (
    "ACTIVATING GRAVITY WELL: Crushing file mass below 50 MB.",
    "COMPRESSING: Folding video dimensions into 4D hypercube.",
    "SHRINKING MASS: Extracting excess dark matter from pixels.",
    "HYDRAULIC PRESS ENGAGED: Condensing megabytes to sub-50 MB.",
    "REDUCING FOOTPRINT: Compressing atoms between video frames.",
    "SIZE_LIMIT_TRIGGERED: Applying black-hole density to file.",
    "DOWNSCALING: Squeezing heavy telemetry through micro-sieve.",
    "HIGH CPU LOAD: Vaporizing redundant binary molecules.",
    "CRUNCHING DATA: Compacting payload via cold-fusion press.",
    "BITRATE_REDUCE: Collapsing oversized media into singularity.",
)

SENDING = (
    "LAUNCHING PAYLOAD: Firing binary cannon toward user chat.",
    "TRANSMISSION ACTIVE: Beaming crystallized data via laser.",
    "DISPATCHING: Teleporting compiled file to local terminal.",
    "DELIVERING OUTPUT: Ejecting media pod into Telegram orbit.",
    "UPLOAD_START: Pushing sub-atomic packets across network.",
    "TRANSFER_ACTIVE: Re-materializing file on your screen.",
    "MISSION_OK: Launching data capsule through fiber tubes.",
    "SENDING DATA PACKET: Trajectory locked on your device.",
    "FINALIZING: Streaming hyper-compressed photons to client.",
    "PAYLOAD READY: Dropping orbital media crate into chat.",
)

WORKING = (
    "BUSY: Recalibrating internal gyroscope and logic gates.",
    "CPU ACTIVE: Simulating 14 million possible bitstreams.",
    "COMPUTING: Balancing thermonuclear cooling rods in RAM.",
    "SYSTEM_STATE: Defragmenting multidimensional arrays.",
    "OPERATIONAL: Filtering cosmic background radiation from data.",
    "EXECUTING DIRECTIVE: Overclocking positron transistors.",
    "PROCESSING REQUEST: Solving differential frame equations.",
    "RUNNING DIAGNOSTICS: Oiling mechanical relays in cloud.",
    "THREAD ACTIVE: Harmonizing phase-variance in memory core.",
    "WORKING: Converting raw electricity into pure logic.",
)

RECORDING = (
    "🔴 REC_ACTIVE: Trapping live photons in magnetic bottle.",
    "🔴 STREAM_DUMP: Siphoning real-time broadcast telemetry.",
    "🔴 CAPTURE_MODE: Freezing live stream into binary amber.",
    "🔴 RECORDING: Intercepting orbital broadcast waves (3:30).",
    "🔴 SENSOR_LOCK: Archiving live dimensional broadcast.",
    "🔴 INGESTING LIVE STREAM: Harvesting real-time electrons.",
    "🔴 LIVE_CAPTURE: Recording continuous temporal stream.",
    "🔴 BUFFERING LIVE FEED: Etching stream onto silicon disk.",
    "🔴 TAPING BROADCAST: Optical sensors locked on live feed.",
    "🔴 REC_ON: Capturing live transmission in stasis field.",
)

RESUMED = (
    "REBOOT COMPLETE: Re-igniting fusion core, resuming job.",
    "POWER RESTORED: Pulling target link out of cryo-stasis.",
    "SYSTEM_RECOVERY: Re-establishing quantum link to URL.",
    "BOOT_OK: Resuming interrupted teleportation sequence.",
    "STATE_RESTORED: Re-attaching tractor beam to media file.",
    "ONLINE: Recovering lost telemetry from black-box memory.",
    "RESTART DETECTED: Re-engaging antimatter download drive.",
    "MEMORY RECOVERED: Unfreezing suspended bitstream.",
    "SYSTEM_UP: Re-aligning laser optics on previous target.",
    "RECOVERY_MODE: Restarting interrupted photon extraction.",
)

UNSUPPORTED = (
    "PROTOCOL_ERROR: Domain operates outside known dimensional frequencies.",
    "INCOMPATIBLE_MATRIX: Pochi-Bot lacks quantum decoders for this URL.",
    "NAV_FAILURE: Target coordinates lie beyond supported network space.",
    "UNSUPPORTED_HOST: Optical sensors cannot parse this website architecture.",
    "SYSTEM_REJECT: No translation algorithms exist for this remote server.",
    "OUT_OF_BOUNDS: URL belongs to an uncharted digital sector. Send valid link.",
    "PARSER_EXCEPTION: Remote host emits unreadable alien telemetry.",
    "ACCESS_DENIED: Pochi-Core is not calibrated for this web domain.",
    "UNKNOWN_PROTOCOL: Cannot establish tractor beam with this platform.",
    "INVALID_VECTOR: Website structure incompatible with extraction drive.",
)

NOT_FOUND = (
    "NULL_POINTER: Target media has evaporated from the space-time continuum (deleted or private).",
    "SENSOR_BLIND: Post is either behind a cloaking shield or deleted.",
    "404_ANOMALY: Zero photons detected at target coordinates. Private or gone.",
    "DATA_VOID: Requested post was vaporized or locked behind private firewall.",
    "SCAN_EMPTY: Target URL resolves to vacuum. Check if deleted or private.",
    "CLOAK_DETECTED: Cannot penetrate private permissions or missing post.",
    "ENTROPY_COMPLETE: Media no longer exists or is restricted from orbit.",
    "TARGET_LOST: Post erased from server memory or shielded as private.",
    "NO_TELEMETRY: Target either vanished into a black hole or is private.",
    "SCAN_FAILED: Remote host reports post is deleted or access-restricted.",
)

TIMED_OUT = (
    "TIMEOUT_ABORT: {mins} minutes elapsed; temporal loop collapsed. Retry later.",
    "CYCLE_LIMIT: {mins} mins wasted waiting for remote quarks to align. Retry later.",
    "REACTOR_DRAIN: Aborted after {mins} minutes of zero server response. Retry.",
    "STASIS_EXCEEDED: {mins} mins elapsed; disengaging tractor beam. Try again later.",
    "CHRONO_FAULT: Target server stalled for {mins} minutes. Operation scrubbed.",
    "TIMEOUT_{mins}M: Remote host frozen in time for {mins} mins. Re-attempt later.",
    "ENERGY_CONSERVATION: Terminated after {mins} minutes of dead air. Retry later.",
    "ORBIT_DECAY: {mins} minutes elapsed without packet reception. Try again later.",
    "BUFFER_STALL: {mins} mins passed; remote mainframe unresponsive. Retry later.",
    "ABORT_{mins}M: Waiting threshold breached. Re-initialize download later.",
)

DOWNLOAD_FAILED = (
    "TRANSFER_CORRUPT: Cosmic ray flipped a bit mid-download. Retry URL.",
    "EXTRACTION_FAULT: Tractor beam destabilized during transfer. Try again.",
    "PACKET_LOSS: Unknown turbulence severed data stream. Re-submit link.",
    "DOWNLOAD_ABORTED: Quantum tunnel collapsed unexpectedly. Retry operation.",
    "STREAM_FRACTURE: Bitstream shattered during ingestion. Send link again.",
    "SYSTEM_GLITCH: Unidentified anomaly interrupted extraction. Retry.",
    "CONDUIT_FAILURE: Remote server dropped connection mid-transfer. Try again.",
    "TELEMETRY_ERROR: Data packets failed integrity check. Re-attempt URL.",
    "INGESTION_HALTED: Spontaneous entropy spike killed download. Retry.",
    "LINK_SEVERED: Extraction terminated by unknown interference. Try again.",
)

TOO_BIG = (
    "MASS_OVERLOAD: File exceeds Telegram's {limit} MB gravitational limit.",
    "CARGO_BREACH: Payload density surpasses {limit} MB upload threshold.",
    "VOLUME_EXCEEDED: Telegram firewall blocks transmissions over {limit} MB.",
    "STRUCTURAL_LIMIT: File mass violates {limit} MB transport cap.",
    "SIZE_EXCEPTION: Cannot beam payloads heavier than {limit} MB to chat.",
    "OVERWEIGHT_DATA: Target exceeds {limit} MB maximum container capacity.",
    "UPLOAD_DENIED: File footprint breaches {limit} MB Telegram ceiling.",
    "DENSITY_ALERT: Payload must remain under {limit} MB for transmission.",
    "CAP_EXCEEDED: Telegram orbital relay rejects files above {limit} MB.",
    "THRESHOLD_ERROR: Compiled binary surpasses {limit} MB upload limit.",
)

TOO_BIG_TO_DOWNLOAD = (
    "SINGULARITY_WARNING: File exceeds {size}; extraction would collapse RAM.",
    "MASS_CRITICAL: Target over {size} surpasses maximum tractor beam load.",
    "DOWNLOAD_ABORT: File volume exceeds {size} hard storage ceiling.",
    "LEVIATHAN_DATA: Cannot ingest payloads larger than {size}.",
    "BUFFER_OVERFLOW_RISK: Target surpasses {size} extraction limit.",
    "STORAGE_CAP: Pochi-Bot refuses files exceeding {size} mass threshold.",
    "GRAVITY_ALERT: Payload over {size} is too massive to pull from orbit.",
    "LIMIT_BREACH: Target size exceeds {size} maximum ingestion parameter.",
    "SYSTEM_PROTECT: Aborting download; file is larger than {size}.",
    "TOO_MASSIVE: Extraction drive cannot handle payloads over {size}.",
)

TOO_LONG_EVEN_COMPRESSED = (
    "COMPRESSION_LIMIT: Even at sub-atomic density, video exceeds 50 MB.",
    "HYDRAULICS_MAXED: Video runtime too long to fit inside 50 MB cap.",
    "DENSITY_FAILURE: Collapsed all pixels and still over 50 MB; too long.",
    "RUNTIME_OVERFLOW: Duration exceeds maximum 50 MB compression physics.",
    "CANNOT_SHRINK: Video length prevents reduction below 50 MB ceiling.",
    "PRESS_STALLED: Even at minimum bitrate, file surpasses 50 MB; too long.",
    "VOLUME_LOCK: Temporal length too massive to compress under 50 MB.",
    "BITRATE_FLOOR_HIT: Video too long to squeeze into 50 MB container.",
    "MASS_REMAINS: Compression exhausted; runtime exceeds 50 MB capacity.",
    "SIZE_IMPOSSIBLE: Footage duration cannot physically fit under 50 MB.",
)

UNKNOWN_LENGTH = (
    "TELEMETRY_BLIND: File over {limit} MB with missing duration data; cannot compress.",
    "SENSOR_ERROR: Payload exceeds {limit} MB and runtime metadata is absent.",
    "NO_CHRONO_DATA: Over {limit} MB with unknown length; compression aborted.",
    "MISSING_DURATION: Cannot calculate bitrate to fit {limit} MB cap.",
    "METADATA_VOID: File surpasses {limit} MB and hides its temporal length.",
    "COMPRESSION_ABORT: Unknown runtime prevents shrinking under {limit} MB.",
    "BLIND_EXTRACTION: Over {limit} MB without duration vectors; cannot shrink.",
    "HEADER_CORRUPT: File exceeds {limit} MB and lacks readable length info.",
    "UNQUANTIFIABLE_TIME: Cannot compress file over {limit} MB without duration.",
    "DURATION_NULL: Payload passes {limit} MB; missing runtime halts compression.",
)

COOLING_DOWN = (
    "SHIELD_ACTIVE: {site} rate-limit engaged. Re-attempt in ~{wait}.",
    "THERMAL_THROTTLE: {site} blocking requests. Cooldown expires in ~{wait}.",
    "FIREWALL_LOCK: {site} jammed our uplink. Retry transmission in ~{wait}.",
    "ORBITAL_DELAY: {site} defenses active. Next window opens in ~{wait}.",
    "RATE_LIMITED: {site} server overheating. Hold fire for ~{wait}.",
    "ACCESS_THROTTLED: {site} deflecting probes. Re-engage in ~{wait}.",
    "COOLDOWN_CYCLE: {site} restricted access. Try again in ~{wait}.",
    "SIGNAL_BLOCKED: {site} firewall holding. Retry in ~{wait}.",
    "TEMP_BAN: {site} sensor grid alerted. Resume extraction in ~{wait}.",
    "CONDUIT_COOLDOWN: {site} demands stasis period. Wait ~{wait} and retry.",
)

SITE_PAUSED = (
    "AUTH_FAILURE: {site} credentials expired. Alert transmitted to the boss.",
    "UPLINK_SEVERED: {site} login matrix offline. The boss has been notified.",
    "ACCESS_REVOKED: {site} rejected authentication. Reported to the boss.",
    "CORE_ALERT: {site} session token decayed. Distress ping sent to the boss.",
    "LOGIN_FAULT: Cannot breach {site} gateway. The boss is deploying a patch.",
    "HANDSHAKE_FAILED: {site} authentication down. Notified the boss immediately.",
    "SECURITY_LOCK: {site} login suspended. The boss received error telemetry.",
    "BRIDGE_OFFLINE: {site} credentials invalid. Awaiting the boss to recalibrate.",
    "AUTH_DECAY: {site} session collapsed. Alerted the boss for maintenance.",
    "GATEWAY_CLOSED: {site} login inoperable. The boss has been paged.",
)

PRIVATE_NETWORK = (
    "SECURITY_BREACH: Local network coordinates forbidden by core directives.",
    "FIREWALL_BLOCK: Private IP addresses trigger immediate defense lockdown.",
    "ACCESS_FORBIDDEN: Pochi-Bot refuses to scan internal network architecture.",
    "CONTAINMENT_ACTIVE: Local network URLs are strictly neutralized.",
    "INVALID_TARGET: Private subnet trajectories violate safety protocols.",
    "DEFENSE_GRID: Internal network links rejected. Submit public URLs only.",
    "PROHIBITED_VECTOR: Localhost and private addresses are off-limits.",
    "SECURITY_LOCKDOWN: Cannot establish tunnel to private network nodes.",
    "PROTOCOL_VIOLATION: Private network extraction is hard-coded to DENY.",
    "INTRUSION_PREVENTED: Local network link blocked by security matrix.",
)

BUG = (
    "KERNEL_PANIC: Internal quantum cascade failure. Report job {job_id} to the boss.",
    "CORE_MELTDOWN: Unhandled exception in logic matrix. Log {job_id} for the boss.",
    "FATAL_EXCEPTION: Pochi-Bot logic gates fractured. Send {job_id} to the boss.",
    "SYSTEM_CRASH: Unexpected singularity in runtime. Report {job_id} to the boss.",
    "CRITICAL_FAULT: Internal circuit overload. Transmit job {job_id} to the boss.",
    "RUNTIME_COLLAPSE: Sub-routine imploded. Alert the boss with code {job_id}.",
    "ANOMALY_DETECTED: Internal processor fault. The boss requires job {job_id}.",
    "HARDWARE_FAULT: Logic array desynchronized. Send ID {job_id} to the boss.",
    "STACK_IMPLOSION: Critical bug encountered. Report job {job_id} to the boss.",
    "DIAGNOSTIC_DUMP: Internal error logged. Forward {job_id} to the boss.",
)

TELEGRAM_REFUSED = (
    "UPLOAD_REJECTED: Telegram orbital relay refused incoming data packet.",
    "TRANSMISSION_BOUNCED: Telegram API denied payload ingestion.",
    "DELIVERY_BLOCKED: Telegram servers rejected compiled media structure.",
    "PROTOCOL_REJECTION: Telegram gateway refused to accept this binary.",
    "PACKET_DENIED: Telegram mainframe blocked file upload.",
    "RELAY_REFUSAL: Target platform rejected media container.",
    "INGESTION_DENIED: Telegram firewall bounced the outgoing file.",
    "TRANSFER_REFUSED: Telegram API aborted file reception.",
    "CHECKPOINT_BLOCKED: Telegram servers denied cargo drop.",
    "UPLOAD_ABORTED: Telegram rejected the transmitted file.",
)

INTERRUPTED = (
    "DOUBLE_REBOOT: Two power surges wiped job state. Re-transmit URL.",
    "STASIS_FAILURE: Interrupted by two consecutive restarts. Send link again.",
    "MEMORY_WIPED: Two system reboots aborted task. Re-submit coordinates.",
    "CYCLE_INTERRUPTED: Job terminated after two restarts. Send URL again.",
    "POWER_LOSS_X2: Dual reboot erased buffer state. Re-initialize link.",
    "ABORT_RESTART: Task killed by two consecutive system resets. Retry URL.",
    "VOLATILE_RAM: Two restarts purged active job. Re-send target link.",
    "RECOVERY_FAILED: Interrupted twice in a row. Submit link again.",
    "RESET_OVERFLOW: Dual reboot terminated extraction. Re-transmit URL.",
    "STATE_LOST: Two consecutive restarts aborted job. Send link again.",
)

TRIM_USAGE = (
    "SYNTAX_ERROR: Input temporal coordinates via /trim 0:10-0:45.",
    "MISSING_VECTORS: Specify start-end bounds, e.g., /trim 0:10-0:45.",
    "COMMAND_USAGE: Calibrate laser shears using /trim 0:10-0:45.",
    "PARAMETER_NULL: Provide slice window in format /trim 0:10-0:45.",
    "INPUT_REQUIRED: Define start and end timestamps like /trim 0:10-0:45.",
    "FORMAT_INVALID: Execute frame surgery via /trim 0:10-0:45.",
    "CALIBRATION_NEEDED: Supply temporal boundaries as /trim 0:10-0:45.",
    "MISSING_TIMESTAMPS: Set quantum cut interval using /trim 0:10-0:45.",
    "USAGE_SPEC: Initialize slicing matrix with /trim 0:10-0:45.",
    "PROTOCOL_HINT: Enter start-end coordinates like /trim 0:10-0:45.",
)

TRIM_ORDER = (
    "CHRONO_PARADOX: End timestamp cannot precede start timestamp.",
    "TEMPORAL_FAULT: Time flows forward; end must follow start.",
    "VECTOR_INVERSION: End coordinate occurs before start coordinate.",
    "CAUSALITY_ERROR: Pochi-Bot cannot slice backwards in time.",
    "RANGE_INVALID: End boundary must be greater than start boundary.",
    "TIMELINE_CONFLICT: Re-enter timestamps with end after start.",
    "MATH_EXCEPTION: Negative duration detected; end must follow start.",
    "ENTROPY_VIOLATION: End point precedes start point. Invert values.",
    "COORDINATE_ERROR: Start time exceeds end time; operation halted.",
    "LOGIC_FAULT: Temporal cut window inverted; place end after start.",
)

TRIM_PAST_END = (
    "BOUNDS_EXCEEDED: Target media terminates at {length}; cannot cut beyond.",
    "VOID_ERROR: Video duration is only {length}; no photons exist past that.",
    "RANGE_OVERFLOW: Requested cut surpasses {length} total runtime.",
    "TEMPORAL_CEILING: Media ends at {length}; cannot synthesize extra frames.",
    "OUT_OF_RANGE: Video length is {length}; adjust cut coordinates below limit.",
    "LIMIT_BREACHED: Target stream ceases at {length}; trim impossible.",
    "DATA_ABSENT: Nothing exists past {length} in this binary container.",
    "DURATION_CAP: Media file measures {length} total; trim inside bounds.",
    "CLIP_BOUNDARY: Video stops at {length}; cannot slice into empty space.",
    "SCAN_LIMIT: Total runtime equals {length}; keep timestamps under limit.",
)

NO_VIDEO_TO_EDIT = (
    "TARGET_MISSING: Attach or reply to a video with /trim or /convert.",
    "NO_MEDIA_DETECTED: Supply a video stream alongside /trim or /convert.",
    "INPUT_VOID: Reply to a video file using /trim or /convert to execute.",
    "BUFFER_EMPTY: Pochi-Bot requires a video target for /trim or /convert.",
    "MISSING_PAYLOAD: Send a video or reply to one with /trim or /convert.",
    "NULL_TARGET: Attach video media when invoking /trim or /convert.",
    "STREAM_NOT_FOUND: Reply to a valid video with /trim or /convert.",
    "OPERATION_HALTED: No video provided for /trim or /convert subroutines.",
    "MEDIA_REQUIRED: Pair /trim or /convert with a video upload or reply.",
    "SCAN_EMPTY: Cannot execute /trim or /convert without a video file.",
)

NOT_A_VIDEO = (
    "FORMAT_MISMATCH: File contains zero video tracks; optical scan empty.",
    "NO_VISUAL_STREAM: Target binary lacks video frames for processing.",
    "INVALID_CONTAINER: Attached file has no video matrix inside.",
    "CODEC_VOID: Zero video data detected in submitted file.",
    "SENSOR_ERROR: File architecture contains no playable video track.",
    "NON_VIDEO_FILE: Optical sensors found zero visual packets in payload.",
    "TYPE_EXCEPTION: Submitted file is devoid of any video stream.",
    "STREAM_MISSING: Container holds zero video frames; operation aborted.",
    "BINARY_MISMATCH: File does not register as a valid video structure.",
    "SCAN_NEGATIVE: No video track located within uploaded file.",
)

EDIT_TOO_BIG = (
    "MASS_CEILING: /trim and /convert cannot process files over {limit} MB.",
    "BUFFER_LIMIT: Telegram restricts bot edits to {limit} MB maximum.",
    "OVERSIZED_TARGET: File exceeds {limit} MB cap for /trim or /convert.",
    "GRAVITY_LIMIT: Cannot ingest files above {limit} MB for editing.",
    "CAP_BREACHED: /trim and /convert operate strictly up to {limit} MB.",
    "STORAGE_MAXED: Telegram blocks bot downloads over {limit} MB to edit.",
    "SIZE_VIOLATION: File surpasses {limit} MB threshold for /trim or /convert.",
    "HARD_LIMIT: Maximum editable mass is {limit} MB; target too heavy.",
    "TRANSFER_CAP: Cannot pull files exceeding {limit} MB for /trim or /convert.",
    "THRESHOLD_EXCEEDED: Keep media under {limit} MB to run /trim or /convert.",
)

TRY_LIVE = (
    "LIVE_SIGNAL_DETECTED: Transmit /live + link to capture active stream.",
    "BROADCAST_ACTIVE: Channel is live; deploy /live + link to record.",
    "STREAM_PROTOCOL: Use /live + link to archive real-time broadcasts.",
    "TARGET_IS_LIVE: Invoke /live + link instead of standard download.",
    "REALTIME_FEED: Send /live + link to trap live photons in buffer.",
    "LIVE_MODE_REQUIRED: Channel is broadcasting; use /live + link.",
    "SIGNAL_LOCKED: Active stream found; execute /live + link to tape.",
    "BROADCAST_ALERT: Pair /live with this link to record live feed.",
    "LIVE_DETECTED: Standard download invalid; use /live + link to record.",
    "UPLINK_LIVE: Send /live + stream link to initiate live capture.",
)

NOT_LIVE = (
    "SIGNAL_DEAD: Channel is currently offline; zero broadcast waves found.",
    "OFFLINE_STATUS: No active stream detected at target coordinates.",
    "VOID_FREQUENCY: Target channel is not broadcasting; nothing to record.",
    "SCAN_NEGATIVE: Broadcast carrier wave absent; channel is offline.",
    "NO_TRANSMISSION: Target is not live; recording aborted.",
    "DARK_SECTOR: Zero live telemetry emitted from channel right now.",
    "STREAM_ABSENT: Channel offline; re-initiate /live when active.",
    "DEAD_AIR: Optical sensors detect no live stream at this URL.",
    "OFFLINE_NODE: Broadcast inactive; cannot record empty frequency.",
    "NO_CARRIER: Channel is currently offline; zero packets to capture.",
)

LIVE_USAGE = (
    "SYNTAX: Send /live + stream link; optional duration like 1:00 (max 3:30).",
    "USAGE_SPEC: Input /live + stream link, plus optional time like 1:00 (max 3:30).",
    "PROTOCOL: Transmit /live + stream link; add time like 1:00 if needed (max 3:30).",
    "LIVE_SYNTAX: Pair /live with stream link; optional length e.g. 1:00 (max 3:30).",
    "COMMAND_FORMAT: Send /live + stream link; add 1:00 for custom cap (max 3:30).",
    "INPUT_GUIDE: Use /live + stream link; optional timer like 1:00 (limit 3:30).",
    "CAPTURE_USAGE: Provide /live + stream link and optional duration 1:00 (max 3:30).",
    "CALIBRATION: Send /live + stream link; add 1:00 for shorter dump (max 3:30).",
    "DIRECTIVE: Execute /live + stream link; optional duration 1:00 (max 3:30).",
    "FORMAT_HINT: Enter /live + stream link; add time like 1:00 (cap 3:30).",
)

NO_AUDIO = (
    "ACOUSTIC_VOID: Target file contains zero audio waves to extract.",
    "SILENT_CONTAINER: Optical scan confirms zero audio tracks present.",
    "NO_SOUND_DATA: Cannot synthesize audio from an empty acoustic matrix.",
    "AUDIO_NULL: Target media has zero decibels; extraction aborted.",
    "TRACK_MISSING: No audio stream detected inside submitted container.",
    "VACUUM_STATE: File is completely silent; nothing for /audio to rip.",
    "ZERO_FREQUENCIES: Acoustic sensors found no audio track in media.",
    "MUTE_BINARY: Container lacks an audio channel; extraction impossible.",
    "SONIC_VOID: No sound packets exist within this media file.",
    "STREAM_ABSENT: Audio track missing; cannot execute /audio extraction.",
)

AUDIO_TOO_LONG = (
    "MASS_OVERLOAD: Even compressed, audio runtime exceeds 50 MB limit.",
    "BITRATE_FLOOR: Audio duration too massive to squeeze under 50 MB.",
    "SONIC_OVERFLOW: Compressed audio still breaches 50 MB Telegram cap.",
    "RUNTIME_EXCEEDED: Acoustic stream too long to fit inside 50 MB.",
    "COMPRESSION_MAXED: Audio file remains over 50 MB at minimum bitrate.",
    "VOLUME_BREACH: Duration too long; audio cannot shrink below 50 MB.",
    "CAP_EXCEEDED: Even crushed to lowest quality, audio passes 50 MB.",
    "STORAGE_LIMIT: Acoustic payload too lengthy to fit under 50 MB.",
    "DENSITY_ERROR: Audio runtime exceeds 50 MB maximum upload physics.",
    "SIZE_IMPOSSIBLE: Compressed sound stream still surpasses 50 MB.",
)

AUDIO_USAGE = (
    "SYNTAX: Transmit /audio + link, or reply /audio to a video file.",
    "USAGE_SPEC: Pair /audio with a URL, or attach /audio to a video.",
    "AUDIO_PROTOCOL: Send /audio + link, or reply /audio to a video.",
    "INPUT_REQUIRED: Supply /audio + link, or invoke /audio on a video.",
    "COMMAND_FORMAT: Enter /audio + URL, or reply /audio to target video.",
    "EXTRACTION_HINT: Use /audio + link, or reply /audio to any video.",
    "DIRECTIVE: Provide /audio + link, or execute /audio on a video clip.",
    "PARAMETER_GUIDE: Send /audio + URL, or reply /audio to a video.",
    "MISSING_TARGET: Pair /audio with a link or reply to a video file.",
    "SONIC_SYNTAX: Input /audio + link, or reply /audio to a video.",
)

PRIVATE_BOT = (
    "ACCESS_DENIED: Unauthorized biometric signature. Private mainframe.",
    "FIREWALL_ACTIVE: Pochi-Bot responds exclusively to approved operators.",
    "SECURITY_LOCK: User ID absent from whitelist. Contact the boss.",
    "RESTRICTED_NODE: Private terminal; unauthorized requests ignored.",
    "CLEARANCE_REQUIRED: You lack security tokens to operate Pochi-Bot.",
    "INTRUSION_BLOCKED: System locked to authorized personnel only.",
    "AUTH_REJECTED: Unknown user signature; private bot access denied.",
    "PERMISSIONS_NULL: Request clearance from the boss to initialize.",
    "LOCKDOWN_MODE: Pochi-Bot serves whitelisted terminals exclusively.",
    "UNRECOGNIZED_ID: Access restricted; contact the boss for authorization.",
)

UNKNOWN_COMMAND = (
    "SYNTAX_FAULT: {cmd} is undefined in logic matrix. Query /help.",
    "INVALID_OPCODE: Unknown directive {cmd}. Execute /help for manual.",
    "COMMAND_VOID: {cmd} not found in firmware. Consult /help.",
    "PARSER_ERROR: Unrecognized instruction {cmd}. Inspect /help.",
    "NULL_DIRECTIVE: Pochi-Bot lacks subroutines for {cmd}. See /help.",
    "UNKNOWN_VECTOR: {cmd} is not a valid command. Trigger /help.",
    "FIRMWARE_MISS: No protocol mapped to {cmd}. Run /help for list.",
    "BAD_INSTRUCTION: {cmd} rejected by parser. Read /help.",
    "UNMAPPED_KEY: Command {cmd} does not exist. Access /help.",
    "ERROR_404: Directive {cmd} absent from memory. Query /help.",
)

NO_LINK = (
    "INPUT_NULL: Transmit valid URL, or use /trim or /convert. See /help.",
    "NO_COORDINATES: Supply a link, or invoke /trim or /convert. Query /help.",
    "TARGET_ABSENT: Send URL or edit video via /trim or /convert (/help).",
    "AWAITING_DATA: Paste a valid link, or run /trim or /convert. See /help.",
    "URL_MISSING: Provide media link or use /trim or /convert. Check /help.",
    "IDLE_STATE: Submit URL or attach video with /trim or /convert (/help).",
    "EMPTY_BUFFER: Transmit target link or use /trim or /convert. Query /help.",
    "NO_VECTOR: Send a URL or execute /trim or /convert. Consult /help.",
    "SCAN_EMPTY: Provide link or edit clip via /trim or /convert (/help).",
    "DIRECTIVE_NEEDED: Drop valid URL or use /trim or /convert. See /help.",
)

WELCOME = (
    "HANDSHAKE_OK: Access granted to Pochi-Bot mainframe.\n\nTransmit any video or post URL for automated extraction.\nExecute /help to inspect full command specifications.",
    "CLEARANCE_VERIFIED: User added to Pochi-Bot whitelist.\n\nSubmit a link to a video or post to initiate retrieval.\nQuery /help for complete operational telemetry.",
    "SYSTEM_ONLINE: Security token validated by the boss.\n\nSend a video or post URL to engage extraction protocols.\nRun /help to view all available firmware directives.",
    "NODE_AUTHORIZED: Welcome to Pochi-Bot orbital terminal.\n\nPaste any video or post link for high-speed processing.\nConsult /help to review supported system capabilities.",
    "ACCESS_GRANTED: Biometric signature registered in core.\n\nTransmit a video or post URL to begin data ingestion.\nTrigger /help to display all operational commands.",
    "UPLINK_ESTABLISHED: Clearance confirmed for Pochi-Bot.\n\nDrop any video or post link to extract target media.\nAccess /help for full system manual and parameters.",
    "WHITELIST_UPDATED: Operator status active on Pochi-Bot.\n\nSend a link to a video or post to deploy tractor beam.\nExecute /help to list all supported subroutines.",
    "AUTH_COMPLETE: Terminal unlocked by administrator.\n\nProvide any video or post URL for binary retrieval.\nQuery /help to inspect all functional modules.",
    "CONNECTION_ACTIVE: User authorized for Pochi-Bot access.\n\nSubmit a video or post link to synthesize output.\nRun /help to view the complete command matrix.",
    "BOOT_SEQUENCE: Clearance verified; Pochi-Bot at standby.\n\nTransmit a video or post URL to start extraction.\nConsult /help to explore all system directives.",
)

START = (
    "POCHI-BOT ONLINE: Quantum extraction core operational.\nTransmit any URL to initiate media retrieval.\nExecute /help for full command matrix.",
    "SYSTEM_READY: Mainframe sensors locked and calibrated.\nSubmit a link to extract target media packets.\nQuery /help to inspect all operational directives.",
    "INITIALIZED: Pochi-Bot firmware loaded at 100%.\nPaste a valid URL to deploy extraction subroutines.\nRun /help to review complete system capabilities.",
    "CORE_ACTIVE: Optical arrays and tractor beam online.\nSend any media link to begin binary ingestion.\nConsult /help for full command specifications.",
    "BOOT_OK: Pochi-Bot terminal awaiting input coordinates.\nTransmit a URL to synthesize playable output.\nTrigger /help to list all firmware instructions.",
    "STANDBY_MODE: All logic gates nominal and responsive.\nDrop a link to extract remote media payloads.\nAccess /help to view supported system functions.",
    "UPLINK_READY: Pochi-Bot orbital relay synchronized.\nProvide a target URL to commence data transfer.\nExecute /help for full diagnostic and command list.",
    "MAINFRAME_UP: Extraction engines idling at optimal temp.\nSend a link to retrieve media from remote hosts.\nQuery /help to inspect available subroutines.",
    "ONLINE: Pochi-Bot quantum processor initialized.\nSubmit a URL to pull target data into chat.\nRun /help to view the complete instruction set.",
    "TERMINAL_ACTIVE: Pochi-Bot ready for task execution.\nTransmit a link to extract and compile media.\nConsult /help for full operational manual.",
)

MILESTONE = (
    "MILESTONE_LOGGED: {n}th extraction completed. Reactor efficiency nominal.",
    "TELEMETRY_RECORD: {n} total downloads processed for this terminal.",
    "COUNTER_INCREMENT: {n} media payloads synthesized via Pochi-Bot.",
    "SYSTEM_STAT: {n} extractions achieved. Quantum core remains stable.",
    "ARCHIVE_UPDATE: {n}th download logged in permanent memory banks.",
    "METRIC_REACHED: {n} completed operations. Tractor beam calibrated.",
    "LOG_ENTRY: {n} total files retrieved. Processor wear within limits.",
    "BENCHMARK_HIT: {n} downloads executed. Logic matrix operating smoothly.",
    "DATA_MILESTONE: {n}th payload delivered to user terminal.",
    "RECORD_UPDATED: {n} extractions completed. Pochi-Bot uptime optimal.",
)


SHARE_PROMPT = (
    "BROADCAST_QUERY: Transmit payload to {channel}?",
    "RELAY_PROMPT: Forward compiled file to {channel}?",
    "UPLINK_READY: Deploy this media packet to {channel}?",
    "CHANNEL_SYNC: Push extracted payload to {channel}?",
    "DISPATCH_QUERY: Beam this file into {channel}?",
    "SHARE_PROTOCOL: Publish output to {channel}?",
    "ORBITAL_RELAY: Transmit copy of payload to {channel}?",
    "DISTRIBUTION_CHECK: Send this file to {channel}?",
    "TARGET_CHANNEL: Forward media container to {channel}?",
    "RELAY_OPTION: Broadcast this payload to {channel}?",
)

SHARED = (
    "BROADCAST_OK: Payload transmitted to {channel}.",
    "RELAY_COMPLETE: File dispatched to {channel}.",
    "PUBLISHED: Media packet deployed to {channel}.",
    "SYNC_DONE: Output forwarded to {channel}.",
    "TRANSMITTED: Cargo dropped into {channel}.",
    "DELIVERED: Payload beamed to {channel} successfully.",
    "UPLINK_DONE: File published in {channel}.",
    "DISPATCH_OK: Media container sent to {channel}.",
    "SHARED: Output replicated inside {channel}.",
    "MISSION_OK: Payload live in {channel}.",
)

SHARE_ALREADY = (
    "DUPLICATE_BLOCKED: Already transmitted.",
    "REDUNDANT_OP: Payload exists in channel.",
    "CACHE_HIT: Already published.",
    "NO_OP: File previously dispatched.",
    "ALREADY_SYNCED: Duplicate prevented.",
    "STATE_LOCKED: Already shared.",
    "REPEAT_IGNORED: Transmission already logged.",
    "DUPLICATE_FAULT: Already in channel.",
    "SKIPPED: Payload already broadcast.",
    "LOG_EXISTS: Already shared.",
)

SHARE_EXPIRED = (
    "CACHE_PURGED: File memory decayed; too old to share.",
    "TTL_EXPIRED: Retention window closed; cannot forward.",
    "DATA_EVAPORATED: Payload purged from temporary RAM.",
    "STALE_POINTER: File too old for channel relay.",
    "MEMORY_WIPED: Share buffer expired; re-download first.",
    "WINDOW_CLOSED: File timestamp exceeds relay limit.",
    "EXPIRED_BUFFER: Payload no longer cached in memory.",
    "DECAY_COMPLETE: File aged out of share registry.",
    "TIMEOUT_EXPIRED: Cannot broadcast archived payload.",
    "RETENTION_LIMIT: File purged from active relay cache.",
)

SHARE_NOT_ALLOWED = (
    "ACCESS_DENIED: Channel broadcast restricted to the boss.",
    "AUTH_REQUIRED: Only the boss holds channel uplink keys.",
    "PERMISSION_VOID: Channel relay locked to the boss.",
    "ADMIN_ONLY: Unauthorized to publish; ask the boss.",
    "CLEARANCE_DENIED: Only the boss can broadcast to channel.",
    "SECURITY_BLOCK: Channel posting reserved for the boss.",
    "PRIVILEGE_ERROR: Only the boss possesses relay authority.",
    "LOCKED_DIRECTIVE: Channel sharing restricted to the boss.",
    "UNVERIFIED_ADMIN: Only the boss can execute channel drop.",
    "RESTRICTED_OP: Channel transmission requires the boss.",
)

SHARE_FAILED = (
    "UPLINK_ERROR: Broadcast failed; the boss must verify channel admin rights.",
    "RELAY_REJECTED: Cannot post; tell the boss to check channel permissions.",
    "TRANSMISSION_FAULT: Failed to post; the boss needs to audit admin rights.",
    "ACCESS_BLOCKED: Channel denied post; the boss must check admin status.",
    "POST_ABORTED: Relay error; notify the boss to verify channel admin rights.",
    "PERMISSION_FAULT: Cannot publish; the boss should inspect admin rights.",
    "BROADCAST_FAILED: Post rejected; tell the boss to check channel rights.",
    "CHANNEL_ERROR: Delivery failed; the boss must confirm admin privileges.",
    "WRITE_DENIED: Unable to post; alert the boss to check admin rights.",
    "RELAY_CRASH: Channel rejected upload; the boss must check admin status.",
)

SHARE_NO_CHANNEL = (
    "NULL_CHANNEL: No target channel linked in config.",
    "UPLINK_VOID: Zero channels connected to mainframe.",
    "NO_DESTINATION: Channel registry is currently empty.",
    "UNLINKED_STATE: No broadcast channel configured.",
    "TARGET_MISSING: Cannot share; no channel is attached.",
    "CONFIG_EMPTY: No destination channel linked right now.",
    "CHANNEL_ABSENT: Relay array has no linked target.",
    "NO_ENDPOINT: Zero channels bound to Pochi-Bot.",
    "DISCONNECTED: No target channel linked for sharing.",
    "ROUTE_NULL: Cannot transmit; no channel configured.",
)


FAILED_PREFIX = "❌ "

HELP = (
    "🔗 LINK_INPUT\n"
    "Transmit a URL; Pochi-Bot returns the video or photos. Supported hosts: TikTok, Instagram (posts, reels, "
    "stories), X, Reddit, YouTube, Facebook, Twitch clips, 4chan and many more.\n"
    "/audio + link — AUDIO_ONLY: extract the sound as MP3\n"
    "/live + stream link — RECORD_MODE: capture up to 3:30 of a live stream\n"
    "   SHORTER_CAPTURE: add a time, e.g. /live link 1:00\n"
    "   EARLY_HALT: tap ⏹ Stop and send (or /livestop)\n\n"
    "✂️ EDIT_MODULE (videos up to 20 MB)\n"
    "Place the command in the video's caption, reply to the video with it, or forward the video with the command as your comment:\n"
    "• /trim 0:10-0:45 — CUT_FAST: slice a segment\n"
    "• /trim exact 0:10-0:45 — CUT_PRECISE: frame-perfect slice (slower)\n"
    "• /convert — REFORMAT: output a standard MP4\n"
    "• /audio — AUDIO_ONLY: extract its sound\n\n"
    "📏 SIZE_PROTOCOL\n"
    "Telegram payload limit: 50 MB. Pochi-Bot selects a lower quality or compresses the video (may take a few minutes).\n\n"
    "⚙️ USER_CONFIG\n"
    "/settings — personality, spoiler blur, TikTok music, link deletion, milestones\n"
    "/info — your stats · /status — the queue\n\n"
    "🧹 AUTO_PURGE: commands and replies are deleted after a minute. Downloads are kept."
)
HELP_ADMIN = (
    "👑 ROOT_ACCESS (the boss only)\n"
    "/users · /adduser · /removeuser — access whitelist\n"
    "/info name — someone's stats (send their old stats.json to merge their v1 numbers)\n"
    "/channel — target for the Share button\n"
    "/cookies — site logins · /update — install the newest firmware\n"
    "/perf — per-site diagnostics · /report — weekly telemetry\n"
    "/label — assign a site its own caption\n"
    "/backup — copy of the data banks (send it back to restore)"
)

# --- progress bar --------------------------------------------------------------------------------
PROGRESS_ON, PROGRESS_OFF = "█", "░"   # the progress bar

# --- sharing to the linked channel ---------------------------------------------------------------
SHARE_BUTTON = "📢 Share to {channel}"
SHARED_BUTTON = "✅ Shared to {channel}"

SHORT_SITE: dict[str, str] = {}   # full site names

# --- ⏹ Stop and send / /livestop -------------------------------------------------------
STOPPING = "⏹ HALT_ACK: Terminating capture. Transmitting recorded data."
NO_RECORDING = "NULL_SESSION: No active recording for this user."
STOPPED_EMPTY = "CAPTURE_EMPTY: Stopped before any data was recorded."

# 🚀 big files
TOO_BIG_EVEN_BIG = (
    "MASS_OVERLOAD: Payload exceeds 1.5 GB hard cap. Use /trim to extract a segment.",
    "CARGO_BREACH: 1.5 GB limit surpassed. Recommend /trim for partial transmission.",
)
WHATSAPP_BUTTON = "📱 WhatsApp?"
WHATSAPP_INFO = ("FORMAT_NOTICE: Too large for inline WhatsApp playback.\n"
                 "PROCEDURE: WhatsApp → Attach → Document → select video. Recipients download, then play.")
