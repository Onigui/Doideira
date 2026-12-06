    .set noreorder
    .text
    .globl _start
    .type _start, @function
_start:
    # a3 = 0 para soma, diferente de 0 para o teste de instruções.
    beq     $a3, $zero, start_sum
    nop
    j       alu_diagnostic
    nop
start_sum:
    # a0 = limite da soma, a1 = endereço de resultado em RAM.
    addu    $s0, $ra, $zero
    addu    $s1, $a1, $zero
    jal     sum_to
    nop
    sw      $v0, 0($s1)
    addu    $ra, $s0, $zero
    jr      $ra
    nop
    .size _start, . - _start

    .globl sum_to
    .type sum_to, @function
sum_to:
    addu    $v0, $zero, $zero
    beq     $a0, $zero, done
    nop
again:
    addu    $v0, $v0, $a0
    addiu   $a0, $a0, -1
    bne     $a0, $zero, again
    nop
done:
    jr      $ra
    nop
    .size sum_to, . - sum_to
