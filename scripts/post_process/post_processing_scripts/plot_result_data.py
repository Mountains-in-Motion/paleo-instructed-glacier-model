"""
Takes a size_data_csv_path as input, temporal resolution, and creates a simple plot of ice volume and extent. 
sjurbarndon@proton.me
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

def plot_volume_extent_time(size_data_csv_path, climate_data_csv_path, adjusted_epica_scv_path, time_resolution=1, 
                           figsize=(12, 8), save_path=None):
    """
    Plot volume and extent over time from CSV data with dual y-axes and polynomial trends.
    
    Parameters:
    -----------
    size_data_csv_path : str
        Path to the CSV file
    time_resolution : int, default=1
        Show every nth time point (1 = all points, 2 = every other point, etc.)
    figsize : tuple, default=(12, 8)
        Figure size (width, height)
    save_path : str, optional
        Path to save the plot (if None, only displays)
    
    Returns:
    --------
    fig, (ax1, ax2) : matplotlib figure and axes objects
    """
    
    # Read the CSV file
    try:
        size_data = pd.read_csv(size_data_csv_path, index_col=0)
        climate_data = pd.read_csv(climate_data_csv_path, index_col=0)
        adjusted_epica_data = pd.read_csv(adjusted_epica_scv_path, index_col=0)
    except Exception as e:
        print(f"Error reading CSV file: {e}")
        return None, None
    
    # Apply time resolution filter
    size_data_filtered = size_data.iloc[::time_resolution].copy()
    climate_data_filtered = climate_data.iloc[::time_resolution].copy()
    adjusted_epica_data_filtered = adjusted_epica_data.iloc[::time_resolution].copy()
    
    # Extract size data
    time = size_data_filtered['time'].values
    volume = size_data_filtered['volume'].values
    extent = size_data_filtered['extent'].values

    # Extract climate data
    delta_temperature = climate_data_filtered['Delta_Temp_C'].values
    glacial_index = climate_data_filtered['Glacial_Index'].values  
    mean_temperature = climate_data_filtered['Domain_Avg_Temp_C'].values  
    mean_precipitation = climate_data_filtered['Domain_Avg_Prec_kg_m_month'].values  

    # Extract adjusted epica data - align with simulation time range
    epica_time = adjusted_epica_data_filtered.index.values
    sim_start_time = time.min()
    sim_end_time = time.max()
    epica_mask = (epica_time >= sim_start_time) & (epica_time <= sim_end_time)
    epica_data_aligned = adjusted_epica_data_filtered[epica_mask]
    
    #original_epica_delta_temp = epica_data_aligned.iloc[:, 0].values
    #adjusted_epica_delta_temp = epica_data_aligned.iloc[:, 1].values
    
    # Ensure all arrays have the same length by taking minimum length
    min_length = min(len(time), len(volume), len(extent), len(delta_temperature), 
                     len(glacial_index), len(mean_temperature), len(mean_precipitation))
    
    time = time[:min_length]
    volume = volume[:min_length]
    extent = extent[:min_length]
    delta_temperature = delta_temperature[:min_length]
    glacial_index = glacial_index[:min_length]
    mean_temperature = mean_temperature[:min_length]
    mean_precipitation = mean_precipitation[:min_length]
    
    # Remove any NaN values - include all climate variables in mask
    mask = ~(np.isnan(time) | np.isnan(volume) | np.isnan(extent) | 
             np.isnan(delta_temperature) | np.isnan(glacial_index) | 
             np.isnan(mean_temperature) | np.isnan(mean_precipitation))
    time = time[mask]
    volume = volume[mask]
    extent = extent[mask]
    delta_temperature = delta_temperature[mask]
    glacial_index = glacial_index[mask]
    mean_temperature = mean_temperature[mask]
    mean_precipitation = mean_precipitation[mask]
    
    if len(time) == 0:
        print("No valid data points found after filtering")
        return None, None
    
    # Create the plot with dual y-axes
    fig, ax1 = plt.subplots(figsize=figsize)
    ax2 = ax1.twinx()
    ax3 = ax1.twinx()
    
    # Plot volume on left y-axis
    color1 = 'tab:blue'
    ax1.set_xlabel('Time (years)', fontsize=12)
    ax1.set_ylabel('Volume (km³)', color=color1, fontsize=12)
    line1 = ax1.plot(time, volume, color=color1, linewidth=1.5, marker='o', 
                     markersize=3, label='Volume data')
    ax1.tick_params(axis='y', labelcolor=color1)
    ax1.grid(True, alpha=0.3)
    
    # Plot extent on right y-axis
    color2 = 'tab:red'
    ax2.set_ylabel('Extent (km²)', color=color2, fontsize=12)
    line2 = ax2.plot(time, extent, color=color2, linewidth=1.5, marker='o', 
                     markersize=3, label='Extent data')
    ax2.tick_params(axis='y', labelcolor=color2)

    color3 = 'tab:green'
    ax3.set_ylabel('Mean Temperature (°C)', color=color3, fontsize=12)
    line3 = ax3.plot(time, mean_temperature, color=color3, linewidth=1.5, marker='o',
                     markersize=3, label='Mean temperature')
    ax3.tick_params(axis='y', labelcolor=color3)
    
    # Formatting
    plt.title(f'Volume and Extent Over Time\n(Time resolution: every {time_resolution} point(s))', 
              fontsize=14, pad=20)
    
    # Format x-axis for better readability
    ax1.ticklabel_format(style='plain', axis='x')
    
    # Add legends
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    lines3, labels3 = ax3.get_legend_handles_labels()
    ax1.legend(lines1 + lines2 + lines3, labels1 + labels2 + labels3, loc='upper left', framealpha=0.9)
    
    # Adjust layout
    plt.tight_layout()
    
    # Save if requested
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Plot saved to: {save_path}")
    
    # Display statistics
    print(f"Data points plotted: {len(time)}")
    print(f"Time range: {time.min():.0f} - {time.max():.0f} years")
    print(f"Volume range: {volume.min():.2f} - {volume.max():.2f} km³")
    print(f"Extent range: {extent.min():.2f} - {extent.max():.2f} km²")
    
    return fig, (ax1, ax2, ax3)

# Example usage:
if __name__ == "__main__":
    # Example usage with different time resolutions
    
    # Plot all data points
    # fig, axes = plot_volume_extent_time('your_data.csv', time_resolution=1)
    
    # Plot every 10th data point for overview of 140k years
    # fig, axes = plot_volume_extent_time('your_data.csv', time_resolution=10)
    
    # Plot every 50th data point with quadratic trend
    # fig, axes = plot_volume_extent_time('your_data.csv', time_resolution=50, polynomial_degree=2)
    
    # Save the plot
    # fig, axes = plot_volume_extent_time('your_data.csv', time_resolution=1, save_path='volume_extent_plot.png')
    
    plt.show()
