"""Editable keyboard listings, scripted input and expected device output."""


def program(body):
    return "".join(f"{i * 2} {s}\n" for i, s in enumerate(body.split(";"), 1))


EXAMPLES = {
    "sum": ("Counted sum", "X=0;FOR I=1 UNTIL 20;X=X+I;END;PRINT X", "", "210"),
    "multiply": ("Product", "A=15;B=16;PRINT A*B", "", "240"),
    "fibonacci": (
        "Fibonacci",
        "A=0;B=1;FOR I=1 UNTIL 12;T=A+B;A=B;B=T;END;PRINT A",
        "",
        "144",
    ),
    "gcd": (
        "Euclid",
        "A=119;B=34;WHILE A#B;IF A>B;A=A-B;ELSE;B=B-A;END;END;PRINT A",
        "",
        "17",
    ),
    "primes": (
        "Count primes",
        "N=16;C=0;WHILE N>=2;D=N-1;WHILE D>1;R=N;WHILE R>=D;R=R-D;END;IF R=0;D=0;ELSE;D=D-1;END;END;C=C+D;N=N-1;END;PRINT C",
        "",
        "6",
    ),
    "sieve": (
        "Sieve",
        "C=0;FOR I=2 UNTIL 50;IF A[I]=0;C=C+1;J=I+I;WHILE J<=50;A[J]=1;J=J+I;END;END;END;PRINT C",
        "",
        "15",
    ),
    "sort": (
        "Bubble sort",
        "A[0]=4;A[1]=7;A[2]=1;A[3]=3;N=4;WHILE N>1;I=1;WHILE I<N;J=I-1;IF A[J]>A[I];T=A[J];A[J]=A[I];A[I]=T;END;I=I+1;END;N=N-1;END;FOR I=0 UNTIL 3;PRINT A[I];END",
        "",
        "1\n3\n4\n7",
    ),
    "checksum": (
        "Byte checksum",
        "BYTE S;S=0;FOR I=0 UNTIL 255;A[I]=I;S=S+A[I];END;PRINT S",
        "",
        "128",
    ),
    "calculator": (
        "Calculator · number, operator, number",
        "INPUT X;KEY K;INPUT Y;IF K=12;PRINT X+Y;END;IF K=11;PRINT X-Y;END;IF K=14;PRINT X*Y;END;IF K=13;PRINT X/Y;END",
        "13\n*4\n",
        "52",
    ),
    "game": (
        "Guess the number · 1 to 99",
        "S=37;REPEAT;INPUT X;IF X<S;PUT 43;END;IF X>S;PUT 45;END;UNTIL X=S;PRINT S",
        "12\n55\n37\n",
        "+-37",
    ),
    "decimal": (
        "Packed decimal",
        "DEC A=9007199254740993;DEC B=7;BCDADD C,A,B;DPRINT C;BCDSUB C,C,B;DPRINT C",
        "",
        "9007199254741000\n9007199254740993",
    ),
    "mandelbrot": (
        "Mandelbrot · 32 × 16",
        "V=61696;FOR R=0 UNTIL 15;U=57536;FOR C=0 UNTIL 31;X=0;Y=0;N=0;REPEAT;T=X QMUL Y;X=X QMUL X-Y QMUL Y+U;Y=T+T+V;N=N+1;F=X NORM Y;UNTIL F OR N=32;IF F=0;N=0;END;IF R<8;A[K]=N;ELSE;B[K]=N;END;K=(K+1) AND 255;PUT 32+(N=0)*10;U=U+384;END;PUT 13;PUT 10;V=V+512;END",
        "",
        None,
    ),
}
