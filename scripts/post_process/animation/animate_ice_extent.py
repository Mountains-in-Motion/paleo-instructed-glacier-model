#!/usr/bin/env python3
"""
Ice Extent Time Series Animator

Animates ice extent shapefiles over time for glacier evolution visualization.
Features dual-panel layout with map animation and extent time series plot.
Each timestep shows the median ice extent with a background map and year display.

Usage:
    python animate_ice_extent.py -i /path/to/median_extent_ensembles/location_folder -o output_animation.mp4

Examples:
  # Default settings (25 FPS, 1024x576, 16:9, auto-detect max extent)
  python animate_ice_extent.py -i /path/to/location/folder -o animation.mp4

  # Faster processing with known max extent year
  python animate_ice_extent.py -i /path/to/folder -o animation.mp4 --max-extent-year -120000

  # 4:3 aspect ratio with square pixels
  python animate_ice_extent.py -i /path/to/folder -o animation.mp4 --resolution 768x576 --aspect-ratio 4:3

  # MPEG format for broadcast
  python animate_ice_extent.py -i /path/to/folder -o animation.mpg --resolution 720x576

  # Animation plays from oldest (largest ice extent) to newest (year 2000)

Dependencies:
- geopandas
- matplotlib
- numpy
- shapely
- contextily (for background maps)
- ffmpeg-python (for video creation)
- pandas (for extent data processing)
"""

import os
import sys
import glob
import argparse
import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch
import geopandas as gpd
import contextily as ctx
from pathlib import Path
from shapely.geometry import box, Point

# Add parent directory to path for utils import
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from utils import convert_year_to_timestep, set_name_with_timestep_format

