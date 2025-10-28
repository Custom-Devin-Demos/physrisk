Model Developer Guide
=====================

This guide provides an overview of the vulnerability model architecture in physrisk and explains how to create custom vulnerability models. For practical, executable examples, see the :doc:`cookbook notebooks <cookbook_simple_vulnerability>`.

Overview
--------

Vulnerability models in physrisk quantify how climate hazards impact assets. They form the bridge between hazard indicators (e.g., flood depth, wind speed) and asset impacts (e.g., damage, disruption). The physrisk architecture separates hazard data retrieval from vulnerability modeling, allowing modelers to focus on the impact relationships.

Key Concepts
~~~~~~~~~~~~

**Vulnerability Model**
    A model that translates hazard intensity into asset impact. For example, a flood vulnerability model might specify that 1 meter of flood depth causes 40% damage to a residential building.

**Hazard Indicator**
    A quantitative measure of a hazard, such as ``flood_depth`` (meters), ``max_speed`` (m/s for wind), or ``days_tas/above/35c`` (days per year above 35°C).

**Impact Type**
    The type of consequence being modeled. Common types include:
    
    - ``damage``: Physical damage to assets (fractional loss of asset value)
    - ``disruption``: Operational disruption (fractional loss of productivity/revenue)

**Acute vs. Chronic Hazards**
    
    - **Acute hazards** are infrequent events characterized by return periods (e.g., 100-year flood). Examples: floods, cyclones, wildfires.
    - **Chronic hazards** are long-term shifts characterized by parameter values (e.g., mean annual temperature). Examples: heat stress, drought, sea level rise.

Vulnerability Model Architecture
---------------------------------

The VulnerabilityModelBase Protocol
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

All vulnerability models implement the ``VulnerabilityModelBase`` protocol, which defines two key methods:

.. code-block:: python

    from physrisk.kernel.vulnerability_model import VulnerabilityModelBase
    from physrisk.kernel.assets import Asset
    from physrisk.kernel.hazard_model import HazardDataRequest, HazardDataResponse
    from physrisk.kernel.impact_distrib import ImpactDistrib
    
    class VulnerabilityModelBase(ABC):
        def get_data_requests(
            self, asset: Asset, *, scenario: str, year: int
        ) -> Union[HazardDataRequest, Sequence[HazardDataRequest]]:
            """Specify what hazard data is needed for this asset."""
            ...
        
        def get_impact(
            self, asset: Asset, hazard_data: Sequence[HazardDataResponse]
        ) -> ImpactDistrib:
            """Calculate impact distribution from hazard data."""
            ...

**get_data_requests()**
    Returns one or more ``HazardDataRequest`` objects specifying the hazard data needed to assess the asset. Each request includes:
    
    - ``hazard_type``: The type of hazard (e.g., ``RiverineInundation``, ``Wind``)
    - ``longitude``, ``latitude``: Asset location
    - ``scenario``: Climate scenario (e.g., ``"ssp585"``, ``"historical"``)
    - ``year``: Projection year (e.g., 2050)
    - ``indicator_id``: The specific hazard indicator needed (e.g., ``"flood_depth"``)

**get_impact()**
    Takes the hazard data responses and returns an ``ImpactDistrib`` object representing the probability distribution of impacts. For deterministic models, this is a single value with probability 1.

Model Hierarchy
~~~~~~~~~~~~~~~

Physrisk provides several base classes that implement common patterns:

**VulnerabilityModel** (for acute hazards)
    Simplifies acute hazard modeling by handling the conversion of return period curves to impact distributions. You only need to implement ``get_impact_curve()`` which defines how intensity maps to impact.

**DeterministicVulnerabilityModel** (for acute hazards)
    Even simpler for deterministic models. You provide intensity-impact curve points in the constructor, and the model handles everything else.

**VulnerabilityModelBase** (for chronic hazards)
    For chronic hazards, you typically implement the base protocol directly since the patterns vary more widely.

Model Registration
~~~~~~~~~~~~~~~~~~

Models are registered using decorators that specify which asset types and hazard types they apply to:

.. code-block:: python

    from physrisk.kernel.vulnerability_model import applies_to_events
    from physrisk.kernel.hazards import RiverineInundation
    
    @applies_to_events([RiverineInundation])
    class MyFloodModel(VulnerabilityModel):
        ...

