"""
Script to create sample Zarr arrays for getting started examples.
This creates minimal but functional hazard data for flood, heat, and wind.
"""

import numpy as np
import zarr
from pathlib import Path

def create_sample_flood_data(store_path: Path):
    """Create sample riverine inundation (flood) data."""
    return_periods = [2.0, 5.0, 10.0, 25.0, 50.0, 100.0, 250.0, 500.0, 1000.0]
    
    height, width = 100, 200
    
    transform = [
        360.0 / 43200,  # x scale (degrees per pixel)
        0.0,            # x shear
        -180.0,         # x offset (left edge)
        0.0,            # y shear
        -180.0 / 21600, # y scale (degrees per pixel, negative for top-down)
        90.0,           # y offset (top edge)
        0.0, 0.0, 1.0   # homogeneous coordinates
    ]
    
    root = zarr.open(str(store_path), mode='w')
    
    path = "inundation/example/flood_historical_2020"
    z = root.create_dataset(
        path,
        shape=(len(return_periods), height, width),
        chunks=(len(return_periods), 50, 50),
        dtype='f4',
    )
    
    z.attrs['transform_mat3x3'] = transform
    z.attrs['index_values'] = return_periods
    z.attrs['crs'] = 'epsg:4326'
    z.attrs['units'] = 'metres'
    z.attrs['dimensions'] = ['index', 'y', 'x']
    z.attrs['index_units'] = 'years'
    
    for i, rp in enumerate(return_periods):
        base_depth = 0.1 + (rp / 1000.0) * 2.0  # 0.1m to 2.1m
        y_gradient = np.linspace(0, 1, height)[:, np.newaxis]
        x_gradient = np.linspace(0, 1, width)[np.newaxis, :]
        
        pattern = base_depth * (0.5 + 0.3 * y_gradient + 0.2 * x_gradient)
        noise = np.random.RandomState(42 + i).normal(0, 0.1, (height, width))
        depths = np.maximum(0, pattern + noise)
        
        z[i, :, :] = depths
    
    path_future = "inundation/example/flood_rcp8p5_2050"
    z_future = root.create_dataset(
        path_future,
        shape=(len(return_periods), height, width),
        chunks=(len(return_periods), 50, 50),
        dtype='f4',
    )
    
    z_future.attrs['transform_mat3x3'] = transform
    z_future.attrs['index_values'] = return_periods
    z_future.attrs['crs'] = 'epsg:4326'
    z_future.attrs['units'] = 'metres'
    z_future.attrs['dimensions'] = ['index', 'y', 'x']
    z_future.attrs['index_units'] = 'years'
    
    for i, rp in enumerate(return_periods):
        base_depth = 0.15 + (rp / 1000.0) * 3.0  # 0.15m to 3.15m (50% increase)
        y_gradient = np.linspace(0, 1, height)[:, np.newaxis]
        x_gradient = np.linspace(0, 1, width)[np.newaxis, :]
        pattern = base_depth * (0.5 + 0.3 * y_gradient + 0.2 * x_gradient)
        noise = np.random.RandomState(100 + i).normal(0, 0.1, (height, width))
        depths = np.maximum(0, pattern + noise)
        z_future[i, :, :] = depths
    
    print(f"Created flood data at {store_path}")
    print(f"  - Historical: {path}")
    print(f"  - Future (RCP 8.5, 2050): {path_future}")


