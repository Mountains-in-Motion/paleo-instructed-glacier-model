"""
Validation procedure for IGM paleo glacier simulations. This script does:
        1. Checks each calibration simulation for the largest exent within the LGM range
        2. Runs three different validation methods
        3. Prints the combined results and outputs .csv files describing the combined ranked validations results
sjurbarndon@proton.me
"""

import geopandas as gpd
import pandas as pd
import json
import csv
import os
from shapely.geometry import Polygon
from os.path import exists
from typing import Dict, List, Tuple, Any
from pyproj import CRS



# CHANGE THESE PER VALIDATION:

OUTPUT_NAME="sierra_nevada_500m"
VALIDATION_BASE_PATH="../../data/validation/6_sierra_nevada/"
BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/6_sierra_nevada/north_america_sierra_nevada_bb.shp" # full path to the bounding box

CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/sierra_nevada_500m_full_calibration_ensemble/"
CURRENT_ENSEMBLE_NAME="sierra_nevada_500m_full_calibration" # the folder name used in the `igm_run/` directory 

RESULT_LINK_FOLDER="/results/"
NUMBER_OF_SIMS = 27
SKIP_SIM_NUMBERS = []
use_validation_mask=False

# OUTPUT_NAME="albertine_rift_ruwenzori_new_paf"
# VALIDATION_BASE_PATH="../../data/validation/8_albertine_rift/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/8_albertine_rift/albertine_rift_ruwenzori_bb.shp" # full path to the bounding box
#
# # CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/ruwenzori_500m_full_calibration_ensemble/"
# CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/ruwenzori_new_paf/"
# CURRENT_ENSEMBLE_NAME="ruwenzori_500m_full_calibration" # the folder name used in the `igm_run/` directory 
#
# RESULT_LINK_FOLDER="/results/"
# NUMBER_OF_SIMS = 27
# use_validation_mask=False

# OUTPUT_NAME="east_african_rift"
# VALIDATION_BASE_PATH="../../data/validation/4_east_aftican_rift/"
# CURRENT_ENSEMBLE_NAME="east_african_rift_500m_full_calibration" # the folder name used in the `igm_run/` directory 
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/4_east_african_rift/east_african_rift_full_bb.shp" # full path to the bounding box
# CALIBRATION_ENSEMBLE_BASE_PATH="~/internal/saga_results/east_african_rift_full_calibration/"
# RESULT_LINK_FOLDER="/results/"

# OUTPUT_NAME="caucasus_500m_full_test_expanded_2"
# VALIDATION_BASE_PATH="../../data/validation/5_caucasus/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/5_caucasus/caucasus_bb.shp" # full path to the bounding box
# CURRENT_ENSEMBLE_NAME="caucasus_500m_full_calibration" # the folder name used in the `igm_run/` directory 
# CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/caucasus_500_full_calibration/caucasus_500m_full_calibration_ensemble/caucasus_500m_full_calibration_ensemble/"
# RESULT_LINK_FOLDER="/results/"
# NUMBER_OF_SIMS = 60
# use_validation_mask=False


# OUTPUT_NAME="northern_andes_ecuadorian_cordilleras_new_validation_method"
# VALIDATION_BASE_PATH="../../data/validation/1_northern_andes/northern_andes_ecuadorian_cordilleras/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/1_northern_andes/northern_andes_ecuadorian_cordilleras_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/ecuadorian_cordilleras_500m_full_calibration_ensemble/"
# CURRENT_ENSEMBLE_NAME="ecuadorian_cordilleras_500m_full_calibration" # the folder name used in the `igm_run/` directory 
#
# RESULT_LINK_FOLDER="/results/"
# NUMBER_OF_SIMS = 27

# OUTPUT_NAME="east_and_merida_500m_full"
# VALIDATION_BASE_PATH="../../data/validation/1_northern_andes/northern_andes_eastern_cordillera/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/1_northern_andes/northern_andes_east_cordillera_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/eastern_cord_and_merida_500m_full_calibration_ensemble/"
# CURRENT_ENSEMBLE_NAME="eastern_cord_and_merida_500m_full_calibration" # the folder name used in the `igm_run/` directory 
#
# RESULT_LINK_FOLDER="/results/"
# NUMBER_OF_SIMS = 27

# OUTPUT_NAME="northern_andes_santa_marta"
# VALIDATION_BASE_PATH="../../data/validation/1_northern_andes/northern_andes_santamarta/"
# CURRENT_ENSEMBLE_NAME="santa_marta_500m_full_calibration" # the folder name used in the `igm_run/` directory 
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/1_northern_andes/northern_andes_santa_marta_bb.shp" # full path to the bounding box
# CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/santa_marta_500m_full_calibration_ensemble/"
# RESULT_LINK_FOLDER="/results/"

# OUTPUT_NAME="northern_andes_wc_cordillera"
# VALIDATION_BASE_PATH="../../data/validation/1_northern_andes/northern_andes_ws_cordilleras/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/1_northern_andes/northern_andes_ws_cordillera_bb.shp" # full path to the bounding box
# CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/west_central_cordilleras_500m_full_calibration_ensemble/"
# CURRENT_ENSEMBLE_NAME="west_central_cordilleras_500m_full_calibration" # the folder name inside directory above, sans _# 
# RESULT_LINK_FOLDER="/results/"


# OUTPUT_NAME="semien_mountains_500m_full_test_2"
# VALIDATION_BASE_PATH="../../data/validation/3_ethiopian_highlands/ethiopian_highlands_semien_mountains/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/3_ethiopian_highlands/ethiopia_semien_bb.shp" # full path to the bounding box
# CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/semien_mountains_500m_full_calibration_ensemble/"
# CURRENT_ENSEMBLE_NAME="semien_mountains_500m_full_calibration" # the folder name inside directory above, sans _# 
# RESULT_LINK_FOLDER="/results/"
# NUMBER_OF_SIMS = 27
# use_validation_mask=False

