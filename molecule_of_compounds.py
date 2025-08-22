# To run this code, save it as a file (e.g., water_formation.py) and run from your terminal:
# manim -pql water_formation.py WaterMoleculeFormation

from manim import *

# --- Configuration Constants ---
# Using constants makes the code cleaner and easier to adjust.
OXYGEN_COLOR = RED
HYDROGEN_COLOR = GREEN_D
BOND_COLOR = BLUE_A

ATOM_RADIUS = 0.4
BOND_LENGTH = 1.5
BOND_STROKE_WIDTH = 10

# The H-O-H bond angle is approximately 104.5 degrees.
# We'll use half of that for rotating each hydrogen atom.
WATER_BOND_ANGLE = 104.5 * DEGREES
HALF_BOND_ANGLE = WATER_BOND_ANGLE / 2

class WaterMoleculeFormation(Scene):
    def construct(self):
        """
        The main method that creates the animation scene.
        """
        self.introduce_atoms()
        self.form_molecule()
        self.show_formula_and_explanation()
        self.wait(3)

    def introduce_atoms(self):
        """
        Creates and displays the individual Oxygen and Hydrogen atoms.
        """
        title = Text("Let's build a water molecule!", font_size=40).to_edge(UP)
        self.play(Write(title))

        # Create the atoms using a helper function for consistency
        self.oxygen = self._create_atom("O", OXYGEN_COLOR)
        self.h1 = self._create_atom("H", HYDROGEN_COLOR)
        self.h2 = self._create_atom("H", HYDROGEN_COLOR)

        # Learning 3: Position things explicitly and clearly.
        # Arrange them on screen to show they are separate reactants.
        self.oxygen.move_to(LEFT * 3)
        self.h1.move_to(RIGHT * 2 + UP * 1)
        self.h2.move_to(RIGHT * 2 + DOWN * 1)

        # Animate their appearance
        self.play(
            LaggedStart(
                FadeIn(self.oxygen, scale=0.5),
                FadeIn(self.h1, scale=0.5),
                FadeIn(self.h2, scale=0.5),
                lag_ratio=0.5
            )
        )
        self.wait(1)
        self.play(FadeOut(title))

    def form_molecule(self):
        """
        Animates the atoms moving and bonding to form the H2O molecule.
        """
        # --- Define the final, stable positions for the atoms ---
        # Learning 3: Positioning is explicit. Here we define the target state.
        
        # The Oxygen atom will be the center of our new molecule group.
        # We will move it to the center of the screen (ORIGIN).
        oxygen_target_pos = ORIGIN

        # The Hydrogen atoms will be positioned relative to the Oxygen.
        # We create a vector of BOND_LENGTH and rotate it by half the bond angle.
        h1_target_pos = oxygen_target_pos + (rotate_vector(DOWN * BOND_LENGTH, -HALF_BOND_ANGLE))
        h2_target_pos = oxygen_target_pos + (rotate_vector(DOWN * BOND_LENGTH, HALF_BOND_ANGLE))
        
        # --- Define the bonds that will form ---
        # The bonds are lines connecting the final positions of the atoms.
        # Learning 2: We must call .get_center() to get the position value for the line.
        bond1 = Line(oxygen_target_pos, h1_target_pos, color=BOND_COLOR, stroke_width=BOND_STROKE_WIDTH)
        bond2 = Line(oxygen_target_pos, h2_target_pos, color=BOND_COLOR, stroke_width=BOND_STROKE_WIDTH)

        # --- Animate the formation ---
        # We use AnimationGroup to play all animations simultaneously.
        self.play(
            AnimationGroup(
                # Atom movements
                self.oxygen.animate.move_to(oxygen_target_pos),
                self.h1.animate.move_to(h1_target_pos),
                self.h2.animate.move_to(h2_target_pos),
                # Bond formations
                Create(bond1),
                Create(bond2),
                lag_ratio=0.2,
                run_time=2.5
            )
        )
        self.wait(1)
        
        # Group the final molecule into a single object for easy manipulation.
        self.water_molecule = VGroup(self.oxygen, self.h1, self.h2, bond1, bond2)

    def show_formula_and_explanation(self):
        """
        Displays the chemical formula and a concluding text.
        """
        # Move the newly formed molecule up to make space.
        self.play(self.water_molecule.animate.scale(0.8).to_edge(UP, buff=1))

        # Use MathTex for a beautifully formatted chemical equation.
        formula = MathTex(
            r"\underbrace{2\text{H}}_{\text{2 Hydrogen Atoms}}",
            r"+",
            r"\underbrace{\text{O}}_{\text{1 Oxygen Atom}}",
            r"\rightarrow",
            r"\underbrace{\text{H}_2\text{O}}_{\text{1 Water Molecule}}",
            font_size=60
        ).next_to(self.water_molecule, DOWN, buff=1)

        self.play(Write(formula))
        self.wait(2)

    def _create_atom(self, label: str, atom_color: str) -> VGroup:
        """Helper function to create a standardized atom Mobject."""
        atom = Circle(radius=ATOM_RADIUS, color=atom_color, fill_opacity=1)
        atom_label = Text(label, font_size=36, weight=BOLD).move_to(atom.get_center())
        return VGroup(atom, atom_label)