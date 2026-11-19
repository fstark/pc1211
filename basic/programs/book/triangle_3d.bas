# Triangles-In Space, p.267
# steps 302, 301 here
10 "T3D"FOR Z=1 TO 3:W=3Z-2:X=W+1:Y=3Z:INPUT"X?",A(W),"Y?",A(X),"Z?",A(Y):NEXT Z
20 R=AA+BB+CC:S=DD+EE+FF:T=GG+HH+II
30 J=√(R+S-2*(AD+BE+CF))
40 K=√(S+T-2*(DG+EH+FI))
50 L=√(T+R-2*(GA+HB+IC))
60 M=(J+K+L)/2:O=2*ACS√((MM-MK)/JL)
# erratum: the book prints PC=ACS-COS(N+O) and its 302 steps count the C; error 1 on the real machine (BC30)
70 N=2*ACS√((MM-MJ)/KL):P=ACS-COS(N+O)
80 PRINT"SIDE, OPP ANGLE":PRINT J,N:PRINT K,O:PRINT L,P
90 Q=JK*SIN P/2:PRINT"AREA= ";Q:GOTO 1
#
#> T3D
#? 0
#? 1
#? 3
#? 3
#? 0
#? 5
#? 4
#? 2
#? 2
#= SIDE, OPP ANGLE
#= 3.741657387 55.46241618
#= 3.741657387 55.46241618
#= 4.242640687 69.07516764
#= AREA= 6.538348419