# ================================
# CONFIGURATION
# ================================
ANIMATION_CONFIG = {
    # 'shapefile_input_folder': '~/internal/median_extent_ensembles_top8/pyrenees_500m_full_calibration_ensemble_threshold_0.50',
    # 'simulation_ensemble_path': '~/external/saga_results/pyrenees_500m_full_calibration_ensemble/',
    # 'validation_data_path': '../../validation/pyrenees_500m_expanded_2_calibration_rankings/pyrenees_500m_expanded_2_calibration_parameters_ranked.csv',
    #
    # # Panel layout 
    # 'layout': {
    #     'map_height_ratio': 0.65,  # 65% of figure height for map
    #     'extent_height_ratio': 0.25,  # 25% of figure height for extent plot
    #     'margin': 0.075,  # 5% margin between panels
    #     'bottom_margin': 0.05,  # Bottom margin for x-axis labels
    #     'top_margin': 0.05,  # Top margin for title
    #     'extent_width_ratio': 0.85,  # Width of extent plot relative to map width (0.6 = 60%)
    #     'center_extent_plot': True,  # Whether to center the extent plot horizontally
    #     'horizontal_shift': 0.03
    # },
    #
    # # Inset map settings
    # 'inset_map': {
    #     'enabled': True,  # Whether to show inset map
    #     'position': {
    #         'left': 0.010,    # Left position (0-1, figure coordinates)
    #         'bottom': 0.40,   # Bottom position (0-1, figure coordinates) 
    #         'width': 0.25,   # Width (0-1, figure coordinates)
    #         'height': 0.20   # Height (0-1, figure coordinates)
    #     },
    #     'style': {
    #         'show_title': False,  # Whether to show region title
    #         'border_width': 1,    # Border thickness around inset
    #         'study_area_color': 'red',  # Color of study area highlight
    #         'study_area_alpha': 0.3     # Transparency of study area highlight
    #     },
    #     'zoom_level': 5.0  # Overview map zoom level (larger values = more zoomed out)
    # },
    #
    # # Year label settings
    # 'year_label': {
    #     'position': {
    #         'x': 0.98,           # Horizontal position (0-1, axes coordinates)
    #         'y': 0.05,           # Vertical position (0-1, axes coordinates)
    #         'ha': 'right',        # Horizontal alignment ('left', 'center', 'right')
    #         'va': 'bottom'          # Vertical alignment ('top', 'center', 'bottom')
    #     },

    'shapefile_input_folder': '~/internal/median_extent_ensembles_top8/caucasus_500m_full_calibration_ensemble_threshold_0.50/',
    'simulation_ensemble_path': '~/external/saga_results/caucasus_500_full_calibration/caucasus_500m_full_calibration_ensemble/caucasus_500m_full_calibration_ensemble/',
    'validation_data_path': '../../validation/caucasus_500m_full_test_expanded_2_calibration_rankings/caucasus_500m_full_test_expanded_2_calibration_parameters_ranked.csv',

    # Panel layout 
    'layout': {
        'map_height_ratio': 0.65,  # 65% of figure height for map
        'extent_height_ratio': 0.25,  # 25% of figure height for extent plot
        'margin': 0.075,  # 5% margin between panels
        'bottom_margin': 0.05,  # Bottom margin for x-axis labels
        'top_margin': 0.05,  # Top margin for title
        'extent_width_ratio': 0.75,  # Width of extent plot relative to map width (0.6 = 60%)
        'center_extent_plot': True,  # Whether to center the extent plot horizontally
        'horizontal_shift': 0.03
    },

    # Inset map settings
    'inset_map': {
        'enabled': True,  # Whether to show inset map
        'position': {
            'left': 0.05,   # Left position (0-1, figure coordinates) - moved closer to edge
            'bottom': 0.35,   # Bottom position (0-1, figure coordinates) 
            'width': 0.32,   # Width (0-1, figure coordinates) - wider for elongated region
            'height': 0.12   # Height (0-1, figure coordinates) - much shorter for elongated shape
        },
        'style': {
            'show_title': False,  # Whether to show region title
            'border_width': 1,    # Border thickness around inset
            'study_area_color': 'red',  # Color of study area highlight
            'study_area_alpha': 0.3     # Transparency of study area highlight
        },
        'zoom_level': 0.5  # Overview map zoom level (smaller value = less zoomed out to show background)
    },

    # Year label settings
    'year_label': {
        'position': {
            'x': 0.85,           # Horizontal position (0-1, axes coordinates)
            'y': 0.92,           # Vertical position (0-1, axes coordinates)
            'ha': 'right',        # Horizontal alignment ('left', 'center', 'right')
            'va': 'bottom'          # Vertical alignment ('top', 'center', 'bottom')
        },

    # 'shapefile_input_folder': '~/internal/median_extent_ensembles_top8/alps_500m_full_calibration_ensemble_threshold_0.50/',
    # 'simulation_ensemble_path': '~/external/saga_results/alps_500m_full_calibration_ensemble/',
    # 'validation_data_path': '../../validation/alps_500m_full_added_sims_calibration_rankings/alps_500m_full_added_sims_calibration_parameters_ranked.csv',
    #
    # # Panel layout 
    # 'layout': {
    #     'map_height_ratio': 0.65,  # 65% of figure height for map
    #     'extent_height_ratio': 0.25,  # 25% of figure height for extent plot
    #     'margin': 0.075,  # 5% margin between panels
    #     'bottom_margin': 0.05,  # Bottom margin for x-axis labels
    #     'top_margin': 0.05,  # Top margin for title
    #     'extent_width_ratio': 0.65,  # Width of extent plot relative to map width (0.6 = 60%)
    #     'center_extent_plot': True,  # Whether to center the extent plot horizontally
    #     'horizontal_shift': 0.03
    # },
    #
    # # Inset map settings
    # 'inset_map': {
    #     'enabled': True,  # Whether to show inset map
    #     'position': {
    #         'left': 0.60,    # Left position (0-1, figure coordinates)
    #         'bottom': 0.38,   # Bottom position (0-1, figure coordinates) 
    #         'width': 0.25,   # Width (0-1, figure coordinates)
    #         'height': 0.20   # Height (0-1, figure coordinates)
    #     },
    #     'style': {
    #         'show_title': False,  # Whether to show region title
    #         'border_width': 1,    # Border thickness around inset
    #         'study_area_color': 'red',  # Color of study area highlight
    #         'study_area_alpha': 0.3     # Transparency of study area highlight
    #     },
    #     'zoom_level': 5.0  # Overview map zoom level (larger values = more zoomed out)
    # },
    #
    # # Year label settings
    # 'year_label': {
    #     'position': {
    #         'x': 0.02,           # Horizontal position (0-1, axes coordinates)
    #         'y': 0.96,           # Vertical position (0-1, axes coordinates)
    #         'ha': 'left',        # Horizontal alignment ('left', 'center', 'right')
    #         'va': 'top'          # Vertical alignment ('top', 'center', 'bottom')
    #     },


    # 'shapefile_input_folder': '~/internal/median_extent_ensembles_top8/sierra_nevada_500m_full_calibration_ensemble_threshold_0.50/',
    # 'simulation_ensemble_path': '~/external/saga_results/sierra_nevada_500m_full_calibration_ensemble/',
    # 'validation_data_path': '../../validation/sierra_nevada_500m_calibration_rankings/sierra_nevada_500m_calibration_parameters_ranked.csv',
    #
    # # Panel layout 
    # 'layout': {
    #     'map_height_ratio': 0.65,  # 65% of figure height for map
    #     'extent_height_ratio': 0.25,  # 25% of figure height for extent plot
    #     'margin': 0.075,  # 5% margin between panels
    #     'bottom_margin': 0.05,  # Bottom margin for x-axis labels
    #     'top_margin': 0.05,  # Top margin for title
    #     'extent_width_ratio': 0.55,  # Width of extent plot relative to map width (0.6 = 60%)
    #     'center_extent_plot': True,  # Whether to center the extent plot horizontally
    #     'horizontal_shift': 0.05
    # },
    #
    # # Inset map settings
    # 'inset_map': {
    #     'enabled': True,  # Whether to show inset map
    #     'position': {
    #         'left': 0.58,    # Left position (0-1, figure coordinates)
    #         'bottom': 0.325,   # Bottom position (0-1, figure coordinates) 
    #         'width': 0.25,   # Width (0-1, figure coordinates)
    #         'height': 0.25   # Height (0-1, figure coordinates)
    #     },
    #     'style': {
    #         'show_title': False,  # Whether to show region title
    #         'border_width': 1,    # Border thickness around inset
    #         'study_area_color': 'red',  # Color of study area highlight
    #         'study_area_alpha': 0.3     # Transparency of study area highlight
    #     },
    #     'zoom_level': 5.0  # Overview map zoom level (larger values = more zoomed out)
    # },
    #
    # # Year label settings
    # 'year_label': {
    #     'position': {
    #         'x': 1.2,           # Horizontal position (0-1, axes coordinates)
    #         'y': 0.5,           # Vertical position (0-1, axes coordinates)
    #         'ha': 'left',        # Horizontal alignment ('left', 'center', 'right')
    #         'va': 'top'          # Vertical alignment ('top', 'center', 'bottom')
    #     },

    # 'shapefile_input_folder': '~/internal/median_extent_ensembles_top8/ruwenzori_500m_full_calibration_ensemble_threshold_0.50/',
    # 'simulation_ensemble_path': '~/external/saga_results/ruwenzori_500m_full_calibration_ensemble/',
    # 'validation_data_path': '../../validation/albertine_rift_ruwenzori_500m_full_calibration_rankings/albertine_rift_ruwenzori_500m_full_calibration_parameters_ranked.csv',
    #
    # # Panel layout 
    # 'layout': {
    #     'map_height_ratio': 0.65,  # 65% of figure height for map
    #     'extent_height_ratio': 0.25,  # 25% of figure height for extent plot
    #     'margin': 0.075,  # 5% margin between panels
    #     'bottom_margin': 0.05,  # Bottom margin for x-axis labels
    #     'top_margin': 0.05,  # Top margin for title
    #     'extent_width_ratio': 0.55,  # Width of extent plot relative to map width (0.6 = 60%)
    #     'center_extent_plot': True,  # Whether to center the extent plot horizontally
    #     'horizontal_shift': 0.05
    # },
    #
    # # Inset map settings
    # 'inset_map': {
    #     'enabled': True,  # Whether to show inset map
    #     'position': {
    #         'left': 0.6,    # Left position (0-1, figure coordinates)
    #         'bottom': 0.325,   # Bottom position (0-1, figure coordinates) 
    #         'width': 0.25,   # Width (0-1, figure coordinates)
    #         'height': 0.25   # Height (0-1, figure coordinates)
    #     },
    #     'style': {
    #         'show_title': False,  # Whether to show region title
    #         'border_width': 1,    # Border thickness around inset
    #         'study_area_color': 'red',  # Color of study area highlight
    #         'study_area_alpha': 0.3     # Transparency of study area highlight
    #     },
    #     'zoom_level': 100.0  # Overview map zoom level (larger values = more zoomed out)
    # },
    #
    # # Year label settings
    # 'year_label': {
    #     'position': {
    #         'x': 1.1,           # Horizontal position (0-1, axes coordinates)
    #         'y': 0.5,           # Vertical position (0-1, axes coordinates)
    #         'ha': 'left',        # Horizontal alignment ('left', 'center', 'right')
    #         'va': 'top'          # Vertical alignment ('top', 'center', 'bottom')
    #     },

    # 'shapefile_input_folder': '~/internal/median_extent_ensembles_top8/mount_elgon_500m_full_calibration_ensemble_threshold_0.50/',
    # 'simulation_ensemble_path': '~/external/saga_results/mount_elgon_500m_full_calibration_ensemble/',
    # 'validation_data_path': '../../validation/mount_elgon_500m_full_calibration_rankings/mount_elgon_500m_full_calibration_parameters_ranked.csv',
    #
    # # Panel layout 
    # 'layout': {
    #     'map_height_ratio': 0.65,  # 65% of figure height for map
    #     'extent_height_ratio': 0.25,  # 25% of figure height for extent plot
    #     'margin': 0.075,  # 5% margin between panels
    #     'bottom_margin': 0.05,  # Bottom margin for x-axis labels
    #     'top_margin': 0.05,  # Top margin for title
    #     'extent_width_ratio': 0.65,  # Width of extent plot relative to map width (0.6 = 60%)
    #     'center_extent_plot': True,  # Whether to center the extent plot horizontally
    #     'horizontal_shift': 0.05
    # },
    #
    # # Inset map settings
    # 'inset_map': {
    #     'enabled': True,  # Whether to show inset map
    #     'position': {
    #         'left': 0.638,    # Left position (0-1, figure coordinates)
    #         'bottom': 0.325,   # Bottom position (0-1, figure coordinates) 
    #         'width': 0.25,   # Width (0-1, figure coordinates)
    #         'height': 0.25   # Height (0-1, figure coordinates)
    #     },
    #     'style': {
    #         'show_title': False,  # Whether to show region title
    #         'border_width': 1,    # Border thickness around inset
    #         'study_area_color': 'red',  # Color of study area highlight
    #         'study_area_alpha': 0.3     # Transparency of study area highlight
    #     },
    #     'zoom_level': 5.0  # Overview map zoom level (larger values = more zoomed out)
    # },
    #
    # # Year label settings
    # 'year_label': {
    #     'position': {
    #         'x': 1.05,           # Horizontal position (0-1, axes coordinates)
    #         'y': 0.46,           # Vertical position (0-1, axes coordinates)
    #         'ha': 'left',        # Horizontal alignment ('left', 'center', 'right')
    #         'va': 'top'          # Vertical alignment ('top', 'center', 'bottom')
    #     },

    # 'shapefile_input_folder': '~/internal/median_extent_ensembles_top8/santa_marta_500m_full_calibration_ensemble_threshold_0.50/',
    # 'simulation_ensemble_path': '~/external/saga_results/santa_marta_500m_full_calibration_ensemble/',
    # 'validation_data_path': '../../validation/northern_andes_santa_marta_calibration_rankings/northern_andes_santa_marta_calibration_parameters_ranked.csv',
    #
    # # Panel layout 
    # 'layout': {
    #     'map_height_ratio': 0.65,  # 65% of figure height for map
    #     'extent_height_ratio': 0.25,  # 25% of figure height for extent plot
    #     'margin': 0.075,  # 5% margin between panels
    #     'bottom_margin': 0.05,  # Bottom margin for x-axis labels
    #     'top_margin': 0.05,  # Top margin for title
    #     'extent_width_ratio': 0.65,  # Width of extent plot relative to map width (0.6 = 60%)
    #     'center_extent_plot': True,  # Whether to center the extent plot horizontally
    #     'horizontal_shift': 0.05
    # },
    #
    # # Inset map settings
    # 'inset_map': {
    #     'enabled': True,  # Whether to show inset map
    #     'position': {
    #         'left': 0.638,    # Left position (0-1, figure coordinates)
    #         'bottom': 0.325,   # Bottom position (0-1, figure coordinates) 
    #         'width': 0.25,   # Width (0-1, figure coordinates)
    #         'height': 0.25   # Height (0-1, figure coordinates)
    #     },
    #     'style': {
    #         'show_title': False,  # Whether to show region title
    #         'border_width': 1,    # Border thickness around inset
    #         'study_area_color': 'red',  # Color of study area highlight
    #         'study_area_alpha': 0.3     # Transparency of study area highlight
    #     },
    #     'zoom_level': 50.0  # Overview map zoom level (larger values = more zoomed out)
    # },
    #
    # # Year label settings
    # 'year_label': {
    #     'position': {
    #         'x': 0.835,           # Horizontal position (0-1, axes coordinates)
    #         'y': 0.45,           # Vertical position (0-1, axes coordinates)
    #         'ha': 'left',        # Horizontal alignment ('left', 'center', 'right')
    #         'va': 'top'          # Vertical alignment ('top', 'center', 'bottom')
    #     },

    # 'shapefile_input_folder': '~/internal/median_extent_ensembles_top8/full_bale_mountains_500_full_calibration_ensemble_threshold_0.50/',
    # 'simulation_ensemble_path': '~/external/saga_results/full_bale_mountains_500_full_calibration_ensemble/',
    # 'validation_data_path': '../../validation/bale_mountains_500m_full_calibration_rankings/bale_mountains_500m_full_calibration_parameters_ranked.csv',
    #
    # # Panel layout 
    # 'layout': {
    #     'map_height_ratio': 0.65,  # 65% of figure height for map
    #     'extent_height_ratio': 0.25,  # 25% of figure height for extent plot
    #     'margin': 0.075,  # 5% margin between panels
    #     'bottom_margin': 0.05,  # Bottom margin for x-axis labels
    #     'top_margin': 0.05,  # Top margin for title
    #     'extent_width_ratio': 0.65,  # Width of extent plot relative to map width (0.6 = 60%)
    #     'center_extent_plot': True,  # Whether to center the extent plot horizontally
    #     'horizontal_shift': 0.05
    # },
    #
    # # Inset map settings
    # 'inset_map': {
    #     'enabled': True,  # Whether to show inset map
    #     'position': {
    #         'left': 0.638,    # Left position (0-1, figure coordinates)
    #         'bottom': 0.325,   # Bottom position (0-1, figure coordinates) 
    #         'width': 0.25,   # Width (0-1, figure coordinates)
    #         'height': 0.25   # Height (0-1, figure coordinates)
    #     },
    #     'style': {
    #         'show_title': False,  # Whether to show region title
    #         'border_width': 1,    # Border thickness around inset
    #         'study_area_color': 'red',  # Color of study area highlight
    #         'study_area_alpha': 0.3     # Transparency of study area highlight
    #     },
    #     'zoom_level': 5.0  # Overview map zoom level (larger values = more zoomed out)
    # },
    #
    # # Year label settings
    # 'year_label': {
    #     'position': {
    #         'x': 0.95,           # Horizontal position (0-1, axes coordinates)
    #         'y': 0.45,           # Vertical position (0-1, axes coordinates)
    #         'ha': 'left',        # Horizontal alignment ('left', 'center', 'right')
    #         'va': 'top'          # Vertical alignment ('top', 'center', 'bottom')
    #     },

    # 'shapefile_input_folder': '~/internal/median_extent_ensembles_top8/semien_mountains_500m_full_calibration_ensemble_threshold_0.50/',
    # 'simulation_ensemble_path': '~/external/saga_results/semien_mountains_500m_full_calibration_ensemble/',
    # 'validation_data_path': '../../validation/semien_mountains_500m_full_test_2_calibration_rankings/semien_mountains_500m_full_test_2_calibration_parameters_ranked.csv',
    #
    # # Panel layout 
    # 'layout': {
    #     'map_height_ratio': 0.65,  # 65% of figure height for map
    #     'extent_height_ratio': 0.25,  # 25% of figure height for extent plot
    #     'margin': 0.075,  # 5% margin between panels
    #     'bottom_margin': 0.05,  # Bottom margin for x-axis labels
    #     'top_margin': 0.05,  # Top margin for title
    #     'extent_width_ratio': 0.65,  # Width of extent plot relative to map width (0.6 = 60%)
    #     'center_extent_plot': True,  # Whether to center the extent plot horizontally
    #     'horizontal_shift': 0.05
    # },
    #
    # # Inset map settings
    # 'inset_map': {
    #     'enabled': True,  # Whether to show inset map
    #     'position': {
    #         'left': 0.638,    # Left position (0-1, figure coordinates)
    #         'bottom': 0.325,   # Bottom position (0-1, figure coordinates) 
    #         'width': 0.25,   # Width (0-1, figure coordinates)
    #         'height': 0.25   # Height (0-1, figure coordinates)
    #     },
    #     'style': {
    #         'show_title': False,  # Whether to show region title
    #         'border_width': 1,    # Border thickness around inset
    #         'study_area_color': 'red',  # Color of study area highlight
    #         'study_area_alpha': 0.3     # Transparency of study area highlight
    #     },
    #     'zoom_level': 100.0  # Overview map zoom level (larger values = more zoomed out)
    # },
    #
    # # Year label settings
    # 'year_label': {
    #     'position': {
    #         'x': 0.85,           # Horizontal position (0-1, axes coordinates)
    #         'y': 0.45,           # Vertical position (0-1, axes coordinates)
    #         'ha': 'left',        # Horizontal alignment ('left', 'center', 'right')
    #         'va': 'top'          # Vertical alignment ('top', 'center', 'bottom')
    #     },

    # 'shapefile_input_folder': '~/internal/median_extent_ensembles_top8/ecuadorian_cordilleras_500m_full_calibration_ensemble_threshold_0.50/',
    # 'simulation_ensemble_path': '~/external/saga_results/ecuadorian_cordilleras_500m_full_calibration_ensemble/',
    # 'validation_data_path': '../../validation/northern_andes_ecuadorian_cordilleras_new_validation_method_calibration_rankings/northern_andes_ecuadorian_cordilleras_new_validation_method_calibration_parameters_ranked.csv',
    #
    # # Panel layout 
    # 'layout': {
    #     'map_height_ratio': 0.65,  # 65% of figure height for map
    #     'extent_height_ratio': 0.25,  # 25% of figure height for extent plot
    #     'margin': 0.075,  # 5% margin between panels
    #     'bottom_margin': 0.05,  # Bottom margin for x-axis labels
    #     'top_margin': 0.05,  # Top margin for title
    #     'extent_width_ratio': 0.55,  # Width of extent plot relative to map width (0.6 = 60%)
    #     'center_extent_plot': True,  # Whether to center the extent plot horizontally
    #     'horizontal_shift': 0.00
    # },
    #
    # # Inset map settings
    # 'inset_map': {
    #     'enabled': True,  # Whether to show inset map
    #     'position': {
    #         'left': 0.55,    # Left position (0-1, figure coordinates)
    #         'bottom': 0.325,   # Bottom position (0-1, figure coordinates) 
    #         'width': 0.25,   # Width (0-1, figure coordinates)
    #         'height': 0.25   # Height (0-1, figure coordinates)
    #     },
    #     'style': {
    #         'show_title': False,  # Whether to show region title
    #         'border_width': 1,    # Border thickness around inset
    #         'study_area_color': 'red',  # Color of study area highlight
    #         'study_area_alpha': 0.3     # Transparency of study area highlight
    #     },
    #     'zoom_level': 5.0  # Overview map zoom level (larger values = more zoomed out)
    # },
    #
    # # Year label settings
    # 'year_label': {
    #     'position': {
    #         'x': 1.165,           # Horizontal position (0-1, axes coordinates)
    #         'y': 0.45,           # Vertical position (0-1, axes coordinates)
    #         'ha': 'left',        # Horizontal alignment ('left', 'center', 'right')
    #         'va': 'top'          # Vertical alignment ('top', 'center', 'bottom')
    #     },


    # 'shapefile_input_folder': '~/internal/median_extent_ensembles_top8/full_arsi_mountains_500_full_calibration_ensemble_threshold_0.50/',
    # 'simulation_ensemble_path': '~/external/saga_results/full_arsi_mountains_500_full_calibration_ensemble/',
    # 'validation_data_path': '../../validation/ahmar_mountains_expanded_bounding_500m_full_calibration_rankings/ahmar_mountains_expanded_bounding_500m_full_calibration_parameters_ranked.csv',
    #
    # # Panel layout 
    # 'layout': {
    #     'map_height_ratio': 0.65,  # 65% of figure height for map
    #     'extent_height_ratio': 0.25,  # 25% of figure height for extent plot
    #     'margin': 0.075,  # 5% margin between panels
    #     'bottom_margin': 0.05,  # Bottom margin for x-axis labels
    #     'top_margin': 0.05,  # Top margin for title
    #     'extent_width_ratio': 0.75,  # Width of extent plot relative to map width (0.6 = 60%)
    #     'center_extent_plot': True,  # Whether to center the extent plot horizontally
    #     'horizontal_shift': 0.00
    # },
    #
    # # Inset map settings
    # 'inset_map': {
    #     'enabled': True,  # Whether to show inset map
    #     'position': {
    #         'left': 0.11,    # Left position (0-1, figure coordinates)
    #         'bottom': 0.35,   # Bottom position (0-1, figure coordinates) 
    #         'width': 0.25,   # Width (0-1, figure coordinates)
    #         'height': 0.25   # Height (0-1, figure coordinates)
    #     },
    #     'style': {
    #         'show_title': False,  # Whether to show region title
    #         'border_width': 1,    # Border thickness around inset
    #         'study_area_color': 'red',  # Color of study area highlight
    #         'study_area_alpha': 0.3     # Transparency of study area highlight
    #     },
    #     'zoom_level': 5.0  # Overview map zoom level (larger values = more zoomed out)
    # },
    #
    # # Year label settings
    # 'year_label': {
    #     'position': {
    #         'x': 0.02,           # Horizontal position (0-1, axes coordinates)
    #         'y': 0.97,           # Vertical position (0-1, axes coordinates)
    #         'ha': 'left',        # Horizontal alignment ('left', 'center', 'right')
    #         'va': 'top'          # Vertical alignment ('top', 'center', 'bottom')
    #     },

    # 'shapefile_input_folder': '~/internal/median_extent_ensembles_top8/north_central_andes_500m_v2_full_calibration_ensemble_threshold_0.50/',
    # 'simulation_ensemble_path': '~/external/saga_results/north_central_andes_500m_v2_full_calibration_ensemble/',
    # 'validation_data_path': '../../validation/north_central_andes_v2_full_ensemble_calibration_rankings/north_central_andes_v2_full_ensemble_calibration_parameters_ranked.csv',
    #
    # # Panel layout 
    # 'layout': {
    #     'map_height_ratio': 0.65,  # 65% of figure height for map
    #     'extent_height_ratio': 0.25,  # 25% of figure height for extent plot
    #     'margin': 0.075,  # 5% margin between panels
    #     'bottom_margin': 0.05,  # Bottom margin for x-axis labels
    #     'top_margin': 0.05,  # Top margin for title
    #     'extent_width_ratio': 0.55,  # Width of extent plot relative to map width (0.6 = 60%)
    #     'center_extent_plot': True,  # Whether to center the extent plot horizontally
    #     'horizontal_shift': 0.00
    # },
    #
    # # Inset map settings
    # 'inset_map': {
    #     'enabled': True,  # Whether to show inset map
    #     'position': {
    #         'left': 0.50,    # Left position (0-1, figure coordinates)
    #         'bottom': 0.70,   # Bottom position (0-1, figure coordinates) 
    #         'width': 0.25,   # Width (0-1, figure coordinates)
    #         'height': 0.25   # Height (0-1, figure coordinates)
    #     },
    #     'style': {
    #         'show_title': False,  # Whether to show region title
    #         'border_width': 1,    # Border thickness around inset
    #         'study_area_color': 'red',  # Color of study area highlight
    #         'study_area_alpha': 0.3     # Transparency of study area highlight
    #     },
    #     'zoom_level': 5.0  # Overview map zoom level (larger values = more zoomed out)
    # },
    #
    # # Year label settings
    # 'year_label': {
    #     'position': {
    #         'x': 0.021,           # Horizontal position (0-1, axes coordinates)
    #         'y': 0.97,           # Vertical position (0-1, axes coordinates)
    #         'ha': 'left',        # Horizontal alignment ('left', 'center', 'right')
    #         'va': 'top'          # Vertical alignment ('top', 'center', 'bottom')
    #     },


    # 'shapefile_input_folder': '~/internal/median_extent_ensembles_top8/centre_central_andes_500m_v3_full_calibration_ensemble_threshold_0.50/',
    # 'simulation_ensemble_path': '~/external/saga_results/centre_central_andes_500m_v3_full_calibration_ensemble/',
    # 'validation_data_path': '../../validation/centre_central_andes_v3_full_ensemble_calibration_rankings/centre_central_andes_v3_full_ensemble_calibration_parameters_ranked.csv',
    #
    # # Panel layout 
    # 'layout': {
    #     'map_height_ratio': 0.70,  # 65% of figure height for map
    #     'extent_height_ratio': 0.20,  # 25% of figure height for extent plot
    #     'margin': 0.075,  # 5% margin between panels
    #     'bottom_margin': 0.05,  # Bottom margin for x-axis labels
    #     'top_margin': 0.05,  # Top margin for title
    #     'extent_width_ratio': 0.55,  # Width of extent plot relative to map width (0.6 = 60%)
    #     'center_extent_plot': True,  # Whether to center the extent plot horizontally
    #     'horizontal_shift': 0.00
    # },
    #
    # # Inset map settings
    # 'inset_map': {
    #     'enabled': True,  # Whether to show inset map
    #     'position': {
    #         'left': 0.20,    # Left position (0-1, figure coordinates)
    #         'bottom': 0.30,   # Bottom position (0-1, figure coordinates) 
    #         'width': 0.25,   # Width (0-1, figure coordinates)
    #         'height': 0.25   # Height (0-1, figure coordinates)
    #     },
    #     'style': {
    #         'show_title': False,  # Whether to show region title
    #         'border_width': 1,    # Border thickness around inset
    #         'study_area_color': 'red',  # Color of study area highlight
    #         'study_area_alpha': 0.3     # Transparency of study area highlight
    #     },
    #     'zoom_level': 5.0  # Overview map zoom level (larger values = more zoomed out)
    # },
    #
    # # Year label settings
    # 'year_label': {
    #     'position': {
    #         'x': 0.029,           # Horizontal position (0-1, axes coordinates)
    #         'y': 0.97,           # Vertical position (0-1, axes coordinates)
    #         'ha': 'left',        # Horizontal alignment ('left', 'center', 'right')
    #         'va': 'top'          # Vertical alignment ('top', 'center', 'bottom')
    #     },


    # 'shapefile_input_folder': '~/internal/median_extent_ensembles_top8/south_central_andes_500m_v3_full_calibration_ensemble_threshold_0.50/',
    # 'simulation_ensemble_path': '~/external/saga_results/south_central_andes_500m_v3_full_calibration_ensemble/',
    # 'validation_data_path': '../../validation/south_central_andes_500m_v3_full_calibration_2_fix_calibration_rankings/south_central_andes_500m_v3_full_calibration_2_fix_calibration_parameters_ranked.csv',
    #
    # # Panel layout 
    # 'layout': {
    #     'map_height_ratio': 0.70,  # 65% of figure height for map
    #     'extent_height_ratio': 0.20,  # 25% of figure height for extent plot
    #     'margin': 0.075,  # 5% margin between panels
    #     'bottom_margin': 0.05,  # Bottom margin for x-axis labels
    #     'top_margin': 0.05,  # Top margin for title
    #     'extent_width_ratio': 0.55,  # Width of extent plot relative to map width (0.6 = 60%)
    #     'center_extent_plot': True,  # Whether to center the extent plot horizontally
    #     'horizontal_shift': 0.00
    # },
    #
    # # Inset map settings
    # 'inset_map': {
    #     'enabled': True,  # Whether to show inset map
    #     'position': {
    #         'left': 0.16,    # Left position (0-1, figure coordinates)
    #         'bottom': 0.30,   # Bottom position (0-1, figure coordinates) 
    #         'width': 0.25,   # Width (0-1, figure coordinates)
    #         'height': 0.25   # Height (0-1, figure coordinates)
    #     },
    #     'style': {
    #         'show_title': False,  # Whether to show region title
    #         'border_width': 1,    # Border thickness around inset
    #         'study_area_color': 'red',  # Color of study area highlight
    #         'study_area_alpha': 0.3     # Transparency of study area highlight
    #     },
    #     'zoom_level': 5.0  # Overview map zoom level (larger values = more zoomed out)
    # },
    #
    # # Year label settings
    # 'year_label': {
    #     'position': {
    #         'x': 0.76,           # Horizontal position (0-1, axes coordinates)
    #         'y': 0.10,           # Vertical position (0-1, axes coordinates)
    #         'ha': 'left',        # Horizontal alignment ('left', 'center', 'right')
    #         'va': 'top'          # Vertical alignment ('top', 'center', 'bottom')
    #     },


    # 'shapefile_input_folder': '~/internal/median_extent_ensembles_top16/eastern_cord_and_merida_500m_full_calibration_ensemble_threshold_0.50/',
    # 'simulation_ensemble_path': '~/external/saga_results/eastern_cord_and_merida_500m_full_calibration_ensemble/',
    # 'validation_data_path': '../../validation/east_and_merida_500m_full_calibration_rankings/east_and_merida_500m_full_calibration_parameters_ranked.csv',
    #
    # # Panel layout 
    # 'layout': {
    #     'map_height_ratio': 0.70,  # 65% of figure height for map
    #     'extent_height_ratio': 0.20,  # 25% of figure height for extent plot
    #     'margin': 0.075,  # 5% margin between panels
    #     'bottom_margin': 0.05,  # Bottom margin for x-axis labels
    #     'top_margin': 0.05,  # Top margin for title
    #     'extent_width_ratio': 0.55,  # Width of extent plot relative to map width (0.6 = 60%)
    #     'center_extent_plot': True,  # Whether to center the extent plot horizontally
    #     'horizontal_shift': 0.00
    # },
    #
    # # Inset map settings
    # 'inset_map': {
    #     'enabled': True,  # Whether to show inset map
    #     'position': {
    #         'left': 0.50,    # Left position (0-1, figure coordinates)
    #         'bottom': 0.30,   # Bottom position (0-1, figure coordinates) 
    #         'width': 0.25,   # Width (0-1, figure coordinates)
    #         'height': 0.25   # Height (0-1, figure coordinates)
    #     },
    #     'style': {
    #         'show_title': False,  # Whether to show region title
    #         'border_width': 1,    # Border thickness around inset
    #         'study_area_color': 'red',  # Color of study area highlight
    #         'study_area_alpha': 0.3     # Transparency of study area highlight
    #     },
    #     'zoom_level': 5.0  # Overview map zoom level (larger values = more zoomed out)
    # },
    #
    # # Year label settings
    # 'year_label': {
    #     'position': {
    #         'x': 0.73,           # Horizontal position (0-1, axes coordinates)
    #         'y': 0.50,           # Vertical position (0-1, axes coordinates)
    #         'ha': 'left',        # Horizontal alignment ('left', 'center', 'right')
    #         'va': 'top'          # Vertical alignment ('top', 'center', 'bottom')
    #     },


    # 'shapefile_input_folder': '~/internal/median_extent_ensembles_top8/west_central_cordilleras_500m_full_calibration_ensemble_threshold_0.50/',
    # 'simulation_ensemble_path': '~/external/saga_results/west_central_cordilleras_500m_full_calibration_ensemble/',
    # 'validation_data_path': '../../validation/northern_andes_wc_cordillera_calibration_rankings/northern_andes_wc_cordillera_calibration_parameters_ranked.csv',
    #
    # # Panel layout 
    # 'layout': {
    #     'map_height_ratio': 0.70,  # 65% of figure height for map
    #     'extent_height_ratio': 0.20,  # 25% of figure height for extent plot
    #     'margin': 0.075,  # 5% margin between panels
    #     'bottom_margin': 0.05,  # Bottom margin for x-axis labels
    #     'top_margin': 0.05,  # Top margin for title
    #     'extent_width_ratio': 0.55,  # Width of extent plot relative to map width (0.6 = 60%)
    #     'center_extent_plot': True,  # Whether to center the extent plot horizontally
    #     'horizontal_shift': 0.00
    # },
    #
    # # Inset map settings
    # 'inset_map': {
    #     'enabled': True,  # Whether to show inset map
    #     'position': {
    #         'left': 0.55,    # Left position (0-1, figure coordinates)
    #         'bottom': 0.30,   # Bottom position (0-1, figure coordinates) 
    #         'width': 0.25,   # Width (0-1, figure coordinates)
    #         'height': 0.25   # Height (0-1, figure coordinates)
    #     },
    #     'style': {
    #         'show_title': False,  # Whether to show region title
    #         'border_width': 1,    # Border thickness around inset
    #         'study_area_color': 'red',  # Color of study area highlight
    #         'study_area_alpha': 0.3     # Transparency of study area highlight
    #     },
    #     'zoom_level': 5.0  # Overview map zoom level (larger values = more zoomed out)
    # },
    #
    # # Year label settings
    # 'year_label': {
    #     'position': {
    #         'x': 1.15,           # Horizontal position (0-1, axes coordinates)
    #         'y': 0.50,           # Vertical position (0-1, axes coordinates)
    #         'ha': 'left',        # Horizontal alignment ('left', 'center', 'right')
    #         'va': 'top'          # Vertical alignment ('top', 'center', 'bottom')
    #     },

###########

###########

    # TEMPLATE FOR OTHER LOCATIONS:
    # To add dual-panel support to any other location, copy the following block
    # and adjust the settings as needed. For single-panel locations, set 'enabled': False
    #
    # 'dual_panel': {
    #     'enabled': False,    # Set to True to enable dual-panel mode
    #     'panel_size': 0.35,  # Fixed size for each square panel (0-1 figure coordinates)
    #     'panel_gap': 0.03,   # Gap between panels (not used with position control)
    #     'panel_1': {
    #         # Panel positioning on figure (0-1 figure coordinates)
    #         'position_x': 0.1,   # Left position of panel 1 on figure
    #         'position_y': 0.4,   # Bottom position of panel 1 on figure
    #         # Zoom/view area offsets (relative to total map bounds)
    #         'zoom_offset_x': 0.0,     # Horizontal zoom offset (-1 to 1)
    #         'zoom_offset_y': 0.3,     # Vertical zoom offset (-1 to 1)
    #         'zoom_scale': 0.6,        # Zoom level (0-1, smaller = more zoomed in)
    #         'title': 'Panel 1 Title', # Panel title
    #     },
    #     'panel_2': {
    #         # Panel positioning on figure (0-1 figure coordinates)
    #         'position_x': 0.55,  # Left position of panel 2 on figure
    #         'position_y': 0.4,   # Bottom position of panel 2 on figure
    #         # Zoom/view area offsets (relative to total map bounds)
    #         'zoom_offset_x': 0.0,     # Horizontal zoom offset (-1 to 1)
    #         'zoom_offset_y': -0.3,    # Vertical zoom offset (-1 to 1)
    #         'zoom_scale': 0.6,        # Zoom level (0-1, smaller = more zoomed in)
    #         'title': 'Panel 2 Title', # Panel title
    #     },
    #     'title_fontsize': 11,    # Font size for panel titles
    #     'title_position': 'top', # Position of panel titles ('top', 'bottom')
    #     'title_color': 'black',  # Color of panel titles
    #     'title_background': True, # Whether to add background box to titles
    # },

    # These remaining setting should be same for all locations:
        'style': {
            'fontsize': 12,      # Font size
            'fontweight': 'bold', # Font weight ('normal', 'bold')
            'color': 'black',    # Text color
            'background_color': 'white',  # Background box color
            'background_alpha': 0.7,      # Background box transparency
            'box_style': 'round' # Box style ('round', 'square', etc.)
        }
    },

    # Extent plot settings
    'extent_plot': {
        'top_N': 8,  # Number of top-ranked simulations to include
        'show_median': True,
        'show_range': True,
        'colors': {
            'range': 'lightgrey',
            'median': '#000000',
            'time_tracker': 'red'
        },
        'alpha': {
            'range': 0.7,
            'time_tracker': 0.8
        },
        'linewidth': {
            'median': 2,
            'time_tracker': 2
        }
    },

    # colors
    'animation_colors': {
        'ice_interior': 'turquoise',
        'ice_rim': 'navy'
    },
}

