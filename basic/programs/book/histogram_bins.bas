# Histogram Bins, p.137
# steps 183
10 "HB"CLEAR:G=7:INPUT"BIN WIDTH?",B,"STARTING AT?",C
20 INPUT"VALUE?",D:E=INT ((D-C)/B)+8:A(E)=A(E)+1:F=F*(E<=F)+E*(E>F):GOTO 20
30 G=G+1:IF G>F THEN 1
40 D=BG-8B+C:E=D+B:PRINT"BIN RANGE->"
50 PRINT D,E:PRINT"TALLY= ";A(G):GOTO 30
#
# the tallies after the second bin are from Fig. 16
#> HB
#? 10
#? 0
#? 54
#? 77
#? 23
#? 19
#? 71
#? 34
#? 46
#? 42
#? 7
#? 96
#? 31
#? 59
#? 69
#? 67
#? 84
#? 12
#? 39
#? 55
#? 65
#? 55
#? 65
#? 84
#? 53
#? 42
#?
#= BIN RANGE- >
#= 0. 10.
#= TALLY= 1.
#= BIN RANGE- >
#= 10. 20.
#= TALLY= 2.
#= BIN RANGE- >
#= 20. 30.
#= TALLY= 1.
#= BIN RANGE- >
#= 30. 40.
#= TALLY= 3.
#= BIN RANGE- >
#= 40. 50.
#= TALLY= 3.
#= BIN RANGE- >
#= 50. 60.
#= TALLY= 5.
#= BIN RANGE- >
#= 60. 70.
#= TALLY= 4.
#= BIN RANGE- >
#= 70. 80.
#= TALLY= 2.
#= BIN RANGE- >
#= 80. 90.
#= TALLY= 2.
#= BIN RANGE- >
#= 90. 100.
#= TALLY= 1.
