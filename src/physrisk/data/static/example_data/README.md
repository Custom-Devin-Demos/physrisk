# Example Data for Getting Started

This directory contains minimal sample hazard data for use in getting started examples and tutorials. The data is stored in Zarr format and can be used without requiring access to external S3 buckets.

## Purpose

The sample data enables new users to:
- Run basic physrisk examples locally
- Understand the structure of hazard data
- Test asset impact calculations without external dependencies
- Learn the physrisk API with working examples

## Data Structure

The sample data is stored in `hazard_sample.zarr/` and follows the same structure as the production hazard data, but covers a much smaller geographic area (approximately 0.83° × 1.67°) with 100×200 pixel resolution.

### Zarr Format

All datasets are stored as Zarr arrays with the following attributes:
- `transform_mat3x3`: Affine transformation matrix for coordinate conversion
- `index_values`: Return periods (for acute hazards) or threshold values (for chronic hazards)
- `crs`: Coordinate reference system (EPSG:4326 for WGS84)
- `units`: Measurement units for the hazard indicator
- `dimensions`: Dimension names (typically ['index', 'y', 'x'])

### Included Hazards

#### 1. Riverine Inundation (Flood)

**Hazard Type:** Acute (event-based with return periods)

**Datasets:**
- `inundation/example/flood_historical_2020` - Historical baseline (2020)
- `inundation/example/flood_rcp8p5_2050` - Future projection (RCP 8.5, 2050)

**Return Periods:** 2, 5, 10, 25, 50, 100, 250, 500, 1000 years

**Units:** metres (flood depth)

**Description:** Simulated riverine flood depths at different return periods. The future scenario shows increased flood depths due to climate change impacts (~50% increase).

#### 2. Chronic Heat (Degree Days)

**Hazard Type:** Chronic (parameter-based)

**Datasets:**
- `chronic_heat/example/degree_days_above_32c_historical_2005` - Historical baseline (2005)
- `chronic_heat/example/degree_days_above_32c_ssp585_2050` - Future projection (SSP5-8.5, 2050)

**Units:** degree days

**Description:** Annual degree days above 32°C threshold. The future scenario shows increased heat exposure due to climate warming (~80% increase).

#### 3. Wind (Tropical Cyclone)

**Hazard Type:** Acute (event-based with return periods)

**Datasets:**
- `wind/example/max_speed_historical_2020` - Historical baseline (2020)
- `wind/example/max_speed_rcp8p5_2050` - Future projection (RCP 8.5, 2050)

**Return Periods:** 10, 20, 30, 40, 50, 100, 200, 500, 1000 years

**Units:** m/s (wind speed)

**Description:** Maximum wind speeds at different return periods. The future scenario shows slightly increased wind speeds (~10% increase).

## Geographic Coverage

The sample data covers a small region with the following characteristics:
- **Width:** 200 pixels (~1.67 degrees longitude)
- **Height:** 100 pixels (~0.83 degrees latitude)
- **Resolution:** ~0.0083 degrees per pixel (approximately 1 km at the equator)
- **Coordinate System:** WGS84 (EPSG:4326)

The data uses the same global grid structure as production data but only populates a small subset of pixels.

## Usage Example

```python
import zarr
from pathlib import Path

# Open the sample data store
data_dir = Path(__file__).parent
store_path = data_dir / "hazard_sample.zarr"
root = zarr.open(str(store_path), mode='r')

# Access flood data
flood_data = root['inundation/example/flood_historical_2020']
print(f"Shape: {flood_data.shape}")
print(f"Return periods: {flood_data.attrs['index_values']}")
print(f"Units: {flood_data.attrs['units']}")

# Get flood depth at 100-year return period (index 5)
depth_100yr = flood_data[5, :, :]
print(f"100-year flood depth range: {depth_100yr.min():.2f} - {depth_100yr.max():.2f} m")
```

## Integration with physrisk

To use this sample data with physrisk's `ZarrReader`, you need to:

1. Create a local Zarr store pointing to this directory
2. Configure the `ZarrReader` to use the local store instead of S3
3. Use the example paths in your hazard data requests

See the `hello_world.ipynb` notebook in `docs/getting_started/` for a complete working example.

## Regenerating the Data

If you need to regenerate the sample data (e.g., with different parameters), run:

```bash
cd src/physrisk/data/static/example_data
python create_sample_data.py
```

This will recreate the `hazard_sample.zarr/` directory with fresh sample data.

## Data Characteristics

### Flood Data
- Depths range from 0 to ~2.1m (historical) and 0 to ~3.15m (future)
- Spatial patterns include gradients and realistic variation
- Return period curves show monotonic increase

### Heat Data
- Degree days range from ~50 to ~200 (historical) and ~90 to ~360 (future)
- Higher values in lower latitudes (simulating warmer regions)
- Includes spatial variation and noise

### Wind Data
- Wind speeds range from ~20 to ~70 m/s (historical) and ~22 to ~77 m/s (future)
- Spatial patterns simulate cyclone-prone regions
- Return period curves show monotonic increase

## Limitations

This sample data is intended for **educational and testing purposes only**:

- **Not for production use:** Data is synthetic and does not represent real climate projections
- **Limited coverage:** Only covers a small geographic region
- **Simplified patterns:** Uses basic mathematical patterns rather than climate model outputs
- **No validation:** Has not been validated against observed data

For production use cases, use the full hazard datasets available through the OS-Climate data infrastructure.

## License

This sample data is provided under the same license as the physrisk library (Apache 2.0).

## Questions?

For questions about using this sample data or physrisk in general, please refer to:
- Main documentation: https://physrisk.readthedocs.io
- GitHub repository: https://github.com/os-climate/physrisk
