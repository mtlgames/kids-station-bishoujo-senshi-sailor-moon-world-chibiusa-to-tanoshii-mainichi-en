; English text engine: one-byte letters in the scripts, proportional drawing. Notes: docs/re/text.md.
; tools/engine.py runs this over the EXE and EVENT.BIN; it passes EXE_IN, EXE_OUT, EVENT_IN, EVENT_OUT, WIDTHS (96
; advance widths, characters 20-7F), ASCII_CODE (the code that turns a line into plain ASCII) and FIRST_CELL (font
; cell of the space, 6 px units). Everything stays inside the three routines it replaces: no free RAM is used.

.psx
.open EXE_IN, EXE_OUT, 0x8000F800

; ---- Unpacker: packed line at [800177D8] -> 800177F0. As the original, plus ASCII_CODE: from it to the end of the
; line the bytes 40-7F are ASCII and no longer indexes into the character table.
.org 0x8001771C
.area 0x800177D8 - 0x8001771C, 0
unpack:
    lui     t2, 0x8001
    lw      t3, 0x77D8(t2)          ; script position
    addiu   t4, t2, 0x77F0          ; output
    addiu   t5, t2, 0x7990          ; character table
    move    t6, zero                ; ASCII mode off
    move    v0, t4
@@next:
    lbu     v1, 0(t3)
    addiu   t3, t3, 1
    beqz    v1, @@end
    li      at, 0x13
    beq     v1, at, @@raw
    li      at, ASCII_CODE
    beq     v1, at, @@ascii
    slti    at, v1, 0x40
    bnez    at, @@copy
    slti    at, v1, 0x80
    beqz    at, @@high
    nop
    bnez    t6, @@copy
    nop
@@table:
    addiu   v1, v1, -0x40
    sll     v1, v1, 1
    addu    v1, v1, t5
    lbu     at, 0(v1)
    lbu     v1, 1(v1)
    sb      at, 0(t4)
    sb      v1, 1(t4)
    b       @@next
    addiu   t4, t4, 2
@@high:
    slti    at, v1, 0xA0
    bnez    at, @@pair
    slti    at, v1, 0xE0
    bnez    at, @@table
    nop
@@pair:
    sb      v1, 0(t4)
    addiu   t4, t4, 1
@@raw:
    lbu     v1, 0(t3)
    addiu   t3, t3, 1
@@copy:
    sb      v1, 0(t4)
    b       @@next
    addiu   t4, t4, 1
@@ascii:
    b       @@next
    li      t6, 1
@@end:
    sb      zero, 0(t4)
    jr      ra
    sw      t3, 0x77D8(t2)
.endarea

; ---- Drawing, single bytes 09-7F (a2 = t0 = the byte, s2 = x, s3 = text behind it, t1 = -1, a3 = 0).
; Was: a chain of range tests giving the 6 px glyph, and a lowered g p q y. Now cell = FIRST_CELL + byte - 20.
.org 0x80012268
.area 0x800122DC - 0x80012268, 0
    addiu   v0, a2, -0x0F
    sltiu   v0, v0, 4
    bnez    v0, 0x800122E0          ; button icons, as before
    move    a0, s6
    addiu   v1, a2, -0x20
    beqz    v1, 0x80012414          ; a space draws nothing (t1 is still -1)
    sltiu   v0, v1, 0x5F
    beqz    v0, 0x80012414
    nop
    j       0x80012414
    addiu   t1, v1, FIRST_CELL
advance:                            ; after the glyph: x += its width
    lbu     v1, -1(s3)
    lui     at, hi(advances - 0x20)
    addu    at, at, v1
    lbu     v0, lo(advances - 0x20)(at)
    j       0x8001269C
    addu    s2, s2, v0
.endarea

.org 0x800123B0
.area 0x80012414 - 0x800123B0, 0
advances:                           ; not "widths": armips names ignore case, and WIDTHS is a constant
    .incbin WIDTHS
.endarea

.org 0x800124C4
    j       advance
    nop

.close

; ---- Typing speed. The typer writes one character per tick, a full-width one or a 6 px letter alike, so English would
; appear at half the pace of the Japanese and trail the voice. Now a tick types two letters when two stand together.
; t2 = text, t1 = position (6: x), v0 = where v1 goes in the line buffer, t8 = 1 on the second letter.
.open EVENT_IN, EVENT_OUT, 0x80063E68

.org 0x800648F4                     ; was a nop behind lbu v1,(t2)
    move    t8, zero

.org 0x80064A78                     ; was: the address in v0 worked out a second time
.area 0x80064AF4 - 0x80064A78, 0
    sb      zero, 1(v0)
    lhu     v0, 6(t1)
    addiu   t2, t2, 1
    addiu   v0, v0, 6
    sh      v0, 6(t1)
    bnez    t8, @@done
    lbu     v1, 0(t2)
    nop
    addiu   v0, v1, -0x20
    sltiu   v0, v0, 0x5F
    beqz    v0, @@done              ; a code, a full-width character or the end: next tick
    nop
    j       0x800648F8
    li      t8, 1
@@done:
    j       0x80064C6C
    nop
.endarea

.close
