ldr r1, [r5, #0x28]
ldr lr, [r5, #0x2c]
ldr ip, [r5, #0x1c]
ldr r7, [r5, #0x20]
cmp r1, #0
cmpeq lr, #240
cmpeq ip, #1280
moveq lr, #360
moveq ip, #1920
movweq r7, #1080
b 0x37ebd10c