def timestep_to_year(timestep):
    """
    Convert timestep back to year for display purposes.
    Reverse of convert_year_to_timestep function.
    """
    present_year = 2000
    years_ago = timestep * 10
    year = present_year - years_ago
    return int(year)


def add_north_arrow(ax, x=0.95, y=0.85, arrow_length=0.05, arrow_width=0.02):
    """
    Add a north arrow to the map.
    
    Args:
        ax: matplotlib axes object
        x, y: position in axes coordinates (0-1)
        arrow_length: length of arrow in axes coordinates
        arrow_width: width of arrow in axes coordinates
    """
    # Create arrow pointing north
    arrow = FancyArrowPatch((x, y), (x, y + arrow_length),
                           transform=ax.transAxes,
                           arrowstyle='->', 
                           mutation_scale=20,
                           color='black',
                           linewidth=2,
                           zorder=1000)
    ax.add_patch(arrow)
    
    # Add 'N' label
    ax.text(x, y + arrow_length + 0.01, 'N', 
           transform=ax.transAxes, 
           ha='center', va='bottom',
           fontsize=12, fontweight='bold',
           zorder=1000)

def determine_region_from_bounds(bounds, zoom_level=5.0):
    """
    Determine the geographic region based on map bounds for inset map context.
    
    Args:
        bounds: (minx, miny, maxx, maxy) in WGS84
        zoom_level: Zoom level for overview map (larger values = more zoomed out)
    
    Returns:
        dict: region info with name and appropriate zoom extent
    """
    minx, miny, maxx, maxy = bounds
    center_lon = (minx + maxx) / 2
    center_lat = (miny + maxy) / 2
    
    # Determine region based on coordinates
    if -10 < center_lon < 20 and 35 < center_lat < 55:
        # European Alps region
        return {
            'name': 'European Alps',
            'extent': [-10, 20, 35, 55],
            'center': [center_lon, center_lat]
        }
    elif -130 < center_lon < -110 and 30 < center_lat < 45:
        # Sierra Nevada region
        return {
            'name': 'Sierra Nevada, USA',
            'extent': [-130, -110, 30, 45],
            'center': [center_lon, center_lat]
        }
    elif -5 < center_lon < 5 and 40 < center_lat < 45:
        # Pyrenees region
        return {
            'name': 'Pyrenees',
            'extent': [-10, 10, 35, 50],
            'center': [center_lon, center_lat]
        }
    elif 35 < center_lon < 55 and 38 < center_lat < 48:
        # Greater Caucasus region
        return {
            'name': 'Greater Caucasus',
            'extent': [35, 55, 38, 48],
            'center': [center_lon, center_lat]
        }
    else:
        # Default: create a regional view around the study area
        lon_range = maxx - minx
        lat_range = maxy - miny
        buffer = max(lon_range, lat_range) * zoom_level  # Configurable zoom out
        return {
            'name': 'Study Region',
            'extent': [center_lon - buffer, center_lon + buffer, 
                      center_lat - buffer, center_lat + buffer],
            'center': [center_lon, center_lat]
        }

