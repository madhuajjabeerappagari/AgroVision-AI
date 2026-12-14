"""Grad-CAM explainable AI and OpenCV visual leaf severity estimation."""

from __future__ import annotations

from typing import Optional, Tuple

import cv2
import numpy as np
import tensorflow as tf


def _find_base_and_last_conv(model: tf.keras.Model) -> Tuple[Optional[tf.keras.Model], str]:
    """Locate the MobileNetV2 backbone (if nested) and the last 4D conv/activation layer."""
    for layer in model.layers:
        if isinstance(layer, tf.keras.Model) and "mobilenet" in layer.name.lower():
            for sub in reversed(layer.layers):
                if isinstance(sub, (tf.keras.layers.Conv2D, tf.keras.layers.DepthwiseConv2D, tf.keras.layers.ReLU)):
                    return layer, sub.name

    for layer in reversed(model.layers):
        if isinstance(layer, (tf.keras.layers.Conv2D, tf.keras.layers.DepthwiseConv2D, tf.keras.layers.ReLU)):
            return None, layer.name

    raise ValueError("Could not locate a convolutional layer for Grad-CAM in the model.")


def compute_gradcam_heatmap(
    model: tf.keras.Model,
    preprocessed_batch: np.ndarray,
    class_index: Optional[int] = None,
) -> np.ndarray:
    """Compute a normalized [0, 1] Grad-CAM heatmap for a single preprocessed image batch (1, H, W, 3)."""
    base_model, target_layer_name = _find_base_and_last_conv(model)

    if base_model is None:
        grad_model = tf.keras.Model(
            inputs=model.inputs,
            outputs=[model.get_layer(target_layer_name).output, model.output],
        )
        with tf.GradientTape() as tape:
            inputs_tensor = tf.cast(preprocessed_batch, tf.float32)
            conv_outputs, predictions = grad_model(inputs_tensor, training=False)
            if isinstance(predictions, list):
                predictions = predictions[0]
            if class_index is None:
                class_index = int(tf.argmax(predictions[0]))
            loss = predictions[:, class_index]
        grads = tape.gradient(loss, conv_outputs)
    else:
        base_idx = model.layers.index(base_model)
        pre_layers = model.layers[:base_idx]
        post_layers = model.layers[base_idx + 1 :]

        target_layer = base_model.get_layer(target_layer_name)
        feature_extractor = tf.keras.Model(
            inputs=base_model.inputs,
            outputs=[target_layer.output, base_model.output],
        )

        x = tf.cast(preprocessed_batch, tf.float32)
        for layer in pre_layers:
            if isinstance(layer, tf.keras.layers.InputLayer):
                continue
            # Skip random data augmentation layers during inference
            if "random" in layer.name.lower() or "augmentation" in layer.name.lower():
                continue
            x = layer(x, training=False)

        with tf.GradientTape() as tape:
            conv_outputs, base_out = feature_extractor(x, training=False)
            tape.watch(conv_outputs)
            head_x = base_out
            for layer in post_layers:
                head_x = layer(head_x, training=False)
            predictions = head_x
            if class_index is None:
                class_index = int(tf.argmax(predictions[0]))
            loss = predictions[:, class_index]

        grads = tape.gradient(loss, conv_outputs)

    if grads is None:
        return np.zeros((7, 7), dtype=np.float32)

    pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))
    conv_map = conv_outputs[0]
    heatmap = tf.reduce_sum(conv_map * pooled_grads, axis=-1)
    heatmap = tf.maximum(heatmap, 0)
    max_val = tf.reduce_max(heatmap)
    if float(max_val) > 1e-8:
        heatmap = heatmap / max_val
    return heatmap.numpy().astype(np.float32)


def overlay_gradcam_on_image(
    rgb_image: np.ndarray,
    heatmap: np.ndarray,
    alpha: float = 0.42,
) -> np.ndarray:
    """Overlay Grad-CAM heatmap onto a 224x224 uint8 RGB image and return RGB uint8 visualization."""
    h, w = rgb_image.shape[:2]
    resized_map = cv2.resize(heatmap, (w, h))
    heatmap_uint8 = np.uint8(255 * np.clip(resized_map, 0.0, 1.0))
    jet_bgr = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)
    jet_rgb = cv2.cvtColor(jet_bgr, cv2.COLOR_BGR2RGB)
    overlay = cv2.addWeighted(rgb_image.astype(np.uint8), 1.0 - alpha, jet_rgb, alpha, 0)
    return overlay


def _segment_leaf_tissues(rgb_image: np.ndarray) -> dict:
    """Segment leaf pixels into healthy green, chlorotic (yellow), and necrotic/discolored regions."""
    hsv = cv2.cvtColor(rgb_image.astype(np.uint8), cv2.COLOR_RGB2HSV)
    hue = hsv[:, :, 0]
    sat = hsv[:, :, 1]
    val = hsv[:, :, 2]

    leaf_mask = (sat > 25) & (val > 25)
    healthy_green = leaf_mask & (hue >= 35) & (hue <= 85) & (sat >= 40) & (val >= 35)
    chlorosis_mask = leaf_mask & (~healthy_green) & (hue >= 18) & (hue < 35) & (val >= 70)
    necrosis_mask = leaf_mask & (~healthy_green) & (~chlorosis_mask)

    return {
        "leaf_mask": leaf_mask,
        "healthy_green": healthy_green,
        "chlorosis_mask": chlorosis_mask,
        "necrosis_mask": necrosis_mask,
        "symptomatic_mask": leaf_mask & (~healthy_green),
    }


