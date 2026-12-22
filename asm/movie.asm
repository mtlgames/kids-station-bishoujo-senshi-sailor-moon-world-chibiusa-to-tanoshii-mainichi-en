; Captions over the movies, drawn into the decoded picture (decision D10; notes: docs/re/disc.md, "Movies").
; tools/captions.py runs this over EVENT.BIN and OPENING.BIN, which hold the same player at different addresses. It
; passes OVERLAY_IN, OVERLAY_OUT, the four calls to take over (FIND, NEXT, DECODE, UPLOAD), CODE and CODE_ROOM (space
; behind the overlay's own end, which the overlay's file now covers) and MOVIES, its table:
;   MOVIES: (address of the file name, address of the captions), ends with 0
;   a caption, 84 bytes; a list of them ends with a caption whose first frame is 0:
;     00 first frame   02 last frame                                  halves, counted from 1
;     04 first strip   05 strips   06 y   07 height                   the picture; 0 strips = none
;     08 first strip   09 strips   0A top   0B split   0C bottom      the cover; 0 strips = none
;     0D, 0E fade in, fade out: strength gained a frame, in 16ths of a step; 8 steps = opaque
;     10 address of the pixels: strip after strip, 8 bytes a row, 4 bits a pixel, the left one in the low bits
;     14 16 colours: red, green, blue, strength (0-8); colour 0 is never drawn
; The cover hides what stood there: rows top..split-1 repeat the row above them, split..bottom-1 the row below them.

.psx
.open OVERLAY_IN, OVERLAY_OUT, 0x80063E68

FIND_FILE   equ 0x800241BC          ; CdSearchFile(result, name)
NEXT_FRAME  equ 0x80024F2C          ; StGetNext(&data, &header): 0 = there is one; header + 8 = its number
START       equ 0x8002E314          ; DecDCTin(data, mode)
LOAD_IMAGE  equ 0x8002A914          ; LoadImage(rectangle, pixels)

.org FIND
    jal     movie_find
.org NEXT
    jal     movie_next
.org DECODE
    jal     movie_decode
.org UPLOAD
    jal     movie_upload

.org CODE
.area CODE_ROOM, 0
vars:
    .word   0                       ; 0 captions of the movie that plays, 0 = none
    .word   0                       ; 4 number of the frame read last (one ahead of the picture)
    .word   0                       ; 8 number of the frame being decoded

; A movie is opened: find its captions.
movie_find:
    la      t0, vars
    sw      zero, 0(t0)
    sw      zero, 4(t0)
    sw      zero, 8(t0)
    la      t1, MOVIES
@@next:
    lw      t2, 0(t1)
    lw      t3, 4(t1)
    beqz    t2, @@done
    addiu   t1, t1, 8
    bne     t2, a1, @@next
    nop
    sw      t3, 0(t0)
@@done:
    j       FIND_FILE
    nop

; A frame comes from the disc: note its number.
movie_next:
    addiu   sp, sp, -0x18
    sw      ra, 0x10(sp)
    jal     NEXT_FRAME
    sw      a1, 0x14(sp)
    lw      t0, 0x14(sp)
    lw      ra, 0x10(sp)
    bnez    v0, @@none
    nop
    lw      t0, 0(t0)
    la      t1, vars
    lw      t0, 8(t0)
    nop
    sw      t0, 4(t1)
@@none:
    jr      ra
    addiu   sp, sp, 0x18

; The frame read last goes to the decoder: its strips come next.
movie_decode:
    la      t0, vars
    lw      t1, 4(t0)
    nop
    sw      t1, 8(t0)
    j       START
    nop

; A strip of 16 x 240 pixels (3 bytes each, 48 a row) is ready: a0 = its rectangle, a1 = its pixels.
movie_upload:
    la      t0, vars
    lw      t1, 0(t0)
    lw      t2, 8(t0)
    beqz    t1, @@plain
    nop
    addiu   sp, sp, -0x78
    sw      s0, 0x10(sp)
    sw      s1, 0x14(sp)
    sw      s2, 0x18(sp)
    sw      s3, 0x1C(sp)
    sw      s4, 0x20(sp)
    sw      s5, 0x24(sp)
    sw      s6, 0x28(sp)
    sw      s7, 0x2C(sp)
    sw      a0, 0x70(sp)
    sw      a1, 0x74(sp)
    lhu     v0, 0(a0)
    li      v1, 24                  ; a strip is 24 halves wide
    divu    v0, v1
    move    s2, t1                  ; caption
    move    s1, t2                  ; frame
    move    s3, a1                  ; the strip's pixels
    li      t9, 8                   ; opaque
    mflo    s0                      ; number of the strip

@@caption:
    lhu     t0, 0(s2)
    lhu     t1, 2(s2)
    beqz    t0, @@end
    slt     t2, s1, t0
    bnez    t2, @@skip
    slt     t2, t1, s1
    bnez    t2, @@skip
    nop

    ; the cover
    lbu     t0, 0x08(s2)
    lbu     t1, 0x09(s2)
    subu    t0, s0, t0
    sltu    t0, t0, t1
    beqz    t0, @@picture
    lbu     t0, 0x0A(s2)
    lbu     t1, 0x0B(s2)
    lbu     t2, 0x0C(s2)
    sll     v0, t0, 1
    addu    v0, v0, t0
    sll     v0, v0, 4
    addu    t3, s3, v0              ; top row
    sll     v0, t1, 1
    addu    v0, v0, t1
    sll     v0, v0, 4
    addu    t4, s3, v0              ; split
    beq     t3, t4, @@below
    nop
