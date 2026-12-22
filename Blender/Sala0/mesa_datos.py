# Distribución (mm) de los frontales de la mesa de trabajo. La usan mesa_texturas.py (serigrafía)
# y mesa.py (mandos): origen en la esquina inferior izquierda del panel, x derecha, z arriba.
# mando: (x, z, radio, ángulo del puntero, rótulo)   PPM = píxeles por milímetro de la serigrafía.
PPM = 10
OSC = dict(w=340, h=160, crt=(23, 40, 155, 142),
    grandes=[(197, 74, 14, 35, "VOLT/DIV"), (249, 74, 14, -50, "VOLT/DIV"), (303, 74, 14, 80, "TIEMPO/DIV")],
    peq=[(197, 121, 6.5, 10, "POSICIÓN"), (249, 121, 6.5, -25, "POSICIÓN"), (303, 121, 6.5, 0, "POSICIÓN"),
         (303, 40, 6.5, -40, "NIVEL"), (72, 17, 6, 40, "INTENS."), (103, 17, 6, -15, "FOCO"), (134, 17, 6, -70, "RETÍCULA")],
    toggles=[(185, 42, "CA"), (237, 42, "CC")], bnc=[(208, 18, "CH1"), (260, 18, "CH2"), (312, 18, "EXT")],
    boton=(28, 17), led=(46, 17))
MED = dict(w=440, h=130, medidores=[(20, 36, 138, 116), (152, 36, 270, 116)],
    grandes=[(322, 78, 18, 60, "ESCALA")], peq=[(388, 92, 10, -30, "GANANCIA")],
    toggles=[(364, 34, "FILTRO"), (390, 34, "RETENC."), (416, 34, "RED")], leds=[(364, 56, 0), (390, 56, 1), (416, 56, 2)],
    bornas=[(58, 16, 0), (84, 16, 1), (190, 16, 0), (216, 16, 1)])
GEN = dict(w=400, h=80, vfd=(20, 33, 172, 67),
    funciones=[(29 + 26 * i, 16) for i in range(6)], nombres=["FREC", "PERÍODO", "AMPL", "BARRIDO", "MEM", "LOCAL"],
    teclas=[(196 + 20 * c, 58 - 19 * f) for f in range(3) for c in range(4)], letras="789·456↑123↓",
    grandes=[(300, 43, 16, 20, "AJUSTE")], peq=[(342, 55, 6.5, -45, "NIVEL")], bnc=[(342, 20, "SALIDA"), (376, 20, "SINC")], boton=(376, 55))