The ``@applies_to_events`` decorator registers the model so it can be automatically discovered and used for the specified hazard types.

Two Approaches to Model Creation
---------------------------------

Physrisk supports two approaches to creating vulnerability models:

1. Code-Based Models
~~~~~~~~~~~~~~~~~~~~

Code-based models are Python classes that implement the ``VulnerabilityModelBase`` protocol. This approach offers maximum flexibility and is ideal for:

- Complex models with custom logic
- Models that require computation or data transformation
- Models that need to handle special cases
- Prototyping and research

Example structure:

.. code-block:: python

    class MyCustomModel(VulnerabilityModel):
        def __init__(self):
            # Define model parameters
            super().__init__(
                indicator_id="flood_depth",
                hazard_type=RiverineInundation,
                impact_type=ImpactType.damage,
                impact_bin_edges=np.array([0, 0.1, 0.2, ..., 1.0])
            )
        
        def get_impact_curve(self, intensity_bin_centres, asset):
            # Define how intensity maps to impact
            ...

See :doc:`cookbook_simple_vulnerability` for a complete example.

2. Configuration-Based Models
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Configuration-based models are defined using ``VulnerabilityConfigItem`` objects, typically stored in CSV files. This approach is ideal for:

- Standard vulnerability curves from literature
- Models that need to be easily updated without code changes
- Bulk definition of many similar models (e.g., regional variations)
- Production deployment

Example configuration item:

.. code-block:: python

    VulnerabilityConfigItem(
        hazard_class="RiverineInundation",
        asset_class="RealEstateAsset",
        asset_identifier="type=Buildings/Residential,location=Europe",
        indicator_id="flood_depth",
        indicator_units="metres",
        impact_id="damage",
        curve_type="indicator/piecewise_linear",
        points_x=[0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0],
        points_y=[0.0, 0.25, 0.4, 0.5, 0.6, 0.75, 0.85, 0.95, 1.0]
    )

Configuration items can be:

- Created programmatically in Python
- Loaded from CSV files using ``config_items_from_csv()``
- Converted to/from pandas DataFrames for analysis

See :doc:`cookbook_config_based_model` for a complete example.

Curve Types
~~~~~~~~~~~

Configuration-based models support several curve types:

**indicator/piecewise_linear**
    Linear interpolation between (intensity, impact) points. Most common for acute hazards.

**threshold/piecewise_linear**
    For indicators with multiple thresholds (e.g., SPEI drought index at -1, -2, -3). Impact is calculated for each threshold level.

**indicator/parametric**
    Exponential curve defined by activation threshold and scale parameter. Useful for smooth transitions.

Asset Identification
~~~~~~~~~~~~~~~~~~~~

Assets are matched to vulnerability curves using the ``asset_identifier`` field, which contains key-value pairs:

.. code-block:: python

    asset_identifier="type=Buildings/Residential,location=Europe"

The matching system:

1. Tries to match all specified attributes
2. Falls back to partial matches (e.g., just ``location`` or just ``type``)
3. Uses ``Generic`` as a wildcard that matches any value

This allows you to define specific curves for certain combinations while providing fallbacks.

Working with Hazard Data
-------------------------

Hazard Indicators
~~~~~~~~~~~~~~~~~

Physrisk provides access to a wide range of hazard indicators through the inventory system. Common indicators include:

**Flood hazards:**
    - ``flood_depth``: Inundation depth in meters (return period-based)

**Wind hazards:**
    - ``max_speed``: Maximum wind speed in m/s (return period-based)

**Heat hazards:**
    - ``days_tas/above/{threshold}c``: Days per year above temperature threshold
    - ``mean_degree_days/above/index``: Cooling degree days

**Drought hazards:**
    - ``months/spei{period}m/below/threshold``: Months per year below SPEI thresholds

The full inventory is available at ``src/physrisk/data/static/hazard/inventory.json`` and can be explored using the hazard inventory notebook.

Data Request Patterns
~~~~~~~~~~~~~~~~~~~~~

**Simple point query:**

