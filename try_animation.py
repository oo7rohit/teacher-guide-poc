from __future__ import annotations

import math
import random
import numpy as np
import manimpango
from manim import *

# ==============================================================================
# RENDER & FRAME CONFIGURATION (9:16 Vertical Reel)
# ==============================================================================
config.frame_width = 9.0
config.frame_height = 16.0

# Reproducible randomness for packet lanes and glitch glyphs
RANDOM_SEED = 42
random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)

# ==============================================================================
# TWEAKABLE CONSTANTS
# ==============================================================================
# Exact beat durations (sum = 21.0s)
BEAT_DURATIONS = {
    "beat_1": 4.0,  # 0-4s:   Packet flood
    "beat_2": 4.0,  # 4-8s:   Packets are just pulses
    "beat_3": 4.0,  # 8-12s:  Sampling at the exact same speed
    "beat_4": 4.0,  # 12-16s: Clock drift & bit flips
    "beat_5": 3.0,  # 16-19s: Decoded message turns to gibberish
    "beat_6": 2.0,  # 19-21s: Calm reset & metronome
}

# Color palette (strictly dark navy, cyan, soft white, amber, red-magenta)
BG_COLOR = "#0B0F1A"
SIGNAL_COLOR = "#00E5FF"       # Healthy signal (cyan)
LIGHT_SHIFT_COLOR = "#B8F8FF"  # Subtle cyan-white shift for optical light
TEXT_COLOR = "#F0F4F8"         # Soft white
SAMPLER_COLOR = "#FFB800"      # Sampler / clock (amber)
ERROR_COLOR = "#FF3B6B"        # Errors / corrupted bits (red-magenta)

# Safe vertical action band (leaves top ~12% and bottom ~20% clear for Reel UI)
SAFE_TOP_Y = 5.8
SAFE_BOTTOM_Y = -4.6

# Beat 1: Packet flood parameters
PACKET_COUNT = 72
LANE_Y_POSITIONS = [1.45, 0.75, 0.05, -0.65]
PACKET_MIN_SPEED = 2.6
PACKET_MAX_SPEED = 5.4
TARGET_PACKETS_PER_SEC_M = 4.8  # Counter climbs to 4.8M

# Beats 2-4: Square-wave & sampling parameters
WIRE_LEFT_X = -3.7
WIRE_RIGHT_X = 3.7
WIRE_CENTER_Y = 0.85
WAVE_AMPLITUDE = 0.62
BIT_WIDTH = 1.15
BIT_PERIOD = 0.80  # 1.25 bits/sec visual cadence (5 ticks per 4s beat)

# Deterministic bitstream (k=5..9 sampled cleanly; k=10..15 engineered for flips)
BITS_STREAM = [
    1, 0, 1, 1, 0,           # k = 0..4   (Beat 2 scrolling)
    1, 0, 1, 1, 0,           # k = 5..9   (Beat 3 healthy sampling)
    1, 0, 1, 0, 1, 0,        # k = 10..15 (Beat 4 drift & boundary crossings)
    1, 1, 0, 1, 0, 0, 1, 0, 1, 1, 0,
]

# Beat 4: Visual sampler drift trajectory (in world units; half-bit = 0.575)
DRIFT_KEYFRAMES = {
    "early_safe": -0.28,     # Sample 6 (k=10): shifted early, still inside bit
    "early_flip": -0.72,     # Sample 7 (k=11): crosses left boundary -> flips!
    "late_safe": 0.42,       # Sample 8 (k=12): swings late, near right edge
    "late_flip_1": 0.76,     # Sample 9 (k=13): crosses right boundary -> flips!
    "late_flip_2": 0.86,     # Sample 10 (k=14): crosses right boundary -> flips!
}

# Beat 5: Message corruption parameters
CLEAN_MESSAGE = "SEE YOU AT 7 PM"
GLITCH_POOL = ["#", "@", "%", "&", "?", "0", "1", "/", "\\", "~", "▒"]
MAX_CORRUPTION = 0.94

# Beat 6: Metronome parameters
METRONOME_FREQ_HZ = 1.25     # Matches 0.80s bit cadence from Beat 3
METRONOME_MAX_ANGLE = 25 * DEGREES


# ==============================================================================
# HELPER UTILITIES
# ==============================================================================
def resolve_monospace_font() -> str:
    """Return an installed monospace font with a safe generic fallback."""
    candidates = [
        "JetBrains Mono",
        "Fira Code",
        "SF Mono",
        "DejaVu Sans Mono",
        "Menlo",
        "Consolas",
        "Liberation Mono",
        "Monospace",
    ]
    try:
        installed = set(manimpango.list_fonts())
        for font_name in candidates:
            if font_name in installed:
                return font_name
    except Exception:
        pass
    return "Monospace"


MONO_FONT = resolve_monospace_font()


def mono_text(
    content: str,
    font_size: int = 24,
    color: str = TEXT_COLOR,
    weight: str = NORMAL,
    opacity: float = 1.0,
) -> Text:
    """Create a monospace Text mobject (never uses Tex/MathTex)."""
    txt = Text(
        content,
        font=MONO_FONT,
        font_size=font_size,
        color=color,
        weight=weight,
    )
    txt.set_opacity(opacity)
    return txt


def build_glow_curve(
    color: str = SIGNAL_COLOR,
    base_width: float = 3.5,
    layers: int = 4,
    max_width: float = 16.0,
    max_opacity: float = 0.22,
) -> VGroup:
    """
    Create a VGroup containing stacked low-opacity wider strokes behind a crisp
    foreground stroke to simulate a clean neon glow.
    """
    group = VGroup()
    for i in range(layers):
        frac = i / max(layers - 1, 1)
        width = interpolate(max_width, base_width + 2.5, frac)
        opacity = interpolate(max_opacity * 0.35, max_opacity, frac)
        glow_layer = VMobject()
        glow_layer.set_stroke(color=color, width=width, opacity=opacity)
        glow_layer.set_fill(opacity=0)
        group.add(glow_layer)

    core = VMobject()
    core.set_stroke(color=color, width=base_width, opacity=1.0)
    core.set_fill(opacity=0)
    group.add(core)
    return group


def update_glow_curve(
    group: VGroup,
    points: list[np.ndarray],
    color: str | None = None,
    opacity: float = 1.0,
    max_opacity: float = 0.22,
) -> None:
    """Update vertices, color, and opacity across all glow layers and core."""
    n_layers = len(group) - 1
    for idx, sub in enumerate(group):
        if len(points) >= 2:
            sub.set_points_as_corners(points)
        else:
            sub.clear_points()

        if color is not None:
            sub.set_stroke(color=color)

        if idx < n_layers:
            frac = idx / max(n_layers - 1, 1)
            layer_op = interpolate(max_opacity * 0.35, max_opacity, frac) * opacity
            sub.set_stroke(opacity=layer_op)
        else:
            sub.set_stroke(opacity=opacity)


