Quick Start Guide
=================

Get up and running with physrisk in 5 minutes or less! This guide will help you install physrisk and run your first climate risk calculation.

Prerequisites
-------------

Before you begin, ensure you have:

* **Python 3.9 or later** installed on your system
* **Git** for cloning the repository (optional, if installing from source)
* **pip** or **uv** package manager

We recommend using `uv <https://docs.astral.sh/uv/>`_ for the fastest setup experience.

Installation
------------

Option 1: Install from PyPI (Recommended for Users)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The simplest way to install physrisk is via pip:

.. code-block:: bash

   pip install physrisk

This will install the latest stable release from PyPI.

Option 2: Install from Source (For Development)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

If you want to explore the examples or contribute to development:

1. **Clone the repository:**

   .. code-block:: bash

      git clone https://github.com/os-climate/physrisk.git
      cd physrisk

2. **Install uv** (if not already installed):

   .. code-block:: bash

      # On macOS and Linux
      curl -LsSf https://astral.sh/uv/install.sh | sh

      # On Windows
      powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

   See `uv installation docs <https://docs.astral.sh/uv/getting-started/installation/>`_ for more options.

3. **Set up the environment:**

   .. code-block:: bash

      uv sync

   This command creates a virtual environment in the ``.venv`` folder and installs all dependencies. It typically completes in under a minute.

4. **Activate the virtual environment** (optional):

   .. code-block:: bash

      # On macOS and Linux
      source .venv/bin/activate

      # On Windows
      .venv\Scripts\activate

Verify Installation
-------------------

Test that physrisk is installed correctly:

.. code-block:: bash

   python -c "import physrisk; print(f'physrisk version: {physrisk.__version__}')"

If you installed from source with uv:

.. code-block:: bash

   uv run python -c "import physrisk; print('physrisk imported successfully!')"

Quick Example
-------------

Here's a minimal example to calculate flood risk for a single asset:

.. code-block:: python

   from physrisk.requests import Requester
   from physrisk.api.v1.impact_req_resp import AssetImpactRequest, RealEstateAsset
   
   # Create a requester instance
   requester = Requester()
   
   # Define an asset (example: building in London)
   asset = RealEstateAsset(
       latitude=51.5074,
       longitude=-0.1278,
       location="London, UK",
       type="Buildings/Commercial"
   )
   
   # Create request for asset impact calculation
   request = AssetImpactRequest(
       assets=[asset],
       include_asset_level=True,
       include_measures=True,
       scenarios=["rcp8p5"],
       years=[2050]
   )
   
   # Get results
   response = requester.get(
       request_id="get_asset_impact",
       request_dict=request.model_dump()
   )
   
   print(f"Risk assessment complete for {asset.location}")

Next Steps
----------

Now that you have physrisk installed, explore these resources:

1. **Hello World Tutorial**: Start with the :doc:`hello_world` notebook for a complete walkthrough using local sample data
2. **Asset Level Impacts**: Learn about :doc:`asset_level_impacts` calculations
3. **Hazard Data**: Explore available :doc:`hazard_inventory` and indicators
4. **Custom Vulnerability**: Create :doc:`custom_vulnerability` models for your specific use case

Running Jupyter Notebooks
--------------------------

The getting started examples are provided as Jupyter notebooks. To run them:

1. **Install Jupyter** (if not already installed):

   .. code-block:: bash

      pip install jupyter

   Or with uv:

   .. code-block:: bash

      uv pip install jupyter

2. **Start Jupyter**:

   .. code-block:: bash

      jupyter notebook

   Or from the physrisk directory with uv:

   .. code-block:: bash

      uv run jupyter notebook

3. **Navigate to** ``docs/getting_started/`` and open any ``.ipynb`` file

Troubleshooting
---------------

Common Issues and Solutions
~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Issue: "ModuleNotFoundError: No module named 'physrisk'"**

*Solution:* Ensure you've activated the virtual environment or are using ``uv run`` to execute Python commands.

.. code-block:: bash

   # If installed from source
   source .venv/bin/activate  # macOS/Linux
   .venv\Scripts\activate     # Windows

**Issue: "uv: command not found"**

*Solution:* Install uv following the instructions at https://docs.astral.sh/uv/getting-started/installation/

**Issue: "Connection error when accessing hazard data"**

*Solution:* The full hazard datasets are hosted on AWS S3. For getting started without external dependencies, use the local sample data provided in the ``hello_world.ipynb`` example.

**Issue: "Python version incompatibility"**

*Solution:* physrisk requires Python 3.9 or later. Check your Python version:

.. code-block:: bash

   python --version

If needed, install a compatible version. With uv, you can manage Python versions:

.. code-block:: bash

   uv python install 3.11
   uv python pin 3.11

**Issue: Slow installation or dependency conflicts**

*Solution:* Using uv instead of pip typically resolves these issues due to its faster dependency resolution. If problems persist, try creating a fresh virtual environment:

.. code-block:: bash

   # Remove existing environment
   rm -rf .venv

   # Recreate with uv
   uv sync

Getting Help
------------

If you encounter issues not covered here:

* **Documentation**: https://physrisk.readthedocs.io
* **GitHub Issues**: https://github.com/os-climate/physrisk/issues
* **OS-Climate Community**: https://os-climate.org

Environment Variables (Optional)
---------------------------------

For advanced usage with custom data sources, you can configure these environment variables:

* ``OSC_S3_BUCKET``: S3 bucket for hazard data (default: ``os-climate-physical-risk``)
* ``OSC_S3_HAZARD_PATH``: Path within bucket (default: ``hazard-indicators/hazard.zarr``)
* ``OSC_S3_ACCESS_KEY``: AWS access key (optional, for private buckets)
* ``OSC_S3_SECRET_KEY``: AWS secret key (optional, for private buckets)

For getting started, these are not required as the examples use either public data or local sample data.

What's Next?
------------

You're now ready to start using physrisk! We recommend:

1. **Start with the Hello World example**: :doc:`hello_world` - A simple, self-contained example using local data
2. **Explore hazard indicators**: :doc:`hazard_indicators` - Learn about available climate hazard data
3. **Calculate asset impacts**: :doc:`asset_level_impacts` - Run risk assessments for your assets
4. **Customize for your needs**: :doc:`custom_vulnerability` - Adapt vulnerability models to your use case

Happy climate risk modeling! 🌍
