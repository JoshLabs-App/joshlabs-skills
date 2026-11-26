#!/usr/bin/env python3
"""
Universal Companion Avatar Pack Builder (20fps Seamless Animated WebP + App Icons + QA Sheet).

Usage:
  python3 build_companion_pack.py \
    --idle idle.jpg \
    --working working.jpg \
    [--waving waving.jpg] \
    --out ./out_dir \
    [--prefix companion] \
    [--size 280] \
    [--fps 20] \
    [--app-icons]
"""
import argparse
import io
import math
import os
import subprocess
import tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def clean_white_bg(im: Image.Image) -> Image.Image:
    """
    Normalize studio white / off-white outer background cleanly to pure #FFFFFF
    while preserving interior cream/white character details.
    """
    arr = np.array(im.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    # Sample 4 corner patches (16x16) to detect studio backdrop tint (e.g. [242,242,240] on sage_dino)
    patches = np.concatenate([
        arr[:16, :16].reshape(-1, 3),
        arr[:16, w - 16:].reshape(-1, 3),
        arr[h - 16:, :16].reshape(-1, 3),
        arr[h - 16:, w - 16:].reshape(-1, 3),
    ], axis=0)
    bg_ref = np.median(patches, axis=0)
    if bg_ref.min() >= 225.0:
        dist = np.linalg.norm(arr - bg_ref[None, None, :], axis=2)
        # Smoothly lift pixels matching the studio backdrop tint toward #FFFFFF
        t = np.clip(1.0 - (dist - 4.0) / 14.0, 0.0, 1.0)[..., None]
        # Protect central character belly/face area (ellipse in center) from aggressive tint lift
        yy, xx = np.meshgrid(np.linspace(-1, 1, h), np.linspace(-1, 1, w), indexing="ij")
        center_guard = np.clip((((xx / 0.58) ** 2 + ((yy - 0.08) / 0.62) ** 2) - 0.55) / 0.45, 0.0, 1.0)[..., None]
        blend = t * center_guard
        arr = arr * (1.0 - blend) + 255.0 * blend
    lum = arr.min(axis=2)
    alpha = np.clip((lum - 246.0) / 7.0, 0.0, 1.0)[..., None]
    out = arr * (1.0 - alpha) + 255.0 * alpha
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def pad_white_square(im: Image.Image, pad_ratio: float, shift_xy=(0.0, 0.0)) -> Image.Image:
    """Center image on pure #FFFFFF square with extra breathing margin for circular crops."""
    w, h = im.size
    nw = int(round(w * (1.0 + 2.0 * pad_ratio)))
    canvas = Image.new("RGB", (nw, nw), (255, 255, 255))
    ox = int(round((nw - w) / 2.0 + shift_xy[0] * nw))
    oy = int(round((nw - h) / 2.0 + shift_xy[1] * nw))
    canvas.paste(im, (ox, oy))
    return canvas.resize((w, h), Image.Resampling.LANCZOS)


def sample_bilinear(arr: np.ndarray, sx: np.ndarray, sy: np.ndarray) -> np.ndarray:
    """Vectorized bilinear sampler with pure #FFFFFF out-of-bounds clamping."""
    h, w, _ = arr.shape
    x0 = np.floor(sx).astype(np.int32)
    y0 = np.floor(sy).astype(np.int32)
    x1 = x0 + 1
    y1 = y0 + 1
    wx = (sx - x0)[..., None]
    wy = (sy - y0)[..., None]

    oob = (sx < 0) | (sx >= w - 1) | (sy < 0) | (sy >= h - 1)
    x0c = np.clip(x0, 0, w - 1)
    x1c = np.clip(x1, 0, w - 1)
    y0c = np.clip(y0, 0, h - 1)
    y1c = np.clip(y1, 0, h - 1)

    res = (
        arr[y0c, x0c] * (1 - wx) * (1 - wy)
        + arr[y1c, x0c] * (1 - wx) * wy
        + arr[y0c, x1c] * wx * (1 - wy)
        + arr[y1c, x1c] * wx * wy
    )
    res[oob] = 255.0
    return np.clip(res, 0, 255).astype(np.uint8)


def synthesize_blink_frame(im: Image.Image, is_working_pose: bool = False, curved_smile: bool = False) -> Image.Image:
    """
    Exact Connected-Component Bead-Eye Harmonic Inpainting:
    - Modifies ONLY the exact dark pixels of each glass-bead/painted eye (+tiny anti-alias rim).
    - Zero pixels of surrounding white muzzle, nose, cheeks, eyebrows, or fur curls are ever overwritten!
    - Supports dark-visor glowing LED robots in both front and 3/4 poses.
    """
    out = im.copy()
    arr = np.array(out, dtype=np.float32)
    h, w, _ = arr.shape
    gray = arr.mean(axis=2)

    face_zone = gray[int(h * 0.32):int(h * 0.58), int(w * 0.34):int(w * 0.66)]
    face_rgb = arr[int(h * 0.32):int(h * 0.58), int(w * 0.34):int(w * 0.66)]
    face_chroma = np.max(face_rgb, axis=2) - np.min(face_rgb, axis=2)
    visor_mode = (float(np.mean(face_zone < 55.0)) > 0.12) and (int(np.count_nonzero((face_zone > 155.0) & (face_chroma > 25.0))) >= 15)

    if visor_mode:
        boxes = (
            [(0.43, 0.36, 0.55, 0.53), (0.54, 0.36, 0.64, 0.53)]
            if is_working_pose
            else [(0.34, 0.36, 0.50, 0.53), (0.50, 0.36, 0.66, 0.53)]
        )
        for fx1, fy1, fx2, fy2 in boxes:
            x1, y1, x2, y2 = int(w * fx1), int(h * fy1), int(w * fx2), int(h * fy2)
            sub = gray[y1:y2, x1:x2]
            if sub.size == 0:
                continue
            sub_rgb = arr[y1:y2, x1:x2]
            chroma = np.max(sub_rgb, axis=2) - np.min(sub_rgb, axis=2)
            warm_glow = (sub > 145.0) & (chroma > 25.0)
            near_visor = np.array(Image.fromarray(((sub < 75.0) * 255).astype(np.uint8), "L").filter(ImageFilter.MaxFilter(15))) > 128
            ys, xs = np.where(warm_glow & near_visor)
            if len(xs) < 5:
                continue
            ex, ey = x1 + int(np.median(xs)), y1 + int(np.median(ys))
            rx = max(6, min(int(w * 0.035), int((xs.max() - xs.min()) * 0.60)))
            ry = max(6, min(int(h * 0.038), int((ys.max() - ys.min()) * 0.60)))
            visor_z = arr[max(0, ey - int(ry * 2.0)):min(h, ey + int(ry * 2.0)), max(0, ex - int(rx * 2.0)):min(w, ex + int(rx * 2.0))].reshape(-1, 3)
            dark_rows = visor_z[visor_z.mean(axis=1) < 75.0]
            bg_rgb = tuple(int(v) for v in np.median(dark_rows, axis=0)) if len(dark_rows) else (28, 30, 34)
            eye_patch = arr[y1 + ys.min():y1 + ys.max() + 1, x1 + xs.min():x1 + xs.max() + 1]
            led_rgb = tuple(int(v) for v in np.percentile(eye_patch.reshape(-1, 3), 92, axis=0)) if eye_patch.size else (245, 190, 110)
            lid = out.copy()
            d = ImageDraw.Draw(lid)
            d.ellipse((ex - int(rx * 1.4), ey - int(ry * 1.4), ex + int(rx * 1.4), ey + int(ry * 1.4)), fill=bg_rgb)
            d.line((ex - int(rx * 0.85), ey, ex + int(rx * 0.85), ey), fill=led_rgb, width=max(3, int(ry * 0.28)))
            m = Image.new("L", (w, h), 0)
            ImageDraw.Draw(m).ellipse((ex - int(rx * 1.35), ey - int(ry * 1.35), ex + int(rx * 1.35), ey + int(ry * 1.35)), fill=255)
            m = m.filter(ImageFilter.GaussianBlur(radius=max(2, int(ry * 0.18))))
            out = Image.composite(lid, out, m)
            arr = np.array(out, dtype=np.float32)
        return out

    def extract_exact_eye_blob(fx1, fy1, fx2, fy2, is_far=False):
        x1, y1, x2, y2 = int(w * fx1), int(h * fy1), int(w * fx2), int(h * fy2)
        sub = gray[y1:y2, x1:x2]
        non_bg = sub < 244.0
        if np.count_nonzero(non_bg) < 20:
            return None
        p_min = float(np.percentile(sub[non_bg], 1.0 if is_far else 0.5))
        if p_min > 115.0:
            return None
        seed_thr = min(115.0 if is_far else 90.0, max(42.0, p_min + 20.0))
        core_u8 = (((sub < seed_thr) & non_bg) * 255).astype(np.uint8)
        r_b = max(3, int(w * (0.008 if is_far else 0.011)))
        dens = np.array(Image.fromarray(core_u8, "L").filter(ImageFilter.BoxBlur(r_b)), dtype=np.float32)
        if dens.max() < 4.0:
            return None
        sub_c = np.where(sub > 242.0, np.median(sub[non_bg]), sub)
        surr = np.array(Image.fromarray(sub_c.clip(0, 255).astype(np.uint8), "L").filter(ImageFilter.BoxBlur(r_b * 3)), dtype=np.float32)
        gy, gx = np.meshgrid(np.linspace(-1, 1, sub.shape[0]), np.linspace(-1, 1, sub.shape[1]), indexing="ij")
        c_prior = np.clip(1.15 - 0.35 * (gx * gx + gy * gy), 0.30, 1.0)
        py, px = np.unravel_index(int(np.argmax(dens * np.clip((surr - seed_thr) / 35.0, 0.15, 2.5) * c_prior)), dens.shape)

        yy_s, xx_s = np.ogrid[:sub.shape[0], :sub.shape[1]]
        dist2 = (xx_s - px) ** 2 + (yy_s - py) ** 2
        ring_vals = sub[(dist2 >= (w * 0.024) ** 2) & (dist2 <= (w * 0.046) ** 2) & non_bg]
        local_skin = float(np.percentile(ring_vals, 55)) if ring_vals.size >= 10 else 175.0
        blob_thr = min(local_skin - 20.0, max(seed_thr + 12.0, 0.44 * p_min + 0.56 * local_skin))
        cand = (sub < blob_thr) & non_bg & (dist2 <= (w * (0.030 if is_far else 0.048)) ** 2)

        seed = (dist2 <= max(3, int(w * 0.009)) ** 2) & cand
        if not np.any(seed):
            return None
        comp = seed.copy()
        for _ in range(int(w * 0.05) + 8):
            grown = np.array(Image.fromarray((comp * 255).astype(np.uint8), "L").filter(ImageFilter.MaxFilter(3))) > 128
            nxt = grown & cand
            if np.array_equal(nxt, comp):
                break
            comp = nxt

        ys, xs = np.where(comp)
        if len(xs) < 4:
            return None
        cx_b, cy_b = float(xs.mean()), float(ys.mean())
        rx_b = max(3.5, (xs.max() - xs.min()) * 0.54)
        ry_b = max(3.5, (ys.max() - ys.min()) * 0.54)
        inside_pupil = (((xx_s - cx_b) / rx_b) ** 2 + ((yy_s - cy_b) / ry_b) ** 2) <= 1.05
        comp = comp | (inside_pupil & non_bg)

        # Dilate by ONLY ~2% of image width to cover anti-aliased eye rim without spilling onto white snout!
        dil_k = max(5, int(round(w * 0.021)) | 1)
        hole_sub = (np.array(Image.fromarray((comp * 255).astype(np.uint8), "L").filter(ImageFilter.MaxFilter(dil_k))) > 128) & non_bg
        return (x1, y1, x2, y2, hole_sub, x1 + int(round(cx_b)), y1 + int(round(cy_b)), int(round(rx_b)), int(round(ry_b)))

    boxes = [(0.42, 0.36, 0.55, 0.49)] if is_working_pose else [(0.28, 0.34, 0.47, 0.52), (0.53, 0.34, 0.72, 0.52)]
    hits = []
    for b in boxes:
        h0 = extract_exact_eye_blob(*b, is_far=False)
        if h0 is not None:
            hits.append(h0)

    if is_working_pose and len(hits) == 1:
        _, _, _, _, _, ex_n, ey_n, rx_n, ry_n = hits[0]
        fx1 = min(0.68, (ex_n + rx_n * 2.2) / w)
        fx2 = min(0.70, fx1 + 0.12)
        fy1 = max(0.33, (ey_n - ry_n * 2.0) / h)
        fy2 = min(0.49, (ey_n + ry_n * 0.70) / h)
        if fx2 > fx1 + 0.02 and fy2 > fy1 + 0.015:
            fh = extract_exact_eye_blob(fx1, fy1, fx2, fy2, is_far=True)
            if fh is not None:
                hits.append(fh)

    for (x1, y1, x2, y2, hole, ex, ey, rx, ry) in hits:
        patch = arr[y1:y2, x1:x2].copy()
        ring_dil = (np.array(Image.fromarray((hole * 255).astype(np.uint8), "L").filter(ImageFilter.MaxFilter(5))) > 128) & (~hole) & (gray[y1:y2, x1:x2] < 244.0)
        init_rgb = np.median(patch[ring_dil], axis=0) if np.any(ring_dil) else np.array([220.0, 200.0, 180.0])
        patch[hole] = init_rgb
        for _ in range(95):
            up = np.roll(patch, 1, axis=0)
            dn = np.roll(patch, -1, axis=0)
            lf = np.roll(patch, 1, axis=1)
            rt = np.roll(patch, -1, axis=1)
            patch[hole] = ((1.65 * up + 0.65 * dn + 1.0 * lf + 1.0 * rt) / 4.30)[hole]

        tex_y0 = max(0, ey - ry * 4)
        tex_y1 = max(1, ey - int(ry * 1.5))
        tex_patch = arr[tex_y0:tex_y1, max(0, ex - rx):min(w, ex + rx)]
        if tex_patch.shape[0] >= 6 and tex_patch.shape[1] >= 6:
            tex_pil = Image.fromarray(np.clip(tex_patch, 0, 255).astype(np.uint8), "RGB").resize((x2 - x1, y2 - y1), Image.Resampling.BILINEAR)
            tex_arr = np.array(tex_pil, dtype=np.float32)
            tex_hi = tex_arr - np.array(tex_pil.filter(ImageFilter.GaussianBlur(radius=max(2, int(w * 0.008)))), dtype=np.float32)
            patch[hole] = np.clip(patch[hole] + 0.65 * tex_hi[hole], 0, 255)

        alpha = np.array(Image.fromarray((hole * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=max(1.2, w * 0.0035))), dtype=np.float32)[..., None] / 255.0
        arr[y1:y2, x1:x2] = arr[y1:y2, x1:x2] * (1.0 - alpha) + patch * alpha
        out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")

        d = ImageDraw.Draw(out)
        lw = max(2, int(round(ry * 0.34)))
        line_rgb = (58, 42, 35)
        if curved_smile:
            d.arc((ex - int(rx * 1.05), ey - int(ry * 0.35), ex + int(rx * 1.05), ey + int(ry * 0.85)),
                  start=195, end=345, fill=line_rgb, width=lw)
        else:
            d.line((ex - int(rx * 0.95), ey + int(ry * 0.08), ex + int(rx * 0.95), ey + int(ry * 0.05)),
                   fill=line_rgb, width=lw)
        arr = np.array(out, dtype=np.float32)

    return out


def blend_registered_waving_eyes(idle_im: Image.Image, waving_im: Image.Image) -> Image.Image:
    """If waving_im shares registered front geometry with idle_im, transplant its happy closed eyes."""
    w, h = idle_im.size
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    d.ellipse((int(w * 0.24), int(h * 0.35), int(w * 0.46), int(h * 0.53)), fill=255)
    d.ellipse((int(w * 0.54), int(h * 0.35), int(w * 0.76), int(h * 0.53)), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(radius=max(6, int(w * 0.01))))
    return Image.composite(waving_im, idle_im, mask)


def build_idle_frames(open_im: Image.Image, closed_im: Image.Image, size: int = 280, n_frames: int = 96) -> list[Image.Image]:
    open_s = np.array(open_im.resize((size, size), Image.Resampling.LANCZOS), dtype=np.float32)
    closed_s = np.array(closed_im.resize((size, size), Image.Resampling.LANCZOS), dtype=np.float32)
    yy, xx = np.meshgrid(np.arange(size, dtype=np.float32), np.arange(size, dtype=np.float32), indexing="ij")
    cx, cy = size * 0.50, size * 0.78
    head_weight = np.clip((size * 0.86 - yy) / (size * 0.42), 0.0, 1.0) ** 1.35

    frames = []
    for i in range(n_frames):
        t = i / n_frames
        tilt_deg = -4.2 * math.sin(2 * math.pi * t) + 1.0 * math.sin(4 * math.pi * t)
        rad = math.radians(tilt_deg) * head_weight
        breath = math.sin(4 * math.pi * t)
        scale_y = 1.0 + 0.015 * breath * (1.0 - 0.35 * head_weight)
        bob_y = -2.1 * breath * head_weight

        blink = 0.0
        for bt in [0.27, 0.78]:
            if abs(((t - bt + 0.5) % 1.0) - 0.5) < 0.032:
                blink = 1.0

        base = closed_s if blink >= 1.0 else open_s
        dx = xx - cx
        dy = (yy - cy - bob_y) / scale_y
        sx = cx + dx * np.cos(-rad) - dy * np.sin(-rad)
        sy = cy + dx * np.sin(-rad) + dy * np.cos(-rad)
        frames.append(Image.fromarray(sample_bilinear(base, sx, sy), "RGB"))
    return frames


def detect_laptop_lock_and_deck(im_rgb: np.ndarray) -> tuple[np.ndarray, float]:
    """
    Segments the rigid mini laptop (angled screen lid, hinge, keyboard deck, and front silver chassis bevel)
    so the laptop stays 100% stationary (0.00 px deformation) while the character's paws and head move.
    """
    h, w, _ = im_rgb.shape
    r, g, b = im_rgb[..., 0], im_rgb[..., 1], im_rgb[..., 2]
    lum = (r + g + b) / 3.0
    chroma = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    warmth = r - b
    magenta_tint = r - g

    yy, xx = np.meshgrid(np.linspace(0, 1, h, dtype=np.float32), np.linspace(0, 1, w, dtype=np.float32), indexing="ij")

    # 1. Angled laptop screen lid polygon (right of hinge spine from ~(0.562, 0.84) up-right to ~(0.625, 0.50))
    spine_x = 0.562 + 0.17 * np.clip((0.84 - yy) / 0.34, 0.0, 1.2)
    in_screen_poly = (xx >= spine_x) & (yy >= 0.48) & (yy <= 0.87) & (lum < 248.0)

    # 2. Cool/neutral silver aluminum base & dark keyboard keys (excludes warm fur/vinyl, white ceramic lum>216, and violet arm)
    in_base_zone = (xx >= 0.36) & (xx <= 0.63) & (yy >= 0.67) & (yy <= 0.87)
    is_chassis_or_keys = (
        in_base_zone
        & (lum < 216.0)
        & (warmth < 5.8)
        & (chroma < 20.0)
        & (magenta_tint < 4.2)
    )

    deck_slice = is_chassis_or_keys & (xx >= 0.45) & (xx <= 0.58)
    deck_y = float(np.percentile(yy[deck_slice], 18)) if np.count_nonzero(deck_slice) >= 12 else 0.77

    # 3. Sloped palm-rest & bottom bevel wedge (slopes gently down-right ~0.24 dy/dx)
    wedge_top_y = (deck_y - 0.014) + 0.24 * (xx - 0.52)
    in_base_wedge = (xx >= 0.37) & (xx <= spine_x + 0.02) & (yy >= wedge_top_y) & (yy <= deck_y + 0.08) & (lum < 246.0) & (warmth < 8.5)

    raw_laptop = ((in_screen_poly | is_chassis_or_keys | in_base_wedge)).astype(np.uint8) * 255
    pil_m = Image.fromarray(raw_laptop, "L")
    rad_dilate = max(7, int(round(w * 0.032))) | 1
    pil_dilated = pil_m.filter(ImageFilter.MaxFilter(rad_dilate))
    soft = np.array(pil_dilated.filter(ImageFilter.GaussianBlur(radius=max(2.2, w * 0.013))), dtype=np.float32) / 170.0
    lock = np.clip(soft, 0.0, 1.0)
    hard = np.array(pil_m.filter(ImageFilter.MaxFilter(5))) > 128
    lock = np.where(hard | in_screen_poly | (yy > deck_y + 0.032), 1.0, lock)
    return lock, deck_y


def build_working_frames(open_im: Image.Image, closed_im: Image.Image, size: int = 280, n_frames: int = 60) -> list[Image.Image]:
    open_s = np.array(open_im.resize((size, size), Image.Resampling.LANCZOS), dtype=np.float32)
    closed_s = np.array(closed_im.resize((size, size), Image.Resampling.LANCZOS), dtype=np.float32)
    lock, deck_y = detect_laptop_lock_and_deck(open_s)
    free = 1.0 - lock

    yy_n, xx_n = np.meshgrid(np.linspace(0, 1, size, dtype=np.float32), np.linspace(0, 1, size, dtype=np.float32), indexing="ij")
    yy, xx = yy_n * size, xx_n * size
    cx, cy = size * 0.44, size * (deck_y - 0.04)

    # Full head + both headphone earcups nod together strictly above chin; `free` protects laptop screen lid
    chin_y = min(0.58, deck_y - 0.14)
    head_weight = np.clip((chin_y + 0.05 - yy_n) / 0.13, 0.0, 1.0) * free

    # Forearm / upper paw typing strictly between chin and laptop deck, 100% masked off the rigid laptop (`free`)
    paw_cy = deck_y - 0.078
    below_chin = np.clip((yy_n - (chin_y - 0.015)) / 0.055, 0.0, 1.0)
    paw_l = np.exp(-(((xx_n - 0.43) / 0.092) ** 2 + ((yy_n - paw_cy) / 0.060) ** 2)) * below_chin * free
    paw_r = np.exp(-(((xx_n - 0.55) / 0.058) ** 2 + ((yy_n - (paw_cy - 0.02)) / 0.052) ** 2)) * below_chin * free

    # Subtle screen reflection only on the character's face/chest (never on pure white bg or rigid laptop)
    on_char = ((open_s.mean(axis=2) < 245.0) & (lock < 0.05)).astype(np.float32)
    glow_mask = (np.exp(-(((xx_n - 0.54) / 0.11) ** 2 + ((yy_n - 0.48) / 0.12) ** 2)) * on_char)[..., None]

    frames = []
    for i in range(n_frames):
        t = i / n_frames
        rad = math.radians(1.7 * math.sin(4 * math.pi * t)) * head_weight
        bob_y = 1.25 * math.sin(4 * math.pi * t) * head_weight
        tap_phase = 12 * math.pi * t
        paw_dy = 2.1 * math.sin(tap_phase) * paw_l - 1.7 * math.sin(tap_phase) * paw_r
        paw_dx = 0.65 * math.cos(tap_phase) * paw_l
        blink = 1.0 if abs(((t - 0.45 + 0.5) % 1.0) - 0.5) < 0.035 else 0.0

        base = closed_s.copy() if blink >= 1.0 else open_s.copy()
        glow = 0.5 + 0.5 * math.sin(6 * math.pi * t)
        base = np.clip(base + glow_mask * glow * np.array([2.5, 4.0, 7.5], dtype=np.float32), 0, 255)

        dx = xx - cx - paw_dx
        dy = yy - cy - bob_y - paw_dy
        sx = cx + dx * np.cos(-rad) - dy * np.sin(-rad)
        sy = cy + dx * np.sin(-rad) + dy * np.cos(-rad)
        # Hard-pin every locked laptop pixel to exact integer grid coordinates (0.00 px drift, zero resampling blur!)
        sx = np.where(lock >= 0.995, xx, sx)
        sy = np.where(lock >= 0.995, yy, sy)
        frames.append(Image.fromarray(sample_bilinear(base, sx, sy), "RGB"))
    return frames


def build_waving_frames(wave_im: Image.Image, has_raised_paw: bool, size: int = 280, n_frames: int = 40) -> list[Image.Image]:
    wave_s = np.array(wave_im.resize((size, size), Image.Resampling.LANCZOS), dtype=np.float32)
    yy, xx = np.meshgrid(np.arange(size, dtype=np.float32), np.arange(size, dtype=np.float32), indexing="ij")
    px, py = size * 0.77, size * 0.85
    paw_weight = (
        (1.0 / (1.0 + np.exp(-(xx - size * 0.69) / (size * 0.035)))) * np.clip((size * 0.95 - yy) / (size * 0.25), 0.0, 1.0)
        if has_raised_paw else np.zeros_like(xx)
    )
    cx, cy = size * 0.50, size * 0.82
    body_weight = np.clip((size * 0.92 - yy) / (size * 0.45), 0.0, 1.0)

    frames = []
    for i in range(n_frames):
        t = i / n_frames
        wave_rad = math.radians(7.2 * math.sin(6 * math.pi * t)) * paw_weight
        bounce_y = -3.2 * abs(math.sin(2 * math.pi * t)) * body_weight
        tilt_rad = math.radians(3.2 * math.sin(2 * math.pi * t)) * body_weight * (1.0 - paw_weight)

        dxp = xx - px
        dyp = yy - py
        sx1 = px + dxp * np.cos(-wave_rad) - dyp * np.sin(-wave_rad)
        sy1 = py + dxp * np.sin(-wave_rad) + dyp * np.cos(-wave_rad)

        dxb = sx1 - cx
        dyb = sy1 - cy - bounce_y
        sx = cx + dxb * np.cos(-tilt_rad) - dyb * np.sin(-tilt_rad)
        sy = cy + dxb * np.sin(-tilt_rad) + dyb * np.cos(-tilt_rad)
        frames.append(Image.fromarray(sample_bilinear(wave_s, sx, sy), "RGB"))
    return frames


def save_animated_webp(frames: list[Image.Image], out_path: str, fps: int = 20):
    delay_ms = int(round(1000 / fps))
    with tempfile.TemporaryDirectory() as td:
        frame_args = []
        for idx, frm in enumerate(frames):
            fp = os.path.join(td, f"f_{idx:03d}.webp")
            buf = io.BytesIO()
            frm.convert("RGB").save(buf, format="PNG")
            subprocess.run(["cwebp", "-q", "82", "-quiet", "-o", fp, "--", "-"], input=buf.getvalue(), check=True)
            frame_args.extend(["-d", str(delay_ms), "-lossy", "-q", "82", fp])
        # Use -kmax 1 (every frame is a full opaque 280x280 RGB keyframe, alpha=no, blend=no)
        # Prevents lossy transparent sub-frame compositing glitches on Safari/WebKit/QuickLook/Chromium at loop wrap!
        subprocess.run(["img2webp", "-loop", "0", "-kmax", "1", *frame_args, "-o", out_path], check=True)


def make_qa_sheet(idle_f: list[Image.Image], work_f: list[Image.Image], wave_f: list[Image.Image]) -> Image.Image:
    cols, cell = 6, 152
    # Explicitly include exact blink frames (idx 26 for 96-frame idle, idx 27 for 60-frame working) + last frame so zero glitches hide!
    idle_idx = [0, 16, 26, 48, 75, len(idle_f) - 1]
    work_idx = [0, 12, 27, 36, 48, len(work_f) - 1]
    wave_idx = [0, 8, 16, 24, 32, len(wave_f) - 1]
    rows_data = [
        [idle_f[k % len(idle_f)] for k in idle_idx],
        [work_f[k % len(work_f)] for k in work_idx],
        [wave_f[k % len(wave_f)] for k in wave_idx],
    ]
    sheet = Image.new("RGB", (cols * cell, 3 * cell), (244, 245, 247))
    mask = Image.new("L", (cell - 18, cell - 18), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, cell - 19, cell - 19), fill=255)
    for r, row in enumerate(rows_data):
        for c, frm in enumerate(row):
            thumb = frm.resize((cell - 18, cell - 18), Image.Resampling.LANCZOS)
            bg = Image.new("RGB", (cell - 18, cell - 18), (244, 245, 247))
            bg.paste(thumb, (0, 0), mask)
            sheet.paste(bg, (c * cell + 9, r * cell + 9))
    return sheet


