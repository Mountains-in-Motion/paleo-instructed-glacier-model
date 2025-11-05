#!/bin/bash

## This script will move a simulation calibration directory to the $USERWORK directory and update the symbolic links with absolute paths back to their original location in projects/nn12060k/. 

#Change these to the current ensemble up for copy:
CALIBRATION_ENSEMBLE_PATH=/cluster/projects/nn12060k/igm-paleo-glacier/run/eastern_cord_and_merida_pre_calibration_ensemble
ENSEMBLE_NAME=$(basename "$CALIBRATION_ENSEMBLE_PATH")
#SUBSET_BASE_NAME=west_central_cordilleras_500m_full_calibration_ #Please remember the trailing underscore
SUBSET_BASE_NAME="${ENSEMBLE_NAME%_ensemble}"
ONLY_COPY_SUBSET=false

if [ "$ONLY_COPY_SUBSET" = true ] ; then
	printf "\nCopying calibration simulations ${SUBSET_RANGE[0]} to ${SUBSET_RANGE[1]} from: \n\t${ENSEMBLE_NAME}\n"
	cd ${CALIBRATION_ENSEMBLE_PATH}
	mkdir -p ${USERWORK}/${ENSEMBLE_NAME}
	
	# Loop though the subsets
	for i in $(seq ${SUBSET_RANGE[0]} ${SUBSET_RANGE[1]}); do
	    if [ -d "${SUBSET_BASE_NAME}${i}" ]; then
                #cp -r ${SUBSET_BASE_NAME}${i} ${USERWORK}/${ENSEMBLE_NAME}/
		printf "Copying simulation: ${SUBSET_BASE_NAME}${i} (excluding result* folders)\n"
		rsync -a --exclude='result*' ${SUBSET_BASE_NAME}${i}/ ${USERWORK}/${ENSEMBLE_NAME}/${SUBSET_BASE_NAME}${i}/
            fi
	done
else
	printf "\nCopying full ensemble from: \n\t${ENSEMBLE_NAME} (excluding result* folders)\n" 
	mkdir -p ${USERWORK}/${ENSEMBLE_NAME}
	#cp -r ${CALIBRATION_ENSEMBLE_PATH}/* ${USERWORK}/${ENSEMBLE_NAME}/ 
	rsync -a --exclude='result*' ${CALIBRATION_ENSEMBLE_PATH}/ ${USERWORK}/${ENSEMBLE_NAME}/
fi

printf "\nCopy to $USERWORK complete. Now updating symlinks..."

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

chgrp -R --no-dereference sjurb .

printf "\nDone! Symlinks are updated in user work area for ${ENSEMBLE_NAME}"
printf "\nGroup ownership updated to sjurb."
printf "\nEnsemble ready for dispatch.\n"
