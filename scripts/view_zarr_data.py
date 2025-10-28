#!/usr/bin/env python3
"""
PhysRisk Zarr Data Viewer

A command-line utility for inspecting and exploring PhysRisk hazard data stored in Zarr format.

Usage:
    python scripts/view_zarr_data.py list [--hazard-type TYPE] [--indicator-id ID]
    python scripts/view_zarr_data.py inspect <path>
    python scripts/view_zarr_data.py sample <path> --lon LONGITUDE --lat LATITUDE
    python scripts/view_zarr_data.py metadata <path> [--output json]

Examples:
    python scripts/view_zarr_data.py list

    python scripts/view_zarr_data.py list --hazard-type RiverineInundation

    python scripts/view_zarr_data.py inspect inundation/wri/v2/inunriver_rcp8p5_00000NorESM1-M_2050

    python scripts/view_zarr_data.py sample inundation/wri/v2/inunriver_rcp8p5_00000NorESM1-M_2050 --lon -74.0060 --lat 40.7128

    python scripts/view_zarr_data.py metadata inundation/wri/v2/inunriver_rcp8p5_00000NorESM1-M_2050 --output json
"""

import argparse
import json
import sys
from typing import Optional

import numpy as np

from physrisk.data.inventory import EmbeddedInventory
from physrisk.data.zarr_reader import ZarrReader


class ZarrDataViewer:
    """Utility class for viewing and inspecting Zarr hazard data."""

    def __init__(self):
        """Initialize the viewer with inventory and Zarr reader."""
        self.inventory = EmbeddedInventory()
        try:
            self.reader = ZarrReader()
            self.connected = True
        except Exception as e:
            print(f"Warning: Could not connect to S3 store: {e}")
            print("Some commands may not work without S3 access.")
            self.connected = False
            self.reader = None

    def list_resources(
        self, hazard_type: Optional[str] = None, indicator_id: Optional[str] = None
    ):
        """
        List available hazard resources from the inventory.

        Args:
            hazard_type: Filter by hazard type (e.g., 'RiverineInundation')
            indicator_id: Filter by indicator ID (e.g., 'flood_depth')
        """
        resources = self.inventory.resources

        filtered_resources = []
        for resource_id, resource in resources.items():
            if hazard_type and resource.hazard_type != hazard_type:
                continue
            if indicator_id and resource.indicator_id != indicator_id:
                continue
            filtered_resources.append((resource_id, resource))

        if not filtered_resources:
            print("No resources found matching the criteria.")
            return

        print(f"\nFound {len(filtered_resources)} hazard resources:\n")
        print(f"{'Hazard Type':<25} {'Indicator ID':<25} {'GCM Model':<20} {'Path'}")
        print("-" * 120)

        for _resource_id, resource in sorted(
            filtered_resources, key=lambda x: (x[1].hazard_type, x[1].indicator_id)
        ):
            gcm = resource.indicator_model_gcm or "N/A"
            path = resource.path
            print(
                f"{resource.hazard_type:<25} {resource.indicator_id:<25} {gcm:<20} {path}"
            )

        hazard_types = set(r.hazard_type for _, r in filtered_resources)
        indicator_ids = set(r.indicator_id for _, r in filtered_resources)

        print("\nSummary:")
        print(f"  Unique hazard types: {len(hazard_types)}")
        print(f"  Unique indicator IDs: {len(indicator_ids)}")
        print(f"  Total resources: {len(filtered_resources)}")

    def inspect_array(self, path: str):
        """
        Inspect a specific Zarr array and display its metadata.

        Args:
            path: Path to the Zarr array (e.g., 'inundation/wri/v2/...')
        """
        if not self.connected:
            print("Error: Not connected to S3 store. Cannot inspect array.")
            return

        try:
            z = self.reader._root[path]
        except KeyError:
            print(f"Error: Array not found at path: {path}")
            return
        except Exception as e:
            print(f"Error accessing array: {e}")
            return

        print(f"\nZarr Array Inspection: {path}\n")
        print("=" * 80)

        print("\nArray Properties:")
        print(f"  Shape: {z.shape}")
        print(f"  Dimensions: {z.ndim}D")
        print(f"  Data type: {z.dtype}")
        print(f"  Chunks: {z.chunks}")
        print(f"  Size: {z.nbytes / (1024**2):.2f} MB")
        print(f"  Compression: {z.compressor}")

        print("\nAttributes:")
        if hasattr(z, "attrs") and len(z.attrs) > 0:
            for key, value in sorted(z.attrs.items()):
                if key == "transform_mat3x3":
                    print(f"  {key}: {value[:6]}... (affine transform)")
                elif isinstance(value, (list, np.ndarray)) and len(str(value)) > 60:
                    print(f"  {key}: [{len(value)} values]")
                else:
                    print(f"  {key}: {value}")
        else:
            print("  No attributes found")

        index_values, index_units = self.reader.get_index_values(z)
        print("\nIndex Dimension:")
        print(f"  Values: {index_values}")
        print(f"  Units: {index_units}")
        print(f"  Count: {len(index_values)}")

        if "transform_mat3x3" in z.attrs:
            transform = z.attrs["transform_mat3x3"]
            crs = z.attrs.get("crs", "epsg:4326")
            print("\nSpatial Information:")
            print(f"  CRS: {crs}")
            print(f"  Pixel size X: {transform[0]:.6f}")
            print(f"  Pixel size Y: {transform[4]:.6f}")
            print(f"  Origin X: {transform[2]:.6f}")
            print(f"  Origin Y: {transform[5]:.6f}")

        print("\nData Statistics (sample from first index):")
        try:
            sample = z[0, :100, :100]
            valid_data = sample[~np.isnan(sample)]
            if len(valid_data) > 0:
                print(f"  Min: {np.min(valid_data):.4f}")
                print(f"  Max: {np.max(valid_data):.4f}")
                print(f"  Mean: {np.mean(valid_data):.4f}")
                print(f"  Std: {np.std(valid_data):.4f}")
                print(f"  NaN count: {np.sum(np.isnan(sample))}")
            else:
                print("  All values are NaN in sample")
        except Exception as e:
            print(f"  Could not compute statistics: {e}")

    def sample_data(self, path: str, longitude: float, latitude: float):
        """
        Sample data at a specific geographic location.

        Args:
            path: Path to the Zarr array
            longitude: Longitude coordinate
            latitude: Latitude coordinate
        """
        if not self.connected:
            print("Error: Not connected to S3 store. Cannot sample data.")
            return

        try:
            curves, in_bounds, index_values, units = self.reader.get_curves(
                path, np.array([longitude]), np.array([latitude]), interpolation="floor"
            )
        except KeyError:
            print(f"Error: Array not found at path: {path}")
            return
        except Exception as e:
            print(f"Error sampling data: {e}")
            return

        print("\nData Sample at Location")
        print("=" * 80)
        print(f"  Path: {path}")
        print(f"  Longitude: {longitude}")
        print(f"  Latitude: {latitude}")
        print(f"  In bounds: {in_bounds[0]}")
        print(f"  Units: {units}")

        if not in_bounds[0]:
            print("\nWarning: Coordinates are out of bounds for this dataset.")
            return

        print("\nValues:")
        print(f"  {'Index':<15} {'Value':<15}")
        print("-" * 30)

        for idx, val in zip(index_values, curves[0]):
            if np.isnan(val):
                print(f"  {idx:<15} {'NaN':<15}")
            else:
                print(f"  {idx:<15} {val:<15.4f}")

    def export_metadata(self, path: str, output_format: str = "text"):
        """
        Export metadata for a Zarr array.

        Args:
            path: Path to the Zarr array
            output_format: Output format ('text' or 'json')
        """
        if not self.connected:
            print("Error: Not connected to S3 store. Cannot export metadata.")
            return

        try:
            z = self.reader._root[path]
        except KeyError:
            print(f"Error: Array not found at path: {path}")
            return
        except Exception as e:
            print(f"Error accessing array: {e}")
            return

        index_values, index_units = self.reader.get_index_values(z)

        metadata = {
            "path": path,
            "shape": list(z.shape),
            "dtype": str(z.dtype),
            "chunks": list(z.chunks) if z.chunks else None,
            "size_mb": float(z.nbytes / (1024**2)),
            "compressor": str(z.compressor) if z.compressor else None,
            "attributes": dict(z.attrs) if hasattr(z, "attrs") else {},
            "index_values": (
                [float(v) for v in index_values]
                if isinstance(index_values[0], (int, float, np.number))
                else [str(v) for v in index_values]
            ),
            "index_units": index_units,
        }

        if output_format == "json":
            print(json.dumps(metadata, indent=2))
        else:
            print(f"\nMetadata for: {path}\n")
            print(json.dumps(metadata, indent=2))


