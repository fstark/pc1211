# Cannon Shot Game, P4-X-1: Sharp PC-1211 Applications Manual, pp.282-283
# (reference/). The distance to the target E and the wind W come from the
# number typed at INITIAL= (lines 500-550); a shell fired at speed V and
# angle Q (degrees) crashes into the barrier, misses by TARGET E, or hits
# (within 1). Start it with SHFT A in DEF mode, or RUN.
# demo CANNON
# run
# seed
# steps 393
10 "A":Z=0:INPUT "INITIAL=";S:GOSUB 500
20 D=P:GOSUB 500
30 W=O:GOSUB 500
40 E=P:GOSUB 500
50 J=O/200:A=E*J:GOSUB 500
60 J=O/200:C=E*J
70 B=E-A-C
80 BEEP 2:PAUSE E,W
90 INPUT "V,Q ?",G,F:Z=Z+1
100 H=G*COS F+W:I=G*SIN F
110 K=I/H*A-4.9/(H*H)*A*A
120 L=I/H*(A+B)-4.9/(H*H)*(A+B)*(A+B)
130 IF K>D IF L>D GOTO 150
140 PAUSE "BARRIER":GOTO 80
150 M=H*I/4.9:N=M-E
160 IF ABS N<1 BEEP 5:PRINT "HIT!",Z:END
170 PAUSE "TARGET E",N
180 GOTO 80
500 Q=ABS (439147+Q+S)
510 T=ᴇ3+1:U=23*Q
520 Q=U-INT (U/T)*T
530 P=INT (ᴇ4*Q/T)
540 O=INT (ᴇ2*Q/T)
550 RETURN
#
# The manual's run (p.282): 123456, then 2000 at 80, then 1000 at 60.
# Not compared (# seed): its E 5574 and W 10 come from no value of Q left
# in memory with these lines 500-550: E 5574 needs Q 558 at the third
# draw, so Q 70 or 114 at the second, where W 10 needs 101 to 110. The
# manual's run was made with other lines.
# Its two TARGET E are lines 100-170 exactly for E 5574 and W 10:
# erratum: the manual shows TARGET E 1308045.682 for 138045.682
#? 123456
#= 5574 10
#? 2000
#? 80
#= TARGET E 138045.682
#= 5574 10
#? 1000
#? 60
#= TARGET E 84563.33795
#= 5574 10