def add_inset_map(fig, main_ax, bounds_wgs84):
    """
    Add an inset map showing regional context using config settings.
    
    Args:
        fig: matplotlib figure object
        main_ax: main map axes
        bounds_wgs84: study area bounds in WGS84 (minx, miny, maxx, maxy)
    """
    # Check if inset map is enabled
    inset_config = ANIMATION_CONFIG['inset_map']
    if not inset_config['enabled']:
        return None
        
    # Get position from config
    pos_config = inset_config['position']
    position = (pos_config['left'], pos_config['bottom'], 
                pos_config['width'], pos_config['height'])
    
    # Get style settings
    style_config = inset_config['style']
    
    # Get zoom level setting
    zoom_level = inset_config.get('zoom_level', 5.0)
    
    try:
        # Determine region
        region_info = determine_region_from_bounds(bounds_wgs84, zoom_level)
        
        # Create inset axes
        inset_ax = fig.add_axes(position)
        
        # Set extent to regional view
        extent = region_info['extent']
        inset_ax.set_xlim(extent[0], extent[1])
        inset_ax.set_ylim(extent[2], extent[3])
        
        # Add background map to inset
        try:
            # Convert to Web Mercator for contextily
            inset_bounds_geom = box(extent[0], extent[2], extent[1], extent[3])
            inset_gdf = gpd.GeoDataFrame(geometry=[inset_bounds_geom], crs='EPSG:4326')
            inset_bounds_wm = inset_gdf.to_crs(epsg=3857).total_bounds
            
            inset_ax.set_xlim(inset_bounds_wm[0], inset_bounds_wm[2])
            inset_ax.set_ylim(inset_bounds_wm[1], inset_bounds_wm[3])
            
            # Add background (use terrain/shaded relief without labels for inset)
            try:
                # First try ESRI World Physical (no labels, good terrain)
                ctx.add_basemap(inset_ax, crs='EPSG:3857', 
                               source=ctx.providers.Esri.WorldPhysical, 
                               alpha=0.8, attribution='')
            except:
                try:
                    # Fallback to ESRI World Terrain Base (minimal labels)
                    ctx.add_basemap(inset_ax, crs='EPSG:3857', 
                                   source=ctx.providers.Esri.WorldTerrain, 
                                   alpha=0.8, attribution='')
                except:
                    # Final fallback to basic OSM
                    ctx.add_basemap(inset_ax, crs='EPSG:3857', 
                                   source=ctx.providers.OpenStreetMap.Mapnik, 
                                   alpha=0.7, attribution='')
            
            # Convert study area bounds to Web Mercator
            study_geom = box(bounds_wgs84[0], bounds_wgs84[1], 
                           bounds_wgs84[2], bounds_wgs84[3])
            study_gdf = gpd.GeoDataFrame(geometry=[study_geom], crs='EPSG:4326')
            study_wm = study_gdf.to_crs(epsg=3857)
            
            # Add rectangle showing study area using config colors
            study_color = style_config['study_area_color']
            study_alpha = style_config['study_area_alpha']
            study_wm.boundary.plot(ax=inset_ax, color=study_color, linewidth=2, zorder=1000)
            study_wm.plot(ax=inset_ax, color=study_color, alpha=study_alpha, zorder=999)
            
        except Exception as e:
            # Fallback: simple coordinate-based inset without background
            inset_ax.set_xlim(extent[0], extent[1])
            inset_ax.set_ylim(extent[2], extent[3])
            
            # Add simple rectangle showing study area using config colors
            study_color = style_config['study_area_color']
            study_alpha = style_config['study_area_alpha']
            study_rect = mpatches.Rectangle(
                (bounds_wgs84[0], bounds_wgs84[1]),
                bounds_wgs84[2] - bounds_wgs84[0],
                bounds_wgs84[3] - bounds_wgs84[1],
                linewidth=2, edgecolor=study_color, facecolor=study_color, alpha=study_alpha
            )
            inset_ax.add_patch(study_rect)
        
        # Style inset map
        inset_ax.set_xticks([])
        inset_ax.set_yticks([])
        
        # Add title only if enabled in config
        if style_config['show_title']:
            inset_ax.set_title(region_info['name'], fontsize=10, pad=5)
        
        # Add border around inset using config width
        border_width = style_config['border_width']
        for spine in inset_ax.spines.values():
            spine.set_edgecolor('black')
            spine.set_linewidth(border_width)
        
        return inset_ax
        
    except Exception as e:
        print(f"Warning: Could not create inset map: {e}")
        return None

