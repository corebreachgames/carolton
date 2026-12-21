extends ColorRect

signal quit_requested

const GOLD := Color("f6cf8d")
const CREAM := Color("fff1d9")
const INK := Color("16233b")

var explore := Button.new()
var leave := Button.new()

func _ready():
    hide()
    name = "ExitPrompt"
    color = Color("080e209c")
    set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    var center := CenterContainer.new()
    add_child(center)
    center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

    var card := PanelContainer.new()
    center.add_child(card)
    var frame := box(INK, Color("c7a476"), 21)
    frame.shadow_color = Color("04091780")
    frame.shadow_size = 24
    frame.content_margin_top = 22
    frame.content_margin_bottom = 34
    frame.content_margin_left = 38
    frame.content_margin_right = 38
    card.add_theme_stylebox_override("panel", frame)
    var column := VBoxContainer.new()
    card.add_child(column)
    column.add_theme_constant_override("separation", 14)

    var emblem := TextureRect.new()
    emblem.texture = preload("res://carolton.svg")
    emblem.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
    emblem.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
    emblem.custom_minimum_size.y = 102
    column.add_child(emblem)

    var title := Label.new()
    title.text = "Leave %s?" % ProjectSettings.get_setting("application/config/name")
    title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    var serif := SystemFont.new()
    serif.font_names = PackedStringArray(["Georgia", "Times New Roman", "serif"])
    title.add_theme_font_override("font", serif)
    title.add_theme_font_size_override("font_size", 36)
    title.add_theme_color_override("font_color", CREAM)
    column.add_child(title)

    var actions := HBoxContainer.new()
    actions.add_theme_constant_override("separation", 18)
    actions.alignment = BoxContainer.ALIGNMENT_CENTER
    column.add_child(actions)
    actions.custom_minimum_size.y = 66
    for button in [explore, leave]:
        actions.add_child(button)
        button.size_flags_vertical = Control.SIZE_SHRINK_END
        button.custom_minimum_size = Vector2(186, 48)
        button.add_theme_font_size_override("font_size", 18)
        var primary:bool = button == explore
        for state in ["font_color","font_hover_color","font_pressed_color","font_focus_color"]:
            button.add_theme_color_override(state, INK if primary else CREAM)
        button.add_theme_stylebox_override("normal", box(GOLD if primary else INK, GOLD, 10))
        button.add_theme_stylebox_override("hover", box(CREAM if primary else Color("354665"), CREAM, 10))
        button.add_theme_stylebox_override("pressed", box(Color("daa962") if primary else Color("263954"), GOLD, 10))
        var focus := box(Color.TRANSPARENT, CREAM, 14)
        focus.set_expand_margin_all(4)
        button.add_theme_stylebox_override("focus", focus)
    explore.text = "Keep exploring"
    leave.text = "Quit game"
    explore.pressed.connect(stay)
    leave.pressed.connect(quit_requested.emit)

func box(fill:Color, edge:Color, radius:int) -> StyleBoxFlat:
    var style := StyleBoxFlat.new()
    style.bg_color = fill
    style.border_color = edge
    style.set_border_width_all(1)
    style.set_corner_radius_all(radius)
    return style

func open():
    show()
    Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
    explore.grab_focus()

func stay():
    hide()
    Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
