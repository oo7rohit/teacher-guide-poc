# Manim POC Project

This repository contains proof-of-concept (POC) code for creating mathematical animations using the Manim library. The examples demonstrate various concepts in physics and chemistry through animated visualizations.

## Requirements

- Python 3.7 or higher
- Manim library (version 0.19.0)

## Setup Instructions

1. Clone this repository:
   ```bash
   git clone <repository-url>
   cd manim-poc
   ```

2. Create a virtual environment (recommended):
   ```bash
   python -m venv manim-env
   source manim-env/bin/activate  # On Windows: manim-env\Scripts\activate
   ```

3. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Examples Included

This POC project includes several example animations:

- `bohr.py` - Bohr's model of a Nitrogen atom with orbiting electrons
- `criss_cross_method.py` - Visualization of the criss-cross method for writing chemical formulas
- `molecule_of_compounds.py` - Molecular structures of various compounds
- `relative_motion.py` - Demonstration of relative motion concepts
- `displacement.py` - Visualization of displacement in physics
- `uniform_non_uniform.py` - Comparison between uniform and non-uniform motion
- `velocity_time_graph.py` - Velocity-time graph animations

## Running the Examples

To run any of the examples, use the following command format:

```bash
manim -pql <filename.py> <ClassName>
```

For example, to run the Bohr model animation:
```bash
manim -pql bohr.py BohrModelNitrogen
```

### Command Options:
- `-p`: Preview the animation in the default media player
- `-q`: Quality level (l = low, m = medium, h = high, p = production)
- `-l`: Use low quality (faster rendering)

## Project Structure

```
.
├── bohr.py
├── criss_cross_method.py
├── molecule_of_compounds.py
├── relative_motion.py
├── displacement.py
├── uniform_non_uniform.py
├── velocity_time_graph.py
├── requirements.txt
└── media/
```

## Additional Resources

- [Manim Documentation](https://docs.manim.community/)
- [Manim GitHub Repository](https://github.com/ManimCommunity/manim)
