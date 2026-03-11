# Ice Extent Animation Script

## Overview
This directory contains a Python script for creating broadcast-quality animations of ice extent evolution over time. The script features a dual-panel layout with map animation and extent time series plot.

## Completed Work

### ✅ Core Features
- **Dual-panel layout**: Map animation (top 70%) + extent time series plot (bottom 30%)
- **Broadcast specifications**: 25 FPS, multiple resolutions (720x576, 1024x576, 768x576)
- **Reverse timeline**: Animation plays from oldest → newest, ending at year 2000
- **Constant frame size**: Uses max extent year (-27200 default) for consistent zoom
- **Background maps**: Topographic or street map backgrounds via contextily
- **Multiple output formats**: MP4, MPG, FLV support

### ✅ Extent Time Series Integration
- Loads top N simulations from validation CSV
- Finds `glacier_extent_and_volume.csv` files for each simulation
- Calculates min/max range and median extent for each timestep
- Plots static range (light grey fill) and median line (black)
- Animated red vertical line tracks current time position

### ✅ Configuration System
- All data paths centralized in configuration block
- Made `-i` argument optional (uses config by default)
- Easy to switch between different locations

## Key Files

### Main Script
- `animate_ice_extent.py` - Main animation script with dual-panel layout

### Dependencies
- `requirements.txt` - Updated with all required packages including pandas

## Configuration

Edit the configuration block at the top of `animate_ice_extent.py`:

```python
ANIMATION_CONFIG = {
    # Data paths (EDIT THESE PATHS AS NEEDED)
    'shapefile_input_folder': '~/external/median_extent_ensembles/pyrenees_500m_full_calibration_ensemble_threshold_0.50',
    'simulation_ensemble_path': '~/external/saga_results/pyrenees_500m_full_calibration_ensemble/',
    'validation_data_path': '../../validation/pyrenees_500m_expanded_2_calibration_rankings/pyrenees_500m_expanded_2_calibration_parameters_ranked.csv',
    
    # Extent plot settings
    'extent_plot': {
        'top_N': 8,  # Number of top-ranked simulations to include
        'show_median': True,
        'show_range': True,
        'colors': {
            'range': 'lightgrey',
            'median': '#000000',
            'time_tracker': 'red'
        }
    },
    
    # Panel layout
    'layout': {
        'map_height_ratio': 0.7,  # 70% of figure height for map
        'extent_height_ratio': 0.3,  # 30% of figure height for extent plot
        'margin': 0.02  # Margin between panels
    }
}
```

## Usage

### Installation
```bash
pip install -r requirements.txt
```

Note: You also need `ffmpeg` installed on your system:
- Linux: `sudo apt install ffmpeg`
- Mac: `brew install ffmpeg`

### Basic Usage
```bash
# Simple usage - uses all paths from config
python animate_ice_extent.py -o output_animation.mp4

# Override input folder if needed
python animate_ice_extent.py -i /path/to/different/shapefiles -o output.mp4
```

### Advanced Options
```bash
# 4:3 aspect ratio with square pixels
python animate_ice_extent.py -o animation.mp4 --resolution 768x576 --aspect-ratio 4:3

# MPEG format for broadcast
python animate_ice_extent.py -o animation.mpg --resolution 720x576

# Different max extent year
python animate_ice_extent.py -o animation.mp4 --max-extent-year -120000
```

## Technical Specifications

### Broadcast Standards
- **Video formats**: MPG1, MPG2, MPG4, H264, FLV
- **Frame rate**: 25 FPS (broadcast standard)
- **Resolutions**: 
  - `720x576` (16:9 anamorphic or 4:3 anamorphic)
  - `1024x576` (16:9 square pixel) - default
  - `768x576` (4:3 square pixel)
- **Maximum size**: Adaptive bitrate to stay under 2GB

### Data Requirements
The script expects:
1. **Shapefile folder**: Contains `ICE*.shp` files with ice extent polygons
2. **Simulation ensemble**: Contains `glacier_extent_and_volume.csv` files for each simulation
3. **Validation CSV**: Contains ranked simulation numbers

## Features

### Map Animation Panel
- Shows ice extent shapefiles with background topographic maps
- Constant frame size based on maximum ice extent
- Year display and timestep information
- Ice extent shown in light blue with blue borders

### Extent Time Series Panel
- Static plot showing ensemble statistics (min/max range and median)
- Animated red vertical line tracking current time
- X-axis: Time, Y-axis: Ice extent in km²
- Synchronized with map animation

### Error Handling
- Graceful fallback to single-panel if extent data unavailable
- Warning messages for missing simulation files
- Multiple basemap fallbacks if map tiles fail to load

## Next Steps
The script is ready for testing. Try running it with your data to see the dual-panel animation in action!