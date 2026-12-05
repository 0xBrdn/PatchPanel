from collections.abc import Callable
from functools import partial
from pathlib import Path

import pygame

from patchpanel.audio.music import AdaptiveMusic
from patchpanel.core.detection.level import DetectionTier
from patchpanel.audio.ambience import Ambience
from patchpanel.audio.backends import create_backend
from patchpanel.audio.manifest import SoundBank
from patchpanel.audio.mapping import SoundMapping
from patchpanel.core.sandbox import CampaignProgress
from patchpanel.core.settings import Settings, settings_path
from patchpanel.core.npc import NPC
from patchpanel.core.actor import Actor
from patchpanel.core.mission_monitor import MissionMonitor, Outcome
from patchpanel.core.mission_score import score_mission
from patchpanel.ui.cctv import CctvWall
from patchpanel.ui.debrief import show_debrief
from patchpanel.ui.floor_travel import travel_options
from patchpanel.ui.hud import MissionStatus, current_room, draw_hud
from patchpanel.ui.interaction import Interaction, draw_prompt, nearest_interaction
from patchpanel.ui.gadget_wheel import GadgetWheel
from patchpanel.ui.inventory import InventoryModal
from patchpanel.ui.ios_console import IosConsole
from patchpanel.ui.linux_console import LinuxConsole
from patchpanel.ui.menu import main_menu, scenarios
from patchpanel.ui.packet_inspector import PacketInspector
from patchpanel.ui.preferences import player_sprite
from patchpanel.ui.player import Player, movement_input
from patchpanel.ui.render.actor_animation import ActorAnimations, queue_actor
from patchpanel.ui.render.lighting import LightingPass
from patchpanel.ui.render.pipeline import DrawBuffer, Layer
from patchpanel.ui.room_map import TILE, RoomMap, example_map, sprite_atlas
from patchpanel.siem.triage import IncidentTriage
from patchpanel.ui.siem_console import SiemConsole
from patchpanel.ui.security_panel import SecurityPanel
from patchpanel.ui.whiteboard import Whiteboard
from patchpanel.ui.theme import SURFACE, TEXT

WINDOW_SIZE = (960, 640)
TICKS_PER_SECOND = 60
MAX_FRAME_MS = 250


def caption_text(cue: str) -> str:
    if cue.startswith("step_"):
        return "Footsteps nearby"
    labels = {"alarm_security": "Security alarm", "siem_alert": "Security console alert",
              "rj45_click_in": "Cable connected", "rj45_click_out": "Cable disconnected",
              "badge_beep_ok": "Badge accepted", "badge_beep_denied": "Badge denied", "door_open": "Door opened"}
    return labels.get(cue, cue.replace("_", " ").capitalize())


