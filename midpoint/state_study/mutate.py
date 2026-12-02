"""Single-site mutants of correct translations, with a known faulty function.

Operators are chosen to resemble Java-to-Python translation slips:
  ROR   relational boundary (< <=, > >=, == !=)
  AOR   arithmetic operator swap (+ -, * //, % //)
  CONST integer literal off by one
  NEG   negated if/while condition
  NULL  "x is None" written as "not x" (Java null vs empty string/collection)
  BOOL  True/False literal flipped
  ALIAS defensive copy dropped (list(x), x.copy(), copy.copy(x) -> x)
  DEL   one statement deleted
  CASE  upper()/lower() swapped
"""
import ast
import copy
import random


class _Sites(ast.NodeVisitor):
    def __init__(self):
        self.sites = []
        self.func = []

    def _q(self):
        return ".".join(self.func) if self.func else None

    def visit_ClassDef(self, node):
        self.func.append(node.name)
        self.generic_visit(node)
        self.func.pop()

    def visit_FunctionDef(self, node):
        self.func.append(node.name)
        for i, stmt in enumerate(node.body):
            if len(node.body) > 1 and isinstance(stmt, (ast.Assign, ast.AugAssign, ast.Expr)) and not (
                    isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant)):
                self.sites.append(("DEL", self._q(), stmt.lineno, (id(node), i)))
        self.generic_visit(node)
        self.func.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Compare(self, node):
        if self.func:
            for i, op in enumerate(node.ops):
                if type(op) in ROR:
                    self.sites.append(("ROR", self._q(), node.lineno, (id(node), i)))
                if isinstance(op, ast.Is) and isinstance(node.comparators[i], ast.Constant) and node.comparators[i].value is None:
                    self.sites.append(("NULL", self._q(), node.lineno, (id(node), i)))
        self.generic_visit(node)

    def visit_BinOp(self, node):
        if self.func and type(node.op) in AOR:
            self.sites.append(("AOR", self._q(), node.lineno, (id(node), 0)))
        self.generic_visit(node)

    def visit_Constant(self, node):
        if self.func:
            if type(node.value) is int and not isinstance(node.value, bool):
                self.sites.append(("CONST", self._q(), node.lineno, (id(node), 0)))
            elif isinstance(node.value, bool):
                self.sites.append(("BOOL", self._q(), node.lineno, (id(node), 0)))

    def visit_If(self, node):
        if self.func:
            self.sites.append(("NEG", self._q(), node.lineno, (id(node), 0)))
        self.generic_visit(node)

    visit_While = visit_If

    def visit_Call(self, node):
        if self.func:
            f = node.func
            if isinstance(f, ast.Name) and f.id == "list" and len(node.args) == 1:
                self.sites.append(("ALIAS", self._q(), node.lineno, (id(node), 0)))
            elif isinstance(f, ast.Attribute) and f.attr == "copy" and not node.args:
                self.sites.append(("ALIAS", self._q(), node.lineno, (id(node), 0)))
            elif isinstance(f, ast.Attribute) and f.attr in ("upper", "lower") and not node.args:
                self.sites.append(("CASE", self._q(), node.lineno, (id(node), 0)))
        self.generic_visit(node)


ROR = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}
AOR = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.FloorDiv, ast.Mod: ast.FloorDiv, ast.FloorDiv: ast.Mult}


class _Apply(ast.NodeTransformer):
    def __init__(self, op, target):
        self.op, self.target = op, target
        self.done = False

    def _hit(self, node):
        return id(node) == self.target[0]

    def generic_visit(self, node):
        node = super().generic_visit(node)
        return node

    def visit(self, node):
        if not self._hit(node):
            return super().visit(node)
        self.done = True
        i = self.target[1]
        op = self.op
        if op == "ROR":
            node.ops[i] = ROR[type(node.ops[i])]()
        elif op == "NULL":
            return ast.UnaryOp(op=ast.Not(), operand=node.left) if len(node.ops) == 1 else node
        elif op == "AOR":
            node.op = AOR[type(node.op)]()
        elif op == "CONST":
            node.value = node.value + 1
        elif op == "BOOL":
            node.value = not node.value
        elif op == "NEG":
            node.test = ast.UnaryOp(op=ast.Not(), operand=node.test)
        elif op == "ALIAS":
            return node.args[0] if isinstance(node.func, ast.Name) else node.func.value
        elif op == "CASE":
            node.func.attr = "lower" if node.func.attr == "upper" else "upper"
        elif op == "DEL":
            del node.body[i]
        return node


def mutants(source):
    """Yield dicts: op, function (qualified), line, source."""
    tree = ast.parse(source)
    finder = _Sites()
    finder.visit(tree)
    seen = set()
    for op, func, line, target in finder.sites:
        if func is None:
            continue
        # Re-parse so node ids refer to a fresh tree with the same shape.
        fresh = ast.parse(source)
        finder2 = _Sites()
        finder2.visit(fresh)
        match = [s for s in finder2.sites if s[0] == op and s[1] == func and s[2] == line]
        index = [s for s in finder.sites if s[0] == op and s[1] == func and s[2] == line].index((op, func, line, target))
        if index >= len(match):
            continue
        t = match[index][3]
        applier = _Apply(op, t)
        mutated = applier.visit(fresh)
        if not applier.done:
            continue
        ast.fix_missing_locations(mutated)
        try:
            text = ast.unparse(mutated)
            compile(text, "candidate.py", "exec")
        except (SyntaxError, ValueError):
            continue
        if text in seen or text == ast.unparse(ast.parse(source)):
            continue
        seen.add(text)
        yield {"op": op, "function": func, "line": line, "source": text}


def baseline_source(source):
    """The unmutated translation, normalized through the same unparser for a fair comparison."""
    return ast.unparse(ast.parse(source))


def sample(items, k, seed):
    """Stratified sample: round-robin over (operator, function) groups."""
    rng = random.Random(seed)
    groups = {}
    for m in items:
        groups.setdefault((m["op"], m["function"]), []).append(m)
    for g in groups.values():
        rng.shuffle(g)
    keys = sorted(groups)
    rng.shuffle(keys)
    out = []
    while len(out) < k and any(groups.values()):
        for key in keys:
            if groups[key] and len(out) < k:
                out.append(groups[key].pop())
    return out