def get_top_N_simulation_numbers_list(validation_path, N):
    """Get top N simulation numbers from validation CSV."""
    validation_data = pd.read_csv(validation_path)
    simulation_number_column = validation_data["Simulation"].tolist()
    top_N_simulation_numbers = simulation_number_column[0:N]
    return top_N_simulation_numbers

def find_simulation_csv_files(simulation_numbers, simulation_ensemble_path):
    """Find glacier_extent_and_volume.csv files for each simulation number."""
    base_path = Path(simulation_ensemble_path).expanduser()
    csv_files = []
    
    # Find ALL glacier_extent_and_volume.csv files under base_path
    all_csvs = list(base_path.glob("**/glacier_extent_and_volume.csv"))
    
    for num in simulation_numbers:
        # Look for files containing the simulation number
        matches = [f for f in all_csvs if re.search(rf"_{num}\b", str(f))]
        if matches:
            csv_files.append(matches[0])
        else:
            print(f"Warning: No CSV file found for simulation {num}")
    
    return csv_files

def resort_data_per_time_step(csv_files, column_name):
    """Restructure data by combining specified column from all simulation CSV files."""
    if not csv_files:
        raise ValueError("No CSV files provided")
    
    # Read the first file to get the time column
    first_df = pd.read_csv(csv_files[0])
    time_values = first_df['time'].values
    
    # Create a dataframe where each column is a file's data
    combined = pd.concat(
        [pd.read_csv(file)[column_name].reset_index(drop=True) for file in csv_files],
        axis=1,
        keys=[str(f).split('/')[-1] for f in csv_files]  # Use filenames as column headers
    )
    
    # Add the time column as index
    combined.index = time_values
    return combined, time_values

def calculate_extent_stats(combined_df, time_values, start_year, end_year):
    """Calculate min, max, median statistics for each time step."""
    stats_data = []
    
    print(f"Calculating extent stats for year range: {start_year} to {end_year}")
    print(f"Available data years: {time_values.min()} to {time_values.max()}")
    
    # Filter to only the requested year range
    for i, year in enumerate(time_values):
        if start_year <= year <= end_year:
            row_values = combined_df.iloc[i].values
            stats = {
                'year': year,
                'min': row_values.min(),
                'max': row_values.max(),
                'median': pd.Series(row_values).median(),
                'mean': row_values.mean(),
                'std': row_values.std()
            }
            stats_data.append(stats)
    
    df = pd.DataFrame(stats_data)
    print(f"Extent statistics calculated for {len(df)} time steps")
    return df

def get_shapefile_list(input_folder, reverse=True):
    """
    Get all ICE*.shp files in the folder and sort by timestep.
    
    Args:
        input_folder: Path to folder containing shapefiles
        reverse: If True, sort from oldest (largest timestep) to newest (smallest timestep)
    
    Returns:
        list: Sorted list of (timestep, filepath) tuples
    """
    pattern = os.path.join(input_folder, "ICE*.shp")
    shapefiles = glob.glob(pattern)
    
    if not shapefiles:
        raise FileNotFoundError(f"No ICE*.shp files found in {input_folder}")
    
    # Extract timestep from filename and sort
    timestep_files = []
    for filepath in shapefiles:
        filename = os.path.basename(filepath)
        timestep_str = filename[3:8]  # Extract digits from ICE#####.shp
        timestep = int(timestep_str)
        timestep_files.append((timestep, filepath))
    
    # Sort by timestep (reverse=True means oldest to newest, i.e., large timestep to small)
    timestep_files.sort(key=lambda x: x[0], reverse=reverse)
    
    return timestep_files

