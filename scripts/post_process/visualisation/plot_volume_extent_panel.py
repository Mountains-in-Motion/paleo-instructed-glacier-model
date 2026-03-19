#!/usr/bin/env python3
"""
This script creates a 4-panel plot of the top N simulations from a single location/ensemble. 
Panel layout: top-left=extent (no climate), top-right=volume (no climate), 
              bottom-left=temperature only, bottom-right=precipitation only.
"""

import os
import glob
import re
import pandas as pd
import seaborn as sns
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

# CONFIG = {
#    'validation_data_path': '../../validation/south_central_andes_500m_v3_full_calibration_2_fix_calibration_rankings/south_central_andes_500m_v3_full_calibration_2_fix_calibration_parameters_ranked.csv',
#    'simulation_ensemble_path': '~/external/saga_results/south_central_andes_500m_v3_full_calibration_ensemble/',
#    'location_name': 'South Central Andes',
#    'output_filename': 'south_central_andes_4_panel_extent_volume_climate.png',
#    'panel_orientation': 'vertical',  # 'normal' or 'vertical'
#    'figure_size': (7, 10.5), #15, 8 for vertical
#    'dpi': 300,
#    'font_size': 12, 
#    'font_type': "Ubuntu Sans", 
#    'top_N': 8, # number of top ranked sims to include (should match the heatmap figure)
#    'start_year': -130_000,
#    'end_year': 2_000,
#    'validation': {
#          'lgm_year': -27200,  # LGM time (adjustable)
#          'pd_year': 2000,     # Present day time
#          'lgm_area': 4045.8,    # Validation LGM area in km²
#          'pd_area': 329.5 ,     # Validation PD area in km²
#          'pd_volume': 47.3,   # Validation PD volume in km³
#         'marker_style': {
#             'marker': '+',
#             'size': 600,
#             'color': '#cb3737',
#             'linewidth': 3
#        },
#        'annotation_offsets': {
#            'lgm_area': {'x': 15, 'y': 10, 'ha': 'left'},  # Horizontal and vertical offset in points
#            'pd_area': {'x': -15, 'y': -5, 'ha': 'right'},
#            'pd_volume': {'x': -5, 'y': 15, 'ha': 'right'}
#        }
#    },
#

# CONFIG = {
#    'validation_data_path': '../../validation/mount_kenya_and_kilimanjaro_500m_with_original_paf_calibration_rankings/mount_kenya_and_kilimanjaro_500m_with_original_paf_calibration_parameters_ranked.csv',
#    'simulation_ensemble_path': '~/external/saga_results/mount_kenya_and_kilimanjaro_500m_full_calibration_ensemble/',
#    'location_name': 'Mount Kenya and Kilimanjaro',
#    'output_filename': 'kenya_kilimanjaro_4panel_extent_volume_climate.png',
#    'panel_orientation': 'vertical',  # 'normal' or 'vertical'
#    'figure_size': (7, 10.5), #7, 10.5 for vertical
#    'dpi': 300,
#    'font_size': 12, 
#    'font_type': "Ubuntu Sans", 
#    'top_N': 20, # number of top ranked sims to include (should match the heatmap figure)
#    'start_year': -130_000,
#    'end_year': 2_000,
#    'validation': {
#        'lgm_year': -22400,  # LGM time (adjustable)
#        'pd_year': 2000,     # Present day time
#        'lgm_area': 419.7,    # Validation LGM area in km²
#        'pd_area': 129.2,     # Validation PD area in km²
#        'pd_volume': 8.9,   # Validation PD volume in km³
#        'marker_style': {
#            'marker': '+',
#            'size': 600,
#            'color': '#cb3737',
#            'linewidth': 3
#        },
#        'annotation_offsets': {
#            'lgm_area': {'x': 15, 'y': -4, 'ha': 'left'},  # Horizontal and vertical offset in points
#            'pd_area': {'x': -5, 'y': -23, 'ha': 'right'},
#            'pd_volume': {'x': -5, 'y': -20, 'ha': 'right'}
#        }
#    },


# CONFIG = {
#    'validation_data_path': '../../validation/pyrenees_500m_expanded_2_calibration_rankings/pyrenees_500m_expanded_2_calibration_parameters_ranked.csv',
#    'simulation_ensemble_path': '~/external/saga_results/pyrenees_500m_full_calibration_ensemble/',
#    'location_name': 'Pyrenees',
#    'output_filename': 'pyrenees_4_panel_extent_volume_climate.png',
#    'panel_orientation': 'normal',  # 'normal' or 'vertical'
#    'figure_size': (15,5), #15, 8 for vertical
#    'dpi': 300,
#    'font_size': 12, 
#    'font_type': 'Ubuntu Sans',
#    'top_N': 8, # number of top ranked sims to include (should match the heatmap figure)
#    'start_year': -130_000,
#    'end_year': 2_000,
#    'validation': {
#        'lgm_year': -27200,  # LGM time (adjustable)
#        'pd_year': 2000,     # Present day time
#        'lgm_area': 8302.2,    # Validation LGM area in km²
#        'pd_area': 3.0,     # Validation PD area in km²
#        'pd_volume': 0.06,   # Validation PD volume in km³
#        'marker_style': {
#            'marker': '+',
#            'size': 600,
#            'color': '#cb3737',
#            'linewidth': 3
#        },
#        'annotation_offsets': {
#            'lgm_area': {'x': 8, 'y': 15, 'ha': 'left'},  # Horizontal and vertical offset in points
#            'pd_area': {'x': -12, 'y': 12, 'ha': 'right'},
#            'pd_volume': {'x': -12, 'y': 12, 'ha': 'right'}
#        }
#    },
#
# CONFIG = {
#    'validation_data_path': '../../validation/albertine_rift_ruwenzori_500m_full_calibration_rankings/albertine_rift_ruwenzori_500m_full_calibration_parameters_ranked.csv',
#    'simulation_ensemble_path': '~/external/saga_results/ruwenzori_500m_full_calibration_ensemble/',
#    'location_name': 'Sierra Nevada (USA)',
#    'output_filename': 'ruwenzori_4_panel_extent_volume_climate.png',
#    'panel_orientation': 'vertical',  # 'normal' or 'vertical'
#    'figure_size': (7, 10.5), #15, 8 for vertical
#    'dpi': 300,
#    'font_size': 12, 
#    'font_type': 'Ubuntu Sans',
#    'top_N': 8, # number of top ranked sims to include (should match the heatmap figure)
#    'start_year': -130_000,
#    'end_year': 2_000,
#    'validation': {
#        'lgm_year': -27200,  # LGM time (adjustable)
#        'pd_year': 2000,     # Present day time
#        'lgm_area': 378.3,    # Validation LGM area in km²
#        'pd_area': 1.1,     # Validation PD area in km²
#        'pd_volume': 0.02,   # Validation PD volume in km³
#        'marker_style': {
#            'marker': '+',
#            'size': 600,
#            'color': '#cb3737',
#            'linewidth': 3
#        },
#        'annotation_offsets': {
#            'lgm_area': {'x': 30, 'y': -4, 'ha': 'left'},  # Horizontal and vertical offset in points
#            'pd_area': {'x': -15, 'y': -5, 'ha': 'right'},
#            'pd_volume': {'x': -15, 'y': -10, 'ha': 'right'}
#        }
#    },

# CONFIG = {
#    'validation_data_path': '../../validation/sierra_nevada_500m_calibration_rankings/sierra_nevada_500m_calibration_parameters_ranked.csv',
#    'simulation_ensemble_path': '~/external/saga_results/sierra_nevada_500m_full_calibration_ensemble/',
#    'location_name': 'Sierra Nevada (USA)',
#    'output_filename': 'sierra_nevada_4_panel_extent_volume_climate.png',
#    'panel_orientation': 'vertical',  # 'normal' or 'vertical'
#    'figure_size': (7, 10.5), #15, 8 for vertical
#    'dpi': 300,
#    'font_size': 12, 
#    'font_type': 'Ubuntu Sans',
#    'top_N': 8, # number of top ranked sims to include (should match the heatmap figure)
#    'start_year': -130_000,
#    'end_year': 2_000,
#    'validation': {
#        'lgm_year': -27200,  # LGM time (adjustable)
#        'pd_year': 2000,     # Present day time
#        'lgm_area': 15579.0,    # Validation LGM area in km²
#        'pd_area': 35.2,     # Validation PD area in km²
#        'pd_volume': 0.43,   # Validation PD volume in km³
#        'marker_style': {
#            'marker': '+',
#            'size': 600,
#            'color': '#cb3737',
#            'linewidth': 3
#        },
#        'annotation_offsets': {
#            'lgm_area': {'x': 23, 'y': -4, 'ha': 'left'},  # Horizontal and vertical offset in points
#            'pd_area': {'x': -5, 'y': 5, 'ha': 'right'},
#            'pd_volume': {'x': -5, 'y': 5, 'ha': 'right'}
#        }
#    },



