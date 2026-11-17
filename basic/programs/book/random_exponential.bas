# Random Numbers-Exponential Distribution, p.237
# seed
# steps 48
10 "RNDE"INPUT"MEAN?";M
20 R=π+997R:R=R-INT R:PRINT -M*LN R:GOTO 20
#
# The session never ends (it prints until ON is pressed) and its numbers depend
# on R left by earlier programs: it is kept with ~ so that check.py does not run it.
#> RNDE
#? 50
#= 65.07705826
#= 41.35034278
#= 84.1209901
#= 33.93044871
#= 2.996731433
