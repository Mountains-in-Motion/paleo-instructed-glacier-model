# Pre calibration ranking
# This ranks the pre-calibration ensemble for a given IGM paleo glacier location. This script does:
#         1. Checks each pre-calibration simulation for the largest exent-year within the LGM range
#         2. Runs two different validation methods (as a means of ranking the ensemble simulations)
#         3. Prints the combined results and outputs .csv files describing the combined ranked validations results
#
# sjurbarndon@proton.me

import geopandas as gpd
import pandas as pd
import json
import csv
import os
import glob
from os.path import exists
from typing import Dict, List, Tuple, Any
from pyproj import CRS



# CHANGE THESE PER VALIDATION:

# OUTPUT_NAME="albertine_rift_ruwenzori"
# VALIDATION_BASE_PATH="../../data/validation/8_albertine_rift/"
# SUBFOLDER_BASE_NAME="albertine_rift_ruwenzori_calibration" #subfolder, individual simulation folder base name (withour the trailing underscore and number) 
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/8_albertine_rift/albertine_rift_ruwenzori_bb.shp" # full path to the bounding box
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/internal/saga_results/ruwenzori_full_calibration/results_ruwenzori/"
 
# OUTPUT_NAME="east_african_rift"
# VALIDATION_BASE_PATH="../../data/validation/4_east_aftican_rift/"
# SUBFOLDER_BASE_NAME="east_african_rift_calibration" #subfolder, individual simulation folder base name (withour the trailing underscore and number) 
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/4_east_african_rift/east_african_rift_full_bb.shp" # full path to the bounding box

# OUTPUT_NAME="caucasus_pre_calibration_test"
# VALIDATION_BASE_PATH="../../data/validation/5_caucasus/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/5_caucasus/caucasus_bb.shp" # full path to the bounding box
# SUBFOLDER_BASE_NAME="caucasus_pre_calibration" #subfolder, individual simulation folder base name (withour the trailing underscore and number) 
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/internal/saga_results/caucasus_pre_calibration_test/"

# OUTPUT_NAME="north_america_sierra_nevada_pre_calibration"
# VALIDATION_BASE_PATH="../../data/validation/6_sierra_nevada/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/6_sierra_nevada/north_america_sierra_nevada_bb.shp" # full path to the bounding box
# SUBFOLDER_BASE_NAME="north_america_sierra_nevada_pre_calibration" #subfolder, individual simulation folder base name (withour the trailing underscore and number) 
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/external/saga_results/sierra_nevada_pre_calibration/"
# RESULT_LINK_FOLDER="/results/" # include preceding and trailing /

# OUTPUT_NAME="northern_andes_ecuadorian_cordilleras_pre_calibration"
# VALIDATION_BASE_PATH="../../data/validation/1_northern_andes/northern_andes_ecuadorian_cordilleras/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/1_northern_andes/northern_andes_ecuadorian_cordilleras_bb.shp" # full path to the bounding box
# SUBFOLDER_BASE_NAME="northern_andes_ecuadorian_cordilleras_pre_calibration" #subfolder, individual simulation folder base name (withour the trailing underscore and number) 
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/external/saga_results/northern_andes_ecuadorian_cordilleras/"
# RESULT_LINK_FOLDER="/results/" # include preceding and trailing /


# OUTPUT_NAME="northern_andes_ws_pre_cal4"
# VALIDATION_BASE_PATH="../../data/validation/1_northern_andes/northern_andes_ws_cordilleras/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/1_northern_andes/northern_andes_ws_cordillera_bb.shp" # full path to the bounding box
# SUBFOLDER_BASE_NAME="west_central_cordilleras_pre_calibration" #subfolder, individual simulation folder base name (withour the trailing underscore and number) 
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/external/saga_results/na_ws_pre_cal_3/west_central_cordilleras_pre_calibration_ensemble/"
# RESULT_LINK_FOLDER="/results/" # include preceding and trailing /
# LAST_SIMULATION_NUMBER=6 #Default will be 27


# OUTPUT_NAME="santa_marta_precal"
# VALIDATION_BASE_PATH="../../data/validation/1_northern_andes/northern_andes_santamarta/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/1_northern_andes/northern_andes_santa_marta_bb.shp" # full path to the bounding box
# SUBFOLDER_BASE_NAME="santa_marta_pre_calibration" #subfolder, individual simulation folder base name (withour the trailing underscore and number) 
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/external/saga_results/santa_marta_precal/santa_marta_pre_calibration_ensemble/"
# RESULT_LINK_FOLDER="/results/" # include preceding and trailing /
# LAST_SIMULATION_NUMBER=9 #Default will be 27


# OUTPUT_NAME="east_and_merida_precal"
# VALIDATION_BASE_PATH="../../data/validation/1_northern_andes/northern_andes_eastern_cordillera/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/1_northern_andes/northern_andes_east_cordillera_bb.shp" # full path to the bounding box
# SUBFOLDER_BASE_NAME="eastern_cord_and_merida_pre_calibration" #subfolder, individual simulation folder base name (withour the trailing underscore and number) 
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/external/saga_results/east_and_merida/eastern_cord_and_merida_pre_calibration_ensemble/"
# RESULT_LINK_FOLDER="/results/" # include preceding and trailing /
# LAST_SIMULATION_NUMBER=9 #Default will be 27

# OUTPUT_NAME="northern_andes_east_and_merida_precal"
# VALIDATION_BASE_PATH="../../data/validation/1_northern_andes/northern_andes_eastern_cordillera/"
# SUBFOLDER_BASE_NAME="eastern_cord_and_merida_pre_calibration" #subfolder, individual simulation folder base name (withour the trailing underscore and number) 
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/1_northern_andes/northern_andes_east_cordillera_bb.shp" # full path to the bounding box
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/external/saga_results/eastern_cord_and_merida_pre_calibration_ensemble/"
# RESULT_LINK_FOLDER="/results/" # include preceding and trailing /
# LAST_SIMULATION_NUMBER=9 #Default will be 27

