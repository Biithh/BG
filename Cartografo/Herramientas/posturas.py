"""Posturas de los científicos: hacia dónde apunta cada hueso (x derecha, y arriba, z delante)."""
PIERNAS = {1: (-.06, -.99, .18), 2: (-.03, -.98, -.18), 5: (.06, -.99, .18), 6: (.03, -.98, -.18)}
POSTURAS = {
    'quieto': dict(postura={**PIERNAS, 13: (-.2, -1, .03), 14: (-.1, -1, .16), 15: (0, -1, .12), 21: (.2, -1, .03), 22: (.1, -1, .16), 23: (0, -1, .12)},
                   ropa=dict(gafas=False)),
    'carpeta': dict(postura={**PIERNAS, 13: (-.2, -1, .02), 14: (.45, .05, 1), 15: (.6, .1, .7), 21: (.28, -1, -.02), 22: (-.38, .28, 1), 23: (-.6, -.15, .8)},
                    ropa=dict(gafas=True, carpeta=(-.03, 1.215, .36))),
    'espalda': dict(postura={**PIERNAS, 13: (-.28, -1, -.28), 14: (.5, -1, -.42), 15: (.8, -.6, -.1), 21: (.28, -1, -.28), 22: (-.5, -1, -.42), 23: (-.8, -.6, -.1)},
                    ropa=dict(gafas=True)),
    'cristal': dict(postura={**PIERNAS, 13: (-.2, -1, .03), 14: (-.08, -1, .2), 15: (0, -1, .15), 21: (.35, -.75, .55), 22: (.12, 1, .5), 23: (.05, 1, .12)},
                    ropa=dict(gafas=False)),
}
