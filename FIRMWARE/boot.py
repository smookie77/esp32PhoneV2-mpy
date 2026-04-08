"""Boot-time setup for the ESP32 phone project."""

import gc


def run_boot():
    gc.collect()
    if hasattr(gc, "threshold") and hasattr(gc, "mem_free") and hasattr(gc, "mem_alloc"):
        # Keep GC proactive on memory-constrained targets.
        gc.threshold(gc.mem_free() // 4 + gc.mem_alloc())
