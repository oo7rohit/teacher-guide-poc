from manim import *

# Use a color theme for consistency
ROAD_COLOR = "#333333"
STRIPE_COLOR = WHITE
BACKGROUND_COLOR = "#87CEEB"
TEXT_COLOR = BLACK
GRASS_COLOR = "#7CFC00"
CAR_COLOR = "#DC143C"
TREE_TRUNK_COLOR = "#8B4513"
TREE_LEAVES_COLOR = "#228B22"
BUS_STOP_POLE_COLOR = GRAY
BUS_STOP_SIGN_COLOR = "#0000CD"

# =====================================================================
# Custom, reliable Mobjects (Unchanged from previous version)
# =====================================================================
class Car(VGroup):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        car_body = Rectangle(width=2.0, height=0.6, fill_color=CAR_COLOR, fill_opacity=1, stroke_color=BLACK, stroke_width=2)
        car_roof = Rectangle(width=1.2, height=0.5, fill_color=CAR_COLOR, fill_opacity=1, stroke_color=BLACK, stroke_width=2).shift(UP * 0.55)
        wheel_rear = Circle(radius=0.25, fill_color=BLACK, fill_opacity=1).shift(LEFT * 0.6 + DOWN * 0.3)
        wheel_front = Circle(radius=0.25, fill_color=BLACK, fill_opacity=1).shift(RIGHT * 0.6 + DOWN * 0.3)
        self.add(car_body, car_roof, wheel_rear, wheel_front)
        self.scale(0.6).move_to(ORIGIN)

class Tree(VGroup):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        trunk = Rectangle(width=0.4, height=1.5, fill_color=TREE_TRUNK_COLOR, fill_opacity=1, stroke_width=0)
        leaves = Polygon([-1.5, 1.0, 0], [0, 2.5, 0], [1.5, 1.0, 0], fill_color=TREE_LEAVES_COLOR, fill_opacity=1, stroke_width=0)
        self.add(trunk, leaves).move_to(ORIGIN).shift(UP*0.75)

class BusStop(VGroup):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        pole = Rectangle(width=0.15, height=2.5, fill_color=BUS_STOP_POLE_COLOR, fill_opacity=1)
        sign = Rectangle(width=0.8, height=0.8, fill_color=BUS_STOP_SIGN_COLOR, fill_opacity=1).next_to(pole, UP, buff=0)
        sign_text = Text("BUS", font_size=24, weight=BOLD).move_to(sign.get_center())
        self.add(pole, sign, sign_text).move_to(ORIGIN).shift(UP*1.25)

class Person(VGroup):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        head = Circle(radius=0.25, fill_color=TEXT_COLOR, fill_opacity=1)
        body = Rectangle(width=0.6, height=1.0, fill_color=TEXT_COLOR, fill_opacity=1).next_to(head, DOWN, buff=0)
        self.add(head, body).move_to(ORIGIN).shift(UP*0.75)

# =====================================================================
# The Main Scene
# =====================================================================
class RelativeMotionScene(Scene):
    def construct(self):
        self.camera.background_color = BACKGROUND_COLOR

        # Sections 1, 2, 3 are unchanged
        
        # 1. Create the static background
        grass = Rectangle(width=config.frame_width, height=4, fill_color=GRASS_COLOR, fill_opacity=1, stroke_width=0).to_edge(DOWN)
        road = Rectangle(width=config.frame_width, height=2.5, fill_color=ROAD_COLOR, fill_opacity=1, stroke_width=0).to_edge(DOWN, buff=0.5)
        road_stripe = DashedLine(start=road.get_left() + UP * 0.25, end=road.get_right() + UP * 0.25, color=STRIPE_COLOR, dash_length=0.4)
        tree = Tree().scale(1.5).move_to(LEFT * 5 + DOWN * 0.7)
        bus_stop_obj = BusStop().scale(0.8)
        
        REFERENCE_POINT_COORDS = RIGHT * 2 + DOWN * 1.5
        bus_stop_obj.move_to(REFERENCE_POINT_COORDS)
        
        background = VGroup(grass, road, road_stripe, tree)
        self.play(FadeIn(background))
        self.wait(0.5)

        # 2. Animate the car moving without any context
        car = Car().move_to(LEFT * 8 + DOWN * 1.3)
        self.play(FadeIn(car, shift=RIGHT))
        question = Text("Is the car moving?", color=TEXT_COLOR, font_size=48).to_edge(UP)
        self.play(Write(question))
        self.play(car.animate.shift(RIGHT * 6), run_time=4, rate_func=linear)
        self.wait(1)
        self.play(FadeOut(question), FadeOut(car))
        self.wait(0.5)

        # 3. Introduce the reference point
        character = Person().scale(0.8).next_to(bus_stop_obj, DOWN, buff=0).shift(LEFT * 0.5)
        origin_labels = VGroup(
            Text("Reference Point", font_size=32, color=BLACK),
            Text("Origin (0 m)", font_size=32, color=BLUE)
        ).arrange(DOWN, buff=0.15).next_to(bus_stop_obj, UP, buff=0.2)
        arrow_to_origin = Arrow(start=origin_labels.get_bottom(), end=bus_stop_obj.get_center() + DOWN*bus_stop_obj.height/2, buff=0.1, color=BLUE, stroke_width=5, max_tip_length_to_length_ratio=0.15)
        self.play(LaggedStart(FadeIn(bus_stop_obj), FadeIn(character, shift=UP), Write(origin_labels), GrowArrow(arrow_to_origin), lag_ratio=0.5))
        self.wait(1)

        # =====================================================================
        # 4. Replay the motion with a CORRECTED, truly relative position label
        # =====================================================================

        # Define a scale factor: 1 Manim unit = 10 meters
        SCALE_FACTOR = 10
        
        # Car starts 8 units left of the reference point.
        start_pos_vector = LEFT * 8
        car.move_to(REFERENCE_POINT_COORDS + start_pos_vector + UP * 0.2) # Adjusted UP to align with bus stop

        # Calculate the starting position in meters.
        start_pos_meters = start_pos_vector[0] * SCALE_FACTOR
        
        # Create the initial label with the correct starting position.
        position_label = Text(f"Position: {start_pos_meters:.0f} m", font_size=36, color=TEXT_COLOR)
        position_label.next_to(car, UP, buff=0.2)

        self.play(FadeIn(car, shift=RIGHT), FadeIn(position_label))
        self.wait(0.5)

        # --- The Core Logic Fix ---
        # The updater now calculates the car's x-position relative to the origin's x-position in real-time.
        # This is the robust, physically accurate method.
        origin_x_coord = REFERENCE_POINT_COORDS[0]
        position_label.add_updater(lambda m: m.become(
            Text(
                f"Position: {((car.get_center()[0] - origin_x_coord) * SCALE_FACTOR):.0f} m",
                font_size=36,
                color=TEXT_COLOR
            )
        ).next_to(car, UP, buff=0.2))

        # We only need to animate the car's motion. The label will update itself automatically.
        self.play(
            car.animate.shift(RIGHT * 12),
            run_time=6,
            rate_func=linear
        )
        self.wait(1)
        position_label.clear_updaters()

        # 5. Conclude the scene (Unchanged)
        self.play(FadeOut(car), FadeOut(position_label))
        conclusion_text = Text("To describe motion, we need a reference point.", font_size=48, color=TEXT_COLOR).to_edge(UP)
        self.play(Write(conclusion_text), Indicate(VGroup(bus_stop_obj, origin_labels, arrow_to_origin), scale_factor=1.2, color=BLUE))
        self.wait(3)
        self.play(FadeOut(*self.mobjects))