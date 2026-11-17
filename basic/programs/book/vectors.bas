# Vectors, p.269
# steps 565
10 "V+"GOSUB 200:A=A+D:B=B+E:C=C+F:GOTO 250
20 "V-"GOSUB 200:A=A-D:B=B-E:C=C-F:GOTO 250
30 "VC"GOSUB 200:Y=BF-CE:X=CD-AF:C=AE-BD:B=X:A=Y:GOTO 250
40 "VT"GOSUB 200:Y=ACS((AD+BE+CF)/√(AA+BB+CC)/√(DD+EE+FF)):Z$="THETA":GOTO 260
50 "VD"GOSUB 200:Y=AD+BE+CF:Z$="DOT":GOTO 260
60 "VM"GOSUB 230:Y=√(AA+BB+CC):Z$="MAG":GOTO 260
70 "VU"GOSUB 230:Y=√(AA+BB+CC):A=A/Y:B=B/Y:C=C/Y:GOTO 250
80 "VK"GOSUB 230:INPUT"SCALAR K?",K:A=AK:B=BK:C=CK:GOTO 250
90 "STP"GOSUB 200:INPUT"I3?",G,"J3?",H,"K3?",I
100 Y=AEI+BFG+CDH-CEG-BDI-AFH:Z$="STP":GOTO 260
200 INPUT"I1?",A,"J1?",B,"K1?",C
210 INPUT"I2?",D,"J2?",E,"K2?",F
220 RETURN
230 INPUT"I?",A,"J?",B,"K?",C
240 RETURN
250 PRINT"I= ";A:PRINT"J= ";B:PRINT"K= ";C:GOTO 1
260 PRINT Z$;"= ";Y:GOTO 1
#
#> V+
#? 3
#? 4
#? -5
#? 0
#? 2
#? 7
#= I= 3.
#= J= 6.
#= K= 2.
#> V-
#? 3
#? 1
#? 1
#? 2
#? 0
#? 1
#= I= 1.
#= J= 1.
#= K= 0.
#> VC
#? 3
#? 4
#? 0
#? 0
#? 1
#? -1
#= I= -4.
#= J= 3.
#= K= 3.
#> VT
#? 3
#? 4
#? 12
#? 1
#? 1
#? -1
#= THETA= 102.8299261
#> VD
#? 3
#? 4
#? 12
#? 1
#? 1
#? -1
#= DOT= -5.
#> VM
#? 3
#? 4
#? -12
#= MAG= 13.
#> VU
#? 3
#? 4
#? -12
#= I= 2.307692308E-01
#= J= 3.076923077E-01
#= K= -9.230769231E-01
# erratum: the book shows J=-9.230769231E-01; the third component is K, as in the other examples
#> VK
#? 2
#? 3
#? 0
#? 7
#= I= 14.
#= J= 21.
#= K= 0.
#> STP
#? 1
#? 2
#? 0
#? 3
#? -2
#? -1
#? 1
#? 4
#? 3
#= STP= -22.
