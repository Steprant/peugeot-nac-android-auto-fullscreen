/* MIT. Independent 8:3 layout for a projection surface already granted by its host. */
#include "whd_layout.h"

static int eligible(const WhdList *list)
{
    if (!list)
        return WHD_INVALID;
    if (list->width != 1920 || list->height != 720 ||
        (list->screen_class != 4 && list->screen_class != 5) ||
        list->automatic != 1 || list->projection_focus != 1)
        return WHD_UNCHANGED;
    if (!list->count || list->count > 3)
        return WHD_INVALID;

    /* Validate first so a malformed fallback never leaves a half-updated list. */
    uint32_t seen = 0;
    for (uint32_t i = 0; i < list->count; ++i) {
        uint32_t id = list->modes[i].mode;
        if (id < 1 || id > 3 || (seen & (1u << id)))
            return WHD_INVALID;
        seen |= 1u << id;
    }
    return WHD_READY;
}

static uint32_t frame_width(uint32_t mode)
{
    return mode == 3 ? 1920 : mode == 2 ? 1280 : 800;
}

static uint32_t frame_height(uint32_t mode)
{
    return mode == 3 ? 1080 : mode == 2 ? 720 : 480;
}

static uint32_t vertical_margin(uint32_t mode)
{
    return frame_height(mode) - frame_width(mode) * 3 / 8;
}

static uint32_t logical_height(uint32_t mode)
{
    /* 1920 / 800 = 12/5 for 480p. Both 16:9 modes scale to 1920 x 1080. */
    return mode == 1 ? 480 * 12 / 5 : 1080;
}

int whd_prepare(WhdList *list)
{
    int status = eligible(list);
    if (status != WHD_READY)
        return status;
    for (uint32_t i = 0; i < list->count; ++i) {
        WhdMode *m = &list->modes[i];
        m->margin_w = 0;
        m->margin_h = vertical_margin(m->mode);
        m->logical_w = list->width;
        m->logical_h = logical_height(m->mode);
        m->logical_margin_w = 0;
        m->logical_margin_h = m->logical_h - list->height;
    }
    return WHD_READY;
}

uint32_t whd_touch(const WhdList *list, uint32_t mode, uint32_t x, uint32_t y)
{
    if (eligible(list) != WHD_READY || x >= 1920 || y >= 720)
        return WHD_NO_TOUCH;
    for (uint32_t i = 0; i < list->count; ++i) {
        const WhdMode *m = &list->modes[i];
        if (m->mode != mode)
            continue;
        if (m->margin_w != 0 || m->margin_h != vertical_margin(mode) ||
            m->logical_w != 1920 || m->logical_h != logical_height(mode) ||
            m->logical_margin_w != 0 || m->logical_margin_h != m->logical_h - 720)
            return WHD_NO_TOUCH;
        /* One uniform scale for both axes. Coordinates are bounded before multiplying. */
        const uint32_t w = frame_width(mode);
        const uint32_t fx = ((2 * x + 1) * w) / (2 * 1920);
        const uint32_t fy = ((2 * y + 1) * w) / (2 * 1920) + m->margin_h / 2;
        return (fy << 16) | fx;
    }
    return WHD_NO_TOUCH;
}
