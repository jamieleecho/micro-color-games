#!/usr/bin/env python3
"""Minimal MC-10 .c10 cassette image -> BASIC listing detokenizer."""
import sys
TOK = ("FOR GOTO GOSUB REM IF DATA PRINT ON INPUT END NEXT DIM READ LET RUN RESTORE "
       "RETURN STOP POKE CONT LIST CLEAR NEW CLOAD CSAVE LLIST LPRINT SET RESET CLS "
       "SOUND EXEC SKIPF TAB( TO THEN NOT STEP OFF + - * / ^ AND OR > = < SGN INT ABS "
       "USR RND SQR LOG EXP SIN COS TAN PEEK LEN STR$ VAL ASC CHR$ LEFT$ RIGHT$ MID$ "
       "POINT VARPTR INKEY$ MEM").split()

def blocks(data):
    i = 0
    while True:
        i = data.find(b"\x55\x3c", i)
        if i < 0: return
        t, n = data[i+2], data[i+3]
        yield t, data[i+4:i+4+n]
        i += 4 + n + 1

def main(path, raw_out=None):
    d = open(path, "rb").read()
    body = b""
    for t, payload in blocks(d):
        if t == 0: name = payload[:8].decode().strip(); sys.stderr.write(f"name={name} hdr={payload.hex()}\n")
        elif t == 1: body += payload
        elif t == 0xff: break
    if raw_out: open(raw_out, "wb").write(body)
    i = 0
    out = []
    while i + 4 <= len(body):
        nxt = body[i] << 8 | body[i+1]
        if nxt == 0: break
        ln = body[i+2] << 8 | body[i+3]
        i += 4
        s = []
        q = False
        while body[i] != 0:
            c = body[i]; i += 1
            if c == 0x22: q = not q
            if c >= 0x80 and not q:
                k = c - 0x80
                s.append(TOK[k] if k < len(TOK) else f"{{{c:02X}}}")
            elif c < 0x20 or c >= 0x7f:
                s.append(f"{{{c:02X}}}")
            else:
                s.append(chr(c))
        i += 1
        out.append(f"{ln} {''.join(s)}")
    print("\n".join(out))
    if i < len(body): sys.stderr.write(f"trailing {len(body)-i} bytes\n")

if __name__ == "__main__":
    main(*sys.argv[1:])