# OUTPUT_NAME="semien_mountains_precal_5"
# VALIDATION_BASE_PATH="../../data/validation/3_ethiopian_highlands/ethiopian_highlands_semien_mountains/"
# SUBFOLDER_BASE_NAME="semien_mountains_pre_calibration" #subfolder, individual simulation folder base name (withour the trailing underscore and number) 
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/3_ethiopian_highlands/ethiopia_semien_bb.shp" # full path to the bounding box
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/external/saga_results/semien_mountains_pre_calibration_ensemble_5/"
# RESULT_LINK_FOLDER="/results/" # include preceding and trailing /
# LAST_SIMULATION_NUMBER=3 #Default will be 27


# OUTPUT_NAME="mount_elgon_precal_2"
# VALIDATION_BASE_PATH="../../data/validation/4_east_aftican_rift/mount_elgon/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/4_east_african_rift/mount_elgon_bb.shp" # full path to the bounding box
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/external/saga_results/mount_elgon_pre_calibration_ensemble_2/mount_elgon_pre_calibration_ensemble/"
# SUBFOLDER_BASE_NAME="mount_elgon_pre_calibration" #subfolder, individual simulation folder base name (withour the trailing underscore and number) 
# RESULT_LINK_FOLDER="/results/" # include preceding and trailing /
# LAST_SIMULATION_NUMBER=27 #Default will be 27


# OUTPUT_NAME="mount_kenya_kilimanjaro_masked_precal_2"
# VALIDATION_BASE_PATH="../../data/validation/4_east_african_rift/mount_kenya_and_kilimanjaro/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/4_east_african_rift/mount_kenya_and_kilimanjaro_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/external/saga_results/mount_kenya_and_kili_precal_ensemble_2/mount_kenya_and_kilimanjaro_pre_calibration_ensemble/"
# SUBFOLDER_BASE_NAME="mount_kenya_and_kilimanjaro_pre_calibration" #subfolder, individual simulation folder base name (withour the trailing underscore and number) 
# RESULT_LINK_FOLDER="/results/" # include preceding and trailing /
#
# LAST_SIMULATION_NUMBER=27 #Default will be 27
# use_validation_mask=True


# OUTPUT_NAME="pyrenees_precal_3"
# VALIDATION_BASE_PATH="../../data/validation/7_european_alps/pyrenees/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/7_european_alps/pyrenees_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_ROOT_PATH="../../igm_run/pyrenees_pre_calibration_ensemble/"
# SUBFOLDER_BASE_NAME="pyrenees_pre_calibration" #subfolder, individual simulation folder base name (withour the trailing underscore and number) 
# RESULT_LINK_FOLDER="/result_links/"
#
# LAST_SIMULATION_NUMBER=10 #Default will be 27 
# SKIP_SIMULATION_NUMBER=[5,10]
# use_validation_mask=False


# OUTPUT_NAME="southern_ethiopian_highlands_precal"
# VALIDATION_BASE_PATH="../../data/validation/3_ethiopian_highlands/ethiopian_highlands_southern_etiopian_highlands/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/3_ethiopian_highlands/southern_ethiopian_highlands_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/external/saga_results/southern_ethiopian_highlands_precal_ensemble/"
# SUBFOLDER_BASE_NAME="southern_ethiopian_highlands_pre_calibration" # the folder name inside directory above, sans _# 
#
# RESULT_LINK_FOLDER="/results/" # include preceding and trailing /
# LAST_SIMULATION_NUMBER = 27
# use_validation_mask=False


# OUTPUT_NAME="european_alps_second_precal"
# VALIDATION_BASE_PATH="../../data/validation/7_european_alps/european_alps/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/7_european_alps/european_alps_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/external/saga_results/alps_pre_calibration_ensemble/"
# SUBFOLDER_BASE_NAME="alps_pre_calibration" #subfolder, individual simulation folder base name (withour the trailing underscore and number) 
# RESULT_LINK_FOLDER="/results/" # include preceding and trailing /
#
# LAST_SIMULATION_NUMBER=9 #Default will be 27 
# SKIP_SIMULATION_NUMBER=[]
# use_validation_mask=False

# OUTPUT_NAME="ahmar_mountains_pre_cal_5"
# VALIDATION_BASE_PATH="../../data/validation/3_ethiopian_highlands/ethiopian_highlands_ahmar_mountains/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/3_ethiopian_highlands/ahmar_mountains_seh_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/external/saga_results/ahmar_mountains_pre_calibration_ensemble/" # include trailing /
# SUBFOLDER_BASE_NAME="ahmar_mountains_pre_calibration" #subfolder, individual simulation folder base names (without the trailing underscore and number)
# RESULT_LINK_FOLDER="/results/"  # include preceding and trailing /
#
# LAST_SIMULATION_NUMBER=4 #Default will be 27 
# SKIP_SIMULATION_NUMBER=[]
# use_validation_mask=False

# OUTPUT_NAME="bale_mountains_precal"
# VALIDATION_BASE_PATH="../../data/validation/3_ethiopian_highlands/ethiopian_highlands_sarte_yetarara/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/3_ethiopian_highlands/sarte_yeterara_seh_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/external/saga_results/bale_mountains_500m_pre_calibration_ensemble/"
# SUBFOLDER_BASE_NAME="bale_mountains_500m_pre_calibration" #subfolder, individual simulation folder base name (withour the trailing underscore and number) 
# RESULT_LINK_FOLDER="/results/" # include preceding and trailing /
#
# LAST_SIMULATION_NUMBER=8 #Default will be 27 
# SKIP_SIMULATION_NUMBER=[]
# use_validation_mask=False