# OUTPUT_NAME="mount_kenya_and_kilimanjaro_500m_newpaf_expanded"
# VALIDATION_BASE_PATH="../../data/validation/4_east_african_rift/mount_kenya_and_kilimanjaro/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/4_east_african_rift/mount_kenya_and_kilimanjaro_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/mount_kenya_and_kilimanjaro_500m_full_calibration_ensemble/"
# CURRENT_ENSEMBLE_NAME="mount_kenya_and_kilimanjaro_500m_full_calibration" # the folder name inside directory above, sans _# 
#
# RESULT_LINK_FOLDER="/results/"
# NUMBER_OF_SIMS = 54
# SKIP_SIM_NUMBERS = []
# use_validation_mask=True

# OUTPUT_NAME="mount_kenya_and_kilimanjaro_500m_with_original_paf"
# VALIDATION_BASE_PATH="../../data/validation/4_east_african_rift/mount_kenya_and_kilimanjaro/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/4_east_african_rift/mount_kenya_and_kilimanjaro_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/mount_kenya_and_kilimanjaro_500m_full_calibration_ensemble/"
# CURRENT_ENSEMBLE_NAME="mount_kenya_and_kilimanjaro_500m_full_calibration" # the folder name inside directory above, sans _# 
#
# RESULT_LINK_FOLDER="/results/"
# NUMBER_OF_SIMS = 27
# SKIP_SIM_NUMBERS = []
# use_validation_mask=True


# OUTPUT_NAME="south_central_andes_only_nine"
# VALIDATION_BASE_PATH="../../data/validation/2_central_andes/south_central_andes/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/2_central_andes/south_central_andes/south_central_andes_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/only_nine_south_central_andes/"
# CURRENT_ENSEMBLE_NAME="south_central_andes_500m_full_calibration" # the folder name inside directory above, sans _# 
#
# RESULT_LINK_FOLDER="/results/"
# NUMBER_OF_SIMS = 36
# SKIP_SIM_NUMBERS = [1,2,3,4,5,7,13,14,15,16,17,18,19,20,21,22,25,26,27,28,29,30,31,32,33,34,35]
# use_validation_mask=False

# OUTPUT_NAME="south_central_andes_500m_v3_full_calibration_2_fix" # the fix (chaning bb path to v3) did nothing.
# VALIDATION_BASE_PATH="../../data/validation/2_central_andes/south_central_andes_v3/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/2_central_andes/south_central_andes_v3/south_central_andes_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/south_central_andes_500m_v3_full_calibration_ensemble/"
# CURRENT_ENSEMBLE_NAME="south_central_andes_500m_v3_full_calibration" # the folder name inside directory above, sans _# 
#
# RESULT_LINK_FOLDER="/results/"
# NUMBER_OF_SIMS = 27
# SKIP_SIM_NUMBERS = []
# use_validation_mask=False


# OUTPUT_NAME="north_central_andes_v2_full_ensemble"
# VALIDATION_BASE_PATH="../../data/validation/2_central_andes/north_central_andes_v2/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/2_central_andes/north_central_andes_v2/north_central_andes_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/north_central_andes_v2_full_calibration_ensemble/"
# CURRENT_ENSEMBLE_NAME="north_central_andes_500m_v2_full_calibration" # the folder name inside directory above, sans _# 
#
# RESULT_LINK_FOLDER="/results/"
# NUMBER_OF_SIMS = 27
# SKIP_SIM_NUMBERS = []
# use_validation_mask=False


# OUTPUT_NAME="centre_central_andes_v3_full_ensemble"
# VALIDATION_BASE_PATH="../../data/validation/2_central_andes/centre_central_andes_v3/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/2_central_andes/centre_central_andes_v3/centre_central_andes_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/centre_central_andes_500m_v3_full_calibration_ensemble/"
# CURRENT_ENSEMBLE_NAME="centre_central_andes_500m_v3_full_calibration" # the folder name inside directory above, sans _# 
#
# RESULT_LINK_FOLDER="/results/"
# NUMBER_OF_SIMS = 27
# SKIP_SIM_NUMBERS = []
# use_validation_mask=False

# OUTPUT_NAME="mount_elgon_500m_full"
# VALIDATION_BASE_PATH="../../data/validation/4_east_african_rift/mount_elgon/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/4_east_african_rift/mount_elgon_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/mount_elgon_500m_full_calibration_ensemble/"
# CURRENT_ENSEMBLE_NAME="mount_elgon_500m_full_calibration" # the folder name inside directory above, sans _# 
#
# RESULT_LINK_FOLDER="/results/"
# NUMBER_OF_SIMS = 27
# use_validation_mask=False

# OUTPUT_NAME="southern_ethiopian_highlands_precal"
# VALIDATION_BASE_PATH="../../data/validation/3_ethiopian_highlands/ethiopian_highlands_southern_etiopian_highlands/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/4_east_african_rift/mount_elgon_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/southern_ethiopian_highlands_precal_ensemble/"
# CURRENT_ENSEMBLE_NAME="southern_ethiopian_highlands_pre_calibration" # the folder name inside directory above, sans _# 
#
# RESULT_LINK_FOLDER="/results/"
# NUMBER_OF_SIMS = 27
# use_validation_mask=False

