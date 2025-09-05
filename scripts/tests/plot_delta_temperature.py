#!/usr/bin/env python3
"""
Script to plot delta temperature data from EPICA netCDF files.

This script creates two plots:
1. Full time series of delta temperature data
2. Detailed view of the last 100 years (1900-2000)

Usage:
    python plot_delta_temperature.py <netcdf_file_path>
"""

import argparse
import sys
from pathlib import Path
import xarray as xr
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def plot_delta_temperature(netcdf_path: Path, save_path: Path = None):
    """
    Plot delta temperature data with full series and last 100 years detail.
    
    Args:
        netcdf_path (Path): Path to the netCDF file containing delta temperature data
        save_path (Path, optional): Path to save the plot. If None, displays the plot.
    """
    try:
        # Load the netCDF data
        logger.info(f"Loading data from {netcdf_path}")
        ds = xr.open_dataset(netcdf_path, decode_times=False)
        
        # Extract time and delta_T data
        time_years = ds.time.values  # Years since 1950
        delta_T = ds.delta_T.values
        
        # Convert time to actual years (1950 + time_years)
        actual_years = 1950 + time_years
        
        # Set up the plotting style
        sns.set_theme()
        plt.rcParams.update({'font.size': 10})
        
        # Create figure with two subplots
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))
        
        # Plot 1: Full time series
        ax1.plot(actual_years, delta_T, 'b-', linewidth=0.8, alpha=0.8)
        ax1.set_title('EPICA Delta Temperature - Full Time Series', fontsize=14, fontweight='bold')
        ax1.set_xlabel('Year')
        ax1.set_ylabel('Delta Temperature (K)')
        ax1.grid(True, alpha=0.3)
        
        # Format x-axis for full series
        if len(actual_years) > 0:
            year_range = actual_years.max() - actual_years.min()
            if year_range > 10000:
                # For long time series, show major ticks every 10k years
                major_ticks = np.arange(
                    int(actual_years.min() // 10000) * 10000,
                    int(actual_years.max()) + 10000,
                    10000
                )
                ax1.set_xticks(major_ticks)
                ax1.set_xticklabels([f'{int(y/1000)}k' if y < 0 else f'{int(y)}' for y in major_ticks])
            
        # Add annotation for data transition point (1912)
        if 1912 in actual_years or (actual_years.min() <= 1912 <= actual_years.max()):
            ax1.axvline(x=1912, color='red', linestyle='--', alpha=0.7, linewidth=1)
            ax1.annotate('EPICA data ends\n(zeros start)', 
                        xy=(1912, 0), xytext=(1912 + year_range*0.05, delta_T.max()*0.5),
                        arrowprops=dict(arrowstyle='->', color='red', alpha=0.7),
                        fontsize=9, color='red')
        
        # Plot 2: Last 100 years detail (1900-2000)
        last_100_mask = (actual_years >= 1900) & (actual_years <= 2000)
        if np.any(last_100_mask):
            years_last_100 = actual_years[last_100_mask]
            delta_T_last_100 = delta_T[last_100_mask]
            
            ax2.plot(years_last_100, delta_T_last_100, 'g-', linewidth=1.5, marker='o', markersize=2)
            ax2.set_title('Delta Temperature - Last 100 Years (1900-2000)', fontsize=14, fontweight='bold')
            ax2.set_xlabel('Year')
            ax2.set_ylabel('Delta Temperature (K)')
            ax2.grid(True, alpha=0.3)
            ax2.set_xlim(1900, 2000)
            
            # Add vertical line at 1912 where data transitions to zeros
            ax2.axvline(x=1912, color='red', linestyle='--', alpha=0.7, linewidth=2)
            ax2.annotate('EPICA → Zero', xy=(1912, 0), xytext=(1920, delta_T_last_100.max()*0.5),
                        arrowprops=dict(arrowstyle='->', color='red', alpha=0.7),
                        fontsize=10, color='red', fontweight='bold')
            
            # Set y-axis to show detail around zero
            y_max = max(abs(delta_T_last_100.min()), abs(delta_T_last_100.max()))
            if y_max > 0:
                ax2.set_ylim(-y_max*1.1, y_max*1.1)
        else:
            ax2.text(0.5, 0.5, 'No data available for 1900-2000 period', 
                    transform=ax2.transAxes, ha='center', va='center', fontsize=12)
            ax2.set_title('Delta Temperature - Last 100 Years (No Data)', fontsize=14)
        
        # Add overall information
        fig.suptitle(f'EPICA Delta Temperature Analysis\nSource: {netcdf_path.name}', 
                    fontsize=16, fontweight='bold', y=0.98)
        
        # Add statistics text box
        stats_text = f"""Data Statistics:
Time Range: {actual_years.min():.0f} - {actual_years.max():.0f}
Data Points: {len(delta_T)}
Min ΔT: {delta_T.min():.2f} K
Max ΔT: {delta_T.max():.2f} K
Mean ΔT: {delta_T.mean():.2f} K"""
        
        fig.text(0.02, 0.02, stats_text, fontsize=9, verticalalignment='bottom',
                bbox=dict(boxstyle='round', facecolor='lightgray', alpha=0.8))
        
        plt.tight_layout()
        plt.subplots_adjust(top=0.92, bottom=0.15)
        
        # Save or show the plot
        if save_path:
            logger.info(f"Saving plot to {save_path}")
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"Plot saved successfully to {save_path}")
        else:
            logger.info("Displaying plot")
            plt.show()
            
        # Close the dataset
        ds.close()
        
    except Exception as e:
        logger.error(f"Error plotting delta temperature data: {e}")
        raise


def main():
    """Main function to handle command line arguments and execute plotting."""
    parser = argparse.ArgumentParser(
        description="Plot delta temperature data from EPICA netCDF files",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python plot_delta_temperature.py /path/to/dT_epica.nc
  python plot_delta_temperature.py /path/to/dT_epica.nc --save /path/to/output.png
        """
    )
    
    parser.add_argument(
        'netcdf_file',
        type=str,
        help='Path to the netCDF file containing delta temperature data'
    )
    
    parser.add_argument(
        '--save', '-s',
        type=str,
        default=None,
        help='Path to save the plot (optional). If not provided, plot will be displayed.'
    )
    
    args = parser.parse_args()
    
    # Validate input file
    netcdf_path = Path(args.netcdf_file)
    if not netcdf_path.exists():
        logger.error(f"Input file does not exist: {netcdf_path}")
        sys.exit(1)
    
    if not netcdf_path.suffix.lower() in ['.nc', '.netcdf']:
        logger.warning(f"File extension '{netcdf_path.suffix}' is not typical for netCDF files")
    
    # Set up save path if provided
    save_path = Path(args.save) if args.save else None
    if save_path:
        save_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Execute plotting
    try:
        plot_delta_temperature(netcdf_path, save_path)
        logger.info("Plotting completed successfully!")
    except Exception as e:
        logger.error(f"Failed to create plot: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()