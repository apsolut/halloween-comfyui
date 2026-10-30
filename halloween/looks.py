"""The scares: one Qwen-Image-Edit prompt per look. Keep the person recognisable, change everything else."""
from __future__ import annotations

KEEP = ("It must still clearly be the same person: keep their exact face shape, nose, eyes, hairline, beard or "
        "facial hair, and any glasses, headphones or hat they already wear (do not add new ones), pose, framing and camera angle. "
        "Photorealistic, cinematic horror film still, dramatic low-key lighting, high detail.")

LOOKS: dict[str, dict] = {
    "zombie": {
        "label": "Zombie",
        "emoji": "🧟",
        "prompt": ("Turn this person into a rotting zombie: grey-green decaying skin, cracked lips, sunken milky "
                   "white eyes, open wounds and dried blood, torn dirty clothes, dark foggy graveyard behind. " + KEEP),
    },
    "vampire": {
        "label": "Vampire",
        "emoji": "🧛",
        "prompt": ("Turn this person into a vampire version of themselves: deathly pale skin with dark veins, "
                   "glowing red eyes, sharp fangs, blood on the lips and beard, dark circles under the eyes, "
                   "a black high-collared cloak over their clothes, candle-lit gothic crypt behind. " + KEEP),
    },
    "ghost": {
        "label": "Ghost",
        "emoji": "👻",
        "prompt": ("Turn this person into a drowned ghost: translucent bluish-white skin, black hollow eyes, wet "
                   "stringy hair, faint ectoplasm mist around the body, cold blue moonlight, abandoned dark "
                   "hallway behind. " + KEEP),
    },
    "skeleton": {
        "label": "Skull",
        "emoji": "💀",
        "prompt": ("Turn this person into a living skull: the left half of the face is still their own skin and beard, the right half is peeled away revealing bare skull bone, empty eye "
                   "sockets with tiny glowing embers, exposed teeth, cobwebs, a crypt lit by a single torch. " + KEEP),
    },
    "werewolf": {
        "label": "Werewolf",
        "emoji": "🐺",
        "prompt": ("Turn this person into a werewolf mid-transformation: coarse fur spreading over the face, "
                   "elongated snout, yellow eyes, sharp teeth and drool, full moon in a dark forest behind. " + KEEP),
    },
    "behind": {
        "label": "Behind you",
        "emoji": "🫣",
        "prompt": ("Keep this photo and this person exactly as they are, unchanged. Make the scene darker and "
                   "colder, like an old found photograph. Add a terrifying dead ghost standing directly behind "
                   "the person, leaning over their shoulder: grey rotting skin, long black wet hair hanging over "
                   "its face, completely black empty eye sockets, a too-wide gaping dark mouth, bony grey fingers "
                   "resting on the person's shoulder, half hidden in shadow, staring at the camera. Film grain."),
    },
}

DEFAULT = "zombie"


def public() -> list[dict]:
    return [{"id": k, "label": v["label"], "emoji": v["emoji"]} for k, v in LOOKS.items()]