# OUTPUT_NAME="pyrenees_500m_expanded_2"
# VALIDATION_BASE_PATH="../../data/validation/7_european_alps/pyrenees/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/7_european_alps/pyrenees_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/pyrenees_500m_full_calibration_ensemble/"
# CURRENT_ENSEMBLE_NAME="pyrenees_500m_full_calibration" # the folder name inside directory above, sans _# 
#
# RESULT_LINK_FOLDER="/results/"
# NUMBER_OF_SIMS = 81
# SKIP_SIM_NUMBERS = []
# use_validation_mask=False


# OUTPUT_NAME="alps_500m_full_added_sims"
# VALIDATION_BASE_PATH="../../data/validation/7_european_alps/european_alps/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/7_european_alps/european_alps_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/alps_500m_full_calibration_ensemble/"
# CURRENT_ENSEMBLE_NAME="alps_500m_full_calibration" # the folder name inside directory above, sans _# 
#
# RESULT_LINK_FOLDER="/results/"
# NUMBER_OF_SIMS = 54
# SKIP_SIM_NUMBERS = [27, 52, 53]
# use_validation_mask=False

# OUTPUT_NAME="bale_mountains_500m_full"
# VALIDATION_BASE_PATH="../../data/validation/3_ethiopian_highlands/ethiopian_highlands_sarte_yetarara/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/3_ethiopian_highlands/sarte_yeterara_seh_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/bale_mountains_500m_full_calibration_ensemble/"
# CURRENT_ENSEMBLE_NAME="bale_mountains_500m_full_calibration" # the folder name inside directory above, sans _# 
#
# RESULT_LINK_FOLDER="/results/"
# NUMBER_OF_SIMS = 27
# use_validation_mask=False

# OUTPUT_NAME="ahmar_mountains_expanded_bounding_500m_full"
# VALIDATION_BASE_PATH="../../data/validation/3_ethiopian_highlands/ethiopian_highlands_ahmar_mountains/"
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/3_ethiopian_highlands/ahmar_mountains_expanded_bb.shp" # full path to the bounding box
#
# CALIBRATION_ENSEMBLE_BASE_PATH="~/external/saga_results/ahmar_mountains_expanded_500m_full_calibration_ensemble/"
# CURRENT_ENSEMBLE_NAME="ahmar_mountains_expanded_500m_full_calibration" # the folder name inside directory above, sans _# 
#
# RESULT_LINK_FOLDER="/results/"
# NUMBER_OF_SIMS = 27
# use_validation_mask=True

# Specify the local LGM time range 
LOCAL_LGM_RANGE_START = -35000
LOCAL_LGM_RANGE_END = -18000
LGM_RANGE_TIMESTEP = 100
REDO_LGM_SEARCH = True
LOCAL_PRESENT_DAY_TIME = 2000


# Keep these as is:
LGM_VALIDATION_PATH = VALIDATION_BASE_PATH + "lgm_validation.shp"
PRESENT_DAY_VALIDATION_PATH = VALIDATION_BASE_PATH + "present_day_validation.shp"
PRESENT_DAY_VOLUME_PATH = VALIDATION_BASE_PATH + "present_day_volume_km3.txt"

