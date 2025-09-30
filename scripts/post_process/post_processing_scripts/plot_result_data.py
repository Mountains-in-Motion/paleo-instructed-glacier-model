"""
Takes a size_data_csv_path as input, temporal resolution, and creates a simple plot of ice volume and extent. 
sjurbarndon@proton.me
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

def plot_volume_extent_time(size_data_csv_path, climate_data_csv_path, adjusted_epica_scv_path, time_resolution=1, 
                           figsize=(15, 12), save_path=None):
    """
    Plot comprehensive data including volume, extent, and all climate variables in a multi-panel layout.
    
    Parameters:
    -----------
    size_data_csv_path : str
        Path to the size data CSV file
    climate_data_csv_path : str
        Path to the climate data CSV file
    adjusted_epica_scv_path : str
        Path to the adjusted epica data CSV file
    time_resolution : int, default=1
        Show every nth time point (1 = all points, 2 = every other point, etc.)
    figsize : tuple, default=(15, 12)
        Figure size (width, height)
    save_path : str, optional
        Path to save the plot (if None, only displays)
    
    Returns:
    --------
    fig, axes : matplotlib figure and axes objects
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
    original_delta_temperature = climate_data_filtered['original_dt'].values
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
    min_length = min(len(time), len(volume), len(extent), len(original_delta_temperature),
                     len(delta_temperature), len(glacial_index), len(mean_temperature), len(mean_precipitation))
    
    time = time[:min_length]
    volume = volume[:min_length]
    extent = extent[:min_length]
    original_delta_temperature = original_delta_temperature[:min_length]
    delta_temperature = delta_temperature[:min_length]
    glacial_index = glacial_index[:min_length]
    mean_temperature = mean_temperature[:min_length]
    mean_precipitation = mean_precipitation[:min_length]
    
    # Remove any NaN values - include all climate variables in mask
    mask = ~(np.isnan(time) | np.isnan(volume) | np.isnan(extent) | 
             np.isnan(original_delta_temperature) | np.isnan(delta_temperature) | np.isnan(glacial_index) | 
             np.isnan(mean_temperature) | np.isnan(mean_precipitation))
    time = time[mask]
    volume = volume[mask]
    extent = extent[mask]
    original_delta_temperature = original_delta_temperature[mask]
    delta_temperature = delta_temperature[mask]
    glacial_index = glacial_index[mask]
    mean_temperature = mean_temperature[mask]
    mean_precipitation = mean_precipitation[mask]
    
    if len(time) == 0:
        print("No valid data points found after filtering")
        return None, None
    
    # Create comprehensive multi-panel plot
    fig, axes = plt.subplots(3, 2, figsize=figsize, sharex=True)
    fig.suptitle(f'Glacier and climate data', 
                 fontsize=16, y=0.98)
    
    # Define colors for each variable
    colors = ['tab:blue', 'tab:red', 'tab:green', 'tab:orange', 'tab:purple', 'tab:brown']
    
    # Plot 1: Volume
    axes[0, 0].plot(time, volume, color=colors[0], linewidth=2, marker='o', markersize=4)
    axes[0, 0].set_ylabel('Volume (km³)', fontsize=12)
    axes[0, 0].set_title('Ice Volume', fontsize=12, fontweight='bold')
    axes[0, 0].grid(True, alpha=0.3)
    
    # Plot 2: Extent
    axes[0, 1].plot(time, extent, color=colors[1], linewidth=2, marker='o', markersize=4)
    axes[0, 1].set_ylabel('Extent (km²)', fontsize=12)
    axes[0, 1].set_title('Ice Extent', fontsize=12, fontweight='bold')
    axes[0, 1].grid(True, alpha=0.3)
    
    # Plot 3: Mean Temperature
    axes[1, 0].plot(time, mean_temperature, color=colors[2], linewidth=2, marker='o', markersize=4)
    axes[1, 0].set_ylabel('Temperature (°C)', fontsize=12)
    axes[1, 0].set_title('Mean Temperature', fontsize=12, fontweight='bold')
    axes[1, 0].grid(True, alpha=0.3)
    
    # Plot 4: Mean Precipitation
    axes[1, 1].plot(time, mean_precipitation, color=colors[3], linewidth=2, marker='o', markersize=4)
    axes[1, 1].set_ylabel('Precipitation (kg/m²/month)', fontsize=12)
    axes[1, 1].set_title('Mean Precipitation', fontsize=12, fontweight='bold')
    axes[1, 1].grid(True, alpha=0.3)
    
    # Plot 5: Glacial Index
    axes[2, 0].plot(time, glacial_index, color=colors[4], linewidth=2, marker='o', markersize=4)
    axes[2, 0].set_ylabel('Glacial Index', fontsize=12)
    axes[2, 0].set_title('Glacial Index', fontsize=12, fontweight='bold')
    axes[2, 0].set_xlabel('Time (years)', fontsize=12)
    axes[2, 0].grid(True, alpha=0.3)
    
    # Plot 6: Delta Temperature (both raw and adjusted)
    axes[2, 1].plot(time, original_delta_temperature, color=colors[5], linewidth=2, marker='o', markersize=4, 
                    label='Raw ΔT', alpha=0.7)
    axes[2, 1].plot(time, delta_temperature, color='tab:cyan', linewidth=2, marker='s', markersize=4, 
                    label='Adjusted ΔT', alpha=0.8)
    axes[2, 1].set_ylabel('ΔTemperature (°C)', fontsize=12)
    axes[2, 1].set_title('Delta Temperature Comparison', fontsize=12, fontweight='bold')
    axes[2, 1].set_xlabel('Time (years)', fontsize=12)
    axes[2, 1].grid(True, alpha=0.3)
    axes[2, 1].legend(fontsize=10, framealpha=0.9)
    
    # Format x-axis for all subplots
    for ax in axes.flat:
        ax.ticklabel_format(style='plain', axis='x')
        ax.tick_params(axis='both', labelsize=10)
    
    # Adjust layout with more spacing
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    
    # Save if requested
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Plot saved to: {save_path}")
    
    # Display statistics
    print(f"Data points plotted: {len(time)}")
    print(f"Time range: {time.min():.0f} - {time.max():.0f} years")
    print(f"Volume range: {volume.min():.2f} - {volume.max():.2f} km³")
    print(f"Extent range: {extent.min():.2f} - {extent.max():.2f} km²")
    print(f"Temperature range: {mean_temperature.min():.2f} - {mean_temperature.max():.2f} °C")
    print(f"Precipitation range: {mean_precipitation.min():.2f} - {mean_precipitation.max():.2f} kg/m²/month")
    print(f"Glacial index range: {glacial_index.min():.2f} - {glacial_index.max():.2f}")
    print(f"Raw delta temperature range: {original_delta_temperature.min():.2f} - {original_delta_temperature.max():.2f} °C")
    print(f"Adjusted delta temperature range: {delta_temperature.min():.2f} - {delta_temperature.max():.2f} °C")
    
    return fig, axes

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
