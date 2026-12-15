import datetime as dt
import hashlib
import json
import os
import sys

BLOCK_INDEX = 11
MODULE_NAME = "content_visual_011.py"
CONTENT_ARCHETYPE = "tarot_collective_4k"
VISUAL_EFFECTS_SPEC = "High-contrast chiaroscuro card table with volumetric candle glow, 60fps particle drift, and crisp gold rim-lighting"
THUMBNAIL_STYLE = "Split-frame high-contrast focal subject + 2-word punchy hook + clean negative space"
EXPONENTIAL_FACTOR = 32.199689
PREV_CHAIN_DIGEST = "d8058e80d908a7ca"
CHAIN_SEED = "b042ed568e3edf0c"


def build_content_visual_block(base_dir: str) -> dict:
    """Build a full content-creation and high-grade visual/thumbnail specification block."""
    mod_path = os.path.join(base_dir, "modules")
    mod_total = 0
    if os.path.isdir(mod_path):
        try:
            mod_total = sum(1 for fn in os.listdir(mod_path) if fn.endswith(".py"))
        except OSError:
            mod_total = 0

    scaled_render_index = round(EXPONENTIAL_FACTOR * max(1, mod_total), 4)
    digest_src = f"{BLOCK_INDEX}|{CONTENT_ARCHETYPE}|{mod_total}|{CHAIN_SEED}".encode("utf-8")
    block_hash = hashlib.sha256(digest_src).hexdigest()[:16]

    return {
        "block": BLOCK_INDEX,
        "module": MODULE_NAME,
        "archetype": CONTENT_ARCHETYPE,
        "exponential_factor": EXPONENTIAL_FACTOR,
        "scaled_render_index": scaled_render_index,
        "prev_chain_digest": PREV_CHAIN_DIGEST,
        "chain_seed": CHAIN_SEED,
        "block_hash": block_hash,
        "indexed_modules_count": mod_total,
        "visual_effects": VISUAL_EFFECTS_SPEC,
        "thumbnail_concept": THUMBNAIL_STYLE,
        "description": (
            f"Block {BLOCK_INDEX:03d} ({CONTENT_ARCHETYPE}): pairs {VISUAL_EFFECTS_SPEC.lower()} "
            f"with thumbnail framing using {THUMBNAIL_STYLE.lower()}."
        ),
        "timestamp_local": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": "ready",
    }


def main() -> None:
    target_dir = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    payload = build_content_visual_block(target_dir)
    if "--json" in sys.argv[2:]:
        print(json.dumps(payload))
    else:
        print(
            f"[CV_BLOCK {BLOCK_INDEX:03d} | {CONTENT_ARCHETYPE}] "
            f"exp={EXPONENTIAL_FACTOR} render_idx={payload['scaled_render_index']} hash={payload['block_hash']}"
        )


if __name__ == "__main__":
    main()
