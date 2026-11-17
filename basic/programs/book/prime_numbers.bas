# Prime Numbers, p.231
# steps 100
10 "PRI"INPUT"START N?",X:X=INT(X/2)*2-1
20 X=X+2:Y=1
30 Y=Y+2:IF Y>√X PRINT X;" IS PRIME":GOTO 20
40 Z=X/Y:GOTO 30-10*(Z=INT Z)
#
# The session never ends (it searches until ON is pressed): it is kept with ~
# so that check.py does not run it. Checked by hand: the first displays match.
#> PRI
#? 100
#= 101. IS PRIME
#= 103. IS PRIME
#= 107. IS PRIME
