"""The menu Sienna, at the top of the editor. init_unreal.py builds it at every start."""
import unreal

PLAY = [('Walk in the garage: hands-on repair', '', 'Walk, aim, undo every bolt with the right tool. Esc ends it; what lies on the tables stays there for next time'), ('Walk in the garage, van whole again', 'fresh=True', 'The same, with everything put back first')]
MENU = [('Open and close', [('Hood', "go('hood')", 'Open or close the hood'), ('Front doors', "go('doors')", 'Open or close both front doors'), ('Sliding doors', "go('slides')", 'Open or close both sliding doors'),
                            ('Rear hatch', "go('hatch')", 'Open or close the hatch')]),
        ('Hoist', [('Raise or lower the van', "go('lift')", 'All the way up, 1.75 m, or down')]),
        ('Take apart', [('Whole van apart or together', "go('apart')", 'Every part moves out along its own way'), ('Selected part off or back on', 'take()', 'In the order of the shop: it says what has to come off first')]),
        ('Look', [(v, f"view('{v}')", 'Go there') for v in ('Whole van', 'Front', 'Engine bay', 'Driver seat', 'Under the van', 'Rear')]),
        ('Know', [('What is the selected part?', 'card()', 'What it does and what backs its size'), ('Take six pictures', 'pictures()', 'For the report, into Saved/Twin')]),
        ('Age', [('As new', 'age(0)', 'Clean, lightly used'), ('Ten years', 'age(.43)', 'Dust, dull paint, first rust'), ('23 years of hard use', 'age(1)', 'Your van today, if nobody had looked after it')]),
        ('Order', [('Put everything back', 'back()', 'Closed, down and together')])]
LEVELS = [('Open the van', 'Van'), ('Open the engine bench', 'EngineBench'), ('Open the paint shop', 'PaintShop')]
PLANT = [('Walk through the paint shop', '', 'The whole shop at work: 570 bodies, one every 58 seconds. Esc ends it'), ('Ride along in the driver\'s seat', 'ride=True', 'From bare steel to red over tan, through every bath, booth and oven')]


def entry(menu, section, name, label, tip, code):
    e = unreal.ToolMenuEntry(name=name, type=unreal.MultiBlockType.MENU_ENTRY)
    e.set_label(label)
    e.set_tool_tip(tip)
    e.set_string_command(unreal.ToolMenuStringCommandType.PYTHON, 'Name', code)
    menu.add_menu_entry(section, e)


def build():
    menus = unreal.ToolMenus.get()
    menu = menus.extend_menu('LevelEditor.MainMenu').add_sub_menu('Sienna', 'Sienna', 'Sienna', 'Sienna', 'The van: open, raise, take apart, look up')
    menu.add_section('SiennaWork', 'Work')
    for i, (label, how, tip) in enumerate(PLAY):
        entry(menu, 'SiennaWork', f'SiennaWork{i}', label, tip, f'import twin_play; twin_play.start({how})')
    menu.add_section('SiennaPlant', 'Factory')
    for i, (label, how, tip) in enumerate(PLANT):
        entry(menu, 'SiennaPlant', f'SiennaPlant{i}', label, tip, f'import twin_visit; twin_visit.start({how})')
    for i, (title, rows) in enumerate(MENU):
        menu.add_section(f'Sienna{i}', title)
        for j, (label, code, tip) in enumerate(rows):
            entry(menu, f'Sienna{i}', f'Sienna{i}_{j}', label, tip, f'import twin_moves; twin_moves.{code}')
    menu.add_section('SiennaLevels', 'Levels')
    for label, level in LEVELS:
        entry(menu, 'SiennaLevels', f'Sienna{level}', label, 'Opens another level', f"import unreal; unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Twin/Maps/{level}')")
    menus.refresh_all_widgets()
