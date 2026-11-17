# Calendar - Moon, p.17
# uses cal_dj.bas
# steps 349
100 "MOON"INPUT"DATE M?",M,"D?",D,"Y?",Y:GOSUB "DJ"
110 M=(J+4.867)/29.53058:M=2*(M-INT M)-1:N=ABS M
120 USING"##.##":PRINT"MOON LIT ABOUT ";N
130 Z$="NEW":IF M LET Z$="FULL"
140 PRINT"HEADED FOR A ";Z$;" MOON.":GOTO 1
#
#> MOON
#? 6
#? 25
#? 1982
#= MOON LIT ABOUT 0.27
#= HEADED FOR A FULL MOON.
# erratum: the book shows NEW; M is +0.276 and the real machine takes
# that IF as true (BC26), and June 25, 1982 was 4 days after new moon