# CONFIG = {
#     'validation_data_path': '../../validation/caucasus_500m_full_test_expanded_2_calibration_rankings/caucasus_500m_full_test_expanded_2_calibration_parameters_ranked.csv',
#     'simulation_ensemble_path': '~/external/saga_results/caucasus_500_full_calibration/caucasus_500m_full_calibration_ensemble/caucasus_500m_full_calibration_ensemble/',
#     'location_name': 'The Greater Caucasus',
#     'output_filename': 'caucasus_4_panel_extent_volume_climate.png',
#     'panel_orientation': 'normal',  # 'normal' or 'vertical'
#     'figure_size': (15, 5), #15, 8 for vertical
#     'dpi': 300,
#     'font_size': 12, 
#     'font_type': 'Ubuntu Sans',
#     'top_N': 8, # number of top ranked sims to include (should match the heatmap figure)
#     'start_year': -130_000,
#     'end_year': 2000,
#     'validation': {
#         'lgm_year': -27200,  # LGM time (adjustable)
#         'pd_year': 2000,     # Present day time
#         'lgm_area': 11190.7,    # Validation LGM area in km²
#         'pd_area': 1255.7,     # Validation PD area in km²
#         'pd_volume': 50.73,   # Validation PD volume in km³
#         'marker_style': {
#             'marker': '+',
#             'size': 600,
#             'color': '#cb3737',
#             'linewidth': 3
#         },
#         'annotation_offsets': {
#             'lgm_area': {'x': 45, 'y': -5, 'ha': 'left'},  # Horizontal and vertical offset in points
#             'pd_area': {'x': -12, 'y': -12, 'ha': 'right'},
#             'pd_volume': {'x': -12, 'y': -10, 'ha': 'right'}
#         }
#     },


# CONFIG = {
#     'validation_data_path': '../../validation/alps_500m_full_added_sims_calibration_rankings/alps_500m_full_added_sims_calibration_parameters_ranked.csv',
#     'simulation_ensemble_path': '~/external/saga_results/alps_500m_full_calibration_ensemble/',
#     'location_name': 'The European Alps',
#     'output_filename': 'alps_4_panel_extent_volume_climate.png',
#     'panel_orientation': 'normal',  # 'normal' or 'vertical'
#     'figure_size': (15, 5), #15, 8 for vertical
#     'dpi': 300,
#     'font_size': 12, 
#     'font_type': 'Ubuntu Sans',
#     'top_N': 8, # number of top ranked sims to include (should match the heatmap figure)
#     'start_year': -130_000,
#     'end_year': 2000,
#     'validation': {
#         'lgm_year': -26500,  # LGM time (adjustable)
#         'lgm_area': 129790.5,    # Validation LGM area in km²
#         'pd_year': 2000,     # Present day time
#         'pd_area': 2088.2,     # Validation PD area in km²
#         'pd_volume': 102.96,   # Validation PD volume in km³
#         'marker_style': {
#             'marker': '+',
#             'size': 600,
#             'color': '#cb3737',
#             'linewidth': 3
#         },
#         'annotation_offsets': {
#             'lgm_area': {'x': 8, 'y': 11, 'ha': 'left'},  # Horizontal and vertical offset in points
#             'pd_area': {'x': -5, 'y': 11, 'ha': 'right'},
#             'pd_volume': {'x': -5, 'y': 11, 'ha': 'right'}
#         }
#    },

# CONFIG = {
#    'validation_data_path': '../../validation/east_and_merida_500m_full_calibration_rankings/east_and_merida_500m_full_calibration_parameters_ranked.csv',
#    'simulation_ensemble_path': '~/external/saga_results/eastern_cord_and_merida_500m_full_calibration_ensemble/',
#    'location_name': 'Eastern Cordillera and Cordillera Merida',
#    'output_filename': 'east_and_merida_4_panel_extent_volume_climate.png',
#    'panel_orientation': 'vertical',  # 'normal' or 'vertical'
#    'figure_size': (7, 10.5), #15, 8 for vertical
#    'dpi': 300,
#    'font_size': 12, 
#    'font_type': "Ubuntu Sans", 
#    'top_N': 8, # number of top ranked sims to include (should match the heatmap figure)
#    'start_year': -130_000,
#    'end_year': 2_000,
#    'validation': {
#          'lgm_year': -27200,  # LGM time (adjustable)
#          'pd_year': 2000,     # Present day time
#          'lgm_area': 19769.5,    # Validation LGM area in km²
#          'pd_area': 30.5 ,     # Validation PD area in km²
#          'pd_volume': 2.03,   # Validation PD volume in km³
#         'marker_style': {
#             'marker': '+',
#             'size': 600,
#             'color': '#cb3737',
#             'linewidth': 3
#        },
#        'annotation_offsets': {
#            'lgm_area': {'x': 15, 'y': 1, 'ha': 'left'},  # Horizontal and vertical offset in points
#            'pd_area': {'x': -15, 'y': 7, 'ha': 'right'},
#            'pd_volume': {'x': -5, 'y': 10, 'ha': 'right'}
#        }
#    },


# CONFIG = {
#    'validation_data_path': '../../validation/northern_andes_santa_marta_calibration_rankings/northern_andes_santa_marta_calibration_parameters_ranked.csv',
#    'simulation_ensemble_path': '~/external/saga_results/santa_marta_500m_full_calibration_ensemble/',
#    'location_name': 'Santa Marta',
#    'output_filename': 'santa_marta_4_panel_extent_volume_climate.png',
#    'panel_orientation': 'vertical',  # 'normal' or 'vertical'  ## This one could also work as normal...
#    'figure_size': (7, 10.5), #15, 8 for vertical
#    'dpi': 300,
#    'font_size': 12, 
#    'font_type': "Ubuntu Sans", 
#    'top_N': 8, # number of top ranked sims to include (should match the heatmap figure)
#    'start_year': -130_000,
#    'end_year': 2_000,
#    'validation': {
#          'lgm_year': -27200,  # LGM time (adjustable)
#          'pd_year': 2000,     # Present day time
#          'lgm_area': 1226.0,    # Validation LGM area in km²
#          'pd_area': 166.0 ,     # Validation PD area in km²
#          'pd_volume': 14.83,   # Validation PD volume in km³
#         'marker_style': {
#             'marker': '+',
#             'size': 600,
#             'color': '#cb3737',
#             'linewidth': 3
#        },
#        'annotation_offsets': {
#            'lgm_area': {'x': 30, 'y': 0, 'ha': 'left'},  # Horizontal and vertical offset in points
#            'pd_area': {'x': -15, 'y': -15, 'ha': 'right'},
#            'pd_volume': {'x': -10, 'y': -13, 'ha': 'right'}
#        }
#    },


