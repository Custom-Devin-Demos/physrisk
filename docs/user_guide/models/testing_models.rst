Testing Vulnerability Models
=============================

This guide covers best practices for testing vulnerability models in physrisk, from unit testing with mock data to validation with live hazard data.

Overview
--------

Testing vulnerability models involves several stages:

1. **Unit testing** with mock hazard data to verify model logic
2. **Integration testing** with mock hazard stores to test data flow
3. **Validation testing** with live hazard data to verify real-world behavior
4. **Regression testing** to ensure model changes don't break existing functionality

This guide walks through each stage with practical examples.

Unit Testing with Mock Data
----------------------------

The simplest way to test a vulnerability model is with mock hazard data responses. This allows you to verify the model's impact calculation logic without depending on external data sources.

Basic Unit Test Structure
~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: python

    import unittest
    import numpy as np
    from physrisk.kernel.hazard_model import HazardEventDataResponse
    from physrisk.kernel.assets import RealEstateAsset
    from physrisk.kernel.hazards import RiverineInundation
    from physrisk.kernel.impact_distrib import ImpactType
    from physrisk.kernel.vulnerability_model import VulnerabilityModel
    
    class TestMyFloodModel(unittest.TestCase):
        def test_basic_impact_calculation(self):
            # Create your model
            model = MyFloodModel()
            
            # Create a test asset
            asset = RealEstateAsset(
                latitude=40.0, 
                longitude=-75.0,
                location="North America",
                type="Buildings/Residential"
            )
            
            # Create mock hazard data
            return_periods = np.array([5, 10, 25, 50, 100, 250, 500, 1000])
            flood_depths = np.array([0.1, 0.3, 0.6, 0.9, 1.2, 1.6, 2.0, 2.5])
            
            mock_response = HazardEventDataResponse(
                return_periods=return_periods,
                intensities=flood_depths,
                path="mock_data"
            )
            
            # Calculate impact
            impact = model.get_impact(asset, [mock_response])
            
            # Verify results
            self.assertGreater(impact.mean_impact(), 0)
            self.assertLess(impact.mean_impact(), 1.0)

Testing Vulnerability Curves
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Test that your vulnerability curves produce expected impacts at specific intensities:

.. code-block:: python

    def test_vulnerability_curve_values(self):
        model = MyFloodModel()
        asset = RealEstateAsset(latitude=40.0, longitude=-75.0)
        
        # Test specific flood depths
        test_cases = [
            (0.0, 0.0),    # No flood = no damage
            (0.5, 0.20),   # 0.5m flood = 20% damage
            (1.0, 0.40),   # 1.0m flood = 40% damage
            (5.0, 0.95),   # 5.0m flood = 95% damage
        ]
        
        for depth, expected_damage in test_cases:
            response = HazardEventDataResponse(
                return_periods=np.array([100.0]),
                intensities=np.array([depth]),
                path="test"
            )
            
            impact = model.get_impact(asset, [response])
            
            # Allow small tolerance for numerical precision
            self.assertAlmostEqual(
                impact.mean_impact(), 
                expected_damage, 
                places=2,
                msg=f"Failed for depth {depth}m"
            )

Testing Edge Cases
~~~~~~~~~~~~~~~~~~

Always test boundary conditions and edge cases:

.. code-block:: python

    def test_edge_cases(self):
        model = MyFloodModel()
        asset = RealEstateAsset(latitude=40.0, longitude=-75.0)
        
        # Test zero intensity
        zero_response = HazardEventDataResponse(
            return_periods=np.array([100.0]),
            intensities=np.array([0.0]),
            path="test"
        )
        impact = model.get_impact(asset, [zero_response])
        self.assertEqual(impact.mean_impact(), 0.0)
        
        # Test very high intensity
        extreme_response = HazardEventDataResponse(
            return_periods=np.array([1000.0]),
            intensities=np.array([10.0]),
            path="test"
        )
        impact = model.get_impact(asset, [extreme_response])
        self.assertLessEqual(impact.mean_impact(), 1.0)
        
        # Test empty return periods
        empty_response = HazardEventDataResponse(
            return_periods=np.array([]),
            intensities=np.array([]),
            path="test"
        )
        impact = model.get_impact(asset, [empty_response])
        # Should handle gracefully

Integration Testing with Mock Stores
-------------------------------------

Integration tests verify that your model works correctly with the hazard data retrieval system. Use mock Zarr stores to simulate real data sources.

