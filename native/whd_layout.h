/* MIT. Standalone projection arithmetic. These are local types, not a device ABI. */
#ifndef WHD_LAYOUT_H
#define WHD_LAYOUT_H

#include <stdint.h>

enum { WHD_INVALID = -1, WHD_UNCHANGED = 0, WHD_READY = 1 };
#define WHD_NO_TOUCH UINT32_MAX

typedef struct {
    /* Video mode 1/2/3 = 480p/720p/1080p. Margins are totals, in encoded pixels. */
    uint32_t mode, margin_w, margin_h;
    uint32_t other[5]; /* Preserve frame rate, density, preference and opaque data. */
    /* Full logical frame and margins in panel pixels, before clipping. */
    uint32_t logical_margin_w, logical_margin_h, logical_w, logical_h;
} WhdMode;

typedef struct {
    uint32_t width, height, screen_class;
    uint32_t automatic, projection_focus;
    uint32_t count;
    WhdMode modes[3]; /* In preference order. Only the first count entries are used. */
} WhdList;

/* Use a scratch copy of the input list. The first entry is the primary mode.
 * Errors and non-target inputs leave the entire list unchanged. */
int whd_prepare(WhdList *list);

/* Encoded pixel centre packed as (y << 16) | x, or WHD_NO_TOUCH.
 * The caller owns contact lifetimes and must release active contacts on focus loss. */
uint32_t whd_touch(const WhdList *list, uint32_t mode, uint32_t x, uint32_t y);

#endif
