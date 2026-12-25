"""Unreal runs this by itself when the project opens."""
import unreal

try:
    import twin_menu
    twin_menu.build()
except Exception as e:                                               # the menu must never keep the project from opening
    unreal.log_warning(f'Twin: the menu Sienna could not be made: {e}')