CONFIG = {
    'validation_data_path': '../../validation/northern_andes_wc_cordillera_calibration_rankings/northern_andes_wc_cordillera_calibration_parameters_ranked.csv',
   'simulation_ensemble_path': '~/external/saga_results/west_central_cordilleras_500m_full_calibration_ensemble/',
   'location_name': 'West and Central Cordillera',
   'output_filename': 'west_and_central_4_panel_extent_volume_climate.png',
   'panel_orientation': 'vertical',  # 'normal' or 'vertical'  ## This one could also work as normal...
   'figure_size': (7, 10.5), #15, 8 for vertical
   'dpi': 300,
   'font_size': 12, 
   'font_type': "Ubuntu Sans", 
   'top_N': 8, # number of top ranked sims to include (should match the heatmap figure)
   'start_year': -130_000,
   'end_year': 2_000,
   'validation': {
         'lgm_year': -27200,  # LGM time (adjustable)
         'pd_year': 2000,     # Present day time
         'lgm_area': 7867.7,    # Validation LGM area in km²
         'pd_area': 24.2 ,     # Validation PD area in km²
         'pd_volume': 2.21,   # Validation PD volume in km³
        'marker_style': {
            'marker': '+',
            'size': 600,
            'color': '#cb3737',
            'linewidth': 3
       },
       'annotation_offsets': {
           'lgm_area': {'x': 30, 'y': 0, 'ha': 'left'},  # Horizontal and vertical offset in points
           'pd_area': {'x': -15, 'y': -10.5, 'ha': 'right'},
           'pd_volume': {'x': -10, 'y': -10.5, 'ha': 'right'}
       }
   },


# CONFIG = { 
#    'validation_data_path': '../../validation/northern_andes_ecuadorian_cordilleras_new_validation_method_calibration_rankings/northern_andes_ecuadorian_cordilleras_new_validation_method_calibration_parameters_ranked.csv',
#    'simulation_ensemble_path': '~/external/saga_results/ecuadorian_cordilleras_500m_full_calibration_ensemble/',
#    'location_name': 'Ecuadorian Cordillera',
#    'output_filename': 'ecuadorian_cordillera_4_panel_extent_volume_climate.png',
#    'panel_orientation': 'vertical',  # 'normal' or 'vertical'  ## This one could also work as normal...
#    'figure_size': (7, 10.5), #15, 8 for vertical
#    'dpi': 300,
#    'font_size': 12, 
#    'font_type': "Ubuntu Sans", 
#    'top_N': 8, # number of top ranked sims to include (should match the heatmap figure)
#    'start_year': -130_000,
#    'end_year': 2_000,
#    'validation': {
#          'lgm_year': -27200,  # LGM time (adjustable)
#          'pd_year': 2000,     # Present day time
#          'lgm_area': 9354.2,    # Validation LGM area in km²
#          'pd_area': 92.0 ,     # Validation PD area in km²
#          'pd_volume': 3.90,   # Validation PD volume in km³
#         'marker_style': {
#             'marker': '+',
#             'size': 600,
#             'color': '#cb3737',
#             'linewidth': 3
#        },
#        'annotation_offsets': {
#            'lgm_area': {'x': 30, 'y': 0, 'ha': 'left'},  # Horizontal and vertical offset in points
#            'pd_area': {'x': -15, 'y': -11.5, 'ha': 'right'},
#            'pd_volume': {'x': -10, 'y': 5, 'ha': 'right'}
#        }
#    },


# CONFIG = { 
#    'validation_data_path': '../../validation/north_central_andes_v2_full_ensemble_calibration_rankings/north_central_andes_v2_full_ensemble_calibration_parameters_ranked.csv',
#    'simulation_ensemble_path': '~/external/saga_results/north_central_andes_500m_v2_full_calibration_ensemble/',
#    'location_name': 'North Central Andes',
#    'output_filename': 'north_central_andes_4_panel_extent_volume_climate.png',
#    'panel_orientation': 'vertical',  # 'normal' or 'vertical'  ## This one could also work as normal...
#    'figure_size': (7, 10.5), #15, 8 for vertical
#    'dpi': 300,
#    'font_size': 12, 
#    'font_type': "Ubuntu Sans", 
#    'top_N': 8, # number of top ranked sims to include (should match the heatmap figure)
#    'start_year': -130_000,
#    'end_year': 2_000,
#    'validation': {
#          'lgm_year': -27200,  # LGM time (adjustable)
#          'pd_year': 2000,     # Present day time
#          'lgm_area': 34810.0,    # Validation LGM area in km²
#          'pd_area': 931.0 ,     # Validation PD area in km²
#          'pd_volume': 101.22,   # Validation PD volume in km³
#         'marker_style': {
#             'marker': '+',
#             'size': 600,
#             'color': '#cb3737',
#             'linewidth': 3
#        },
#        'annotation_offsets': {
#            'lgm_area': {'x': 30, 'y': 0, 'ha': 'left'},  # Horizontal and vertical offset in points
#            'pd_area': {'x': -15, 'y': -11.5, 'ha': 'right'},
#            'pd_volume': {'x': -8, 'y': 10, 'ha': 'right'}
#        }
#    },

# CONFIG = { 
#    'validation_data_path': '../../validation/centre_central_andes_v3_full_ensemble_calibration_rankings/centre_central_andes_v3_full_ensemble_calibration_parameters_ranked.csv',
#    'simulation_ensemble_path': '~/external/saga_results/centre_central_andes_500m_v3_full_calibration_ensemble/',
#    'location_name': 'Centre Central Andes',
#    'output_filename': 'centre_central_andes_4_panel_extent_volume_climate.png',
#    'panel_orientation': 'vertical',  # 'normal' or 'vertical'  ## This one could also work as normal...
#    'figure_size': (7, 10.5), #15, 8 for vertical
#    'dpi': 300,
#    'font_size': 12, 
#    'font_type': "Ubuntu Sans", 
#    'top_N': 8, # number of top ranked sims to include (should match the heatmap figure)
#    'start_year': -130_000,
#    'end_year': 2_000,
#    'validation': {
#          'lgm_year': -27200,  # LGM time (adjustable)
#          'pd_year': 2000,     # Present day time
#          'lgm_area': 50624.7,    # Validation LGM area in km²
#          'pd_area': 4343.2 ,     # Validation PD area in km²
#          'pd_volume': 461.71,   # Validation PD volume in km³
#         'marker_style': {
#             'marker': '+',
#             'size': 600,
#             'color': '#cb3737',
#             'linewidth': 3
#        },
#        'annotation_offsets': {
#            'lgm_area': {'x': 30, 'y': 0, 'ha': 'left'},  # Horizontal and vertical offset in points
#            'pd_area': {'x': -15, 'y': -13.5, 'ha': 'right'},
#            'pd_volume': {'x': -8, 'y': -13, 'ha': 'right'}
#        }
#    },

# CONFIG = { 
#    'validation_data_path': '../../validation/semien_mountains_500m_full_test_2_calibration_rankings/semien_mountains_500m_full_test_2_calibration_parameters_ranked.csv',
#    'simulation_ensemble_path': '~/external/saga_results/semien_mountains_500m_full_calibration_ensemble',
#    'location_name': 'Semien Mountains',
#    'output_filename': 'semien_mountains_4_panel_extent_volume_climate.png',
#    'panel_orientation': 'vertical',  # 'normal' or 'vertical'  ## This one could also work as normal...
#    'figure_size': (7, 10.5), #15, 8 for vertical
#    'dpi': 300,
#    'font_size': 12, 
#    'font_type': "Ubuntu Sans", 
#    'top_N': 8, # number of top ranked sims to include (should match the heatmap figure)
#    'start_year': -130_000,
#    'end_year': 2_000,
#    'validation': {
#          'lgm_year': -27200,  # LGM time (adjustable)
#          'pd_year': 2000,     # Present day time
#          'lgm_area': 35.7,    # Validation LGM area in km²
#          'pd_area': 0.0 ,     # Validation PD area in km²
#          'pd_volume': 0.00,   # Validation PD volume in km³
#         'marker_style': {
#             'marker': '+',
#             'size': 600,
#             'color': '#cb3737',
#             'linewidth': 3
#        },
#        'annotation_offsets': {
#            'lgm_area': {'x': 20, 'y': 0, 'ha': 'left'},  # Horizontal and vertical offset in points
#            'pd_area': {'x': -15, 'y': 4, 'ha': 'right'},
#            'pd_volume': {'x': -15, 'y': 4, 'ha': 'right'}
#        }
#    },

# CONFIG = { 
#    'validation_data_path': '../../validation/bale_mountains_500m_full_calibration_rankings/bale_mountains_500m_full_calibration_parameters_ranked.csv',
#    'simulation_ensemble_path': '~/external/saga_results/bale_mountains_500m_full_calibration_ensemble/',
#    'location_name': 'Bale Mountains',
#    'output_filename': 'bale_mountains_4_panel_extent_volume_climate.png',
#    'panel_orientation': 'vertical',  # 'normal' or 'vertical'  ## This one could also work as normal...
#    'figure_size': (7, 10.5), #15, 8 for vertical
#    'dpi': 300,
#    'font_size': 12, 
#    'font_type': "Ubuntu Sans", 
#    'top_N': 8, # number of top ranked sims to include (should match the heatmap figure)
#    'start_year': -130_000,
#    'end_year': 2_000,
#    'validation': {
#          'lgm_year': -27200,  # LGM time (adjustable)
#          'pd_year': 2000,     # Present day time
#          'lgm_area': 365.7,    # Validation LGM area in km²
#          'pd_area': 0.0 ,     # Validation PD area in km²
#          'pd_volume': 0.00,   # Validation PD volume in km³
#         'marker_style': {
#             'marker': '+',
#             'size': 600,
#             'color': '#cb3737',
#             'linewidth': 3
#        },
#        'annotation_offsets': {
#            'lgm_area': {'x': 20, 'y': 0, 'ha': 'left'},  # Horizontal and vertical offset in points
#            'pd_area': {'x': -15, 'y': 4, 'ha': 'right'},
#            'pd_volume': {'x': -15, 'y': 4, 'ha': 'right'}
#        }
#    },

# CONFIG = { 
#     'validation_data_path': '../../validation/ahmar_mountains_expanded_bounding_500m_full_calibration_rankings/ahmar_mountains_expanded_bounding_500m_full_calibration_parameters_ranked.csv',
#    'simulation_ensemble_path': '~/external/saga_results/ahmar_mountains_expanded_500m_full_calibration_ensemble/',
#    'location_name': 'Arsi Mountains',
#    'output_filename': 'arsi_mountains_4_panel_extent_volume_climate.png',
#    'panel_orientation': 'vertical',  # 'normal' or 'vertical'  ## This one could also work as normal...
#    'figure_size': (7, 10.5), #15, 8 for vertical
#    'dpi': 300,
#    'font_size': 12, 
#    'font_type': "Ubuntu Sans", 
#    'top_N': 8, # number of top ranked sims to include (should match the heatmap figure)
#    'start_year': -130_000,
#    'end_year': 2_000,
#    'validation': {
#          'lgm_year': -27200,  # LGM time (adjustable)
#          'pd_year': 2000,     # Present day time
#          'lgm_area': 104.0,    # Validation LGM area in km²
#          'pd_area': 0.0 ,     # Validation PD area in km²
#          'pd_volume': 0.00,   # Validation PD volume in km³
#         'marker_style': {
#             'marker': '+',
#             'size': 600,
#             'color': '#cb3737',
#             'linewidth': 3
#        },
#        'annotation_offsets': {
#            'lgm_area': {'x': 20, 'y': 0, 'ha': 'left'},  # Horizontal and vertical offset in points
#            'pd_area': {'x': -15, 'y': 4, 'ha': 'right'},
#            'pd_volume': {'x': -15, 'y': 4, 'ha': 'right'}
#        }
#    },

# CONFIG = { 
#     'validation_data_path': '../../validation/mount_elgon_500m_full_calibration_rankings/mount_elgon_500m_full_calibration_parameters_ranked.csv',
#    'simulation_ensemble_path': '~/external/saga_results/mount_elgon_500m_full_calibration_ensemble/',
#    'location_name': 'mount elgon',
#    'output_filename': 'mount_elgon_4_panel_extent_volume_climate.png',
#    'panel_orientation': 'vertical',  # 'normal' or 'vertical'  ## this one could also work as normal...
#    'figure_size': (7, 10.5), #15, 8 for vertical
#    'dpi': 300,
#    'font_size': 12, 
#    'font_type': "ubuntu sans", 
#    'top_n': 8, # number of top ranked sims to include (should match the heatmap figure)
#    'start_year': -130_000,
#    'end_year': 2_000,
#    'validation': {
#          'lgm_year': -27200,  # lgm time (adjustable)
#          'pd_year': 2000,     # present day time
#          'lgm_area': 116.0,    # validation lgm area in km²
#          'pd_area': 0.0 ,     # validation pd area in km²
#          'pd_volume': 0.00,   # validation pd volume in km³
#         'marker_style': {
#             'marker': '+',
#             'size': 600,
#             'color': '#cb3737',
#             'linewidth': 3
#        },
#        'annotation_offsets': {
#            'lgm_area': {'x': 20, 'y': 0, 'ha': 'left'},  # horizontal and vertical offset in points
#            'pd_area': {'x': -15, 'y': 4, 'ha': 'right'},
#            'pd_volume': {'x': -15, 'y': 4, 'ha': 'right'}
#        }
#    },

   'quartile_colors': {
       'extent': {
           # 'outer_range': '#00a8c1',    # Q1 to Q3 (inner quartile range)
           # 'outer_range': '#b616c7',    # Q1 to Q3 (inner quartile range)
           'outer_range': 'lightgrey',    # Q1 to Q3 (inner quartile range)
           # 'outer_range': '#48a683',
           'median_line': '#000000'     # median line
       },
       'volume': {
           # 'outer_range': '#93003a',    # Min-Q1 and Q3-Max (outer ranges)
            'outer_range': '#1fb819',    # Min-Q1 and Q3-Max (outer ranges)
           'outer_range': 'lightgrey',    # Q1 to Q3 (inner quartile range)
           # 'outer_range': '#48a683',
           'median_line': '#000000'     # median line
       },
       'precipitation': {
           # 'outer_range': '#ff8c00',    # Min-Max range for precipitation
           'outer_range': '#931a9b',    # Min-Max range for precipitation
       }
   },
   'transparency': {
       'extent': {
           'outer_range': 1     # Min-Q1 and Q3-Max (more transparent)
       },
       'volume': {
           'outer_range': 1     # Min-Q1 and Q3-Max (more transparent)
       },
       'precipitation': {
           'outer_range': 1     # Min-Max range transparency
       }
   },
   'best_fit_line': {
       'enabled': False,  # Set to True to include best-fit simulation line
       'plots': 'both',  # Options: 'extent', 'volume', 'both'
       'line_style': {
           'color': 'black',
           'linewidth': 2,
           'linestyle': 'dotted',
           'alpha': 0.8,
           'zorder': 5
       },
       'label': 'Best-fit simulation'
   },
   'climate_parameters': {
       'enabled': True,  # Set to True to include climate parameters as overlay lines
       'filename': 'climate_output.csv',  # Name of the climate file
       'lines_to_show': {
           'Domain_Avg_Prec_kg_m_month': {
               'plot': 'precipitation', 
               'color': 'grey',
               'linewidth': 1, 
               'linestyle': '-', 
               'alpha': 1,
               'label': ' Mean precipitation\n range (kg/m²/month)'
           },
           'original_dt': {
               'plot': 'temperature', 
               'color': 'grey',
               'linewidth': 1, 
               'linestyle': '-', 
               'alpha': 0.5,
               'label': 'Original Δ$_T$ (°C)'
           },
           'Delta_Temp_C': {
               'plot': 'temperature', 
               'color': '#cb3737',
               'linewidth': 2, 
               'linestyle': '-', 
               'alpha': 1,
               'label': 'Δ$T$ (°C)'
           }
       },
       'simulation_to_use': 'first'  # Use 'first' to use the top-ranked simulation, or specify a simulation number
   }
}

