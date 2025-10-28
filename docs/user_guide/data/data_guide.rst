PhysRisk Data Guide
===================

This guide provides comprehensive information for data engineers working with PhysRisk's hazard data infrastructure. It covers the inventory system, Zarr array structure and conventions, data querying, and utilities for working with hazard data.

Overview
--------

PhysRisk uses Zarr arrays stored on S3 to provide hazard indicator data. The system is designed to:

- Store multi-dimensional climate hazard data efficiently
- Support multiple climate scenarios (RCP 4.5, RCP 8.5, SSP scenarios)
- Provide data for multiple projection years (2030, 2050, 2080, etc.)
- Enable fast spatial queries at specific locations
- Support both acute hazards (floods, cyclones) and chronic hazards (heat, drought)

The data infrastructure consists of three main components:

1. **Inventory System**: A registry of available hazard resources (``inventory.json``)
2. **Zarr Arrays**: Multi-dimensional arrays storing hazard indicator data
3. **Data Access Layer**: ``ZarrReader`` and ``HazardDataProvider`` classes for querying data

Inventory System
----------------

The inventory system is the central registry of all available hazard data resources. It is defined in ``src/physrisk/data/static/hazard/inventory.json`` and loaded by the ``EmbeddedInventory`` class.

Inventory Structure
~~~~~~~~~~~~~~~~~~~

Each hazard resource in the inventory is a JSON object with the following key fields:

.. code-block:: json

    {
        "hazard_type": "RiverineInundation",
        "group_id": "public",
        "path": "inundation/wri/v2/inunriver_{scenario}_000000000WATCH_{year}",
        "indicator_id": "flood_depth",
        "indicator_model_gcm": "historical",
        "display_name": "Flood depth/baseline (WRI)",
        "description": "World Resources Institute Aqueduct Floods baseline...",
        "license": "WRI Open Data Commitment: https://www.wri.org/data/open-data-commitment",
        "source": "WRI",
        "attribution": "Source © WRI — Aqueduct Floods v2 (2020), CC-BY-4.0",
        "scenarios": [
            {
                "id": "historical",
                "years": [1980]
            }
        ],
        "units": "metres",
        "resolution": "30 arcsec"
    }

Key Fields Explained
~~~~~~~~~~~~~~~~~~~~

**hazard_type**
    The type of hazard (e.g., ``RiverineInundation``, ``CoastalInundation``, ``Wind``, ``ChronicHeat``, ``Drought``). This corresponds to hazard classes defined in ``src/physrisk/kernel/hazards.py``.

**path**
    A template string that uniquely identifies the Zarr array. Placeholders like ``{scenario}`` and ``{year}`` are replaced at runtime to construct the full path to the data.

**indicator_id**
    The specific hazard indicator being measured (e.g., ``flood_depth``, ``wind_speed``, ``days_tas/above/35c``). Multiple resources can share the same indicator_id but differ in their climate model or scenario.

**indicator_model_gcm**
    The Global Climate Model (GCM) used to generate the projections (e.g., ``NorESM1-M``, ``GFDL-ESM2M``, ``historical`` for baseline data).

**scenarios**
    A list of available climate scenarios and their projection years. Common scenario IDs include:
    
    - ``historical``: Historical baseline data
    - ``rcp4p5``, ``rcp8p5``: Representative Concentration Pathways
    - ``ssp126``, ``ssp245``, ``ssp585``: Shared Socioeconomic Pathways

**units**
    The measurement units for the hazard indicator (e.g., ``metres``, ``m/s``, ``degrees C``).

**resolution**
    The spatial resolution of the data (e.g., ``30 arcsec`` ≈ 1 km at the equator).

Querying the Inventory
~~~~~~~~~~~~~~~~~~~~~~~

You can query available hazard data using the PhysRisk API or directly through Python:

.. code-block:: python

    import requests
    
    # Query via API
    base_url = "https://physrisk-api-physrisk.apps.osc-cl1.apps.os-climate.org/api/"
    url = base_url + "get_hazard_data_availability"
    hazard_resources = requests.post(url, json={}).json()["models"]
    
    # Filter by hazard type
    wind_resources = [r for r in hazard_resources if r["hazard_type"] == "Wind"]
    print(f"Found {len(wind_resources)} Wind resources")
    
    # Get specific resource details
    iris_resource = next(r for r in wind_resources if "iris" in r["path"])
    print(f"Path: {iris_resource['path']}")
    print(f"Scenarios: {iris_resource['scenarios']}")

For more examples, see ``docs/getting_started/hazard_inventory.ipynb``.

Zarr Array Structure and Conventions
-------------------------------------

PhysRisk uses Zarr arrays to store hazard indicator data. Zarr is a format for chunked, compressed, N-dimensional arrays designed for cloud storage.

Array Dimensions
~~~~~~~~~~~~~~~~

Hazard indicator arrays are 3-dimensional with the structure:

.. code-block:: text

    (index, latitude, longitude)

or more generally:

