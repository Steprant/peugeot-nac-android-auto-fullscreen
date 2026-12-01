ldr r9, [r5, #0x48]
ldr r3, [r9, #8]
add r4, r4, r3
add r1, r4, #4
ldr r0, [r9, r1, lsl #2]
ldm r0, {r0, r1, r3}
cmp r1, #0
bne stock_fb
mov ip, #1920
cmp r0, #2
cmpeq r3, #240
moveq lr, #360
movweq r7, #1080
beq 0x37ebd10c
cmp r0, #1
cmpeq r3, #180
movweq lr, #432
movweq r7, #1152
beq 0x37ebd10c
stock_fb:
vldr s13, [r5, #0x20]
vldr s12, [r5, #0x1c]
vcvt.f32.u32 s0, s13
vcvt.f32.u32 s11, s12
cmp r0, #2
beq 0x37ebd100
vldr s15, [pc, #656]
vldr s14, [pc, #656]
do_scale:
vdiv.f32 s3, s0, s14
vdiv.f32 s4, s11, s15
vcmpe.f32 s3, s4
vmrs APSR_nzcv, fpscr
vmovmi.f32 s4, s3
vmul.f32 s5, s4, s15
vmul.f32 s6, s4, s14
vcvt.u32.f32 s7, s5
vcvt.u32.f32 s8, s6
vmov ip, s7
vmov r7, s8
ldr r2, [r5, #0x1c]
ldr r5, [r5, #0x20]
rsb r1, ip, r2
rsb lr, r7, r5
b 0x37ebd10c