def main():
    """
    This script takes a data paths variables as constants and produces a ranked (wheighted) list of simulations in a calibration ensemble for Paleo IGM.

    """
    current_directory = os.getcwd()
    local_save_directory = OUTPUT_NAME + '_calibration_rankings'
    save_directory = os.path.join(current_directory, local_save_directory)    
    if not os.path.exists(save_directory):
        os.makedirs(save_directory)
  
    # convert times to file name convention:
    present_day_filename = convert_year_to_filename(LOCAL_PRESENT_DAY_TIME)

    # ---- Loading validation data 
    # load files from calibration ensemble
    bounding_box = gpd.read_file(BOUNDING_BOX_PATH)
    validation_present_day = gpd.read_file(PRESENT_DAY_VALIDATION_PATH)
    validation_lgm = gpd.read_file(LGM_VALIDATION_PATH)

    if use_validation_mask:
        validation_mask = gpd.read_file(VALIDATION_BASE_PATH + "validation_mask.shp")
    else:
        validation_mask = None

    # Get the UTM projection of the validation data and the 
    local_mountain_range_utm_crs = get_utm_crs(validation_lgm)

    # Get the dictionary of local LGM year step and max extent area
    print("Calibration Ensemble LGM area analysis...")
    local_LGMs = load_dict_from_csv(save_directory + "/" + OUTPUT_NAME+"_lgm_year.csv")
    if local_LGMs == None or REDO_LGM_SEARCH: 
        # Perform analysis if scv does not exist yet
        print("\nFinding local LGM year for " + OUTPUT_NAME + ":")
        local_LGMs = get_local_lgm_for_each_calibration_simulation(local_mountain_range_utm_crs, LOCAL_LGM_RANGE_START, LOCAL_LGM_RANGE_END, LGM_RANGE_TIMESTEP)
        save_dict_to_csv(local_LGMs, save_directory + "/" + OUTPUT_NAME+"_lgm_year.csv")

    # print("\nLOCAL LGMs test:")
    # print(local_LGMs)
    # print("\n OVER")

    # ---- Run validation methods to get indevidual ranked lists
    if SKIP_SIM_NUMBERS:
        print(f"Skipping simulation numbers: {SKIP_SIM_NUMBERS}")
    print("\nStarting Validation...\n")
    
    ########################################### 
    ###  Validate method 1: Area Difference ### 
    ########################################### 

    print("Area difference at LGM:")
    lgm_area_difference_values = validate_area_difference_at_lgm(local_LGMs, validation_lgm, local_mountain_range_utm_crs, validation_mask=validation_mask)
    lgm_area_difference_rank = dict_to_ranked_list(lgm_area_difference_values, reverse=False) #Lower value is better

    print("\nArea difference at Present Day:")
    present_day_area_difference_values = validate_area_difference_at_present(present_day_filename, validation_present_day, local_mountain_range_utm_crs)
    present_day_area_difference_rank = dict_to_ranked_list(present_day_area_difference_values, reverse=False) #Lower is better

    # Get validation area sum #TODO: don't do this inside the function later
    validation_area_lgm = validation_lgm.to_crs(local_mountain_range_utm_crs).area.sum()/1_000_000 # km^2
    validation_area_present_day = validation_present_day.to_crs(local_mountain_range_utm_crs).area.sum()/1_000_000 # km^2

    # Get dictionary to print the validtion area in the result table
    validation_area_lgm_dict= {str(i): validation_area_lgm for i in range(1, NUMBER_OF_SIMS+1) if i not in SKIP_SIM_NUMBERS}
    validation_area_present_day_dict = {str(i): validation_area_present_day for i in range(1, NUMBER_OF_SIMS+1) if i not in SKIP_SIM_NUMBERS}
 
    # Calculate percentage "score". Calculated by the area difference percentage in comparison to the validation area:
    percentage_area_diff_lgm = calculate_score_percentage_to_comparison(lgm_area_difference_values, validation_area_lgm)
    percentage_area_diff_present_day = calculate_score_percentage_to_comparison(present_day_area_difference_values, validation_area_present_day)
    print(f"rank: {lgm_area_difference_rank}")

    print(f"percent score : {percentage_area_diff_lgm}")

    ########################################### 
    ### Validate method 2: Confusion Matrix ###
    ########################################### 

    print("\nNext method:\n")
    lgm_confusion_matrix_scores, lgm_correct_presence_km2, lgm_overestimation_km2, lgm_underestimation_km2, lgm_correct_absence_km2 = validate_confusion_matrix_at_lgm(local_LGMs, validation_lgm, bounding_box, local_mountain_range_utm_crs, validation_mask=validation_mask) 
    present_day_confusion_matrix_scores, present_day_correct_presence_km2, present_day_overestimation_km2, present_day_underestimation_km2, present_day_correct_absence_km2 = validate_confusion_matrix_at_present(present_day_filename, validation_present_day, bounding_box, local_mountain_range_utm_crs) 
    
    lgm_confusion_matrix_rank = dict_to_ranked_list(lgm_confusion_matrix_scores)
    present_day_confusion_matrix_rank = dict_to_ranked_list(present_day_confusion_matrix_scores)

    # Calculate LGM Percentage scores (compared to validation area)
    percentage_correct_presence_lgm = {key: value / validation_area_lgm * 100 for key, value in lgm_correct_presence_km2.items()}
    percentage_overestimation_lgm = {key: value / validation_area_lgm * 100 for key, value in lgm_overestimation_km2.items()}
    percentage_underestimation_lgm = {key: value / validation_area_lgm * 100 for key, value in lgm_underestimation_km2.items()}

    bounding_box_local_crs = bounding_box.to_crs(local_mountain_range_utm_crs)
    validation_lgm_local_crs = validation_lgm.to_crs(local_mountain_range_utm_crs)

    bounding_box_local_union = bounding_box_local_crs.union_all()
    validation_lgm_local_union = validation_lgm_local_crs.union_all()

    area_of_validation_absence_geometry = bounding_box_local_union.difference(validation_lgm_local_union)
    area_of_validation_absence_area_km2 = area_of_validation_absence_geometry.area / 1_000_000 # km2
    percentage_correct_absence_lgm = {key: value / area_of_validation_absence_area_km2 * 100 for key, value in lgm_correct_absence_km2.items()}


    # Calculate Present Day Percentage scores (compared to validation area)
    percentage_correct_presence_pd = {key: value / validation_area_present_day* 100 for key, value in present_day_correct_presence_km2.items()}
    percentage_overestimation_pd = {key: value / validation_area_present_day * 100 for key, value in present_day_overestimation_km2.items()}
    percentage_underestimation_pd = {key: value / validation_area_present_day * 100 for key, value in present_day_underestimation_km2.items()}

    validation_pd_local_crs = validation_present_day.to_crs(local_mountain_range_utm_crs)
    validation_pd_local_union = validation_pd_local_crs.union_all()
    area_of_validation_absence_geometry_pd = bounding_box_local_union.difference(validation_pd_local_union)
    area_of_validation_absence_area_pd_km2 = area_of_validation_absence_geometry_pd.area / 1_000_000 # km2

    percentage_correct_absence_pd = {key: value / area_of_validation_absence_area_pd_km2 * 100 for key, value in present_day_correct_absence_km2.items()}

    ########################################### 
    ### Validate method 3: Volume           ###
    ########################################### 

    print("\nNext method:\n")
    simulation_volume_values, volume_difference_values = validate_volume_difference()
    volume_difference_rank = dict_to_ranked_list(volume_difference_values, reverse=False) # Lower values are better

    # Get dictionary to print the validtion volume in the result table
    validation_volume_value = get_mountain_range_validation_volume()
    validation_dict = {str(i): validation_volume_value for i in range(1, NUMBER_OF_SIMS+1) if i not in SKIP_SIM_NUMBERS}

    #TODO: Calcuclate percentage score for volume (this does not work): 
    if validation_volume_value != 0:
        percentage_volume_score= {key: value / validation_volume_value * 100 for key, value in volume_difference_values.items()}
    else: 
        percentage_volume_score = {key: 0.0 for key in simulation_volume_values.keys()}

    ################################################# 
    ### Validate method 4: Critical Success Index ###
    ################################################# 

    print("\nNext method:\n")
    lgm_csi_scores = validate_critical_success_index_at_lgm(local_LGMs, validation_lgm, bounding_box, local_mountain_range_utm_crs, last_simulation_number=NUMBER_OF_SIMS, validation_mask=validation_mask)

    if validation_volume_value != 0:
        present_day_csi_scores = validate_critical_success_index_at_present(present_day_filename, validation_present_day, local_mountain_range_utm_crs, last_simulation_number=NUMBER_OF_SIMS)
    else:
        present_day_csi_scores = {key: 100.0 if value == 0 else 0.0 for key, value in simulation_volume_values.items()}
    
    lgm_csi_rank = dict_to_ranked_list(lgm_csi_scores)
    present_day_csi_rank = dict_to_ranked_list(present_day_csi_scores)

    ########################################### 
    ### Combine all rankings to one list    ###
    ########################################### 
    final_ranked_list = combine_ranked_lists(lgm_area_difference_rank, 
                                             present_day_area_difference_rank,
                                             lgm_confusion_matrix_rank,
                                             present_day_confusion_matrix_rank,
                                             volume_difference_rank,
                                             lgm_csi_rank,
                                             present_day_csi_rank,
                                             weights=[0, 0, 1/5, 1/5, 1/5, 1/5, 1/5])
                                             # weights=[0, 0, 1/2, 0, 0, 1/2, 0])
   
    print(f"\nFinal ranked list: {final_ranked_list}")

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

    ########################################
    ### Print and Output ranking tables  ###
    ########################################

    # RANK and CALIBRATION PARAMETERS
    make_validation_table(
            final_ranked_list,
            (calibration_lgm_precipitations, "LGM Precipitation Adjust"),
            (calibration_sliding_factors, "Sliding Factor"),
            (calibration_smb_melt_factors, "SMB Melt Factor"),
            (calibration_polar_amplification_adjustments, "PAF"),
            csv_filename=save_directory + "/" + OUTPUT_NAME + "_calibration_parameters_ranked.csv",
            format_columns=[4]
    )

    # Output and print summary validation table
    make_validation_table(
            final_ranked_list,
            (lgm_csi_scores, "Critical Success Index LGM (%)"),
            (present_day_csi_scores, "Critical Success Index Present Day (%)"),
            (lgm_area_difference_values,"Area Difference LGM (km^2)"),
            (present_day_area_difference_values,"Area Difference Present Day (km^2)"),
            (lgm_confusion_matrix_scores,"Confusion Matrix LGM (%)"),
            (present_day_confusion_matrix_scores,"Confusion Matrix Present Day (%)"),
            (volume_difference_values,"Volume Difference (km^3)"),
            csv_filename=save_directory + "/" + OUTPUT_NAME + "_summary_rankings.csv",
            # format_columns=[3,4,7]
    )
    # Output and print summary validationtable for percentages
    make_validation_table(
            final_ranked_list,
            (lgm_area_difference_values,"Area difference LGM (km^2)"),
            (present_day_area_difference_values,"Area difference present day (km^2)"),
            (percentage_area_diff_lgm, "Area Diff LGM (%)"),        
            (percentage_area_diff_present_day, "Area diff present day (%)"),
            (validation_area_lgm_dict, "Validation Area LGM (km^2)"),
            (local_LGMs, "LGM simulated areas [year, km^2]"),
            csv_filename=save_directory + "/" + OUTPUT_NAME + "_summary_percentage_rankings.csv",
            # format_columns=[1,2,3,4,5]
    )
    # Output and print a volume summary
    make_validation_table(
            final_ranked_list,
            (volume_difference_values, "Volume Difference (km^3)"),
            (percentage_volume_score, "Volume Difference (%)"),
            (simulation_volume_values, "Simulated Volume (km^3)"),
            (validation_dict, "Validation Volume (km^3)"),
            csv_filename=save_directory + "/" + OUTPUT_NAME + "_volume_rankings.csv",
            # format_columns=[2,3,4,5]
    )

    # Output and print LGM details
    make_validation_table(
            final_ranked_list,
            (lgm_csi_scores, "LGM Critical Success Index (%) Score"),
            (lgm_overestimation_km2, "LGM Overestimation (km^2)"),
            (percentage_overestimation_lgm, "LGM Overestimation (%)"),
            (lgm_underestimation_km2, "LGM Underestimation (km^2)"),
            (percentage_underestimation_lgm, "LGM Underestimation (%)"),
            (lgm_correct_presence_km2, "LGM Correct Presence (km^2)"),
            (percentage_correct_presence_lgm, "LGM Corect Presence (%)"),
            (lgm_correct_absence_km2, "LGM Correct Absence (km^2)"),
            (percentage_correct_absence_lgm, "LGM Correct Absence(%)"),
            csv_filename=save_directory + "/" + OUTPUT_NAME + "_lgm_detail_rankings.csv",
            # format_columns=[2,3,4,5,6,7,8,9]
    )
    # Output and print Present Day (PD) details
    make_validation_table(
            final_ranked_list,
            (present_day_csi_scores, "PD Critical Success Index (%) Score"),
            (present_day_overestimation_km2, "PD Overestimation (km^2)"),
            (percentage_overestimation_pd, "PD Overestimation (%)"),
            (present_day_underestimation_km2, "PD Underestimation (km^2)"),
            (percentage_underestimation_pd, "PD Underestimation (%)"),
            (present_day_correct_presence_km2, "PD Correct Presence (km^2)"),
            (percentage_correct_presence_pd, "PD Corect Presence (%)"),
            (present_day_correct_absence_km2, "PD Correct Absence (km^2)"),
            (percentage_correct_absence_pd, "PD Correct Absence(%)"),
            csv_filename=save_directory + "/" + OUTPUT_NAME + "_pd_detail_rankings.csv",
            # format_columns=[2,3,4,5,6,7,8,9]
    )   

    # Output and print present day details
    make_validation_table(
            final_ranked_list,
            (present_day_confusion_matrix_scores, "Present Day Confusion Matrix (%) Score"),
            (present_day_overestimation_km2, "Present Day Overestimation (km^2)"),
            (present_day_underestimation_km2, "Present Day Underestimation (km^2)"),
            (present_day_correct_presence_km2, "Present Day Correct Presence (km^2)"),
            (present_day_correct_absence_km2, "Present Day Correct Absence (km^2)"),
            csv_filename=save_directory + "/" + OUTPUT_NAME + "_present_day_detail_rankings.csv",
            # format_columns=[2,3,4,5]
    )

    # Output and save complete scv table with all the parameters
    make_validation_table(
            final_ranked_list,

            # Area Difference
            (lgm_area_difference_values,"Simple Area Difference LGM (km^2)"),
            (present_day_area_difference_values,"Simple Area Difference Present Day (km^2)"),
            (validation_area_lgm_dict, "Validation area LGM"),
            (validation_area_present_day_dict, "Validation Area Present Dkay"),

            # Confusion matrix LGM:
            (lgm_confusion_matrix_scores, "LGM Confusion Matrix (%) Score"),
            (lgm_overestimation_km2, "LGM Overestimation (km^2)"),
            (lgm_underestimation_km2, "LGM Underestimation (km^2)"),
            (lgm_correct_presence_km2, "LGM Correct Presence (km^2)"),
            (lgm_correct_absence_km2, "LGM Correct Absence (km^2)"),
            #Confusion matrix Present Day:
            (present_day_confusion_matrix_scores, "Present Day Confusion Matrix (%) Score"),
            (present_day_overestimation_km2,"Present Day Overestimation (km^2)"),
            (present_day_underestimation_km2,"Present Day Underestimation (km^2)"),
            (present_day_correct_presence_km2,"Present Day Correct Presence (km^2)"),
            (present_day_correct_absence_km2,"Present Day Correct Absence (km^2)"),

            #Volume details
            (volume_difference_values,"Volume Difference (km^3)"),
            (simulation_volume_values, "Simulated Volume (km^3)"),
            (validation_dict, "Validation Volume (km^3)"),

            csv_filename=save_directory + "/" + OUTPUT_NAME + "_complete_validation.csv",
            # format_columns=[1,2,3,4,6,7,8,9,11,12,13,14,15,16,17]
    )
