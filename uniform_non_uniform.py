from manim import *

# Define a color scheme for clarity and reuse
BLUE_CAR_COLOR = BLUE
RED_CAR_COLOR = RED
TRACK_COLOR = WHITE
GRID_COLOR = GRAY
TEXT_COLOR = WHITE
ANNOTATION_COLOR = YELLOW

# Reusable, robust Car Mobject from our previous work
class Car(VGroup):
    def __init__(self, color=RED_CAR_COLOR, **kwargs):
        super().__init__(**kwargs)
        # Pass the color parameter to the car body
        car_body = Rectangle(width=1.0, height=0.3, fill_color=color, fill_opacity=1, stroke_color=BLACK, stroke_width=2)
        car_roof = Rectangle(width=0.6, height=0.25, fill_color=color, fill_opacity=1, stroke_color=BLACK, stroke_width=2).shift(UP * 0.275)
        wheel_rear = Circle(radius=0.125, fill_color=BLACK, fill_opacity=1).shift(LEFT * 0.3 + DOWN * 0.15)
        wheel_front = Circle(radius=0.125, fill_color=BLACK, fill_opacity=1).shift(RIGHT * 0.3 + DOWN * 0.15)
        self.add(car_body, car_roof, wheel_rear, wheel_front)
        self.scale(0.8).move_to(ORIGIN)

