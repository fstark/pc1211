# Random Numbers-Reals from A to B, p.243
# seed
# steps 63
10 "RNDR"INPUT"(A TO B) A?",A,"B?",B
20 R=π+997R:R=R-INT R:PRINT A+RB-RA:GOTO 20
#
# The session never ends (it prints until ON is pressed) and its numbers depend
# on R left by earlier programs: it is kept with ~ so that check.py does not run it.
#> RNDR
#? π
#? 2π
#= 3.586420183
#= 4.114901098
#= 3.222807851
#= 6.018153796
#= 3.243785836
