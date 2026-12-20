set config "amiga"
set board "papilio_retrocade"
set xml_enable [list "FX68K" "KICKSWITCH" "NO_KICK32" "IDE" "HDMI"]
cd ..
source ./scripts/update_xml.tcl