# OUTPUT_NAME="south_central_andes_precal_2"
# VALIDATION_BASE_PATH="../../data/validation/2_central_andes/south_central_andes/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/2_central_andes/south_central_andes/south_central_andes_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/external/saga_results/south_central_andes_pre_calibration_ensemble_2/" # include trailing /
# SUBFOLDER_BASE_NAME="south_central_andes_pre_calibration" #subfolder, individual simulation folder base names (without the trailing underscore and number)
# RESULT_LINK_FOLDER="/results/"  # include preceding and trailing /
#
# LAST_SIMULATION_NUMBER=75 #Default will be 27 
# SKIP_SIMULATION_NUMBER=[51]
# use_validation_mask=False


# OUTPUT_NAME="north_central_andes_precal_4_with_validation_mask"
# VALIDATION_BASE_PATH="../../data/validation/2_central_andes/north_central_andes/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/2_central_andes/north_central_andes/north_central_andes_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/external/saga_results/north_central_andes_pre_calibration_ensemble_4/"
# SUBFOLDER_BASE_NAME="north_central_andes_pre_calibration" # the folder name inside directory above, sans _# 
#
# RESULT_LINK_FOLDER="/results/"
# LAST_SIMULATION_NUMBER = 58
# SKIP_SIMULATION_NUMBER = []
# use_validation_mask=True

# OUTPUT_NAME="north_central_andes_v2_precal_2"
# VALIDATION_BASE_PATH="../../data/validation/2_central_andes/north_central_andes/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/2_central_andes/north_central_andes_v2/north_central_andes_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/external/saga_results/north_central_andes_v2_pre_calibration_ensemble_2/"
# SUBFOLDER_BASE_NAME="north_central_andes_v2_pre_calibration" # the folder name inside directory above, sans _# 
#
# RESULT_LINK_FOLDER="/results/"
# LAST_SIMULATION_NUMBER = 6
# SKIP_SIMULATION_NUMBER = []
# use_validation_mask=False

# OUTPUT_NAME="south_central_andes_v2_precal_1"
# VALIDATION_BASE_PATH="../../data/validation/2_central_andes/south_central_andes_v2/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/2_central_andes/south_central_andes_v2/south_central_andes_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/external/saga_results/south_central_andes_v2_pre_calibration_ensemble/"
# SUBFOLDER_BASE_NAME="south_central_andes_v2_pre_calibration" # the folder name inside directory above, sans _# 
#
# RESULT_LINK_FOLDER="/results/"
# LAST_SIMULATION_NUMBER = 9 # Missing 10-18 due to sbatch script mistake.
# SKIP_SIMULATION_NUMBER = []
# use_validation_mask=False

# OUTPUT_NAME="centre_central_andes_v2_precal_1"
# VALIDATION_BASE_PATH="../../data/validation/2_central_andes/centre_central_andes_v2/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/2_central_andes/centre_central_andes_v2/centre_central_andes_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/external/saga_results/centre_central_andes_v2_pre_calibration_ensemble/"
# SUBFOLDER_BASE_NAME="centre_central_andes_v2_pre_calibration" # the folder name inside directory above, sans _# 
#
# RESULT_LINK_FOLDER="/results/"
# LAST_SIMULATION_NUMBER = 40 # Missing 10-18 due to sbatch script mistake.
# SKIP_SIMULATION_NUMBER = []
# use_validation_mask=False

# OUTPUT_NAME="centre_central_andes_precal_4"
# VALIDATION_BASE_PATH="../../data/validation/2_central_andes/centre_central_andes/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/2_central_andes/centre_central_andes/centre_central_andes_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_ROOT_PATH="~/external/saga_results/centre_central_andes_pre_calibration_ensemble_3/"
# SUBFOLDER_BASE_NAME="centre_central_andes_pre_calibration" # the folder name inside directory above, sans _# 
#
# RESULT_LINK_FOLDER="/results/"
# LAST_SIMULATION_NUMBER = 48
# SKIP_SIMULATION_NUMBER = []
# use_validation_mask=False


OUTPUT_NAME="centre_central_andes_v3_precal_1"
VALIDATION_BASE_PATH="../../data/validation/2_central_andes/centre_central_andes_v3/"
BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/2_central_andes/centre_central_andes_v3/centre_central_andes_bb.shp" # full path to the bounding box

CALIBRATION_ENSEMBLE_ROOT_PATH="~/git_repositories/paleo-glacier/igm_run/centre_central_andes_v3_pre_calibration_ensemble/"
SUBFOLDER_BASE_NAME="centre_central_andes_v3_pre_calibration" # the folder name inside directory above, sans _# 

RESULT_LINK_FOLDER="/result_links/"
LAST_SIMULATION_NUMBER = 33 # Missing 10-18 due to sbatch script mistake.
SKIP_SIMULATION_NUMBER = []
use_validation_mask=False

# Specify the local LGM time range 
LOCAL_LGM_RANGE_START = -34000
LOCAL_LGM_RANGE_END = -26000
LGM_RANGE_TIMESTEP = 1000

# Keep these as is:
LGM_VALIDATION_PATH = VALIDATION_BASE_PATH + "lgm_validation.shp"


