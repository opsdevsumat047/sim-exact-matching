"""Binary assignment feasibility using lp_solve 5.5's documented C API.
https://lpsolve.sourceforge.net/5.5/lp_solveAPIreference.htm
https://lpsolve.sourceforge.net/5.5/solve.htm
"""
import ctypes as c
import ctypes.util
import os
from exact import validate, valid_witness


class IntegerSolver:
    def __init__(self):
        location = os.environ.get("LPSOLVE_LIBRARY") or ctypes.util.find_library("lpsolve55")
        if not location:
            raise RuntimeError("Install lp_solve 5.5 and set LPSOLVE_LIBRARY to its shared library.")
        lib = c.CDLL(location)
        self.lib = lib
        ptr, integer, double, flag = c.c_void_p, c.c_int, c.c_double, c.c_ubyte
        coeff = c.POINTER(double)
        signatures = {
            "make_lp": (ptr, [integer, integer]), "delete_lp": (None, [ptr]),
            "set_binary": (flag, [ptr, integer, flag]), "set_upbo": (flag, [ptr, integer, double]),
            "add_constraint": (flag, [ptr, coeff, integer, double]),
            "set_verbose": (None, [ptr, integer]), "solve": (integer, [ptr]),
            "get_variables": (flag, [ptr, coeff]),
            "lp_solve_version": (None, [c.POINTER(integer)]*4)
        }
        for name, (result, args) in signatures.items():
            fn = getattr(lib, name)
            fn.restype, fn.argtypes = result, args
        parts = [integer() for _ in range(4)]
        lib.lp_solve_version(*(c.byref(part) for part in parts))
        self.version = ".".join(str(part.value) for part in parts)

    def decide(self, graph, k):
        validate(graph)
        n = len(graph)
        if type(k) is not int or not 0 <= k <= n:
            raise ValueError("Target must be an integer between zero and n.")
        model = self.lib.make_lp(0, n*n)
        if not model:
            raise MemoryError("lp_solve model allocation failed")
        lib = self.lib

        def require(success):
            if not success:
                raise RuntimeError("lp_solve rejected a model operation")

        def equality(indices, rhs):
            row = (c.c_double * (n*n+1))()  # column 0 is unused
            for index in indices:
                row[index+1] = 1.0
            require(lib.add_constraint(model, row, 3, rhs))  # documented EQ constant

        try:
            lib.set_verbose(model, 0)
            for i in range(n):
                for j in range(n):
                    column = i*n+j+1
                    require(lib.set_binary(model, column, 1))
                    if graph[i][j] < 0:
                        require(lib.set_upbo(model, column, 0))
            for i in range(n):
                equality(range(i*n, (i+1)*n), 1)
                equality(range(i, n*n, n), 1)
            equality((i*n+j for i in range(n) for j in range(n) if graph[i][j] == 1), k)
            status = lib.solve(model)
            if status == 2:
                return None
            if status != 0:
                raise RuntimeError(f"Inconclusive solver status {status}")
            values = (c.c_double * (n*n))()
            require(lib.get_variables(model, values))
            # Derive a discrete certificate, then check all constraints in exact integers.
            selected = [[j for j in range(n) if values[i*n+j] > 0.5] for i in range(n)]
            if any(len(row) != 1 for row in selected):
                raise RuntimeError("Invalid assignment returned")
            witness = [row[0] for row in selected]
            if not valid_witness(graph, witness, k):
                raise RuntimeError("Invalid integer witness returned")
            return witness
        finally:
            lib.delete_lp(model)