def render_severity_lesion_overlay(rgb_image: np.ndarray, is_healthy: bool) -> np.ndarray:
    """Render an RGB overlay highlighting chlorotic (amber) and necrotic (red) leaf zones."""
    base = (rgb_image.astype(np.float32) * 0.55).astype(np.uint8)
    if is_healthy:
        return rgb_image.astype(np.uint8)

    seg = _segment_leaf_tissues(rgb_image)
    out = base.copy()
    # Healthy green slightly tinted green
    out[seg["healthy_green"]] = np.clip(
        rgb_image[seg["healthy_green"]].astype(np.float32) * 0.75 + np.array([0, 45, 0]), 0, 255
    ).astype(np.uint8)
    # Chlorosis in bright amber-yellow
    out[seg["chlorosis_mask"]] = np.array([250, 204, 21], dtype=np.uint8)
    # Necrosis / dark lesions in crimson red
    out[seg["necrosis_mask"]] = np.array([220, 38, 38], dtype=np.uint8)
    return out


def estimate_visual_severity(
    rgb_image: np.ndarray,
    heatmap: np.ndarray,
    is_healthy: bool,
) -> dict:
    """Estimate visual disease severity (Low/Medium/High) and tissue breakdown via OpenCV + Grad-CAM."""
    limitation_note = (
        "Visual severity is an image-level heuristic derived from symptomatic leaf discoloration "
        "(chlorotic yellow and necrotic brown/black HSV regions) within the segmented leaf area and "
        "Grad-CAM activation. It does not measure whole-plant canopy loss, root health, or internal "
        "infection, and may be affected by harsh shadows, background soil, or camera glare."
    )

    seg = _segment_leaf_tissues(rgb_image)
    leaf_pixels = int(np.sum(seg["leaf_mask"]))

    if is_healthy:
        return {
            "severity_level": "Low",
            "severity_score": 0.0,
            "lesion_area_percent": 0.0,
            "healthy_tissue_percent": 100.0,
            "chlorosis_percent": 0.0,
            "necrosis_percent": 0.0,
            "gradcam_focus_percent": 0.0,
            "urgency_window": "Routine Monitoring",
            "severity_explanation": (
                "No significant symptomatic discoloration was attributed to disease because the model "
                "classified the leaf as healthy. " + limitation_note
            ),
        }

    resized_map = cv2.resize(heatmap, (rgb_image.shape[1], rgb_image.shape[0]))
    if leaf_pixels < 100:
        gradcam_focus = float(np.mean(resized_map > 0.55))
        score = min(100.0, round(gradcam_focus * 100.0, 2))
        lesion_pct = score
        chlorosis_pct = 0.0
        necrosis_pct = score
        healthy_pct = round(max(0.0, 100.0 - score), 2)
    else:
        lesion_ratio = float(np.sum(seg["symptomatic_mask"])) / float(leaf_pixels)
        chlorosis_ratio = float(np.sum(seg["chlorosis_mask"])) / float(leaf_pixels)
        necrosis_ratio = float(np.sum(seg["necrosis_mask"])) / float(leaf_pixels)
        healthy_ratio = float(np.sum(seg["healthy_green"])) / float(leaf_pixels)
        gradcam_focus = float(np.mean(resized_map[seg["leaf_mask"]] > 0.45))

        score = min(100.0, round((0.7 * lesion_ratio + 0.3 * gradcam_focus) * 100.0, 2))
        lesion_pct = round(lesion_ratio * 100.0, 2)
        chlorosis_pct = round(chlorosis_ratio * 100.0, 2)
        necrosis_pct = round(necrosis_ratio * 100.0, 2)
        healthy_pct = round(healthy_ratio * 100.0, 2)

    if score < 20.0:
        level = "Low"
        urgency = "Monitor & Apply Cultural/Preventive Care"
    elif score < 50.0:
        level = "Medium"
        urgency = "Inspect Nearby Plants & Intervene Within 48 Hours"
    else:
        level = "High"
        urgency = "Immediate Action & Agronomist Confirmation Advised"

    return {
        "severity_level": level,
        "severity_score": round(score, 2),
        "lesion_area_percent": lesion_pct,
        "healthy_tissue_percent": healthy_pct,
        "chlorosis_percent": chlorosis_pct,
        "necrosis_percent": necrosis_pct,
        "gradcam_focus_percent": round(gradcam_focus * 100.0, 2),
        "urgency_window": urgency,
        "severity_explanation": (
            f"Estimated {level} visual severity ({round(score, 1)}% composite score; "
            f"{lesion_pct:.1f}% discolored leaf tissue: {chlorosis_pct:.1f}% chlorosis, "
            f"{necrosis_pct:.1f}% necrosis). " + limitation_note
        ),
    }