def main():
    """
    This script takes data paths variables as constants and produces a ranked (wheighted) list of simulations in a calibration ensemble for Paleo IGM.

    """
    current_directory = os.getcwd()
    local_save_directory = OUTPUT_NAME + '_rankings'
    save_directory = os.path.join(current_directory, local_save_directory)    
    if not os.path.exists(save_directory):
        os.makedirs(save_directory)
  
    # ---- Loading validation data 
    # load files from calibration ensemble
    bounding_box = gpd.read_file(BOUNDING_BOX_PATH)
    validation_lgm = gpd.read_file(LGM_VALIDATION_PATH)

    if use_validation_mask:
        validation_mask = gpd.read_file(VALIDATION_BASE_PATH + "validation_mask.shp")
    else:
        validation_mask = None

    # Get the UTM projection of the validation data and the 
    local_mountain_range_utm_crs = get_utm_crs(validation_lgm)

    # Get the dictionary of local LGM year step and max extent area
    print("Calibration Ensemble LGM area-year analysis:")
    local_LGMs, excluded_simulations = get_local_lgm_for_each_calibration_simulation(local_mountain_range_utm_crs, LOCAL_LGM_RANGE_START, LOCAL_LGM_RANGE_END, LGM_RANGE_TIMESTEP, LAST_SIMULATION_NUMBER)
    print(local_LGMs)

    # ---- Run validation methods to get indevidual ranked lists
    
    # Validate method 1: Area Difference 

    # Get dictionary to print the validtion area in the result table
    lgm_area_difference_values = validate_area_difference_at_lgm(local_LGMs, validation_lgm, local_mountain_range_utm_crs, validation_mask=validation_mask)
    lgm_area_difference_rank = dict_to_ranked_list(lgm_area_difference_values, reverse=False) #Lower value is better

    validation_area_lgm = validation_lgm.to_crs(local_mountain_range_utm_crs).area.sum()/1_000_000 # km^2
    validation_area_lgm_dict= {sim_num: validation_area_lgm for sim_num in local_LGMs.keys()}
    percentage_area_diff_lgm = {key: value / validation_area_lgm * 100 for key, value in lgm_area_difference_values.items()}

    # Validate method 2: Confusion Matrix 
    lgm_scores, lgm_correct_presence_km2, lgm_overestimation_km2, lgm_underestiation_km2, lgm_correct_absence_km2 = validate_confusion_matrix_at_lgm(local_LGMs, validation_lgm, bounding_box, local_mountain_range_utm_crs, validation_mask=validation_mask) 

    lgm_confusion_matrix_rank = dict_to_ranked_list(lgm_scores)

    # Developtment test (sum of overestimation_km2 and underestimation_km2)
    sum_of_over_under = {k: lgm_overestimation_km2[k] + lgm_underestiation_km2[k] for k in lgm_underestiation_km2.keys()} 

    # Validation method (~new~): Critical Success Index (SCI)
    critical_success_index = validate_critical_success_index_at_lgm(local_LGMs, validation_lgm, bounding_box, local_mountain_range_utm_crs, validation_mask=validation_mask) 
    print(f"SCI: {critical_success_index}")
    lgm_csi_rank = dict_to_ranked_list(critical_success_index)


    final_ranked_list = combine_ranked_lists(lgm_area_difference_rank, lgm_confusion_matrix_rank, lgm_csi_rank, weights=[0,1/2,1/2])

    print(f"Final ranked list: {final_ranked_list}")

    # Make calibration paramters list 
    calibration_lgm_precipitations = {} 
    calibration_sliding_factors =  {}
    calibration_smb_melt_factors = {}
    calibration_polar_amplification_adjustments = {}

    for simulation_number in final_ranked_list:  
        calibration_parameters = get_calibration_simulation_parameters(simulation_number)

        calibration_lgm_precipitations[simulation_number] = calibration_parameters[0]
        calibration_sliding_factors[simulation_number] = calibration_parameters[1]
        calibration_smb_melt_factors[simulation_number] = calibration_parameters[2]
        calibration_polar_amplification_adjustments[simulation_number] = calibration_parameters[3]

    # Create table for excluded simulations
    create_excluded_simulations_table(excluded_simulations, save_directory)

    # Output and print ranked list table with the calibration paramters listed
    make_validation_table(
            final_ranked_list,
            (calibration_lgm_precipitations, "LGM Precipitation Adjust"),
            (calibration_sliding_factors, "Sliding Factor"),
            (calibration_smb_melt_factors, "SMB Melt Factor"),
            (calibration_polar_amplification_adjustments, "PAF"),
            csv_filename=save_directory + "/" + OUTPUT_NAME + "_calibration_parameters_ranked.csv"
    )

    # Output and print LGM details
    make_validation_table(
            final_ranked_list,
            (lgm_area_difference_values, "Area Difference"),
            (percentage_area_diff_lgm, "Area Diff (%)"),
            (validation_area_lgm_dict, "Validation Area (km^2)"),
            (local_LGMs, "[LGM year, Simulated Area (km2)]"),
            csv_filename=save_directory + "/" + OUTPUT_NAME + "_lgm_area_rankings.csv",
            format_columns=[1,2,3]
    )
    
    # Output and print LGM extent details
    make_validation_table(
            final_ranked_list,
            (lgm_scores, "LGM Confusion Matrix (%) Score"),
            (critical_success_index, "Critical Success Index (%)"),
            (lgm_overestimation_km2, "LGM Overestimation (km^2)"),
            (lgm_underestiation_km2, "LGM Underestimation (km^2)"),
            (sum_of_over_under, "Over/Under Sum (km^2)"),
            (lgm_correct_presence_km2, "LGM Correct Presence (km^2)"),
            (lgm_correct_absence_km2, "LGM Correct Absence (km^2)"),
            csv_filename=save_directory + "/" + OUTPUT_NAME + "_lgm_detail_rankings.csv",
            format_columns=[3,4,5,6,7]
    )
    




def load_spesific_calibration_simulation(calibration_number, lgm_time_filename):
    """
    This method loads a specific shapefile from a linked directory (default paleo IGM result saving directory)
    """
    ensemble_path = SUBFOLDER_BASE_NAME + '_' + calibration_number 
    return gpd.read_file(os.path.expanduser(CALIBRATION_ENSEMBLE_ROOT_PATH + ensemble_path + RESULT_LINK_FOLDER + ensemble_path + '_result' + '/ice_extent_shape_files/' + lgm_time_filename + '.shp'))

def check_exist_spesific_calibration_simulation(calibration_number, lgm_time_filename):
    """
    Check if spesific shapefile exists (default paleo IGM result saving directory)
    """
    ensemble_path = SUBFOLDER_BASE_NAME + '_' + calibration_number 
    return exists(os.path.expanduser(CALIBRATION_ENSEMBLE_ROOT_PATH + ensemble_path + RESULT_LINK_FOLDER + ensemble_path + '_result' + '/ice_extent_shape_files/' + lgm_time_filename + '.shp'))

