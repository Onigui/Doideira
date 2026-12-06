    .set noreorder
    .text
    .globl alu_diagnostic
    .type alu_diagnostic, @function

    # a0 aponta para dois operandos de 128 bits, o valor inicial dos
    # destinos e 16 posições de saída. Os resultados ficam também em r8–r23.
    .macro measure instruction, destination, offset
    lq      \destination, 32($a0)
    \instruction \destination, $a1, $a2
    sq      \destination, \offset($a0)
    .endm

alu_diagnostic:
    lq      $a1, 0($a0)
    lq      $a2, 16($a0)
    measure addu,  $8,   48
    measure and,   $9,   64
    measure daddu, $10,  80
    measure dsllv, $11,  96
    measure dsrav, $12, 112
    measure dsrlv, $13, 128
    measure dsubu, $14, 144
    measure nor,   $15, 160
    measure or,    $16, 176
    measure sllv,  $17, 192
    measure slt,   $18, 208
    measure sltu,  $19, 224
    measure srav,  $20, 240
    measure srlv,  $21, 256
    measure subu,  $22, 272
    measure xor,   $23, 288
    jr      $ra
    nop
    .size alu_diagnostic, . - alu_diagnostic
