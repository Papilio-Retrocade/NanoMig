# build_retrocade.tcl - build NanoMig for the Papilio Retrocade
#
#   cd src
#   gw_sh build_retrocade.tcl
#
# This is the same as "gw_sh scripts/build.tcl retrocade": the Retrocade
# (Tang Primer 20K core board, GW2A-18C) target lives in scripts/build.tcl.
# The pin file is tang/retrocade/nanomig.cst; SSPI/MSPI pins are used as GPIO
# (use_sspi_as_gpio 1, use_mspi_as_gpio 1) as in the Retrocade C64 port.
# Output: impl/pnr/nanomig_papilio_retrocade.fs
set argv [concat [list retrocade] $argv]
set argc [llength $argv]
source scripts/build.tcl