SHOW_LEGENDS = False
SHOW_GRIDS = False

# Tick configuration
TICK_CONFIG = {
    'x_axis_ticks': 8,  # Number of ticks on x-axis for all panels
    'y_axis_ticks': 4   # Number of ticks on y-axis for all panels
}

# Validation marker configuration
VALIDATION_MARKER_CONFIG = {
    'show_white_outline': False,  # Set to False to disable white outline completely
    'white_outline_multiplier': 1.7,  # How much larger the white outline should be (1.5 = 50% larger)
    'white_cross_length_multiplier': 1.5  # How much longer the white cross lines should be (1.8 = 80% longer)
}

# LGM label configuration
LGM_LABEL_CONFIG = {
    'show_labels': True,  # Set to False to disable LGM labels
    'y_position': 0.522,  # Vertical position between panels (higher to avoid overlap)
    'background_color': 'white',  # Background color for label
    'background_alpha': 0  # Transparency of label background
}

def get_top_N_simulation_numbers_list(validation_path, N):
    validation_data = pd.read_csv(validation_path)
    simulation_number_column = validation_data["Simulation"].tolist()
    top_N_simulation_numbers = simulation_number_column[0:N]
    return top_N_simulation_numbers

def get_best_fit_simulation_number(validation_path):
    """Get the best-fit simulation number from the top row of the validation CSV file."""
    validation_data = pd.read_csv(validation_path)
    best_fit_simulation = validation_data["Simulation"].iloc[0]
    return best_fit_simulation

