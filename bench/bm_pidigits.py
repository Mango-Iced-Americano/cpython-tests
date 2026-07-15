"""Compute pi digits using a spigot algorithm with big integers.

Adapted from https://github.com/python/performance
Originally from the Computer Language Benchmarks Game (pidigits).
"""
import sys


def pi_digits(n):
    """Generate n digits of pi using a spigot algorithm."""
    k = 0
    q, r, t, k, n1, n2 = 1, 0, 1, 1, 3, 3
    while n > 0:
        if 4 * q + r - t < n2 * t:
            yield n2
            q, r, t, k, n1, n2 = (
                10 * q,
                10 * (r - n2 * t),
                t,
                k,
                (10 * (3 * q + r)) // t - 10 * n2,
                (10 * (3 * q + r)) // t - 10 * n2,
            )
            n -= 1
        else:
            q, r, t, k, n1, n2 = (
                q * k,
                (2 * q + r) * k,
                t * (2 * k + 1),
                k + 1,
                (q * (7 * k + 2) + r * k) // (t * (2 * k + 1)),
                (q * (7 * k + 2) + r * k) // (t * (2 * k + 1)),
            )


def calc(n):
    """Compute n digits of pi and return them as a string."""
    return "".join(str(d) for d in pi_digits(n))


def benchmark():
    """Benchmark: compute 2000 digits of pi."""
    calc(2000)


if __name__ == "__main__":
    benchmark()