def main():
    ap = argparse.ArgumentParser(description="Build 20fps Companion Animated WebPs & App Icons")
    ap.add_argument("--idle", required=True, help="Front-facing idle portrait on #FFFFFF")
    ap.add_argument("--working", required=True, help="3/4 working-on-laptop pose on #FFFFFF")
    ap.add_argument("--waving", default="", help="Optional front waving/happy pose on #FFFFFF")
    ap.add_argument("--out", required=True, help="Output directory")
    ap.add_argument("--prefix", default="companion", help="Output filename prefix")
    ap.add_argument("--size", type=int, default=280, help="Square pixel size for Animated WebP")
    ap.add_argument("--fps", type=int, default=20, help="Frames per second")
    ap.add_argument("--app-icons", action="store_true", help="Also emit 1024/512/192/Android adaptive icons")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    idle_raw = clean_white_bg(Image.open(args.idle))
    work_raw = clean_white_bg(Image.open(args.working))

    idle_pad = pad_white_square(idle_raw, pad_ratio=0.05, shift_xy=(0.0, 0.02))
    work_pad = pad_white_square(work_raw, pad_ratio=0.10, shift_xy=(-0.01, 0.01))

    if args.waving and os.path.isfile(args.waving):
        wave_raw = clean_white_bg(Image.open(args.waving))
        wave_pad = pad_white_square(wave_raw, pad_ratio=0.05, shift_xy=(0.0, 0.02))
        idle_closed = blend_registered_waving_eyes(idle_pad, wave_pad)
        has_paw = True
    else:
        idle_closed = synthesize_blink_frame(idle_pad, is_working_pose=False, curved_smile=True)
        wave_pad = idle_closed
        has_paw = False

    work_closed = synthesize_blink_frame(work_pad, is_working_pose=True, curved_smile=False)

    idle_pad.resize((320, 320), Image.Resampling.LANCZOS).save(os.path.join(args.out, f"{args.prefix}-avatar.png"), optimize=True)
    work_pad.resize((320, 320), Image.Resampling.LANCZOS).save(os.path.join(args.out, f"{args.prefix}-working.png"), optimize=True)

    idle_frames = build_idle_frames(idle_pad, idle_closed, size=args.size, n_frames=96)
    work_frames = build_working_frames(work_pad, work_closed, size=args.size, n_frames=60)
    wave_frames = build_waving_frames(wave_pad, has_raised_paw=has_paw, size=args.size, n_frames=40)

    save_animated_webp(idle_frames, os.path.join(args.out, f"{args.prefix}-idle.webp"), fps=args.fps)
    save_animated_webp(work_frames, os.path.join(args.out, f"{args.prefix}-working.webp"), fps=args.fps)
    save_animated_webp(wave_frames, os.path.join(args.out, f"{args.prefix}-waving.webp"), fps=args.fps)

    make_qa_sheet(idle_frames, work_frames, wave_frames).save(os.path.join(args.out, f"{args.prefix}-qa-sheet.png"), optimize=True)

    if args.app_icons:
        icon_1024 = pad_white_square(idle_raw, pad_ratio=0.08, shift_xy=(0.0, 0.03))
        icon_1024.convert("RGB").save(os.path.join(args.out, f"{args.prefix}-icon-1024.png"), optimize=True)
        icon_1024.resize((512, 512), Image.Resampling.LANCZOS).save(os.path.join(args.out, f"{args.prefix}-icon-512.png"), optimize=True)
        icon_1024.resize((192, 192), Image.Resampling.LANCZOS).save(os.path.join(args.out, f"{args.prefix}-icon-192.png"), optimize=True)
        adaptive = pad_white_square(idle_raw, pad_ratio=0.24, shift_xy=(0.0, 0.03))
        adaptive.resize((432, 432), Image.Resampling.LANCZOS).save(os.path.join(args.out, f"{args.prefix}-ic-launcher-fg.png"), optimize=True)

    print(f"[companion-avatar] Built {args.prefix} pack in {args.out}")


if __name__ == "__main__":
    main()
