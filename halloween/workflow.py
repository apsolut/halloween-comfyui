"""API-format ComfyUI graph: Qwen-Image-Edit 2511 + Lightning 4-step LoRA, one input photo, one SaveImage per look.
Same model stack as the Bullet Time stills (measured on Comfy Cloud at about $0.025 per edit, model load dominates),
so several looks in one graph share the load."""
from __future__ import annotations

import random

from .looks import LOOKS

UNET = "qwen_image_edit_2511_bf16.safetensors"
CLIP = "qwen_2.5_vl_7b_fp8_scaled.safetensors"
VAE = "qwen_image_vae.safetensors"
LIGHTNING = "Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors"


def build(image_name: str, looks: list[str], seed: int | None = None) -> dict:
    """image_name: the name Comfy returned for the uploaded photo. Output nodes are named out_<look>."""
    seed = random.randint(1, 2**48) if seed is None else seed
    wf: dict = {
        "img": {"class_type": "LoadImage", "inputs": {"image": image_name}},
        "scale": {"class_type": "FluxKontextImageScale", "inputs": {"image": ["img", 0]}},
        "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": UNET, "weight_dtype": "default"}},
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": CLIP, "type": "qwen_image", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": VAE}},
        "aura": {"class_type": "ModelSamplingAuraFlow", "inputs": {"shift": 3.1, "sampling": "flow", "model": ["unet", 0]}},
        "cfgn": {"class_type": "CFGNorm", "inputs": {"strength": 1, "pre_cfg": False, "model": ["aura", 0]}},
        "lora": {"class_type": "LoraLoaderModelOnly",
                 "inputs": {"lora_name": LIGHTNING, "strength_model": 1, "model": ["cfgn", 0]}},
        "lat": {"class_type": "VAEEncode", "inputs": {"pixels": ["scale", 0], "vae": ["vae", 0]}},
        "neg": {"class_type": "TextEncodeQwenImageEditPlus",
                "inputs": {"prompt": "", "clip": ["clip", 0], "vae": ["vae", 0], "image1": ["scale", 0]}},
        "negr": {"class_type": "FluxKontextMultiReferenceLatentMethod",
                 "inputs": {"reference_latents_method": "index_timestep_zero", "conditioning": ["neg", 0]}},
    }
    for i, look in enumerate(looks):
        p = f"{look}_"
        wf[p + "pos"] = {"class_type": "TextEncodeQwenImageEditPlus",
                         "inputs": {"prompt": LOOKS[look]["prompt"], "clip": ["clip", 0], "vae": ["vae", 0],
                                    "image1": ["scale", 0]}}
        wf[p + "posr"] = {"class_type": "FluxKontextMultiReferenceLatentMethod",
                          "inputs": {"reference_latents_method": "index_timestep_zero",
                                     "conditioning": [p + "pos", 0]}}
        wf[p + "ks"] = {"class_type": "KSampler",
                        "inputs": {"seed": seed + i, "steps": 4, "cfg": 1, "sampler_name": "euler",
                                   "scheduler": "simple", "denoise": 1, "model": ["lora", 0],
                                   "positive": [p + "posr", 0], "negative": ["negr", 0], "latent_image": ["lat", 0]}}
        wf[p + "dec"] = {"class_type": "VAEDecode", "inputs": {"samples": [p + "ks", 0], "vae": ["vae", 0]}}
        wf["out_" + look] = {"class_type": "SaveImage",
                             "inputs": {"filename_prefix": f"halloween_{look}", "images": [p + "dec", 0]}}
    return wf
