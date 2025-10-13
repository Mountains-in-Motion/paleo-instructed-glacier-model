#!/bin/bash

# Post-Interrupt Script for IGM Run
# Handles moving and logging files after an interrupted simulation
# - sjurbarndon@proton.me

# Exit on any command failure
set -e

# Assume the result folder is already created
result_folder=$(find . -maxdepth 1 -type d -name "*_result*" | sort -n | tail -n 1)

# If no result folder found, create one based on current directory
if [ -z "$result_folder" ]; then
    parent_dir=$(basename "$PWD")
    result_folder="${parent_dir}_result"
    mkdir -p "$result_folder"
fi

# Ensure we have an absolute path
result_folder=$(readlink -f "$result_folder")

# Find ALL log files in the current directory
log_files=($(find . -maxdepth 1 -type f -name "*.log"))

# If no log files exist, create a new one
if [ ${#log_files[@]} -eq 0 ]; then
    log_file="${result_folder}/interrupted_run.log"
    touch "$log_file"
else
    # Move ALL log files to the result folder
    for file in "${log_files[@]}"; do
        # Skip if already in result folder
        if [[ "$file" != "$result_folder/"* ]]; then
            mv "$file" "$result_folder/"
        fi
    done
    
    # Use the most recent log file
    log_file="$result_folder/$(basename "${log_files[-1]}")"
fi

# Add interrupt message to the log
echo "" >> "$log_file"
echo "!!! RUN INTERRUPTED AT $(date) !!!" >> "$log_file"
echo "Simulation was stopped before completion." >> "$log_file"
echo "Using existing result folder: $result_folder" >> "$log_file"
echo "Attempting to salvage and organize run files..." >> "$log_file"

# Move/copy output files
{   
    # Ensure log gets updated even if some files are missing
    echo "Attempting to move run files..." | tee -a "$log_file"

    # Copy configuration files
    [ -f params.json ] && cp params.json "$result_folder/" && echo "Copied params.json"  | tee -a "$log_file"
    [ -f params_saved.json ] && mv params_saved.json "$result_folder/" && echo "Moved params_saved.json" | tee -a "$log_file"

    # Move NetCDF output files
    [ -f output.nc ] && mv output.nc "$result_folder/" && echo "Moved output.nc" | tee -a "$log_file"
    [ -f output_ts.nc ] && mv output_ts.nc "$result_folder/" && echo "Moved output_ts.nc" | tee -a "$log_file"

    # Move visualization files
    [ -f computational-pie.png ] && mv computational-pie.png "$result_folder/" && echo "Moved computational-pie.png" | tee -a "$log_file"
    [ -f memory-pie.png ] && mv memory-pie.png "$result_folder/" && echo "Moved memory-pie.png" | tee -a "$log_file"
    [ -f computational-statistics.txt ] && mv computational-statistics.txt "$result_folder/" && echo "Moved computational-statistics.txt" | tee -a "$log_file"
    [ -f memory-statistics.txt ] && mv memory-statistics.txt "$result_folder/" && echo "Moved memory-statistics.txt" | tee -a "$log_file"
    [ -f climate_output.csv ] && mv climate_output.csv "$result_folder/" && echo "Moved climate_output.csv" | tee -a "$log_file"

    # Move .tif files
    tif_files_found=$(find . -maxdepth 1 -type f -name "*.tif")
    if [ -n "$tif_files_found" ]; then
        find . -maxdepth 1 -type f -name "*.tif" -exec mv {} "$result_folder/" \;
        echo "Moved all .tif files to $result_folder/" | tee -a "$log_file"
    else
        echo "No .tif files found to move." | tee -a "$log_file"
    fi

    # Try to find and move any metrics log
    metrics_log=$(find . -maxdepth 1 -type f -name "*_metrics.log" | sort -n | tail -n 1)
    if [ -n "$metrics_log" ]; then
        mv "$metrics_log" "$result_folder/" && echo "Moved metrics log: $metrics_log" | tee -a "$log_file"
    fi
} || echo "Some files were not found or could not be moved." | tee -a "$log_file"

# Run post-processing, creating tiff outline shape file_transfer
mkdir -p "$result_folder/ice_extent_shape_files"
projection_file=$(cat "data/projection.txt")
echo "The projection file reads $projection_file"

python3 post_process_scripts/post_process_igm.py -i "$result_folder/$TIF_OUTPUT_FOLDER" -o "$result_folder/ice_extent_shape_files" -c "$projection_file" -r "EPSG:4326" 



# Backup all the data to external storage. 
if [ "$SYNC_TO_EXTERNAL_BACKUP" = true ]; then
    mkdir -p "$EXTERNAL_STORAGE_PATH/$base_result_folder/$remote_result_folder"
    echo "Starting external backup sync..." | tee -a "$log_file"
    rsync -harP --log-file="$EXTERNAL_STORAGE_PATH/$base_result_folder/$remote_result_folder/backup_progress.log" "$result_folder/" "$EXTERNAL_STORAGE_PATH/$base_result_folder/$remote_result_folder" > /dev/null 2>&1
    if [ $? -eq 0 ]; then
        echo "External backup sync completed successfully." | tee -a "$log_file"
    else
        echo "External backup sync failed!" | tee -a "$log_file"
    fi
else 
    echo "No external backup sync was performed."
fi

if [ "$SYNC_TO_INTERNAL_BACKUP" = true ]; then
    # Move result folder to internal storage and create a symlink for easy access
    mkdir -p "$INTERNAL_STORAGE_PATH/$base_result_folder/$remote_result_folder"
    echo "Starting internal backup sync..." | tee -a "$log_file"
    rsync -harP --log-file="$INTERNAL_STORAGE_PATH/$base_result_folder/$remote_result_folder/file_transfer.log" "$result_folder/" "$INTERNAL_STORAGE_PATH/$base_result_folder/$remote_result_folder" > /dev/null 2>&1
    if [ $? -eq 0 ]; then
        echo "Internal backup sync completed successfully." | tee -a "$log_file"
    else
        echo "Internal backup sync failed!" | tee -a "$log_file"
        exit 1
    fi

    log_file="$INTERNAL_STORAGE_PATH/$base_result_folder/$remote_result_folder/$remote_result_folder.log"  # Update path for continued logging
    echo "Copied (rsync) files to interal storage:  $INTERNAL_STORAGE_PATH/$base_result_folder/$result_folder" | tee -a "$log_file"

    rm -rf "$result_folder"
    echo "Deleted local result_folder" | tee -a "$log_file"

    ln -s "$INTERNAL_STORAGE_PATH/$base_result_folder/$remote_result_folder" "$result_folder" 
    echo "Created symbolic link to result in local folder" | tee -a "$log_file"

else
  echo "No internal backup and symlink setup was performed."
fi

if [ "$SYNC_TO_INTERNAL_BACKUP" = true ]; then
    echo "All post-run steps completed." | tee -a "$log_file"
    echo "Resource usage metrics are available in: $INTERNAL_STORAGE_PATH/$base_result_folder/$remote_result_folder/$(basename "$metrics_log")" | tee -a "$log_file"
else
    echo "All post-run steps completed." | tee -a "$log_file"
    echo "Resource usage metrics are available in: $result_folder/$(basename "$metrics_log")" | tee -a "$log_file"
fi


echo "Post-interrupt file organization completed." | tee -a "$log_file"
echo "Interrupted run files are available in: $result_folder" | tee -a "$log_file"


