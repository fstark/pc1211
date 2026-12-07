# A memory's 8 bytes

How a value sits in a memory of the PC-1211's RAM image
(basic/Language.md section 1): the layout every implementation keeps,
the Python reference (basic/reference.py), the C version and the 8085
version, so that their RAM images compare byte for byte. How the real
PC-1211 lays out a number is not known (machine/Tape.md: a data tape
would show it): this layout is a **choice**.

8 bytes because the RAM map (docs/PC-1211_Service_Manual_Notes.md) gives
every memory 8 bytes and MEM counts them; the same 8 bytes hold a number
or a string.

| Offset | Number | String |
|---|---|---|
| 0 | Type and sign: 00H positive, 80H negative | String type: bits 0-6 not 0 (basic/Language.md: 01H) |
| 1 | Exponent + 128 (29..227), 0 for zero | Up to 7 characters, padded with 0 |
| 2-7 | 12 digits, packed BCD, most significant first | |

* A value is a number when bits 0-6 of byte 0 are 0.
* Normalised: the first digit is not 0, so byte 2 is at least 10H. Zero
  is all 8 bytes 0, with no sign (Numbers.md section 1); a number is zero
  exactly when byte 2 is 0. A cleared memory is the number 0.
* A memory holds a number rounded to 10 digits (Numbers.md section 2):
  digits 11 and 12 are 0. Inside a calculation all 12 digits are live.
* Anything else (a bad BCD nibble, an unnormalised mantissa, a signed
  zero) is not a value.
