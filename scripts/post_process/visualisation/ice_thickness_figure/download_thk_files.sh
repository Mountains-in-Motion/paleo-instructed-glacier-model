#!/bin/bash

# Settings - Configure these variables
YEARS=(-127000 -80400 -60500 -27200 -14200 2000)
REMOTE_PATH="sierra_nevada_500m_full_calibration_ensemble/sierra_nevada_500m_full_calibration_1/results/sierra_nevada_500m_full_calibration_1_result/output_tif/"
          #  sierra_nevada_500m_full_calibration_ensemble/sierra_nevada_500m_full_calibration_3/
LOCAL_FOLDER="sierra_nevada_thk_files"

# Remote server base path
REMOTE_BASE="sjurb@login.nird.sigma2.no:/nird/datapeak/NS12060K/full_ensemble_results"

# Create local directory if it doesn't exist
mkdir -p "$LOCAL_FOLDER"

echo "Downloading THK files to $LOCAL_FOLDER/"
echo "Remote path: $REMOTE_BASE/$REMOTE_PATH/"

# Build list of files to download
FILES_TO_DOWNLOAD=()
for year in "${YEARS[@]}"; do
    if [ "$year" -lt 0 ]; then
        # Negative years: thk--12700.tif (double dash)
        filename="thk-${year}.tif"
    else
        # Positive years: thk-100.tif (single dash)
        filename="thk-${year}.tif"
    fi
    FILES_TO_DOWNLOAD+=("$filename")
done

echo "Files to download: ${FILES_TO_DOWNLOAD[*]}"

# Create rsync include pattern and download all files in one command
INCLUDE_PATTERN=""
for file in "${FILES_TO_DOWNLOAD[@]}"; do
    INCLUDE_PATTERN+="--include=$file "
done

echo "Starting download..."
rsync -avP $INCLUDE_PATTERN --include='*/' --exclude='*' "$REMOTE_BASE/$REMOTE_PATH/" "$LOCAL_FOLDER/"

if [ $? -eq 0 ]; then
    echo "Successfully downloaded all files"
else
    echo "Download failed"
fi

echo "Download complete!"
