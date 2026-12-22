CIRCUITPY ?= /run/media/alexare/CIRCUITPY
SRC_DIR := src

# Common files CircuitPython/OSes create on the drive that rsync should not wipe
EXCLUDES := \
		--exclude='.fseventsd/' \
		--exclude='.Spotlight-V100/' \
		--exclude='.Trashes' \
		--exclude='.Trash-1000' \
		--exclude='.metadata_never_index' \
		--exclude='._*' \
		--exclude='.DS_Store' \
		--exclude='boot_out.txt' \
		--exclude='lib/' \

.PHONY: deploy sync-dry libs libs-auto libs-update libs-freeze check-mount

check-mount:
		@test -d "$(CIRCUITPY)" || (echo "CIRCUITPY not found at $(CIRCUITPY)" && exit 1)

# Deploy local src/ -> CIRCUITPY (excludes lib/ so circup manages libraries)
deploy: check-mount
	    rsync -av --delete --no-owner --no-group --no-perms --inplace $(EXCLUDES) "$(SRC_DIR)/" "$(CIRCUITPY)/"
		sync

sync-dry: check-mount
	    rsync -avn --delete --no-owner --no-group --no-perms --inplace $(EXCLUDES) "$(SRC_DIR)/" "$(CIRCUITPY)/"

# Install libraries listed in requirements.txt onto the connected board
libs: check-mount
	    circup --path "$(CIRCUITPY)" install -r requirements.txt

# Auto-detect imports in src/code.py and install missing bundle libraries
libs-auto: check-mount
	    circup --path "$(CIRCUITPY)" install --auto --auto-file code.py

# Update libraries already on the board
libs-update: check-mount
	    circup --path "$(CIRCUITPY)" update

# Snapshot installed board libraries to requirements.txt for Git
libs-freeze: check-mount
	    circup --path "$(CIRCUITPY)" freeze -r
