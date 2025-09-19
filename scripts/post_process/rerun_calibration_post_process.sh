#!/bin/bash

# Configuration - Change this variable for different calibration simulations
SIMULATION_BASE_NAME="albertine_rift_ruwenzori"
# TARGET_HARD_DRIVE_PATH="~/internal/paleo_results"
TARGET_HARD_DRIVE_PATH="~/external/paleo_igm_result_backup"

# Number of calibration simulations to process
NUM_SIMULATIONS=27

echo "Starting batch post-processing for ${SIMULATION_BASE_NAME} calibrations..."
echo "Processing ${NUM_SIMULATIONS} simulations"
echo

# Loop through all calibration simulations
for i in $(seq 1 $NUM_SIMULATIONS); do
    echo "Processing simulation ${i}/${NUM_SIMULATIONS}..."
    
    # Define paths for current simulation
    SIMULATION_DIR="${TARGET_HARD_DRIVE_PATH}/${SIMULATION_BASE_NAME}_calibration_${i}_result/${SIMULATION_BASE_NAME}_calibration_${i}_result"
    INPUT_PATH="${SIMULATION_DIR}/output_tif/"
    OUTPUT_PATH="${SIMULATION_DIR}/ice_extent_shape_files/"
    
    # Expand the tilde in paths
    INPUT_PATH_EXPANDED=$(eval echo $INPUT_PATH)
    OUTPUT_PATH_EXPANDED=$(eval echo $OUTPUT_PATH)
    
    echo "  Input path: ${INPUT_PATH_EXPANDED}"
    echo "  Output path: ${OUTPUT_PATH_EXPANDED}"
    
    # Check if input directory exists
    if [ ! -d "$INPUT_PATH_EXPANDED" ]; then
        echo "  WARNING: Input directory does not exist: ${INPUT_PATH_EXPANDED}"
        echo "  Skipping simulation ${i}..."
        continue
    fi
    
    # Create output directory if it doesn't exist
    if [ ! -d "$OUTPUT_PATH_EXPANDED" ]; then
        echo "  Creating output directory: ${OUTPUT_PATH_EXPANDED}"
        mkdir -p "$OUTPUT_PATH_EXPANDED"
    fi
    
    # Delete contents of the ice_extent_shape_files directory
    echo "  Cleaning previous post-processed files..."
    if [ -d "$OUTPUT_PATH_EXPANDED" ] && [ "$(ls -A "$OUTPUT_PATH_EXPANDED")" ]; then
        rm -rf "${OUTPUT_PATH_EXPANDED}"/*
        echo "  Previous files deleted successfully"
    else
        echo "  Output directory is already empty"
    fi
    
    # Run the post-processing script
    echo "  Running post-processing script..."
    python3 post_process_igm.py \
        -i "$INPUT_PATH_EXPANDED" \
        -o "$OUTPUT_PATH_EXPANDED" \
        -c "EPSG:6933" \
        -r "EPSG:4326"
    
    # Check if the command succeeded
    if [ $? -eq 0 ]; then
        echo "  ✓ Simulation ${i} completed successfully"
    else
        echo "  ✗ Error processing simulation ${i}"
    fi
    
    echo
done

echo "Batch post-processing completed!"
echo "Processed ${NUM_SIMULATIONS} simulations for ${SIMULATION_BASE_NAME}"
