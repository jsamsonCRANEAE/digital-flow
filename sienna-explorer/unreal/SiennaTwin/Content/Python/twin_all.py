"""Import, furnish the garage, build the paint shop, then measure. BUILD_TWIN.bat runs this; in the editor use Tools > Execute Python Script."""
import importlib
import traceback
import unreal
import twin_look
import twin_import
import twin_math
import twin_shop
import twin_garage
import twin_line
import twin_paint
import twin_measure

for m in (twin_math, twin_look, twin_shop, twin_import, twin_garage, twin_line, twin_paint, twin_measure):        # so a changed script counts without a restart of the editor
    importlib.reload(m)
twin_import.main()
try:
    extra = twin_garage.main()
except Exception:                                                    # the garage is furniture: if it fails, the van still gets measured, and the report says what went wrong
    extra = 'GARAGE: did not work.\n' + traceback.format_exc()
    unreal.log_warning('Twin: ' + extra)
try:
    extra += '\n' + twin_paint.main()
except Exception:                                                    # the same for the paint shop
    more = 'PAINT SHOP: did not work.\n' + traceback.format_exc()
    unreal.log_warning('Twin: ' + more)
    extra += '\n' + more
twin_measure.main(extra + '\n' + twin_look.report())