class UniformVsNonUniformScene(Scene):
    def construct(self):
        # =====================================================================
        # 1. Setup the Scene: Tracks, Labels, and Grid
        # =====================================================================
        
        # Create two parallel number lines to act as tracks
        track_uniform = NumberLine(x_range=[0, 8, 1], length=12, color=TRACK_COLOR, include_numbers=True).move_to(UP * 2)
        track_non_uniform = NumberLine(x_range=[0, 8, 1], length=12, color=TRACK_COLOR, include_numbers=True).move_to(DOWN * 2)

        # Add labels for the tracks
        label_uniform = Text("Uniform Motion").next_to(track_uniform, UP, buff=0.5)
        label_non_uniform = Text("Non-Uniform Motion").next_to(track_non_uniform, UP, buff=0.5)

        # Create vertical grid lines for easy distance comparison
        grid_lines = VGroup(*[
            Line(track_uniform.n2p(x), track_non_uniform.n2p(x), color=GRID_COLOR, stroke_width=2, stroke_opacity=0.5)
            for x in range(1, 8)
        ])

        # A central timer to mark the equal time intervals
        time_tracker = ValueTracker(0)
        timer_text = VGroup(
            Text("Time: "),
            DecimalNumber(0, unit=" s", num_decimal_places=0)
        ).arrange(RIGHT).to_edge(DOWN)
        timer_text[1].add_updater(lambda d: d.set_value(time_tracker.get_value()))
        
        self.play(
            Create(track_uniform), Create(track_non_uniform),
            Write(label_uniform), Write(label_non_uniform),
            Create(grid_lines),
            FadeIn(timer_text)
        )
        self.wait(1)

        # Create and place the cars at the starting position (0)
        car_blue = Car(color=BLUE_CAR_COLOR).move_to(track_uniform.n2p(0))
        car_red = Car(color=RED_CAR_COLOR).move_to(track_non_uniform.n2p(0))
        self.play(FadeIn(car_blue), FadeIn(car_red))
        self.wait(1)

        # =====================================================================
        # 2. Animate the Motion in Three Distinct 1-Second Intervals
        # =====================================================================
        
        # Store annotations to highlight them later
        uniform_annotations = VGroup()
        non_uniform_annotations = VGroup()

        # --- Interval 1: 0s to 1s ---
        self.play(
            car_blue.animate.move_to(track_uniform.n2p(2)),      # Travels 2 units
            car_red.animate.move_to(track_non_uniform.n2p(1)),    # Travels 1 unit
            time_tracker.animate.set_value(1),
            run_time=2, rate_func=linear
        )
        self.wait(0.5)
        
        # Annotate distances covered in the first second
        brace_u1 = Brace(Line(track_uniform.n2p(0), track_uniform.n2p(2)), direction=DOWN, color=ANNOTATION_COLOR)
        text_u1 = brace_u1.get_text("2 units")
        anno_u1 = VGroup(brace_u1, text_u1)
        
        brace_n1 = Brace(Line(track_non_uniform.n2p(0), track_non_uniform.n2p(1)), direction=DOWN, color=ANNOTATION_COLOR)
        text_n1 = brace_n1.get_text("1 unit")
        anno_n1 = VGroup(brace_n1, text_n1)
        
        self.play(FadeIn(anno_u1), FadeIn(anno_n1))
        self.wait(1)
        uniform_annotations.add(anno_u1)
        non_uniform_annotations.add(anno_n1)

        # --- Interval 2: 1s to 2s ---
        self.play(
            car_blue.animate.move_to(track_uniform.n2p(4)),      # Travels another 2 units
            car_red.animate.move_to(track_non_uniform.n2p(4)),    # Travels 3 units
            time_tracker.animate.set_value(2),
            run_time=2, rate_func=linear
        )
        self.wait(0.5)

        # Annotate distances covered in the second second
        brace_u2 = Brace(Line(track_uniform.n2p(2), track_uniform.n2p(4)), direction=DOWN, color=ANNOTATION_COLOR)
        text_u2 = brace_u2.get_text("2 units")
        anno_u2 = VGroup(brace_u2, text_u2)
        
        brace_n2 = Brace(Line(track_non_uniform.n2p(1), track_non_uniform.n2p(4)), direction=DOWN, color=ANNOTATION_COLOR)
        text_n2 = brace_n2.get_text("3 units")
        anno_n2 = VGroup(brace_n2, text_n2)

        self.play(FadeIn(anno_u2), FadeIn(anno_n2))
        self.wait(1)
        uniform_annotations.add(anno_u2)
        non_uniform_annotations.add(anno_n2)

        # --- Interval 3: 2s to 3s ---
        self.play(
            car_blue.animate.move_to(track_uniform.n2p(6)),      # Travels another 2 units
            car_red.animate.move_to(track_non_uniform.n2p(5.5)),  # Travels 1.5 units
            time_tracker.animate.set_value(3),
            run_time=2, rate_func=linear
        )
        self.wait(1)

        # Annotate distances covered in the third second
        brace_u3 = Brace(Line(track_uniform.n2p(4), track_uniform.n2p(6)), direction=DOWN, color=ANNOTATION_COLOR)
        text_u3 = brace_u3.get_text("2 units")
        anno_u3 = VGroup(brace_u3, text_u3)

        brace_n3 = Brace(Line(track_non_uniform.n2p(4), track_non_uniform.n2p(5.5)), direction=DOWN, color=ANNOTATION_COLOR)
        text_n3 = brace_n3.get_text("1.5 units")
        anno_n3 = VGroup(brace_n3, text_n3)

        self.play(FadeIn(anno_u3), FadeIn(anno_n3))
        self.wait(1)
        uniform_annotations.add(anno_u3)
        non_uniform_annotations.add(anno_n3)

        # =====================================================================
        # 3. Conclusion
        # =====================================================================

        # Clear the timer to make space for the conclusion text
        self.play(FadeOut(timer_text))
        self.play(FadeOut(non_uniform_annotations, uniform_annotations))

        # Display the final summary text
        conclusion_uniform = Text("Equal distances in equal time intervals", font_size=36).next_to(label_uniform, DOWN, buff=1.5)
        conclusion_non_uniform = Text("Unequal distances in equal time intervals", font_size=36).next_to(label_non_uniform, DOWN, buff=1.5)

        # Highlight the annotations as the text appears to reinforce the concept
        self.play(
            Write(conclusion_uniform)
        )
        self.wait(1)
        self.play(
            Write(conclusion_non_uniform)
        )

        self.wait(4)
        self.play(FadeOut(*self.mobjects))