def setup_map_extent(shapefiles, max_extent_year=None):
    """
    Determine the map extent by combining all shapefile bounds or using a specific year.
    
    Args:
        shapefiles: List of (timestep, filepath) tuples
        max_extent_year: Optional year of maximum extent (for faster processing)
    
    Returns:
        tuple: (minx, miny, maxx, maxy) bounds
    """
    all_bounds = []
    
    if max_extent_year is not None:
        # Convert year to timestep and find that specific file
        max_timestep = convert_year_to_timestep(max_extent_year)
        max_filename = set_name_with_timestep_format(max_timestep) + ".shp"
        
        # Find the file with maximum extent
        max_filepath = None
        for timestep, filepath in shapefiles:
            if os.path.basename(filepath) == max_filename:
                max_filepath = filepath
                break
        
        if max_filepath:
            print(f"Using specified maximum extent year {max_extent_year} (timestep {max_timestep})")
            try:
                gdf = gpd.read_file(max_filepath)
                if not gdf.empty:
                    bounds = gdf.total_bounds
                    all_bounds.append(bounds)
            except Exception as e:
                print(f"Warning: Could not read max extent file {max_filepath}: {e}")
                print("Falling back to checking all files...")
                max_extent_year = None  # Fall back to checking all files
    
    if max_extent_year is None:
        # Check all shapefiles to find maximum bounds
        print("Analyzing all shapefiles to determine maximum extent...")
        for timestep, filepath in shapefiles:
            try:
                gdf = gpd.read_file(filepath)
                if not gdf.empty:
                    bounds = gdf.total_bounds
                    all_bounds.append(bounds)
            except Exception as e:
                print(f"Warning: Could not read {filepath}: {e}")
                continue
    
    if not all_bounds:
        raise ValueError("No valid shapefiles found for determining extent")
    
    # Combine all bounds to get maximum extent
    all_bounds = np.array(all_bounds)
    minx = np.min(all_bounds[:, 0])
    miny = np.min(all_bounds[:, 1])
    maxx = np.max(all_bounds[:, 2])
    maxy = np.max(all_bounds[:, 3])
    
    # Add some padding (5% of the range)
    x_range = maxx - minx
    y_range = maxy - miny
    padding_x = x_range * 0.05
    padding_y = y_range * 0.05
    
    print(f"Map extent determined: {minx:.2f}, {miny:.2f}, {maxx:.2f}, {maxy:.2f}")
    return (minx - padding_x, miny - padding_y, maxx + padding_x, maxy + padding_y)

def load_extent_time_series():
    """Load extent time series data from ensemble simulations."""
    try:
        # Get top N simulation numbers
        validation_path = Path(ANIMATION_CONFIG['validation_data_path']).resolve()
        simulation_numbers = get_top_N_simulation_numbers_list(
            validation_path, 
            ANIMATION_CONFIG['extent_plot']['top_N']
        )
        print(f"Loading extent data for top {len(simulation_numbers)} simulations: {simulation_numbers}")
        
        # Find CSV files for each simulation
        csv_files = find_simulation_csv_files(
            simulation_numbers, 
            ANIMATION_CONFIG['simulation_ensemble_path']
        )
        print(f"Found {len(csv_files)} CSV files for extent data")
        
        # Restructure data by time step
        combined_extent, time_values = resort_data_per_time_step(csv_files, "extent")
        
        # Calculate statistics (use full time range available in data)
        start_year = int(time_values.min())
        end_year = int(time_values.max())
        extent_stats = calculate_extent_stats(combined_extent, time_values, start_year, end_year)
        
        return extent_stats, time_values
    
    except Exception as e:
        print(f"Warning: Could not load extent time series data: {e}")
        print("Animation will proceed without extent plot")
        return None, None