def calculate_score_percentage_to_comparison(input_values, comparison_value):
    return {key: value / comparison_value * 100 for key, value in input_values.items()}

def load_spesific_calibration_simulation(calibration_number, lgm_time_filename):
    """
    This method loads a specific shapefile from a linked directory (default paleo IGM result saving directory)
    """
    ensemble_path = CURRENT_ENSEMBLE_NAME + '_' + calibration_number 
    return gpd.read_file(os.path.expanduser(CALIBRATION_ENSEMBLE_BASE_PATH + ensemble_path + RESULT_LINK_FOLDER + ensemble_path + '_result' + '/ice_extent_shape_files/' + lgm_time_filename + '.shp'))

def check_exist_spesific_calibration_simulation(calibration_number, lgm_time_filename):
    """
    Check if spesific shapefile exists (default paleo IGM result saving directory)
    """
    ensemble_path = CURRENT_ENSEMBLE_NAME + '_' + calibration_number 
    return exists(os.path.expanduser(CALIBRATION_ENSEMBLE_BASE_PATH + ensemble_path + RESULT_LINK_FOLDER + ensemble_path + '_result' + '/ice_extent_shape_files/' + lgm_time_filename + '.shp'))


def get_calibration_simulation_parameters(calibration_number):
    """
    Takes calibration number (as a string) and returns the calibration simulations key parameters. 
    """
    ensemble_path = CURRENT_ENSEMBLE_NAME + '_' + calibration_number 
    with open(os.path.expanduser(CALIBRATION_ENSEMBLE_BASE_PATH + ensemble_path + '/params.json'), 'r') as file:
        data  = json.load(file)
    
    # Get all the calibration paramters:
    calibration_lgm_precipitation = data["LGM_precip_adjustment"]
    calibration_sliding = data["iflo_init_slidingco"]
    calibration_smb_melt_factor = data["smb_melt_factors_calibration"]
    calibration_polar_amplification_adjustment = data["polar_amplification_adjustment"]
    
    return [calibration_lgm_precipitation, calibration_sliding, calibration_smb_melt_factor, calibration_polar_amplification_adjustment]