def validate_shapefiles_in_folders(last_simulation_number):
    """
    Validates that each simulation folder contains .shp files.
    Returns a tuple of (simulations_with_shapefiles, simulations_without_shapefiles).
    Prints warnings for folders without shapefiles.
    """
    simulations_with_shapefiles = []
    simulations_without_shapefiles = []
    
    print("Validating shapefile presence in simulation folders:")
    
    for simulation_index in range(1, last_simulation_number + 1):
        if simulation_index in SKIP_SIMULATION_NUMBER:
            continue
                
        simulation_number = str(simulation_index)
        ensemble_path = SUBFOLDER_BASE_NAME + '_' + simulation_number
        shapefile_directory = os.path.expanduser(CALIBRATION_ENSEMBLE_ROOT_PATH + ensemble_path + RESULT_LINK_FOLDER + ensemble_path + '_result' + '/ice_extent_shape_files/')
        
        # Check if directory exists
        if not os.path.exists(shapefile_directory):
            print(f"WARNING: Directory not found for simulation {simulation_number}: {shapefile_directory}")
            simulations_without_shapefiles.append(simulation_number)
            continue
            
        # Check for .shp files
        shp_files = glob.glob(os.path.join(shapefile_directory, "*.shp"))
        
        if len(shp_files) == 0:
            print(f"WARNING: No .shp files found in simulation {simulation_number} folder: {shapefile_directory}")
            simulations_without_shapefiles.append(simulation_number)
        else:
            print(f"✓ Simulation {simulation_number}: Found {len(shp_files)} shapefile(s)")
            simulations_with_shapefiles.append(simulation_number)
    
    print(f"\nSummary: {len(simulations_with_shapefiles)} folders with shapefiles, {len(simulations_without_shapefiles)} without")
    
    if len(simulations_with_shapefiles) == 0:
        print("ERROR: No shapefiles found in any simulation folder. Cannot proceed with analysis.")
        return None, simulations_without_shapefiles
    elif len(simulations_without_shapefiles) > 0:
        print(f"WARNING: Will proceed with analysis using {len(simulations_with_shapefiles)} simulations that have shapefiles.")
    
    return simulations_with_shapefiles, simulations_without_shapefiles

def get_calibration_simulation_parameters(calibration_number):
    """
    Takes calibration number (as a string) and returns the calibration simulations key parameters. 
    """
    ensemble_path = SUBFOLDER_BASE_NAME + '_' + calibration_number 
    with open(os.path.expanduser(CALIBRATION_ENSEMBLE_ROOT_PATH + ensemble_path + '/params.json'), 'r') as file:
        data  = json.load(file)
    
    # Get all the calibration paramters:
    calibration_lgm_precipitation = data["LGM_precip_adjustment"]
    calibration_sliding = data["iflo_init_slidingco"]
    calibration_smb_melt_factor = data["smb_melt_factors_calibration"]
    calibration_polar_amplification_adjustment = data["polar_amplification_adjustment"]
    
    return [calibration_lgm_precipitation, calibration_sliding, calibration_smb_melt_factor, calibration_polar_amplification_adjustment]

def create_excluded_simulations_table(excluded_simulations, save_directory):
    """
    Creates a table showing the parameters of excluded simulations.
    
    Args:
        excluded_simulations: List of simulation numbers that were excluded
        save_directory: Directory to save the output CSV
    """
    if not excluded_simulations:
        print("No excluded simulations to display.")
        return
    
    print(f"\nExcluded Simulations (missing ice shape files): {len(excluded_simulations)} simulations")
    
    excluded_lgm_precipitations = {} 
    excluded_sliding_factors = {}
    excluded_smb_melt_factors = {}
    excluded_polar_amplification_adjustments = {}
    excluded_reasons = {}
    
    for simulation_number in excluded_simulations:
        try:
            calibration_parameters = get_calibration_simulation_parameters(simulation_number)
            excluded_lgm_precipitations[simulation_number] = calibration_parameters[0]
            excluded_sliding_factors[simulation_number] = calibration_parameters[1]
            excluded_smb_melt_factors[simulation_number] = calibration_parameters[2]
            excluded_polar_amplification_adjustments[simulation_number] = calibration_parameters[3]
            excluded_reasons[simulation_number] = "Missing ice shape files"
        except Exception as e:
            print(f"WARNING: Could not read parameters for excluded simulation {simulation_number}: {e}")
            excluded_lgm_precipitations[simulation_number] = "N/A"
            excluded_sliding_factors[simulation_number] = "N/A"
            excluded_smb_melt_factors[simulation_number] = "N/A"
            excluded_polar_amplification_adjustments[simulation_number] = "N/A"
            excluded_reasons[simulation_number] = f"Missing files/parameters ({e})"
    
    # Create table for excluded simulations
    make_validation_table(
        excluded_simulations,
        (excluded_lgm_precipitations, "LGM Precipitation Adjust"),
        (excluded_sliding_factors, "Sliding Factor"), 
        (excluded_smb_melt_factors, "SMB Melt Factor"),
        (excluded_polar_amplification_adjustments, "PAF"),
        (excluded_reasons, "Exclusion Reason"),
        csv_filename=save_directory + "/" + OUTPUT_NAME + "_excluded_simulations.csv"
    )

# This method loads a csv file from the spesific result (calibration number) spesified
def get_spesific_calibration_present_day_volume(calibration_number, year=2000):
    # calibration number must be converted to two digit string (e.g. "08")
    ensemble_path = SUBFOLDER_BASE_NAME + '_' + calibration_number 
    result_csv_path = CALIBRATION_ENSEMBLE_ROOT_PATH + ensemble_path + RESULT_LINK_FOLDER + ensemble_path + '_result' + '/glacier_extent_and_volume.csv'
    result_dataframe = pd.read_csv(result_csv_path)

    row_index_of_target_year = result_dataframe.index[result_dataframe['time']  == year][0]
    volume = float(result_dataframe.loc[row_index_of_target_year, 'volume'])
    return volume