Creating Mock Hazard Stores
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: python

    from tests.data.test_hazard_model_store import (
        ZarrStoreMocker,
        mock_hazard_model_store_inundation
    )
    from physrisk.data.pregenerated_hazard_model import ZarrHazardModel
    from physrisk.hazard_models.core_hazards import get_default_source_paths
    
    def test_with_mock_store(self):
        # Define test locations
        longitudes = np.array([-75.0, -74.0, -73.0])
        latitudes = np.array([40.0, 40.5, 41.0])
        
        # Define flood depth curve for each location
        flood_curve = np.array([0.1, 0.3, 0.6, 0.9, 1.2, 1.6, 2.0, 2.5, 3.0])
        
        # Create mock store
        store = mock_hazard_model_store_inundation(
            longitudes, latitudes, flood_curve
        )
        
        # Create hazard model with mock store
        hazard_model = ZarrHazardModel(
            source_paths=get_default_source_paths(),
            store=store
        )
        
        # Test your model with the mock hazard model
        # ... rest of test

Testing with calculate_impacts
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Test the full impact calculation pipeline:

.. code-block:: python

    from physrisk.kernel.impact import calculate_impacts
    from physrisk.kernel.vulnerability_model import DictBasedVulnerabilityModels
    
    def test_full_pipeline(self):
        # Create mock hazard model
        store = mock_hazard_model_store_inundation(
            longitudes=np.array([-75.0]),
            latitudes=np.array([40.0]),
            curve=np.array([0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5])
        )
        
        hazard_model = ZarrHazardModel(
            source_paths=get_default_source_paths(),
            store=store
        )
        
        # Create vulnerability models
        vulnerability_models = DictBasedVulnerabilityModels({
            RealEstateAsset: [MyFloodModel()]
        })
        
        # Create test assets
        assets = [
            RealEstateAsset(
                latitude=40.0,
                longitude=-75.0,
                location="North America",
                type="Buildings/Residential"
            )
        ]
        
        # Calculate impacts
        results = calculate_impacts(
            assets,
            hazard_model,
            vulnerability_models,
            scenarios=["rcp8p5"],
            years=[2050]
        )
        
        # Verify results
        key = (assets[0], RiverineInundation, "rcp8p5", 2050)
        self.assertIn(key, results)
        self.assertGreater(results[key][0].impact.mean_impact(), 0)

Testing Configuration-Based Models
-----------------------------------

Configuration-based models require testing both the configuration loading and the model behavior.

Testing Configuration Items
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: python

    from physrisk.vulnerability_models.config_based_impact_curves import (
        VulnerabilityConfigItem,
        config_items_to_csv,
        config_items_from_csv
    )
    import tempfile
    import os
    
    def test_config_serialization(self):
        # Create config items
        config_items = [
            VulnerabilityConfigItem(
                hazard_class="Wind",
                asset_class="RealEstateAsset",
                asset_identifier="type=Buildings/Residential,location=Europe",
                indicator_id="max_speed",
                indicator_units="m/s",
                impact_id="damage",
                curve_type="indicator/piecewise_linear",
                points_x=[20, 30, 40, 50, 60, 70, 80, 90, 100],
                points_y=[0.0, 0.0, 0.01, 0.04, 0.12, 0.23, 0.35, 0.48, 0.65]
            )
        ]
        
        # Save to CSV
        temp_dir = tempfile.mkdtemp()
        csv_path = os.path.join(temp_dir, "test_config.csv")
        config_items_to_csv(config_items, csv_path)
        
        # Load back
        loaded_items = config_items_from_csv(csv_path)
        
        # Verify
        self.assertEqual(len(loaded_items), len(config_items))
        self.assertEqual(loaded_items[0].hazard_class, "Wind")
        self.assertEqual(loaded_items[0].points_x, config_items[0].points_x)

Testing Configuration-Based Models
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: python

    from physrisk.vulnerability_models.vulnerability import VulnerabilityModelsFactory
    
    def test_config_based_model(self):
        # Create configuration
        config_items = [
            VulnerabilityConfigItem(
                hazard_class="Wind",
                asset_class="RealEstateAsset",
                asset_identifier="type=Buildings/Residential,location=Europe",
                indicator_id="max_speed",
                indicator_units="m/s",
                impact_id="damage",
                curve_type="indicator/piecewise_linear",
                points_x=[20, 30, 40, 50, 60, 70, 80, 90, 100],
                points_y=[0.0, 0.0, 0.01, 0.04, 0.12, 0.23, 0.35, 0.48, 0.65]
            )
        ]
        
        # Create models from configuration
        factory = VulnerabilityModelsFactory(config=config_items)
        vuln_models = factory.vulnerability_models()
        
        # Get models for asset type
        models = vuln_models.vuln_model_for_asset_of_type(RealEstateAsset)
        self.assertGreater(len(models), 0)
        
        # Test the model
        asset = RealEstateAsset(
            latitude=52.52, longitude=13.405,
            location="Europe", type="Buildings/Residential"
        )
        
        response = HazardEventDataResponse(
            return_periods=np.array([100.0]),
            intensities=np.array([50.0]),  # 50 m/s wind
            path="test"
        )
        
        impact = models[0].get_impact(asset, [response])
        
        # Should match configured curve: 50 m/s -> 0.04 damage
        self.assertAlmostEqual(impact.mean_impact(), 0.04, places=2)

