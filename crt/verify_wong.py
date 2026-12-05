#!/usr/bin/env python3

"""
Verify Wong's bound for Qgap(19)
"""

import sympy
import math
from collections import defaultdict

def is_squarefree(n):
    """Check if a number is squarefree using sympy factorization"""
    if n <= 1:
        return True
    
    factors = sympy.factorint(n)
    for prime, exponent in factors.items():
        if exponent > 1:
            return False
    return True

def factor_and_print(n, name):
    """Factor a number and print the result"""
    factors = sympy.factorint(n)
    factor_str = " × ".join([f"{p}^{e}" if e > 1 else str(p) for p, e in sorted(factors.items())])
    print(f"{name}: {n} = {factor_str}")
    return factors

def main():
    # Wong's bound for Qgap(19)
    N = 31310794237768728712
    
    print("Verifying Wong's bound for Qgap(19)")
    print(f"N = {N}")
    print()
    
    # Check that N-1 and N+19 are squarefree
    print("Checking boundary conditions:")
    factors_N_minus_1 = factor_and_print(N - 1, "N-1")
    is_N_minus_1_squarefree = is_squarefree(N - 1)
    print(f"N-1 is squarefree: {is_N_minus_1_squarefree}")
    
    factors_N_plus_19 = factor_and_print(N + 19, "N+19")
    is_N_plus_19_squarefree = is_squarefree(N + 19)
    print(f"N+19 is squarefree: {is_N_plus_19_squarefree}")
    print()
    
    # Check that N..N+18 are all non-squarefree
    print("Checking interior conditions (N..N+18 should be non-squarefree):")
    all_non_squarefree = True
    
    for i in range(19):
        num = N + i
        factors = factor_and_print(num, f"N+{i}")
        is_squarefree_num = is_squarefree(num)
        print(f"N+{i} is squarefree: {is_squarefree_num}")
        if is_squarefree_num:
            all_non_squarefree = False
    
    print()
    print("Verification results:")
    print(f"All interior numbers non-squarefree: {all_non_squarefree}")
    print(f"Boundary numbers squarefree: {is_N_minus_1_squarefree and is_N_plus_19_squarefree}")
    
    if all_non_squarefree and is_N_minus_1_squarefree and is_N_plus_19_squarefree:
        print("✓ Wong's bound verification PASSED")
        return True
    else:
        print("✗ Wong's bound verification FAILED")
        return False

if __name__ == "__main__":
    main()