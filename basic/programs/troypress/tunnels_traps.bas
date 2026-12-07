# Tunnels & Traps, by the author of Troy Press, written in 1980 for the
# TRS-80 Pocket Computer, published in 2019 with no licence stated:
# https://troypress.com/tunnels-traps-a-tiny-basic-game/ (read 2026-12-06)
# A dungeon crawl after Tunnels & Trolls. Commands, typed at the `?`:
# N S E W U D move; A attack (sword, ST), C cast (spell, WS), F fire
# (arrow, DX, first round only); T look for a trap (WS); I the attributes.
# Moving away from a monster makes you parry (DX). After a kill, three
# dice either raise an attribute or turn to gold (GD). Most gold wins.
# demo TUNNELS
# run
#
# The page's "PC-1 source" does not run on a PC-1211 as printed: 1415
# steps, but it fails at its first command. Corrected and ported here,
# its game logic kept as it is (not the page's Applesoft version, which
# differs). Typos, with the Applesoft listing on the same page as witness:
# erratum: lines 75, 77, 79, 81 are 76, 78, 80, 82: the listing jumps to
#   76 and 80, as the Applesoft numbers them
# erratum: line 3 reads D=D+INT(R/6)+1, which makes ST in the thousands;
#   the Applesoft has R-6*INT(R/6), a die of 1-6
# erratum: THEN before a statement is LET (manual p.61: THEN only stands
#   for GOTO); before PRINT (lines 38, 40) it is dropped, as lines 42-56
#   of the listing write it
# The port: on the PC-1211 each PRINT is a display of its own, an item
# after ; must be a variable or a literal, and a string compares only
# right after IF (basic/Language.md sections 3, 4):
# port: line 5 shows the attributes on two displays (one would need 25+
#   columns and cuts the gold)
# port: lines 10 (now 11), 12, 15, 31 lose PRINT "SWORD"; "SPELL"; "ARROW";
#   "PARRY"; (a PRINT cannot end with ;), so line 76 says USELESS HERE!
#   for S USELESS HERE!; lines 42-56 lose their ; and line 58
#   (PRINT " HERE!") goes
# port: lines 81-84 were IF (P>=D)*(A$<>"X") ..., error 1: written as
#   jumps, K holding the damage (P-D after ; is error 1); a parry that
#   holds says PARRIED! for !
# port: line 72 prints no "." after the number (it ends with one), line
#   91 does not end with ;
# port: line 18, I, added: the page describes it and the Applesoft has
#   it, the PC-1 listing lost it
# port: line 9's INPUT A$ alone, the commands on 10 and the first one
#   on 11 (was 10): ENTER alone at an INPUT skips the rest of its line
#   (manual p.55), which ran the commands without their GOSUB (error 3
#   at the next RETURN); now ENTER alone does the last command again
# 1349 steps. The rolls follow from the tunnel number (R=N): the same
# tunnel is the same dungeon. A game, tunnel 60, until death:
1 GOTO 7
3 D=0:FOR I=1TO 3:R=23*R:R=R-32767*INT(R/32767):D=D+R-6*INT(R/6)+1:NEXT :RETURN
5 PRINT "ST";S;" DX";F;" WS";W:PRINT "CN";C;" GD";G:RETURN
6 GOTO 30
7 INPUT "TUNNEL #?";N:R=N
8 GOSUB 3:S=D:GOSUB 3:F=D:GOSUB 3:W=D:GOSUB 3:C=D:GOSUB 5
9 INPUT A$
10 GOSUB 3:GOSUB 11:GOTO 9
11 IF A$="A" LET T=S-E:GOTO 76
12 IF A$="C" LET T=W-E/2:GOTO 76
13 IF A$="D" LET Z=Z-1:GOTO 6
14 IF A$="E" LET X=X+1:GOTO 6
15 IF A$="F" LET T=F*(E=0):GOTO 76
18 IF A$="I" GOTO 5
20 IF A$="N" LET Y=Y-1:GOTO 6
22 IF A$="S" LET Y=Y+1:GOTO 6
23 IF A$="T" LET T=W:GOTO 62
24 IF A$="U" LET Z=Z+1:GOTO 6
26 IF A$="W" LET X=X-1:GOTO 6
28 RETURN
30 IF M<0 GOSUB 62
31 IF M>0 LET A$="X":T=F:GOSUB 80
32 L=INT((ABS X+ABS Y+ABS Z)/3):M=0:GOSUB 3:IF D>8 LET M=L
38 IF D<5 PRINT "TRAP":T=F:M=-L
40 IF M=0 PRINT "NOTHING"
41 IF D<7 LET M=-L
42 IF M=1 PRINT "IMP"
44 IF M=2 PRINT "KOBOLD"
46 IF M=3 PRINT "GOBLIN"
48 IF M=4 PRINT "HOBGOBLIN"
50 IF M=5 PRINT "ORC"
52 IF M=6 PRINT "HALFORC"
54 IF M=7 PRINT "OGRE"
56 IF M>7 PRINT "TROLL"
60 IF D>4 RETURN
62 GOSUB 3:IF (D<T)*(M<0) PRINT "YOU ESCAPE TRAP!":M=0:RETURN
64 IF M>=0 PRINT "NOT FOUND":RETURN
66 GOSUB 3:IF A$="T" LET D=INT(D/2)
68 IF D>L LET D=L
70 IF D>C LET D=C-1
72 C=C-D:PRINT "TRAP HIT FOR ";D:RETURN
76 E=E+1:IF M<=0 PRINT "USELESS HERE!":RETURN
78 GOSUB 3:IF D<T LET D=D+D
80 P=D:GOSUB 3:IF D<L*2 LET D=D+D
81 IF P<D GOTO 84
82 IF A$="X" PRINT "PARRIED!":GOTO 86
83 K=P-D:M=M-K/3:PRINT "HIT FOR ";K:GOTO 86
84 K=D-P:C=C-K:PRINT "MISSED":PRINT "YOU TOOK ";K;" HITS"
86 IF C<1 PRINT "YOU DIED!":GOSUB 5:END
88 IF M>0 RETURN
90 PRINT "YOU SLEW IT!":M=0:E=0
91 GOSUB 3:PRINT "ROLL OF ";D:IF C<L LET C=L:IF C>18 LET C=18
92 IF (D<=S)*(D<=F)*(D<=W) LET G=G+D:PRINT "GD!":GOTO 5
93 IF (S>=F)*(S>=W) LET T=19:U=23:V=6:IF (F>=W) LET U=6:V=23
94 IF (F>S)*(F>=W) LET T=6:U=23:V=19:IF (S>=W) LET U=19:V=23
95 IF (W>S)*(W>F) LET T=23:U=6:V=19:IF (S>=F) LET U=19:V=6
96 IF D>A(T) GOTO 99
97 IF D>A(U) LET T=U:GOTO 99
98 T=V
99 A(T)=A(T)+1:IF (T=6) PRINT "DX!"
100 IF (T=19) PRINT "ST!"
101 IF (T=23) PRINT "WS!"
102 GOTO 5
#? 60
#? D
#? A
#? E
#? D
#? C
#? C
#? E
#? W
#? U
#? A
#? W
#? S
#? A
#? I
#? C
#? E
#? C
#? I
#? U
#? A
#? W
#? S
#? A
#? A
#? U
#? T
#? U
#? S
#? A
#? D
#? U
#? A
