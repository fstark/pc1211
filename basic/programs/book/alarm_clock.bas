# Pocket Alarm Clock, p.215
# steps 181
10 "ACLK"CLEAR:K=.1415:INPUT"ALARM H?",I,"M?",N,"START H?",H,"M?",M,"S?",S
20 S=S+5:S=S*(S<60):M=M+(S=0):M=M*(M<60):H=H+(M=0)*(S=0):H=H*(H<24)
30 Y=Y+K:IF Y<1 THEN 30
40 BEEP (H=I)*(M=N):Y=Y-1:PAUSE H;M;S:GOTO 20
#
# The session never ends (an endless clock loop): it is kept with ~ so that
# check.py does not run it. Checked by hand: the first displays match.
#> ACLK
#? 6
#? 30
#? 22
#? 37
#? 0
#= 22.37.5.
#= 22.37.10.
#= 22.37.15.
