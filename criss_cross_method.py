# To run this code, save it as a file (e.g., criss_cross.py) and run from your terminal:
# manim -pql criss_cross.py CrissCrossMethod

from manim import *

# --- Configuration Constants ---
AL_COLOR = BLUE_D
O_COLOR = RED_D
VALENCY_COLOR = YELLOW
FORMULA_COLOR = WHITE

class CrissCrossMethod(Scene):
    def construct(self):
        """
        The main method that creates the animation scene.
        """
        self.show_title()
        self.setup_initial_state()
        self.animate_criss_cross()
        self.show_final_formula()
        self.wait(3)

    def show_title(self):
        """Displays the title of the animation."""
        title = Text("The Criss-Cross Method", font_size=48).to_edge(UP)
        subtitle = Text("Writing the formula for Aluminum Oxide", font_size=36).next_to(title, DOWN)
        self.play(Write(title), FadeIn(subtitle, shift=DOWN))
        self.wait(1)
        self.play(FadeOut(title), FadeOut(subtitle))

    def setup_initial_state(self):
        """
        Creates and displays the initial symbols and their valencies.
        Learning 3: Positioning is explicit and relative for a clean setup.
        """
        # Create the chemical symbols using MathTex for proper formatting
        self.al_symbol = MathTex("Al", color=AL_COLOR, font_size=96)
        self.o_symbol = MathTex("O", color=O_COLOR, font_size=96)
        
        # Arrange the symbols side-by-side
        self.symbols = VGroup(self.al_symbol, self.o_symbol).arrange(RIGHT, buff=2.5)
        self.play(Write(self.symbols))
        self.wait(0.5)

        # Create the valencies
        self.al_valency = MathTex("3+", color=VALENCY_COLOR).next_to(self.al_symbol, UP)
        self.o_valency = MathTex("2-", color=VALENCY_COLOR).next_to(self.o_symbol, UP)
        
        self.play(FadeIn(self.al_valency, shift=UP), FadeIn(self.o_valency, shift=UP))
        self.wait(1)

    def animate_criss_cross(self):
        """
        Animates the numbers crossing over with guide arrows.
        """
        # We need separate Mobjects for the numbers '3' and '2' so we can animate them
        # independently from their '+' and '-' signs.
        # Learning 2: Use .copy() to duplicate and align objects.
        num_3 = MathTex("3", color=VALENCY_COLOR).move_to(self.al_valency.get_left() + RIGHT*0.1) # Fine-tune position
        num_2 = MathTex("2", color=VALENCY_COLOR).move_to(self.o_valency.get_left() + RIGHT*0.1)

        # Define the target positions for the subscripts
        # Learning 2 & 3: Use methods like .get_corner() for precise, explicit positioning.
        al_subscript_pos = self.al_symbol.get_corner(DOWN + RIGHT) + DOWN*0.1 + RIGHT*0.1
        o_subscript_pos = self.o_symbol.get_corner(DOWN + RIGHT) + DOWN*0.1 + RIGHT*0.1

        # Create the curved arrow paths for the animation
        arrow_2 = ArcBetweenPoints(num_2.get_center(), al_subscript_pos, angle=-PI*0.8, color=VALENCY_COLOR)
        arrow_3 = ArcBetweenPoints(num_3.get_center(), o_subscript_pos, angle=-PI*0.8, color=VALENCY_COLOR)

        # Add tips to the paths to make them look like arrows
        arrow_2.add_tip()
        arrow_3.add_tip()
        
        # Group the arrows for easy animation
        self.arrows = VGroup(arrow_2, arrow_3)

        # --- The Core Animation ---
        # Animate the numbers moving along the arrow paths and shrinking to become subscripts.
        # Simultaneously, create the arrows to guide the viewer's eye.
        self.play(
            Create(self.arrows),
            # Transform the temporary numbers into subscript-sized versions at their new location
            Transform(num_2, MathTex("2", color=FORMULA_COLOR).scale(0.7).move_to(al_subscript_pos)),
            Transform(num_3, MathTex("3", color=FORMULA_COLOR).scale(0.7).move_to(o_subscript_pos)),
            run_time=2.5
        )
        self.wait(0.5)

        # Store the final numbers for the next step
        self.final_2 = num_2
        self.final_3 = num_3
        
    def show_final_formula(self):
        """
        Fades out the temporary elements and reveals the final, clean formula.
        """
        # Create a group of everything we want to fade out
        to_fade_out = VGroup(self.al_valency, self.o_valency, self.arrows)
        
        self.play(FadeOut(to_fade_out))
        self.wait(0.5)

        # Group all the final components of the formula
        final_formula = VGroup(self.al_symbol, self.o_symbol, self.final_2, self.final_3)

        # # Animate the final formula grouping together and centering on screen
        # self.play(
        #     final_formula.animate.move_to(ORIGIN)
        # )

        # Display the final text result
        result_text = MathTex(r"Al_2O_3", font_size=96)
        result_text.move_to(final_formula.get_center()) # Ensure it lines up

        # Transform the pieces into the final, perfectly typeset formula
        self.play(Transform(final_formula, result_text))
        
        explanation = Text("The final formula is Aluminum Oxide").next_to(final_formula, DOWN)
        self.play(Write(explanation))