def load_best_fit_simulation_data(best_fit_sim_number, simulation_ensemble_path):
    """Load extent and volume data for the best-fit simulation."""
    base_path = Path(simulation_ensemble_path).expanduser()
    
    # Find ALL glacier_extent_and_volume.csv files under base_path
    all_csvs = list(base_path.glob("**/glacier_extent_and_volume.csv"))
    
    # Look for the file containing the best-fit simulation number
    best_fit_csv = None
    for csv_file in all_csvs:
        if re.search(rf"_{best_fit_sim_number}\b", str(csv_file)):
            best_fit_csv = csv_file
            break
    
    if best_fit_csv is None:
        print(f"Warning: No CSV file found for best-fit simulation {best_fit_sim_number}")
        return None, None
    
    try:
        best_fit_data = pd.read_csv(best_fit_csv)
        print(f"Loaded best-fit simulation data from {best_fit_csv}")
        return best_fit_data['extent'], best_fit_data['volume']
    except Exception as e:
        print(f"Error loading best-fit simulation data: {e}")
        return None, None

def get_unique_precipitation_adjustments(validation_path):
    """Extract unique precipitation adjustment values and find example simulations for each."""
    validation_data = pd.read_csv(validation_path)
    
    # Check if the column exists
    if 'LGM Precipitation Adjust' not in validation_data.columns:
        print(f"Warning: 'LGM Precipitation Adjust' column not found in {validation_path}")
        print(f"Available columns: {list(validation_data.columns)}")
        return {}
    
    # Get unique precipitation adjustment values with their corresponding simulation numbers
    precip_adjustments = {}
    for _, row in validation_data.iterrows():
        precip_val = row['LGM Precipitation Adjust']
        sim_num = row['Simulation']
        
        # Store the first simulation we find for each unique precipitation value
        if precip_val not in precip_adjustments:
            precip_adjustments[precip_val] = sim_num
    
    print(f"Found {len(precip_adjustments)} unique precipitation adjustment values:")
    for precip_val, sim_num in precip_adjustments.items():
        print(f"  Precip adjust: {precip_val}, Example simulation: {sim_num}")
    
    return precip_adjustments

def load_climate_time_series(simulation_numbers, csv_files):
    """Load climate parameter time series for plotting as overlay lines."""
    # For temperature, use the first simulation as before
    if CONFIG['climate_parameters']['simulation_to_use'] == 'first':
        sim_num = simulation_numbers[0]
    else:
        sim_num = CONFIG['climate_parameters']['simulation_to_use']
    
    # Find the CSV file that corresponds to this simulation number
    target_csv = None
    for csv_file in csv_files:
        if f"_{sim_num}" in str(csv_file):
            target_csv = csv_file
            break
    
    if target_csv is None:
        print(f"Warning: Could not find CSV file for simulation {sim_num}")
        return None
        
    # Get the climate file path - the CSV and climate file are in the same directory
    csv_path = Path(target_csv)
    climate_file = csv_path.parent / CONFIG['climate_parameters']['filename']
    
    try:
        climate_data = pd.read_csv(climate_file)
        print(f"Loaded climate data from {climate_file} for simulation {sim_num}")
        return climate_data
    except FileNotFoundError:
        print(f"Warning: Climate file not found: {climate_file}")
        return None

def load_precipitation_time_series_for_min_max_range(csv_files):
    """Load precipitation time series from all simulations to calculate min-max range."""
    precipitation_param = None
    
    # Find the precipitation parameter configuration
    for param_name, line_config in CONFIG['climate_parameters']['lines_to_show'].items():
        if line_config['plot'] == 'precipitation':
            precipitation_param = param_name
            break
    
    if precipitation_param is None:
        print("Warning: No precipitation parameter found in climate configuration")
        return None
    
    # Collect precipitation data from all simulation files
    all_precipitation_data = []
    time_values = None
    
    for csv_file in csv_files:
        # Get the climate file path - the CSV and climate file are in the same directory
        csv_path = Path(csv_file)
        climate_file = csv_path.parent / CONFIG['climate_parameters']['filename']
        
        try:
            climate_data = pd.read_csv(climate_file)
            if precipitation_param not in climate_data.columns:
                print(f"Warning: Column '{precipitation_param}' not found in {climate_file}")
                continue
            
            # Get time column
            time_column = 'Time' if 'Time' in climate_data.columns else 'time'
            if time_values is None:
                time_values = climate_data[time_column].values
            
            # Store precipitation values
            precip_values = climate_data[precipitation_param].values
            all_precipitation_data.append(precip_values)
            
        except FileNotFoundError:
            print(f"Warning: Climate file not found: {climate_file}")
            continue
        except Exception as e:
            print(f"Warning: Error loading {climate_file}: {e}")
            continue
    
    if not all_precipitation_data or time_values is None:
        print("Warning: No precipitation data could be loaded")
        return None
    
    # Convert to DataFrame for easier statistics calculation
    import numpy as np
    precip_array = np.array(all_precipitation_data).T  # Transpose so each row is a time step
    precip_df = pd.DataFrame(precip_array, index=time_values)
    
    print(f"Loaded precipitation data from {len(all_precipitation_data)} simulations")
    return precip_df, time_values, precipitation_param

def resort_data_per_time_step(csv_files, column_name):
    # Read all files and stack them as columns
    files = csv_files

    # Read the first file to get the time column
    first_df = pd.read_csv(files[0])
    time_values = first_df['time'].values

    # Create a dataframe where each column is a file's data
    combined = pd.concat(
        [pd.read_csv(file)[column_name].reset_index(drop=True) for file in files],
        axis=1,
        keys=[str(f).split('/')[-1] for f in files]  # Optional: use filenames as column headers
    )
    
    # Add the time column as index or return both
    combined.index = time_values
    return combined, time_values

def calculate_stats(combined_df, time_values, start_year, end_year):
    """Calculate min, max, median statistics for each time step."""
    stats_data = []
    
    print(f"Configured year range: {start_year} to {end_year}")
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
    print(f"Filtered data contains {len(df)} time steps")
    return df

