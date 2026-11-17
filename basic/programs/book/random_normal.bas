# Random Numbers-Normal Distribution, p.241
# seed
# steps 117, 118 here: the listing read twice, nothing found
10 "RNDN"INPUT"MEAN?",M,"ST DEV?",D
20 GOSUB 40:S=R:GOSUB 40:A=2S-1:B=2R-1:B=AA+BB:IF 1<B THEN 20
30 PRINT DA*√(-2*LN B/B)+M:GOTO 20
40 R=π+997R:R=R-INT R:RETURN
#
# The session never ends (it prints until ON is pressed) and its numbers depend
# on R left by earlier programs: it is kept with ~ so that check.py does not run it.
#> RNDN
#? 50
#? 20
#= 40.93779009
#= 73.62533292
#= 34.21830622
#= 180.7990033
#= 36.72625559