def get_mountain_range_validation_volume():
    volume = 0
    with open(PRESENT_DAY_VOLUME_PATH,'r') as file:
        volume_text = " ".join(line.rstrip() for line in file)
        volume = float(volume_text)
    return volume

def convert_year_to_filename(year):
    """Converts the year to time step format for the purpose of naming. e.g.:
    - ICE00000..shp (present-day: the year 2000) 
	- ICE00010.shp (100 years ago)
	- ICE00100.shp (1000 years ago)
	- ICE01000.shp (10.000 years ago) 
	- ICE13000.shp (130.000 years ago) 

    This functio. 
    """
    present_year = 2000            
    difference_to_present = 0 
    year = int(year)
    if year < 0:
        difference_to_present = abs(year) + present_year
    else:
        difference_to_present = present_year - year 

    timestep_number = difference_to_present/10

    # Takes the time_step string and creates a unique name with the timestep format: ICE00010
    time_step = int(timestep_number)
    with_leading_zeros = ("{:05d}".format(time_step))
    time_step_format_new_name = "ICE" + with_leading_zeros
    return time_step_format_new_name

def get_utm_crs(geometry):
    """Get UTM zone from geometry bounds"""
    bounds = geometry.total_bounds  # This gives a single array [minx, miny, maxx, maxy]
    
    center_lon = (bounds[0] + bounds[2]) / 2  # (minx + maxx) / 2
    center_lat = (bounds[1] + bounds[3]) / 2  # (miny + maxy) / 2
    
    utm_zone = int((center_lon + 180) / 6) + 1
    hemisphere = 'north' if center_lat >= 0 else 'south'
    
    utm_crs = CRS.from_dict({'proj': 'utm', 'zone': utm_zone, 'datum': 'WGS84', 'south': hemisphere == 'south'})
    return utm_crs

def get_local_lgm_for_each_calibration_simulation(utm_crs, start_lgm_range, end_lgm_range, time_step, last_simulation_number):
    # First validate which simulations have shapefiles
    valid_simulations, excluded_simulations = validate_shapefiles_in_folders(last_simulation_number)
    
    if valid_simulations is None:
        print("ERROR: No valid simulations found. Terminating analysis.")
        exit(1)
    
    local_lgm_year_per_calibration_simulation = {}

    # Loop through only the valid calibration simulations and get a max extent year for each
    for simulation_number in valid_simulations:
        lgm_range_areas = {}

        for lgm_year_step in range(start_lgm_range, end_lgm_range+1, time_step):
            lgm_year_filename = convert_year_to_filename(lgm_year_step)
            
            # Check if the specific file exists before trying to load it
            if not check_exist_spesific_calibration_simulation(simulation_number, lgm_year_filename):
                print(f"WARNING: File {lgm_year_filename}.shp not found for simulation {simulation_number}, skipping this timestep")
                continue
                
            time_step_extent = load_spesific_calibration_simulation(simulation_number, lgm_year_filename)
            time_step_area = time_step_extent.to_crs(utm_crs).area_km2.sum() # km^2    
            lgm_range_areas[lgm_year_step] = time_step_area

        if lgm_range_areas:  # Only process if we found at least one valid timestep
            lgm_year = max(lgm_range_areas, key=lgm_range_areas.get)
            max_area = lgm_range_areas[lgm_year]

            print(f"Simulation #{simulation_number}, LGM year: {lgm_year}, area: {max_area}")
            local_lgm_year_per_calibration_simulation[simulation_number] = [lgm_year, max_area]
        else:
            print(f"WARNING: No valid timestep data found for simulation {simulation_number}")
    
    return local_lgm_year_per_calibration_simulation, excluded_simulations

def validate_area_difference_at_lgm(local_lgm_year_areas, validation_data, utm_crs, last_simulation_number=None, validation_mask=None):
    area_differences = {}

    # Clip the validation data to mask if applicable:
    if use_validation_mask:
        print("Clipping validation data to mask...")
        validation_mask = validation_mask.to_crs(utm_crs)
        validation_data_clipped = validation_data.to_crs(utm_crs).clip(validation_mask) # clip validation to mask
        validation_area = validation_data_clipped.area.sum()/1_000_000 # km^2
    else:
        validation_area = validation_data.to_crs(utm_crs).area.sum()/1_000_000 # km^2 

    print("Performing area difference validation...")
    print(f"Validation area {validation_area} km^2")


    if use_validation_mask:
        # Calculate the simulation area masked:
        for simulation_number in local_lgm_year_areas.keys():
            local_lgm_year = local_lgm_year_areas[simulation_number][0] # dictionary format like '21': [-24000, 482.0],
            simulation_filename = convert_year_to_filename(local_lgm_year)

            simulation_shape_before_mask = load_spesific_calibration_simulation(simulation_number, simulation_filename).to_crs(utm_crs)
            simulation_shape = simulation_shape_before_mask.clip(validation_mask) # Clip simulation shape to the mask
            simulation_union = simulation_shape.geometry.union_all()
        
            local_lgm_area_masked = simulation_union.area/1_000_000 # km^2

            # compare area to validation data
            area_difference = abs(local_lgm_area_masked - validation_area)
            area_differences[simulation_number] = area_difference
    else:
        # Loops through simulations that have valid LGM data
        for simulation_number in local_lgm_year_areas.keys():
            local_lgm_area = local_lgm_year_areas[simulation_number][1] #'21': [-24000, 482.0],

            # compare area to validation data
            area_difference = abs(local_lgm_area - validation_area)
            area_differences[simulation_number] = area_difference

    return area_differences