def create_sample_heat_data(store_path: Path):
    """Create sample chronic heat data (degree days above threshold)."""
    height, width = 100, 200
    
    transform = [
        360.0 / 43200, 0.0, -180.0,
        0.0, -180.0 / 21600, 90.0,
        0.0, 0.0, 1.0
    ]
    
    root = zarr.open(str(store_path), mode='a')  # Append mode
    
    path = "chronic_heat/example/degree_days_above_32c_historical_2005"
    z = root.create_dataset(
        path,
        shape=(1, height, width),
        chunks=(1, 50, 50),
        dtype='f4',
    )
    
    z.attrs['transform_mat3x3'] = transform
    z.attrs['index_values'] = [0]
    z.attrs['crs'] = 'epsg:4326'
    z.attrs['units'] = 'degree days'
    z.attrs['dimensions'] = ['index', 'y', 'x']
    
    y_gradient = np.linspace(200, 50, height)[:, np.newaxis]  # Decreases with latitude
    x_variation = 1.0 + 0.2 * np.sin(np.linspace(0, 4*np.pi, width))[np.newaxis, :]
    heat_data = y_gradient * x_variation
    noise = np.random.RandomState(42).normal(0, 10, (height, width))
    z[0, :, :] = np.maximum(0, heat_data + noise)
    
    path_future = "chronic_heat/example/degree_days_above_32c_ssp585_2050"
    z_future = root.create_dataset(
        path_future,
        shape=(1, height, width),
        chunks=(1, 50, 50),
        dtype='f4',
    )
    
    z_future.attrs['transform_mat3x3'] = transform
    z_future.attrs['index_values'] = [0]
    z_future.attrs['crs'] = 'epsg:4326'
    z_future.attrs['units'] = 'degree days'
    z_future.attrs['dimensions'] = ['index', 'y', 'x']
    
    heat_data_future = heat_data * 1.8  # 80% increase
    noise_future = np.random.RandomState(100).normal(0, 15, (height, width))
    z_future[0, :, :] = np.maximum(0, heat_data_future + noise_future)
    
    print("Created heat data:")
    print(f"  - Historical: {path}")
    print(f"  - Future (SSP5-8.5, 2050): {path_future}")


def create_sample_wind_data(store_path: Path):
    """Create sample wind (tropical cyclone) data."""
    return_periods = [10, 20, 30, 40, 50, 100, 200, 500, 1000]
    
    height, width = 100, 200
    
    transform = [
        360.0 / 43200, 0.0, -180.0,
        0.0, -180.0 / 21600, 90.0,
        0.0, 0.0, 1.0
    ]
    
    root = zarr.open(str(store_path), mode='a')  # Append mode
    
    path = "wind/example/max_speed_historical_2020"
    z = root.create_dataset(
        path,
        shape=(len(return_periods), height, width),
        chunks=(len(return_periods), 50, 50),
        dtype='f4',
    )
    
    z.attrs['transform_mat3x3'] = transform
    z.attrs['index_values'] = return_periods
    z.attrs['crs'] = 'epsg:4326'
    z.attrs['units'] = 'm/s'
    z.attrs['dimensions'] = ['index', 'y', 'x']
    z.attrs['index_units'] = 'years'
    
    for i, rp in enumerate(return_periods):
        base_speed = 20 + (rp / 1000.0) * 50  # 20 m/s to 70 m/s
        
        y_pos = np.linspace(0, 1, height)[:, np.newaxis]
        
        pattern = base_speed * (0.6 + 0.4 * np.sin(y_pos * np.pi))
        noise = np.random.RandomState(42 + i).normal(0, 2, (height, width))
        speeds = np.maximum(0, pattern + noise)
        
        z[i, :, :] = speeds
    
    path_future = "wind/example/max_speed_rcp8p5_2050"
    z_future = root.create_dataset(
        path_future,
        shape=(len(return_periods), height, width),
        chunks=(len(return_periods), 50, 50),
        dtype='f4',
    )
    
    z_future.attrs['transform_mat3x3'] = transform
    z_future.attrs['index_values'] = return_periods
    z_future.attrs['crs'] = 'epsg:4326'
    z_future.attrs['units'] = 'm/s'
    z_future.attrs['dimensions'] = ['index', 'y', 'x']
    z_future.attrs['index_units'] = 'years'
    
    for i, rp in enumerate(return_periods):
        base_speed = 22 + (rp / 1000.0) * 55  # 10% increase
        y_pos = np.linspace(0, 1, height)[:, np.newaxis]
        pattern = base_speed * (0.6 + 0.4 * np.sin(y_pos * np.pi))
        noise = np.random.RandomState(100 + i).normal(0, 2, (height, width))
        speeds = np.maximum(0, pattern + noise)
        z_future[i, :, :] = speeds
    
    print("Created wind data:")
    print(f"  - Historical: {path}")
    print(f"  - Future (RCP 8.5, 2050): {path_future}")


if __name__ == "__main__":
    script_dir = Path(__file__).parent
    store_path = script_dir / "hazard_sample.zarr"
    
    print(f"Creating sample hazard data at: {store_path}")
    print("=" * 60)
    
    create_sample_flood_data(store_path)
    print()
    create_sample_heat_data(store_path)
    print()
    create_sample_wind_data(store_path)
    
    print("=" * 60)
    print("Sample data creation complete!")
    print(f"\nData location: {store_path}")
    print("\nThis data can be used for getting started examples without")
    print("requiring access to external S3 buckets.")
