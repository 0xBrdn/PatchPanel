import pygame

from patchpanel.core.mission_score import MissionScore
from patchpanel.ui.theme import ACCENT, BACKGROUND, SURFACE, TEXT, WARNING


def show_debrief(screen: pygame.Surface, font: pygame.font.Font, score: MissionScore) -> bool:
    margin = 32
    row_height = font.get_linesize() + 10
    total = len(score.objectives)
    offset = 0
    timeline = False

    while True:
        screen.fill(BACKGROUND)
        header = (
            (f"{score.role} Team debrief    {score.outcome.value}", ACCENT),
            (f"Objective score: {score.percent}%    ({score.completed}/{total} met)", TEXT),
            (f"Security posture: {score.posture}", TEXT),
        )
        if score.role == "Blue":
            header += ((f"Team score: {score.team_percent}%    False positives: {score.alert_fatigue}", TEXT),)
        if score.role == "Red":
            header += ((f"Stealth score: {score.stealth_percent}%", TEXT),)
        else:
            header += ((f"Alert fatigue: {score.fatigue_rating}", TEXT),)
        capacity = max(1, (screen.get_height() - 2 * margin) // row_height - len(header) - 2)
        for row, (label, color) in enumerate(header):
            screen.blit(font.render(label, True, color), (margin, margin + row * row_height))

        entries = len(score.timeline) if timeline else total
        title = "Incident timeline" if timeline else "Objectives"
        screen.blit(font.render(title, True, ACCENT), (margin, margin + len(header) * row_height))
        if timeline and not entries:
            screen.blit(font.render("No incidents recorded", True, TEXT), (margin, margin + (len(header) + 1) * row_height))
        for row, index in enumerate(range(offset, min(offset + capacity, entries)), len(header) + 1):
            y = margin + row * row_height
            screen.fill(SURFACE, (margin, y, screen.get_width() - 2 * margin, row_height - 2))
            if timeline:
                timestamp, detail = score.timeline[index]
                screen.blit(font.render(f"{timestamp:.1f}s   {detail}", True, TEXT), (margin + 8, y + 3))
                continue
            name, met = score.objectives[index]
            screen.blit(font.render("Met" if met else "Unmet", True, ACCENT if met else WARNING), (margin + 8, y + 3))
            screen.blit(font.render(name, True, TEXT), (margin + 100, y + 3))

        hint = "[Tab] Objectives / incident timeline    [Enter/Esc] Finish"
        if entries > capacity:
            hint += f"    [Up/Down] Scroll    {offset + 1}–{min(offset + capacity, entries)} of {entries}"
        screen.blit(font.render(hint, True, TEXT), (margin, screen.get_height() - margin - row_height))
        pygame.display.flip()
        event = pygame.event.wait()
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                return True
            if event.key == pygame.K_TAB:
                timeline = not timeline
                offset = 0
            if event.key in (pygame.K_UP, pygame.K_DOWN):
                step = 1 if event.key == pygame.K_DOWN else -1
                offset = max(0, min(offset + step, entries - capacity))