.. code-block:: text

    (index, spatial_y, spatial_x)

The meaning of the ``index`` dimension depends on the hazard type:

**Acute Hazards** (floods, cyclones, etc.)
    The index represents **return periods** in years (e.g., 10, 25, 50, 100, 250, 500, 1000). A return period of 100 years means there is a 1% probability of an event of that intensity occurring in any given year.

**Chronic Hazards with Thresholds** (heat days, degree days)
    The index represents **threshold values** (e.g., temperature thresholds of 30°C, 35°C, 40°C for counting hot days).

**Chronic Hazards without Thresholds** (fire probability, water stress)
    The index has a single element representing the indicator value.

Zarr Attributes
~~~~~~~~~~~~~~~

Each Zarr array includes metadata stored as attributes:

**transform_mat3x3**
    A 3x3 affine transformation matrix (stored as 9 values) that maps pixel coordinates to geographic coordinates. The first 6 values form the standard affine transform.

**crs**
    Coordinate Reference System (e.g., ``epsg:4326`` for WGS84 lat/lon). Defaults to ``epsg:4326`` if not specified.

**units**
    Measurement units for the hazard indicator values.

**dimensions**
    Names of the array dimensions (e.g., ``["index", "latitude", "longitude"]``).

**index_values** or **{dimension_name}_values**
    The actual values for the index dimension (e.g., return periods ``[10, 25, 50, 100, ...]`` or thresholds ``[30, 35, 40]``).

**index_units** or **{dimension_name}_units**
    Units for the index dimension (e.g., ``"years"`` for return periods, ``"degrees C"`` for temperature thresholds).

Example: Reading Zarr Metadata
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: python

    import zarr
    import s3fs
    
    # Connect to S3 bucket
    s3 = s3fs.S3FileSystem(anon=True)
    store = s3fs.S3Map(
        root="os-climate-physical-risk/hazard-indicators/hazard.zarr",
        s3=s3,
        check=False
    )
    root = zarr.open(store, mode='r')
    
    # Open a specific array
    path = "inundation/wri/v2/inunriver_historical_000000000WATCH_1980"
    z = root[path]
    
    # Inspect metadata
    print(f"Shape: {z.shape}")
    print(f"Chunks: {z.chunks}")
    print(f"Data type: {z.dtype}")
    print(f"CRS: {z.attrs.get('crs', 'epsg:4326')}")
    print(f"Units: {z.attrs.get('units', 'unknown')}")
    print(f"Return periods: {z.attrs.get('index_values', [])}")

Data Querying
-------------

PhysRisk provides two main classes for querying hazard data:

ZarrReader
~~~~~~~~~~

The ``ZarrReader`` class (``src/physrisk/data/zarr_reader.py``) provides low-level access to Zarr arrays.

**Key Methods:**

``get_curves(set_id, longitudes, latitudes, interpolation="floor")``
    Retrieves intensity curves at specific geographic coordinates.
    
    - **set_id**: Path to the Zarr array
    - **longitudes/latitudes**: Arrays of coordinates
    - **interpolation**: Method for spatial interpolation (``"floor"``, ``"linear"``, ``"max"``, ``"min"``)
    - **Returns**: Tuple of (curves, in_bounds, index_values, units)

``get_max_curves(set_id, shapes, interpolation="floor")``
    Retrieves maximum intensity curves within polygons.
    
    - **shapes**: List of shapely Polygon objects
    - **Returns**: Tuple of (curves_max, index_values, units)

``in_bounds(set_id, longitudes, latitudes)``
    Checks if coordinates are within the array's spatial bounds.

**Example Usage:**

.. code-block:: python

    from physrisk.data.zarr_reader import ZarrReader
    import numpy as np
    
    # Create reader (connects to S3 by default)
    reader = ZarrReader()
    
    # Query flood depth at specific locations
    set_id = "inundation/wri/v2/inunriver_rcp8p5_00000NorESM1-M_2050"
    lons = np.array([-74.0060, 0.1278])  # New York, London
    lats = np.array([40.7128, 51.5074])
    
    curves, in_bounds, return_periods, units = reader.get_curves(
        set_id, lons, lats, interpolation="floor"
    )
    
    print(f"Return periods: {return_periods}")
    print(f"Units: {units}")
    print(f"Flood depths at New York: {curves[0, :]}")
    print(f"Flood depths at London: {curves[1, :]}")

HazardDataProvider
~~~~~~~~~~~~~~~~~~

The ``HazardDataProvider`` class (``src/physrisk/data/hazard_data_provider.py``) provides higher-level data access with automatic resource selection, year interpolation, and cascading fallback.

**Key Features:**

- Automatically selects appropriate data sources from the inventory
- Interpolates between available years when exact year not available
- Falls back to alternative resources if coordinates are out of bounds
- Supports spatial buffering around points

**Key Method:**

``get_data_cascading(longitudes, latitudes, indicator_id, scenarios, years, hint=None, buffer=None, interpolate_years=False)``
    Retrieves hazard data with automatic resource selection and fallback.

