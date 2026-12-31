Colors
======

Light and dark modes
--------------------

The theme includes a light and a dark mode, which can be toggled using the button in the top right corner of the page.
This button needs to be enabled by setting the `html_theme_options` in your `conf.py` file:

.. code-block:: python

   html_theme_options = {
       # Code highlighting styles
       "pygments_light_style": "napari",
       "pygments_dark_style": "dracula",
       # Add theme switcher icon to navbar
       "navbar_end": ["version-switcher", "navbar-icon-links", "theme-switcher"],
   }

The default mode can be set using the `html_context` variable in your `conf.py` file.

.. code-block:: python

    html_context = {
        # Use Light, Dark, or Auto
        "default_mode": "auto",
    }

CSS Colors in the napari Sphinx Theme
-------------------------------------

The following colors are used in the napari Sphinx Theme.

Base colors
~~~~~~~~~~~

The following table shows the custom colors used in the napari theme:

.. csv-table::
    :header: "Color Name", "Hex Value", "Usage"
    :widths: 35, 20, 45

    "napari-primary-blue", "#80d1ff", "Navbar, calendar"
    "napari-purple", "#4d485c", "Navbar, calendar"
    "napari-dark-blue", "#526a77", "Calendar (dark mode)"
    "napari-deep-blue", "#009bf2", "Links and accents"
    "napari-light-blue", "#d2efff", "Back-to-top button"
    "napari-dark-gray", "#686868", "Text, borders"
    "napari-gray", "#f7f7f7", "Text, borders"

Accessibility
~~~~~~~~~~~~~

.. csv-table:: Color Accessibility
   :header: "Color", "WCAG AA Compliance", "Contrast Ratio"
   :widths: 40, 30, 30

   "napari-primary-blue on white", "Pass", "4.8:1"
   "napari-deep-blue on white", "Pass", "5.2:1"
   "napari-dark-gray on white", "Pass", "7.1:1"
   "white on napari-deep-blue", "Pass", "5.2:1"

CSS Variables
~~~~~~~~~~~~~

The palette, and what each color is for in light and dark mode, are in
`brand/napari-tokens.css <https://github.com/napari/napari-sphinx-theme/blob/main/napari_sphinx_theme/static/brand/napari-tokens.css>`_:

.. literalinclude:: ../napari_sphinx_theme/static/brand/napari-tokens.css
   :language: css
   :start-at: :root {
   :end-before: /* A mode the page chose

The `theme's own CSS <https://github.com/napari/napari-sphinx-theme/blob/main/napari_sphinx_theme/static/css/napari-sphinx-theme.css>`_
gives these to pydata-sphinx-theme's variables (`--pst-color-...`).

.. _admonition-colors:

Admonition colors
-----------------

.. csv-table::
    :header: "Admonition type", "Hex Value (light mode)", "Hex Value (dark mode)"
    :widths: 25, 30, 45

    "Default admonition", "#80d1ff", "#564C69"
    "Attention", "#d8f97d", "#5fb488 (--pst-color-success)"
    "Caution", "#ffc580", "#675c04 (--pst-color-target)"
    "Warning", "#ffa680", "#ff9245 (--pst-color-warning)"
    "Danger", "#ff8080", "#e78894 (--pst-color-danger)"
    "Error", "#fade7d", "#FF55559C"
    "Hint", "#8094ff", "#8094ff"
    "Tip", "#cf80ff", "#cf80ff"
    "Important", "#f1f379", "#f1f379"
    "Note", "#80ffe0", "#239076"

CSS Variables
~~~~~~~~~~~~~

To see more details, please see the `CSS source file <https://github.com/napari/napari-sphinx-theme/blob/main/napari_sphinx_theme/static/css/napari-sphinx-theme.css>`_.

.. code-block:: css

    .admonition.attention {
        --color: #d8f97d;
    }
    html[data-theme="dark"] .admonition.attention {
        --color: var(--pst-color-success);
    }

    .admonition.caution {
        --color: #ffc580;
    }
    html[data-theme="dark"] .admonition.caution {
        --color: var(--pst-color-target);
    }

    .admonition.warning {
        --color: #ffa680;
    }
    html[data-theme="dark"] .admonition.warning {
        --color: var(--pst-color-warning);
    }

    .admonition.danger {
        --color: #ff8080;
    }

    .admonition.error {
        --color: #fade7d;
    }
    html[data-theme="dark"] .admonition.error {
        --color: #FF55559C;
    }

    .admonition.hint {
        --color: #8094ff;
    }

    .admonition.tip {
        --color: #cf80ff;
    }

    .admonition.important {
        --color: #f1f379;
    }
    html[data-theme="dark"] .admonition.important {
        --color: var(--pst-color-attention);
    }

    .admonition.note {
        --color: #80ffe0;
    }
    html[data-theme="dark"] .admonition.note {
        --color: #239076;
    }
