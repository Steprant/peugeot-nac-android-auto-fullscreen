ldr r0, [r4, #0x50]
bl 0x37e273ec
cmp r0, #3
beq 0x37ebca7c
bic r0, r0, #1
cmp r0, #4
bne 0x37ebca24
ldr r2, [sp, #0x10]
ldr r3, [sp, #0x14]
cmp r2, #0
cmpeq r3, #240
moveq r0, #180
movne r0, #0
str r0, [sp, #0x14]
strne r0, [sp, #0x10]
