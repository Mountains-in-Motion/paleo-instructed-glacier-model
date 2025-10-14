#!/bin/bash

## This script will move a simulation calibration directory to the $USERWORK directory and update the symbolic links with absolute paths back to their original location in projects/nn12060k/. 

#Change these to the current ensemble up for copy:
CALIBRATION_ENSEMBLE_PATH=/cluster/projects/nn12060k/igm-paleo-glacier/run/east_african_rift_500m_full_calibration_ensemble/
ENSEMBLE_NAME=east_african_rift_500m_full_calibration_ensemble
SUBSET_BASE_NAME=east_african_rift_500m_full_calibration_
ONLY_COPY_SUBSET=true
SUBSET_RANGE=(13 27)

if [ "$ONLY_COPY_SUBSET" = true ] ; then
	printf "Copying calibration simulations ${SUBSET_RANGE} from: \n\t${CALIBRATION_ENSEMBLE_PATH}"
	cd ${CALIBRATION_ENSEMBLE_PATH}
	mkdir -p ${USERWORK}/${ENSEMBLE_NAME}
        cp -r ${SUBSET_BASE_NAME}{${SUBSET_RANGE[0]}..${SUBSET_RANGE[1]}} ${USERWORK}/${ENSEMBLE_NAME}	
else
	printf "Copying full ensemble from: \n\t${CALIBRATION_ENSEMBLE_PATH}" 
	mkdir -p ${USERWORK}/${ENSEMBLE_NAME}
	cp -r ${CALIBRATION_ENSEMBLE_PATH}/* ${USERWORK}/${ENSEMBLE_NAME} 
fi

printf "Copy to $USERWORK complete."

# Convert symbolic links to absolute path
cd ${USERWORK}/${ENSEMBLE_NAME}

for dir in ${SUBSET_BASE_NAME}*; do
    if [ -d "$dir" ]; then
	# Read absolute paths from source directory
        SOURCE_DIR="${CALIBRATION_ENSEMBLE_PATH}/${dir}"
        DATA_TARGET=$(readlink -f "${SOURCE_DIR}/data")
        MODULES_TARGET=$(readlink -f "${SOURCE_DIR}/modules_custom")
        POST_PROCESS_TARGET=$(readlink -f "${SOURCE_DIR}/post_process_scripts")	

        cd $dir
        # Remove old symlinks
        rm -f data modules_custom post_process_scripts

        # Create new absoulte links
        ln -s "${DATA_TARGET}" data
        ln -s "${MODULES_TARGET}" modules_custom
        ln -s "${POST_PROCESS_TARGET}" post_process_scripts
		               
        cd ..
    fi
done

printf "Done! Symlinks are updated in ${USERWORK}/${ENSEMBLE_NAME}"
