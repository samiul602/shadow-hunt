"""Shows a numbered contact sheet of a tilemap so you can pick tile indices.
Usage:  python tile_browser.py path/to/tilemap_packed.png [tile_size] [spacing]"""
import sys
import pygame

path = sys.argv[1]
tile = int(sys.argv[2]) if len(sys.argv) > 2 else 16
spacing = int(sys.argv[3]) if len(sys.argv) > 3 else 0
SCALE = 3

pygame.init()
sheet = pygame.image.load(path)
cols = (sheet.get_width() + spacing) // (tile + spacing)
rows = (sheet.get_height() + spacing) // (tile + spacing)
cell = tile * SCALE + 4
screen = pygame.display.set_mode((cols * cell, rows * cell))
pygame.display.set_caption(f"{path}  -  {cols} x {rows} tiles  (Esc to close)")
sheet = sheet.convert_alpha()
font = pygame.font.Font(None, 20)

clock = pygame.time.Clock()
running = True
while running:
    for e in pygame.event.get():
        if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
            running = False

    screen.fill((60, 60, 70))
    for i in range(cols * rows):
        c, r = i % cols, i // cols
        src = pygame.Rect(c * (tile + spacing), r * (tile + spacing), tile, tile)
        img = pygame.transform.scale(sheet.subsurface(src), (tile * SCALE, tile * SCALE))
        x, y = c * cell + 2, r * cell + 2
        pygame.draw.rect(screen, (70, 110, 70), (x, y, tile * SCALE, tile * SCALE))  # backdrop shows transparency
        screen.blit(img, (x, y))
        screen.blit(font.render(str(i), True, (0, 0, 0)), (x + 2, y + 2))   # black shadow
        screen.blit(font.render(str(i), True, (255, 255, 0)), (x + 1, y + 1))
    pygame.display.flip()
    clock.tick(30)

pygame.quit()