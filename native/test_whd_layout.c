/* MIT. Host-only exhaustive test. Run with native/whd_layout.c. */
#include "whd_layout.h"
#include <stdio.h>
#include <stdlib.h>

int main(void)
{
    /* Start from the 720p preference to also cover unsorted lists. */
    WhdList input = {
        .width = 1920, .height = 720, .screen_class = 5,
        .automatic = 1, .projection_focus = 1, .count = 3,
        .modes = { { .mode = 2 }, { .mode = 1 }, { .mode = 3 } }
    };
    if (whd_prepare(&input) != WHD_READY)
        return EXIT_FAILURE;
    const unsigned w[] = {800, 1280, 1920};
    const unsigned h[] = {300, 480, 720};
    const unsigned top[] = {90, 120, 180};
    unsigned checked = 0;
    for (unsigned i = 0; i < 3; ++i) {
        for (unsigned y = 0; y < 720; ++y) {
            unsigned fy = top[i] + (unsigned)((y + 0.5) * h[i] / 720);
            for (unsigned x = 0; x < 1920; ++x) {
                unsigned fx = (unsigned)((x + 0.5) * w[i] / 1920);
                if (whd_touch(&input, i + 1, x, y) != ((fy << 16) | fx)) {
                    fprintf(stderr, "Mismatch in mode %u at %u,%u\n", i + 1, x, y);
                    return EXIT_FAILURE;
                }
                ++checked;
            }
        }
    }
    input.projection_focus = 0;
    for (unsigned i = 1; i <= 3; ++i)
        if (whd_touch(&input, i, 0, 0) != WHD_NO_TOUCH)
            return EXIT_FAILURE;
    printf("%u panel-to-frame mappings verified on host\n", checked);
    return EXIT_SUCCESS;
}
