vldr s15, [pc, #116]
vldr s14, [pc, #116]
b 0x37ebcee4
add r0, sp, #0x3c
ldm r0, {r0, r6, r8, fp}
str r1, [r0]
str lr, [r6]
str ip, [r8]
str r7, [fp]
b 0x37ebcbc4