def create_ensemble_plots(extent_stats, volume_stats, climate_data=None, precipitation_data=None, best_fit_data=None):
    """Create 4-panel plot with extent (top-left), volume (top-right), 
    temperature (bottom-left), and precipitation (bottom-right).
    
    Args:
        extent_stats: DataFrame with extent statistics
        volume_stats: DataFrame with volume statistics  
        climate_data: DataFrame with climate time series data for temperature (optional)
        precipitation_data: Dict with precipitation data for all adjustment values (optional)
        best_fit_data: Tuple of (best_fit_extent, best_fit_volume, time_values) (optional)
    """
    
    # Filter data to the specified year range
    year_mask = (extent_stats['year'] >= CONFIG['start_year']) & (extent_stats['year'] <= CONFIG['end_year'])
    extent_filtered = extent_stats[year_mask]
    volume_filtered = volume_stats[year_mask]
    
    # Set up the plot style
    if SHOW_GRIDS:
        sns.set_style("whitegrid")
    else:
        sns.set_style("white")
    plt.rcParams['font.size'] = CONFIG['font_size']
    plt.rcParams['font.family'] = CONFIG['font_type']
    
    # Create subplots based on panel orientation
    if CONFIG['panel_orientation'] == 'vertical':
        # Create 4x1 subplots (vertical layout)
        fig, (ax1, ax2, ax3, ax4) = plt.subplots(4, 1, figsize=CONFIG['figure_size'], sharex=True)
    else:
        # Create 2x2 subplots (normal layout)
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=CONFIG['figure_size'], sharex=True)
    
    # Plot extent (top-left, ax1) - without climate overlay
    extent_colors = CONFIG['quartile_colors']['extent']
    extent_alpha = CONFIG['transparency']['extent']
    
    # Fill full range (min-max)
    ax1.fill_between(extent_filtered['year'], extent_filtered['min'], extent_filtered['max'], 
                     alpha=extent_alpha['outer_range'], color=extent_colors['outer_range'], 
                     edgecolor='none', label='Range (Min-Max)')
    
    # Plot median line
    ax1.plot(extent_filtered['year'], extent_filtered['median'], 
             color=extent_colors['median_line'], linewidth=2, label='Median ice extent')
    
    # Add best-fit simulation line for extent if enabled
    if (CONFIG['best_fit_line']['enabled'] and best_fit_data is not None and 
        CONFIG['best_fit_line']['plots'] in ['extent', 'both']):
        best_fit_extent, best_fit_volume, best_fit_time = best_fit_data
        
        # Filter best-fit data to the specified year range
        time_mask = (best_fit_time >= CONFIG['start_year']) & (best_fit_time <= CONFIG['end_year'])
        best_fit_time_filtered = best_fit_time[time_mask]
        best_fit_extent_filtered = best_fit_extent[time_mask]
        
        line_style = CONFIG['best_fit_line']['line_style']
        ax1.plot(best_fit_time_filtered, best_fit_extent_filtered,
                color=line_style['color'], linewidth=line_style['linewidth'],
                linestyle=line_style['linestyle'], alpha=line_style['alpha'],
                zorder=line_style['zorder'], label=CONFIG['best_fit_line']['label'])
    
    ax1.set_ylabel('Extent (km²)')
    if CONFIG['panel_orientation'] == 'vertical':
        ax1.yaxis.tick_right()
        ax1.yaxis.set_label_position("right")

    if SHOW_LEGENDS:
        ax1.legend(loc='upper left')
    if SHOW_GRIDS:
        ax1.grid(True, alpha=0.3)
    
    # Add panel label
    bold_font = FontProperties(family='Ubuntu Sans', weight='bold')
    ax1.text(0.02, 0.95, 'b', transform=ax1.transAxes, fontsize=CONFIG['font_size'], 
             fontproperties=bold_font, verticalalignment='top', horizontalalignment='left')
    
    # Plot volume (top-right, ax2) - without climate overlay
    volume_colors = CONFIG['quartile_colors']['volume']
    volume_alpha = CONFIG['transparency']['volume']
    
    # Fill full range (min-max)
    ax2.fill_between(volume_filtered['year'], volume_filtered['min'], volume_filtered['max'], 
                     alpha=volume_alpha['outer_range'], color=volume_colors['outer_range'], 
                     edgecolor='none', label='Range (Min-Max)')
    
    # Plot median line
    ax2.plot(volume_filtered['year'], volume_filtered['median'], 
             color=volume_colors['median_line'], linewidth=2, label='Median ice volume')
    
    # Add best-fit simulation line for volume if enabled
    if (CONFIG['best_fit_line']['enabled'] and best_fit_data is not None and 
        CONFIG['best_fit_line']['plots'] in ['volume', 'both']):
        best_fit_extent, best_fit_volume, best_fit_time = best_fit_data
        
        # Filter best-fit data to the specified year range
        time_mask = (best_fit_time >= CONFIG['start_year']) & (best_fit_time <= CONFIG['end_year'])
        best_fit_time_filtered = best_fit_time[time_mask]
        best_fit_volume_filtered = best_fit_volume[time_mask]
        
        line_style = CONFIG['best_fit_line']['line_style']
        ax2.plot(best_fit_time_filtered, best_fit_volume_filtered,
                color=line_style['color'], linewidth=line_style['linewidth'],
                linestyle=line_style['linestyle'], alpha=line_style['alpha'],
                zorder=line_style['zorder'], label=CONFIG['best_fit_line']['label'])
    
    ax2.set_ylabel('Volume (km³)')
    if CONFIG['panel_orientation'] == 'vertical':
        ax2.yaxis.tick_right()
        ax2.yaxis.set_label_position("right")
    else:
        ax2.yaxis.tick_right()
        ax2.yaxis.set_label_position("right")
    if SHOW_LEGENDS:
        ax2.legend(loc='upper left')

    if SHOW_GRIDS:
        ax2.grid(True, alpha=0.3)
    
    # Add panel label
    bold_font = FontProperties(family='Ubuntu Sans', weight='bold')
    ax2.text(0.02, 0.95, 'c', transform=ax2.transAxes, fontsize=CONFIG['font_size'], 
             fontproperties=bold_font, verticalalignment='top', horizontalalignment='left')
    
    # Plot climate parameters in bottom panels if enabled
    if CONFIG['climate_parameters']['enabled']:
        # Plot temperature data (single line)
        if climate_data is not None:
            print(f"Available climate columns: {list(climate_data.columns)}")
            
            # Filter climate data to the specified year range
            time_column = 'Time' if 'Time' in climate_data.columns else 'time'
            climate_time_mask = (climate_data[time_column] >= CONFIG['start_year']) & (climate_data[time_column] <= CONFIG['end_year'])
            climate_filtered = climate_data[climate_time_mask]
            
            # Plot temperature parameters
            temp_params_plotted = 0
            delta_temp_config = None
            
            # Find Delta_Temp_C configuration for y-axis labeling
            for param_name, line_config in CONFIG['climate_parameters']['lines_to_show'].items():
                if param_name == 'Delta_Temp_C' and line_config['plot'] == 'temperature':
                    delta_temp_config = line_config
                    break
            
            for param_name, line_config in CONFIG['climate_parameters']['lines_to_show'].items():
                if line_config['plot'] == 'temperature' and param_name in climate_data.columns:
                    climate_values = climate_filtered[param_name]
                    display_label = line_config.get('label', param_name)
                    
                    ax3.plot(climate_filtered[time_column], climate_values,
                           color=line_config['color'],
                           linewidth=line_config['linewidth'],
                           linestyle=line_config['linestyle'],
                           alpha=line_config['alpha'],
                           label=display_label)
                    
                    temp_params_plotted += 1
                    print(f"Added {param_name} line to temperature panel with {len(climate_values)} data points")
            
            # Always use Delta_Temp_C for y-axis labeling if available
            if temp_params_plotted > 0 and delta_temp_config is not None:
                temp_y_label = delta_temp_config.get('label', 'Delta_Temp_C')
                ax3.set_ylabel(temp_y_label, color="black")
                ax3.tick_params(axis='y', labelcolor="black")
                if CONFIG['panel_orientation'] == 'vertical':
                    ax3.yaxis.tick_right()
                    ax3.yaxis.set_label_position("right")
            
            if temp_params_plotted > 0:
                if SHOW_GRIDS:
                    ax3.grid(True, alpha=0.3)
                
                # Add legend if multiple temperature lines
                if temp_params_plotted > 1 and SHOW_LEGENDS:
                    ax3.legend(loc='upper left', fontsize=8)
                
                # Add panel label
                bold_font = FontProperties(family='Ubuntu Sans', weight='bold')
                ax3.text(0.02, 0.95, 'd', transform=ax3.transAxes, fontsize=CONFIG['font_size'], 
                         fontproperties=bold_font, verticalalignment='top', horizontalalignment='left')
        
        # Plot precipitation data (min-max range like other panels)
        if precipitation_data is not None:
            precip_df, precip_time_values, precipitation_param = precipitation_data
            
            # Filter to the specified year range
            time_mask = (precip_time_values >= CONFIG['start_year']) & (precip_time_values <= CONFIG['end_year'])
            precip_time_filtered = precip_time_values[time_mask]
            precip_df_filtered = precip_df.iloc[time_mask]
            
            if len(precip_df_filtered) > 0:
                # Calculate min and max for each time step
                precip_min = precip_df_filtered.min(axis=1).values
                precip_max = precip_df_filtered.max(axis=1).values
                
                # Get precipitation colors and transparency
                precip_colors = CONFIG['quartile_colors']['precipitation']
                precip_alpha = CONFIG['transparency']['precipitation']
                
                # Check if all values are identical (min == max for all time steps)
                import numpy as np
                all_identical = np.allclose(precip_min, precip_max, rtol=1e-10)
                
                if all_identical:
                    # Plot single line when all simulations have identical values
                    ax4.plot(precip_time_filtered, precip_min, 
                            color=precip_colors['outer_range'], linewidth=2, 
                            label='Precipitation (constant)', alpha=1)
                    print(f"All {len(precip_df_filtered.columns)} simulations have identical precipitation values - plotting single line")
                else:
                    # Fill min-max range when there's variation
                    ax4.fill_between(precip_time_filtered, precip_min, precip_max, 
                                   alpha=precip_alpha['outer_range'], color=precip_colors['outer_range'], 
                                   edgecolor='none', label='Range (Min-Max)')
                
                # Find the precipitation parameter configuration for labeling
                precipitation_config = None
                for param_name, line_config in CONFIG['climate_parameters']['lines_to_show'].items():
                    if line_config['plot'] == 'precipitation':
                        precipitation_config = line_config
                        break
                
                # Set y-axis label and position for precipitation panel
                if precipitation_config:
                    display_label = precipitation_config.get('label', precipitation_param)
                    ax4.set_ylabel(display_label)
                else:
                    ax4.set_ylabel(precipitation_param)
                    
                if CONFIG['panel_orientation'] == 'vertical':
                    ax4.yaxis.tick_right()
                    ax4.yaxis.set_label_position("right")
                else:
                    ax4.yaxis.tick_right()
                    ax4.yaxis.set_label_position("right")
                if SHOW_GRIDS:
                    ax4.grid(True, alpha=0.3)
                
                # Add legend for precipitation
                if SHOW_LEGENDS:
                    ax4.legend(loc='upper right', fontsize=8)
                
                # Add panel label
                bold_font = FontProperties(family='Ubuntu Sans', weight='bold')
                ax4.text(0.02, 0.95, 'e', transform=ax4.transAxes, fontsize=CONFIG['font_size'], 
                         fontproperties=bold_font, verticalalignment='top', horizontalalignment='left')
                
                print(f"Added precipitation min-max range with {len(precip_df_filtered)} time steps")
    
    # Remove x-axis labels from bottom panels
    
    # Add validation markers if data is provided and within time range
    validation = CONFIG['validation']
    marker_style = validation['marker_style']
    
    # Add vertical dashed line at LGM year to all panels
    if CONFIG['start_year'] <= validation['lgm_year'] <= CONFIG['end_year']:
        for ax in [ax1, ax2, ax3, ax4]:
            ax.axvline(x=validation['lgm_year'], color='black', linestyle='--', alpha=1, linewidth=1)
        
    
    # Add LGM area validation marker with annotation (extent panel only)
    if (validation['lgm_area'] is not None and 
        CONFIG['start_year'] <= validation['lgm_year'] <= CONFIG['end_year']):
        # Draw white outline/glow first if enabled
        if VALIDATION_MARKER_CONFIG['show_white_outline']:
            ax1.scatter(validation['lgm_year'], validation['lgm_area'], 
                       marker=marker_style['marker'], s=marker_style['size'] * VALIDATION_MARKER_CONFIG['white_cross_length_multiplier'], 
                       c='white', linewidths=marker_style['linewidth'] * VALIDATION_MARKER_CONFIG['white_outline_multiplier'],
                       zorder=9)
        # Draw black cross on top
        ax1.scatter(validation['lgm_year'], validation['lgm_area'], 
                   marker=marker_style['marker'], s=marker_style['size'], 
                   c=marker_style['color'], linewidths=marker_style['linewidth'],
                   zorder=10)
        lgm_area_text = f"{validation['lgm_area']}"
        lgm_offset = validation['annotation_offsets']['lgm_area']
        ax1.annotate(lgm_area_text, 
                    xy=(validation['lgm_year'], validation['lgm_area']),
                    xytext=(lgm_offset['x'], lgm_offset['y']), textcoords='offset points',
                    fontsize=CONFIG['font_size'], fontweight='bold', color=marker_style['color'], ha=lgm_offset['ha'])
    
    # Add PD area validation marker with annotation (extent panel only)
    if (validation['pd_area'] is not None and 
        CONFIG['start_year'] <= validation['pd_year'] <= CONFIG['end_year']):
        # Draw white outline/glow first if enabled
        if VALIDATION_MARKER_CONFIG['show_white_outline']:
            ax1.scatter(validation['pd_year'], validation['pd_area'], 
                       marker=marker_style['marker'], s=marker_style['size'] * VALIDATION_MARKER_CONFIG['white_cross_length_multiplier'], 
                       c='white', linewidths=marker_style['linewidth'] * VALIDATION_MARKER_CONFIG['white_outline_multiplier'],
                       zorder=9)
        # Draw black cross on top
        ax1.scatter(validation['pd_year'], validation['pd_area'], 
                   marker=marker_style['marker'], s=marker_style['size'], 
                   c=marker_style['color'], linewidths=marker_style['linewidth'],
                   zorder=10)
        pd_area_text = f"{validation['pd_area']}"
        pd_area_offset = validation['annotation_offsets']['pd_area']
        ax1.annotate(pd_area_text, 
                    xy=(validation['pd_year'], validation['pd_area']),
                    xytext=(pd_area_offset['x'], pd_area_offset['y']), textcoords='offset points',
                    fontsize=CONFIG['font_size'], fontweight='bold', color=marker_style['color'], ha=pd_area_offset['ha'])
    
    # Add PD volume validation marker with annotation (volume panel only)
    if (validation['pd_volume'] is not None and 
        CONFIG['start_year'] <= validation['pd_year'] <= CONFIG['end_year']):
        # Draw white outline/glow first if enabled
        if VALIDATION_MARKER_CONFIG['show_white_outline']:
            ax2.scatter(validation['pd_year'], validation['pd_volume'], 
                       marker=marker_style['marker'], s=marker_style['size'] * VALIDATION_MARKER_CONFIG['white_cross_length_multiplier'], 
                       c='white', linewidths=marker_style['linewidth'] * VALIDATION_MARKER_CONFIG['white_outline_multiplier'],
                       zorder=9)
        # Draw black cross on top
        ax2.scatter(validation['pd_year'], validation['pd_volume'], 
                   marker=marker_style['marker'], s=marker_style['size'], 
                   c=marker_style['color'], linewidths=marker_style['linewidth'],
                   zorder=10)
        pd_volume_text = f"{validation['pd_volume']}"
        pd_volume_offset = validation['annotation_offsets']['pd_volume']
        ax2.annotate(pd_volume_text, 
                    xy=(validation['pd_year'], validation['pd_volume']),
                    xytext=(pd_volume_offset['x'], pd_volume_offset['y']), textcoords='offset points',
                    fontsize=CONFIG['font_size'], fontweight='bold', color=marker_style['color'], ha=pd_volume_offset['ha'])
    
    
    # Set x-axis limits to the configured range with padding
    x_range = CONFIG['end_year'] - CONFIG['start_year']
    x_padding = x_range * 0.02  # 2% padding on each side
    for ax in [ax1, ax2, ax3, ax4]:
        ax.set_xlim(CONFIG['start_year'] - x_padding, CONFIG['end_year'] + x_padding)
        # Set number of x-axis ticks using MaxNLocator for more control
        from matplotlib.ticker import MaxNLocator, FuncFormatter
        ax.xaxis.set_major_locator(MaxNLocator(nbins=TICK_CONFIG['x_axis_ticks']))
        
        # Custom formatter for x-axis (time) labels
        def format_year_labels(x, pos):
            if x == 0:
                return '0'
            elif x > 0:
                if x >= 1000:
                    return f'{int(x/1000)}k CE'
                else:
                    return f'{int(x)} CE'
            else:  # x < 0
                if x <= -1000:
                    return f'{int(-x/1000)} ka'
                else:
                    return f'{int(-x)} ka'
        
        ax.xaxis.set_major_formatter(FuncFormatter(format_year_labels))
        
        # Show x-axis ticks and labels based on orientation
        if CONFIG['panel_orientation'] == 'vertical':
            # In vertical mode, show x-axis labels only on top (extent) and bottom (precipitation) panels
            if ax == ax1:  # Extent panel (top) - labels on top
                ax.tick_params(axis='x', which='both', bottom=False, top=True, labeltop=True, labelbottom=False)
            elif ax == ax4:  # Precipitation panel (bottom) - labels on bottom
                ax.tick_params(axis='x', which='both', bottom=True, top=False, labeltop=False, labelbottom=True)
            else:  # Volume and temperature panels - no labels
                ax.tick_params(axis='x', which='both', bottom=False, top=False, labeltop=False, labelbottom=False)
        else:
            # In normal mode, show x-axis ticks only on bottom panels
            if ax in [ax3, ax4]:  # Bottom panels
                ax.tick_params(axis='x', which='both', bottom=True, top=False)
            else:  # Top panels
                ax.tick_params(axis='x', which='both', bottom=False, top=False)
    
    # Add y-axis padding to ensure markers are fully visible
    # Include validation markers in y-axis range calculation for extent panel
    extent_y_values = [extent_filtered['min'].min(), extent_filtered['max'].max()]
    if (validation['lgm_area'] is not None and 
        CONFIG['start_year'] <= validation['lgm_year'] <= CONFIG['end_year']):
        extent_y_values.append(validation['lgm_area'])
    if (validation['pd_area'] is not None and 
        CONFIG['start_year'] <= validation['pd_year'] <= CONFIG['end_year']):
        extent_y_values.append(validation['pd_area'])
    
    extent_y_min, extent_y_max = min(extent_y_values), max(extent_y_values)
    extent_y_range = extent_y_max - extent_y_min
    extent_y_padding = extent_y_range * 0.1  # 10% padding on each side
    ax1.set_ylim(extent_y_min - extent_y_padding, extent_y_max + extent_y_padding)
    # Set number of y-axis ticks for extent panel
    ax1.yaxis.set_major_locator(MaxNLocator(nbins=TICK_CONFIG['y_axis_ticks']))
    # Ensure y-axis ticks are positioned based on orientation
    if CONFIG['panel_orientation'] == 'vertical':
        ax1.tick_params(axis='y', which='both', left=False, right=True)
    else:
        ax1.tick_params(axis='y', which='both', left=True, right=False)
    
    # Set y-axis limits for volume panel
    volume_y_values = [volume_filtered['min'].min(), volume_filtered['max'].max()]
    if (validation['pd_volume'] is not None and 
        CONFIG['start_year'] <= validation['pd_year'] <= CONFIG['end_year']):
        volume_y_values.append(validation['pd_volume'])
    
    volume_y_min, volume_y_max = min(volume_y_values), max(volume_y_values)
    volume_y_range = volume_y_max - volume_y_min
    volume_y_padding = volume_y_range * 0.1  # 10% padding on each side
    ax2.set_ylim(volume_y_min - volume_y_padding, volume_y_max + volume_y_padding)
    # Set number of y-axis ticks for volume panel
    ax2.yaxis.set_major_locator(MaxNLocator(nbins=TICK_CONFIG['y_axis_ticks']))
    # Ensure y-axis ticks are positioned based on orientation
    if CONFIG['panel_orientation'] == 'vertical':
        ax2.tick_params(axis='y', which='both', left=False, right=True)
    else:
        ax2.tick_params(axis='y', which='both', left=False, right=True)
    
    # Set y-axis ticks for climate panels
    ax3.yaxis.set_major_locator(MaxNLocator(nbins=TICK_CONFIG['y_axis_ticks']))
    if CONFIG['panel_orientation'] == 'vertical':
        ax3.tick_params(axis='y', which='both', left=False, right=True)  # All ticks on right side in vertical mode
    else:
        ax3.tick_params(axis='y', which='both', left=True, right=False)  # Left panel ticks on left side in normal mode
    
    ax4.yaxis.set_major_locator(MaxNLocator(nbins=TICK_CONFIG['y_axis_ticks']))
    if CONFIG['panel_orientation'] == 'vertical':
        ax4.tick_params(axis='y', which='both', left=False, right=True)  # All ticks on right side in vertical mode
    else:
        ax4.tick_params(axis='y', which='both', left=False, right=True)  # Right panel ticks on right side in normal mode
    
    # Adjust layout first
    plt.tight_layout()
    
    # Add LGM labels after layout is finalized
    if (LGM_LABEL_CONFIG['show_labels'] and 
        CONFIG['start_year'] <= validation['lgm_year'] <= CONFIG['end_year']):
        
        lgm_font_size = CONFIG['font_size']
        
        # Calculate normalized x-coordinate using the LGM year and axis limits
        x_min, x_max = ax1.get_xlim()
        lgm_x_normalized = (validation['lgm_year'] - x_min) / (x_max - x_min)
        
        if CONFIG['panel_orientation'] == 'vertical':
            # In vertical mode, show one LGM label between extent and volume panels
            ax1_pos = ax1.get_position()
            ax2_pos = ax2.get_position()
            lgm_x_vertical = ax1_pos.x0 + lgm_x_normalized * ax1_pos.width
            # Position vertically between extent (ax1) and volume (ax2) panels
            lgm_y_vertical = (ax1_pos.y0 + ax2_pos.y1) / 2
            fig.text(lgm_x_vertical, lgm_y_vertical, 'LGM', 
                    ha='center', va='center', fontsize=lgm_font_size, fontweight='bold',
                    bbox=dict(boxstyle='round,pad=0.3', 
                             facecolor=LGM_LABEL_CONFIG['background_color'], 
                             alpha=LGM_LABEL_CONFIG['background_alpha']))
        else:
            # In normal mode, show LGM labels for both left and right panels
            # Add LGM label for left panels (centered on LGM line, between ax1 and ax3)
            ax1_pos = ax1.get_position()
            lgm_x_left = ax1_pos.x0 + lgm_x_normalized * ax1_pos.width
            fig.text(lgm_x_left, LGM_LABEL_CONFIG['y_position'], 'LGM', 
                    ha='center', va='center', fontsize=lgm_font_size, fontweight='bold',
                    bbox=dict(boxstyle='round,pad=0.3', 
                             facecolor=LGM_LABEL_CONFIG['background_color'], 
                             alpha=LGM_LABEL_CONFIG['background_alpha']))
            
            # Add LGM label for right panels (centered on LGM line, between ax2 and ax4)
            ax2_pos = ax2.get_position()
            lgm_x_right = ax2_pos.x0 + lgm_x_normalized * ax2_pos.width
            fig.text(lgm_x_right, LGM_LABEL_CONFIG['y_position'], 'LGM',
                    ha='center', va='center', fontsize=lgm_font_size, fontweight='bold',
                    bbox=dict(boxstyle='round,pad=0.3', 
                             facecolor=LGM_LABEL_CONFIG['background_color'], 
                             alpha=LGM_LABEL_CONFIG['background_alpha']))
    
    plt.savefig(CONFIG['output_filename'], dpi=CONFIG['dpi'], bbox_inches='tight')
    plt.show()
    
    print(f"Plot saved as {CONFIG['output_filename']}")

