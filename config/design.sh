#!/usr/bin/env bash
# Locked MORPH implementation parameters. SDC scenarios define clock constraints.
export DESIGN=morph_top
export DESIGN_NAME="$DESIGN"
export CLOCK_PORT=SCLK
export TOP_MODULE=morph_top
export SILICON_NO="${SILICON_NO:-OS0001}"
export TOP_CELL="${TOP_CELL:-$SILICON_NO}"
export CLOCK_PERIOD="${CLOCK_PERIOD:-100}"
export DIE_AREA='0 0 3000 3000'
export CORE_AREA='500 500 2500 2500'
export ROW_SITE=CORE
export PL_TARGET_DENSITY=0.50