Validation with Live Data
--------------------------

Once unit and integration tests pass, validate your model with live hazard data.

Transitioning to Live Data
~~~~~~~~~~~~~~~~~~~~~~~~~~~

Start by testing with a small number of real locations:

.. code-block:: python

    from physrisk.data.pregenerated_hazard_model import ZarrHazardModel
    from physrisk.hazard_models.core_hazards import get_default_source_paths
    
    def test_with_live_data(self):
        """Test with actual hazard data (requires S3 access)."""
        
        # Create real hazard model
        hazard_model = ZarrHazardModel(
            source_paths=get_default_source_paths()
        )
        
        # Test with known locations
        test_assets = [
            RealEstateAsset(
                latitude=40.7128,  # New York City
                longitude=-74.0060,
                location="North America",
                type="Buildings/Residential"
            ),
            RealEstateAsset(
                latitude=51.5074,  # London
                longitude=-0.1278,
                location="Europe",
                type="Buildings/Residential"
            )
        ]
        
        vulnerability_models = DictBasedVulnerabilityModels({
            RealEstateAsset: [MyFloodModel()]
        })
        
        results = calculate_impacts(
            test_assets,
            hazard_model,
            vulnerability_models,
            scenarios=["rcp8p5"],
            years=[2050]
        )
        
        # Verify reasonable results
        for asset in test_assets:
            key = (asset, RiverineInundation, "rcp8p5", 2050)
            if key in results:
                impact = results[key][0].impact.mean_impact()
                # Check impact is in reasonable range
                self.assertGreaterEqual(impact, 0.0)
                self.assertLessEqual(impact, 1.0)

Validation Checks
~~~~~~~~~~~~~~~~~

When validating with live data, check for:

1. **Reasonable impact ranges**: Impacts should be between 0 and 1
2. **Monotonicity**: Higher hazard intensities should generally produce higher impacts
3. **Geographic consistency**: Similar locations should have similar impacts
4. **Scenario consistency**: Future scenarios should generally show higher impacts than historical
5. **Return period consistency**: Longer return periods should show higher impacts

.. code-block:: python

    def validate_monotonicity(self):
        """Verify that impacts increase with hazard intensity."""
        model = MyFloodModel()
        asset = RealEstateAsset(latitude=40.0, longitude=-75.0)
        
        depths = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0]
        impacts = []
        
        for depth in depths:
            response = HazardEventDataResponse(
                return_periods=np.array([100.0]),
                intensities=np.array([depth]),
                path="test"
            )
            impact = model.get_impact(asset, [response])
            impacts.append(impact.mean_impact())
        
        # Verify monotonicity
        for i in range(len(impacts) - 1):
            self.assertLessEqual(
                impacts[i], 
                impacts[i + 1],
                msg=f"Impact decreased from {depths[i]}m to {depths[i+1]}m"
            )

Best Practices
--------------

Test Organization
~~~~~~~~~~~~~~~~~

Organize tests by model type and testing stage:

.. code-block:: text

    tests/
    └── vulnerability_models/
        ├── test_my_flood_model.py          # Unit tests
        ├── test_my_flood_model_integration.py  # Integration tests
        └── test_my_flood_model_validation.py   # Validation tests

Use descriptive test names that explain what is being tested:

.. code-block:: python

    def test_zero_flood_depth_produces_zero_damage(self):
        ...
    
    def test_extreme_flood_depth_caps_at_100_percent_damage(self):
        ...
    
    def test_model_handles_missing_asset_attributes_gracefully(self):
        ...

Fixtures and Helpers
~~~~~~~~~~~~~~~~~~~~

Create reusable fixtures for common test data:

.. code-block:: python

    import pytest
    
    @pytest.fixture
    def sample_flood_depths():
        return np.array([0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0])
    
    @pytest.fixture
    def sample_return_periods():
        return np.array([5, 10, 25, 50, 100, 250, 500, 1000])
    
    @pytest.fixture
    def test_asset():
        return RealEstateAsset(
            latitude=40.0,
            longitude=-75.0,
            location="North America",
            type="Buildings/Residential"
        )
    
    def test_with_fixtures(sample_flood_depths, sample_return_periods, test_asset):
        response = HazardEventDataResponse(
            return_periods=sample_return_periods,
            intensities=sample_flood_depths,
            path="test"
        )
        # ... rest of test

