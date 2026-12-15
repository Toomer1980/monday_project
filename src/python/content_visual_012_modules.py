import datetime as dt
import hashlib
import json
import os
import sys

BLOCK_INDEX = 12
MODULE_NAME = "content_visual_012.py"
CONTENT_ARCHETYPE = "webgl_oracle_hud"
VISUAL_EFFECTS_SPEC = "Interactive WebGL depth-mapped UI overlay with chromatic aberration edge-guard, bloom pass, and dynamic vignette"
THUMBNAIL_STYLE = "Macro close-up object hero + directional rim light + subtle atmospheric depth blur"
EXPONENTIAL_FACTOR = 52.100192
PREV_CHAIN_DIGEST = "b042ed568e3edf0c"
CHAIN_SEED = "8e80eda627fc8411"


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
