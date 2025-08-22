from manim import *

# Define a color scheme for clarity
COLOR_DISTANCE_LEG1 = BLUE
COLOR_DISTANCE_LEG2 = RED
COLOR_DISPLACEMENT = GREEN
COLOR_TEXT = WHITE

class DistanceVsDisplacementScene(Scene):
    def construct(self):
        # =====================================================================
        # 1. Setup the Scene: Number Line and Labels (Unchanged)
        # =====================================================================
        number_line = NumberLine(
            x_range=[0, 60, 10], length=12, color=WHITE, include_tip=True,
            label_direction=DOWN, include_numbers=True,
        ).to_edge(DOWN, buff=2)
        self.play(Create(number_line))
        self.wait(0.5)
        O_point = number_line.n2p(0)
        C_point = number_line.n2p(25)
        B_point = number_line.n2p(35)
        A_point = number_line.n2p(60)
        labels = VGroup(
            MathTex("O(0)").next_to(O_point, UP),
            MathTex("C(25)").next_to(C_point, UP),
            MathTex("B(35)").next_to(B_point, UP),
            MathTex("A(60)").next_to(A_point, UP)
        )
        self.play(Write(labels))
        self.wait(1)

        # =====================================================================
        # 2. Animate the Motion and Track Distance (Unchanged)
        # =====================================================================
        dot = Dot(point=O_point, color=YELLOW, radius=0.15)
        distance_tracker = ValueTracker(0)
        distance_text = VGroup(
            Text("Distance: ", color=COLOR_TEXT),
            DecimalNumber(0, unit=" km", num_decimal_places=0)
        ).arrange(RIGHT).to_edge(UP, buff=1).shift(LEFT*3)
        distance_text[1].add_updater(lambda d: d.set_value(distance_tracker.get_value()))
        self.play(FadeIn(dot), FadeIn(distance_text))
        self.wait(0.5)
        
        path_OA = TracedPath(dot.get_center, stroke_color=COLOR_DISTANCE_LEG1, stroke_width=7)
        self.add(path_OA)
        self.play(dot.animate.move_to(A_point), distance_tracker.animate.set_value(60), run_time=6, rate_func=linear)
        self.wait(0.5)

        self.remove(dot); self.add(dot) # Reset tracer
        path_AC = TracedPath(dot.get_center, stroke_color=COLOR_DISTANCE_LEG2, stroke_width=7)
        self.add(path_AC)
        self.play(dot.animate.move_to(C_point), distance_tracker.animate.set_value(95), run_time=3.5, rate_func=linear)
        self.wait(1)

        # =====================================================================
        # 3. Display Calculations Sequentially (THE STRATEGY IMPLEMENTED)
        # =====================================================================
        distance_text[1].clear_updaters()

        # --- Part A: Show Distance Calculation ---
        distance_calculation = MathTex(
            r"\text{Total Distance} = OA + AC = 60 \text{ km} + 35 \text{ km} = 95 \text{ km}",
            color=COLOR_TEXT
        ).next_to(distance_text, DOWN, aligned_edge=LEFT)
        self.play(Write(distance_calculation))
        self.wait(2)

        # --- Part B: "Clear the Board" and Introduce Displacement ---
        # THE FIX: Fade out the detailed calculation to prevent clutter.
        self.play(FadeOut(distance_calculation))
        self.wait(0.5)
        
        # Now, introduce the displacement concept in the clean space.
        displacement_intro = Text("Displacement = Final Position - Initial Position", color=COLOR_TEXT).scale(0.8)
        # THE FIX: Position it centrally at the top.
        displacement_intro.to_edge(UP, buff=1.5)
        
        self.play(Write(displacement_intro))
        self.wait(1)

        # --- Part C: Visualize and Calculate Displacement ---
        displacement_vector = Arrow(start=O_point, end=C_point, buff=0.1, color=COLOR_DISPLACEMENT, stroke_width=8)
        self.play(GrowArrow(displacement_vector))
        self.wait(1)

        displacement_calculation = MathTex(r"\text{Displacement} = 25 \text{ km}", color=COLOR_DISPLACEMENT)
        displacement_calculation.next_to(displacement_intro, DOWN, buff=0.25)
        self.play(Write(displacement_calculation))
        self.wait(2)

        # =====================================================================
        # 4. Final Comparison (Now much cleaner)
        # =====================================================================
        
        # THE FIX: We only need to fade out the displacement texts now.
        self.play(
            FadeOut(displacement_intro),
            FadeOut(displacement_calculation),
            FadeOut(dot),
            # Also fade the live counter to avoid redundancy with the final summary
            FadeOut(distance_text) 
        )

        final_distance_label = Text("Distance: 95 km", font_size=48)
        final_displacement_label = Text("Displacement: 25 km", font_size=48, color=COLOR_DISPLACEMENT)
        
        final_summary = VGroup(final_distance_label, final_displacement_label).arrange(DOWN, buff=0.5).to_edge(UP)
        
        self.play(
            Write(final_summary),
            Indicate(VGroup(path_OA, path_AC), scale_factor=1.1, color=YELLOW),
            Indicate(displacement_vector, scale_factor=1.1, color=YELLOW)
        )
        
        self.wait(4)
        self.play(FadeOut(*self.mobjects))