def wrap_with_glow(
    mobject: VMobject,
    color: str | None = None,
    layers: int = 3,
    max_width: float = 14.0,
    max_opacity: float = 0.22,
) -> VGroup:
    """Wrap any static VMobject with stacked background stroke copies for glow."""
    glow_color = color if color is not None else mobject.get_stroke_color()
    base_width = mobject.get_stroke_width()
    group = VGroup()
    for i in range(layers):
        frac = i / max(layers - 1, 1)
        copy = mobject.copy()
        copy.set_fill(opacity=0)
        copy.set_stroke(
            color=glow_color,
            width=interpolate(max_width, base_width + 2.0, frac),
            opacity=interpolate(max_opacity * 0.35, max_opacity, frac),
        )
        group.add(copy)
    group.add(mobject)
    return group


def bit_y_level(bit_val: int) -> float:
    """Map logical 1/0 to waveform Y coordinate."""
    return WIRE_CENTER_Y + (WAVE_AMPLITUDE if bit_val == 1 else -WAVE_AMPLITUDE)


def compute_square_wave_points(u: float) -> list[np.ndarray]:
    """
    Build piecewise-orthogonal square-wave polyline points clipped to
    [WIRE_LEFT_X, WIRE_RIGHT_X] at normalized scroll time u = t_rel / BIT_PERIOD.
    """
    k_min = int(math.floor(u + WIRE_LEFT_X / BIT_WIDTH)) - 1
    k_max = int(math.ceil(u + WIRE_RIGHT_X / BIT_WIDTH)) + 1

    pts: list[np.ndarray] = []
    for k in range(k_min, k_max + 1):
        bit_val = BITS_STREAM[k % len(BITS_STREAM)]
        y_curr = bit_y_level(bit_val)

        x0 = (k - u) * BIT_WIDTH
        x1 = (k + 1.0 - u) * BIT_WIDTH

        if x1 < WIRE_LEFT_X or x0 > WIRE_RIGHT_X:
            continue

        x0_c = max(x0, WIRE_LEFT_X)
        x1_c = min(x1, WIRE_RIGHT_X)

        if not pts:
            pts.append(np.array([x0_c, y_curr, 0.0]))
        else:
            # Vertical edge from previous bit level to current bit level
            if abs(pts[-1][1] - y_curr) > 1e-5:
                pts.append(np.array([x0_c, y_curr, 0.0]))

        pts.append(np.array([x1_c, y_curr, 0.0]))

    return pts


