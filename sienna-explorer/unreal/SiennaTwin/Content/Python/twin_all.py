"""Import, then measure. BUILD_TWIN.bat runs this; in the editor use Tools > Execute Python Script."""
import importlib
import twin_import
import twin_math
import twin_measure

for m in (twin_math, twin_import, twin_measure):                     # so a changed script counts without a restart of the editor
    importlib.reload(m)
twin_import.main()
twin_measure.main()
