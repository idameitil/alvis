# Protein Alignment Conservation Analyzer
[![DOI](https://zenodo.org/badge/1156497058.svg)](https://doi.org/10.5281/zenodo.20375232)

A tool for visualizing conserved residues in protein sequence alignments along with secondary structure annotations.

Alvis is available as a command line interface tool and as a web application at [alvis.idameitil.dk](https://alvis.idameitil.dk).

![Example conservation visualization](static/example_figure.svg)

## Features

- Upload ZIP files containing multiple FASTA alignment files
- Configure conservation thresholds (global or per-file)
- Generate SVG visualization with:
  - Color-coded conserved residues
  - Smart label positioning to avoid overlap
  - Sequence position markers
  - File names for each alignment
- Download SVG figures

### Cross alignment

Optionally, an alignment of all the proteins in all the groups can be provided to highlight which of the conserved residues in the individual groups are conserved in all of the groups. This will be shown as lines between the conserved residues.
has its own threshold

## Command line interface

### Installation

To install Alvis as a command line interface:

```bash
# 1. Clone this repo
git clone https://github.com/idameitil/alvis.git

# 2. Create a venv (optional)
python -m venv venv
source venv/bin/activate

# 3. Install the requirements
pip install -r requirements.txt

# 4. Install DSSP in one of the ways below (DSSP is an external binary — BioPython calls it as a subprocess)
# 4.a macOS (Homebrew)
brew install dssp

# 4.b Conda (any platform)
conda install -c salilab dssp

# 4.c Ubuntu / Debian
sudo apt install dssp

# 5. Verify that DSSP works:
mkdssp --version
```

> Note: The command line tool is not available on Windows.

### Usage

Available parameters:

```
alvis [-h] [-c CONFIG] [-t THRESHOLD] [-o OUTPUT] [--pdb PDB] [--chain CHAIN] [--name NAME] [fasta]
```

The command line interface tool has two modes; simple mode and config mode.

#### Simple mode

The simple mode is for running with a single group of proteins.

```bash
# Example
python cli.py example_data/globins_example/HBA.fasta -t 95 --pdb example_data/globins_example/1A3N.pdb --chain A -o result.svg
```

#### Config mode

The config mode is for running with multiple groups where the file paths are provided in a config file. 

```bash
# Example
python cli.py --config example_data/globins_example/config.json
```

```jsonl
{
  "groups": [
    {
      "name": "Hemoglobin α", // the name to be displayed next to the group (optional)
      "fasta": "HBA.fasta", // relative path of the fasta alignment file of the group
      "threshold": 95, // the percent conservation threshold for the group (default: 95)
      "pdb": "1A3N.pdb", // relative path of the pdb of the representative protein (optional)
      "chain": "A" // the pdb chain of the representative protein (optional)
    },
    {
      "name": "Hemoglobin β",
      "fasta": "HBB.fasta",
      "threshold": 95,
      "pdb": "1A3N.pdb",
      "chain": "B"
    },
    // ...
  ],
  "cross_alignment": "all.fasta", // a fasta file that contains the alignment of all the proteins in all the groups (optional)
  "cross_threshold": 95, // the percent conservation threshold for the cross alignment (optional)
  "output": "globins.svg" // the default output filename if unspecified as parameter (default: alvis_output.svg)
}

```

## Web application

- **[Getting started](docs/getting-started.md)** — install, run locally (Docker or Python), and a usage walkthrough
- **[Deployment](docs/deployment.md)** — production deployment guide (nginx + Docker on a VM)

## Color Scheme

Residues are colored using the ClustalX color scheme:
- **Blue** : A, V, I, L, M, F, W, P (hydrophobic)
- **Red** : K, R (basic/positive)
- **Magenta** : D, E (acidic/negative)
- **Green** : N, Q, S, T (polar)
- **Pink** : C (cysteine)
- **Orange** : G (glycine)
- **Cyan** : H, Y (aromatic/histidine)

## Technical Details

- **Maximum sequence length:** 400 residues
- **Conservation calculation:** Based on the most common residue at each position in the alignment
- **Label positioning:** Automatic vertical stacking when residues are clustered
- **File size limit:** 50 MB ZIP upload

## Project Structure

```
alvis/
├── app.py                 # Flask application
├── conservation.py        # Conservation analysis logic
├── structure.py           # Secondary structure extraction (PDB + DSSP)
├── svg_generator.py       # SVG generation with smart positioning
├── requirements.txt       # Python dependencies
├── models/                # Dataclasses + business logic
├── routes/                # Flask blueprints
├── templates/             # HTML templates
├── static/                # CSS, JS
├── docs/                  # Getting-started + deployment docs
└── deployment/            # Production compose file + nginx config
```

## Example FASTA Alignment Format

```
>Sequence1
MVHLTPEEKSAVTALWGKVN--VDEVGGEALG
>Sequence2
MVHLTPEEKTAVTALWGKVN--VDEVGGEALG
>Sequence3
MVHLTPEEKSAVNALWGKVNVGDEVGGEALG
```

## Citation

If you use Alvis in your research, please cite:

```bibtex
@software{meitil2026alvis,
  author       = {Meitil, Ida K. S. and Martinez Pineda, Diego Joshua},
  title        = {Alvis: Protein Alignment Conservation Visualizer},
  year         = {2026},
  version      = {1.0.0},
  doi          = {10.5281/zenodo.20375233},
  url          = {https://github.com/idameitil/alvis}
}
```

## License

Alvis is released under the MIT license. See [LICENSE](LICENSE).