Parametrized Tests
~~~~~~~~~~~~~~~~~~

Use parametrized tests to test multiple scenarios efficiently:

.. code-block:: python

    @pytest.mark.parametrize("depth,expected_damage", [
        (0.0, 0.00),
        (0.5, 0.20),
        (1.0, 0.40),
        (2.0, 0.70),
        (5.0, 0.95),
    ])
    def test_damage_at_specific_depths(depth, expected_damage):
        model = MyFloodModel()
        asset = RealEstateAsset(latitude=40.0, longitude=-75.0)
        
        response = HazardEventDataResponse(
            return_periods=np.array([100.0]),
            intensities=np.array([depth]),
            path="test"
        )
        
        impact = model.get_impact(asset, [response])
        assert abs(impact.mean_impact() - expected_damage) < 0.01

Continuous Integration
~~~~~~~~~~~~~~~~~~~~~~

Run tests automatically on every commit:

.. code-block:: yaml

    # .github/workflows/test.yml
    name: Test Models
    on: [push, pull_request]
    
    jobs:
      test:
        runs-on: ubuntu-latest
        steps:
          - uses: actions/checkout@v2
          - name: Set up Python
            uses: actions/setup-python@v2
            with:
              python-version: '3.10'
          - name: Install dependencies
            run: |
              pip install uv
              uv sync
          - name: Run tests
            run: uv run pytest tests/vulnerability_models/

Common Pitfalls
---------------

1. **Not testing edge cases**: Always test zero intensity, extreme intensity, and empty data
2. **Hardcoding test values**: Use constants or fixtures for test data
3. **Testing implementation details**: Test behavior, not internal implementation
4. **Ignoring numerical precision**: Use ``assertAlmostEqual`` for floating-point comparisons
5. **Not testing error handling**: Verify models handle invalid inputs gracefully
6. **Skipping integration tests**: Unit tests alone don't catch data flow issues
7. **Not validating with live data**: Mock tests can miss real-world issues

Debugging Failed Tests
----------------------

When tests fail, use these debugging strategies:

Print Intermediate Values
~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: python

    def test_with_debugging(self):
        model = MyFloodModel()
        asset = RealEstateAsset(latitude=40.0, longitude=-75.0)
        
        response = HazardEventDataResponse(
            return_periods=np.array([100.0]),
            intensities=np.array([1.0]),
            path="test"
        )
        
        impact = model.get_impact(asset, [response])
        
        # Print for debugging
        print(f"Return periods: {response.return_periods}")
        print(f"Intensities: {response.intensities}")
        print(f"Mean impact: {impact.mean_impact()}")
        print(f"Impact bins: {impact.bin_edges}")
        print(f"Impact probs: {impact.prob}")
        
        self.assertGreater(impact.mean_impact(), 0)

Visualize Results
~~~~~~~~~~~~~~~~~

.. code-block:: python

    import matplotlib.pyplot as plt
    
    def test_and_visualize(self):
        model = MyFloodModel()
        asset = RealEstateAsset(latitude=40.0, longitude=-75.0)
        
        depths = np.linspace(0, 5, 50)
        impacts = []
        
        for depth in depths:
            response = HazardEventDataResponse(
                return_periods=np.array([100.0]),
                intensities=np.array([depth]),
                path="test"
            )
            impact = model.get_impact(asset, [response])
            impacts.append(impact.mean_impact())
        
        plt.figure(figsize=(10, 6))
        plt.plot(depths, impacts, 'b-', linewidth=2)
        plt.xlabel('Flood Depth (m)')
        plt.ylabel('Expected Damage')
        plt.title('Vulnerability Curve')
        plt.grid(True, alpha=0.3)
        plt.savefig('/tmp/vulnerability_curve.png')
        print("Saved visualization to /tmp/vulnerability_curve.png")

Summary
-------

Testing vulnerability models requires a multi-stage approach:

1. **Start with unit tests** using mock data to verify model logic
2. **Add integration tests** with mock stores to test data flow
3. **Validate with live data** to ensure real-world applicability
4. **Use continuous integration** to catch regressions early
5. **Follow best practices** for test organization and naming
6. **Debug systematically** when tests fail

Well-tested models are more reliable, easier to maintain, and give users confidence in the results.

Next Steps
----------

- Review the :doc:`model_developer_guide` for model architecture details
- Try the cookbook examples: :doc:`cookbook_simple_vulnerability`, :doc:`cookbook_config_based_model`, :doc:`cookbook_custom_hazard`
- Examine existing tests in ``tests/vulnerability_models/`` for more examples
- Consult the `CONTRIBUTING.md <https://github.com/os-climate/physrisk/blob/main/CONTRIBUTING.md>`_ guide for project testing standards
