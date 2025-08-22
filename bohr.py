# To run this code, save it as a file (e.g., bohr_model.py) and run from your terminal:
# manim -pql bohr_model.py BohrModelNitrogen

from manim import *
import random

# --- Configuration Constants ---
PROTON_COLOR = RED
NEUTRON_COLOR = LIGHT_GRAY
ELECTRON_COLOR = YELLOW
SHELL_COLOR = GRAY
NUCLEUS_RADIUS = 0.4

K_SHELL_RADIUS = 1.5
L_SHELL_RADIUS = 2.5

# Speeds are in radians per second. Negative value for clockwise motion.
K_SHELL_SPEED = -0.8
L_SHELL_SPEED = -0.5

class BohrModelNitrogen(Scene):
    def construct(self):
        """
        The main method that creates the animation scene.
        """
        self.show_title()
        self.create_nucleus()
        self.create_k_shell()
        self.create_l_shell()
        self.run_animation()
        self.wait(3)

    def show_title(self):
        """Displays the title of the animation."""
        title = Text("Bohr's Model of a Nitrogen Atom (N)", font_size=40).to_edge(UP)
        self.play(Write(title))
        self.wait(1)
        self.play(FadeOut(title))

    def create_nucleus(self):
        """
        Creates the central nucleus with 7 protons and 7 neutrons clustered together.
        """
        nucleus_label = Text("Nucleus", font_size=24).shift(UP * 1)
        protons_label = Text("7 Protons", color=PROTON_COLOR, font_size=24).next_to(nucleus_label, DOWN, aligned_edge=LEFT)
        neutrons_label = Text("7 Neutrons", color=NEUTRON_COLOR, font_size=24).next_to(protons_label, DOWN, aligned_edge=LEFT)
        labels = VGroup(nucleus_label, protons_label, neutrons_label).to_edge(RIGHT)
        
        self.play(Write(labels))

        # Create a group for all the nucleus particles
        self.nucleus = VGroup()
        # Add 7 protons
        for _ in range(7):
            self.nucleus.add(Dot(self._get_random_point_in_nucleus(), color=PROTON_COLOR))
        # Add 7 neutrons
        for _ in range(7):
            self.nucleus.add(Dot(self._get_random_point_in_nucleus(), color=NEUTRON_COLOR))

        self.play(FadeIn(self.nucleus, scale=0.5, lag_ratio=0.1))
        self.wait(1)
        self.play(FadeOut(labels))

    def create_k_shell(self):
        """
        Creates the first electron shell (K shell) with 2 electrons.
        """
        # Learning 3: Explicitly define the shell and its label
        self.k_shell_path = Circle(radius=K_SHELL_RADIUS, color=SHELL_COLOR)
        k_label = MathTex("K \\text{ shell } (n=1)", font_size=32).next_to(self.k_shell_path, RIGHT)

        self.play(Create(self.k_shell_path), Write(k_label))
        
        # Create the electrons for this shell
        self.k_electrons = VGroup()
        for i in range(2):
            # Spread electrons evenly around the circle
            angle = i * TAU / 2
            pos = self.k_shell_path.point_at_angle(angle)
            electron = Dot(pos, color=ELECTRON_COLOR, radius=0.08)
            
            # Learning 2: Attach custom data (properties) to the object itself for the updater to use
            electron.orbit_radius = K_SHELL_RADIUS
            electron.angle = angle
            electron.speed = K_SHELL_SPEED
            self.k_electrons.add(electron)
            
        self.play(FadeIn(self.k_electrons))
        self.wait(1)

    def create_l_shell(self):
        """
        Creates the second electron shell (L shell) with 5 electrons.
        """
        self.l_shell_path = Circle(radius=L_SHELL_RADIUS, color=SHELL_COLOR)
        l_label = MathTex("L \\text{ shell } (n=2)", font_size=32).next_to(self.l_shell_path, LEFT)

        self.play(Create(self.l_shell_path), Write(l_label))

        self.l_electrons = VGroup()
        for i in range(5):
            angle = i * TAU / 5
            pos = self.l_shell_path.point_at_angle(angle)
            electron = Dot(pos, color=ELECTRON_COLOR, radius=0.08)
            
            electron.orbit_radius = L_SHELL_RADIUS
            electron.angle = angle
            electron.speed = L_SHELL_SPEED
            self.l_electrons.add(electron)

        self.play(FadeIn(self.l_electrons))
        self.wait(1)

    def run_animation(self):
        """
        Activates the electron movement by adding updaters.
        Learning 1: We add the updaters *after* all objects are created and shown.
        """
        all_electrons = VGroup(*self.k_electrons, *self.l_electrons)
        
        for electron in all_electrons:
            electron.add_updater(self.orbit_updater)

        # Let the animation run for a few seconds to show the orbiting motion
        self.wait(6)

        # It's good practice to clear updaters when done
        for electron in all_electrons:
            electron.clear_updaters()

    def orbit_updater(self, electron: Dot, dt: float):
        """
        An updater function that moves an electron in a perfect circle.
        It reads the custom properties we attached to the electron object.
        """
        # Update the angle based on time elapsed and the electron's speed
        electron.angle += electron.speed * dt
        
        # Calculate the new position using polar coordinates
        new_pos = electron.orbit_radius * np.array([
            np.cos(electron.angle),
            np.sin(electron.angle),
            0
        ])
        
        # Move the electron to the new position
        electron.move_to(new_pos)
        return electron

    def _get_random_point_in_nucleus(self) -> np.ndarray:
        """Helper function to get a random point within the nucleus radius."""
        angle = random.uniform(0, TAU)
        radius = random.uniform(0, NUCLEUS_RADIUS)
        return radius * np.array([np.cos(angle), np.sin(angle), 0])