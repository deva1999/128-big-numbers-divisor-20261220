"""Sigma(X) for up to 128 integers below 2^62: primorial gcd strips
small factors, deterministic Miller-Rabin decides primality, Pollard-Brent
splits the rest (fresh constants when a polynomial cycles)."""
import os
from math import gcd, isqrt, prod


def small_primes(limit=1000):
    sieve = bytearray(b"\x01") * limit
    sieve[:2] = b"\x00\x00"
    for i in range(2, isqrt(limit) + 1):
        if sieve[i]:
            sieve[i * i:limit:i] = b"\x00" * len(range(i * i, limit, i))
    return [i for i, ok in enumerate(sieve) if ok]


PRIMES = small_primes()
PRIMORIAL = prod(PRIMES)


def is_prime(n):
    """Deterministic for n < 2^64 with these seven bases."""
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    # Bases 2, 7, 61 decide n < 2^32; the seven below decide n < 2^64.
    bases = (2, 7, 61) if n < 1 << 32 else (
        2, 325, 9375, 28178, 450775, 9780504, 1795265022)
    for a in bases:
        if a % n == 0:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def pollard(n):
    """Return a nontrivial factor of composite n, retrying constants."""
    if n % 2 == 0:
        return 2
    c = 1
    while True:
        y, r, q, g = 2, 1, 1, 1
        while g == 1 and r <= 1 << 21:
            x = y
            for _ in range(r):
                y = (y * y + c) % n
            k = 0
            while k < r and g == 1:
                ys = y
                for _ in range(min(256, r - k)):
                    y = (y * y + c) % n
                    q = q * abs(x - y) % n
                g = gcd(q, n)
                k += 256
            r *= 2
        if g == n:  # batch overshot: replay it one step at a time
            g = 1
            while g == 1:
                ys = (ys * ys + c) % n
                g = gcd(abs(x - ys), n)
        if 1 < g < n:
            return g
        c += 1  # this polynomial cycled without splitting n; try another


def factor(n, counts):
    stack = [n]
    while stack:
        m = stack.pop()
        if m == 1:
            continue
        root = isqrt(m)  # exact: squares split without a primality test
        if root * root == m:
            stack += [root, root]
            continue
        if is_prime(m):
            counts[m] = counts.get(m, 0) + 1
            continue
        d = pollard(m)
        stack += [d, m // d]


def sigma(n):
    counts = {}
    rest = n
    # One gcd against the primorial names every small prime factor at
    # once; only those primes are then divided out, with exponents.
    g = gcd(rest, PRIMORIAL)
    if g > 1:
        for p in PRIMES:
            if g % p == 0:
                while rest % p == 0:
                    counts[p] = counts.get(p, 0) + 1
                    rest //= p
                while g % p == 0:
                    g //= p
                if g == 1:
                    break
    if rest > 1:
        factor(rest, counts)
    total = 1
    for p, e in counts.items():
        total *= (pow(p, e + 1) - 1) // (p - 1)
    return total


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = next(f for f in os.listdir(in_dir) if f.endswith(".in"))
    with open(os.path.join(in_dir, name)) as fh:
        values = [int(tok) for tok in fh.read().split()]
    numbers = values[1:1 + values[0]]
    cache = {}
    lines = []
    for x in numbers:
        if x not in cache:
            cache[x] = sigma(x)
        lines.append(str(cache[x]))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
