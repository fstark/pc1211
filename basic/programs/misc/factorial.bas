# Factorial of N, to 31 groups of 7 digits in A(31) on: each PRINT shows a
# group as a fraction (USING "##.#######"), the highest first. Kept from
# samples/fact-orig.bas, the program used to test the earlier C
# interpreter; its REM lines are its own usage notes. Start it with SHFT A
# in DEF mode, or RUN.
# run
#? 20
#= 0.0024329
#= 0.0200817
#= 0.6640000
1 REM COMPUTE FACTORIAL OF N
2 REM USAGE N=20 ENTER 0.0024329 ENTER 0.0200817 ENTER 0.6640000 ENTER
3 REM => 20! = 24329 0200817 6640000
10 "A" CLEAR: H=31,M=H,G=10000000,F=G-1: INPUT "N=";N: A(H)=1
20 FOR Y=2 TO N: FOR Z=H TO M: A(Z)=Y*A(Z): NEXT Z: FOR Z=H TO M
30 IF A(Z)>F LET L=Z+1,K=A(Z)/G,A(L)=A(L)+INT K,A(Z)=G*(K-INT K): IF M<L LET M=L
40 NEXT Z: NEXT Y: BEEP 1: USING "##.#######": IF A(M)=0 LET M=M-1
50 FOR Z=M TO H STEP -1: PRINT A(Z)/G: NEXT Z
