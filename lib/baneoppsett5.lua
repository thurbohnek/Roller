-- Generert av Util/baner/hule.py 5. Ikke rediger for hånd.
-- Plassering av flisene (sentrum), dødslinja, målet og bakgrunnen for bane 5,
-- i spillenheter. Marken står som i alle baner i del1 = (0, 0).
return {
    fliser = {
        { x = 2800, y = 1155 },
        { x = 7260, y = 3443 },
        { x = 11720, y = 5577 },
        { x = 15780, y = 7711 },
    },
    dod = { x = 8679, y = 5536, rotasjon = 26.22 },
    mal2 = { x = 17359, y = 8856 },
    kamera = { x_maks = 15859, y_maks = 8148 },
    -- BARE FOR TESTING: banen flyttes så marken starter 1500 px før slutten.
    teststart = { x = 14659, y = 7473 },
    bakgrunn = { rotasjon = 27.03, steg_x = 1781, steg_y = 908 },
}
