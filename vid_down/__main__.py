"""`python -m vid_down` (the old service) → Pochi."""
import os

if not os.environ.get("POCHI_SHIM_DRY_RUN"):
    from pochi.app import main
    main()