def create_animation(input_folder, output_file, fps=25, resolution='1024x576', aspect_ratio='16:9', max_extent_year=None, test_mode=False):
    """
    Create animated video of ice extent evolution with broadcast specifications.
    Features dual-panel layout with map animation and extent time series plot.
    Animation plays in reverse chronological order (oldest to newest, ending at year 2000).
    
    Args:
        input_folder: Path to folder containing ICE*.shp files
        output_file: Output animation filename (.mp4, .mpg, .flv)
        fps: Frames per second (default: 25 for broadcast standard)
        resolution: Video resolution (default: '1024x576' for 16:9 square pixel)
        aspect_ratio: Aspect ratio ('16:9' or '4:3')
        max_extent_year: Optional year of maximum ice extent (for constant frame size)
    """
    print(f"Processing shapefiles in: {input_folder}")
    
    # Load extent time series data
    extent_stats, extent_time_values = load_extent_time_series()
    
    # Get sorted list of shapefiles (reverse=True for oldest to newest)
    all_shapefiles = get_shapefile_list(input_folder, reverse=True)
    
    # Setup map extent using ALL shapefiles (before filtering for test mode)
    map_bounds = setup_map_extent(all_shapefiles, max_extent_year)
    
    # Filter for test mode (80 ka to 70 ka = timesteps 8200 to 7200)
    if test_mode:
        test_timesteps = []
        for timestep, filepath in all_shapefiles:
            if 7200 <= timestep <= 7500:  # 70 ka to 80 ka in timesteps
                test_timesteps.append((timestep, filepath))
        shapefiles = test_timesteps
        print(f"Test mode: Found {len(shapefiles)} timesteps between 80-70 ka")
    else:
        shapefiles = all_shapefiles
        print(f"Found {len(shapefiles)} timesteps to animate (oldest to newest)")
    
    if len(shapefiles) == 0:
        raise ValueError("No valid shapefiles found")
    
    # Print animation timeline info
    oldest_year = timestep_to_year(shapefiles[0][0])
    newest_year = timestep_to_year(shapefiles[-1][0])
    print(f"Animation timeline: {oldest_year} → {newest_year}")
    print(f"Fixed map bounds: {map_bounds}")
    
    # Parse resolution and calculate figure size
    width_px, height_px = map(int, resolution.split('x'))
    
    # Calculate figure size in inches for matplotlib (assuming 100 DPI)
    dpi = 100
    figsize = (width_px / dpi, height_px / dpi)
    
    # Check if dual-panel mode is enabled
    dual_panel_config = ANIMATION_CONFIG.get('dual_panel', {})
    dual_panel_enabled = dual_panel_config.get('enabled', False)
    
    # Setup figure with appropriate layout
    layout_config = ANIMATION_CONFIG['layout']
    
    if dual_panel_enabled:
        # Create figure with dual map panels + extent plot layout
        fig = plt.figure(figsize=figsize, dpi=dpi)
        
        # Get dual panel configuration
        panel_size = dual_panel_config.get('panel_size', 0.35)
        panel1_config = dual_panel_config.get('panel_1', {})
        panel2_config = dual_panel_config.get('panel_2', {})
        title_fontsize = dual_panel_config.get('title_fontsize', 11)
        title_position = dual_panel_config.get('title_position', 'top')
        title_color = dual_panel_config.get('title_color', 'black')
        title_background = dual_panel_config.get('title_background', True)
        
        # Create square panels at specified positions
        panel1_x = panel1_config.get('position_x', 0.1)
        panel1_y = panel1_config.get('position_y', 0.4)
        panel2_x = panel2_config.get('position_x', 0.55)
        panel2_y = panel2_config.get('position_y', 0.4)
        
        # Calculate actual square dimensions 
        # Force square panels by using the smaller dimension to ensure they fit properly
        fig_width_inches, fig_height_inches = figsize
        fig_aspect_ratio = fig_width_inches / fig_height_inches
        
        # For truly square panels, use panel_size but ensure equal width/height in figure coords
        if fig_aspect_ratio > 1:  # Figure is wider than tall (e.g., 16:9)
            # Limit panel size so squares fit properly
            panel_height = panel_size
            panel_width = panel_size / fig_aspect_ratio
        else:  # Figure is taller or square
            panel_width = panel_size  
            panel_height = panel_size * fig_aspect_ratio
        
        print(f"Debug: Figure size {figsize}, aspect ratio {fig_aspect_ratio:.2f}")
        print(f"Debug: Panel dimensions {panel_width:.3f} x {panel_height:.3f}")
        
        # Create two map axes for dual panels
        ax_map1 = fig.add_axes([panel1_x, panel1_y, panel_width, panel_height])
        ax_map2 = fig.add_axes([panel2_x, panel2_y, panel_width, panel_height])
        
        # Force square aspect ratio - this is crucial for actual square appearance
        ax_map1.set_aspect('equal', adjustable='box')
        ax_map2.set_aspect('equal', adjustable='box')
        
        # Store both axes for animation function
        ax_map = [ax_map1, ax_map2]
        
        # Add panel titles with better positioning and styling
        if panel1_config.get('title'):
            if title_position == 'top':
                y_pos = 1.05
                va = 'bottom'
            else:
                y_pos = -0.1
                va = 'top'
            
            title_kwargs = {
                'transform': ax_map1.transAxes, 
                'ha': 'center', 
                'va': va,
                'fontsize': title_fontsize, 
                'fontweight': 'bold',
                'color': title_color
            }
            
            if title_background:
                title_kwargs['bbox'] = dict(boxstyle='round,pad=0.3', 
                                           facecolor='white', alpha=0.8, edgecolor='gray')
            
            ax_map1.text(0.5, y_pos, panel1_config['title'], **title_kwargs)
        
        if panel2_config.get('title'):
            if title_position == 'top':
                y_pos = 1.05
                va = 'bottom'
            else:
                y_pos = -0.1
                va = 'top'
            
            title_kwargs = {
                'transform': ax_map2.transAxes, 
                'ha': 'center', 
                'va': va,
                'fontsize': title_fontsize, 
                'fontweight': 'bold',
                'color': title_color
            }
            
            if title_background:
                title_kwargs['bbox'] = dict(boxstyle='round,pad=0.3', 
                                           facecolor='white', alpha=0.8, edgecolor='gray')
            
            ax_map2.text(0.5, y_pos, panel2_config['title'], **title_kwargs)
        
        # Setup extent plot if data is available (position it at bottom for dual-panel mode)
        if extent_stats is not None:
            extent_width_ratio = layout_config.get('extent_width_ratio', 0.8)
            extent_width = 0.8 * extent_width_ratio
            extent_height = layout_config.get('extent_height_ratio', 0.2)
            
            # Center the extent plot at the bottom
            extent_left = (1.0 - extent_width) / 2
            extent_bottom = 0.05
            
            ax_extent = fig.add_axes([extent_left, extent_bottom, extent_width, extent_height])
        else:
            ax_extent = None
    
    elif extent_stats is not None:
        # Create dual-panel layout: map (top) + extent plot (bottom)
        fig = plt.figure(figsize=figsize, dpi=dpi)
        
        # Calculate panel positions
        map_height = layout_config['map_height_ratio']
        extent_height = layout_config['extent_height_ratio']
        margin = layout_config['margin']
        
        # Calculate positions using config values
        bottom_margin = layout_config.get('bottom_margin', 0.05)
        top_margin = layout_config.get('top_margin', 0.05)
        
        # Map panel (top)
        # Position: [left, bottom, width, height] in figure coordinates (0-1)
        map_bottom = extent_height + margin
        map_left = 0.05
        map_width = 0.9
        ax_map = fig.add_axes([map_left, map_bottom, map_width, map_height])
        
        # Extent plot panel (bottom) - configurable width
        extent_width_ratio = layout_config.get('extent_width_ratio', 1.0)
        center_extent = layout_config.get('center_extent_plot', False)
        
        extent_width = map_width * extent_width_ratio
        
        if center_extent:
            horizontal_shift = ANIMATION_CONFIG['layout']
            shift = horizontal_shift.get('horizontal_shift')
            # Center the extent plot horizontally within the map area
            extent_left = map_left + shift + (map_width - extent_width) / 2
        else:
            # Right-align extent plot with map's right edge, accounting for y-axis labels
            y_label_space = 0.08  # Space needed for y-axis labels
            available_width = map_width - y_label_space
            extent_left = map_left + y_label_space + available_width - extent_width
            
        # Ensure extent panel stays within figure bounds [0,1]
        if extent_left < 0:
            print(f"Warning: extent_left={extent_left} < 0, clamping to 0")
            extent_left = 0
        if extent_left + extent_width > 1:
            print(f"Warning: extent panel extends beyond figure (right={extent_left + extent_width}), adjusting")
            extent_left = 1 - extent_width
        
        # Debug output to help troubleshoot positioning
        print(f"Panel positioning debug:")
        print(f"  Map: left={map_left}, width={map_width}, right={map_left + map_width}")
        print(f"  Extent: left={extent_left}, width={extent_width}, right={extent_left + extent_width}")
        print(f"  Extent width ratio: {extent_width_ratio}")
        print(f"  Final extent axes: [left={extent_left}, bottom={bottom_margin}, width={extent_width}, height={extent_height}]")
        
        ax_extent = fig.add_axes([extent_left, bottom_margin, extent_width, extent_height])
        
    else:
        # Fallback to single panel if extent data not available
        fig, ax_map = plt.subplots(1, 1, figsize=figsize, dpi=dpi)
        fig.subplots_adjust(left=0, right=1, top=0.95, bottom=0.05)
        ax_extent = None
    
    # Setup map panel(s)
    if dual_panel_enabled:
        # Setup both map panels with initial bounds (will be adjusted with offsets in animation)
        for ax in ax_map:
            ax.set_xlim(map_bounds[0], map_bounds[2])
            ax.set_ylim(map_bounds[1], map_bounds[3])
            ax.set_xticks([])
            ax.set_yticks([])
    else:
        ax_map.set_xlim(map_bounds[0], map_bounds[2])
        ax_map.set_ylim(map_bounds[1], map_bounds[3])
        ax_map.set_xticks([])
        ax_map.set_yticks([])
    
    
    # Add title with location name
    #location_name = ANIMATION_CONFIG['plot_title']

    #fig.suptitle(f'Ice Extent Evolution - {location_name}', fontsize=16, fontweight='bold')
    
    # Convert map bounds to Web Mercator for consistent background
    if map_bounds:
        bounds_geom = box(map_bounds[0], map_bounds[1], map_bounds[2], map_bounds[3])
        bounds_gdf = gpd.GeoDataFrame(geometry=[bounds_geom], crs='EPSG:4326')
        bounds_wm = bounds_gdf.to_crs(epsg=3857).total_bounds
        fixed_bounds_wm = bounds_wm
        
        # Create inset map showing regional context
        if dual_panel_enabled:
            # For dual panel mode, create inset relative to first panel
            inset_ax = add_inset_map(fig, ax_map[0], map_bounds)
        else:
            inset_ax = add_inset_map(fig, ax_map, map_bounds)
    else:
        fixed_bounds_wm = None
        inset_ax = None

    # Setup static extent plot if data is available
    if ax_extent is not None and extent_stats is not None:
        # Plot static extent range and median
        extent_config = ANIMATION_CONFIG['extent_plot']
        colors = extent_config['colors']
        alpha = extent_config['alpha']
        linewidth = extent_config['linewidth']
        
        # Plot range (min-max)
        if extent_config['show_range']:
            ax_extent.fill_between(extent_stats['year'], extent_stats['min'], extent_stats['max'], 
                                  alpha=alpha['range'], color=colors['range'], 
                                  edgecolor='none', label='Range (Min-Max)')
        
        # Plot median line
        if extent_config['show_median']:
            ax_extent.plot(extent_stats['year'], extent_stats['median'], 
                          color=colors['median'], linewidth=linewidth['median'], 
                          label='Median ice extent')
        
        # Setup extent plot appearance
        ax_extent.set_xlabel('')  # Remove axis title
        ax_extent.set_ylabel('Extent (km²)')
        ax_extent.grid(True, alpha=0.3)
        
        # Ensure y-axis labels don't extend beyond the axes
        ax_extent.tick_params(axis='y', which='major', pad=2)  # Reduce padding
        ax_extent.yaxis.set_label_coords(-0.1, 0.5)  # Position y-label closer to axis
        
        # Set x-axis to always start at -130000 (130 ka) regardless of data availability
        ax_extent.set_xlim(-130000, extent_stats['year'].max())
        
        # Custom x-axis formatter to show ka format with 'ka' suffix
        def format_ka(x, pos):
            return f'{abs(x)/1000:.0f} ka' if x < 0 else f'{x/1000:.0f} ka'
        
        from matplotlib.ticker import FuncFormatter
        ax_extent.xaxis.set_major_formatter(FuncFormatter(format_ka))
        
        # Set y-axis limits with some padding
        y_min, y_max = extent_stats['min'].min(), extent_stats['max'].max()
        y_range = y_max - y_min
        y_padding = y_range * 0.1
        ax_extent.set_ylim(y_min - y_padding, y_max + y_padding)
        
        # Initialize time tracker line (will be updated in animation)
        time_tracker_line, = ax_extent.plot([], [], color=colors['time_tracker'], 
                                          linewidth=linewidth['time_tracker'], 
                                          alpha=alpha['time_tracker'])

    def animate_frame(frame_idx):
        """Animation function for each frame with constant bounds and time tracking."""
        timestep, filepath = shapefiles[frame_idx]
        year = timestep_to_year(timestep)
        
        try:
            # Read shapefile
            gdf = gpd.read_file(filepath)
            
            # Ensure CRS is set for background map
            if gdf.crs is None:
                gdf = gdf.set_crs('EPSG:4326')  # Assume WGS84 if no CRS
            
            if dual_panel_enabled:
                # Handle dual-panel mode
                panel1_config = dual_panel_config.get('panel_1', {})
                panel2_config = dual_panel_config.get('panel_2', {})
                
                # Calculate panel bounds using new zoom offset and scale settings
                total_bounds = map_bounds  # Use consistent map bounds for all frames
                x_range = total_bounds[2] - total_bounds[0]
                y_range = total_bounds[3] - total_bounds[1]
                center_x = (total_bounds[0] + total_bounds[2]) / 2
                center_y = (total_bounds[1] + total_bounds[3]) / 2
                
                # Panel 1 bounds (with zoom offset and scale)
                panel1_zoom_offset_x = panel1_config.get('zoom_offset_x', 0.0) * x_range / 2
                panel1_zoom_offset_y = panel1_config.get('zoom_offset_y', 0.3) * y_range / 2
                panel1_zoom_scale = panel1_config.get('zoom_scale', 0.6)
                
                panel1_width = x_range * panel1_zoom_scale
                panel1_height = y_range * panel1_zoom_scale
                panel1_center_x = center_x + panel1_zoom_offset_x
                panel1_center_y = center_y + panel1_zoom_offset_y
                
                panel1_bounds = [
                    panel1_center_x - panel1_width / 2,
                    panel1_center_y - panel1_height / 2,
                    panel1_center_x + panel1_width / 2,
                    panel1_center_y + panel1_height / 2
                ]
                
                # Panel 2 bounds (with zoom offset and scale)
                panel2_zoom_offset_x = panel2_config.get('zoom_offset_x', 0.0) * x_range / 2
                panel2_zoom_offset_y = panel2_config.get('zoom_offset_y', -0.3) * y_range / 2
                panel2_zoom_scale = panel2_config.get('zoom_scale', 0.6)
                
                panel2_width = x_range * panel2_zoom_scale
                panel2_height = y_range * panel2_zoom_scale
                panel2_center_x = center_x + panel2_zoom_offset_x
                panel2_center_y = center_y + panel2_zoom_offset_y
                
                panel2_bounds = [
                    panel2_center_x - panel2_width / 2,
                    panel2_center_y - panel2_height / 2,
                    panel2_center_x + panel2_width / 2,
                    panel2_center_y + panel2_height / 2
                ]
                
                # Process each panel
                for panel_idx, (ax_panel, panel_bounds) in enumerate([(ax_map[0], panel1_bounds), (ax_map[1], panel2_bounds)]):
                    # Clear panel
                    ax_panel.clear()
                    
                    # Convert panel bounds to Web Mercator if needed
                    if fixed_bounds_wm is not None:
                        bounds_geom = box(panel_bounds[0], panel_bounds[1], panel_bounds[2], panel_bounds[3])
                        bounds_gdf = gpd.GeoDataFrame(geometry=[bounds_geom], crs='EPSG:4326')
                        panel_bounds_wm = bounds_gdf.to_crs(epsg=3857).total_bounds
                        
                        ax_panel.set_xlim(panel_bounds_wm[0], panel_bounds_wm[2])
                        ax_panel.set_ylim(panel_bounds_wm[1], panel_bounds_wm[3])
                        
                        # Add background map
                        try:
                            ctx.add_basemap(ax_panel, crs='EPSG:3857', source=ctx.providers.Esri.WorldShadedRelief, alpha=1, attribution='')
                        except:
                            try:
                                ctx.add_basemap(ax_panel, crs='EPSG:3857', source=ctx.providers.Esri.WorldTerrain, alpha=1, attribution='')
                            except:
                                try:
                                    ctx.add_basemap(ax_panel, crs='EPSG:3857', source=ctx.providers.OpenTopoMap, alpha=1, attribution='')
                                except:
                                    print(f"Warning: Could not add background map for panel {panel_idx+1}, frame {frame_idx}")
                        
                        # Plot ice extent within panel bounds
                        if not gdf.empty:
                            # Clip ice extent to panel bounds
                            panel_box = box(panel_bounds[0], panel_bounds[1], panel_bounds[2], panel_bounds[3])
                            gdf_clipped = gdf.clip(panel_box)
                            if not gdf_clipped.empty:
                                gdf_clipped_wm = gdf_clipped.to_crs(epsg=3857)
                                gdf_clipped_wm.plot(ax=ax_panel, 
                                                  color=ANIMATION_CONFIG['animation_colors']['ice_interior'], 
                                                  edgecolor=ANIMATION_CONFIG['animation_colors']['ice_rim'], 
                                                  alpha=0.8, linewidth=0.5)
                    else:
                        # Fallback to original coordinate system
                        ax_panel.set_xlim(panel_bounds[0], panel_bounds[2])
                        ax_panel.set_ylim(panel_bounds[1], panel_bounds[3])
                        if not gdf.empty:
                            panel_box = box(panel_bounds[0], panel_bounds[1], panel_bounds[2], panel_bounds[3])
                            gdf_clipped = gdf.clip(panel_box)
                            if not gdf_clipped.empty:
                                gdf_clipped.plot(ax=ax_panel, 
                                               color=ANIMATION_CONFIG['animation_colors']['ice_interior'], 
                                               edgecolor=ANIMATION_CONFIG['animation_colors']['ice_rim'], 
                                               alpha=0.8, linewidth=0.5)
                    
                    ax_panel.set_xticks([])
                    ax_panel.set_yticks([])
                    # Don't set aspect here - it's already set during panel creation
                    
                    # Add north arrow to each panel
                    add_north_arrow(ax_panel, x=0.9, y=0.9)
                
                # Add year label to first panel
                year_config = ANIMATION_CONFIG['year_label']
                pos_config = year_config['position']
                style_config = year_config['style']
                
                ax_map[0].text(pos_config['x'], pos_config['y'], f'Year: {year:,}', 
                           transform=ax_map[0].transAxes, 
                           fontsize=style_config['fontsize'], 
                           fontweight=style_config['fontweight'],
                           color=style_config['color'],
                           bbox=dict(boxstyle=style_config['box_style'], 
                                    facecolor=style_config['background_color'], 
                                    alpha=style_config['background_alpha']),
                           horizontalalignment=pos_config['ha'],
                           verticalalignment=pos_config['va'])
                           
            else:
                # Handle single-panel mode (original logic)
                # Clear map panel
                ax_map.clear()
                
                # Use fixed bounds in Web Mercator
                if fixed_bounds_wm is not None:
                    ax_map.set_xlim(fixed_bounds_wm[0], fixed_bounds_wm[2])
                    ax_map.set_ylim(fixed_bounds_wm[1], fixed_bounds_wm[3])
                    
                    # Add background map with fixed bounds (no attribution)
                    try:
                        ctx.add_basemap(ax_map, crs='EPSG:3857', source=ctx.providers.Esri.WorldShadedRelief, alpha=1, attribution='')
                    except:
                        # Fallback to terrain map if WorldShadedRelief fails
                        try:
                            ctx.add_basemap(ax_map, crs='EPSG:3857', source=ctx.providers.Esri.WorldTerrain, alpha=1, attribution='')
                        except:
                            # Final fallback to OpenTopoMap
                            try:
                                ctx.add_basemap(ax_map, crs='EPSG:3857', source=ctx.providers.OpenTopoMap, alpha=1, attribution='')
                            except:
                                print(f"Warning: Could not add background map for frame {frame_idx}")
                    
                    # Reproject ice extent to Web Mercator for plotting
                    if not gdf.empty:
                        gdf_web_mercator = gdf.to_crs(epsg=3857)
                        gdf_web_mercator.plot(ax=ax_map, color=ANIMATION_CONFIG['animation_colors']['ice_interior'], edgecolor=ANIMATION_CONFIG['animation_colors']['ice_rim'], alpha=0.8, linewidth=0.5)
                else:
                    # Fallback to original bounds if fixed bounds not available
                    ax_map.set_xlim(map_bounds[0], map_bounds[2])
                    ax_map.set_ylim(map_bounds[1], map_bounds[3])
                    if not gdf.empty:
                        gdf.plot(ax=ax_map, color=ANIMATION_CONFIG['animation_colors']['ice_interior'], edgecolor=ANIMATION_CONFIG['animation_colors']['ice_rim'], alpha=0.8, linewidth=0.5)
                
                ax_map.set_xticks([])
                ax_map.set_yticks([])
                
                # Add year display to map panel using config settings
                year_config = ANIMATION_CONFIG['year_label']
                pos_config = year_config['position']
                style_config = year_config['style']
                
                ax_map.text(pos_config['x'], pos_config['y'], f'Year: {year:,}', 
                           transform=ax_map.transAxes, 
                           fontsize=style_config['fontsize'], 
                           fontweight=style_config['fontweight'],
                           color=style_config['color'],
                           bbox=dict(boxstyle=style_config['box_style'], 
                                    facecolor=style_config['background_color'], 
                                    alpha=style_config['background_alpha']),
                           horizontalalignment=pos_config['ha'],
                           verticalalignment=pos_config['va'])
                
                # Add north arrow to map
                add_north_arrow(ax_map)
                ax_map.set_aspect('equal')
            
            # Update time tracker line in extent plot
            if ax_extent is not None and extent_stats is not None:
                # Update vertical line position to current year
                y_min, y_max = ax_extent.get_ylim()
                time_tracker_line.set_data([year, year], [y_min, y_max])
            
        except Exception as e:
            print(f"Warning: Could not process frame {frame_idx} (timestep {timestep}): {e}")
            # Show empty frame with error message
            if dual_panel_enabled:
                for ax_panel in ax_map:
                    ax_panel.text(0.5, 0.5, f'Error loading timestep {timestep}', 
                                 transform=ax_panel.transAxes, ha='center', va='center',
                                 fontsize=12, color='red')
            else:
                ax_map.text(0.5, 0.5, f'Error loading timestep {timestep}', 
                           transform=ax_map.transAxes, ha='center', va='center',
                           fontsize=12, color='red')
    
    # Create animation
    print(f"Creating animation at {fps} FPS with resolution {resolution}...")
    anim = animation.FuncAnimation(fig, animate_frame, frames=len(shapefiles), 
                                 interval=1000//fps, repeat=True, blit=False)
    
    # Save animation with broadcast specifications
    print(f"Saving animation to: {output_file}")
    file_ext = output_file.lower().split('.')[-1]
    
    # Video codec and bitrate settings for broadcast quality
    if file_ext in ['mp4', 'mpg', 'mpeg']:
        # H.264 codec for MP4, MPEG-2 for MPG
        codec = 'h264' if file_ext == 'mp4' else 'mpeg2video'
        # Calculate bitrate to stay under 2GB limit for non-test mode
        if test_mode:
            # Test mode: use higher quality since it's shorter
            bitrate = min(8000, max(4000, len(shapefiles) * 300))
        else:
            # Production mode: calculate bitrate to stay under 2GB
            # 2GB = 2,000,000 KB, duration = frames/fps seconds
            duration_seconds = len(shapefiles) / fps
            max_bitrate_kbps = (2000000 * 8) / duration_seconds  # Convert KB to bits per second
            bitrate = min(8000, max(2000, int(max_bitrate_kbps)))  # Cap between 2-8 Mbps
            print(f"Calculated bitrate: {bitrate} kbps for {duration_seconds:.1f}s duration to stay under 2GB")
        
        # Use higher quality encoding settings for better visual quality
        if test_mode:
            # Test mode: prioritize quality over file size
            extra_args = ['-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'slow']
        else:
            # Production mode: balance quality and file size
            extra_args = ['-pix_fmt', 'yuv420p', '-crf', '23', '-preset', 'medium']
        
        anim.save(output_file, writer='ffmpeg', fps=fps, dpi=dpi, 
                 codec=codec, bitrate=bitrate, extra_args=extra_args)
                 
    elif file_ext == 'flv':
        # Flash Video format
        anim.save(output_file, writer='ffmpeg', fps=fps, dpi=dpi,
                 codec='flv', bitrate=3000,
                 extra_args=['-pix_fmt', 'yuv420p'])
                 
    else:
        # Default to MP4 H.264
        if not output_file.endswith('.mp4'):
            output_file += '.mp4'
        # Use adaptive settings for default case
        if test_mode:
            bitrate = 6000
            extra_args = ['-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'slow']
        else:
            duration_seconds = len(shapefiles) / fps
            max_bitrate_kbps = (2000000 * 8) / duration_seconds
            bitrate = min(6000, max(2000, int(max_bitrate_kbps)))
            extra_args = ['-pix_fmt', 'yuv420p', '-crf', '23', '-preset', 'medium']
            print(f"Default case - calculated bitrate: {bitrate} kbps for {duration_seconds:.1f}s duration")
        
        anim.save(output_file, writer='ffmpeg', fps=fps, dpi=dpi,
                 codec='h264', bitrate=bitrate, extra_args=extra_args)
    
    plt.close()
    print(f"Animation saved successfully: {output_file}")

def main():
    parser = argparse.ArgumentParser(description='Animate ice extent time series from shapefiles with broadcast specifications')
    parser.add_argument('-i', '--input', 
                       help='Input folder containing ICE*.shp files (default: use config setting)')
    parser.add_argument('-o', '--output', required=True,
                       help='Output animation file (.mp4, .mpg, .flv)')
    parser.add_argument('--fps', type=int, default=25,
                       help='Frames per second (default: 25 for broadcast standard)')
    parser.add_argument('--resolution', default='1024x576',
                       choices=['720x576', '1024x576', '768x576'],
                       help='Video resolution (default: 1024x576 for 16:9 square pixel)')
    parser.add_argument('--aspect-ratio', default='16:9',
                       choices=['16:9', '4:3'],
                       help='Aspect ratio (default: 16:9)')
    parser.add_argument('--max-extent-year', type=int, default=-27200,
                       help='Year of maximum ice extent for constant frame size (default: -27200)')
    parser.add_argument('--test', action='store_true',
                       help='Test mode: animate only 80 ka to 70 ka time range')
    
    args = parser.parse_args()
    
    # Use input from argument or config
    if args.input:
        input_folder = args.input
    else:
        input_folder = Path(ANIMATION_CONFIG['shapefile_input_folder']).expanduser()
        print(f"Using input folder from config: {input_folder}")
    
    # Validate input folder
    if not os.path.exists(input_folder):
        print(f"Error: Input folder does not exist: {input_folder}")
        sys.exit(1)
    
    # Validate resolution for aspect ratio
    if args.aspect_ratio == '16:9' and args.resolution not in ['720x576', '1024x576']:
        print("Warning: For 16:9 aspect ratio, recommended resolutions are 720x576 or 1024x576")
    elif args.aspect_ratio == '4:3' and args.resolution not in ['720x576', '768x576']:
        print("Warning: For 4:3 aspect ratio, recommended resolutions are 720x576 or 768x576")
    
    # Create output directory if needed
    output_dir = os.path.dirname(args.output)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    print(f"Animation specifications:")
    print(f"  Resolution: {args.resolution}")
    print(f"  Aspect ratio: {args.aspect_ratio}")
    print(f"  Frame rate: {args.fps} FPS")
    print(f"  Output format: {args.output.split('.')[-1].upper()}")
    print(f"  Timeline: Oldest → Newest (ending at year 2000)")
    print(f"  Max extent year: {args.max_extent_year} (for constant frame size)")
    
    try:
        create_animation(input_folder, args.output, args.fps, args.resolution, args.aspect_ratio, args.max_extent_year, args.test)
    except Exception as e:
        print(f"Error creating animation: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