**Example Usage:**

.. code-block:: python

    from physrisk.data.hazard_data_provider import HazardDataProvider
    from physrisk.data.inventory import EmbeddedInventory
    from physrisk.kernel.hazards import RiverineInundation
    import numpy as np
    import asyncio
    
    # Set up provider
    inventory = EmbeddedInventory()
    provider = HazardDataProvider(
        hazard_type=RiverineInundation,
        source_paths=inventory,
        interpolation="floor"
    )
    
    # Query data
    lons = np.array([-74.0060])
    lats = np.array([40.7128])
    
    async def get_data():
        results = await provider.get_data_cascading(
            longitudes=lons,
            latitudes=lats,
            indicator_id="flood_depth",
            scenarios=["rcp8p5"],
            years=[2050],
            interpolate_years=False
        )
        return results
    
    results = asyncio.run(get_data())
    
    for (scenario, year), result in results.items():
        print(f"Scenario: {scenario}, Year: {year}")
        print(f"Values shape: {result.values.shape}")
        print(f"Return periods: {result.indices}")
        print(f"Units: {result.units}")

Interpolation Methods
~~~~~~~~~~~~~~~~~~~~~

PhysRisk supports four interpolation methods for spatial queries:

**floor** (default)
    Nearest-neighbor interpolation using the pixel containing the coordinate. Fast and appropriate for most use cases.

**linear**
    Bilinear interpolation using the four surrounding pixels. Provides smoother results but slower.

**max**
    Returns the maximum value among the four surrounding pixels. Useful for conservative risk estimates.

**min**
    Returns the minimum value among the four surrounding pixels. Useful for optimistic estimates.

Data Viewing Utilities
-----------------------

PhysRisk provides a command-line utility for inspecting Zarr data. See :ref:`view_zarr_data_utility` for details.

The ``view_zarr_data.py`` script allows you to:

- List all available hazard resources
- Inspect Zarr array metadata (dimensions, attributes, chunks)
- View sample data values at specific coordinates
- Export metadata to JSON for further analysis

**Basic Usage:**

.. code-block:: bash

    # List all resources
    python scripts/view_zarr_data.py list
    
    # Inspect a specific resource
    python scripts/view_zarr_data.py inspect inundation/wri/v2/inunriver_rcp8p5_00000NorESM1-M_2050
    
    # Sample data at coordinates
    python scripts/view_zarr_data.py sample inundation/wri/v2/inunriver_rcp8p5_00000NorESM1-M_2050 --lon -74.0060 --lat 40.7128

See the script documentation for complete usage details.

Best Practices
--------------

When working with PhysRisk hazard data:

1. **Use HazardDataProvider for application code**: It handles resource selection, fallback, and year interpolation automatically.

2. **Use ZarrReader for direct data access**: When you need fine-grained control or are working with specific known paths.

3. **Check data coverage**: Always verify that your coordinates are within the spatial bounds of the data using ``in_bounds()`` or by checking the ``coverage_mask`` in results.

4. **Consider interpolation method**: Use ``"floor"`` for most cases, ``"linear"`` for smoother results, ``"max"`` for conservative risk estimates.

5. **Handle missing data**: Zarr arrays may contain NaN values for areas with no data. Always check for and handle NaN values in your results.

6. **Cache data when possible**: Repeated queries to the same locations can be expensive. Consider caching results for frequently accessed data.

7. **Use async operations**: The ``HazardDataProvider`` uses async methods for better performance with multiple queries.

Additional Resources
--------------------

- **Hazard Inventory Notebook**: ``docs/getting_started/hazard_inventory.ipynb`` - Examples of querying the inventory
- **Raster Indicators Notebook**: ``docs/user_guide/hazard_indicators/raster_indicators.ipynb`` - Details on Zarr conventions
- **Creating Data Loaders**: ``docs/user_guide/data/creating_data_loaders.ipynb`` - Guide for onboarding new data sources
- **API Reference**: Full API documentation for ``ZarrReader`` and ``HazardDataProvider`` classes

.. _view_zarr_data_utility:

View Zarr Data Utility
----------------------

The ``scripts/view_zarr_data.py`` utility provides command-line access to inspect and explore PhysRisk hazard data stored in Zarr format.

Installation and Setup
~~~~~~~~~~~~~~~~~~~~~~

The utility is included in the PhysRisk repository and requires the standard PhysRisk dependencies. No additional installation is needed if you have PhysRisk installed.

For anonymous access to public data:

.. code-block:: bash

    # No credentials needed for public data
    python scripts/view_zarr_data.py list

For authenticated access to private data, set environment variables:

.. code-block:: bash

    export OSC_S3_ACCESS_KEY="your-access-key"
    export OSC_S3_SECRET_KEY="your-secret-key"
    export OSC_S3_BUCKET="your-bucket-name"  # default: os-climate-physical-risk

Commands
~~~~~~~~

The utility supports several commands for exploring hazard data. Run with ``--help`` for complete usage information.