# ==============================================================================
# MAIN SCENE
# ==============================================================================
class PacketsAndSampling(Scene):
    def construct(self) -> None:
        self.camera.background_color = BG_COLOR
        self._build_subtle_backdrop()

        # Execute the 6 beats sequentially; each enforces exact end timing
        self.beat_1()
        self.beat_2()
        self.beat_3()
        self.beat_4()
        self.beat_5()
        self.beat_6()

    def _build_subtle_backdrop(self) -> None:
        """Add an ultra-quiet architectural grid inside the safe vertical frame."""
        grid = VGroup()
        for x in np.arange(-4.0, 4.5, 1.0):
            line = Line(
                start=[x, SAFE_BOTTOM_Y, 0],
                end=[x, SAFE_TOP_Y, 0],
                stroke_color=TEXT_COLOR,
                stroke_width=0.5,
                stroke_opacity=0.04,
            )
            grid.add(line)
        for y in np.arange(-4.0, 6.0, 1.0):
            line = Line(
                start=[-4.2, y, 0],
                end=[4.2, y, 0],
                stroke_color=TEXT_COLOR,
                stroke_width=0.5,
                stroke_opacity=0.04,
            )
            grid.add(line)
        self.add(grid)

    def _make_endpoint_node(self, x_pos: float, is_device: bool) -> VGroup:
        """Build a minimal abstract device or server node from primitives."""
        shell = RoundedRectangle(
            width=0.92,
            height=1.55,
            corner_radius=0.16,
            stroke_color=TEXT_COLOR,
            stroke_width=2.0,
            stroke_opacity=0.75,
            fill_color=BG_COLOR,
            fill_opacity=0.95,
        )
        group = VGroup(shell)
        if is_device:
            screen = RoundedRectangle(
                width=0.68,
                height=1.08,
                corner_radius=0.08,
                stroke_color=SIGNAL_COLOR,
                stroke_width=1.2,
                stroke_opacity=0.45,
                fill_opacity=0,
            ).shift(UP * 0.10)
            dot = Dot(point=[0, -0.58, 0], radius=0.045, color=SIGNAL_COLOR)
            group.add(screen, dot)
        else:
            for idx, dy in enumerate([0.36, 0.0, -0.36]):
                slot = RoundedRectangle(
                    width=0.64,
                    height=0.22,
                    corner_radius=0.05,
                    stroke_color=SIGNAL_COLOR,
                    stroke_width=1.2,
                    stroke_opacity=0.45,
                    fill_opacity=0,
                ).shift(UP * dy)
                led = Dot(
                    point=[-0.20, dy, 0],
                    radius=0.032,
                    color=SIGNAL_COLOR if idx != 1 else SAMPLER_COLOR,
                )
                group.add(slot, led)

        group.move_to([x_pos, 0.40, 0])
        return group

    def _pad_and_log(self, beat_name: str, target_end_time: float) -> None:
        """Pad with self.wait() if needed so the beat ends at the exact second."""
        remaining = target_end_time - self.renderer.time
        if remaining > 1e-4:
            self.wait(remaining)
        print(
            f"[{beat_name}] elapsed time: {self.renderer.time:.3f}s "
            f"(target: {target_end_time:.3f}s)"
        )

    # --------------------------------------------------------------------------
    # BEAT 1 (0.0s - 4.0s): Packet flood
    # --------------------------------------------------------------------------
    def beat_1(self) -> None:
        beat_start = self.renderer.time
        target_end = beat_start + BEAT_DURATIONS["beat_1"]

        left_device = self._make_endpoint_node(-3.45, is_device=True)
        right_node = self._make_endpoint_node(3.45, is_device=False)

        lane_left_x = -2.85
        lane_right_x = 2.85
        lane_span = lane_right_x - lane_left_x

        lane_guides = VGroup()
        for y in LANE_Y_POSITIONS:
            guide = Line(
                start=[lane_left_x, y, 0],
                end=[lane_right_x, y, 0],
                stroke_color=SIGNAL_COLOR,
                stroke_width=1.0,
                stroke_opacity=0.14,
            )
            lane_guides.add(guide)

        # Create ~72 translucent cyan packets streaming bi-directionally
        packets_group = VGroup()
        packet_specs = []
        for i in range(PACKET_COUNT):
            lane_idx = i % len(LANE_Y_POSITIONS)
            y = LANE_Y_POSITIONS[lane_idx]
            direction = 1.0 if lane_idx % 2 == 0 else -1.0
            width = random.uniform(0.20, 0.42)
            speed = random.uniform(PACKET_MIN_SPEED, PACKET_MAX_SPEED)
            phase = random.uniform(0.0, lane_span)
            base_op = random.uniform(0.32, 0.72)

            pkt = RoundedRectangle(
                width=width,
                height=0.11,
                corner_radius=0.035,
                stroke_color=SIGNAL_COLOR,
                stroke_width=1.2,
                stroke_opacity=base_op,
                fill_color=SIGNAL_COLOR,
                fill_opacity=base_op * 0.45,
            )
            packets_group.add(pkt)
            packet_specs.append((pkt, y, direction, speed, phase, base_op))

        # Hero packet on lane 1 that will survive into Beat 2
        hero_packet = RoundedRectangle(
            width=0.38,
            height=0.13,
            corner_radius=0.04,
            stroke_color=SIGNAL_COLOR,
            stroke_width=2.0,
            stroke_opacity=0.95,
            fill_color=SIGNAL_COLOR,
            fill_opacity=0.55,
        )
        hero_packet.move_to([0.0, LANE_Y_POSITIONS[1], 0])

        # Top-center counter (2 labels total)
        counter_header = mono_text(
            "PACKETS / SEC", font_size=22, color=TEXT_COLOR, opacity=0.75
        ).move_to([0.0, 3.35, 0])

        rate_tracker = ValueTracker(0.05)
        stream_clock = ValueTracker(0.0)
        visibility_tracker = ValueTracker(0.0)

        def format_rate(val_millions: float) -> str:
            if val_millions < 1.0:
                return f"{int(val_millions * 1_000_000):,}"
            return f"{val_millions:.1f}M"

        counter_value = always_redraw(
            lambda: mono_text(
                format_rate(rate_tracker.get_value()),
                font_size=52,
                color=SIGNAL_COLOR,
                weight=BOLD,
                opacity=visibility_tracker.get_value(),
            ).move_to([0.0, 2.68, 0])
        )

        def update_packets(mob: VGroup) -> None:
            t = stream_clock.get_value()
            vis = visibility_tracker.get_value()
            for pkt, y, direction, speed, phase, base_op in packet_specs:
                offset = (phase + direction * speed * t) % lane_span
                x = lane_left_x + offset
                # Smooth fade near the left/right endpoint nodes
                edge_dist = min(x - lane_left_x, lane_right_x - x)
                edge_fade = np.clip(edge_dist / 0.45, 0.0, 1.0)
                op = base_op * edge_fade * vis
                pkt.move_to([x, y, 0])
                pkt.set_stroke(opacity=op)
                pkt.set_fill(opacity=op * 0.45)

        packets_group.add_updater(update_packets)
        update_packets(packets_group)

        self.add(
            lane_guides,
            packets_group,
            left_device,
            right_node,
            counter_header,
            counter_value,
        )

        # 0.0s - 0.6s: Smooth entrance
        self.play(
            FadeIn(left_device, shift=RIGHT * 0.2, rate_func=smooth),
            FadeIn(right_node, shift=LEFT * 0.2, rate_func=smooth),
            FadeIn(lane_guides, rate_func=smooth),
            FadeIn(counter_header, shift=DOWN * 0.15, rate_func=smooth),
            visibility_tracker.animate(rate_func=smooth).set_value(1.0),
            stream_clock.animate(rate_func=linear).set_value(0.6),
            rate_tracker.animate(rate_func=smooth).set_value(0.65),
            run_time=0.6,
        )

        # 0.6s - 4.0s: Continuous bi-directional flood while counter climbs into millions
        self.play(
            stream_clock.animate(rate_func=linear).set_value(4.0),
            rate_tracker.animate(rate_func=smooth).set_value(TARGET_PACKETS_PER_SEC_M),
            run_time=3.4,
        )

        # Store references needed by Beat 2
        self._b1_refs = {
            "left_device": left_device,
            "right_node": right_node,
            "lane_guides": lane_guides,
            "packets_group": packets_group,
            "counter_header": counter_header,
            "counter_value": counter_value,
            "visibility_tracker": visibility_tracker,
            "stream_clock": stream_clock,
            "hero_packet": hero_packet,
        }
        self._pad_and_log("beat_1", target_end)

    # --------------------------------------------------------------------------
    # BEAT 2 (4.0s - 8.0s): Packets are just pulses
    # --------------------------------------------------------------------------
    def beat_2(self) -> None:
        beat_start = self.renderer.time
        target_end = beat_start + BEAT_DURATIONS["beat_2"]
        refs = self._b1_refs

        hero_packet: RoundedRectangle = refs["hero_packet"]
        hero_packet.set_opacity(0.0)
        self.add(hero_packet)

        # Trackers driving the scrolling square wave (t_rel = 0 at t = 4.0s)
        wave_clock = ValueTracker(0.0)
        wave_opacity = ValueTracker(0.0)
        wire_tint = ValueTracker(0.0)  # 0.0 = cyan (#00E5FF), 1.0 = light (#B8F8FF)

        wave_glow = build_glow_curve(color=SIGNAL_COLOR, base_width=3.6)

        def update_wave(mob: VGroup) -> None:
            u = wave_clock.get_value() / BIT_PERIOD
            pts = compute_square_wave_points(u)
            col = interpolate_color(
                ManimColor(SIGNAL_COLOR),
                ManimColor(LIGHT_SHIFT_COLOR),
                wire_tint.get_value(),
            )
            update_glow_curve(
                mob,
                pts,
                color=col,
                opacity=wave_opacity.get_value(),
                max_opacity=0.26,
            )

        wave_glow.add_updater(update_wave)
        update_wave(wave_glow)

        # Floating "1" and "0" labels hovering above each pulse plateau/trough
        def build_pulse_bit_labels() -> VGroup:
            group = VGroup()
            op_master = wave_opacity.get_value()
            if op_master <= 0.02:
                return group
            u = wave_clock.get_value() / BIT_PERIOD
            k_min = int(math.floor(u + WIRE_LEFT_X / BIT_WIDTH))
            k_max = int(math.ceil(u + WIRE_RIGHT_X / BIT_WIDTH))
            for k in range(k_min, k_max + 1):
                x_center = (k + 0.5 - u) * BIT_WIDTH
                if abs(x_center) > 3.25:
                    continue
                edge_fade = np.clip((3.25 - abs(x_center)) / 0.45, 0.0, 1.0)
                bit_val = BITS_STREAM[k % len(BITS_STREAM)]
                y_pos = bit_y_level(bit_val) + 0.30
                lbl = mono_text(
                    str(bit_val),
                    font_size=20,
                    color=TEXT_COLOR,
                    opacity=0.78 * edge_fade * op_master,
                )
                lbl.move_to([x_center, y_pos, 0])
                group.add(lbl)
            return group

        pulse_labels = always_redraw(build_pulse_bit_labels)
        self.add(wave_glow, pulse_labels)

        # 4.0s - 5.1s (1.1s): Fade out network flood; isolate and unfold hero packet
        unfolded_wire = RoundedRectangle(
            width=WIRE_RIGHT_X - WIRE_LEFT_X,
            height=0.04,
            corner_radius=0.02,
            stroke_color=SIGNAL_COLOR,
            stroke_width=2.0,
            stroke_opacity=0.85,
            fill_color=SIGNAL_COLOR,
            fill_opacity=0.45,
        ).move_to([0.0, WIRE_CENTER_Y, 0])

        self.play(
            FadeOut(refs["left_device"], shift=LEFT * 0.3, rate_func=smooth),
            FadeOut(refs["right_node"], shift=RIGHT * 0.3, rate_func=smooth),
            FadeOut(refs["lane_guides"], rate_func=smooth),
            FadeOut(refs["counter_header"], rate_func=smooth),
            refs["visibility_tracker"].animate(rate_func=smooth).set_value(0.0),
            refs["stream_clock"].animate(rate_func=linear).set_value(5.1),
            hero_packet.animate(rate_func=smooth).set_opacity(1.0).scale(1.45).move_to([0.0, WIRE_CENTER_Y, 0]),
            run_time=1.1,
        )

        # Clean up Beat 1 flood mobjects
        refs["packets_group"].clear_updaters()
        self.remove(
            refs["left_device"],
            refs["right_node"],
            refs["lane_guides"],
            refs["packets_group"],
            refs["counter_header"],
            refs["counter_value"],
        )

        # 5.1s - 6.0s (0.9s): Unfold packet into glowing horizontal pulse wire + "ELECTRICITY"
        elec_label = mono_text(
            "ELECTRICITY", font_size=24, color=SIGNAL_COLOR, opacity=0.90
        ).move_to([0.0, 3.25, 0])

        self.play(
            Transform(hero_packet, unfolded_wire, rate_func=smooth),
            wave_opacity.animate(rate_func=smooth).set_value(1.0),
            wave_clock.animate(rate_func=linear).set_value(0.9),
            FadeIn(elec_label, shift=DOWN * 0.1, rate_func=smooth),
            run_time=0.9,
        )
        self.remove(hero_packet)

        # 6.0s - 6.7s (0.7s): Steady square-wave scrolling under "ELECTRICITY"
        self.play(
            wave_clock.animate(rate_func=linear).set_value(1.6),
            run_time=0.7,
        )

        # 6.7s - 8.0s (1.3s): Subtle color shift to cyan-white & crossfade to "LIGHT"
        light_label = mono_text(
            "LIGHT", font_size=24, color=LIGHT_SHIFT_COLOR, opacity=0.95
        ).move_to([0.0, 3.25, 0])

        self.play(
            wave_clock.animate(rate_func=linear).set_value(2.9),
            wire_tint.animate(rate_func=smooth).set_value(1.0),
            ReplacementTransform(elec_label, light_label, rate_func=smooth),
            run_time=1.3,
        )

        self._wave_refs = {
            "wave_clock": wave_clock,
            "wave_opacity": wave_opacity,
            "wire_tint": wire_tint,
            "wave_glow": wave_glow,
            "pulse_labels": pulse_labels,
            "top_label": light_label,
        }
        self._pad_and_log("beat_2", target_end)

    # --------------------------------------------------------------------------
    # BEAT 3 (8.0s - 12.0s): Sampling at the exact same speed
    # --------------------------------------------------------------------------
    def beat_3(self) -> None:
        beat_start = self.renderer.time
        target_end = beat_start + BEAT_DURATIONS["beat_3"]
        wrefs = self._wave_refs

        wave_clock: ValueTracker = wrefs["wave_clock"]
        wire_tint: ValueTracker = wrefs["wire_tint"]

        # Trackers for sampler position (0.0 in Beat 3) and visibility
        sampler_x_tracker = ValueTracker(0.0)
        sampler_vis = ValueTracker(0.0)

        # Faint vertical guide ticks marking bit boundaries
        def build_boundary_ticks() -> VGroup:
            group = VGroup()
            vis = sampler_vis.get_value()
            if vis <= 0.02:
                return group
            u = wave_clock.get_value() / BIT_PERIOD
            k_min = int(math.floor(u + WIRE_LEFT_X / BIT_WIDTH))
            k_max = int(math.ceil(u + WIRE_RIGHT_X / BIT_WIDTH)) + 1
            for k in range(k_min, k_max + 1):
                x_bound = (k - u) * BIT_WIDTH
                if abs(x_bound) > 3.55:
                    continue
                edge_fade = np.clip((3.55 - abs(x_bound)) / 0.35, 0.0, 1.0)
                tick = DashedLine(
                    start=[x_bound, WIRE_CENTER_Y - 0.90, 0],
                    end=[x_bound, WIRE_CENTER_Y + 0.90, 0],
                    dash_length=0.08,
                    dashed_ratio=0.5,
                    stroke_color=TEXT_COLOR,
                    stroke_width=1.0,
                    stroke_opacity=0.22 * edge_fade * vis,
                )
                group.add(tick)
            return group

        boundary_ticks = always_redraw(build_boundary_ticks)

        # Glowing vertical amber sampler line
        sampler_glow = build_glow_curve(
            color=SAMPLER_COLOR, base_width=3.0, layers=3, max_width=13.0, max_opacity=0.26
        )

        def update_sampler_line(mob: VGroup) -> None:
            sx = sampler_x_tracker.get_value()
            pts = [
                np.array([sx, WIRE_CENTER_Y - 1.05, 0.0]),
                np.array([sx, WIRE_CENTER_Y + 1.15, 0.0]),
            ]
            update_glow_curve(
                mob,
                pts,
                color=SAMPLER_COLOR,
                opacity=sampler_vis.get_value(),
                max_opacity=0.26,
            )

        sampler_glow.add_updater(update_sampler_line)
        update_sampler_line(sampler_glow)

        # Matching sender/sampler metronome-style lock marker above sampler
        sender_tick_dot = Circle(
            radius=0.09,
            stroke_color=SIGNAL_COLOR,
            stroke_width=2.0,
            fill_color=SIGNAL_COLOR,
            fill_opacity=0.35,
        )
        receiver_tick_dot = Circle(
            radius=0.09,
            stroke_color=SAMPLER_COLOR,
            stroke_width=2.0,
            fill_color=SAMPLER_COLOR,
            fill_opacity=0.35,
        )
        lock_bridge = Line(
            start=[-0.22, 0, 0],
            end=[0.22, 0, 0],
            stroke_color=TEXT_COLOR,
            stroke_width=1.2,
            stroke_opacity=0.35,
        )
        lock_marker = VGroup(lock_bridge, sender_tick_dot, receiver_tick_dot)
        sender_tick_dot.move_to([-0.24, 0, 0])
        receiver_tick_dot.move_to([0.24, 0, 0])
        lock_marker.move_to([0.0, 2.38, 0])
        lock_marker.add_updater(
            lambda m: m.set_x(sampler_x_tracker.get_value())
        )

        # Stamped sample dots that stay anchored to their physical spot on the scrolling wave
        stamped_dots_group = VGroup()
        stamped_records: list[tuple[Dot, float, float]] = []

        def update_stamped_dots(mob: VGroup) -> None:
            u = wave_clock.get_value() / BIT_PERIOD
            vis = sampler_vis.get_value()
            for dot, u_stamp, x_stamp in stamped_records:
                # Physical x moves left at BIT_WIDTH per unit u
                x_curr = x_stamp - (u - u_stamp) * BIT_WIDTH
                if x_curr < WIRE_LEFT_X - 0.15:
                    dot.set_opacity(0.0)
                else:
                    fade = np.clip((x_curr - WIRE_LEFT_X) / 0.35, 0.0, 1.0)
                    dot.set_x(x_curr)
                    dot.set_opacity(0.95 * fade * vis)

        stamped_dots_group.add_updater(update_stamped_dots)

        # Top label (label 1) + RECEIVED BITS readout below wire (label 2)
        rate_label = mono_text(
            "SAMPLE RATE = SEND RATE", font_size=23, color=SAMPLER_COLOR, opacity=0.95
        ).move_to([0.0, 3.25, 0])

        rx_header = mono_text(
            "RECEIVED BITS", font_size=21, color=TEXT_COLOR, opacity=0.75
        ).move_to([0.0, -1.35, 0])

        # 10 horizontal slots for the 10 samples across Beats 3 and 4
        total_slots = 10
        slot_spacing = 0.72
        slot_start_x = -0.5 * (total_slots - 1) * slot_spacing
        slot_y = -2.05

        slot_frames = VGroup()
        for idx in range(total_slots):
            sx = slot_start_x + idx * slot_spacing
            box = RoundedRectangle(
                width=0.56,
                height=0.66,
                corner_radius=0.09,
                stroke_color=TEXT_COLOR,
                stroke_width=1.2,
                stroke_opacity=0.20,
                fill_color=BG_COLOR,
                fill_opacity=0.6,
            ).move_to([sx, slot_y, 0])
            slot_frames.add(box)

        received_badges = VGroup()

        self.add(
            boundary_ticks,
            sampler_glow,
            stamped_dots_group,
            lock_marker,
            rx_header,
            slot_frames,
            received_badges,
        )

        # Helper to fire one sample event and advance wave_clock by step_dt
        def fire_sample_and_advance(slot_idx: int, step_dt: float) -> None:
            u_now = wave_clock.get_value() / BIT_PERIOD
            sx_now = sampler_x_tracker.get_value()
            k_actual = int(math.floor(u_now + sx_now / BIT_WIDTH))
            sampled_bit = BITS_STREAM[k_actual % len(BITS_STREAM)]
            y_sig = bit_y_level(sampled_bit)

            # Stamp amber dot on waveform
            dot = Dot(point=[sx_now, y_sig, 0], radius=0.075, color=SAMPLER_COLOR)
            stamped_dots_group.add(dot)
            stamped_records.append((dot, u_now, sx_now))

            # Expanding amber pulse ring at sample point
            ring = Circle(
                radius=0.06,
                stroke_color=SAMPLER_COLOR,
                stroke_width=2.4,
                stroke_opacity=0.95,
            ).move_to([sx_now, y_sig, 0])
            self.add(ring)

            # Build healthy cyan bit badge in RECEIVED BITS row
            slot_x = slot_start_x + slot_idx * slot_spacing
            badge_box = RoundedRectangle(
                width=0.56,
                height=0.66,
                corner_radius=0.09,
                stroke_color=SIGNAL_COLOR,
                stroke_width=1.8,
                stroke_opacity=0.85,
                fill_color=SIGNAL_COLOR,
                fill_opacity=0.14,
            ).move_to([slot_x, slot_y, 0])
            badge_txt = mono_text(
                str(sampled_bit),
                font_size=28,
                color=SIGNAL_COLOR,
                weight=BOLD,
            ).move_to([slot_x, slot_y, 0])
            badge = VGroup(badge_box, badge_txt)
            received_badges.add(badge)

            # Dual lock pulse + wave scroll + ring expansion
            half_dt = step_dt * 0.5
            t_mid = wave_clock.get_value() + half_dt
            t_end = wave_clock.get_value() + step_dt

            self.play(
                wave_clock.animate(rate_func=linear).set_value(t_mid),
                ring.animate(rate_func=smooth).scale(5.5).set_stroke(opacity=0.0),
                FadeIn(badge, scale=1.18, rate_func=smooth),
                sender_tick_dot.animate(rate_func=smooth).scale(1.45).set_fill(opacity=0.95),
                receiver_tick_dot.animate(rate_func=smooth).scale(1.45).set_fill(opacity=0.95),
                run_time=half_dt,
            )
            self.remove(ring)

            self.play(
                wave_clock.animate(rate_func=linear).set_value(t_end),
                sender_tick_dot.animate(rate_func=smooth).scale(1.0 / 1.45).set_fill(opacity=0.35),
                receiver_tick_dot.animate(rate_func=smooth).scale(1.0 / 1.45).set_fill(opacity=0.35),
                run_time=half_dt,
            )

        # 8.0s - 8.4s (0.4s): Bring in sampler line, boundary ticks, lock marker, and labels
        self.play(
            wave_clock.animate(rate_func=linear).set_value(3.3),
            wire_tint.animate(rate_func=smooth).set_value(0.0),
            ReplacementTransform(wrefs["top_label"], rate_label, rate_func=smooth),
            sampler_vis.animate(rate_func=smooth).set_value(1.0),
            FadeIn(rx_header, rate_func=smooth),
            FadeIn(slot_frames, rate_func=smooth),
            run_time=0.4,
        )

        # 8.4s - 11.6s (4 x 0.8s = 3.2s): First 4 exact center-of-bit samples (k=5,6,7,8)
        for s_idx in range(4):
            fire_sample_and_advance(slot_idx=s_idx, step_dt=BIT_PERIOD)

        # 11.6s - 12.0s (0.4s): 5th sample (k=9) fires at 11.6s, completes at 12.0s
        fire_sample_and_advance(slot_idx=4, step_dt=0.4)

        self._sample_refs = {
            **wrefs,
            "top_label": rate_label,
            "sampler_x_tracker": sampler_x_tracker,
            "sampler_vis": sampler_vis,
            "boundary_ticks": boundary_ticks,
            "sampler_glow": sampler_glow,
            "lock_marker": lock_marker,
            "stamped_dots_group": stamped_dots_group,
            "stamped_records": stamped_records,
            "rx_header": rx_header,
            "slot_frames": slot_frames,
            "received_badges": received_badges,
            "slot_start_x": slot_start_x,
            "slot_spacing": slot_spacing,
            "slot_y": slot_y,
        }
        self._pad_and_log("beat_3", target_end)

    # --------------------------------------------------------------------------
    # BEAT 4 (12.0s - 16.0s): Drift & bit flips
    # --------------------------------------------------------------------------
    def beat_4(self) -> None:
        beat_start = self.renderer.time
        target_end = beat_start + BEAT_DURATIONS["beat_4"]
        srefs = self._sample_refs

        wave_clock: ValueTracker = srefs["wave_clock"]
        sampler_x_tracker: ValueTracker = srefs["sampler_x_tracker"]
        stamped_dots_group: VGroup = srefs["stamped_dots_group"]
        stamped_records: list = srefs["stamped_records"]
        received_badges: VGroup = srefs["received_badges"]
        slot_start_x: float = srefs["slot_start_x"]
        slot_spacing: float = srefs["slot_spacing"]
        slot_y: float = srefs["slot_y"]

        # Floating Δt readout following the drifting sampler (label 1; rx_header is label 2)
        def build_drift_label() -> Text:
            dx = sampler_x_tracker.get_value()
            # Map visual shift to exaggerated nanosecond drift (0.0 -> 0.7 ns)
            ns_val = round(abs(dx) * 0.82, 1)
            is_danger = abs(dx) > (0.5 * BIT_WIDTH)
            col = ERROR_COLOR if is_danger else SAMPLER_COLOR
            lbl = mono_text(
                f"Δt = {ns_val:.1f} ns",
                font_size=23,
                color=col,
                weight=BOLD,
                opacity=srefs["sampler_vis"].get_value(),
            )
            lbl.move_to([np.clip(dx, -2.5, 2.5), 2.48, 0])
            return lbl

        drift_label = always_redraw(build_drift_label)

        def fire_drifted_sample(
            slot_idx: int,
            expected_k: int,
            step_dt: float,
            next_drift_x: float,
        ) -> None:
            u_now = wave_clock.get_value() / BIT_PERIOD
            sx_now = sampler_x_tracker.get_value()
            k_actual = int(math.floor(u_now + sx_now / BIT_WIDTH))

            expected_bit = BITS_STREAM[expected_k % len(BITS_STREAM)]
            actual_bit = BITS_STREAM[k_actual % len(BITS_STREAM)]
            is_error = actual_bit != expected_bit
            y_sig = bit_y_level(actual_bit)

            dot_color = ERROR_COLOR if is_error else SAMPLER_COLOR
            dot = Dot(point=[sx_now, y_sig, 0], radius=0.08, color=dot_color)
            stamped_dots_group.add(dot)
            stamped_records.append((dot, u_now, sx_now))

            ring = Circle(
                radius=0.06,
                stroke_color=dot_color,
                stroke_width=2.6,
                stroke_opacity=0.95,
            ).move_to([sx_now, y_sig, 0])
            self.add(ring)

            slot_x = slot_start_x + slot_idx * slot_spacing
            badge_color = ERROR_COLOR if is_error else SIGNAL_COLOR

            badge_box = RoundedRectangle(
                width=0.56,
                height=0.66,
                corner_radius=0.09,
                stroke_color=badge_color,
                stroke_width=2.2 if is_error else 1.8,
                stroke_opacity=0.95 if is_error else 0.85,
                fill_color=badge_color,
                fill_opacity=0.22 if is_error else 0.14,
            ).move_to([slot_x, slot_y, 0])

            # Show expected bit briefly before flipping on error
            initial_digit = expected_bit if is_error else actual_bit
            badge_txt = mono_text(
                str(initial_digit),
                font_size=28,
                color=badge_color,
                weight=BOLD,
            ).move_to([slot_x, slot_y, 0])

            if is_error:
                badge_visual = wrap_with_glow(
                    badge_box, color=ERROR_COLOR, layers=3, max_width=10.0, max_opacity=0.24
                )
                badge = VGroup(badge_visual, badge_txt)
            else:
                badge = VGroup(badge_box, badge_txt)

            received_badges.add(badge)

            half_dt = step_dt * 0.5
            t_mid = wave_clock.get_value() + half_dt
            t_end = wave_clock.get_value() + step_dt
            mid_drift_x = interpolate(sx_now, next_drift_x, 0.5)

            self.play(
                wave_clock.animate(rate_func=linear).set_value(t_mid),
                sampler_x_tracker.animate(rate_func=smooth).set_value(mid_drift_x),
                ring.animate(rate_func=smooth).scale(5.5).set_stroke(opacity=0.0),
                FadeIn(badge, scale=1.22, rate_func=smooth),
                run_time=half_dt,
            )
            self.remove(ring)

            if is_error:
                # Flip bit value (0->1 or 1->0) with a sharp horizontal shake
                flipped_txt = mono_text(
                    str(actual_bit),
                    font_size=28,
                    color=ERROR_COLOR,
                    weight=BOLD,
                ).move_to([slot_x, slot_y, 0])
                badge.remove(badge_txt)
                badge.add(flipped_txt)

                self.play(
                    wave_clock.animate(rate_func=linear).set_value(t_end),
                    sampler_x_tracker.animate(rate_func=smooth).set_value(next_drift_x),
                    Wiggle(badge, scale_value=1.12, rotation_angle=0.06 * TAU, n_wiggles=4),
                    run_time=half_dt,
                )
            else:
                self.play(
                    wave_clock.animate(rate_func=linear).set_value(t_end),
                    sampler_x_tracker.animate(rate_func=smooth).set_value(next_drift_x),
                    run_time=half_dt,
                )

        # 12.0s - 12.4s (0.4s): Replace rate label with floating Δt and begin early drift
        self.play(
            wave_clock.animate(rate_func=linear).set_value(7.3),
            sampler_x_tracker.animate(rate_func=smooth).set_value(DRIFT_KEYFRAMES["early_safe"]),
            FadeOut(srefs["top_label"], rate_func=smooth),
            FadeOut(srefs["lock_marker"], rate_func=smooth),
            run_time=0.4,
        )
        self.remove(srefs["top_label"], srefs["lock_marker"])
        self.add(drift_label)

        # 12.4s - 15.6s (4 x 0.8s = 3.2s): Samples 6, 7, 8, 9 (k=10, 11, 12, 13)
        fire_drifted_sample(
            slot_idx=5,
            expected_k=10,
            step_dt=BIT_PERIOD,
            next_drift_x=DRIFT_KEYFRAMES["early_flip"],
        )
        fire_drifted_sample(
            slot_idx=6,
            expected_k=11,
            step_dt=BIT_PERIOD,
            next_drift_x=DRIFT_KEYFRAMES["late_safe"],
        )
        fire_drifted_sample(
            slot_idx=7,
            expected_k=12,
            step_dt=BIT_PERIOD,
            next_drift_x=DRIFT_KEYFRAMES["late_flip_1"],
        )
        fire_drifted_sample(
            slot_idx=8,
            expected_k=13,
            step_dt=BIT_PERIOD,
            next_drift_x=DRIFT_KEYFRAMES["late_flip_2"],
        )

        # 15.6s - 16.0s (0.4s): Sample 10 (k=14) fires late and flips!
        fire_drifted_sample(
            slot_idx=9,
            expected_k=14,
            step_dt=0.4,
            next_drift_x=DRIFT_KEYFRAMES["late_flip_2"],
        )

        self._drift_refs = {
            **srefs,
            "drift_label": drift_label,
        }
        self._pad_and_log("beat_4", target_end)

    # --------------------------------------------------------------------------
    # BEAT 5 (16.0s - 19.0s): Gibberish & RGB glitch
    # --------------------------------------------------------------------------
    def beat_5(self) -> None:
        beat_start = self.renderer.time
        target_end = beat_start + BEAT_DURATIONS["beat_5"]
        drefs = self._drift_refs

        # Clean up waveform updaters after fade-out
        drefs["wave_glow"].clear_updaters()
        drefs["sampler_glow"].clear_updaters()
        drefs["stamped_dots_group"].clear_updaters()

        # Decoded message header (label 1) + fixed-pitch glyph row (label 2)
        msg_header = mono_text(
            "DECODED MESSAGE", font_size=22, color=TEXT_COLOR, opacity=0.75
        ).move_to([0.0, 1.45, 0])

        char_spacing = 0.44
        n_chars = len(CLEAN_MESSAGE)
        start_x = -0.5 * (n_chars - 1) * char_spacing
        msg_y = 0.45

        msg_frame = RoundedRectangle(
            width=7.3,
            height=1.18,
            corner_radius=0.14,
            stroke_color=SIGNAL_COLOR,
            stroke_width=1.8,
            stroke_opacity=0.65,
            fill_color=BG_COLOR,
            fill_opacity=0.85,
        ).move_to([0.0, msg_y, 0])

        # Fixed-pitch character slots prevent horizontal layout jitter
        char_slots = VGroup()
        rgb_red_slots = VGroup()
        rgb_cyan_slots = VGroup()

        for idx, ch in enumerate(CLEAN_MESSAGE):
            cx = start_x + idx * char_spacing
            display_ch = " " if ch == " " else ch
            main_glyph = mono_text(
                display_ch, font_size=38, color=TEXT_COLOR, weight=BOLD
            ).move_to([cx, msg_y, 0])
            red_glyph = mono_text(
                display_ch, font_size=38, color=ERROR_COLOR, weight=BOLD, opacity=0.0
            ).move_to([cx, msg_y, 0])
            cyan_glyph = mono_text(
                display_ch, font_size=38, color=SIGNAL_COLOR, weight=BOLD, opacity=0.0
            ).move_to([cx, msg_y, 0])

            char_slots.add(main_glyph)
            rgb_red_slots.add(red_glyph)
            rgb_cyan_slots.add(cyan_glyph)

        # Deterministic corruption order for non-space characters
        non_space_indices = [i for i, c in enumerate(CLEAN_MESSAGE) if c != " "]
        rng = random.Random(RANDOM_SEED + 7)
        corrupt_order = non_space_indices.copy()
        rng.shuffle(corrupt_order)

        corruption_tracker = ValueTracker(0.0)
        glitch_clock = ValueTracker(0.0)

        def update_corruption(mob: VGroup) -> None:
            level = corruption_tracker.get_value()
            t_g = glitch_clock.get_value()
            frame_step = int(t_g * 22)  # ~22 Hz deterministic glyph flicker

            num_corrupt = int(round(level * len(corrupt_order)))
            corrupted_set = set(corrupt_order[:num_corrupt])

            # Brief tasteful 0.45s RGB-split glitch bursts
            in_burst = (0.55 <= t_g <= 1.00) or (1.60 <= t_g <= 2.05)
            local_rng = random.Random(RANDOM_SEED * 100 + frame_step)

            if in_burst:
                dx_r = local_rng.choice([-0.11, -0.07, 0.08, 0.12])
                dy_r = local_rng.choice([-0.03, 0.0, 0.03])
                dx_c = -dx_r * 0.9
                dy_c = -dy_r
                ghost_op = 0.62
            else:
                dx_r = dy_r = dx_c = dy_c = 0.0
                ghost_op = 0.0

            # Shift frame border from cyan to error red-magenta as corruption grows
            frame_col = interpolate_color(
                ManimColor(SIGNAL_COLOR),
                ManimColor(ERROR_COLOR),
                min(level * 1.25, 1.0),
            )
            msg_frame.set_stroke(color=frame_col)

            for idx, orig_ch in enumerate(CLEAN_MESSAGE):
                cx = start_x + idx * char_spacing
                if orig_ch == " ":
                    continue

                if idx in corrupted_set:
                    glyph_char = local_rng.choice(GLITCH_POOL)
                    glyph_color = ERROR_COLOR
                else:
                    glyph_char = orig_ch
                    glyph_color = TEXT_COLOR

                new_main = mono_text(
                    glyph_char, font_size=38, color=glyph_color, weight=BOLD
                ).move_to([cx, msg_y, 0])
                char_slots[idx].become(new_main)

                if ghost_op > 0.0:
                    new_red = mono_text(
                        glyph_char,
                        font_size=38,
                        color=ERROR_COLOR,
                        weight=BOLD,
                        opacity=ghost_op,
                    ).move_to([cx + dx_r, msg_y + dy_r, 0])
                    new_cyan = mono_text(
                        glyph_char,
                        font_size=38,
                        color=SIGNAL_COLOR,
                        weight=BOLD,
                        opacity=ghost_op,
                    ).move_to([cx + dx_c, msg_y + dy_c, 0])
                    rgb_red_slots[idx].become(new_red)
                    rgb_cyan_slots[idx].become(new_cyan)
                else:
                    rgb_red_slots[idx].set_opacity(0.0)
                    rgb_cyan_slots[idx].set_opacity(0.0)

        message_group = VGroup(msg_frame, rgb_red_slots, rgb_cyan_slots, char_slots)
        message_group.add_updater(update_corruption)

        # 16.0s - 16.5s (0.5s): Collapse waveform and reveal clean decoded message
        self.play(
            FadeOut(drefs["wave_glow"], rate_func=smooth),
            FadeOut(drefs["pulse_labels"], rate_func=smooth),
            FadeOut(drefs["boundary_ticks"], rate_func=smooth),
            FadeOut(drefs["sampler_glow"], rate_func=smooth),
            FadeOut(drefs["stamped_dots_group"], rate_func=smooth),
            FadeOut(drefs["drift_label"], rate_func=smooth),
            FadeOut(drefs["rx_header"], rate_func=smooth),
            FadeOut(drefs["slot_frames"], rate_func=smooth),
            ReplacementTransform(drefs["received_badges"], msg_frame, rate_func=smooth),
            FadeIn(msg_header, shift=DOWN * 0.1, rate_func=smooth),
            FadeIn(char_slots, rate_func=smooth),
            run_time=0.5,
        )

        self.remove(
            drefs["wave_glow"],
            drefs["pulse_labels"],
            drefs["boundary_ticks"],
            drefs["sampler_glow"],
            drefs["stamped_dots_group"],
            drefs["drift_label"],
            drefs["rx_header"],
            drefs["slot_frames"],
        )
        self.add(rgb_red_slots, rgb_cyan_slots)

        # 16.5s - 19.0s (2.5s): Corruption ramps smoothly from 0% to ~94% with RGB bursts
        self.play(
            corruption_tracker.animate(rate_func=rate_functions.ease_in_quad).set_value(
                MAX_CORRUPTION
            ),
            glitch_clock.animate(rate_func=linear).set_value(2.5),
            run_time=2.5,
        )

        message_group.clear_updaters()
        self._b5_refs = {
            "msg_header": msg_header,
            "message_group": message_group,
        }
        self._pad_and_log("beat_5", target_end)

    # --------------------------------------------------------------------------
    # BEAT 6 (19.0s - 21.0s): Reset and metronome (no text labels)
    # --------------------------------------------------------------------------
    def beat_6(self) -> None:
        beat_start = self.renderer.time
        target_end = beat_start + BEAT_DURATIONS["beat_6"]
        b5 = self._b5_refs

        # Minimalist metronome centered in the safe vertical band (no text)
        metro_center_y = 0.25
        pivot_point = np.array([0.0, metro_center_y - 1.15, 0.0])

        body_poly = Polygon(
            [-1.12, metro_center_y - 1.45, 0.0],
            [1.12, metro_center_y - 1.45, 0.0],
            [0.34, metro_center_y + 1.55, 0.0],
            [-0.34, metro_center_y + 1.55, 0.0],
            stroke_color=TEXT_COLOR,
            stroke_width=3.0,
            stroke_opacity=0.90,
            fill_color=BG_COLOR,
            fill_opacity=0.95,
        )
        base_bar = Line(
            start=[-1.28, metro_center_y - 1.45, 0.0],
            end=[1.28, metro_center_y - 1.45, 0.0],
            stroke_color=TEXT_COLOR,
            stroke_width=3.5,
            stroke_opacity=0.90,
        )

        # Subtle scale tick marks inside metronome housing
        scale_ticks = VGroup()
        for dy in [0.25, 0.65, 1.05]:
            t_line = Line(
                start=[-0.14, metro_center_y + dy, 0.0],
                end=[0.14, metro_center_y + dy, 0.0],
                stroke_color=TEXT_COLOR,
                stroke_width=1.4,
                stroke_opacity=0.35,
            )
            scale_ticks.add(t_line)

        pivot_cap = Dot(point=pivot_point, radius=0.09, color=SAMPLER_COLOR)

        # Swinging pendulum rod + sliding amber counterweight
        rod_length = 2.68
        weight_offset = 1.72

        metro_clock = ValueTracker(0.0)
        metro_opacity = ValueTracker(0.0)

        def build_pendulum() -> VGroup:
            t = metro_clock.get_value()
            vis = metro_opacity.get_value()
            theta = METRONOME_MAX_ANGLE * math.sin(2.0 * math.pi * METRONOME_FREQ_HZ * t)
            direction = np.array([math.sin(theta), math.cos(theta), 0.0])

            tip = pivot_point + direction * rod_length
            weight_pos = pivot_point + direction * weight_offset

            rod = Line(
                start=pivot_point,
                end=tip,
                stroke_color=SAMPLER_COLOR,
                stroke_width=3.5,
                stroke_opacity=0.95 * vis,
            )
            weight = RoundedRectangle(
                width=0.44,
                height=0.30,
                corner_radius=0.06,
                stroke_color=SAMPLER_COLOR,
                stroke_width=2.2,
                stroke_opacity=vis,
                fill_color=SAMPLER_COLOR,
                fill_opacity=0.85 * vis,
            )
            weight.rotate(-theta)
            weight.move_to(weight_pos)

            return VGroup(rod, weight)

        pendulum = always_redraw(build_pendulum)

        # Subtle glow ring pulsing outward on every center-tick crossing
        def build_tick_ring() -> Circle:
            t = metro_clock.get_value()
            vis = metro_opacity.get_value()
            # Half-period = 0.40s (tick-tock on each center crossing)
            half_period = 0.5 / METRONOME_FREQ_HZ
            local_phase = (t % half_period) / half_period  # 0.0 -> 1.0 per tick
            radius = interpolate(1.45, 2.55, local_phase)
            ring_op = ((1.0 - local_phase) ** 1.8) * 0.38 * vis
            ring = Circle(
                radius=radius,
                stroke_color=SIGNAL_COLOR,
                stroke_width=2.2,
                stroke_opacity=ring_op,
            ).move_to([0.0, metro_center_y, 0.0])
            return ring

        tick_ring = always_redraw(build_tick_ring)

        metronome_housing = VGroup(body_poly, base_bar, scale_ticks, pivot_cap)
        self.add(tick_ring, metronome_housing, pendulum)

        # 19.0s - 19.25s (0.25s): Crisp wipe of gibberish & smooth reveal of metronome
        self.play(
            FadeOut(b5["msg_header"], run_time=0.2, rate_func=smooth),
            FadeOut(b5["message_group"], run_time=0.2, rate_func=smooth),
            FadeIn(metronome_housing, rate_func=smooth),
            metro_opacity.animate(rate_func=smooth).set_value(1.0),
            metro_clock.animate(rate_func=linear).set_value(0.25),
            run_time=0.25,
        )
        self.remove(b5["msg_header"], b5["message_group"])

        # 19.25s - 21.0s (1.75s): Steady rhythmic swing & tick rings through 21.0s handoff
        self.play(
            metro_clock.animate(rate_func=linear).set_value(2.0),
            run_time=1.75,
        )

        self._pad_and_log("beat_6", target_end)