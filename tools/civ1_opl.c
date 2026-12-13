/* Small dynamic-library bridge to the separately licensed Nuked-OPL3. */
#include <stdlib.h>
#include "vendor/nuked-opl3/opl3.h"

void *civ_opl_create(unsigned sample_rate)
{
    opl3_chip *chip = calloc(1, sizeof(*chip));
    if (chip) OPL3_Reset(chip, sample_rate);
    return chip;
}

void civ_opl_write(void *chip, unsigned reg, unsigned value)
{
    OPL3_WriteReg(chip, (uint16_t)reg, (uint8_t)value);
}

void civ_opl_generate(void *chip, int16_t *samples, unsigned frames)
{
    OPL3_GenerateStream(chip, samples, frames);
}

void civ_opl_destroy(void *chip)
{
    free(chip);
}