def get_spesific_calibration_present_day_volume(calibration_number, year=2000):
    """
    This method loads a csv file from the spesific result (calibration number) spesified
    """
    # calibration number must be converted to two digit string (e.g. "08")
    ensemble_path = CURRENT_ENSEMBLE_NAME + '_' + calibration_number 
    result_csv_path = CALIBRATION_ENSEMBLE_BASE_PATH + ensemble_path + RESULT_LINK_FOLDER + ensemble_path + '_result' + '/glacier_extent_and_volume.csv'
    result_dataframe = pd.read_csv(os.path.expanduser(result_csv_path))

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

def get_utm_crs(geometry):
    """Get UTM zone from geometry bounds"""
    bounds = geometry.total_bounds  # This gives a single array [minx, miny, maxx, maxy]
    
    center_lon = (bounds[0] + bounds[2]) / 2  # (minx + maxx) / 2
    center_lat = (bounds[1] + bounds[3]) / 2  # (miny + maxy) / 2
    
    utm_zone = int((center_lon + 180) / 6) + 1
    hemisphere = 'north' if center_lat >= 0 else 'south'
    
    utm_crs = CRS.from_dict({'proj': 'utm', 'zone': utm_zone, 'datum': 'WGS84', 'south': hemisphere == 'south'})
    return utm_crs

