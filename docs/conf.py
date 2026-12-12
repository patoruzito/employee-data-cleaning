# Configuración de Sphinx: https://www.sphinx-doc.org/en/master/usage/configuration.html

project = "employee-data-cleaning"
copyright = "2026, Leonardo Lopez"
author = "Leonardo Lopez"
language = "es"

extensions = [
    "sphinx.ext.autodoc",  # API desde docstrings
    "sphinx.ext.napoleon",  # docstrings estilo Google
    "sphinx.ext.viewcode",  # link al código fuente
    "myst_nb",  # Markdown (MyST) + notebooks .ipynb (ya incluye myst_parser)
]

# notebooks/ es un symlink a ../notebooks: el notebook vive en un solo lugar.
exclude_patterns = ["_build", "notebooks/.ipynb_checkpoints"]

html_theme = "furo"
html_title = "Employee data cleaning"

# Renderiza el notebook con sus outputs guardados: no necesita el dataset para compilar.
nb_execution_mode = "off"
autodoc_typehints = "description"
autodoc_member_order = "bysource"  # orden del pipeline, no alfabético
# Plotly guarda cada figura como JSON propio + HTML: myst-nb no sabe renderizar el JSON
# y avisa, pero usa el HTML (se dibuja con plotly.js desde CDN). El aviso es ruido.
suppress_warnings = ["mystnb.unknown_mime_type"]
