Welcome to napari Sphinx Theme's documentation!
===============================================

This is the official Sphinx theme for napari documentation.
It extends the `pydata_sphinx_theme project <https://pydata-sphinx-theme.readthedocs.io/en/stable/>`__,
but adds custom styling.

Use it by changing this line in your conf.py file

.. code-block:: python

   html_theme = "napari_sphinx_theme"

And by including ``napari_sphinx_theme`` as a requirement in your documentation
installation.

Logo and favicon
~~~~~~~~~~~~~~~~

Sites get the napari logo and favicon from the theme, which takes them from
`napari-resources <https://github.com/napari/napari-resources>`__, so there is
nothing to copy into your repository. The logo sits next to your ``html_title``;
to show another name, or none, set ``text``:

.. code-block:: python

   html_theme_options = {"logo": {"text": "my napari plugin"}}

To use your own logo or favicon instead, set ``html_logo`` or ``html_favicon`` as
in any Sphinx site. pydata-sphinx-theme's ``image_light`` and ``image_dark``, and
sphinx-favicon's ``favicons``, work too.

Configuration for this demo
~~~~~~~~~~~~~~~~~~~~~~~~~~~

The full ``conf.py`` is

.. literalinclude:: conf.py

.. toctree::

   colors
   admonitions
   sphinx_design
   test_a_very_long_page_name
