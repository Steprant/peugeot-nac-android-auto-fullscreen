ldrd r2, r3, [sp, #0x10]
mov sb, #1
mov sl, #2
str sb, [sp, #0x20]
str sl, [sp, #0xc]
cmp r2, #0
cmpeq r3, #360
moveq r3, #240
streq r3, [sp, #0x14]
moveq r3, #180
mov fp, r3
ldr r0, [r4, #0x50]
bl 0x37e273ec
mov r3, r0
ldr r2, [sp, #0x14]
mov r1, sl
mov r0, r4
bl 0x37e26eb8
mov r1, r5
str r0, [sp, #0x24]
mov r0, r6
bl 0x37e2552c
mov r1, sb
mov r0, r4
str sl, [sp, #0x20]
str sb, [sp, #0xc]
bl 0x37e260d8
str fp, [sp, #0x14]
b 0x37ebca40

/* 0x37ebc9c0: helper jumped to from 0x37ebdbf4 for exact WHD 720p without 1080p */
cmp r8, #720
ldreq r0, [sp, #0x28]
cmpeq r0, #1920
cmpeq sl, #1280
ldreq r2, [r4, #0x2c]
cmpeq r2, #0
streq r2, [r4, #0x28]
moveq r2, #240
streq r2, [r4, #0x2c]
b 0x37ebd9dc
