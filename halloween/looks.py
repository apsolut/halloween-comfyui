"""The scares: one Qwen-Image-Edit prompt per look. Keep the person recognisable, change everything else."""
from __future__ import annotations

KEEP = ("It must still clearly be the same person: keep their exact face shape, nose, eyes, hairline, beard or "
        "facial hair, and any glasses, headphones or hat they already wear (do not add new ones), pose, framing and camera angle. "
        "Photorealistic, cinematic horror film still, dramatic low-key lighting, high detail.")
DREAD = (" Make it more frightening: a stormy blood-red night sky with lightning behind them, drifting fog, "
         "thick cobwebs in the corners and a few big black hairy spiders crawling on their shoulder and nearby.")

LOOKS: dict[str, dict] = {
    "zombie": {
        "label": "Zombie",
        "emoji": "🧟",
        "prompt": ("Turn this person into a rotting zombie: grey-green decaying skin, cracked lips, sunken milky "
                   "white eyes, open wounds and dried blood, torn dirty clothes, dark foggy graveyard behind. " + KEEP + DREAD),
    },
    "vampire": {
        "label": "Vampire",
        "emoji": "🧛",
        "prompt": ("Turn this person into a vampire version of themselves: deathly pale skin with dark veins, "
                   "glowing red eyes, sharp fangs, blood on the lips and beard, dark circles under the eyes, "
                   "a black high-collared cloak over their clothes, candle-lit gothic crypt behind. " + KEEP + DREAD),
    },
    "ghost": {
        "label": "Ghost",
        "emoji": "👻",
        "prompt": ("Turn this person into a drowned ghost: translucent bluish-white skin, black hollow eyes, wet "
                   "stringy hair, faint ectoplasm mist around the body, cold blue moonlight, abandoned dark "
                   "hallway behind. " + KEEP + DREAD),
    },
    "skeleton": {
        "label": "Skull",
        "emoji": "💀",
        "prompt": ("Turn this person into a living skull: the left half of the face is still their own skin and beard, the right half is peeled away revealing bare skull bone, empty eye "
                   "sockets with tiny glowing embers, exposed teeth, cobwebs, a crypt lit by a single torch. " + KEEP + DREAD),
    },
    "werewolf": {
        "label": "Werewolf",
        "emoji": "🐺",
        "prompt": ("Turn this person into a werewolf mid-transformation: coarse fur spreading over the face, "
                   "elongated snout, yellow eyes, sharp teeth and drool, full moon in a dark forest behind. " + KEEP + DREAD),
    },
    "behind": {
        "label": "Behind you",
        "emoji": "🫣",
        "prompt": ("Keep this photo and this person exactly as they are, unchanged. Make the scene darker and "
                   "colder, like an old found photograph. Add a terrifying dead ghost standing directly behind "
                   "the person, leaning over their shoulder: grey rotting skin, long black wet hair hanging over "
                   "its face, completely black empty eye sockets, a too-wide gaping dark mouth, bony grey fingers "
                   "resting on the person's shoulder, half hidden in shadow, staring at the camera. A big black spider crawls on the person's collar. Film grain."),
    },
    "pumpkin": {
        "label": "Pumpkin head",
        "emoji": "🎃",
        "prompt": ("Turn this person's head into a carved jack-o'-lantern that is clearly their own face: the pumpkin "
                   "has the shape of their head, with their eyes, nose, grin and beard carved deep into the orange skin, warm candle light glowing "
                   "from inside the carved holes, a stem on top. Their body and clothes stay. Dark autumn porch at "
                   "night with fallen leaves and more glowing pumpkins. Photorealistic, cinematic."),
    },
    "witch": {
        "label": "Witch",
        "emoji": "🧙",
        "prompt": ("Turn this person into a witch or wizard: a tall crooked black pointed hat, glowing green eyes, "
                   "pale skin with dark veins, a dark cloak, green smoke rising from a bubbling cauldron, a full moon "
                   "and bats in a misty forest behind. " + KEEP),
    },
    "portrait": {
        "label": "Haunted portrait",
        "emoji": "🖼️",
        "prompt": ("Turn this photo into an old cursed Victorian oil painting of this person: dark varnish, fine "
                   "cracks across the paint, a heavy ornate gilded frame, dusty manor wall around it, cobwebs on the "
                   "frame. The painted face is deathly pale and grey with pitch-black eyes that follow the viewer, a "
                   "too-wide unsettling grin, a dark shadow figure standing behind them in the painting. Same person, same face, same beard, painted in 1880s style. Candle light."),
    },
    "gargoyle": {
        "label": "Gargoyle",
        "emoji": "🗿",
        "prompt": ("Turn this person into a stone gargoyle on a gothic cathedral roof: their face carved in "
                   "weathered grey stone with cracks and moss, small stone horns and bat wings, shown from the chest up "
                   "in the same framing and pose as the photo, rain and a stormy night city far below. It must still "
                   "clearly be the same person: the stone face is a portrait of them, exact face shape, nose, eyes, "
                   "hairline and beard carved in stone. Photorealistic."),
    },
    "glitch": {
        "label": "Glitch ghost",
        "emoji": "📺",
        "prompt": ("Turn this photo into a haunted, corrupted video call frame: the person's face partly breaking "
                   "into digital glitch blocks, RGB colour split, scan lines and static, pale skin, black empty eyes, "
                   "a ghostly second face faintly visible behind them, a frozen 'connection lost' kind of mood, dark "
                   "room lit only by the screen. Keep the same person and pose. Creepy, no text."),
    },
    "cute": {
        "label": "Cute ghost",
        "emoji": "🙂",
        "prompt": ("Turn this person into a cute friendly little Halloween character, not scary at all: a soft round "
                   "white ghost costume with their own smiling face, rosy cheeks, a tiny witch hat, surrounded by "
                   "smiling pumpkins, candy and warm fairy lights. Cosy, colourful, Pixar-like 3D style, the face "
                   "still clearly recognisable as the same person with the same beard."),
    },
}

DEFAULT = "zombie"


def public() -> list[dict]:
    return [{"id": k, "label": v["label"], "emoji": v["emoji"]} for k, v in LOOKS.items()]