def main():
    """Main entry point for the CLI."""
    parser = argparse.ArgumentParser(
        description="PhysRisk Zarr Data Viewer - Inspect and explore hazard data",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    list_parser = subparsers.add_parser("list", help="List available hazard resources")
    list_parser.add_argument(
        "--hazard-type", help="Filter by hazard type (e.g., RiverineInundation)"
    )
    list_parser.add_argument(
        "--indicator-id", help="Filter by indicator ID (e.g., flood_depth)"
    )

    inspect_parser = subparsers.add_parser(
        "inspect", help="Inspect a specific Zarr array"
    )
    inspect_parser.add_argument("path", help="Path to the Zarr array")

    sample_parser = subparsers.add_parser(
        "sample", help="Sample data at specific coordinates"
    )
    sample_parser.add_argument("path", help="Path to the Zarr array")
    sample_parser.add_argument(
        "--lon", type=float, required=True, help="Longitude coordinate"
    )
    sample_parser.add_argument(
        "--lat", type=float, required=True, help="Latitude coordinate"
    )

    metadata_parser = subparsers.add_parser("metadata", help="Export array metadata")
    metadata_parser.add_argument("path", help="Path to the Zarr array")
    metadata_parser.add_argument(
        "--output",
        choices=["text", "json"],
        default="text",
        help="Output format (default: text)",
    )

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    viewer = ZarrDataViewer()

    try:
        if args.command == "list":
            viewer.list_resources(args.hazard_type, args.indicator_id)
        elif args.command == "inspect":
            viewer.inspect_array(args.path)
        elif args.command == "sample":
            viewer.sample_data(args.path, args.lon, args.lat)
        elif args.command == "metadata":
            viewer.export_metadata(args.path, args.output)
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\nError: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
