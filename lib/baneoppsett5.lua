-- Generert av Util/baner/hule.py 5. Ikke rediger for hånd.
-- Plassering av flisene (sentrum), dødslinja, målet og bakgrunnen for bane 5,
-- i spillenheter. Marken står som i alle baner i del1 = (0, 0).
return {
    fliser = {
        { x = 2800, y = 1175 },
        { x = 7340, y = 2761 },
        { x = 9960, y = 4665 },
        { x = 14020, y = 7081 },
        { x = 18960, y = 9671 },
    },
    dod = { x = 9010, y = 6018, rotasjon = 27.06 },
    mal2 = { x = 18020, y = 9539 },
    kamera = { x_maks = 16520, y_maks = 8874 },
    -- BARE FOR TESTING: banen flyttes så marken starter 1500 px før slutten.
    teststart = { x = 15320, y = 8198 },
    -- mørk jord over og under flisene (levelN.lua legger dem bak flisene)
    mork = {
        { -940, -41176, 4220, -996 },
        { -940, 3346, 4220, 43526 },
        { 3600, -39590, 6840, 590 },
        { 3600, 4932, 6840, 45112 },
        { 6220, -37686, 10900, 2494 },
        { 6220, 6836, 10900, 47016 },
        { 10280, -35270, 15840, 4910 },
        { 10280, 9252, 15840, 49432 },
        { 15220, -32680, 22700, 7500 },
        { 15220, 11842, 22700, 52022 },
    },
    bakgrunn = { rotasjon = 27.90, steg_x = 1767, steg_y = 935 },
}