def main():
    """Main function to gather the data and plot."""

    # get the top N simulation numbers:
    simulation_numbers = get_top_N_simulation_numbers_list(validation_path=CONFIG['validation_data_path'], N=CONFIG['top_N'])

    # get the csv files from each simulation (based on the number list):
    base_path = Path(CONFIG['simulation_ensemble_path']).expanduser()
    csv_files = []
    # Find ALL glacier_extent_and_volume.csv files under base_path
    all_csvs = list(base_path.glob("**/glacier_extent_and_volume.csv"))
    
    for num in simulation_numbers:
        # Look for files containing the simulation number, regardless of naming pattern
        matches = [f for f in all_csvs if re.search(rf"_{num}\b", str(f))]
        if matches:
            csv_files.append(matches[0])
        else:
            print(f"Warning: No CSV file found for simulation {num}")

    if not csv_files:
        raise ValueError("No CSV files found for any of the top simulation numbers")
    

    #Restructured data:
    combined_extent, time_values = resort_data_per_time_step(csv_files, "extent")
    combined_volume, _ = resort_data_per_time_step(csv_files, "volume")
    
    # Calculate statistics for extent and volume
    extent_stats = calculate_stats(combined_extent, time_values, CONFIG['start_year'], CONFIG['end_year'])
    volume_stats = calculate_stats(combined_volume, time_values, CONFIG['start_year'], CONFIG['end_year'])
    
    # Load climate time series if enabled
    climate_data = None
    precipitation_data = None
    if CONFIG['climate_parameters']['enabled']:
        climate_data = load_climate_time_series(simulation_numbers, csv_files)
        precipitation_data = load_precipitation_time_series_for_min_max_range(csv_files)
    
    # Load best-fit simulation data if enabled
    best_fit_data = None
    if CONFIG['best_fit_line']['enabled']:
        best_fit_sim_number = get_best_fit_simulation_number(CONFIG['validation_data_path'])
        best_fit_extent, best_fit_volume = load_best_fit_simulation_data(best_fit_sim_number, CONFIG['simulation_ensemble_path'])
        if best_fit_extent is not None and best_fit_volume is not None:
            best_fit_data = (best_fit_extent, best_fit_volume, time_values)
    
    # Create plots
    create_ensemble_plots(extent_stats, volume_stats, climate_data, precipitation_data, best_fit_data)

if __name__ == "__main__":
    main()