@@from_above:
    lw      v0, -48(t3)
    addiu   t3, t3, 4
    bne     t3, t4, @@from_above
    sw      v0, -4(t3)
@@below:
    sll     v0, t2, 1
    addu    v0, v0, t2
    sll     v0, v0, 4
    addu    t3, s3, v0              ; row under the cover
    beq     t3, t4, @@picture
    nop
@@from_below:
    lw      v0, 44(t3)
    addiu   t3, t3, -4
    bne     t3, t4, @@from_below
    sw      v0, 0(t3)

    ; the picture
@@picture:
    lbu     t0, 0x04(s2)
    lbu     t1, 0x05(s2)
    subu    t0, s0, t0              ; strip of the picture
    sltu    t1, t0, t1
    beqz    t1, @@skip
    lhu     t1, 0(s2)
    lbu     t2, 0x0D(s2)
    subu    t1, s1, t1
    addiu   t1, t1, 1
    mult    t1, t2
    lhu     t1, 2(s2)
    lbu     t2, 0x0E(s2)
    subu    t1, t1, s1
    addiu   t1, t1, 1
    mflo    s4
    srl     s4, s4, 4               ; strength by the frames since the first
    nop
    mult    t1, t2
    mflo    v0
    srl     v0, v0, 4               ; and by those left
    slt     v1, v0, s4
    beqz    v1, @@in
    nop
    move    s4, v0
@@in:
    slt     v1, s4, t9
    beqz    v1, @@pixels            ; full strength: the colours as they are
    addiu   s5, s2, 0x14
    addiu   s5, sp, 0x30            ; else a weaker set
    addiu   t2, s2, 0x14
    move    t3, s5
    li      t1, 16
@@colour:
    lw      v0, 0(t2)
    addiu   t2, t2, 4
    srl     v1, v0, 24
    mult    v1, s4
    sll     v0, v0, 8
    srl     v0, v0, 8
    mflo    v1
    srl     v1, v1, 3
    sll     v1, v1, 24
    or      v0, v0, v1
    sw      v0, 0(t3)
    addiu   t1, t1, -1
    bnez    t1, @@colour
    addiu   t3, t3, 4
@@pixels:
    lbu     t5, 0x07(s2)
    lw      t6, 0x10(s2)
    mult    t0, t5
    lbu     t7, 0x06(s2)
    sll     t5, t5, 3               ; bytes of a strip of the picture
    mflo    v0
    sll     v0, v0, 3
    addu    t6, t6, v0
    sll     v0, t7, 1
    addu    v0, v0, t7
    sll     v0, v0, 4
    addu    t4, s3, v0              ; where it goes
@@byte:
    lbu     s6, 0(t6)
    addiu   t6, t6, 1
    bnez    s6, @@pixel
    li      s7, 1
    b       @@next_byte
    addiu   t4, t4, 6
@@pixel:
    andi    v0, s6, 0x0F
    beqz    v0, @@drawn
    sll     v0, v0, 2
    addu    v0, v0, s5
    lw      v0, 0(v0)
    nop
    srl     v1, v0, 24
    beq     v1, t9, @@opaque
    nop
    beqz    v1, @@drawn
    li      t2, 3
@@mix:                              ; old + (new - old) * strength / 8, three times
    lbu     a2, 0(t4)
    andi    a3, v0, 0xFF
    subu    a3, a3, a2
    mult    a3, v1
    srl     v0, v0, 8
    addiu   t2, t2, -1
    mflo    a3
    sra     a3, a3, 3
    addu    a2, a2, a3
    sb      a2, 0(t4)
    bnez    t2, @@mix
    addiu   t4, t4, 1
    b       @@drawn
    addiu   t4, t4, -3
@@opaque:
    sb      v0, 0(t4)
    srl     v0, v0, 8
    sb      v0, 1(t4)
    srl     v0, v0, 8
    sb      v0, 2(t4)
@@drawn:
    srl     s6, s6, 4
    addiu   t4, t4, 3
    bnez    s7, @@pixel
    addiu   s7, s7, -1
@@next_byte:
    addiu   t5, t5, -1
    bnez    t5, @@byte
    nop
@@skip:
    b       @@caption
    addiu   s2, s2, 84

@@end:
    lw      a0, 0x70(sp)
    lw      a1, 0x74(sp)
    lw      s0, 0x10(sp)
    lw      s1, 0x14(sp)
    lw      s2, 0x18(sp)
    lw      s3, 0x1C(sp)
    lw      s4, 0x20(sp)
    lw      s5, 0x24(sp)
    lw      s6, 0x28(sp)
    lw      s7, 0x2C(sp)
    addiu   sp, sp, 0x78
@@plain:
    j       LOAD_IMAGE
    nop
.endarea

.close
