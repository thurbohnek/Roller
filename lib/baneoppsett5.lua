-- Generert av Util/baner/hule.py 5. Ikke rediger for hånd.
-- Plassering av flisene (sentrum), dødslinja, målet og bakgrunnen for bane 5,
-- i spillenheter. Marken står som i alle baner i del1 = (0, 0).
return {
    fliser = {
        { x = 2800, y = 1155 },
        { x = 7500, y = 3443 },
        { x = 12680, y = 5759 },
        { x = 17540, y = 8103 },
    },
    dod = { x = 8679, y = 5169, rotasjon = 24.07 },
    mal2 = { x = 17359, y = 8035 },
    kamera = { x_maks = 15859, y_maks = 7449 },
    -- BARE FOR TESTING: banen flyttes så marken starter 1500 px før slutten.
    teststart = { x = 14659, y = 6896 },
    bakgrunn = { rotasjon = 24.84, steg_x = 1814, steg_y = 840 },
}
