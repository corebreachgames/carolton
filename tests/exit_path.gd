# Run with Godot --path game --script /absolute/path/to/tests/exit_path.gd
extends SceneTree

var village
var failed := false

func _initialize():
    run.call_deferred()

func key_event(key, down):
    var ev := InputEventKey.new()
    ev.physical_keycode = key
    ev.keycode = key
    ev.pressed = down
    Input.parse_input_event(ev)
    Input.flush_buffered_events()

func tap(key):
    key_event(key,true)
    key_event(key,false)

func check(ok, message):
    if not ok:
        failed = true
        push_error(message)

func approach(brisk):
    village.foot = village.path_end + Vector2(0,6)
    village.yaw = PI
    village.pitch = -.085
    village._process(.016)
    key_event(KEY_W,true)
    if brisk: key_event(KEY_SHIFT,true)
    for i in 160:
        village._process(1./60)
        if village.exit_prompt.visible:break
    key_event(KEY_W,false)
    key_event(KEY_SHIFT,false)
    print("Reached ", village.foot," brisk=",brisk)
    var remaining = village.foot.y - village.path_end.y
    check(remaining < .41 and remaining > .2, "Prompt opened away from the last cobbles")
    check(village.exit_prompt.visible and village.exit_prompt.explore.has_focus(), "Stay must be the default")

func run():
    village=load("res://square.tscn").instantiate()
    root.add_child(village)
    village.set_process(false)
    var dialog=village.exit_prompt
    await process_frame
    check(not dialog.visible, "Prompt at spawn")
    village.foot=village.path_end+Vector2(4,0)
    village._process(.016)
    check(not dialog.visible,"Prompt outside road")
    approach(false)
    var old=village.foot
    var facing=village.yaw
    key_event(KEY_W,true)
    key_event(KEY_LEFT,true)
    for i in 45:village._process(1./60)
    key_event(KEY_LEFT,false)
    key_event(KEY_W,false)
    check(village.foot==old and village.yaw==facing, "Movement or rotation during prompt")
    if "--picture" in OS.get_cmdline_user_args():
        for i in 10:await RenderingServer.frame_post_draw
        root.get_texture().get_image().save_png(OS.get_cmdline_user_args()[-1])
        check(Input.mouse_mode==Input.MOUSE_MODE_VISIBLE,"Cursor not released")
    tap(KEY_ESCAPE)
    check(not dialog.visible and not village.paused_walk,"Escape failed to resume")
    if "--picture" in OS.get_cmdline_user_args():
        check(Input.mouse_mode==Input.MOUSE_MODE_CAPTURED,"Cursor not restored")
    key_event(KEY_W,true)
    for i in 90:village._process(1./60)
    key_event(KEY_W,false)
    check(not dialog.visible and village.foot.y < .4-village.bounds.y, "Reopened at boundary or failed to resume walking")
    key_event(KEY_S,true)
    for i in 115:village._process(1./60)
    key_event(KEY_S,false)
    check(village.exit_armed and not dialog.visible, "Walking back did not rearm")
    approach(true)
    await process_frame
    tap(KEY_ENTER)
    village._process(.016)
    check(not dialog.visible, "Keep exploring failed")
    approach(false)
    await process_frame
    tap(KEY_RIGHT)
    check(dialog.leave.has_focus(),"Keyboard navigation failed")
    if failed:
        quit(1)
        return
    print("Trigger, movement lock, stay, escape, re-entry and focus passed. Confirming quit.")
    tap(KEY_ENTER)
    await create_timer(1.0).timeout
    push_error("Quit did not close the game")
    quit(1)