def validate_confusion_matrix_at_lgm(local_lgm_year_areas, validation_shape, bounding_box, utm_crs, last_simulation_number=None, validation_mask=None):
    """
    This function computes a confusion matrix score based on simulation_filename, validation_data and the bounding box. 
    """

    simulation_scores = {}
    correct_presence_km2 = {}
    overestimation_km2 = {}
    underestimation_km2 = {}
    correct_absence_km2 = {}

    if use_validation_mask:
        validation_mask = validation_mask.to_crs(utm_crs)
        bounding_box = validation_mask.to_crs(utm_crs) # If using a mask, set the mask as the bounding box
        validation_shape = validation_shape.to_crs(utm_crs).clip(validation_mask) # clip validation to mask
    else: 
        bounding_box = bounding_box.to_crs(utm_crs)
        validation_shape = validation_shape.to_crs(utm_crs)

    validation_union = validation_shape.union_all() # .uinion_all() gives the union of all the smaller polygons in the set
    bounding_box_union = bounding_box.union_all()

    print("Performing confusion matrix validation...")

    # Loop through simulations that have valid LGM data
    for simulation_number in local_lgm_year_areas.keys():
        local_lgm_year = local_lgm_year_areas[simulation_number][0] # dictionary format like '21': [-24000, 482.0],
        simulation_filename = convert_year_to_filename(local_lgm_year)

        simulation_shape = load_spesific_calibration_simulation(simulation_number, simulation_filename).to_crs(utm_crs)
        if use_validation_mask:
            simulation_shape = simulation_shape.clip(validation_mask)

        simulation_union = simulation_shape.geometry.union_all()

        # Get intersect of simulation_shape and validation_shape 
        correct_presence = simulation_union.intersection(validation_union) 
        correct_presence = correct_presence.area / 1_000_000 # km^2
        correct_presence_km2[simulation_number] = correct_presence

        # Get simulation_shape - validation_shape
        simulation_overestimate = simulation_union.difference(validation_union)
        simulation_overestimate = simulation_overestimate.area / 1_000_000
        overestimation_km2[simulation_number] = simulation_overestimate

        # Get validation_shape - simulation_shape
        simulation_underestimate = validation_union.difference(simulation_union) 
        simulation_underestimate  = simulation_underestimate.area / 1_000_000
        underestimation_km2[simulation_number] = simulation_underestimate

        # Get the correct absence of ice by bounding box - uinion of validation and simulation
        correct_absence = bounding_box_union.difference(simulation_union.union(validation_union))
        correct_absence = correct_absence.area / 1_000_000
        correct_absence_km2[simulation_number] = correct_absence

        # Calculate the final score of the confusion matrix and add it to the dictionary
        total_area = correct_presence + correct_absence + simulation_underestimate + simulation_overestimate
        correct_area = correct_presence + correct_absence
        accuracy_score = correct_area / total_area

        simulation_scores[simulation_number] = accuracy_score

    return simulation_scores, correct_presence_km2, overestimation_km2, underestimation_km2, correct_absence_km2


def validate_critical_success_index_at_lgm(local_lgm_year_areas, validation_shape, bounding_box, utm_crs, last_simulation_number=None, validation_mask=None):
    """
    This function computes a confusion matrix score based on simulation_filename, validation_data and the bounding box. 
    """
    simulation_scores = {}
    correct_presence_km2 = {}
    overestimation_km2 = {}
    underestimation_km2 = {}
    correct_absence_km2 = {}

    if use_validation_mask:
        print("Clipping to validation mask...")
        validation_mask = validation_mask.to_crs(utm_crs)
        bounding_box = validation_mask.to_crs(utm_crs) # If using a mask, set the mask as the bounding box
        validation_shape = validation_shape.to_crs(utm_crs).clip(validation_mask) # clip validation to mask
    else: 
        bounding_box = bounding_box.to_crs(utm_crs)
        validation_shape = validation_shape.to_crs(utm_crs)


    validation_union = validation_shape.union_all() # .uinion_all() gives the union of all the smaller polygons in the set
    bounding_box_union = bounding_box.union_all()

    print("Performing critical success index validation...")

    # Loop through simulations that have valid LGM data
    for simulation_number in local_lgm_year_areas.keys():
        local_lgm_year = local_lgm_year_areas[simulation_number][0] # dictionary format like '21': [-24000, 482.0],
        simulation_filename = convert_year_to_filename(local_lgm_year)

        simulation_shape = load_spesific_calibration_simulation(simulation_number, simulation_filename).to_crs(utm_crs)
        if use_validation_mask:
            simulation_shape = simulation_shape.clip(validation_mask)

        simulation_union = simulation_shape.geometry.union_all()

        # Get intersect of simulation_shape and validation_shape 
        correct_presence = simulation_union.intersection(validation_union) 
        correct_presence = correct_presence.area / 1_000_000 # km^2
        correct_presence_km2[simulation_number] = correct_presence

        # Get simulation_shape - validation_shape
        simulation_overestimate = simulation_union.difference(validation_union)
        simulation_overestimate = simulation_overestimate.area / 1_000_000
        overestimation_km2[simulation_number] = simulation_overestimate

        # Get validation_shape - simulation_shape
        simulation_underestimate = validation_union.difference(simulation_union) 
        simulation_underestimate  = simulation_underestimate.area / 1_000_000
        underestimation_km2[simulation_number] = simulation_underestimate

        # Calculate the final score of the critical sucess index and add it to the dictionary
        critical_success_index = correct_presence / (correct_presence + simulation_overestimate + simulation_underestimate)
        simulation_scores[simulation_number] = critical_success_index

    return simulation_scores

def make_validation_table(ranking: List, *dict_pairs: Tuple[Dict, str], 
                          csv_filename: str = "full_validation_results.csv", format_columns: List[int] = None):
    """
    Create a table from arbitrary number of dictionaries and a ranking list.
    
    Args:
        ranking: List of simulation numbers in desired order (required)
        *dict_pairs: Variable number of (dictionary, name) tuples
        csv_filename: Name for the output CSV file
        
    Example usage:
        create_full_validation_table(
            ranking=[1, 2, 3],
            (dict1, "Method A"),
            (dict2, "Method B"), 
            (dict3, "Method C")
        )
    """
    if not dict_pairs:
        raise ValueError("At least one dictionary pair must be provided")
    
    # Prepare headers
    headers = ["Simulation"] + [name for _, name in dict_pairs]
    
    # Prepare data rows
    rows = []
    for sim in ranking:
        row = [str(sim)]
        for dict_data, _ in dict_pairs:
            row.append(str(dict_data.get(sim, "N/A")))
        rows.append(row)
    
    # Print table to terminal
    print_table_to_terminal(headers, rows, format_columns)
    
    # Save to CSV
    save_table_to_csv(headers, rows, csv_filename)
    
    print(f"\nTable saved to '{csv_filename}'")

