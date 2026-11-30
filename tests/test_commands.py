from app.main import public_commands, staff_commands


def test_public_command_menu_contains_user_actions():
    commands = {item.command for item in public_commands("en")}
    assert {"start", "newad", "myads", "search", "support", "language"} <= commands


def test_persian_command_menu_is_registered_with_same_commands():
    english = {item.command for item in public_commands("en")}
    persian = {item.command for item in public_commands("fa")}
    assert persian == english
    assert next(item for item in public_commands("fa") if item.command == "start").description


def test_staff_command_menu_has_admin_tools():
    commands = {item.command for item in staff_commands()}
    assert {"panel", "pending", "addchannel", "removechannel", "setrole"} <= commands
