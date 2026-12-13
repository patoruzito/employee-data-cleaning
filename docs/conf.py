# Sphinx configuration: https://www.sphinx-doc.org/en/master/usage/configuration.html

project = "employee-data-cleaning"
copyright = "2026, Leonardo Lopez"
author = "Leonardo Lopez"
language = "en"

extensions = [
    "sphinx.ext.autodoc",  # API from docstrings
    "sphinx.ext.napoleon",  # Google-style docstrings
    "sphinx.ext.viewcode",  # link to the source code
    "myst_nb",  # Markdown (MyST) + .ipynb notebooks (already includes myst_parser)
]

# notebooks/ is a symlink to ../notebooks: the notebook lives in a single place.
exclude_patterns = ["_build", "notebooks/.ipynb_checkpoints"]

html_theme = "furo"
html_title = "Employee data cleaning"
html_static_path = ["_static"]
html_css_files = ["custom.css"]  # justified text + notebook cells/tables

# Render the notebook with its saved outputs: building doesn't need the dataset.
nb_execution_mode = "off"
autodoc_typehints = "description"
autodoc_member_order = "bysource"  # pipeline order, not alphabetical
# Plotly stores each figure as its own JSON + HTML: myst-nb can't render the JSON
# and warns, but uses the HTML (drawn with plotly.js from a CDN). The warning is noise.
suppress_warnings = ["mystnb.unknown_mime_type"]