def get_local_lgm_for_each_calibration_simulation(utm_crs, start_lgm_range, end_lgm_range, time_step):
    local_lgm_year_per_calibration_simulation = {}


    #Loop through the calibration simulations and get a max extent year for each (skipping specified simulations)
    for simulation_index in range(1, NUMBER_OF_SIMS+1):
        if simulation_index in SKIP_SIM_NUMBERS:
            continue
        simulation_number = str(simulation_index)

        lgm_range_areas = {} #per simulation 

        # Loop through the rime range specified for the search:
        for lgm_year_step in range(start_lgm_range, end_lgm_range+1, time_step):
            lgm_year_filename = convert_year_to_filename(lgm_year_step)
            # print(f"Checking area of lgm_year_step: {lgm_year_step}, lgm_year_filename: {lgm_year_filename}")
            if check_exist_spesific_calibration_simulation(simulation_number, lgm_year_filename):
                time_step_extent = load_spesific_calibration_simulation(simulation_number, lgm_year_filename)
                time_step_area = time_step_extent.to_crs(utm_crs).area_km2.sum() # km^2    
                lgm_range_areas[lgm_year_step] = time_step_area
                # print(f"The time step {lgm_year_step}/{lgm_year_filename} DOES CONTAIN area: {time_step_area}")
            else: 
                print(f"The time step {lgm_year_step}/{lgm_year_filename} does not exist and/or does not contain any ice")
                lgm_range_areas[-20_000] = 0

        lgm_year = max(lgm_range_areas, key=lgm_range_areas.get)
        max_area = lgm_range_areas[lgm_year]

        print(f"Simulation #{simulation_number}, LGM year: {lgm_year}, area: {max_area}")
        local_lgm_year_per_calibration_simulation[simulation_number] = [lgm_year, max_area]
    return local_lgm_year_per_calibration_simulation

def save_dict_to_csv(data, filename):
    with open(filename, 'w', newline='') as f:
        writer = csv.writer(f)
        for key, values in data.items():
            writer.writerow([key] + values)
    
    print(f"Data saved to {filename}")

def load_dict_from_csv(filename):
    if not os.path.exists(filename):
        print(f"File '{filename}' does not exist.")
        return None
    
    print("\nLGM year data file found!")
    
    data = {}
    with open(filename, 'r', newline='') as f:
        reader = csv.reader(f)
        for row in reader:
            key = row[0]
            values = []
            for val in row[1:]:
                try:
                    # Try to convert to float
                    num = float(val)
                    # If it's a whole number, convert to int
                    if num.is_integer():
                        values.append(int(num))
                    else:
                        values.append(num)
                except ValueError:
                    # Keep as string if conversion fails
                    values.append(val)
            data[key] = values
    
    print(f"Data loaded from {filename}")
    return data

def validate_area_difference_at_lgm(local_lgm_year_areas, validation_data, utm_crs, validation_mask=None):
    area_differences = {}

    # Clip the validation data to mask if applicable:
    if use_validation_mask:
        print("Clipping validation data to mask...")
        validation_mask = validation_mask.to_crs(utm_crs)
        validation_data_clipped = validation_data.to_crs(utm_crs).clip(validation_mask) # clip validation to mask
        validation_area = validation_data_clipped.area.sum()/1_000_000 # km^2
    else:
        validation_area = validation_data.to_crs(utm_crs).area.sum()/1_000_000 # km^2 

    print("Performing area difference validation for LGM...")
    print(f"Validation area {validation_area} km^2")

    if use_validation_mask:
        # Calculate the simulation area masked:
        for simulation_index in range(1, NUMBER_OF_SIMS+1):
            if simulation_index in SKIP_SIM_NUMBERS:
                continue
            simulation_number = str(simulation_index)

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
        # Loops through every calibration simulation directory and loads the spesific simulation year shape file for comparison
        for simulation_index in range(1, NUMBER_OF_SIMS+1):
            if simulation_index in SKIP_SIM_NUMBERS:
                continue
            simulation_number = str(simulation_index)

            local_lgm_area = local_lgm_year_areas[simulation_number][1] #'21': [-24000, 482.0],

            # compare area to validation data
            area_difference = abs(local_lgm_area - validation_area) 
            area_differences[simulation_number] = area_difference

    return area_differences

def validate_area_difference_at_present(present_day_filename, validation_data, utm_crs):
    area_differences = {}
    validation_area = validation_data.to_crs(utm_crs).area.sum()/1_000_000 # km^2 

    print("Performing area difference validation for present day...")
    print(f"Validation area {validation_area} km^2")

    # Loops through every calibration simulation directory and loads the spesific simulation year shape file for comparison
    for simulation_index in range(1, NUMBER_OF_SIMS+1):
        if simulation_index in SKIP_SIM_NUMBERS:
            continue
        simulation_number = str(simulation_index)

        if check_exist_spesific_calibration_simulation(simulation_number, present_day_filename):
            simulation_extent = load_spesific_calibration_simulation(simulation_number, present_day_filename)
            simulation_area = simulation_extent.to_crs(utm_crs).area_km2.sum() # km^2    
        else:
            print(f"Simulation number {simulation_number}, has zero simulated ice at present (year {LOCAL_PRESENT_DAY_TIME})")
            simulation_area = 0 # km^2    

        # compare area to validation data
        area_difference = abs(simulation_area - validation_area)
        area_differences[simulation_number] = area_difference

    return area_differences

