# Complex Number Functions, p.31
# steps 502
10 "C+"GOSUB 200:A=A+C:B=B+D:GOTO 250
20 "C-"GOSUB 200:A=A-C:B=B-D:GOTO 250
30 "C*"GOSUB 200:A(27)=AC-BD:B=AD+BC:A=A(27):GOTO 250
40 "C/"GOSUB 200:A(27)=AC+BD:A(28)=CC+DD:B=(BC-AD)/A(28):A=A(27)/A(28):GOTO 250
50 "1/C"GOSUB 230:A(27)=AA+BB:A=A/A(27):B=-B/A(27):GOTO 250
60 "RP"GOSUB 230:A(27)=√(AA+BB):A(28)=ACS(A/A(27))
65 B=A(28)*SGN B+A(28)*(B=0):A=A(27):GOTO 250
70 "PR"GOSUB 230:A(27)=A*COS B:B=A*SIN B:A=A(27):GOTO 250
80 "C2"GOSUB 230:A(27)=AA-BB:B=2AB:A=A(27):GOTO 250
90 "√C"GOSUB 230:A=√((A+√(AA+BB))/2):B=B/A/2:GOTO 250
200 INPUT"A1?",A,"B1?",B
210 INPUT"A2?",C,"B2?",D
220 RETURN
230 INPUT"A?",A,"B?",B
240 RETURN
250 PRINT A,B:GOTO 1
#
#> C+
#? 3
#? 4
#? 2
#? -7
#= 5. -3.
#> C-
#? A
#? B
#? 3
#? 0
#= 2. -3.
#> C*
#? 0
#? 2
#? 3
#? 4
#= -8. 6.
#> C/
#? 8
#? -6
#? 3
#? 4
#= 0. -2
#> 1/C
#? 3
#? 4
#= 0.12 -0.16
#> 1/C
#? A
#? B
#= 3. 4.
#> RP
#? 3
#? 4
#= 5. 53.13010235
#> PR
#? 5
#? 53.13010235
#= 3. 4.
#> C2
#? 3
#? -4
#= -7. -24.
#> √C
#? A
#? B
#= 3. -4.
# erratum: the book shows 3. 4.; B=B/A/2 is -4, and 3-4i is the root of -7-24i