def run(
    update: Callable[[float], None] | None = None, *, room_map: RoomMap | None = None,
    mission: MissionStatus | None = None, monitor: MissionMonitor | None = None,
    menu_enabled: bool = False, lighting_enabled: bool = True,
) -> None:
    pygame.display.init()
    audio = create_backend()
    owns_font = not pygame.font.get_init()
    try:
        pygame.font.init()
        font = pygame.font.Font(None, 22)
        screen = pygame.display.set_mode(WINDOW_SIZE)
        pygame.display.set_caption("PatchPanel")
        manifest = Path(__file__).resolve().parents[3] / "assets" / "manifest.yaml"
        settings = Settings.load()
        bank = (SoundBank.from_manifest(manifest, audio, settings=settings) if manifest.is_file()
                else SoundBank(audio, manifest.parent, {}, seed=0))
        mapping = SoundMapping.load(Path(__file__).resolve().parents[1] / "audio" / "event_sounds.yaml")

        def play(layout: RoomMap, status: MissionStatus | None, active_monitor: MissionMonitor | None) -> bool | None:
            ambience = Ambience(bank, layout.ambience_zones())
            tier = active_monitor.detection.tier if active_monitor else DetectionTier.NORMAL
            music = AdaptiveMusic(bank, layout.world.cabling.events, tier=tier)
            animations = ActorAnimations(layout.world.clock, layout.world.cabling.events)
            siem = SiemConsole(layout, active_monitor.triage if active_monitor else IncidentTriage(layout.world.cabling.events))
            captions: dict[str, float] = {}

            def caption(cue: str) -> None:
                captions[caption_text(cue)] = layout.world.clock.sim_time + 2

            try:
                with mapping.with_overrides(layout.audio_overrides).listen(layout.world.cabling.events, bank,
                                    caption=caption if settings.accessibility.visual_captions else None):
                    return _play(screen, font, update, layout, status, active_monitor, menu_enabled, ambience, music,
                                 LightingPass(layout) if lighting_enabled else None, settings, animations, siem, captions)
            finally:
                siem.close()
                animations.close()
                music.close()
                ambience.close()

        if not menu_enabled:
            play(room_map if room_map is not None else example_map(), mission, monitor)
            return
        choices = scenarios(Path(__file__).resolve().parents[3] / "scenarios")
        progress_path = settings_path().with_name("campaign.json")
        campaign = CampaignProgress.load(progress_path)
        while selection := main_menu(screen, font, choices, settings, campaign):
            role, layout, selected_monitor = selection
            resume = play(layout, MissionStatus(role=role), selected_monitor)
            if layout.chapter and selected_monitor and selected_monitor.outcome == Outcome.WON:
                campaign.complete(layout.chapter, progress_path)
            if layout.sandbox:
                layout.sandbox.save(settings_path().with_name("sandbox.json"))
            if not resume:
                return
    finally:
        audio.close()
        if owns_font:
            pygame.font.quit()
        pygame.display.quit()