.. code-block:: python

    HazardDataRequest(
        hazard_type=RiverineInundation,
        longitude=asset.longitude,
        latitude=asset.latitude,
        scenario="ssp585",
        year=2050,
        indicator_id="flood_depth"
    )

**With spatial buffer:**

.. code-block:: python

    HazardDataRequest(
        ...,
        buffer=1000  # 1km buffer around point
    )

**Multiple requests:**

.. code-block:: python

    def get_data_requests(self, asset, *, scenario, year):
        return [
            HazardDataRequest(..., indicator_id="flood_depth"),
            HazardDataRequest(..., indicator_id="max_speed")
        ]

Impact Distributions
--------------------

The ``ImpactDistrib`` class represents the probability distribution of impacts. For most models, you don't create these directly - the base classes handle it. However, understanding the structure is helpful:

**For acute hazards:**
    Impact distributions are derived from the convolution of hazard event distributions (return periods) and vulnerability distributions (impact given intensity).

**For chronic hazards:**
    Impact distributions are often deterministic (single value with probability 1) representing the expected annual impact.

**Exceedance curves:**
    Impact distributions can be converted to exceedance curves showing the probability of exceeding different impact levels.

Best Practices
--------------

Model Development
~~~~~~~~~~~~~~~~~

1. **Start simple**: Begin with a deterministic model before adding uncertainty
2. **Use existing patterns**: Leverage ``VulnerabilityModel`` or ``DeterministicVulnerabilityModel`` base classes
3. **Test with local data**: Use mock hazard data during development (see :doc:`testing_models`)
4. **Document sources**: Include references to literature or data sources in docstrings
5. **Validate results**: Compare outputs to expected values or published results

Configuration Management
~~~~~~~~~~~~~~~~~~~~~~~~~

1. **Use CSV for production**: Store configuration items in CSV files for version control
2. **Organize by source**: Group curves from the same source/methodology
3. **Include metadata**: Document curve sources, assumptions, and limitations
4. **Version your configs**: Track changes to vulnerability curves over time

Performance Considerations
~~~~~~~~~~~~~~~~~~~~~~~~~~

1. **Batch requests**: The calculation engine batches hazard data requests automatically
2. **Avoid redundant data**: Don't request the same hazard data multiple times
3. **Use appropriate resolution**: Consider whether point queries or buffered queries are needed
4. **Cache when possible**: For repeated calculations, consider caching hazard data

Common Patterns
---------------

Regional Variations
~~~~~~~~~~~~~~~~~~~

Define curves for different regions using the ``location`` attribute:

.. code-block:: python

    # Europe
    VulnerabilityConfigItem(
        asset_identifier="type=Buildings/Residential,location=Europe",
        points_x=[0, 1, 2, 3],
        points_y=[0, 0.3, 0.6, 0.9]
    )
    
    # Asia
    VulnerabilityConfigItem(
        asset_identifier="type=Buildings/Residential,location=Asia",
        points_x=[0, 1, 2, 3],
        points_y=[0, 0.4, 0.7, 0.95]
    )

Asset Type Hierarchies
~~~~~~~~~~~~~~~~~~~~~~

Use hierarchical type names with ``/`` separator:

.. code-block:: python

    "type=Buildings/Residential"
    "type=Buildings/Commercial"
    "type=Buildings/Industrial"

Generic Fallbacks
~~~~~~~~~~~~~~~~~

Provide generic curves as fallbacks:

.. code-block:: python

    VulnerabilityConfigItem(
        asset_identifier="type=Generic,location=Generic",
        ...
    )

Next Steps
----------

- **Quick start**: See :doc:`cookbook_simple_vulnerability` for a 5-minute example
- **Configuration approach**: See :doc:`cookbook_config_based_model` for CSV-based models
- **Custom hazards**: See :doc:`cookbook_custom_hazard` for integrating custom data
- **Testing**: See :doc:`testing_models` for validation and testing strategies

Additional Resources
--------------------

- :doc:`../vulnerability/vulnerability`: Detailed vulnerability model documentation
- :doc:`../../getting_started/cement_plants_example`: Complete worked example
- :doc:`../vulnerability/vulnerability_config`: Configuration format specification
- API Reference: ``physrisk.kernel.vulnerability_model``