def validate_critical_success_index_at_present(present_day_filename, validation_shape, utm_crs, last_simulation_number):
    """
    This function computes a confusion matrix score based on simulation_filename, validation_data and the bounding box. 
    """
    simulation_scores = {}
    correct_presence_km2 = {}
    overestimation_km2 = {}
    underestimation_km2 = {}
    correct_absence_km2 = {}

    validation_shape = validation_shape.to_crs(utm_crs)
    validation_union = validation_shape.union_all() # .uinion_all() gives the union of all the smaller polygons in the set

    print("Performing critical success index validation for present day...")

    for simulation_index in range(1,last_simulation_number+1):
        if simulation_index in SKIP_SIM_NUMBERS:
            continue
        simulation_number = str(simulation_index)

        if check_exist_spesific_calibration_simulation(simulation_number, present_day_filename):
            simulation_shape = load_spesific_calibration_simulation(simulation_number, present_day_filename).to_crs(utm_crs)
            simulation_union = simulation_shape.geometry.union_all()
        else:
            simulation_union = Polygon()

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
        simulation_scores[simulation_number] = critical_success_index * 100

    return simulation_scores


def validate_critical_success_index_at_lgm(local_lgm_year_areas, validation_shape, bounding_box, utm_crs, last_simulation_number, validation_mask=None):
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

    print("Performing critical success index validation for LGM...")

    for simulation_index in range(1,last_simulation_number+1):
        if simulation_index in SKIP_SIM_NUMBERS:
            continue
        simulation_number = str(simulation_index)

        local_lgm_year = local_lgm_year_areas[simulation_number][0] # dictionary format like '21': [-24000, 482.0],
        simulation_filename = convert_year_to_filename(local_lgm_year)

        if check_exist_spesific_calibration_simulation(simulation_number, simulation_filename):
            simulation_shape = load_spesific_calibration_simulation(simulation_number, simulation_filename).to_crs(utm_crs)
            if use_validation_mask:
                simulation_shape = simulation_shape.clip(validation_mask)
            simulation_union = simulation_shape.geometry.union_all()
        else:
            simulation_union = Polygon()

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
        simulation_scores[simulation_number] = critical_success_index * 100

    return simulation_scores

def validate_confusion_matrix_at_lgm(local_lgm_year_areas, validation_shape, bounding_box, utm_crs, validation_mask=None):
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

    print("Performing confusion matrix validation for LGM...")

    for simulation_index in range(1, NUMBER_OF_SIMS+1):
        if simulation_index in SKIP_SIM_NUMBERS:
            continue
        simulation_number = str(simulation_index)

        local_lgm_year = local_lgm_year_areas[simulation_number][0] # dictionary format like '21': [-24000, 482.0],
        simulation_filename = convert_year_to_filename(local_lgm_year)
        
        if check_exist_spesific_calibration_simulation(simulation_number, simulation_filename):
            simulation_shape = load_spesific_calibration_simulation(simulation_number, simulation_filename).to_crs(utm_crs)
            if use_validation_mask:
                simulation_shape = simulation_shape.clip(validation_mask)
            simulation_union = simulation_shape.geometry.union_all()
        else:
            simulation_union = Polygon() #create an empty shape when the file is missing / no ice exist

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

        simulation_scores[simulation_number] = accuracy_score * 100

    return simulation_scores, correct_presence_km2, overestimation_km2, underestimation_km2, correct_absence_km2

def validate_confusion_matrix_at_present(present_day_filename, validation_shape, bounding_box, utm_crs):
    """
    This function computes a confusion matrix score based on simulation_filename, validation_data and the bounding box. 
    """
    simulation_scores = {}
    correct_presence_km2 = {}
    overestimation_km2 = {}
    underestimation_km2 = {}
    correct_absence_km2 = {}

    validation_shape = validation_shape.to_crs(utm_crs)
    validation_union = validation_shape.union_all() # .uinion_all() gives the union of all the smaller polygons in the set

    bounding_box = bounding_box.to_crs(utm_crs)
    bounding_box_union = bounding_box.union_all()

    print("Performing confusion matrix validation for present day...")

    for simulation_index in range(1, NUMBER_OF_SIMS+1):
        if simulation_index in SKIP_SIM_NUMBERS:
            continue
        simulation_number = str(simulation_index)
        
        if check_exist_spesific_calibration_simulation(simulation_number, present_day_filename):
            simulation_shape = load_spesific_calibration_simulation(simulation_number, present_day_filename).to_crs(utm_crs)
            simulation_union = simulation_shape.geometry.union_all()
        else:
            simulation_union = Polygon() #create an empty shape when the file is missing / no ice exist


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

        simulation_scores[simulation_number] = accuracy_score * 100

    return simulation_scores, correct_presence_km2, overestimation_km2, underestimation_km2, correct_absence_km2

def validate_volume_difference():
    volume_difference_values = {}
    simulation_volume = {}

    #get to value in textfile in validation folder 
    validation_volume = get_mountain_range_validation_volume()

    print("Performing volume difference validation...")
    print(f"Validation volume (present day): {validation_volume}")

    for simulation_index in range(1, NUMBER_OF_SIMS+1):
        if simulation_index in SKIP_SIM_NUMBERS:
            continue
        simulation_number = str(simulation_index)
        
        # get volume of ice in simulation
        simulated_volume_at_present = get_spesific_calibration_present_day_volume(simulation_number, year=2000)

        volume_difference = abs(simulated_volume_at_present - validation_volume)
        volume_difference_values[simulation_number] = volume_difference
        simulation_volume[simulation_number] = simulated_volume_at_present

    return simulation_volume, volume_difference_values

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
    if format_columns is None:
        format_columns = list(range(1, len(headers)))  # Format all columns
    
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

if __name__ == "__main__":
    main()
