# Pocket Watch, p.217
# steps 141
10 "CLK"CLEAR:K=.1262:INPUT"H?",H,"M?",M,"S?",S
20 S=S+5:S=S*(S<60):M=M+(S=0):M=M*(M<60):H=H+(M=0)*(S=0):H=H*(H<24)
30 Y=Y+K:IF Y<1 THEN 30
40 Y=Y-1:PAUSE H;M;S:GOTO 20
#
# The session never ends (an endless clock loop): it is kept with ~ so that
# check.py does not run it. Checked by hand: the first displays match.
#> CLK
#? 8
#? 59
#? 45
#= 8.59.50.
# erratum: the book shows 8.59.50; PAUSE H;M;S ends with the point, as in 9.0.0.
#= 8.59.55.
# erratum: the book shows 8.59.55; as above
#= 9.0.0.
#= 9.0.5.