def _play(screen, font, update, room_map, mission, monitor, menu_enabled, ambience: Ambience, music: AdaptiveMusic,
          lighting: LightingPass | None, settings: Settings, animations: ActorAnimations, siem: SiemConsole,
          captions: dict[str, float]) -> bool | None:
    if mission is None:
        mission = MissionStatus(role=monitor.role if monitor else "Blue")
    if monitor is not None and mission.role != monitor.role:
        raise ValueError("HUD and mission monitor roles must match")
    font = pygame.font.Font(None, round(22 * max(0.75, min(2, settings.accessibility.text_scale))))
    look = settings.player_look
    bindings = settings.keybinds
    room_map.accessibility = settings.accessibility
    player = Player.spawn(room_map, look=look)
    player_actor = next((a for a in room_map.world.actors if a.id == "player"), None)
    sandbox = room_map.sandbox
    if sandbox and player and player_actor:
        player.position.update((pygame.Vector2(player_actor.position) + (0.5, 0.5)) * TILE)
    if player is not None and player_actor is None:
        spawn_room = current_room(room_map, player.position, None)
        if spawn_room is not None:
            player_actor = Actor("player", spawn_room, (int(player.position.x // TILE), int(player.position.y // TILE)))
            room_map.world.actors.append(player_actor)
    room_names = {room.id: room.name for room in room_map.world.rooms}
    room_id = None
    traveler: Actor | None = None
    travel_index = 0
    travel_notice = ""
    modal = None
    wheel: GadgetWheel | None = None
    console = None
    inspector = None
    whiteboard = Whiteboard(room_map.world) if room_map.whiteboards else None
    mission_ms = 0
    actions = f"[{bindings.inventory.upper()}] Inventory   [{bindings.gadgets.upper()}] Gadgets   [{bindings.packet_inspector.upper()}] Packets   [{bindings.cctv.upper()}] CCTV"
    navigation = (f"    [{bindings.vision_cones.upper()}] Cones" if lighting else "") + (f"    [{bindings.cancel.upper()}] Menu" if menu_enabled else "")
    hint = font.render(actions + navigation, True, TEXT, SURFACE)
    blue_hint = font.render(actions + f"   [{bindings.security_panel.upper()}] Security   [{bindings.siem.upper()}] SIEM" + navigation, True, TEXT, SURFACE)
    clock = pygame.time.Clock()
    tick_credit = 0

    while monitor is None or monitor.outcome == Outcome.RUNNING:
        elapsed_ms = clock.tick(TICKS_PER_SECOND)
        music.update(elapsed_ms)
        if isinstance(inspector, SecurityPanel) and mission.role != "Blue":
            inspector = None
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return
            if inspector is not None:
                if event.type == pygame.KEYDOWN and event.key == pygame.key.key_code(bindings.cancel):
                    inspector = None
                else:
                    inspector.handle(event)
                continue
            if console is not None:
                if event.type == pygame.KEYDOWN and event.key == pygame.key.key_code(bindings.cancel) and console.terminal.search is None:
                    console = None
                else:
                    console.terminal.handle(event)
                    if console.closed:
                        console = None
                continue
            if event.type != pygame.KEYDOWN or player is None:
                continue
            if modal is not None:
                if event.key in (pygame.key.key_code(bindings.cancel), pygame.key.key_code(bindings.inventory)):
                    modal = None
                else:
                    gesture = modal.handle(event.key)
                    if gesture == "gadget_wheel":
                        if wheel is None:
                            wheel = GadgetWheel(room_map.world, modal.actor)
                        wheel.index = wheel.gadgets.index(modal.items[modal.item])
                        wheel.mode = "wheel"
                        inspector, modal = wheel, None
                    elif gesture:
                        animations.gesture("player", gesture)
            elif sandbox and event.key == pygame.key.key_code(bindings.toggle_staff):
                sandbox.toggle_staff()
            elif sandbox and event.key == pygame.key.key_code(bindings.difficulty):
                sandbox.hard = not sandbox.hard
            elif sandbox and event.key == pygame.key.key_code(bindings.incident_replay):
                sandbox.start_exercise()
            elif event.key == pygame.key.key_code(bindings.vision_cones) and lighting is not None:
                lighting.debug_cones = not lighting.debug_cones
            elif event.key == pygame.key.key_code(bindings.cancel) and menu_enabled:
                return True
            elif event.key == pygame.key.key_code(bindings.siem) and mission.role == "Blue":
                inspector = siem
            elif event.key == pygame.key.key_code(bindings.security_panel) and mission.role == "Blue":
                inspector = SecurityPanel(room_map)
            elif event.key == pygame.key.key_code(bindings.cctv):
                inspector = CctvWall(room_map, mission.role)
            elif event.key == pygame.key.key_code(bindings.packet_inspector):
                inspector = PacketInspector(room_map)
            elif traveler is not None:
                continue
            elif event.key in (pygame.key.key_code(bindings.next_destination), pygame.key.key_code(bindings.travel)):
                tile = int(player.position.x // TILE), int(player.position.y // TILE)
                room_id = current_room(room_map, player.position, room_id)
                options = travel_options(room_map.world, room_id, tile)
                if options and room_id is not None:
                    if event.key == pygame.key.key_code(bindings.next_destination):
                        travel_index = (travel_index + 1) % len(options)
                        travel_notice = ""
                    else:
                        actor = next((a for a in room_map.world.actors if a.id == "player"), None)
                        if actor is None:
                            actor = Actor("player", room_id, tile)
                            room_map.world.actors.append(actor)
                        actor.room_id, actor.position = room_id, tile
                        option = options[travel_index % len(options)]
                        travel_notice = "" if option.use(room_map.world, actor) else "Unavailable"
                        if actor.in_transit:
                            traveler = actor
            elif event.key == pygame.key.key_code(bindings.door):
                target = nearest_interaction(room_map, player.position, bindings)
                if target is not None and target.target_id in room_map.doors:
                    door = next(d for d in room_map.world.doors if d.id == target.target_id)
                    actor = next((a for a in room_map.world.actors if a.id == "player"), None)
                    animations.gesture("player", "badge_swipe")
                    granted = door.attempt_access(room_map.world.cabling.events, actor.badge_level if actor else None,
                                                  badge_ids=actor.badge_ids if actor else (),
                                                  from_room=current_room(room_map, player.position, room_id))
                    if granted and not door.locked:
                        room_map.open_doors.add(door.id)
            elif event.key == pygame.key.key_code(bindings.interact):
                target = nearest_interaction(room_map, player.position, bindings)
                if target is not None and target.console == "whiteboard":
                    inspector = whiteboard
                elif target is not None and target.console in ("coffee_machine", "vending_machine"):
                    room_map.dispense(target.target_id, target.console)
                elif target is not None and target.console is not None:
                    console_type = LinuxConsole if target.console == "linux" else IosConsole
                    if target.console == "ios":
                        animations.gesture("player", "rack_opening")
                    console = console_type(room_map, target.target_id)
            elif event.key in (pygame.key.key_code(bindings.inventory), pygame.key.key_code(bindings.plug_cable), pygame.key.key_code(bindings.gadgets)):
                room_id = current_room(room_map, player.position, room_id)
                target = nearest_interaction(room_map, player.position, bindings)
                jack = None
                if event.key == pygame.key.key_code(bindings.plug_cable):
                    if target is None or target.target_id not in room_map.jacks:
                        continue
                    jack = target.target_id
                if room_id is not None:
                    actor = next((a for a in room_map.world.actors if a.id == "player"), None)
                    if actor is None:
                        actor = Actor("player", room_id, (int(player.position.x // TILE), int(player.position.y // TILE)))
                        room_map.world.actors.append(actor)
                    actor.room_id = room_id
                    actor.position = int(player.position.x // TILE), int(player.position.y // TILE)
                    if sandbox:
                        sandbox.restock()
                    if event.key == pygame.key.key_code(bindings.gadgets):
                        if wheel is None:
                            wheel = GadgetWheel(room_map.world, actor)
                        wheel.mode = "wheel"
                        inspector = wheel
                    else:
                        modal = InventoryModal(room_map.world, actor, room_id, jack)

        mission_ms += elapsed_ms
        direction = movement_input(bindings)
        tick_credit += min(elapsed_ms, MAX_FRAME_MS) * TICKS_PER_SECOND
        while tick_credit >= 1000:
            room_map.world.clock.advance()
            if traveler is not None and player is not None:
                if not traveler.in_transit:
                    room_id = traveler.room_id
                    player.position.update((pygame.Vector2(traveler.position) + (0.5, 0.5)) * TILE)
                    traveler = None
                    travel_index = 0
            elif player is not None and modal is None and console is None and inspector is None:
                player.move(direction, 1 / TICKS_PER_SECOND, room_map)
            if player_actor is not None and player is not None and not player_actor.in_transit:
                player_actor.position = int(player.position.x // TILE), int(player.position.y // TILE)
                player_actor.room_id = current_room(room_map, player.position, room_id) or player_actor.room_id
            if update is not None:
                update(1 / TICKS_PER_SECOND)
            for camera in room_map.cameras if not sandbox or sandbox.hard else ():
                camera.scan(room_map.world,
                            closed_doors={room_map.doors[d.id] for d in room_map.world.doors if not room_map.door_open(d)},
                            opaque_furniture=set(room_map.racks.values()))
            tick_credit -= 1000

        siem.update()
        if monitor is not None and monitor.advance(elapsed_ms) != Outcome.RUNNING:
            break
        buffer = DrawBuffer()
        room_map.terminal_host = console.target_id if isinstance(console, LinuxConsole) else None
        room_map.queue_draw(screen, buffer)
        atlas = sprite_atlas()
        for actor in room_map.world.actors:
            if isinstance(actor, NPC) and not actor.in_transit:
                x, y = actor.position
                center = (x * TILE + TILE // 2, y * TILE + TILE // 2)
                queue_actor(buffer, screen, atlas, actor.id, center, animations.npc_frame(actor))
        if player is not None:
            room_id = current_room(room_map, player.position, room_id)
            tile = int(player.position.x // TILE), int(player.position.y // TILE)
            ambience.update(room_id, tile, elapsed_ms / 1000)
            if lighting is not None:
                alarm = mission.active_alerts > 0 or (monitor is not None and monitor.detection.tier == DetectionTier.LOCKDOWN)
                buffer.add(Layer.LIGHTING, "player vision",
                           partial(lighting.draw, screen, tile, player.facing_degrees, alarm=alarm))
            action = "typing" if console is not None else "idle"
            if isinstance(inspector, (PacketInspector, SecurityPanel)):
                action = "tablet_hacking"
            frame = animations.frame("player", "body", (player.position.x, player.position.y),
                                     action, facing=player.facing_degrees)
            queue_actor(buffer, screen, atlas, "player", (round(player.position.x), round(player.position.y)), frame,
                        player_sprite(frame[0], look.body_color, look.outfit_color, look.hat, look.vest))
            interaction = nearest_interaction(room_map, player.position, bindings)
            options = travel_options(room_map.world, room_id, tile)
            if traveler is not None:
                prompt = "In transit"
            elif options:
                prompt = options[travel_index % len(options)].label_for(bindings.travel)
                if len(options) > 1:
                    prompt += f"   [{bindings.next_destination.upper()}] Next"
                if travel_notice:
                    prompt += f"   {travel_notice}"
            else:
                travel_index = 0
                travel_notice = ""
                prompt = ""
            if prompt:
                interaction = Interaction("landing", prompt, (round(player.position.x), round(player.position.y)))
            if interaction is not None:
                buffer.add(Layer.OVERLAYS, "interaction", partial(draw_prompt, screen, font, interaction))
        buffer.add(Layer.HUD, "status", partial(draw_hud, screen, font, room_names.get(room_id, "—"),
                                                mission, mission_ms, monitor, frame_ms=elapsed_ms, layout=room_map,
                                                room_id=room_id, player_tile=tile if player else None))
        if inspector is not None:
            buffer.add(Layer.HUD, "inspector", partial(inspector.draw, screen, font))
        elif console is not None:
            buffer.add(Layer.HUD, "console", partial(console.draw, screen, font))
        elif modal is not None:
            buffer.add(Layer.HUD, "modal", partial(modal.draw, screen, font))
        elif player is not None:
            active_hint = blue_hint if mission.role == "Blue" else hint
            if sandbox:
                difficulty = "Hard" if sandbox.hard else "Normal"
                controls = font.render(f"[{bindings.toggle_staff.upper()}] Staff   [{bindings.difficulty.upper()}] Difficulty: {difficulty}   [{bindings.incident_replay.upper()}] Start incident replay",
                                       True, TEXT, SURFACE)
                buffer.add(Layer.HUD, "sandbox", partial(screen.blit, controls, (8, screen.get_height() - 54)))
            corner = active_hint.get_rect(bottomright=(screen.get_width() - 8, screen.get_height() - 8))
            buffer.add(Layer.HUD, "hint", partial(screen.blit, active_hint, corner))
        for label, expiry in tuple(captions.items()):
            if expiry <= room_map.world.clock.sim_time:
                del captions[label]
        for index, label in enumerate(captions):
            text = font.render(label, True, TEXT, SURFACE)
            position = (10, screen.get_height() - 82 - index * font.get_linesize())
            buffer.add(Layer.HUD, "caption", partial(screen.blit, text, position))
        buffer.render()
        pygame.display.flip()
    return show_debrief(screen, font, score_mission(monitor, siem.incidents))


if __name__ == "__main__":
    run(menu_enabled=True)