def print_table_to_terminal(headers: List[str], rows: List[List[str]], format_columns: List[int] = None, max_header_width: int = 20):
    """
    Print a formatted table to terminal.
    
    Args:
        headers: Column headers
        rows: Data rows
        format_columns: List of column indices to format as floats (0-based). 
                       None means format all columns.
        max_header_width: Maximum width for header text before wrapping (default: 20)
    """
    
    def wrap_text(text: str, max_width: int) -> List[str]:
        """Wrap text into multiple lines if it exceeds max_width."""
        if len(text) <= max_width:
            return [text]
        
        words = text.split()
        lines = []
        current_line = []
        current_length = 0
        
        for word in words:
            word_length = len(word)
            # +1 for space between words
            needed_length = word_length if not current_line else current_length + 1 + word_length
            
            if needed_length <= max_width:
                current_line.append(word)
                current_length = needed_length
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]
                current_length = word_length
        
        if current_line:
            lines.append(' '.join(current_line))
        
        return lines
    
    # Wrap headers
    wrapped_headers = [wrap_text(header, max_header_width) for header in headers]
    max_header_lines = max(len(h) for h in wrapped_headers)
    
    # Calculate column widths (considering both headers and data)
    col_widths = []
    for col_idx in range(len(headers)):
        # Max width from wrapped header lines
        header_width = max(len(line) for line in wrapped_headers[col_idx])
        # Max width from data rows
        data_width = max(len(row[col_idx]) for row in rows) if rows else 0
        col_widths.append(max(header_width, data_width))
    
    # Create separator line
    separator = "|" + "|".join("-" * (width + 2) for width in col_widths) + "|"
    
    # Print table
    print("\n" + separator)
    
    # Print headers (with wrapping)
    for line_idx in range(max_header_lines):
        header_row = "|"
        for col_idx, wrapped_header in enumerate(wrapped_headers):
            # Get the line if it exists, otherwise use empty string
            line_text = wrapped_header[line_idx] if line_idx < len(wrapped_header) else ""
            header_row += f" {line_text:<{col_widths[col_idx]}} |"
        print(header_row)
    
    print(separator)
    
    # Print data rows
    for row in rows:
        data_row = "|"
        for i, cell in enumerate(row):
            # Only format if this column is in format_columns
            if format_columns and i in format_columns:
                try:
                    formatted_cell = f"{float(cell):.2f}"
                except (ValueError, TypeError):
                    formatted_cell = cell
            else:
                formatted_cell = cell
            data_row += f" {formatted_cell:<{col_widths[i]}} |"        
        print(data_row)
    
    print(separator)

def save_table_to_csv(headers: List[str], rows: List[List[str]], filename: str):
    """Save table data to CSV file."""
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(headers)
        writer.writerows(rows)


def combine_ranked_lists(*lists, weights=None):
    """
    Combines multiple ranked lists into a single ranked list using weighted averaging.
    
    Args:
        *lists: Variable number of ranked lists. Each list contains items in order
                from highest rank (position 0) to lowest rank (last position).
        weights: Optional list of weights for each input list. If None, all lists
                 are weighted equally. Weights will be normalized to sum to 1.
    
    Returns:
        A list of items sorted by their combined weighted rank (best to worst).
    
    Example:
        >>> list1 = ['3', '2', '12', '1']
        >>> list2 = ['2', '3', '1', '12']
        >>> combine_ranked_lists(list1, list2)
        ['2', '3', '1', '12']
        >>> combine_ranked_lists(list1, list2, weights=[0.7, 0.3])
        ['3', '2', '1', '12']
    """
    if not lists:
        return []
    
    num_lists = len(lists)
    
    # Set default weights if not provided
    if weights is None:
        weights = [1.0 / num_lists] * num_lists
    else:
        if len(weights) != num_lists:
            raise ValueError(f"Number of weights ({len(weights)}) must match number of lists ({num_lists})")
        # Normalize weights to sum to 1
        total_weight = sum(weights)
        weights = [w / total_weight for w in weights]
    
    # Calculate weighted average rank for each item
    item_scores = {}
    
    for list_idx, ranked_list in enumerate(lists):
        weight = weights[list_idx]
        for rank, item in enumerate(ranked_list):
            # rank 0 is best, so lower numbers are better
            if item not in item_scores:
                item_scores[item] = 0
            item_scores[item] += rank * weight
    
    # Sort items by their weighted average rank (lower is better)
    sorted_items = sorted(item_scores.items(), key=lambda x: x[1])
    
    return [item for item, score in sorted_items]

def dict_to_ranked_list(score_dict, reverse=True):
    """
    Convert a dictionary of scores into a ranked list of items.
    
    Args:
        score_dict: Dictionary mapping item IDs to scores 
                    (e.g., {'1': 0.995, '2': 0.998, '3': 0.992, ...})
        reverse: If True, higher scores are better (rank first).
                 If False, lower scores are better (rank first).
    
    Returns:
        List of item IDs (as strings) in ranked order from best to worst.
        
    Example:
        >>> scores = {'1': 0.95, '2': 0.98, '3': 0.92, '4': 0.99}
        >>> dict_to_ranked_list(scores, reverse=True)
        ['4', '2', '1', '3']  # Item '4' has highest score (0.99)
    """
    # Sort items by their scores
    sorted_items = sorted(score_dict.items(), key=lambda x: x[1], reverse=reverse)
    # Return just the item IDs in ranked order
    return [item_id for item_id, score in sorted_items]

if __name__ == "__main__":
    main()
