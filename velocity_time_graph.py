from manim import *

# Define a color scheme for clarity
AXIS_COLOR = WHITE
LINE_COLOR = YELLOW
SLOPE_COLOR = RED
AREA_COLOR = BLUE
TEXT_COLOR = WHITE

class VelocityTimeGraphScene(Scene):
    def construct(self):
        # =====================================================================
        # SETUP: Create the graph stage
        # =====================================================================
        axes = Axes(
            x_range=[0, 6, 1],
            y_range=[0, 14, 2],
            x_length=10,
            y_length=6,
            axis_config={"color": AXIS_COLOR, "include_tip": True},
            x_axis_config={"numbers_to_include": np.arange(1, 6, 1)},
            y_axis_config={"numbers_to_include": np.arange(2, 14, 2)},
        ).to_edge(DOWN, buff=1).add_coordinates()

        x_label = axes.get_x_axis_label(Tex("Time (s)").scale(0.65), edge=DOWN, direction=DOWN)
        y_label = axes.get_y_axis_label(Tex("Velocity (m/s)").scale(0.65).rotate(90 * DEGREES), edge=LEFT, direction=LEFT)
        graph_labels = VGroup(x_label, y_label)

        self.play(Create(axes), Write(graph_labels))
        self.wait(1)

        # =====================================================================
        # ACT I: The Slope is Acceleration
        # =====================================================================
        
        # *** THE FIX: Use x_range instead of t_range for axes.plot ***
        motion_line = axes.plot(lambda t: 2 * t + 2, x_range=[0, 5], color=LINE_COLOR)
        
        motion_label = MathTex("v(t) = 2t + 2", color=LINE_COLOR).next_to(motion_line, UR, buff=0.2)
        
        dot = Dot(color=LINE_COLOR).move_to(axes.c2p(0, 2))
        
        self.play(Create(motion_line), Write(motion_label))
        self.play(FadeIn(dot))
        self.play(MoveAlongPath(dot, motion_line), run_time=3, rate_func=linear)
        self.wait(1)

        # --- Focus on Slope Calculation ---
        t1, t2 = 1, 4
        # The axes.p2y method is not needed and can be fragile. axes.c2p is sufficient.
        p1 = axes.c2p(t1, 2 * t1 + 2)
        p2 = axes.c2p(t2, 2 * t2 + 2)
        
        rise_run_lines = VGroup(
            DashedLine(p1, [p2[0], p1[1], 0], color=SLOPE_COLOR),
            DashedLine([p2[0], p1[1], 0], p2, color=SLOPE_COLOR)
        )
        self.play(Create(rise_run_lines))
        self.wait(0.5)

        # --- "Aha!" Moment: Transform Slope to Acceleration ---
        slope_text = Text("Slope", color=SLOPE_COLOR).to_edge(UP).shift(LEFT*3)
        accel_text = Text("Acceleration", color=SLOPE_COLOR).move_to(slope_text)

        slope_formula = MathTex(
            r" = \frac{\Delta v}{\Delta t} = \frac{10 - 4}{4 - 1} = \frac{6}{3} = 2 \frac{m}{s^2}"
        ).next_to(slope_text, RIGHT)
        
        self.play(Write(slope_text))
        self.wait(0.5)
        self.play(Transform(slope_text, accel_text), run_time=1.5)
        self.play(Write(slope_formula))
        self.wait(2)

        # =====================================================================
        # INTERMISSION: Clear the stage for Act II
        # =====================================================================
        slope_elements = VGroup(rise_run_lines, slope_text, slope_formula)
        self.play(FadeOut(slope_elements))
        self.wait(1)
        
        # =====================================================================
        # ACT II: The Area is Displacement
        # =====================================================================
        area_intro = Text("Area under v-t graph = Displacement", color=AREA_COLOR).to_edge(UP)
        self.play(Write(area_intro))
        self.wait(1)
        
        t_start, t_end = 2, 5
        area = axes.get_area(motion_line, x_range=(t_start, t_end), color=AREA_COLOR, opacity=0.5)
        self.play(FadeIn(area))
        self.wait(1)

        # --- Deconstruct and Calculate Area ---
        v_start = 2 * t_start + 2
        v_end = 2 * t_end + 2
        
        # Cleaner way to define polygons for clarity
        rect = Polygon(
            axes.c2p(t_start, 0), axes.c2p(t_end, 0),
            axes.c2p(t_end, v_start), axes.c2p(t_start, v_start),
            fill_color=GREEN, fill_opacity=0.7, stroke_width=0
        )
        triangle = Polygon(
            axes.c2p(t_start, v_start), axes.c2p(t_end, v_start),
            axes.c2p(t_end, v_end),
            fill_color=ORANGE, fill_opacity=0.7, stroke_width=0
        )

        self.play(FadeIn(rect), FadeIn(triangle))
        self.play(FadeOut(rect), FadeOut(triangle))
        self.wait(0.5)
        
        # --- Show Area Calculations ---
        calc_text_group = VGroup(
            MathTex(r"\text{Area}_{rect} = \text{base} \times \text{height}"),
            MathTex(r"= (5-2) \times 6 = 18"),
            MathTex(r"\text{Area}_{tri} = \frac{1}{2} \times \text{base} \times \text{height}"),
            MathTex(r"= \frac{1}{2} \times (5-2) \times (12-6) = 9"),
            MathTex(r"\text{Total Displacement} = 18 + 9 = 27 \text{ m}", color=YELLOW)
        ).arrange(DOWN, aligned_edge=LEFT).to_edge(RIGHT, buff=1)

        for line in calc_text_group:
            self.play(Write(line), run_time=0.75)
            self.wait(0.25)
        self.wait(4)
        self.play(FadeOut(*self.mobjects))