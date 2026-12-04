import pygame


def visible_cells(clip: pygame.Rect, cell_size: int) -> pygame.Rect:
    """Return all grid cells touched by the half-open pixel rectangle."""
    if not clip.width or not clip.height:
        return pygame.Rect(0, 0, 0, 0)
    left, top = clip.left // cell_size, clip.top // cell_size
    return pygame.Rect(left, top, (clip.right - 1) // cell_size - left + 1,
                       (clip.bottom - 1) // cell_size - top + 1)
